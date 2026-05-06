from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Request, Response, HTTPException
from fastapi.responses import JSONResponse
import requests
from .proxy_utils import upstream_error_response

router = APIRouter()

def vesta_base() -> str:
    return os.getenv("VESTA_URL", "http://127.0.0.1:7010").rstrip("/")

# Safe-mode allowlist for the authoring flow used by the local product demo.
ALLOW_PREFIXES = (
    "/health",
    "/capabilities",
    "/families",
    "/jobs",
    "/scene",
    "/projects",
    "/levels",
    "/walls",
    "/doors",
    "/windows",
    "/slabs",
    "/ceilings",
    "/roofs",
    "/stairs",
    "/ramps",
    "/rooms",
    "/grids",
    "/guides",
    "/sketch",
    "/select",
    "/grips",
    "/snap",
    "/constraints",
    "/solver",
    "/transform",
    "/validate",
    "/views",
    "/library",
    "/massing",
    "/documentation",
    "/demo",
    "/orientation",
    "/background",
    "/reference",
    "/phases",
)

FALLBACK_VIEWS = [
    {"id": "view_plan_level_0", "name": "Planta Terreo", "view_type": "floor_plan", "level_id": "level_0", "section_box": False},
    {"id": "view_plan_level_1", "name": "Planta Pav Superior", "view_type": "floor_plan", "level_id": "level_1", "section_box": False},
    {"id": "view_section_AA", "name": "Corte A-A", "view_type": "section", "level_id": "level_0", "section_box": True},
    {"id": "view_section_BB", "name": "Corte B-B", "view_type": "section", "level_id": "level_0", "section_box": True},
    {"id": "view_elevation_north", "name": "Fachada Norte", "view_type": "elevation", "level_id": "level_0", "section_box": False},
    {"id": "view_elevation_south", "name": "Fachada Sul", "view_type": "elevation", "level_id": "level_0", "section_box": False},
    {"id": "view_elevation_east", "name": "Fachada Leste", "view_type": "elevation", "level_id": "level_0", "section_box": False},
    {"id": "view_elevation_west", "name": "Fachada Oeste", "view_type": "elevation", "level_id": "level_0", "section_box": False},
    {"id": "view_3d_iso", "name": "Vista 3D", "view_type": "3d", "level_id": None, "section_box": False},
]

FALLBACK_STATE = {
    "levels": [
        {"id": "level_-1", "name": "Fundacao", "elevation": -0.3, "elevation_m": -0.3},
        {"id": "level_0", "name": "Terreo", "elevation": 0, "elevation_m": 0},
        {"id": "level_1", "name": "Pavimento Superior", "elevation": 3, "elevation_m": 3},
    ],
    "walls": [],
    "doors": [],
    "windows": [],
    "slabs": [],
    "ceilings": [],
    "roofs": [],
    "stairs": [],
    "ramps": [],
    "rooms": [],
    "grids": [],
    "guides": [],
    "constraints": [],
    "views": [dict(view) for view in FALLBACK_VIEWS],
}

def _check_allow(path: str) -> None:
    if not any(path.startswith(p) for p in ALLOW_PREFIXES):
        raise HTTPException(status_code=403, detail="Path not allowlisted")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _payload_from_body(data: bytes) -> dict:
    if not data:
        return {}
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _stable_solver_state(extra: dict | None = None) -> dict:
    payload = {
        "relationship_count": 0,
        "relationships": [],
        "all_satisfied": True,
        "conflicts": [],
        "unsatisfied_constraints": [],
        "confidence_score": 1,
        "stability": "stable",
        "applied_constraints": [],
        "suggested_resolution": [],
        "visualization": {"lines": [], "anchors": [], "dependency_edges": []},
        "solve_order": [],
        "deterministic": True,
        "oscillation_detected": False,
        "active_view": None,
        "active_view_id": None,
    }
    if extra:
        payload.update(extra)
    return payload


def _bucket_for_path(path: str) -> str | None:
    first = path.strip("/").split("/", 1)[0]
    return first if first in FALLBACK_STATE and first != "views" else None


def _fallback_bucket_response(bucket_key: str) -> dict:
    items = [dict(item) for item in FALLBACK_STATE.get(bucket_key, [])]
    return {"items": items, bucket_key: items, "count": len(items), "source": "backend_orchestrator_fallback"}


def _upsert_fallback_item(bucket_key: str, payload: dict, prefix: str) -> dict:
    bucket = FALLBACK_STATE.setdefault(bucket_key, [])
    now = _now_iso()
    item = {
        **payload,
        "id": str(payload.get("id") or f"{prefix}_{uuid.uuid4().hex[:8].upper()}"),
        "level_id": str(payload.get("level_id") or payload.get("base_level_id") or "level_0"),
        "updated_at": now,
        "created_at": str(payload.get("created_at") or now),
    }
    bucket[:] = [existing for existing in bucket if str(existing.get("id")) != str(item["id"])]
    bucket.append(item)
    return dict(item)


def _delete_fallback_item(bucket_key: str, item_id: str) -> dict:
    bucket = FALLBACK_STATE.setdefault(bucket_key, [])
    before = len(bucket)
    FALLBACK_STATE[bucket_key] = [item for item in bucket if str(item.get("id")) != str(item_id)]
    return {"ok": True, "deleted": before != len(FALLBACK_STATE[bucket_key])}


def _fallback_vesta_response(path: str, method: str, data: bytes) -> JSONResponse | None:
    fallback_enabled = str(os.getenv("AURION_VESTA_PROXY_FALLBACK", "1")).strip().lower()
    if fallback_enabled not in {"1", "true", "yes", "on", "dev", "local"}:
        return None

    payload = _payload_from_body(data)
    normalized = path.rstrip("/") or "/"

    if normalized in {"/health", "/capabilities"}:
        return JSONResponse({"ok": True, "service": "vesta-fallback", "source": "backend_orchestrator"})

    if normalized == "/views" and method == "GET":
        views = [dict(view) for view in FALLBACK_STATE["views"]]
        return JSONResponse({"items": views, "count": len(views), "source": "backend_orchestrator_fallback"})
    if normalized == "/views/create" and method == "POST":
        item = {
            "id": str(payload.get("id") or f"view_{uuid.uuid4().hex[:8]}"),
            "name": str(payload.get("name") or "View"),
            "view_type": str(payload.get("view_type") or "floor_plan"),
            "level_id": payload.get("level_id") or "level_0",
            "section_box": bool(payload.get("section_box", False)),
        }
        FALLBACK_STATE["views"].append(item)
        return JSONResponse({"item": item, "items": [dict(view) for view in FALLBACK_STATE["views"]]})

    if normalized == "/solver/state" and method == "GET":
        return JSONResponse(_stable_solver_state())
    if normalized == "/solver/apply" and method == "POST":
        return JSONResponse(_stable_solver_state({"applied_constraints": [payload] if payload else []}))
    if normalized == "/validate" and method in {"GET", "POST"}:
        return JSONResponse({
            "status": "pass",
            "headline": "Modelo local consistente",
            "issues": [],
            "source": "backend_orchestrator_fallback",
        })

    if normalized in {"/scene/summary", "/scene/quantities"} and method == "GET":
        return JSONResponse({
            "totalElements": sum(len(FALLBACK_STATE[key]) for key in ("walls", "doors", "windows", "slabs", "ceilings", "roofs", "stairs")),
            "elementTypes": {key: len(FALLBACK_STATE[key]) for key in ("walls", "doors", "windows", "slabs", "ceilings", "roofs", "stairs")},
            "source": "backend_orchestrator_fallback",
        })

    if normalized == "/library/catalog" and method == "GET":
        return JSONResponse({"ok": True, "catalog_id": "aurion-local-fallback", "count": 0, "items": []})
    if normalized.startswith("/library/placements"):
        return JSONResponse({"items": [], "count": 0})

    if normalized in {"/grips/update", "/transform/copy", "/transform/rotate", "/walls/split"} and method == "POST":
        return JSONResponse({"ok": True, "item": payload, "source": "backend_orchestrator_fallback"})

    bucket_key = _bucket_for_path(normalized)
    if not bucket_key:
        return None

    if method == "GET":
        return JSONResponse(_fallback_bucket_response(bucket_key))
    if method == "POST":
        prefix = bucket_key[:-1].upper() if bucket_key.endswith("s") else bucket_key.upper()
        return JSONResponse({"item": _upsert_fallback_item(bucket_key, payload, prefix)})
    if method == "PUT":
        prefix = bucket_key[:-1].upper() if bucket_key.endswith("s") else bucket_key.upper()
        return JSONResponse({"ok": True, "item": _upsert_fallback_item(bucket_key, payload, prefix)})
    if method == "DELETE":
        item_id = normalized.strip("/").split("/", 1)[1] if "/" in normalized.strip("/") else ""
        return JSONResponse(_delete_fallback_item(bucket_key, item_id))
    return None

@router.api_route("/vesta/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def proxy_vesta(path: str, req: Request) -> Response:
    path = "/" + path
    _check_allow(path)

    url = f"{vesta_base()}/vesta{path}"
    headers = {}
    # repassa token se existir
    if req.headers.get("X-Token"):
        headers["X-Token"] = req.headers["X-Token"]

    data = await req.body()
    method = req.method.upper()
    fallback_response = _fallback_vesta_response(path, method, data)
    if fallback_response is not None:
        return fallback_response

    try:
        r = requests.request(method, url, headers=headers, params=dict(req.query_params), data=data, timeout=60)
    except requests.RequestException as error:
        return upstream_error_response("vesta", url, error)
    return Response(content=r.content, status_code=r.status_code, media_type=r.headers.get("content-type", "application/json"))

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path

from fastapi import FastAPI

from apps.core.analysis_contracts import router as analysis_router
from apps.core.collaboration_contracts import router as collaboration_router
from apps.core.coordination_contracts import router as coordination_router
from apps.core.element_contracts import router as element_router
from apps.core.module_registry import router as module_registry_router
from apps.core.review_contracts import router as review_router
from apps.core.revision_discipline_contracts import build_project_propagation_summary, router as revision_discipline_router
from apps.core.revisions import get_latest_revision


APP_NAME = "core"
VERSION = "1.0.0"

app = FastAPI(title="Aurion BIM Core", version=VERSION)

app.include_router(collaboration_router)
app.include_router(coordination_router)
app.include_router(analysis_router)
app.include_router(element_router)
app.include_router(review_router)
app.include_router(revision_discipline_router)
app.include_router(module_registry_router)


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _abnt_matrix_path() -> Path:
    return Path(__file__).resolve().parents[2] / "docs" / "ABNT_MODULE_MATRIX.json"


def _templates_dir_path() -> Path:
    return Path(__file__).resolve().parents[2] / "examples" / "templates"


def _read_json(path: Path) -> dict[str, object]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload if isinstance(payload, dict) else {}


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": APP_NAME,
        "version": VERSION,
        "ts": _ts(),
    }


@app.get("/capabilities")
def capabilities() -> dict[str, object]:
    return {
        "service": APP_NAME,
        "version": VERSION,
        "ts": _ts(),
        "routes": [
            "/health (GET)",
            "/capabilities (GET)",
            "/system/modules (GET)",
            "/system/modules/{module_id}/compliance (GET)",
            "/compliance/module/{module_id} (GET)",
            "/core/propagation/{project_id} (GET)",
            "/projects/{project_id}/collaboration (GET)",
            "/projects/{project_id}/collaboration/session (POST)",
            "/projects/{project_id}/collaboration/locks (POST)",
            "/projects/{project_id}/revisions/{revision_id}/coordination/run (POST)",
            "/projects/{project_id}/revisions/{revision_id}/analysis/structural (GET)",
            "/projects/{project_id}/reviews (GET)",
            "/projects/{project_id}/revisions/{revision_id}/elements/update (POST)",
            "/projects/{project_id}/revisions/{revision_id}/electrical/circuits (GET|POST)",
            "/projects/{project_id}/revisions/{revision_id}/hydraulic/network (GET|POST)",
            "/projects/{project_id}/revisions/{revision_id}/structural/analysis (GET|POST)",
            "/projects/{project_id}/revisions/{revision_id}/interior/layout (GET|POST)",
            "/structural/project/from_reference (POST)",
            "/structural/project/{project_id}/summary (GET)",
            "/electrical/project/create (POST)",
            "/electrical/project/{project_id}/summary (GET)",
            "/hydraulic/project/create (POST)",
            "/hydraulic/project/{project_id}/summary (GET)",
            "/interior/rooms/from_vesta (POST)",
            "/interior/project/{project_id}/summary (GET)",
            "/docs/sheets/generate (POST)",
            "/docs/project/{project_id}/package (GET)",
            "/docs/readability/report (GET)",
            "/abnt/module-matrix (GET)",
            "/templates/examples (GET)",
            "/templates/examples/{template_id} (GET)",
        ],
    }


@app.get("/abnt/module-matrix")
def abnt_module_matrix() -> dict[str, object]:
    matrix_path = _abnt_matrix_path()
    if not matrix_path.exists():
        return {"ok": False, "ts": _ts(), "error": "ABNT module matrix not found", "modules": {}}
    try:
        payload = json.loads(matrix_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"ok": False, "ts": _ts(), "error": str(exc), "modules": {}}
    payload["ok"] = True
    payload["ts"] = _ts()
    return payload


@app.get("/templates/examples")
def list_example_templates() -> dict[str, object]:
    templates_dir = _templates_dir_path()
    if not templates_dir.exists():
        return {"ok": False, "ts": _ts(), "items": [], "count": 0, "error": "templates directory not found"}

    items: list[dict[str, object]] = []
    for path in sorted(templates_dir.glob("*.json")):
        if path.name == "index.json":
            continue
        payload = _read_json(path)
        items.append(
            {
                "template_id": payload.get("template_id") or path.stem,
                "label": payload.get("label") or path.stem.replace("_", " ").title(),
                "source_path": str(path.resolve().relative_to(Path(__file__).resolve().parents[2])).replace("\\", "/"),
                "domain": (payload.get("project") or {}).get("domain") if isinstance(payload.get("project"), dict) else None,
                "use_type": (payload.get("project") or {}).get("use_type") if isinstance(payload.get("project"), dict) else None,
                "level_count": len(payload.get("levels") or []),
                "wall_count": len(payload.get("walls") or []),
                "zone_count": len(payload.get("zones") or []),
                "module_handoffs": [
                    str(entry.get("module"))
                    for entry in (payload.get("module_handoffs") or [])
                    if isinstance(entry, dict) and entry.get("module")
                ],
            }
        )
    return {"ok": True, "ts": _ts(), "items": items, "count": len(items)}


@app.get("/templates/examples/{template_id}")
def get_example_template(template_id: str) -> dict[str, object]:
    path = _templates_dir_path() / f"{template_id}.json"
    if not path.exists():
        return {"ok": False, "ts": _ts(), "error": "template not found", "item": {}}
    payload = _read_json(path)
    return {"ok": True, "ts": _ts(), "item": payload}


@app.get("/compliance/module/{module_id}")
def compliance_module_get(module_id: str) -> dict[str, object]:
    from apps.core.compliance_registry import build_compliance_detail  # local import avoids cold-start cycles

    payload = build_compliance_detail(module_id)
    payload["ok"] = True
    payload["ts"] = _ts()
    return payload


@app.get("/core/propagation/{project_id}")
def core_propagation_get(project_id: str, revision_id: str | None = None) -> dict[str, object]:
    resolved_revision = revision_id or (get_latest_revision(project_id).revision_id if get_latest_revision(project_id) else None)
    if not resolved_revision:
        return {
            "ok": False,
            "ts": _ts(),
            "project_id": project_id,
            "revision_id": None,
            "relationship_count": 0,
            "relationships": [],
            "discipline_status": {},
            "error": "no revisions found",
        }
    payload = build_project_propagation_summary(project_id, resolved_revision)
    payload["ok"] = True
    payload["ts"] = _ts()
    return payload

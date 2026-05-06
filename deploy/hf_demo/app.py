import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles


ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
CATALOG_PATH = ROOT / "data" / "demo_catalog.json"

LEGAL_REPO = os.getenv("AURION_LEGAL_REPO", "https://gitlab.com/engcleber10/aurion-bim-legal")
BUILD_ID = os.getenv("AURION_BUILD_ID", "local-public-demo")
FEEDBACK_ENDPOINT = os.getenv("AURION_FEEDBACK_ENDPOINT", "")

app = FastAPI(title="Aurion BIM Public Demo", version="public-demo")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

def new_state() -> dict[str, list[dict[str, Any]]]:
    return {
        "walls": [],
        "furniture": [],
        "pools": [],
        "spas": [],
        "water_features": [],
        "terrain": [],
        "excavation": [],
        "feedback": [],
    }


state_by_session: dict[str, dict[str, list[dict[str, Any]]]] = {}


def session_key(request: Request | None = None) -> str:
    if request is None:
        return "default"
    value = request.headers.get("X-Aurion-Demo-Session") or request.cookies.get("aurion_public_demo_session")
    return str(value or "default")[:96]


def demo_state(request: Request | None = None) -> dict[str, list[dict[str, Any]]]:
    key = session_key(request)
    if key not in state_by_session:
        state_by_session[key] = new_state()
    return state_by_session[key]


def load_catalog() -> dict[str, Any]:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def catalog_response(discipline: str = "", q: str = "") -> dict[str, Any]:
    catalog = load_catalog()
    discipline = discipline.lower().strip()
    query = q.lower().strip()
    items = []
    for item in catalog["items"]:
        item_discipline = str(item.get("discipline", "")).lower()
        item_text = f"{item.get('name', '')} {item.get('category', '')} {item.get('family_type', '')}".lower()
        discipline_match = (
            not discipline
            or item_discipline == discipline
            or (discipline == "interior" and item_discipline == "lares")
        )
        query_match = not query or query in item_text
        if discipline_match and query_match:
            items.append(item)

    return {
        "registry_id": catalog["registry_id"],
        "generated_at": catalog["generated_at"],
        "items": items,
        "count": len(items),
        "disciplines": catalog["disciplines"],
        "categories": sorted({str(item.get("category", "")) for item in items if item.get("category")}),
    }


def envelope(data: Any = None, **extra: Any) -> dict[str, Any]:
    if data is None:
        return extra or {"ok": True}
    payload = {"data": data}
    payload.update(extra)
    return payload


def created_item(prefix: str, bucket: str, payload: dict[str, Any], current: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    item = dict(payload)
    item.setdefault("id", f"{prefix}_{len(current[bucket]) + 1:03d}")
    return item


def delete_by_id(current: dict[str, list[dict[str, Any]]], bucket: str, item_id: str) -> None:
    current[bucket] = [item for item in current[bucket] if str(item.get("id")) != item_id]


def demo_summary(request: Request | None = None) -> dict[str, Any]:
    current = demo_state(request)
    return {
        "mode": os.getenv("HF_SPACE_MODE", "public_demo"),
        "demo_mode": os.getenv("AURION_DEMO_MODE", "true"),
        "private_engines_disabled": os.getenv("AURION_DISABLE_PRIVATE_ENGINES", "true"),
        "build_id": BUILD_ID,
        "legal_repo": LEGAL_REPO,
        "counts": {
            "walls": len(current["walls"]),
            "walls": len(current["walls"]),
            "furniture": len(current["furniture"]),
            "pools": len(current["pools"]),
            "feedback": len(current["feedback"]),
        },
    }


@app.get("/health")
@app.get("/api/health")
def health(request: Request) -> dict[str, Any]:
    return {"status": "ok", "service": "aurion-bim-public-demo", **demo_summary(request)}


@app.post("/demo/reset")
def reset_demo(request: Request) -> dict[str, Any]:
    state_by_session[session_key(request)] = new_state()
    return {"ok": True, "reset": True, "demo": demo_summary(request)}


@app.get("/aurion-runtime-config.js")
def runtime_config() -> Response:
    script = (
        "window.__AURION_RUNTIME_CONFIG__ = Object.assign({}, "
        "window.__AURION_RUNTIME_CONFIG__ || {}, "
        "{apiBaseUrl:'', runtimeMode:'public_demo', desktopMode:false});\n"
    )
    return Response(script, media_type="application/javascript")


@app.get("/catalog/items")
@app.get("/catalog/marketplace")
def catalog_items(discipline: str = "", q: str = "") -> dict[str, Any]:
    return catalog_response(discipline, q)


@app.get("/vesta/library/catalog")
def vesta_library_catalog() -> dict[str, Any]:
    return {"items": catalog_response("vesta")["items"], "count": 1}


@app.get("/vesta/library/placements")
def vesta_library_placements() -> dict[str, Any]:
    return {"items": [], "count": 0}


@app.get("/licensing/status")
def licensing_status() -> dict[str, Any]:
    return {
        "tenant_id": "public-demo",
        "shell": {
            "license_mode": "public_demo",
            "trial_active": True,
            "entitlements": {"vesta": True, "lares": True, "naiade": True},
        },
        "legal_repo": LEGAL_REPO,
    }


@app.post("/licensing/session/validate")
@app.post("/licensing/session/start")
@app.post("/licensing/trial/start")
@app.post("/licensing/entitlement/check")
def licensing_ok() -> dict[str, Any]:
    return {"valid": True, "ok": True, "mode": "public_demo"}


@app.get("/vesta/walls")
def get_walls(request: Request) -> dict[str, Any]:
    return {"items": demo_state(request)["walls"]}


@app.post("/vesta/walls")
async def create_wall(request: Request) -> dict[str, Any]:
    current = demo_state(request)
    item = created_item("WALL", "walls", await request.json(), current)
    current["walls"].append(item)
    return {"item": item}


@app.delete("/vesta/walls/{item_id}")
def delete_wall(item_id: str, request: Request) -> dict[str, Any]:
    delete_by_id(demo_state(request), "walls", item_id)
    return {"ok": True}


@app.get("/lares/furniture")
def get_furniture(request: Request) -> dict[str, Any]:
    current = demo_state(request)
    return {"furniture": current["furniture"], "items": current["furniture"]}


@app.post("/lares/furniture")
async def create_furniture(request: Request) -> dict[str, Any]:
    current = demo_state(request)
    item = created_item("FURNITURE", "furniture", await request.json(), current)
    current["furniture"].append(item)
    return {"item": item}


@app.delete("/lares/{path:path}")
def delete_lares(path: str, request: Request) -> dict[str, Any]:
    delete_by_id(demo_state(request), "furniture", path.split("/")[-1])
    return {"ok": True}


@app.get("/lares/ergonomics")
def lares_ergonomics() -> dict[str, Any]:
    return {"analyses": []}


@app.get("/naiade/pools")
def get_pools(request: Request) -> dict[str, Any]:
    return {"items": demo_state(request)["pools"]}


@app.post("/naiade/pools")
async def create_pool(request: Request) -> dict[str, Any]:
    current = demo_state(request)
    item = created_item("POOL", "pools", await request.json(), current)
    current["pools"].append(item)
    return {"item": item}


@app.get("/naiade/spas")
def get_spas(request: Request) -> dict[str, Any]:
    return {"items": demo_state(request)["spas"]}


@app.get("/naiade/water-features")
def get_water_features(request: Request) -> dict[str, Any]:
    return {"items": demo_state(request)["water_features"]}


@app.get("/naiade/water/summary")
def naiade_summary(request: Request) -> dict[str, Any]:
    current = demo_state(request)
    return {"counts": {"pools": len(current["pools"]), "spas": 0, "water_features": 0}, "quantities": {}}


@app.delete("/naiade/{path:path}")
def delete_naiade(path: str, request: Request) -> dict[str, Any]:
    current = demo_state(request)
    item_id = path.split("/")[-1]
    for bucket in ["pools", "spas", "water_features"]:
        delete_by_id(current, bucket, item_id)
    return {"ok": True}


@app.get("/topos/terrain")
def get_terrain(request: Request) -> dict[str, Any]:
    current = demo_state(request)
    return {"terrain": current["terrain"], "items": current["terrain"]}


@app.get("/topos/excavation")
def get_excavation(request: Request) -> dict[str, Any]:
    current = demo_state(request)
    return {"plans": current["excavation"], "items": current["excavation"]}


@app.post("/feedback")
async def feedback(request: Request) -> dict[str, Any]:
    payload = await request.json()
    demo_state(request)["feedback"].append(payload)
    return {"ok": True, "forwarding_configured": bool(FEEDBACK_ENDPOINT)}


@app.get("/feedback")
def feedback_status(request: Request) -> dict[str, Any]:
    return {"count": len(demo_state(request)["feedback"]), "forwarding_configured": bool(FEEDBACK_ENDPOINT)}


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
async def fallback(path: str, request: Request) -> Response:
    demo_asset_path = ROOT / path
    if request.method == "GET" and path.startswith("assets/demo/") and demo_asset_path.is_file():
        return FileResponse(demo_asset_path)

    static_path = DIST / path
    if request.method == "GET" and path and static_path.is_file():
        return FileResponse(static_path)

    if request.method == "GET" and (path.endswith("summary") or "summary" in path):
        return JSONResponse({"counts": {}, "quantities": {}, "demo": demo_summary(request)})
    if request.method == "GET" and "collaboration" in path:
        return JSONResponse({"active_users": [], "locks": []})
    if request.method == "GET" and "coordination" in path:
        return JSONResponse({"clashes": [], "metrics": {}})
    if request.method == "GET" and "reviews" in path:
        return JSONResponse({"comments": [], "approvals": []})
    if request.method == "GET" and "propagation" in path:
        return JSONResponse({"relationships": [], "relationship_count": 0})
    if request.method == "GET" and path.startswith(("projects", "templates", "registry", "system", "engines")):
        return JSONResponse({"items": [], "count": 0, "demo": demo_summary(request)})
    if request.method != "GET":
        return JSONResponse({"ok": True, "demo": demo_summary(request)})

    index = DIST / "index.html"
    html = index.read_text(encoding="utf-8")
    injection = '<script src="/assets/demo/demo-feedback.js"></script>'
    if injection not in html:
        html = html.replace("</body>", f"{injection}</body>")
    return HTMLResponse(html)


app.mount("/assets/demo", StaticFiles(directory=ROOT / "assets" / "demo"), name="demo_assets")

if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")
    app.mount("/branding", StaticFiles(directory=DIST / "branding"), name="branding")
    if (DIST / "examples").exists():
        app.mount("/examples", StaticFiles(directory=DIST / "examples"), name="examples")
    if (DIST / "samples").exists():
        app.mount("/samples", StaticFiles(directory=DIST / "samples"), name="samples")

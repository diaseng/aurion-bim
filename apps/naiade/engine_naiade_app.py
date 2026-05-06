from __future__ import annotations

from contextlib import asynccontextmanager
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))

from common.engine_module_utils import (
    _delete_item,
    _find_item,
    _list_items,
    _upsert_item,
    now_iso as _now_iso,
)
from aurion_core import (
    artifacts_dir,
    engine_root,
    ensure_dirs,
    find_job,
    jobs_dir,
    jobs_root,
    write_job,
    JOB_STATUS_QUEUED,
    JOB_STATUS_DONE,
    JOB_STATUSES,
    log,
)

ENGINE_NAME = "naiade"
VERSION = "1.1.0"

ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)
POOLS_FILE = ENGINE_DIR / "pools.json"
SPAS_FILE = ENGINE_DIR / "spas.json"
WATER_FEATURES_FILE = ENGINE_DIR / "water_features.json"

NETUNO_DIR = engine_root("netuno")
NETUNO_PUMPS_FILE = NETUNO_DIR / "pumps.json"
NETUNO_CONNECTIONS_FILE = NETUNO_DIR / "connections.json"

JUPITER_DIR = engine_root("jupiter")
JUPITER_LIGHTS_FILE = JUPITER_DIR / "lights.json"
JUPITER_PANELS_FILE = JUPITER_DIR / "panels.json"
JUPITER_SPDA_FILE = JUPITER_DIR / "spda.json"


class PoolSpec(BaseModel):
    id: str
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    length_m: float = 8.0
    width_m: float = 3.0
    depth_m: float = 1.4
    pool_type: str = "rectangular_pool"
    finish: str = "tile"
    deck_integration: Optional[str] = None
    waterproofing_hint: Optional[str] = None
    safety_hint: Optional[str] = None
    hydraulic_hook_id: Optional[str] = None
    electrical_hook_id: Optional[str] = None
    hydraulic_hooks: List[str] = Field(default_factory=list)
    electrical_hooks: List[str] = Field(default_factory=list)
    saturno_category: str = "pools"
    water_leisure_zone: Optional[str] = None
    maintenance_hint: Optional[str] = None
    rotation_deg: float = 0.0
    catalog: Optional[Dict[str, Any]] = None


class SpaSpec(BaseModel):
    id: str
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    diameter_m: float = 2.4
    depth_m: float = 0.9
    seats: int = 6
    spa_type: str = "heated_spa"
    deck_integration: Optional[str] = None
    waterproofing_hint: Optional[str] = None
    hydraulic_hook_id: Optional[str] = None
    electrical_hook_id: Optional[str] = None
    hydraulic_hooks: List[str] = Field(default_factory=list)
    electrical_hooks: List[str] = Field(default_factory=list)
    saturno_category: str = "spa"
    water_leisure_zone: Optional[str] = None
    maintenance_hint: Optional[str] = None
    rotation_deg: float = 0.0
    catalog: Optional[Dict[str, Any]] = None


class WaterFeatureSpec(BaseModel):
    id: str
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    length_m: float = 6.0
    width_m: float = 4.0
    depth_m: float = 0.5
    kind: str = "lake"
    deck_integration: Optional[str] = None
    waterproofing_hint: Optional[str] = None
    landscape_role: Optional[str] = None
    hydraulic_hook_id: Optional[str] = None
    electrical_hook_id: Optional[str] = None
    hydraulic_hooks: List[str] = Field(default_factory=list)
    electrical_hooks: List[str] = Field(default_factory=list)
    saturno_category: str = "water_feature"
    water_leisure_zone: Optional[str] = None
    maintenance_hint: Optional[str] = None
    rotation_deg: float = 0.0
    catalog: Optional[Dict[str, Any]] = None


class SubmitJobIn(BaseModel):
    kind: str = "noop"
    data: Optional[Dict[str, Any]] = None


PoolSpec.model_rebuild()
SpaSpec.model_rebuild()
WaterFeatureSpec.model_rebuild()
SubmitJobIn.model_rebuild()


def _list_queued_jobs() -> List[str]:
    q = jobs_dir(ENGINE_NAME, JOB_STATUS_QUEUED)
    if not q.exists():
        return []
    return [p.stem for p in q.glob("*.json")]


def _routes_with_methods() -> List[str]:
    routes: List[str] = []
    for route in app.router.routes:
        path = getattr(route, "path", None)
        methods = getattr(route, "methods", None)
        if not path:
            continue
        method_str = ",".join(sorted(methods)) if methods else ""
        routes.append(f"{path} ({method_str})")
    return routes


def _pool_volume(item: Dict[str, Any]) -> float:
    return (
        float(item.get("length_m", 0.0))
        * float(item.get("width_m", 0.0))
        * float(item.get("depth_m", 0.0))
    )


def _spa_volume(item: Dict[str, Any]) -> float:
    radius = float(item.get("diameter_m", 0.0)) * 0.5
    return 3.141592653589793 * radius * radius * float(item.get("depth_m", 0.0))


app = FastAPI(title=f"Aurion {ENGINE_NAME.title()} Engine", version=VERSION)


def init_dirs():
    ensure_dirs(*[jobs_dir(ENGINE_NAME, s) for s in JOB_STATUSES])
    ensure_dirs(ARTIFACTS_DIR)
    log(f"[{ENGINE_NAME.upper()}] initialized: data_dir={ENGINE_DIR}")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_dirs()
    yield


app.router.lifespan_context = lifespan


@app.get("/capabilities")
async def capabilities():
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "routes": _routes_with_methods(),
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


@app.get(f"/{ENGINE_NAME}/health")
async def health():
    return {"ok": True, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/capabilities")
async def engine_capabilities():
    return await capabilities()


@app.get(f"/{ENGINE_NAME}/version")
async def version():
    return {"service": f"engine_{ENGINE_NAME}", "version": VERSION, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/info")
async def info():
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
        "jobs_dir": str(JOBS_ROOT),
    }


@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(inp: SubmitJobIn):
    job_id = str(uuid.uuid4())
    job: Dict[str, Any] = {
        "job_id": job_id,
        "status": JOB_STATUS_QUEUED,
        "created_at": _now_iso(),
        "kind": inp.kind,
        "data": inp.data or {},
    }
    write_job(ENGINE_NAME, job_id, job, status=JOB_STATUS_QUEUED)
    log(f"[{ENGINE_NAME.upper()}] queued job: {job_id}")
    return {"ok": True, "job_id": job_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
async def get_job(job_id: str):
    result = find_job(ENGINE_NAME, job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="job not found")
    status, _, job = result
    job["status"] = status
    if status != JOB_STATUS_DONE:
        job.pop("manifest", None)
    return job


@app.get(f"/{ENGINE_NAME}/jobs/queue")
async def get_queue():
    queued = _list_queued_jobs()
    return {"queued_jobs": queued, "count": len(queued), "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/pools")
async def list_pools():
    items = _list_items(POOLS_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/pools")
async def create_pool(spec: PoolSpec):
    out = _upsert_item(POOLS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/pools/{{pool_id}}")
async def get_pool(pool_id: str):
    item = _find_item(POOLS_FILE, pool_id)
    if not item:
        raise HTTPException(status_code=404, detail="pool not found")
    return item


@app.put(f"/{ENGINE_NAME}/pools/{{pool_id}}")
async def update_pool(pool_id: str, spec: PoolSpec):
    payload = spec.model_dump()
    payload["id"] = pool_id
    out = _upsert_item(POOLS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/pools/{{pool_id}}")
async def delete_pool(pool_id: str):
    ok = _delete_item(POOLS_FILE, pool_id)
    if not ok:
        raise HTTPException(status_code=404, detail="pool not found")
    return {"ok": True, "deleted": True, "id": pool_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/spas")
async def list_spas():
    items = _list_items(SPAS_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/spas")
async def create_spa(spec: SpaSpec):
    out = _upsert_item(SPAS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/spas/{{spa_id}}")
async def get_spa(spa_id: str):
    item = _find_item(SPAS_FILE, spa_id)
    if not item:
        raise HTTPException(status_code=404, detail="spa not found")
    return item


@app.put(f"/{ENGINE_NAME}/spas/{{spa_id}}")
async def update_spa(spa_id: str, spec: SpaSpec):
    payload = spec.model_dump()
    payload["id"] = spa_id
    out = _upsert_item(SPAS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/spas/{{spa_id}}")
async def delete_spa(spa_id: str):
    ok = _delete_item(SPAS_FILE, spa_id)
    if not ok:
        raise HTTPException(status_code=404, detail="spa not found")
    return {"ok": True, "deleted": True, "id": spa_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/water-features")
async def list_water_features():
    items = _list_items(WATER_FEATURES_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/water-features")
async def create_water_feature(spec: WaterFeatureSpec):
    out = _upsert_item(WATER_FEATURES_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/water-features/{{feature_id}}")
async def get_water_feature(feature_id: str):
    item = _find_item(WATER_FEATURES_FILE, feature_id)
    if not item:
        raise HTTPException(status_code=404, detail="water feature not found")
    return item


@app.put(f"/{ENGINE_NAME}/water-features/{{feature_id}}")
async def update_water_feature(feature_id: str, spec: WaterFeatureSpec):
    payload = spec.model_dump()
    payload["id"] = feature_id
    out = _upsert_item(WATER_FEATURES_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/water-features/{{feature_id}}")
async def delete_water_feature(feature_id: str):
    ok = _delete_item(WATER_FEATURES_FILE, feature_id)
    if not ok:
        raise HTTPException(status_code=404, detail="water feature not found")
    return {"ok": True, "deleted": True, "id": feature_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/lakes")
async def list_lakes():
    items = [
        item for item in _list_items(WATER_FEATURES_FILE)
        if str(item.get("kind", "")).lower() in {"lake", "reflecting_pool", "mirror_pool"}
    ]
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/integration/infra")
async def integration_infra():
    netuno_pumps = _list_items(NETUNO_PUMPS_FILE)
    netuno_connections = _list_items(NETUNO_CONNECTIONS_FILE)
    jupiter_lights = _list_items(JUPITER_LIGHTS_FILE)
    jupiter_panels = _list_items(JUPITER_PANELS_FILE)
    jupiter_spda = _list_items(JUPITER_SPDA_FILE)

    all_items = _list_items(POOLS_FILE) + _list_items(SPAS_FILE) + _list_items(WATER_FEATURES_FILE)
    hydraulic_links = sum(1 for item in all_items if item.get("hydraulic_hook_id"))
    electrical_links = sum(1 for item in all_items if item.get("electrical_hook_id"))
    saturno_hooks = sum(1 for item in all_items if item.get("saturno_category"))

    return {
        "ok": True,
        "hooks": {
            "netuno": {
                "available": True,
                "pumps": len(netuno_pumps),
                "connections": len(netuno_connections),
                "linked_items": hydraulic_links,
            },
            "jupiter": {
                "available": True,
                "lights": len(jupiter_lights),
                "panels": len(jupiter_panels),
                "spda": len(jupiter_spda),
                "linked_items": electrical_links,
            },
            "saturno": {
                "available": True,
                "linked_items": saturno_hooks,
                "strategy": "metadata_only_safe_hook",
            },
        },
        "ts": _now_iso(),
    }


@app.get(f"/{ENGINE_NAME}/water/summary")
async def water_summary():
    pools = _list_items(POOLS_FILE)
    spas = _list_items(SPAS_FILE)
    water_features = _list_items(WATER_FEATURES_FILE)

    feature_volume = sum(_pool_volume(item) for item in water_features)

    return {
        "ok": True,
        "counts": {
            "pools": len(pools),
            "spas": len(spas),
            "water_features": len(water_features),
        },
        "quantities": {
            "pool_volume_m3": round(sum(_pool_volume(item) for item in pools), 6),
            "spa_volume_m3": round(sum(_spa_volume(item) for item in spas), 6),
            "water_feature_volume_m3": round(feature_volume, 6),
        },
        "ts": _now_iso(),
    }

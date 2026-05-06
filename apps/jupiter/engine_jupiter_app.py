from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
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
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUSES,
    log,
)

ENGINE_NAME = "jupiter"
VERSION = "1.1.0"

ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)
CONDUITS_FILE = ENGINE_DIR / "conduits.json"
CABLES_FILE = ENGINE_DIR / "cables.json"
PANELS_FILE = ENGINE_DIR / "panels.json"
OUTLETS_FILE = ENGINE_DIR / "outlets.json"
LIGHTS_FILE = ENGINE_DIR / "lights.json"
SPDA_FILE = ENGINE_DIR / "spda.json"

NAIADE_DIR = engine_root("naiade")
NAIADE_POOLS_FILE = NAIADE_DIR / "pools.json"
NAIADE_SPAS_FILE = NAIADE_DIR / "spas.json"
NAIADE_WATER_FEATURES_FILE = NAIADE_DIR / "water_features.json"


class ConduitSpec(BaseModel):
    id: str
    level_id: str = "L1"
    start: List[float] = Field(default_factory=lambda: [0.0, 0.0, 2.6])
    end: List[float] = Field(default_factory=lambda: [3.0, 0.0, 2.6])
    diameter_mm: float = 25.0
    material: str = "pvc"
    circuit: str = "C1"


class CableSpec(BaseModel):
    id: str
    level_id: str = "L1"
    start: List[float] = Field(default_factory=lambda: [0.0, 0.0, 2.6])
    end: List[float] = Field(default_factory=lambda: [3.0, 0.0, 2.6])
    section_mm2: float = 2.5
    material: str = "copper"
    circuit: str = "C1"


class PanelSpec(BaseModel):
    id: str
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 1.5])
    phases: int = 3
    breakers: int = 12
    voltage_v: float = 220.0
    panel_type: str = "distribution"


class OutletSpec(BaseModel):
    id: str
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.3])
    power_w: float = 100.0
    voltage_v: float = 127.0
    outlet_type: str = "general"


class LightSpec(BaseModel):
    id: str
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 2.8])
    power_w: float = 18.0
    luminous_flux_lm: float = 1600.0
    light_type: str = "led_panel"


class SPDASpec(BaseModel):
    id: str
    level_id: str = "ROOF"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 6.0])
    height_m: float = 1.5
    protection_radius_m: float = 10.0
    conductor_section_mm2: float = 50.0
    spda_type: str = "franklin_rod"


ConduitSpec.model_rebuild()
CableSpec.model_rebuild()
PanelSpec.model_rebuild()
OutletSpec.model_rebuild()
LightSpec.model_rebuild()
SPDASpec.model_rebuild()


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


def _segment_length(item: Dict[str, Any]) -> float:
    start = item.get("start") or [0.0, 0.0, 0.0]
    end = item.get("end") or [0.0, 0.0, 0.0]
    if len(start) < 3 or len(end) < 3:
        return 0.0
    dx = float(end[0]) - float(start[0])
    dy = float(end[1]) - float(start[1])
    dz = float(end[2]) - float(start[2])
    return (dx * dx + dy * dy + dz * dz) ** 0.5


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


class SubmitJobIn(BaseModel):
    kind: str = "noop"
    data: Optional[Dict[str, Any]] = None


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


@app.get(f"/{ENGINE_NAME}/conduits")
async def list_conduits():
    items = _list_items(CONDUITS_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/conduits")
async def create_conduit(spec: ConduitSpec):
    out = _upsert_item(CONDUITS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/conduits/{{conduit_id}}")
async def get_conduit(conduit_id: str):
    item = _find_item(CONDUITS_FILE, conduit_id)
    if not item:
        raise HTTPException(status_code=404, detail="conduit not found")
    return item


@app.put(f"/{ENGINE_NAME}/conduits/{{conduit_id}}")
async def update_conduit(conduit_id: str, spec: ConduitSpec):
    payload = spec.model_dump()
    payload["id"] = conduit_id
    out = _upsert_item(CONDUITS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/conduits/{{conduit_id}}")
async def delete_conduit(conduit_id: str):
    ok = _delete_item(CONDUITS_FILE, conduit_id)
    if not ok:
        raise HTTPException(status_code=404, detail="conduit not found")
    return {"ok": True, "deleted": True, "id": conduit_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/cables")
async def list_cables():
    items = _list_items(CABLES_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/cables")
async def create_cable(spec: CableSpec):
    out = _upsert_item(CABLES_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/cables/{{cable_id}}")
async def get_cable(cable_id: str):
    item = _find_item(CABLES_FILE, cable_id)
    if not item:
        raise HTTPException(status_code=404, detail="cable not found")
    return item


@app.put(f"/{ENGINE_NAME}/cables/{{cable_id}}")
async def update_cable(cable_id: str, spec: CableSpec):
    payload = spec.model_dump()
    payload["id"] = cable_id
    out = _upsert_item(CABLES_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/cables/{{cable_id}}")
async def delete_cable(cable_id: str):
    ok = _delete_item(CABLES_FILE, cable_id)
    if not ok:
        raise HTTPException(status_code=404, detail="cable not found")
    return {"ok": True, "deleted": True, "id": cable_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/panels")
async def list_panels():
    items = _list_items(PANELS_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/panels")
async def create_panel(spec: PanelSpec):
    out = _upsert_item(PANELS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/panels/{{panel_id}}")
async def get_panel(panel_id: str):
    item = _find_item(PANELS_FILE, panel_id)
    if not item:
        raise HTTPException(status_code=404, detail="panel not found")
    return item


@app.put(f"/{ENGINE_NAME}/panels/{{panel_id}}")
async def update_panel(panel_id: str, spec: PanelSpec):
    payload = spec.model_dump()
    payload["id"] = panel_id
    out = _upsert_item(PANELS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/panels/{{panel_id}}")
async def delete_panel(panel_id: str):
    ok = _delete_item(PANELS_FILE, panel_id)
    if not ok:
        raise HTTPException(status_code=404, detail="panel not found")
    return {"ok": True, "deleted": True, "id": panel_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/outlets")
async def list_outlets():
    items = _list_items(OUTLETS_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/outlets")
async def create_outlet(spec: OutletSpec):
    out = _upsert_item(OUTLETS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/outlets/{{outlet_id}}")
async def get_outlet(outlet_id: str):
    item = _find_item(OUTLETS_FILE, outlet_id)
    if not item:
        raise HTTPException(status_code=404, detail="outlet not found")
    return item


@app.put(f"/{ENGINE_NAME}/outlets/{{outlet_id}}")
async def update_outlet(outlet_id: str, spec: OutletSpec):
    payload = spec.model_dump()
    payload["id"] = outlet_id
    out = _upsert_item(OUTLETS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/outlets/{{outlet_id}}")
async def delete_outlet(outlet_id: str):
    ok = _delete_item(OUTLETS_FILE, outlet_id)
    if not ok:
        raise HTTPException(status_code=404, detail="outlet not found")
    return {"ok": True, "deleted": True, "id": outlet_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/lights")
async def list_lights():
    items = _list_items(LIGHTS_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/lights")
async def create_light(spec: LightSpec):
    out = _upsert_item(LIGHTS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/lights/{{light_id}}")
async def get_light(light_id: str):
    item = _find_item(LIGHTS_FILE, light_id)
    if not item:
        raise HTTPException(status_code=404, detail="light not found")
    return item


@app.put(f"/{ENGINE_NAME}/lights/{{light_id}}")
async def update_light(light_id: str, spec: LightSpec):
    payload = spec.model_dump()
    payload["id"] = light_id
    out = _upsert_item(LIGHTS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/lights/{{light_id}}")
async def delete_light(light_id: str):
    ok = _delete_item(LIGHTS_FILE, light_id)
    if not ok:
        raise HTTPException(status_code=404, detail="light not found")
    return {"ok": True, "deleted": True, "id": light_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/spda")
async def list_spda():
    items = _list_items(SPDA_FILE)
    return {"items": items, "count": len(items), "ts": _now_iso()}


@app.post(f"/{ENGINE_NAME}/spda")
async def create_spda(spec: SPDASpec):
    out = _upsert_item(SPDA_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/spda/{{spda_id}}")
async def get_spda(spda_id: str):
    item = _find_item(SPDA_FILE, spda_id)
    if not item:
        raise HTTPException(status_code=404, detail="spda not found")
    return item


@app.put(f"/{ENGINE_NAME}/spda/{{spda_id}}")
async def update_spda(spda_id: str, spec: SPDASpec):
    payload = spec.model_dump()
    payload["id"] = spda_id
    out = _upsert_item(SPDA_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": _now_iso()}


@app.delete(f"/{ENGINE_NAME}/spda/{{spda_id}}")
async def delete_spda(spda_id: str):
    ok = _delete_item(SPDA_FILE, spda_id)
    if not ok:
        raise HTTPException(status_code=404, detail="spda not found")
    return {"ok": True, "deleted": True, "id": spda_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/eletrodutos")
async def list_eletrodutos():
    return await list_conduits()


@app.get(f"/{ENGINE_NAME}/cabos")
async def list_cabos():
    return await list_cables()


@app.get(f"/{ENGINE_NAME}/quadros")
async def list_quadros():
    return await list_panels()


@app.get(f"/{ENGINE_NAME}/tomadas")
async def list_tomadas():
    return await list_outlets()


@app.get(f"/{ENGINE_NAME}/luminarias")
async def list_luminarias():
    return await list_lights()


@app.get(f"/{ENGINE_NAME}/integration/water_areas")
async def integration_water_areas():
    pools = _list_items(NAIADE_POOLS_FILE)
    spas = _list_items(NAIADE_SPAS_FILE)
    water_features = _list_items(NAIADE_WATER_FEATURES_FILE)
    lights = _list_items(LIGHTS_FILE)
    spda_items = _list_items(SPDA_FILE)

    return {
        "ok": True,
        "linked_engine": "naiade",
        "water_areas": {
            "pools": len(pools),
            "spas": len(spas),
            "water_features": len(water_features),
        },
        "electrical_assets": {
            "lights": len(lights),
            "spda": len(spda_items),
        },
        "ts": _now_iso(),
    }


@app.get(f"/{ENGINE_NAME}/electrical/summary")
async def electrical_summary():
    conduits = _list_items(CONDUITS_FILE)
    cables = _list_items(CABLES_FILE)
    panels = _list_items(PANELS_FILE)
    outlets = _list_items(OUTLETS_FILE)
    lights = _list_items(LIGHTS_FILE)
    spda_items = _list_items(SPDA_FILE)

    return {
        "ok": True,
        "counts": {
            "conduits": len(conduits),
            "cables": len(cables),
            "panels": len(panels),
            "outlets": len(outlets),
            "lights": len(lights),
            "spda": len(spda_items),
        },
        "quantities": {
            "conduit_length_m": round(sum(_segment_length(item) for item in conduits), 6),
            "cable_length_m": round(sum(_segment_length(item) for item in cables), 6),
            "installed_power_w": round(
                sum(float(item.get("power_w", 0.0)) for item in outlets)
                + sum(float(item.get("power_w", 0.0)) for item in lights),
                6,
            ),
            "panel_breakers": sum(int(item.get("breakers", 0)) for item in panels),
        },
        "ts": _now_iso(),
    }

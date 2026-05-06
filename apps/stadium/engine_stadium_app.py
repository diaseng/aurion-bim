from __future__ import annotations

from typing import Any, Dict, List, Optional
import os
import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# import shared utils for timestamps, etc.
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))
from common.engine_module_utils import now_iso as _now_iso
from aurion_core import (
    engine_root,
    jobs_root,
    jobs_dir,
    artifacts_dir,
    ensure_dirs,
    write_job,
    find_job,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUSES,
    log,
)

# === ENGINE CONFIGURATION ===
ENGINE_NAME = "stadium"          # e.g. "vesta" or "saturno"
VERSION = "1.0.0"                # engine version string

# resolved paths
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)


def _list_queued_jobs() -> List[str]:
    """List job IDs in the queued folder."""
    q = jobs_dir(ENGINE_NAME, JOB_STATUS_QUEUED)
    if not q.exists():
        return []
    return [p.stem for p in q.glob("*.json")]


# ====================================================================
# FastAPI application
# ====================================================================

app = FastAPI(title=f"Aurion {ENGINE_NAME.title()} Engine", version=VERSION)

def init_dirs():
    """Initialize all job status directories and artifacts directory."""
    ensure_dirs(*[jobs_dir(ENGINE_NAME, s) for s in JOB_STATUSES])
    ensure_dirs(ARTIFACTS_DIR)
    log(f"[{ENGINE_NAME.upper()}] initialized: data_dir={ENGINE_DIR}")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_dirs()
    yield


app.router.lifespan_context = lifespan


# ====================================================================
# Standard endpoints (health, capabilities, info)
# ====================================================================

@app.get("/capabilities")
async def capabilities():
    """List all capabilities and routes for this engine."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "routes": [
            f"/{ENGINE_NAME}/health (GET)",
            f"/{ENGINE_NAME}/capabilities (GET)",
            f"/{ENGINE_NAME}/info (GET)",
            f"/{ENGINE_NAME}/jobs/submit (POST)",
            f"/{ENGINE_NAME}/jobs/{{job_id}} (GET)",
            f"/{ENGINE_NAME}/jobs/queue (GET)",
            f"/{ENGINE_NAME}/courts (GET, POST)",
            f"/{ENGINE_NAME}/equipment (GET, POST)",
            f"/{ENGINE_NAME}/lighting (GET, POST)",
            f"/{ENGINE_NAME}/support-zones (GET, POST)",
            f"/{ENGINE_NAME}/outdoor-assets (GET, POST)",
        ],
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


@app.get(f"/{ENGINE_NAME}/health")
async def health():
    """Health check endpoint."""
    return {"ok": True, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/capabilities")
async def engine_capabilities():
    """Engine-scoped capabilities endpoint."""
    return await capabilities()


@app.get(f"/{ENGINE_NAME}/version")
async def version():
    """Return engine version."""
    return {"service": f"engine_{ENGINE_NAME}", "version": VERSION, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/info")
async def info():
    """Return engine information and configuration."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
        "jobs_dir": str(JOBS_ROOT),
    }


# ====================================================================
# Job-related schemas and endpoints
# ====================================================================

class SubmitJobIn(BaseModel):
    kind: str = "noop"
    data: Optional[Dict[str, Any]] = None


@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(inp: SubmitJobIn):
    """Submit a new job to the queue."""
    job_id = str(uuid.uuid4())

    # Base job metadata
    job: Dict[str, Any] = {
        "job_id": job_id,
        "status": JOB_STATUS_QUEUED,
        "created_at": _now_iso(),
        "kind": inp.kind,
    }

    job_path = write_job(ENGINE_NAME, job_id, job, status=JOB_STATUS_QUEUED)
    log(f"[{ENGINE_NAME.upper()}] queued job: {job_id}")
    return {"ok": True, "job_id": job_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
async def get_job(job_id: str):
    """Get job status by ID."""
    result = find_job(ENGINE_NAME, job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="job not found")
    status, path, job = result
    job["status"] = status
    if status != JOB_STATUS_DONE:
        job.pop("manifest", None)
    return job


@app.get(f"/{ENGINE_NAME}/jobs/queue")
async def get_queue():
    """List currently queued jobs."""
    queued = _list_queued_jobs()
    return {"queued_jobs": queued, "count": len(queued), "ts": _now_iso()}


# ====================================================================
# Engine-specific routes (add below this marker)
# ====================================================================
# ROUTES

class Court(BaseModel):
    id: str
    sport_type: str  # soccer, basketball, tennis, etc.
    dimensions: List[float]  # [length, width]
    surface_type: str  # grass, synthetic, wood, etc.
    position: Optional[List[float]] = None
    court_marking: Optional[str] = None
    spectator_support: Optional[str] = None
    lighting_hook_ids: Optional[List[str]] = None
    drainage_hook_ids: Optional[List[str]] = None
    surrounding_zone: Optional[str] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None

class StadiumEquipment(BaseModel):
    id: str
    type: str  # goal, hoop, net, etc.
    position: List[float]
    dimensions: List[float]
    support_zone: Optional[str] = None
    lighting_hook_id: Optional[str] = None
    drainage_hook_id: Optional[str] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None

class LightingSystem(BaseModel):
    id: str
    type: str  # floodlight, pole, etc.
    position: List[float]
    power_watts: float
    coverage_area: float
    pole_height_m: Optional[float] = None
    lighting_hook_group: Optional[str] = None
    drainage_hook_id: Optional[str] = None
    support_zone: Optional[str] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None


class SupportZone(BaseModel):
    id: str
    name: str
    zone_type: str = "support_zone"
    points: List[List[float]]
    sport_type: Optional[str] = None
    lighting_hooks: Optional[List[str]] = None
    drainage_hooks: Optional[List[str]] = None
    maintenance_hint: Optional[str] = None
    spectator_support: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None


class OutdoorAsset(BaseModel):
    id: str
    type: str
    position: List[float]
    width_m: float
    depth_m: float
    height_m: float
    rotation_deg: float = 0.0
    support_zone: Optional[str] = None
    lighting_hook_group: Optional[str] = None
    drainage_hook_id: Optional[str] = None
    maintenance_hint: Optional[str] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None


# Explicit rebuild avoids edge cases when the module is loaded dynamically in tests.
for _model in (SubmitJobIn, Court, StadiumEquipment, LightingSystem, SupportZone, OutdoorAsset):
    _model.model_rebuild()

# In-memory storage
courts_db = {}
equipment_db = {}
lighting_db = {}
support_zones_db = {}
outdoor_assets_db = {}

@app.post(f"/{ENGINE_NAME}/courts")
async def create_court(court: Court):
    """Create a new sports court"""
    courts_db[court.id] = court.model_dump()
    return {"message": "Court created", "court": court}

@app.get(f"/{ENGINE_NAME}/courts")
async def get_courts():
    """Get all courts"""
    return {"courts": list(courts_db.values())}


@app.get(f"/{ENGINE_NAME}/courts/{{court_id}}")
async def get_court_item(court_id: str):
    court = courts_db.get(court_id)
    if not court:
        raise HTTPException(status_code=404, detail="court not found")
    return {"court": court}


@app.delete(f"/{ENGINE_NAME}/courts/{{court_id}}")
async def delete_court(court_id: str):
    if court_id not in courts_db:
        raise HTTPException(status_code=404, detail="court not found")
    courts_db.pop(court_id, None)
    return {"ok": True, "deleted": True, "id": court_id}

@app.post(f"/{ENGINE_NAME}/equipment")
async def create_equipment(equipment: StadiumEquipment):
    """Create stadium equipment"""
    equipment_db[equipment.id] = equipment.model_dump()
    return {"message": "Equipment created", "equipment": equipment}

@app.get(f"/{ENGINE_NAME}/equipment")
async def get_equipment():
    """Get all equipment"""
    return {"equipment": list(equipment_db.values())}


@app.get(f"/{ENGINE_NAME}/equipment/{{equipment_id}}")
async def get_equipment_item(equipment_id: str):
    equipment = equipment_db.get(equipment_id)
    if not equipment:
        raise HTTPException(status_code=404, detail="equipment not found")
    return {"equipment": equipment}


@app.delete(f"/{ENGINE_NAME}/equipment/{{equipment_id}}")
async def delete_equipment(equipment_id: str):
    if equipment_id not in equipment_db:
        raise HTTPException(status_code=404, detail="equipment not found")
    equipment_db.pop(equipment_id, None)
    return {"ok": True, "deleted": True, "id": equipment_id}

@app.post(f"/{ENGINE_NAME}/lighting")
async def create_lighting(lighting: LightingSystem):
    """Create lighting system"""
    lighting_db[lighting.id] = lighting.model_dump()
    return {"message": "Lighting system created", "lighting": lighting}

@app.get(f"/{ENGINE_NAME}/lighting")
async def get_lighting():
    """Get all lighting systems"""
    return {"lighting": list(lighting_db.values())}


@app.get(f"/{ENGINE_NAME}/lighting/{{lighting_id}}")
async def get_lighting_item(lighting_id: str):
    lighting = lighting_db.get(lighting_id)
    if not lighting:
        raise HTTPException(status_code=404, detail="lighting system not found")
    return {"lighting": lighting}


@app.delete(f"/{ENGINE_NAME}/lighting/{{lighting_id}}")
async def delete_lighting(lighting_id: str):
    if lighting_id not in lighting_db:
        raise HTTPException(status_code=404, detail="lighting system not found")
    lighting_db.pop(lighting_id, None)
    return {"ok": True, "deleted": True, "id": lighting_id}


@app.post(f"/{ENGINE_NAME}/support-zones")
async def create_support_zone(zone: SupportZone):
    support_zones_db[zone.id] = zone.model_dump()
    return {"ok": True, "item": zone}


@app.get(f"/{ENGINE_NAME}/support-zones")
async def get_support_zones():
    return {"items": list(support_zones_db.values()), "count": len(support_zones_db)}


@app.get(f"/{ENGINE_NAME}/support-zones/{{zone_id}}")
async def get_support_zone_item(zone_id: str):
    zone = support_zones_db.get(zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="support zone not found")
    return {"item": zone}


@app.delete(f"/{ENGINE_NAME}/support-zones/{{zone_id}}")
async def delete_support_zone(zone_id: str):
    if zone_id not in support_zones_db:
        raise HTTPException(status_code=404, detail="support zone not found")
    support_zones_db.pop(zone_id, None)
    return {"ok": True, "deleted": True, "id": zone_id}


@app.post(f"/{ENGINE_NAME}/outdoor-assets")
async def create_outdoor_asset(asset: OutdoorAsset):
    outdoor_assets_db[asset.id] = asset.model_dump()
    return {"ok": True, "item": asset}


@app.get(f"/{ENGINE_NAME}/outdoor-assets")
async def get_outdoor_assets():
    return {"items": list(outdoor_assets_db.values()), "count": len(outdoor_assets_db)}


@app.get(f"/{ENGINE_NAME}/outdoor-assets/{{asset_id}}")
async def get_outdoor_asset_item(asset_id: str):
    asset = outdoor_assets_db.get(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="outdoor asset not found")
    return {"item": asset}


@app.delete(f"/{ENGINE_NAME}/outdoor-assets/{{asset_id}}")
async def delete_outdoor_asset(asset_id: str):
    if asset_id not in outdoor_assets_db:
        raise HTTPException(status_code=404, detail="outdoor asset not found")
    outdoor_assets_db.pop(asset_id, None)
    return {"ok": True, "deleted": True, "id": asset_id}

# Update capabilities
@app.get("/capabilities")
async def capabilities():
    """List all capabilities and routes for this engine."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "routes": [
            f"/{ENGINE_NAME}/health (GET)",
            f"/{ENGINE_NAME}/capabilities (GET)",
            f"/{ENGINE_NAME}/info (GET)",
            f"/{ENGINE_NAME}/jobs/submit (POST)",
            f"/{ENGINE_NAME}/jobs/{{job_id}} (GET)",
            f"/{ENGINE_NAME}/jobs/queue (GET)",
            f"/{ENGINE_NAME}/courts (GET, POST)",
            f"/{ENGINE_NAME}/equipment (GET, POST)",
            f"/{ENGINE_NAME}/lighting (GET, POST)",
            f"/{ENGINE_NAME}/support-zones (GET, POST)",
            f"/{ENGINE_NAME}/outdoor-assets (GET, POST)",
        ],
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


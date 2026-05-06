from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional
import os
import json
import uuid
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
ENGINE_NAME = "flora"          # e.g. "vesta" or "saturno"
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
            f"/{ENGINE_NAME}/plants (GET, POST)",
            f"/{ENGINE_NAME}/irrigation (GET, POST)",
            f"/{ENGINE_NAME}/terrain (GET, POST)",
            f"/{ENGINE_NAME}/zones (GET, POST)",
            f"/{ENGINE_NAME}/hardscape (GET, POST)",
            f"/{ENGINE_NAME}/furniture (GET, POST)",
            f"/{ENGINE_NAME}/plant-database (GET, POST)",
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

class Plant(BaseModel):
    id: str
    species: str
    position: List[float]
    height: float
    canopy_radius: float
    zone_id: Optional[str] = None
    species_group: Optional[str] = None
    biome: Optional[str] = None
    maintenance_hint: Optional[str] = None
    shading_hint: Optional[str] = None
    native: Optional[bool] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None

class IrrigationSystem(BaseModel):
    id: str
    type: str
    coverage_area: float
    flow_rate: float
    zone_id: Optional[str] = None
    network_type: Optional[str] = None
    schedule_hint: Optional[str] = None
    maintenance_hint: Optional[str] = None
    permeability_hint: Optional[str] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None

class TerrainElement(BaseModel):
    id: str
    type: str
    area: float
    thickness: float
    zone_id: Optional[str] = None
    preset: Optional[str] = None
    permeability_class: Optional[str] = None
    maintenance_hint: Optional[str] = None
    shading_hint: Optional[str] = None
    drainage_role: Optional[str] = None
    hardscape_family: Optional[str] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None


class PlantingZone(BaseModel):
    id: str
    name: str
    zone_type: str = "planting_zone"
    points: List[List[float]]
    module: str = "flora"
    preset: Optional[str] = None
    maintenance_hint: Optional[str] = None
    permeability_hint: Optional[str] = None
    shading_hint: Optional[str] = None
    species_grouping: Optional[str] = None
    irrigation_hint: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None


class HardscapeAsset(BaseModel):
    id: str
    type: str
    position: List[float]
    width_m: float
    depth_m: float
    height_m: float = 0.12
    rotation_deg: float = 0.0
    zone_id: Optional[str] = None
    group_id: Optional[str] = None
    align_to_terrain: bool = True
    maintenance_hint: Optional[str] = None
    permeability_hint: Optional[str] = None
    shading_hint: Optional[str] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None


class OutdoorFurniture(BaseModel):
    id: str
    type: str
    position: List[float]
    width_m: float
    depth_m: float
    height_m: float
    rotation_deg: float = 0.0
    zone_id: Optional[str] = None
    group_id: Optional[str] = None
    maintenance_hint: Optional[str] = None
    sinapi_code: Optional[str] = None
    catalog: Optional[Dict[str, Any]] = None


# Explicit rebuild avoids edge cases when the module is loaded dynamically in tests.
for _model in (SubmitJobIn, Plant, IrrigationSystem, TerrainElement, PlantingZone, HardscapeAsset, OutdoorFurniture):
    _model.model_rebuild()

# In-memory storage
plants_db = {}
irrigation_db = {}
terrain_db = {}
zones_db = {}
hardscape_db = {}
furniture_db = {}

from apps.flora.plant_database import add_plant, get_plant, list_plants as list_plant_database

@app.post(f"/{ENGINE_NAME}/plants")
async def create_plant(plant: Plant):
    """Create a new plant"""
    plants_db[plant.id] = plant.model_dump()
    return {"message": "Plant created", "plant": plant}

@app.get(f"/{ENGINE_NAME}/plants")
async def get_plants():
    """Get all plants"""
    return {"plants": list(plants_db.values())}


@app.get(f"/{ENGINE_NAME}/plants/{{plant_id}}")
async def get_plant_item(plant_id: str):
    plant = plants_db.get(plant_id)
    if not plant:
        raise HTTPException(status_code=404, detail="plant not found")
    return {"plant": plant}


@app.delete(f"/{ENGINE_NAME}/plants/{{plant_id}}")
async def delete_plant(plant_id: str):
    if plant_id not in plants_db:
        raise HTTPException(status_code=404, detail="plant not found")
    plants_db.pop(plant_id, None)
    return {"ok": True, "deleted": True, "id": plant_id}

@app.post(f"/{ENGINE_NAME}/irrigation")
async def create_irrigation(system: IrrigationSystem):
    """Create irrigation system"""
    irrigation_db[system.id] = system.model_dump()
    return {"message": "Irrigation system created", "system": system}

@app.get(f"/{ENGINE_NAME}/irrigation")
async def get_irrigation():
    """Get all irrigation systems"""
    return {"systems": list(irrigation_db.values())}


@app.get(f"/{ENGINE_NAME}/irrigation/{{system_id}}")
async def get_irrigation_item(system_id: str):
    system = irrigation_db.get(system_id)
    if not system:
        raise HTTPException(status_code=404, detail="irrigation system not found")
    return {"system": system}


@app.delete(f"/{ENGINE_NAME}/irrigation/{{system_id}}")
async def delete_irrigation(system_id: str):
    if system_id not in irrigation_db:
        raise HTTPException(status_code=404, detail="irrigation system not found")
    irrigation_db.pop(system_id, None)
    return {"ok": True, "deleted": True, "id": system_id}

@app.post(f"/{ENGINE_NAME}/terrain")
async def create_terrain(element: TerrainElement):
    """Create terrain element"""
    terrain_db[element.id] = element.model_dump()
    return {"message": "Terrain element created", "element": element}

@app.get(f"/{ENGINE_NAME}/terrain")
async def get_terrain():
    """Get all terrain elements"""
    return {"elements": list(terrain_db.values())}


@app.get(f"/{ENGINE_NAME}/terrain/{{element_id}}")
async def get_terrain_item(element_id: str):
    element = terrain_db.get(element_id)
    if not element:
        raise HTTPException(status_code=404, detail="terrain element not found")
    return {"element": element}


@app.delete(f"/{ENGINE_NAME}/terrain/{{element_id}}")
async def delete_terrain(element_id: str):
    if element_id not in terrain_db:
        raise HTTPException(status_code=404, detail="terrain element not found")
    terrain_db.pop(element_id, None)
    return {"ok": True, "deleted": True, "id": element_id}


@app.post(f"/{ENGINE_NAME}/zones")
async def create_zone(zone: PlantingZone):
    zones_db[zone.id] = zone.model_dump()
    return {"ok": True, "zone": zone}


@app.get(f"/{ENGINE_NAME}/zones")
async def get_zones():
    return {"items": list(zones_db.values()), "count": len(zones_db)}


@app.get(f"/{ENGINE_NAME}/zones/{{zone_id}}")
async def get_zone_item(zone_id: str):
    zone = zones_db.get(zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="zone not found")
    return {"item": zone}


@app.delete(f"/{ENGINE_NAME}/zones/{{zone_id}}")
async def delete_zone(zone_id: str):
    if zone_id not in zones_db:
        raise HTTPException(status_code=404, detail="zone not found")
    zones_db.pop(zone_id, None)
    return {"ok": True, "deleted": True, "id": zone_id}


@app.post(f"/{ENGINE_NAME}/hardscape")
async def create_hardscape(asset: HardscapeAsset):
    hardscape_db[asset.id] = asset.model_dump()
    return {"ok": True, "item": asset}


@app.get(f"/{ENGINE_NAME}/hardscape")
async def get_hardscape():
    return {"items": list(hardscape_db.values()), "count": len(hardscape_db)}


@app.get(f"/{ENGINE_NAME}/hardscape/{{asset_id}}")
async def get_hardscape_item(asset_id: str):
    asset = hardscape_db.get(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail="hardscape asset not found")
    return {"item": asset}


@app.delete(f"/{ENGINE_NAME}/hardscape/{{asset_id}}")
async def delete_hardscape(asset_id: str):
    if asset_id not in hardscape_db:
        raise HTTPException(status_code=404, detail="hardscape asset not found")
    hardscape_db.pop(asset_id, None)
    return {"ok": True, "deleted": True, "id": asset_id}


@app.post(f"/{ENGINE_NAME}/furniture")
async def create_furniture(item: OutdoorFurniture):
    furniture_db[item.id] = item.model_dump()
    return {"ok": True, "item": item}


@app.get(f"/{ENGINE_NAME}/furniture")
async def get_furniture():
    return {"items": list(furniture_db.values()), "count": len(furniture_db)}


@app.get(f"/{ENGINE_NAME}/furniture/{{item_id}}")
async def get_furniture_item(item_id: str):
    item = furniture_db.get(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="furniture item not found")
    return {"item": item}


@app.delete(f"/{ENGINE_NAME}/furniture/{{item_id}}")
async def delete_furniture(item_id: str):
    if item_id not in furniture_db:
        raise HTTPException(status_code=404, detail="furniture item not found")
    furniture_db.pop(item_id, None)
    return {"ok": True, "deleted": True, "id": item_id}

@app.get(f"/{ENGINE_NAME}/plant-database")
async def get_plant_database():
    """Return the flora plant species database."""
    plants = list_plant_database()
    return {"ok": True, "ts": _now_iso(), "plants": plants, "count": len(plants)}

@app.get(f"/{ENGINE_NAME}/plant-database/{{plant_id}}")
async def get_plant_database_item(plant_id: str):
    plant = get_plant(plant_id)
    if not plant:
        raise HTTPException(status_code=404, detail="plant not found")
    return {"ok": True, "plant": plant}

@app.post(f"/{ENGINE_NAME}/plant-database")
async def post_plant_database_item(payload: Dict[str, Any]):
    plant = add_plant(payload)
    return {"ok": True, "plant": plant}

# Update capabilities to include new routes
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
            f"/{ENGINE_NAME}/plants (GET, POST)",
            f"/{ENGINE_NAME}/irrigation (GET, POST)",
            f"/{ENGINE_NAME}/terrain (GET, POST)",
            f"/{ENGINE_NAME}/zones (GET, POST)",
            f"/{ENGINE_NAME}/hardscape (GET, POST)",
            f"/{ENGINE_NAME}/furniture (GET, POST)",
            f"/{ENGINE_NAME}/plant-database (GET, POST)",
            f"/{ENGINE_NAME}/plant-database/{{plant_id}} (GET)",
        ],
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


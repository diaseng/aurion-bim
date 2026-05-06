from __future__ import annotations

from typing import Any, Dict, List, Optional
import time
import os
import json
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query, Response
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

# Topos providers (phase 1)
from apps.topos.osm_provider import query_osm_context
from apps.topos.tile_provider import fetch_tile
from apps.topos.terrain_provider import generate_terrain_mesh
from apps.topos.environment_detection import EnvironmentDetectIn, detect_environment
from apps.topos.site_orientation import (
    SiteFacadeAxisIn,
    SiteTrueNorthIn,
    build_solar_report,
    get_shadow_context_preview,
    set_facade_axis,
    set_true_north,
)
from apps.core.demo_metrics import record_demo_metric, summarize_demo_metrics

# === ENGINE CONFIGURATION ===
ENGINE_NAME = "topos"          # e.g. "vesta" or "saturno"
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
# Topos: GEO / OSM / Tiles / Terrain
# ====================================================================

@app.get(f"/{ENGINE_NAME}/osm/context")
async def get_osm_context(
    lat: float = Query(..., description="Center latitude"),
    lon: float = Query(..., description="Center longitude"),
    radius: float = Query(500.0, description="Search radius in meters"),
    force_refresh: bool = Query(False, description="Force refresh from OSM even if cached"),
):
    """Return OSM context layers (roads/buildings/landuse/water)."""
    started_at = time.perf_counter()
    payload = query_osm_context(lat, lon, radius, force_refresh=force_refresh)
    record_demo_metric(
        "geo_osm_context",
        (time.perf_counter() - started_at) * 1000.0,
        status=str(payload.get("status") or "ok"),
        context={"lat": lat, "lon": lon, "radius": radius},
    )
    return payload


@app.get(f"/{ENGINE_NAME}/map/tiles")
async def get_map_tile(
    provider: str = Query("google", description="Tile provider (bing|google)"),
    z: int = Query(..., description="Tile zoom level"),
    x: int = Query(..., description="Tile X coordinate"),
    y: int = Query(..., description="Tile Y coordinate"),
):
    """Proxy map tile requests from external tile providers."""
    content, content_type, meta = fetch_tile(provider, z, x, y)
    headers = {
        "X-Aurion-Status": str(meta.get("status") or "ok"),
    }
    if meta.get("reason"):
        headers["X-Aurion-Reason"] = str(meta["reason"])[:180]
    return Response(content=content, media_type=content_type, headers=headers)


@app.get(f"/{ENGINE_NAME}/terrain/import")
async def import_terrain(lat: float = Query(..., description="Latitude"), lon: float = Query(..., description="Longitude")):
    """Import or generate terrain data (DEMs / meshes)."""
    started_at = time.perf_counter()
    payload = generate_terrain_mesh(lat, lon)
    record_demo_metric(
        "terrain_generation",
        (time.perf_counter() - started_at) * 1000.0,
        status=str(payload.get("status") or "ok"),
        context={"lat": lat, "lon": lon},
    )
    return payload


@app.post(f"/{ENGINE_NAME}/environment/detect")
async def detect_environment_route(payload: EnvironmentDetectIn):
    """Detect trees and water bodies from satellite / bbox."""
    started_at = time.perf_counter()
    result = detect_environment(payload)
    record_demo_metric(
        "environment_detection",
        (time.perf_counter() - started_at) * 1000.0,
        status=str(result.status or "ok"),
        context={
            "has_bbox": payload.bbox is not None,
            "has_satellite_tile": payload.satellite_tile is not None,
        },
    )
    return result


@app.post(f"/{ENGINE_NAME}/site/orientation/true-north")
async def set_site_true_north(payload: SiteTrueNorthIn):
    return set_true_north(payload)


@app.post(f"/{ENGINE_NAME}/site/orientation/facade-axis")
async def set_site_facade_axis(payload: SiteFacadeAxisIn):
    return set_facade_axis(payload)


@app.get(f"/{ENGINE_NAME}/site/context-shadow-preview")
async def get_site_context_shadow_preview(project_id: str = Query("default"), latitude: float | None = Query(None)):
    return get_shadow_context_preview(project_id, latitude=latitude)


@app.get(f"/{ENGINE_NAME}/solar/report")
async def get_topos_solar_report(project_id: str = Query("default"), latitude: float | None = Query(None)):
    return build_solar_report(project_id, latitude=latitude)


@app.get(f"/{ENGINE_NAME}/demo/metrics")
async def get_demo_metrics():
    """Return aggregated demo timings for GEO and terrain flows."""
    return summarize_demo_metrics(limit=500)


# ====================================================================
# Existing engine routes (keep below)
# ====================================================================
# ROUTES

class TerrainPoint(BaseModel):
    id: str
    position: List[float]  # [x, y, z]
    elevation: float

class TerrainMesh(BaseModel):
    id: str
    points: List[TerrainPoint]
    triangles: List[List[int]]
    area_m2: float

class ExcavationPlan(BaseModel):
    id: str
    cut_volume: float
    fill_volume: float
    net_volume: float
    sinapi_code: Optional[str] = None


# Explicit rebuild avoids edge cases when the module is loaded dynamically in tests.
for _model in (SubmitJobIn, TerrainPoint, TerrainMesh, ExcavationPlan, SiteTrueNorthIn, SiteFacadeAxisIn):
    _model.model_rebuild()

# In-memory storage
terrain_db = {}
excavation_db = {}

@app.post(f"/{ENGINE_NAME}/terrain")
async def create_terrain_mesh(mesh: TerrainMesh):
    """Create terrain mesh"""
    terrain_db[mesh.id] = mesh.model_dump()
    return {"message": "Terrain mesh created", "mesh": mesh}

@app.get(f"/{ENGINE_NAME}/terrain")
async def get_terrain():
    """Get all terrain meshes"""
    return {"terrain": list(terrain_db.values())}

@app.post(f"/{ENGINE_NAME}/excavation")
async def create_excavation_plan(plan: ExcavationPlan):
    """Create excavation plan"""
    excavation_db[plan.id] = plan.model_dump()
    return {"message": "Excavation plan created", "plan": plan}

@app.get(f"/{ENGINE_NAME}/excavation")
async def get_excavation():
    """Get all excavation plans"""
    return {"plans": list(excavation_db.values())}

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
            f"/{ENGINE_NAME}/osm/context (GET)",
            f"/{ENGINE_NAME}/map/tiles (GET)",
            f"/{ENGINE_NAME}/terrain/import (GET)",
            f"/{ENGINE_NAME}/terrain (GET, POST)",
            f"/{ENGINE_NAME}/environment/detect (POST)",
            f"/{ENGINE_NAME}/site/orientation/true-north (POST)",
            f"/{ENGINE_NAME}/site/orientation/facade-axis (POST)",
            f"/{ENGINE_NAME}/site/context-shadow-preview (GET)",
            f"/{ENGINE_NAME}/solar/report (GET)",
            f"/{ENGINE_NAME}/excavation (GET, POST)",
            f"/{ENGINE_NAME}/demo/metrics (GET)",
        ],
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


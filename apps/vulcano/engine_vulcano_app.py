"""Vulcano Engine - FastAPI application."""
from __future__ import annotations

from contextlib import asynccontextmanager
import math
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

# Shared infrastructure
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))

from apps.common.engine_base import (
    engine_root,
    artifacts_root,
    ensure_dirs,
    write_job,
    read_job,
    JOB_STATUS_QUEUED,
    log,
)
from common.engine_module_utils import (
    _delete_item,
    _find_item,
    _list_items,
    _upsert_item,
    now_iso,
)

# Local modules
from apps.vulcano.schemas import SubmitJobRequest

ENGINE_NAME = "vulcano"
VERSION = "1.1.0"

# Path initialization
ENGINE_DIR = engine_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_root(ENGINE_NAME)
COLUMNS_FILE = ENGINE_DIR / "columns.json"
BEAMS_FILE = ENGINE_DIR / "beams.json"
FOUNDATIONS_FILE = ENGINE_DIR / "foundations.json"

VESTA_DIR = engine_root("vesta")
VESTA_WALLS_FILE = VESTA_DIR / "walls.json"
VESTA_SLABS_FILE = VESTA_DIR / "slabs.json"


class ColumnSpec(BaseModel):
    id: str
    level_id: str = "L1"
    x_m: float = 0.0
    y_m: float = 0.0
    z_m: float = 0.0
    width_m: float = 0.3
    depth_m: float = 0.3
    height_m: float = 3.0
    material: str = "concrete"
    source: str = "manual"


class BeamSpec(BaseModel):
    id: str
    level_id: str = "L1"
    start: List[float] = Field(default_factory=lambda: [0.0, 0.0, 3.0])
    end: List[float] = Field(default_factory=lambda: [4.0, 0.0, 3.0])
    width_m: float = 0.25
    height_m: float = 0.45
    material: str = "concrete"
    source: str = "manual"


class FoundationSpec(BaseModel):
    id: str
    level_id: str = "L1"
    x_m: float = 0.0
    y_m: float = 0.0
    z_m: float = -0.6
    width_m: float = 1.0
    depth_m: float = 1.0
    height_m: float = 0.6
    kind: str = "isolated_footing"
    material: str = "concrete"


ColumnSpec.model_rebuild()
BeamSpec.model_rebuild()
FoundationSpec.model_rebuild()


app = FastAPI(
    title=f"Aurion {ENGINE_NAME.title()} Engine",
    version=VERSION,
    description=f"{ENGINE_NAME.title()} - Lightweight Aurion engine module",
)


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


def _beam_length(beam: Dict[str, Any]) -> float:
    start = beam.get("start") or [0.0, 0.0, 0.0]
    end = beam.get("end") or [0.0, 0.0, 0.0]
    if len(start) < 3 or len(end) < 3:
        return 0.0
    dx = float(end[0]) - float(start[0])
    dy = float(end[1]) - float(start[1])
    dz = float(end[2]) - float(start[2])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def startup_event():
    """Initialize directories on startup."""
    ensure_dirs(ENGINE_NAME)
    log(f"[{ENGINE_NAME.upper()}] initialized: data_dir={ENGINE_DIR}")


@asynccontextmanager
async def lifespan(_: FastAPI):
    startup_event()
    yield


app.router.lifespan_context = lifespan


@app.get(f"/{ENGINE_NAME}/health")
async def health():
    return {
        "status": "ok",
        "service": f"engine_{ENGINE_NAME}",
        "ts": now_iso(),
    }


@app.get(f"/{ENGINE_NAME}/capabilities")
async def capabilities():
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": now_iso(),
        "routes": _routes_with_methods(),
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(req: SubmitJobRequest):
    job_id = str(uuid.uuid4())
    job: Dict[str, Any] = {
        "job_id": job_id,
        "status": JOB_STATUS_QUEUED,
        "kind": req.kind,
        "payload": req.payload or {},
        "created_at": now_iso(),
    }
    write_job(ENGINE_NAME, job_id, job, status=JOB_STATUS_QUEUED)
    log(f"[{ENGINE_NAME.upper()}] submitted job {job_id}")
    return {"ok": True, "job_id": job_id, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
async def get_job(job_id: str):
    result = read_job(ENGINE_NAME, job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="job not found")
    status, _, job = result
    job["status"] = status
    return {"ok": True, "job_id": job_id, "status": status, "job": job, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/artifacts/{{filename}}")
async def get_artifact(filename: str):
    if ".." in filename or filename.startswith("/"):
        raise HTTPException(status_code=400, detail="invalid filename")
    artifact_path = ARTIFACTS_DIR / filename
    if not artifact_path.exists():
        raise HTTPException(status_code=404, detail="artifact not found")
    try:
        return FileResponse(artifact_path)
    except Exception as exc:
        log(f"[{ENGINE_NAME.upper()}] error serving artifact {filename}: {exc}")
        raise HTTPException(status_code=500, detail="error serving artifact")


@app.get(f"/{ENGINE_NAME}/columns")
async def list_columns():
    items = _list_items(COLUMNS_FILE)
    return {"items": items, "count": len(items), "ts": now_iso()}


@app.post(f"/{ENGINE_NAME}/columns")
async def create_column(spec: ColumnSpec):
    out = _upsert_item(COLUMNS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/columns/{{column_id}}")
async def get_column(column_id: str):
    item = _find_item(COLUMNS_FILE, column_id)
    if not item:
        raise HTTPException(status_code=404, detail="column not found")
    return item


@app.put(f"/{ENGINE_NAME}/columns/{{column_id}}")
async def update_column(column_id: str, spec: ColumnSpec):
    payload = spec.model_dump()
    payload["id"] = column_id
    out = _upsert_item(COLUMNS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": now_iso()}


@app.delete(f"/{ENGINE_NAME}/columns/{{column_id}}")
async def delete_column(column_id: str):
    ok = _delete_item(COLUMNS_FILE, column_id)
    if not ok:
        raise HTTPException(status_code=404, detail="column not found")
    return {"ok": True, "deleted": True, "id": column_id, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/beams")
async def list_beams():
    items = _list_items(BEAMS_FILE)
    return {"items": items, "count": len(items), "ts": now_iso()}


@app.post(f"/{ENGINE_NAME}/beams")
async def create_beam(spec: BeamSpec):
    out = _upsert_item(BEAMS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/beams/{{beam_id}}")
async def get_beam(beam_id: str):
    item = _find_item(BEAMS_FILE, beam_id)
    if not item:
        raise HTTPException(status_code=404, detail="beam not found")
    return item


@app.put(f"/{ENGINE_NAME}/beams/{{beam_id}}")
async def update_beam(beam_id: str, spec: BeamSpec):
    payload = spec.model_dump()
    payload["id"] = beam_id
    out = _upsert_item(BEAMS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": now_iso()}


@app.delete(f"/{ENGINE_NAME}/beams/{{beam_id}}")
async def delete_beam(beam_id: str):
    ok = _delete_item(BEAMS_FILE, beam_id)
    if not ok:
        raise HTTPException(status_code=404, detail="beam not found")
    return {"ok": True, "deleted": True, "id": beam_id, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/foundations")
async def list_foundations():
    items = _list_items(FOUNDATIONS_FILE)
    return {"items": items, "count": len(items), "ts": now_iso()}


@app.post(f"/{ENGINE_NAME}/foundations")
async def create_foundation(spec: FoundationSpec):
    out = _upsert_item(FOUNDATIONS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/foundations/{{foundation_id}}")
async def get_foundation(foundation_id: str):
    item = _find_item(FOUNDATIONS_FILE, foundation_id)
    if not item:
        raise HTTPException(status_code=404, detail="foundation not found")
    return item


@app.put(f"/{ENGINE_NAME}/foundations/{{foundation_id}}")
async def update_foundation(foundation_id: str, spec: FoundationSpec):
    payload = spec.model_dump()
    payload["id"] = foundation_id
    out = _upsert_item(FOUNDATIONS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": now_iso()}


@app.delete(f"/{ENGINE_NAME}/foundations/{{foundation_id}}")
async def delete_foundation(foundation_id: str):
    ok = _delete_item(FOUNDATIONS_FILE, foundation_id)
    if not ok:
        raise HTTPException(status_code=404, detail="foundation not found")
    return {"ok": True, "deleted": True, "id": foundation_id, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/pilares")
async def list_pilares():
    return await list_columns()


@app.get(f"/{ENGINE_NAME}/vigas")
async def list_vigas():
    return await list_beams()


@app.get(f"/{ENGINE_NAME}/fundacoes")
async def list_fundacoes():
    return await list_foundations()


@app.get(f"/{ENGINE_NAME}/integration/vesta_geometry")
async def integration_vesta_geometry():
    walls = _list_items(VESTA_WALLS_FILE)
    slabs = _list_items(VESTA_SLABS_FILE)
    return {
        "ok": True,
        "linked_engine": "vesta",
        "geometry": {
            "walls": len(walls),
            "slabs": len(slabs),
        },
        "ts": now_iso(),
    }


@app.get(f"/{ENGINE_NAME}/structural/summary")
async def structural_summary():
    columns = _list_items(COLUMNS_FILE)
    beams = _list_items(BEAMS_FILE)
    foundations = _list_items(FOUNDATIONS_FILE)

    col_volume = sum(
        float(c.get("width_m", 0.0))
        * float(c.get("depth_m", 0.0))
        * float(c.get("height_m", 0.0))
        for c in columns
    )
    beam_volume = sum(
        _beam_length(b)
        * float(b.get("width_m", 0.0))
        * float(b.get("height_m", 0.0))
        for b in beams
    )
    foundation_volume = sum(
        float(f.get("width_m", 0.0))
        * float(f.get("depth_m", 0.0))
        * float(f.get("height_m", 0.0))
        for f in foundations
    )

    return {
        "ok": True,
        "counts": {
            "columns": len(columns),
            "beams": len(beams),
            "foundations": len(foundations),
        },
        "quantities": {
            "columns_volume_m3": round(col_volume, 6),
            "beams_volume_m3": round(beam_volume, 6),
            "foundations_volume_m3": round(foundation_volume, 6),
            "total_structural_volume_m3": round(col_volume + beam_volume + foundation_volume, 6),
        },
        "ts": now_iso(),
    }


@app.get("/")
async def root():
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "health": f"/{ENGINE_NAME}/health",
        "capabilities": f"/{ENGINE_NAME}/capabilities",
    }


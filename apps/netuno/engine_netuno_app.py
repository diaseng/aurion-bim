"""Netuno Engine - FastAPI application."""
from __future__ import annotations

from contextlib import asynccontextmanager
import math
import uuid
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import sys

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))

from apps.common.engine_base import (
    artifacts_root,
    engine_root,
    ensure_dirs,
    read_job,
    write_job,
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

from apps.netuno.schemas import SubmitJobRequest

ENGINE_NAME = "netuno"
VERSION = "1.1.0"

ENGINE_DIR = engine_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_root(ENGINE_NAME)
PIPES_FILE = ENGINE_DIR / "pipes.json"
RESERVOIRS_FILE = ENGINE_DIR / "reservoirs.json"
PUMPS_FILE = ENGINE_DIR / "pumps.json"
CONNECTIONS_FILE = ENGINE_DIR / "connections.json"

NAIADE_DIR = engine_root("naiade")
NAIADE_POOLS_FILE = NAIADE_DIR / "pools.json"
NAIADE_SPAS_FILE = NAIADE_DIR / "spas.json"
NAIADE_WATER_FEATURES_FILE = NAIADE_DIR / "water_features.json"


class PipeSpec(BaseModel):
    id: str
    level_id: str = "L1"
    start: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    end: List[float] = Field(default_factory=lambda: [3.0, 0.0, 0.0])
    diameter_mm: float = 32.0
    material: str = "pvc"
    system: str = "cold_water"
    slope_pct: float = 0.0
    source: str = "manual"


class ReservoirSpec(BaseModel):
    id: str
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    capacity_l: float = 1000.0
    width_m: float = 1.2
    depth_m: float = 1.2
    height_m: float = 1.5
    material: str = "polyethylene"
    kind: str = "upper_tank"


class PumpSpec(BaseModel):
    id: str
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    flow_rate_m3h: float = 2.0
    head_m: float = 12.0
    power_kw: float = 0.75
    pump_type: str = "centrifugal"
    material: str = "cast_iron"


class ConnectionSpec(BaseModel):
    id: str
    from_type: str
    from_id: str
    to_type: str
    to_id: str
    system: str = "cold_water"
    relation: str = "supply"


PipeSpec.model_rebuild()
ReservoirSpec.model_rebuild()
PumpSpec.model_rebuild()
ConnectionSpec.model_rebuild()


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


def _segment_length(item: Dict[str, Any]) -> float:
    start = item.get("start") or [0.0, 0.0, 0.0]
    end = item.get("end") or [0.0, 0.0, 0.0]
    if len(start) < 3 or len(end) < 3:
        return 0.0
    dx = float(end[0]) - float(start[0])
    dy = float(end[1]) - float(start[1])
    dz = float(end[2]) - float(start[2])
    return math.sqrt(dx * dx + dy * dy + dz * dz)


def startup_event():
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


@app.get(f"/{ENGINE_NAME}/pipes")
async def list_pipes():
    items = _list_items(PIPES_FILE)
    return {"items": items, "count": len(items), "ts": now_iso()}


@app.post(f"/{ENGINE_NAME}/pipes")
async def create_pipe(spec: PipeSpec):
    out = _upsert_item(PIPES_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/pipes/{{pipe_id}}")
async def get_pipe(pipe_id: str):
    item = _find_item(PIPES_FILE, pipe_id)
    if not item:
        raise HTTPException(status_code=404, detail="pipe not found")
    return item


@app.put(f"/{ENGINE_NAME}/pipes/{{pipe_id}}")
async def update_pipe(pipe_id: str, spec: PipeSpec):
    payload = spec.model_dump()
    payload["id"] = pipe_id
    out = _upsert_item(PIPES_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": now_iso()}


@app.delete(f"/{ENGINE_NAME}/pipes/{{pipe_id}}")
async def delete_pipe(pipe_id: str):
    ok = _delete_item(PIPES_FILE, pipe_id)
    if not ok:
        raise HTTPException(status_code=404, detail="pipe not found")
    return {"ok": True, "deleted": True, "id": pipe_id, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/reservoirs")
async def list_reservoirs():
    items = _list_items(RESERVOIRS_FILE)
    return {"items": items, "count": len(items), "ts": now_iso()}


@app.post(f"/{ENGINE_NAME}/reservoirs")
async def create_reservoir(spec: ReservoirSpec):
    out = _upsert_item(RESERVOIRS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/reservoirs/{{reservoir_id}}")
async def get_reservoir(reservoir_id: str):
    item = _find_item(RESERVOIRS_FILE, reservoir_id)
    if not item:
        raise HTTPException(status_code=404, detail="reservoir not found")
    return item


@app.put(f"/{ENGINE_NAME}/reservoirs/{{reservoir_id}}")
async def update_reservoir(reservoir_id: str, spec: ReservoirSpec):
    payload = spec.model_dump()
    payload["id"] = reservoir_id
    out = _upsert_item(RESERVOIRS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": now_iso()}


@app.delete(f"/{ENGINE_NAME}/reservoirs/{{reservoir_id}}")
async def delete_reservoir(reservoir_id: str):
    ok = _delete_item(RESERVOIRS_FILE, reservoir_id)
    if not ok:
        raise HTTPException(status_code=404, detail="reservoir not found")
    return {"ok": True, "deleted": True, "id": reservoir_id, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/pumps")
async def list_pumps():
    items = _list_items(PUMPS_FILE)
    return {"items": items, "count": len(items), "ts": now_iso()}


@app.post(f"/{ENGINE_NAME}/pumps")
async def create_pump(spec: PumpSpec):
    out = _upsert_item(PUMPS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/pumps/{{pump_id}}")
async def get_pump(pump_id: str):
    item = _find_item(PUMPS_FILE, pump_id)
    if not item:
        raise HTTPException(status_code=404, detail="pump not found")
    return item


@app.put(f"/{ENGINE_NAME}/pumps/{{pump_id}}")
async def update_pump(pump_id: str, spec: PumpSpec):
    payload = spec.model_dump()
    payload["id"] = pump_id
    out = _upsert_item(PUMPS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": now_iso()}


@app.delete(f"/{ENGINE_NAME}/pumps/{{pump_id}}")
async def delete_pump(pump_id: str):
    ok = _delete_item(PUMPS_FILE, pump_id)
    if not ok:
        raise HTTPException(status_code=404, detail="pump not found")
    return {"ok": True, "deleted": True, "id": pump_id, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/connections")
async def list_connections():
    items = _list_items(CONNECTIONS_FILE)
    return {"items": items, "count": len(items), "ts": now_iso()}


@app.post(f"/{ENGINE_NAME}/connections")
async def create_connection(spec: ConnectionSpec):
    out = _upsert_item(CONNECTIONS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/connections/{{connection_id}}")
async def get_connection(connection_id: str):
    item = _find_item(CONNECTIONS_FILE, connection_id)
    if not item:
        raise HTTPException(status_code=404, detail="connection not found")
    return item


@app.put(f"/{ENGINE_NAME}/connections/{{connection_id}}")
async def update_connection(connection_id: str, spec: ConnectionSpec):
    payload = spec.model_dump()
    payload["id"] = connection_id
    out = _upsert_item(CONNECTIONS_FILE, payload)
    return {"ok": True, "updated": True, "item": out, "ts": now_iso()}


@app.delete(f"/{ENGINE_NAME}/connections/{{connection_id}}")
async def delete_connection(connection_id: str):
    ok = _delete_item(CONNECTIONS_FILE, connection_id)
    if not ok:
        raise HTTPException(status_code=404, detail="connection not found")
    return {"ok": True, "deleted": True, "id": connection_id, "ts": now_iso()}


@app.get(f"/{ENGINE_NAME}/tubulacoes")
async def list_tubulacoes():
    return await list_pipes()


@app.get(f"/{ENGINE_NAME}/reservatorios")
async def list_reservatorios():
    return await list_reservoirs()


@app.get(f"/{ENGINE_NAME}/bombas")
async def list_bombas():
    return await list_pumps()


@app.get(f"/{ENGINE_NAME}/conexoes")
async def list_conexoes():
    return await list_connections()


@app.get(f"/{ENGINE_NAME}/integration/water_features")
async def integration_water_features():
    pools = _list_items(NAIADE_POOLS_FILE)
    spas = _list_items(NAIADE_SPAS_FILE)
    water_features = _list_items(NAIADE_WATER_FEATURES_FILE)
    connections = _list_items(CONNECTIONS_FILE)

    linked_features = 0
    valid_targets = {
        ("pool", str(item.get("id", ""))) for item in pools
    } | {
        ("spa", str(item.get("id", ""))) for item in spas
    } | {
        (str(item.get("kind", "water_feature")), str(item.get("id", ""))) for item in water_features
    } | {
        ("water_feature", str(item.get("id", ""))) for item in water_features
    }

    for connection in connections:
        target = (str(connection.get("to_type", "")), str(connection.get("to_id", "")))
        source = (str(connection.get("from_type", "")), str(connection.get("from_id", "")))
        if target in valid_targets or source in valid_targets:
            linked_features += 1

    return {
        "ok": True,
        "linked_engine": "naiade",
        "water_features": {
            "pools": len(pools),
            "spas": len(spas),
            "water_features": len(water_features),
        },
        "netuno_links": {
            "connections_touching_water_features": linked_features,
        },
        "ts": now_iso(),
    }


@app.get(f"/{ENGINE_NAME}/hydraulic/summary")
async def hydraulic_summary():
    pipes = _list_items(PIPES_FILE)
    reservoirs = _list_items(RESERVOIRS_FILE)
    pumps = _list_items(PUMPS_FILE)
    connections = _list_items(CONNECTIONS_FILE)

    pipe_length = sum(_segment_length(pipe) for pipe in pipes)
    reservoir_capacity = sum(float(item.get("capacity_l", 0.0)) for item in reservoirs)
    pump_power = sum(float(item.get("power_kw", 0.0)) for item in pumps)

    return {
        "ok": True,
        "counts": {
            "pipes": len(pipes),
            "reservoirs": len(reservoirs),
            "pumps": len(pumps),
            "connections": len(connections),
        },
        "quantities": {
            "pipe_length_m": round(pipe_length, 6),
            "reservoir_capacity_l": round(reservoir_capacity, 6),
            "pump_power_kw": round(pump_power, 6),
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

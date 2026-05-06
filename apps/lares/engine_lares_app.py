from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional
import sys
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel


sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))
from common.engine_module_utils import now_iso as _now_iso
from aurion_core import (
    JOB_STATUSES,
    JOB_STATUS_DONE,
    JOB_STATUS_QUEUED,
    artifacts_dir,
    engine_root,
    ensure_dirs,
    find_job,
    jobs_dir,
    jobs_root,
    log,
    write_job,
)


ENGINE_NAME = "lares"
VERSION = "1.1.0"
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)


def _list_queued_jobs() -> List[str]:
    queued_dir = jobs_dir(ENGINE_NAME, JOB_STATUS_QUEUED)
    if not queued_dir.exists():
        return []
    return [path.stem for path in queued_dir.glob("*.json")]


def _safe_number(value: Any, fallback: float = 0.0) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return fallback
    return numeric if numeric == numeric else fallback


def _layout_summary(layouts: List[Dict[str, Any]]) -> Dict[str, Any]:
    occupied_area = 0.0
    available_area = 0.0
    room_names: List[str] = []
    material_palette: List[str] = []
    finish_palette: List[str] = []

    for layout in layouts:
        results = layout.get("results") if isinstance(layout.get("results"), dict) else {}
        available_area += _safe_number(results.get("layout_area_m2"), 0.0)
        occupied_area += _safe_number(results.get("occupied_area_m2"), 0.0)
        room_name = str(layout.get("space_id") or "").strip()
        if room_name:
            room_names.append(room_name)
        material = str(results.get("primary_material") or "").strip()
        if material:
            material_palette.append(material)
        finish = str(results.get("primary_finish") or "").strip()
        if finish:
            finish_palette.append(finish)

    circulation_clearance = max(0.6, (available_area - occupied_area) / max(len(layouts), 1)) if layouts else 0.0
    return {
        "count": len(layouts),
        "occupied_area_m2": round(occupied_area, 3),
        "available_area_m2": round(available_area, 3),
        "circulation_clearance_m": round(circulation_clearance, 3),
        "material_palette": sorted(set(material_palette)),
        "finish_palette": sorted(set(finish_palette)),
        "room_names": sorted(set(room_names)),
    }


def _layout_context_payload() -> Dict[str, Any]:
    layouts = list(ergonomics_db.values())
    summary = _layout_summary(layouts)
    rooms = [
        {
            "space_id": str(layout.get("space_id") or "INT_SPACE"),
            "layout_id": str(layout.get("id") or "LAYOUT"),
            "layout_type": str(layout.get("analysis_type") or "circulation"),
            "origin": list((layout.get("results") or {}).get("layout_origin") or [0.0, 0.0, 0.0]),
            "width_m": _safe_number((layout.get("results") or {}).get("layout_width_m"), 0.0),
            "depth_m": _safe_number((layout.get("results") or {}).get("layout_depth_m"), 0.0),
        }
        for layout in layouts
    ]
    return {
        "layouts": layouts,
        "furniture": list(furniture_db.values()),
        "summary": summary,
        "materials": {
            "material_palette": summary["material_palette"],
            "finish_palette": summary["finish_palette"],
        },
        "rooms": rooms,
    }


app = FastAPI(title=f"Aurion {ENGINE_NAME.title()} Engine", version=VERSION)


def init_dirs():
    ensure_dirs(*[jobs_dir(ENGINE_NAME, status) for status in JOB_STATUSES])
    ensure_dirs(ARTIFACTS_DIR)
    log(f"[{ENGINE_NAME.upper()}] initialized: data_dir={ENGINE_DIR}")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_dirs()
    yield


app.router.lifespan_context = lifespan


class SubmitJobIn(BaseModel):
    kind: str = "noop"
    data: Optional[Dict[str, Any]] = None


class Furniture(BaseModel):
    id: str
    type: str
    position: List[float]
    dimensions: List[float]
    material: str
    sinapi_code: Optional[str] = None
    finish_preset: Optional[str] = None
    finish_label: Optional[str] = None
    space_id: Optional[str] = None
    module_group: Optional[str] = None


class ErgonomicsAnalysis(BaseModel):
    id: str
    space_id: str
    analysis_type: str
    results: Dict[str, Any]
    recommendations: List[str]


for _model in (SubmitJobIn, Furniture, ErgonomicsAnalysis):
    _model.model_rebuild()


furniture_db: Dict[str, Dict[str, Any]] = {}
ergonomics_db: Dict[str, Dict[str, Any]] = {}


@app.get("/capabilities")
async def capabilities():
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
            f"/{ENGINE_NAME}/furniture (GET, POST)",
            f"/{ENGINE_NAME}/ergonomics (GET, POST)",
            f"/{ENGINE_NAME}/layouts (GET, POST)",
            f"/{ENGINE_NAME}/layout-context (GET)",
        ],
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
        "payload": inp.data or {},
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


@app.post(f"/{ENGINE_NAME}/furniture")
async def create_furniture(item: Furniture):
    payload = item.model_dump()
    payload["module_group"] = payload.get("module_group") or ("cabinetry" if "cab" in payload["type"].lower() else "furniture")
    payload["finish_label"] = payload.get("finish_label") or str(payload.get("finish_preset") or "matte").replace("_", " ").title()
    furniture_db[item.id] = payload
    return {"message": "Furniture created", "item": payload}


@app.get(f"/{ENGINE_NAME}/furniture")
async def get_furniture():
    return {"furniture": list(furniture_db.values())}


@app.delete(f"/{ENGINE_NAME}/furniture/{{item_id}}")
async def delete_furniture(item_id: str):
    if item_id not in furniture_db:
        raise HTTPException(status_code=404, detail=f"Furniture {item_id} not found")
    deleted = furniture_db.pop(item_id)
    return {"message": "Furniture removed", "item": deleted}


@app.post(f"/{ENGINE_NAME}/ergonomics")
async def create_ergonomics_analysis(analysis: ErgonomicsAnalysis):
    payload = analysis.model_dump()
    results = payload.get("results") if isinstance(payload.get("results"), dict) else {}
    results.setdefault("layout_area_m2", round(_safe_number(results.get("layout_width_m"), 0.0) * _safe_number(results.get("layout_depth_m"), 0.0), 3))
    results.setdefault("occupied_area_m2", 0.0)
    results.setdefault("primary_material", "mdf")
    results.setdefault("primary_finish", "satin")
    payload["results"] = results
    ergonomics_db[analysis.id] = payload
    return {"message": "Ergonomics analysis created", "analysis": payload}


@app.get(f"/{ENGINE_NAME}/ergonomics")
async def get_ergonomics():
    return {"analyses": list(ergonomics_db.values())}


@app.delete(f"/{ENGINE_NAME}/ergonomics/{{analysis_id}}")
async def delete_ergonomics_analysis(analysis_id: str):
    if analysis_id not in ergonomics_db:
        raise HTTPException(status_code=404, detail=f"Analysis {analysis_id} not found")
    deleted = ergonomics_db.pop(analysis_id)
    return {"message": "Ergonomics analysis removed", "analysis": deleted}


@app.post(f"/{ENGINE_NAME}/layouts")
async def create_layout(layout: ErgonomicsAnalysis):
    payload = await create_ergonomics_analysis(layout)
    return {
        "message": "Layout created",
        "layout": payload["analysis"],
        "summary": _layout_summary(list(ergonomics_db.values())),
    }


@app.get(f"/{ENGINE_NAME}/layouts")
async def get_layouts():
    return {
        "layouts": list(ergonomics_db.values()),
        "summary": _layout_summary(list(ergonomics_db.values())),
    }


@app.delete(f"/{ENGINE_NAME}/layouts/{{layout_id}}")
async def delete_layout(layout_id: str):
    if layout_id not in ergonomics_db:
        raise HTTPException(status_code=404, detail=f"Layout {layout_id} not found")
    deleted = ergonomics_db.pop(layout_id)
    return {
        "message": "Layout removed",
        "layout": deleted,
        "summary": _layout_summary(list(ergonomics_db.values())),
    }


@app.get(f"/{ENGINE_NAME}/layout-context")
async def get_layout_context():
    return _layout_context_payload()

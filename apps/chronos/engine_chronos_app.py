"""Chronos Engine - FastAPI application."""
from __future__ import annotations
from contextlib import asynccontextmanager
import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

# Shared infrastructure
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))

from apps.common.engine_base import (
    engine_root,
    jobs_root_dir,
    jobs_dir,
    artifacts_root,
    ensure_dirs,
    write_job,
    read_job,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUSES,
    log,
    list_routes,
)
from common.engine_module_utils import now_iso

# Local modules
from apps.chronos.schemas import SubmitJobRequest, JobResponse

ENGINE_NAME = "chronos"
VERSION = "1.0.0"

# Path initialization
ENGINE_DIR = engine_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_root(ENGINE_NAME)

app = FastAPI(
    title=f"Aurion {ENGINE_NAME.title()} Engine",
    version=VERSION,
    description=f"{ENGINE_NAME.title()} - Lightweight Aurion engine module"
)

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
        "ts": now_iso()
    }

@app.get(f"/{ENGINE_NAME}/capabilities")
async def capabilities():
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": now_iso(),
        "routes": [
            f"/{ENGINE_NAME}/health",
            f"/{ENGINE_NAME}/capabilities",
            f"/{ENGINE_NAME}/jobs/submit",
            f"/{ENGINE_NAME}/jobs/{{job_id}}",
            f"/{ENGINE_NAME}/artifacts/{{filename}}",
        ],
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
    if job_id == "queue":
        return await list_jobs()
    result = read_job(ENGINE_NAME, job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="job not found")
    status, path, job = result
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
    except Exception as e:
        log(f"[{ENGINE_NAME.upper()}] error serving artifact {filename}: {e}")
        raise HTTPException(status_code=500, detail="error serving artifact")

@app.get(f"/{ENGINE_NAME}/jobs/queue")
async def list_jobs(status: Optional[str] = None, limit: int = 50):
    status_dirs = [JOB_STATUS_QUEUED, JOB_STATUS_RUNNING, JOB_STATUS_DONE, JOB_STATUS_FAILED]
    if status:
        status_dirs = [status] if status in status_dirs else []

    rows = []
    for status_dir in status_dirs:
        for job_file in jobs_dir(ENGINE_NAME, status_dir).glob("*.json"):
            try:
                with open(job_file, "r", encoding="utf-8") as handle:
                    payload = json.load(handle)
                rows.append(
                    {
                        "job_id": payload.get("job_id"),
                        "status": status_dir,
                        "kind": payload.get("kind"),
                        "created_at": payload.get("created_at"),
                        "message": payload.get("message", ""),
                    }
                )
            except Exception as exc:
                log(f"[{ENGINE_NAME.upper()}] error reading queued job {job_file}: {exc}")

    rows.sort(key=lambda item: str(item.get("created_at") or ""), reverse=True)
    return {"engine": ENGINE_NAME, "jobs": rows[:limit], "total_count": len(rows)}

@app.get("/")
async def root():
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "health": f"/{ENGINE_NAME}/health",
        "capabilities": f"/{ENGINE_NAME}/capabilities",
    }

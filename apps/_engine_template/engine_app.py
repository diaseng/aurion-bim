from __future__ import annotations

from typing import Any, Dict, List
import os
import json
import uuid
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

APP_VERSION = "VERSION"
ENGINE_NAME = "ENGINE_NAME"

# Resolved paths using AURION_DATA_DIR
AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
ENGINE_DIR = AURION_DATA_DIR / ENGINE_NAME
JOBS_ROOT = ENGINE_DIR / "jobs"
ARTIFACTS_DIR = ENGINE_DIR / "artifacts"

JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_DONE = "done"
JOB_STATUS_FAILED = "failed"
JOB_STATUSES = (JOB_STATUS_QUEUED, JOB_STATUS_RUNNING, JOB_STATUS_DONE, JOB_STATUS_FAILED)

# Ensure base dirs
for p in (ENGINE_DIR, JOBS_ROOT, ARTIFACTS_DIR):
    p.mkdir(parents=True, exist_ok=True)


def _jobs_dir(status: str) -> Path:
    return JOBS_ROOT / status


def _write_job(job_id: str, data: Dict[str, Any], status: str = None) -> Path:
    if status is None:
        status = data.get("status", JOB_STATUS_QUEUED)
    if status not in JOB_STATUSES:
        raise ValueError("invalid status")
    data["status"] = status
    dest_dir = _jobs_dir(status)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{job_id}.json"
    # atomic write
    import tempfile
    with tempfile.NamedTemporaryFile(mode="w", dir=str(dest_dir), delete=False, suffix=".tmp", encoding="utf-8") as tmp:
        tmp.write(json.dumps(data, ensure_ascii=False, indent=2))
        tmp_path = tmp.name
    Path(tmp_path).replace(dest)
    return dest


def _read_job(job_id: str) -> Dict[str, Any]:
    for s in JOB_STATUSES:
        p = _jobs_dir(s) / f"{job_id}.json"
        if p.exists():
            job = json.loads(p.read_text(encoding="utf-8"))
            job["status"] = p.parent.name
            return job
    raise HTTPException(status_code=404, detail="job not found")


app = FastAPI(title=f"Engine {ENGINE_NAME}", version=APP_VERSION)


@app.get(f"/{ENGINE_NAME}/health")
async def health():
    return {"ok": True}


@app.get(f"/{ENGINE_NAME}/capabilities")
async def capabilities():
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": APP_VERSION,
        "routes": [
            f"/{ENGINE_NAME}/health (GET)",
            f"/{ENGINE_NAME}/capabilities (GET)",
            f"/{ENGINE_NAME}/jobs/submit (POST)",
            f"/{ENGINE_NAME}/jobs/{{job_id}} (GET)",
            f"/{ENGINE_NAME}/artifacts/{{filename}} (GET)",
        ],
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


class SubmitJobIn(BaseModel):
    kind: str
    spec: Dict[str, Any] | None = None
    family_id: str | None = None


@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(inp: SubmitJobIn):
    job_id = str(uuid.uuid4())
    job = {
        "job_id": job_id,
        "status": JOB_STATUS_QUEUED,
        "created_at": "",
        "kind": inp.kind,
    }
    spec = {"job_id": job_id, "kind": inp.kind, "created_at": job["created_at"]}
    # persist
    q = _jobs_dir(JOB_STATUS_QUEUED)
    q.mkdir(parents=True, exist_ok=True)
    spec_path = q / f"{job_id}.json"
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    job["payload"] = spec
    job["engine"] = ENGINE_NAME
    job["version"] = APP_VERSION
    job_path = _write_job(job_id, job, status=JOB_STATUS_QUEUED)
    return {"ok": True, "job_id": job_id}


@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
async def get_job(job_id: str):
    return _read_job(job_id)


@app.get(f"/{ENGINE_NAME}/artifacts/{{filename}}")
async def get_artifact(filename: str):
    p = ARTIFACTS_DIR / filename
    if not p.exists():
        raise HTTPException(status_code=404, detail="artifact not found")
    return p.read_bytes()

from __future__ import annotations

import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Request

from .blender_worker import run_blender_job
from .families import root_dir, spec_path, safe_load_yaml

router = APIRouter()

JOBS: Dict[str, Dict[str, Any]] = {}
LOCK = threading.Lock()

def out_dir() -> Path:
    d = root_dir() / "out" / "vesta"
    d.mkdir(parents=True, exist_ok=True)
    return d

def require_token_if_set(req: Request) -> None:
    token = os.getenv("VESTA_TOKEN", "").strip()
    if not token:
        return
    got = (req.headers.get("X-Token") or "").strip()
    if got != token:
        raise HTTPException(status_code=401, detail="Unauthorized (missing/invalid token)")

def _job_folder(family: str, job_id: str) -> Path:
    return out_dir() / family / job_id

def _set(job_id: str, **kwargs):
    with LOCK:
        job = JOBS.get(job_id)
        if job:
            job.update(kwargs)

def _get(job_id: str) -> Dict[str, Any]:
    with LOCK:
        job = JOBS.get(job_id)
        return dict(job) if job else {}

def _spawn_blender(job_id: str, family: str, spec: Dict[str, Any], overrides: Dict[str, Any]):
    try:
        _set(job_id, status="running", started_at=time.time())
        jobdir = _job_folder(family, job_id)
        jobdir.mkdir(parents=True, exist_ok=True)

        family_type = (spec.get("family_type") or spec.get("type") or family).lower()
        params = dict(spec.get("params") or {})
        # sobrescreve parâmetros com overrides do frontend
        for k, v in (overrides or {}).items():
            params[k] = v

        payload = {
            "family": family,
            "family_type": family_type,
            "params": params,
            "sinapi_code": spec.get("sinapi_code"),
            "meta": {
                "unit": "m",
                "generated_by": "vesta.blender_worker",
            }
        }

        glb_path, _ = run_blender_job(payload, jobdir)

        # manifesto padronizado
        manifest = {
            "job_id": job_id,
            "family": family,
            "status": "done",
            "artifacts": {
                "glb": str(glb_path),
                "job_log": str(jobdir / "job.log"),
            },
            "sinapi": {
                "code": spec.get("sinapi_code"),
                "unit_price": None,
                "currency": "BRL",
                "source": "saturno_stub",
            },
            "params": params,
            "timestamps": {
                "created_at": _get(job_id).get("created_at"),
                "started_at": _get(job_id).get("started_at"),
                "finished_at": time.time(),
            }
        }
        (jobdir / "manifest.json").write_text(
            __import__("json").dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
            newline="\n",
        )

        _set(job_id, status="done", finished_at=time.time(), manifest=manifest)

    except Exception as e:
        _set(job_id, status="error", finished_at=time.time(), error=str(e))

@router.post("/submit")
async def submit(req: Request) -> Dict[str, Any]:
    """
    body:
      {
        "family": "Door_SingleFlush",
        "overrides": {"width": 0.9, "height": 2.1}
      }
    """
    require_token_if_set(req)
    body = await req.json()
    family = body.get("family")
    overrides = body.get("overrides") or {}
    if not isinstance(family, str) or not family.strip():
        raise HTTPException(status_code=400, detail="Missing family")

    family = family.strip()
    sp = spec_path(family)
    if not sp.exists():
        raise HTTPException(status_code=404, detail="Family not found")

    spec = safe_load_yaml(sp)
    job_id = uuid.uuid4().hex[:12]
    created = time.time()

    with LOCK:
        JOBS[job_id] = {
            "job_id": job_id,
            "family": family,
            "status": "queued",
            "created_at": created,
            "started_at": None,
            "finished_at": None,
            "error": None,
            "manifest": None,
        }

    t = threading.Thread(target=_spawn_blender, args=(job_id, family, spec, overrides), daemon=True)
    t.start()

    return {"ok": True, "job_id": job_id, "status": "queued"}

@router.get("/{job_id}")
def job_status(job_id: str) -> Dict[str, Any]:
    job = _get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

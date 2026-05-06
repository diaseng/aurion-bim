"""Shared job persistence helpers used by engine apps and tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from .paths import ensure_dirs, jobs_dir


JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_DONE = "done"
JOB_STATUS_FAILED = "failed"
JOB_STATUSES = (
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
)


def _job_path(engine_name: str, status: str, job_id: str) -> Path:
    return jobs_dir(engine_name, status) / f"{job_id}.json"


def write_job(
    engine_name: str,
    job_id: str,
    job: Dict[str, Any],
    status: str = JOB_STATUS_QUEUED,
) -> str:
    """Persist a job JSON into the requested status bucket and return its path."""
    target_dir = jobs_dir(engine_name, status)
    ensure_dirs(target_dir)
    for known_status in JOB_STATUSES:
        candidate = _job_path(engine_name, known_status, job_id)
        if candidate.exists() and candidate.parent != target_dir:
            candidate.unlink()
    payload = dict(job)
    payload.setdefault("job_id", job_id)
    payload["status"] = status
    target_path = _job_path(engine_name, status, job_id)
    target_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return str(target_path)


def find_job(engine_name: str, job_id: str) -> Optional[Tuple[str, str, Dict[str, Any]]]:
    """Return ``(status, path, payload)`` for the first matching persisted job."""
    for status in JOB_STATUSES:
        candidate = _job_path(engine_name, status, job_id)
        if not candidate.exists():
            continue
        payload = json.loads(candidate.read_text(encoding="utf-8"))
        payload.setdefault("job_id", job_id)
        payload.setdefault("status", status)
        return status, str(candidate), payload
    return None

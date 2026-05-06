"""
aurion_core.jobs: Centralized job management for all Aurion engines.
"""
import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from aurion_core.paths import jobs_dir, ensure_dirs

# Job status constants
JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_DONE = "done"
JOB_STATUS_FAILED = "failed"
JOB_STATUSES = (JOB_STATUS_QUEUED, JOB_STATUS_RUNNING, JOB_STATUS_DONE, JOB_STATUS_FAILED)


def write_job(
    engine_name: str,
    job_id: str,
    job: Dict[str, Any],
    status: str = JOB_STATUS_QUEUED,
) -> str:
    """
    Write job metadata to disk and return the path.
    
    This function ensures the job only exists in one status folder at a time,
    removing it from other folders if needed.
    
    Args:
        engine_name: Name of the engine
        job_id: Unique job ID
        job: Job metadata dictionary
        status: Job status (default: "queued")
    
    Returns:
        str: Path to the written job file
    
    Raises:
        ValueError: If status is invalid
    """
    if status not in JOB_STATUSES:
        raise ValueError(f"Invalid job status: {status}")
    
    dest = jobs_dir(engine_name, status)
    ensure_dirs(dest)
    
    path = dest / f"{job_id}.json"
    path.write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")
    
    # Remove from other folders to prevent duplicates
    for s in JOB_STATUSES:
        if s == status:
            continue
        p = jobs_dir(engine_name, s) / f"{job_id}.json"
        if p.exists():
            p.unlink()
    
    return str(path)


def find_job(engine_name: str, job_id: str) -> Optional[Tuple[str, Path, Dict[str, Any]]]:
    """
    Find a job by ID across all status folders.
    
    Args:
        engine_name: Name of the engine
        job_id: Unique job ID
    
    Returns:
        Tuple of (status, path, job_dict) if found, None otherwise
    """
    for status in JOB_STATUSES:
        path = jobs_dir(engine_name, status) / f"{job_id}.json"
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return (status, path, data)
    
    return None

"""Shared utilities for Aurion engine modules.

This module exposes helper functions for directory management, job
persistence, and route inspection. It builds on existing
`aurion_core` functionality but provides a small, well-defined
interface that engine apps can depend on without pulling in the
entire core library.
"""
from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI

# re-export a few helpers from aurion_core to keep wrappers thin
from aurion_core.paths import (
    get_aurion_data_dir as resolve_data_dir,
    ensure_dirs as _ensure_dirs,
    engine_root,
    jobs_root,
    jobs_dir,
    artifacts_dir,
)

# re-export engine_root for convenience
__all__ = [
    "resolve_data_dir",
    "engine_root",
    "jobs_root_dir",
    "artifacts_root",
    "ensure_dirs",
    "write_job",
    "read_job",
    "JOB_STATUS_QUEUED",
    "JOB_STATUS_RUNNING",
    "JOB_STATUS_DONE",
    "JOB_STATUS_FAILED",
    "JOB_STATUSES",
    "list_routes",
    "log",
]
from aurion_core.jobs import (
    write_job as _write_job,
    find_job as _find_job,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUSES,
)
from aurion_core.logging import log


# --------------------------------------------------------------------------------
# Directory helpers
# --------------------------------------------------------------------------------

def ensure_dirs(engine_name: str) -> None:
    """Create jobs/{queued,done,failed} and artifacts directories.

    Args:
        engine_name: name of the engine (e.g. "netuno").
    """
    _ensure_dirs(jobs_dir(engine_name, JOB_STATUS_QUEUED))
    _ensure_dirs(jobs_dir(engine_name, JOB_STATUS_RUNNING))
    _ensure_dirs(jobs_dir(engine_name, JOB_STATUS_DONE))
    _ensure_dirs(jobs_dir(engine_name, JOB_STATUS_FAILED))
    _ensure_dirs(artifacts_dir(engine_name))


def jobs_root_dir(engine_name: str) -> Path:
    return jobs_root(engine_name)


def artifacts_root(engine_name: str) -> Path:
    return artifacts_dir(engine_name)


# --------------------------------------------------------------------------------
# Job helpers
# --------------------------------------------------------------------------------

def write_job(engine_name: str, job_id: str, job: Dict[str, Any], status: str = JOB_STATUS_QUEUED) -> str:
    """Persist a job and return its path.

    This is a thin wrapper around ``aurion_core.jobs.write_job``.
    """
    return _write_job(engine_name, job_id, job, status=status)


def read_job(engine_name: str, job_id: str) -> Optional[Tuple[str, str, Dict[str, Any]]]:
    """Return ``(status, path, job_dict)`` or ``None`` if not found.

    The underlying ``aurion_core.jobs.find_job`` returns a three-tuple
    ``(status, path, data)``, and many of the engine modules relied on
    unpacking all three values before the shared helper was introduced.  To
    avoid a breaking change we simply forward the original result here rather
    than dropping the path component.
    """
    res = _find_job(engine_name, job_id)
    if res is None:
        return None
    # ``res`` is (status, path, data); preserve the full tuple so callers can
    # unpack all three elements if they need the job file path for logging or
    # debugging.
    return res


def list_routes(app: FastAPI) -> List[str]:
    """Return a list of route paths defined on a FastAPI/Starlette app."""
    return [route.path for route in app.routes]

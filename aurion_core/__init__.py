"""Minimal Aurion core compatibility layer for shared path/job helpers."""

from .jobs import (
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUSES,
    find_job,
    write_job,
)
from .logging import log
from .paths import (
    artifacts_dir,
    engine_root,
    ensure_dirs,
    get_aurion_data_dir,
    jobs_dir,
    jobs_root,
)

__all__ = [
    "JOB_STATUS_DONE",
    "JOB_STATUS_FAILED",
    "JOB_STATUS_QUEUED",
    "JOB_STATUS_RUNNING",
    "JOB_STATUSES",
    "artifacts_dir",
    "engine_root",
    "ensure_dirs",
    "find_job",
    "get_aurion_data_dir",
    "jobs_dir",
    "jobs_root",
    "log",
    "write_job",
]

"""Vulcano job management (wrapper around aurion_core)."""
from aurion_core import (
    write_job,
    find_job,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUSES,
)

ENGINE_NAME = "vulcano"

__all__ = [
    "write_job",
    "find_job",
    "JOB_STATUS_QUEUED",
    "JOB_STATUS_RUNNING",
    "JOB_STATUS_DONE",
    "JOB_STATUS_FAILED",
    "JOB_STATUSES",
    "ENGINE_NAME",
]

"""Shared filesystem helpers for local Aurion runtime and tests."""

from __future__ import annotations

import os
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parent.parent


def get_aurion_data_dir() -> Path:
    """Resolve the runtime data directory, honoring the environment override."""
    configured = os.getenv("AURION_DATA_DIR", "").strip()
    data_dir = Path(configured).expanduser() if configured else ROOT_DIR / "aurion_data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir.resolve()


def ensure_dirs(*paths: os.PathLike | str) -> None:
    """Create one or more directories if they do not already exist."""
    for path in paths:
        Path(path).mkdir(parents=True, exist_ok=True)


def engine_root(engine_name: str) -> Path:
    """Return the engine data root directory."""
    return get_aurion_data_dir() / engine_name


def jobs_root(engine_name: str) -> Path:
    """Return the root job directory for an engine."""
    return engine_root(engine_name) / "jobs"


def jobs_dir(engine_name: str, status: str) -> Path:
    """Return the job directory for a given engine/status."""
    return jobs_root(engine_name) / status


def artifacts_dir(engine_name: str) -> Path:
    """Return the artifact directory for an engine."""
    return engine_root(engine_name) / "artifacts"

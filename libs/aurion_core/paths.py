"""
aurion_core.paths: Centralized path management for all Aurion engines.
"""
import os
from pathlib import Path


def get_aurion_data_dir() -> Path:
    """
    Get the AURION_DATA_DIR, with safe fallback.
    
    Returns:
        Path: Resolved AURION_DATA_DIR or fallback to ./aurion_data
    """
    env_dir = os.getenv("AURION_DATA_DIR")
    if env_dir:
        return Path(env_dir)
    # Fallback: use aurion_data in current working directory
    return Path.cwd() / "aurion_data"


def ensure_dirs(*paths) -> None:
    """
    Create directories if they don't exist.
    
    Args:
        *paths: One or more Path objects or strings
    """
    for p in paths:
        path = Path(p)
        path.mkdir(parents=True, exist_ok=True)


def engine_root(engine_name: str) -> Path:
    """
    Get the root directory for an engine.
    
    Args:
        engine_name: Name of the engine (e.g., "saturno", "apolo")
    
    Returns:
        Path: <AURION_DATA_DIR>/<engine_name>
    """
    return get_aurion_data_dir() / engine_name


def jobs_root(engine_name: str) -> Path:
    """
    Get the jobs root directory for an engine.
    
    Args:
        engine_name: Name of the engine
    
    Returns:
        Path: <engine_root>/jobs
    """
    return engine_root(engine_name) / "jobs"


def jobs_dir(engine_name: str, status: str) -> Path:
    """
    Get the directory for jobs with a given status.
    
    Args:
        engine_name: Name of the engine
        status: Job status (typically "queued", "running", "done", "failed")
    
    Returns:
        Path: <jobs_root>/<status>
    """
    return jobs_root(engine_name) / status


def artifacts_dir(engine_name: str) -> Path:
    """
    Get the artifacts directory for an engine.
    
    Args:
        engine_name: Name of the engine
    
    Returns:
        Path: <engine_root>/artifacts
    """
    return engine_root(engine_name) / "artifacts"

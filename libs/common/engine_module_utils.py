"""
Shared utilities for Aurion Engine modules.

Provides standardized JSON persistence, CRUD helpers, and response patterns
for engine modules (vesta, saturno, etc).
"""

import json
import uuid
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Literal
from dataclasses import dataclass
from datetime import datetime, timezone

from pydantic import BaseModel, Field, ValidationError


# =========================================================================
# JSON Persistence with atomic writes (no file locking for simplicity)
# =========================================================================

def _read_json(path: Path, default: Any = None) -> Any:
    """
    Read JSON from file path, returning default if file missing or invalid.
    
    Args:
        path: Path to JSON file
        default: Value to return if file doesn't exist (default: {})
    
    Returns:
        Parsed JSON, or default value
    """
    if default is None:
        default = {}
    
    if not path.exists():
        return default
    
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def _write_json(path: Path, data: Any) -> None:
    """
    Write data to JSON file with atomic semantics (create parent dirs).
    
    Args:
        path: Path to JSON file
        data: Data to serialize
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    # Use a unique temp file and retry the final replace briefly because
    # Windows can transiently lock the target while concurrent readers settle.
    temp_path = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temp_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
        last_error: Optional[Exception] = None
        for attempt in range(6):
            try:
                temp_path.replace(path)
                return
            except PermissionError as exc:
                last_error = exc
                if attempt == 5:
                    raise
                time.sleep(0.05 * (attempt + 1))
        if last_error is not None:
            raise last_error
    except Exception:
        # Clean up temp file if rename fails
        if temp_path.exists():
            try:
                temp_path.unlink()
            except Exception:
                pass
        raise


# =========================================================================
# CRUD Helpers (list/find/upsert/delete patterns)
# =========================================================================

def _list_items(path: Path) -> List[Dict[str, Any]]:
    """
    Load and parse list of items from JSON file.
    
    Expected format: {"items": [...]} or [] directly
    
    Args:
        path: Path to JSON file
        
    Returns:
        List of item dicts, or empty list if file missing/invalid
    """
    data = _read_json(path, {"items": []})
    
    # Handle both {"items": [...]} and [...] formats
    if isinstance(data, dict):
        items = data.get("items", [])
    elif isinstance(data, list):
        items = data
    else:
        items = []
    
    return items if isinstance(items, list) else []


def _find_item(path: Path, item_id: str) -> Optional[Dict[str, Any]]:
    """
    Find a single item by id in the JSON file.
    
    Args:
        path: Path to JSON file
        item_id: Value of the 'id' field to search for
        
    Returns:
        Item dict, or None if not found
    """
    for item in _list_items(path):
        if isinstance(item, dict) and item.get("id") == item_id:
            return item
    return None


def _upsert_item(
    path: Path,
    item: Dict[str, Any],
    key: str = "id"
) -> Dict[str, Any]:
    """
    Create or update an item in the JSON file.
    
    Ensures all items have canonical 'id' field in storage.
    
    Args:
        path: Path to JSON file
        item: Item dict with at least 'id' field
        key: Primary key field (default: 'id')
        
    Returns:
        The item that was stored
        
    Raises:
        ValueError: If item has no id
    """
    item_id = item.get(key) or item.get("id") or item.get("name")
    if not item_id:
        raise ValueError(f"Missing '{key}' in item")
    
    # Normalize: ensure 'id' field exists
    item = dict(item)
    item["id"] = str(item_id)
    
    # Load, update, save
    items = _list_items(path)
    out: List[Dict[str, Any]] = []
    replaced = False
    
    for it in items:
        if isinstance(it, dict) and it.get("id") == item["id"]:
            out.append(item)
            replaced = True
        else:
            out.append(it)
    
    if not replaced:
        out.append(item)
    
    _write_json(path, {"items": out})
    return item


def _delete_item(path: Path, item_id: str) -> bool:
    """
    Delete an item from the JSON file by id.
    
    Args:
        path: Path to JSON file
        item_id: Value of the 'id' field to delete
        
    Returns:
        True if item was found and deleted, False otherwise
    """
    items = _list_items(path)
    out = [
        it for it in items
        if not (isinstance(it, dict) and it.get("id") == item_id)
    ]
    removed = len(out) != len(items)
    _write_json(path, {"items": out})
    return removed


# =========================================================================
# Job Helpers
# =========================================================================

def _write_job(job_dir: Path, job_id: str, data: Dict[str, Any]) -> None:
    """
    Write job status/result to JSON file in jobs directory.
    
    Args:
        job_dir: Directory to store job files
        job_id: Unique job identifier
        data: Job data dict
    """
    job_dir.mkdir(parents=True, exist_ok=True)
    job_path = job_dir / f"{job_id}.json"
    _write_json(job_path, data)


def _read_job(job_dir: Path, job_id: str) -> Dict[str, Any]:
    """
    Read job status/result from JSON file.
    
    Args:
        job_dir: Directory where job files are stored
        job_id: Unique job identifier
        
    Returns:
        Job data dict
        
    Raises:
        FileNotFoundError: If job not found
    """
    job_path = job_dir / f"{job_id}.json"
    if not job_path.exists():
        raise FileNotFoundError(f"Job {job_id} not found")
    
    data = _read_json(job_path, {})
    if not data:
        raise FileNotFoundError(f"Job {job_id} not found or empty")
    
    return data


# =========================================================================
# Timestamp utilities
# =========================================================================

def now_iso() -> str:
    """Get current timestamp in ISO 8601 format with UTC timezone."""
    return datetime.now(timezone.utc).isoformat()


# =========================================================================
# Standard Response Models
# =========================================================================

class CRUDResponse(BaseModel):
    """Standard CRUD operation response."""
    ok: bool = True
    ts: str = Field(default_factory=now_iso)
    detail: Optional[str] = None


class ListResponse(BaseModel):
    """Standard list response."""
    items: List[Dict[str, Any]]
    count: int
    ts: str = Field(default_factory=now_iso)


class CreateResponse(BaseModel):
    """Standard create response."""
    ok: bool = True
    created: bool = True
    item: Dict[str, Any]
    ts: str = Field(default_factory=now_iso)


class UpdateResponse(BaseModel):
    """Standard update response."""
    ok: bool = True
    updated: bool = True
    item: Dict[str, Any]
    ts: str = Field(default_factory=now_iso)


class DeleteResponse(BaseModel):
    """Standard delete response."""
    ok: bool = True
    deleted: bool = True
    id: str
    ts: str = Field(default_factory=now_iso)


class HealthResponse(BaseModel):
    """Standard health check response."""
    status: str = "ok"
    service: str
    ts: str = Field(default_factory=now_iso)


class InfoResponse(BaseModel):
    """Standard info/capabilities endpoint response."""
    service: str
    version: str
    data_dir: str
    jobs_dir: str
    artifacts_dir: str
    entity_files: Dict[str, str]  # {"entity": "path/to/entity.json", ...}
    ts: str = Field(default_factory=now_iso)


class JobStatus(BaseModel):
    """Standard job status."""
    job_id: str
    status: Literal["pending", "running", "done", "error"] = "pending"
    created_at: str
    finished_at: Optional[str] = None
    kind: str
    manifest: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    
    
class SubmitJobResponse(BaseModel):
    """Standard job submission response."""
    ok: bool = True
    job_id: str
    ts: str = Field(default_factory=now_iso)


# =========================================================================
# Module Bootstrap Helpers
# =========================================================================

def ensure_module_dirs(module_name: str, base_data_dir: Path) -> Dict[str, Path]:
    """
    Create and return standardized directory structure for a module.
    
    Args:
        module_name: Name of the engine module (e.g., "vesta", "saturno")
        base_data_dir: Base data directory (usually AURION_DATA_DIR)
        
    Returns:
        Dict with keys: 'data_dir', 'jobs_dir', 'artifacts_dir'
    """
    module_dir = base_data_dir / module_name
    jobs_dir = module_dir / "jobs"
    artifacts_dir = module_dir / "artifacts"
    
    for p in (module_dir, jobs_dir, artifacts_dir):
        p.mkdir(parents=True, exist_ok=True)
    
    return {
        "data_dir": module_dir,
        "jobs_dir": jobs_dir,
        "artifacts_dir": artifacts_dir,
    }


def generate_job_id() -> str:
    """Generate a unique job ID."""
    return str(uuid.uuid4())

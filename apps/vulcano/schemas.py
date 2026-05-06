"""Vulcano schemas."""
from typing import Any, Dict, Optional
from pydantic import BaseModel


class SubmitJobRequest(BaseModel):
    """Submit job request."""
    kind: str = "noop"
    payload: Optional[Dict[str, Any]] = None


class JobResponse(BaseModel):
    """Job response."""
    ok: bool
    job_id: str
    status: Optional[str] = None
    created_at: Optional[str] = None
    kind: Optional[str] = None
    ts: str

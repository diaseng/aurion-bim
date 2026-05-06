from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class CoordinationBounds(BaseModel):
    min: List[float] = Field(default_factory=list)
    max: List[float] = Field(default_factory=list)
    center: List[float] = Field(default_factory=list)
    size: List[float] = Field(default_factory=list)
    volume: float = 0.0


class ClashRecord(BaseModel):
    clash_id: str
    project_id: str
    revision_id: str
    source_discipline: str
    target_discipline: str
    source_element_id: str
    target_element_id: str
    source_element_type: Optional[str] = None
    target_element_type: Optional[str] = None
    source_floor: Optional[str] = None
    target_floor: Optional[str] = None
    severity: str = "low"
    status: str = "open"
    message: str
    detected_at: str
    updated_at: str
    overlap_volume: float = 0.0
    overlap_ratio: float = 0.0
    source_bounds: Optional[CoordinationBounds] = None
    target_bounds: Optional[CoordinationBounds] = None
    overlap_bounds: Optional[CoordinationBounds] = None
    focus_bounds: Optional[CoordinationBounds] = None
    review_id: Optional[str] = None
    review_comment_id: Optional[str] = None
    status_note: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CoordinationState(BaseModel):
    project_id: str
    revision_id: str
    updated_at: str
    last_run_at: Optional[str] = None
    clash_count: int = 0
    status_counts: Dict[str, int] = Field(default_factory=dict)
    severity_counts: Dict[str, int] = Field(default_factory=dict)
    discipline_counts: Dict[str, int] = Field(default_factory=dict)
    snapshot_counts: Dict[str, int] = Field(default_factory=dict)
    compared_pairs: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    clashes: List[ClashRecord] = Field(default_factory=list)


class CoordinationRunRequest(BaseModel):
    requested_by: Optional[str] = None


class ClashStatusRequest(BaseModel):
    message: Optional[str] = None
    actor: Optional[str] = None
    actor_name: Optional[str] = None


class ClashReviewRequest(BaseModel):
    author: str = Field(..., min_length=1)
    author_name: Optional[str] = None
    reviewer: Optional[str] = None
    assigned_to: Optional[str] = None
    message: Optional[str] = None


for _model in (
    CoordinationBounds,
    ClashRecord,
    CoordinationState,
    CoordinationRunRequest,
    ClashStatusRequest,
    ClashReviewRequest,
):
    _model.model_rebuild()

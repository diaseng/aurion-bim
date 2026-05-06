from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .element_service import update_revision_element


router = APIRouter(tags=["revision-elements"])


class ElementUpdateRequest(BaseModel):
    element_id: str
    discipline: Optional[str] = None
    position: Optional[List[float]] = None
    dimensions: Optional[List[float]] = None
    start: Optional[List[float]] = None
    end: Optional[List[float]] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)


ElementUpdateRequest.model_rebuild()


def _handle(action):
    try:
        return action()
    except ValueError as exc:
        detail = str(exc)
        raise HTTPException(status_code=404 if "not found" in detail.lower() else 400, detail=detail) from exc


@router.post("/projects/{project_id}/revisions/{revision_id}/elements/update")
def elements_update_post(project_id: str, revision_id: str, req: ElementUpdateRequest):
    return _handle(
        lambda: update_revision_element(
            project_id,
            revision_id,
            element_id=req.element_id,
            discipline=req.discipline,
            position=req.position,
            dimensions=req.dimensions,
            start=req.start,
            end=req.end,
            parameters=req.parameters,
        )
    )

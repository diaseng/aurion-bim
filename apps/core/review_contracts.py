from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .review_state import (
    approve_review,
    assign_review,
    create_or_update_review_comment,
    get_review_summary,
    request_review_changes,
)


router = APIRouter(tags=["reviews"])


class ReviewCommentRequest(BaseModel):
    revision_id: Optional[str] = None
    discipline: Optional[str] = None
    element_id: Optional[str] = None
    author: Optional[str] = None
    author_name: Optional[str] = None
    assigned_to: Optional[str] = None
    reviewer: Optional[str] = None
    message: Optional[str] = None
    status: Optional[str] = None
    action: str = "create"
    comment_id: Optional[str] = None


class ReviewDecisionRequest(BaseModel):
    revision_id: Optional[str] = None
    discipline: Optional[str] = None
    reviewer: str = Field(..., min_length=1)
    reviewer_name: Optional[str] = None
    message: Optional[str] = None


class ReviewAssignRequest(BaseModel):
    revision_id: Optional[str] = None
    discipline: Optional[str] = None
    assigned_to: Optional[str] = None
    reviewer: Optional[str] = None
    status: Optional[str] = None


for _model in (ReviewCommentRequest, ReviewDecisionRequest, ReviewAssignRequest):
    _model.model_rebuild()


@router.get("/projects/{project_id}/reviews")
def review_summary(project_id: str):
    try:
        return get_review_summary(project_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/projects/{project_id}/reviews/comments")
def review_comment_create(project_id: str, req: ReviewCommentRequest):
    try:
        return create_or_update_review_comment(
            project_id,
            revision_id=req.revision_id,
            discipline=req.discipline,
            author=req.author,
            author_name=req.author_name,
            message=req.message,
            element_id=req.element_id,
            assigned_to=req.assigned_to,
            reviewer=req.reviewer,
            status=req.status,
            action=req.action,
            comment_id=req.comment_id,
        )
    except ValueError as exc:
        detail = str(exc)
        status_code = 404 if "not found" in detail.lower() else 400
        raise HTTPException(status_code=status_code, detail=detail) from exc


@router.post("/projects/{project_id}/reviews/approve")
def review_approve(project_id: str, req: ReviewDecisionRequest):
    try:
        return approve_review(
            project_id,
            revision_id=req.revision_id,
            discipline=req.discipline,
            reviewer=req.reviewer,
            reviewer_name=req.reviewer_name,
            message=req.message,
        )
    except ValueError as exc:
        detail = str(exc)
        status_code = 404 if "not found" in detail.lower() else 400
        raise HTTPException(status_code=status_code, detail=detail) from exc


@router.post("/projects/{project_id}/reviews/request-changes")
def review_request_changes(project_id: str, req: ReviewDecisionRequest):
    try:
        return request_review_changes(
            project_id,
            revision_id=req.revision_id,
            discipline=req.discipline,
            reviewer=req.reviewer,
            reviewer_name=req.reviewer_name,
            message=req.message,
        )
    except ValueError as exc:
        detail = str(exc)
        status_code = 404 if "not found" in detail.lower() else 400
        raise HTTPException(status_code=status_code, detail=detail) from exc


@router.post("/projects/{project_id}/reviews/assign")
def review_assign(project_id: str, req: ReviewAssignRequest):
    try:
        return assign_review(
            project_id,
            revision_id=req.revision_id,
            discipline=req.discipline,
            assigned_to=req.assigned_to,
            reviewer=req.reviewer,
            status=req.status,
        )
    except ValueError as exc:
        detail = str(exc)
        status_code = 404 if "not found" in detail.lower() else 400
        raise HTTPException(status_code=status_code, detail=detail) from exc

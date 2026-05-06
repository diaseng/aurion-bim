from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .clash_contracts import (
    ClashReviewRequest,
    ClashStatusRequest,
    CoordinationRunRequest,
)
from .clash_detection import (
    create_review_from_clash,
    load_coordination_state,
    run_coordination,
    update_clash_status,
)


router = APIRouter(tags=["coordination"])


def _handle(action):
    try:
        return action()
    except ValueError as exc:
        detail = str(exc)
        status_code = 404 if "not found" in detail.lower() else 400
        raise HTTPException(status_code=status_code, detail=detail) from exc


@router.get("/projects/{project_id}/revisions/{revision_id}/coordination/clashes")
def coordination_clashes_get(project_id: str, revision_id: str):
    return _handle(lambda: load_coordination_state(project_id, revision_id))


@router.post("/projects/{project_id}/revisions/{revision_id}/coordination/run")
def coordination_run_post(project_id: str, revision_id: str, req: CoordinationRunRequest):
    return _handle(
        lambda: run_coordination(
            project_id,
            revision_id,
            requested_by=req.requested_by,
        )
    )


@router.post("/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/resolve")
def coordination_clash_resolve(project_id: str, revision_id: str, clash_id: str, req: ClashStatusRequest):
    return _handle(
        lambda: update_clash_status(
            project_id,
            revision_id,
            clash_id,
            status="resolved",
            actor=req.actor,
            actor_name=req.actor_name,
            message=req.message,
        )
    )


@router.post("/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/ignore")
def coordination_clash_ignore(project_id: str, revision_id: str, clash_id: str, req: ClashStatusRequest):
    return _handle(
        lambda: update_clash_status(
            project_id,
            revision_id,
            clash_id,
            status="ignored",
            actor=req.actor,
            actor_name=req.actor_name,
            message=req.message,
        )
    )


@router.post("/projects/{project_id}/revisions/{revision_id}/coordination/clashes/{clash_id}/review")
def coordination_clash_review(project_id: str, revision_id: str, clash_id: str, req: ClashReviewRequest):
    return _handle(
        lambda: create_review_from_clash(
            project_id,
            revision_id,
            clash_id,
            author=req.author,
            author_name=req.author_name,
            reviewer=req.reviewer,
            assigned_to=req.assigned_to,
            message=req.message,
        )
    )

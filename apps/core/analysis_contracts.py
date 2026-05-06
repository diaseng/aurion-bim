from __future__ import annotations

from fastapi import APIRouter, HTTPException

from .analysis_service import (
    get_electrical_analysis,
    get_hydraulic_analysis,
    get_interior_analysis,
    get_structural_analysis,
)


router = APIRouter(tags=["analysis"])


def _handle(action):
    try:
        return action()
    except ValueError as exc:
        detail = str(exc)
        raise HTTPException(status_code=404 if "not found" in detail.lower() else 400, detail=detail) from exc


@router.get("/projects/{project_id}/revisions/{revision_id}/analysis/electrical")
def analysis_electrical_get(project_id: str, revision_id: str):
    return _handle(lambda: get_electrical_analysis(project_id, revision_id))


@router.get("/projects/{project_id}/revisions/{revision_id}/analysis/hydraulic")
def analysis_hydraulic_get(project_id: str, revision_id: str):
    return _handle(lambda: get_hydraulic_analysis(project_id, revision_id))


@router.get("/projects/{project_id}/revisions/{revision_id}/analysis/structural")
def analysis_structural_get(project_id: str, revision_id: str):
    return _handle(lambda: get_structural_analysis(project_id, revision_id))


@router.get("/projects/{project_id}/revisions/{revision_id}/analysis/interior")
def analysis_interior_get(project_id: str, revision_id: str):
    return _handle(lambda: get_interior_analysis(project_id, revision_id))

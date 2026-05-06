from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .collaboration_state import (
    acquire_collaboration_lock,
    get_collaboration_summary,
    leave_collaboration_session,
    release_collaboration_lock,
    upsert_collaboration_session,
)


router = APIRouter(tags=["collaboration"])


class CollaborationSessionRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    active_module: str = Field(..., min_length=1)
    user_name: Optional[str] = None
    active_element_id: Optional[str] = None


class CollaborationLockRequest(BaseModel):
    element_id: str = Field(..., min_length=1)
    user_id: str = Field(..., min_length=1)
    active_module: str = Field(..., min_length=1)
    element_type: str = "bim_element"
    user_name: Optional[str] = None


for _model in (CollaborationSessionRequest, CollaborationLockRequest):
    _model.model_rebuild()


@router.get("/projects/{project_id}/collaboration")
def collaboration_summary(project_id: str):
    return get_collaboration_summary(project_id)


@router.post("/projects/{project_id}/collaboration/session")
def collaboration_session_upsert(project_id: str, req: CollaborationSessionRequest):
    return upsert_collaboration_session(
        project_id,
        user_id=req.user_id,
        user_name=req.user_name,
        active_module=req.active_module,
        active_element_id=req.active_element_id,
    )


@router.delete("/projects/{project_id}/collaboration/session/{user_id}")
def collaboration_session_leave(project_id: str, user_id: str):
    return leave_collaboration_session(project_id, user_id)


def _acquire_lock(project_id: str, req: CollaborationLockRequest):
    payload = acquire_collaboration_lock(
        project_id,
        element_id=req.element_id,
        user_id=req.user_id,
        user_name=req.user_name,
        active_module=req.active_module,
        element_type=req.element_type,
    )
    if not payload.get("ok"):
        owner = payload.get("lock", {}).get("user_name") or payload.get("lock", {}).get("user_id") or "outro usuario"
        raise HTTPException(status_code=409, detail=f"Elemento bloqueado por {owner}")
    return payload


def _release_lock(project_id: str, element_id: str, user_id: str):
    payload = release_collaboration_lock(project_id, element_id=element_id, user_id=user_id)
    if payload.get("ok"):
        return payload
    reason = payload.get("reason")
    if reason == "lock_not_found":
        raise HTTPException(status_code=404, detail="Lock not found")
    owner = payload.get("lock", {}).get("user_name") or payload.get("lock", {}).get("user_id") or "outro usuario"
    raise HTTPException(status_code=409, detail=f"Elemento bloqueado por {owner}")


@router.post("/projects/{project_id}/collaboration/locks")
def collaboration_locks_create(project_id: str, req: CollaborationLockRequest):
    return _acquire_lock(project_id, req)


@router.post("/projects/{project_id}/collaboration/lock")
def collaboration_lock_create(project_id: str, req: CollaborationLockRequest):
    return _acquire_lock(project_id, req)


@router.delete("/projects/{project_id}/collaboration/locks/{element_id}")
def collaboration_locks_delete(project_id: str, element_id: str, user_id: str):
    return _release_lock(project_id, element_id, user_id)


@router.delete("/projects/{project_id}/collaboration/lock")
def collaboration_lock_delete(project_id: str, element_id: str, user_id: str):
    return _release_lock(project_id, element_id, user_id)

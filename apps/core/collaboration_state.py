from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from aurion_core.paths import ensure_dirs, get_aurion_data_dir

from .project_model import utc_now_iso


class CollaborationSessionState(BaseModel):
    user_id: str
    project_id: str
    active_module: str
    user_name: Optional[str] = None
    active_element_id: Optional[str] = None
    joined_at: str
    last_seen_at: str


class CollaborationLockState(BaseModel):
    element_id: str
    element_type: str = "bim_element"
    user_id: str
    active_module: str
    user_name: Optional[str] = None
    acquired_at: str
    updated_at: str


class CollaborationLastEditor(BaseModel):
    user_id: str
    edited_at: str
    active_module: str
    user_name: Optional[str] = None
    element_id: Optional[str] = None
    element_type: Optional[str] = None


class CollaborationProjectState(BaseModel):
    project_id: str
    updated_at: str
    sessions: Dict[str, CollaborationSessionState] = Field(default_factory=dict)
    locks: Dict[str, CollaborationLockState] = Field(default_factory=dict)
    last_editor: Optional[CollaborationLastEditor] = None


for _model in (
    CollaborationSessionState,
    CollaborationLockState,
    CollaborationLastEditor,
    CollaborationProjectState,
):
    _model.model_rebuild()


def _collaboration_root() -> Path:
    root = get_aurion_data_dir() / "collaboration"
    ensure_dirs(root)
    return root


def _state_path(project_id: str) -> Path:
    normalized_project_id = str(project_id or "").strip() or "default"
    return _collaboration_root() / f"{normalized_project_id}.json"


def _empty_state(project_id: str) -> CollaborationProjectState:
    return CollaborationProjectState(
        project_id=str(project_id or "").strip() or "default",
        updated_at=utc_now_iso(),
    )


def load_collaboration_state(project_id: str) -> CollaborationProjectState:
    path = _state_path(project_id)
    if not path.exists():
        return _empty_state(project_id)

    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        return CollaborationProjectState(**payload)
    except Exception:
        return _empty_state(project_id)


def save_collaboration_state(state: CollaborationProjectState) -> CollaborationProjectState:
    state.updated_at = utc_now_iso()
    path = _state_path(state.project_id)
    path.write_text(state.model_dump_json(indent=2), encoding="utf-8")
    return state


def _summary_from_state(state: CollaborationProjectState) -> Dict[str, Any]:
    active_users = sorted(
        (session.model_dump() for session in state.sessions.values()),
        key=lambda item: str(item.get("last_seen_at") or ""),
        reverse=True,
    )
    locks = sorted(
        (lock.model_dump() for lock in state.locks.values()),
        key=lambda item: str(item.get("updated_at") or ""),
        reverse=True,
    )
    return {
        "project_id": state.project_id,
        "updated_at": state.updated_at,
        "active_users": active_users,
        "active_user_count": len(active_users),
        "locks": locks,
        "lock_count": len(locks),
        "last_editor": state.last_editor.model_dump() if state.last_editor else None,
    }


def get_collaboration_summary(project_id: str) -> Dict[str, Any]:
    return _summary_from_state(load_collaboration_state(project_id))


def _touch_last_editor(
    state: CollaborationProjectState,
    *,
    user_id: str,
    active_module: str,
    user_name: Optional[str] = None,
    element_id: Optional[str] = None,
    element_type: Optional[str] = None,
) -> None:
    state.last_editor = CollaborationLastEditor(
        user_id=user_id,
        user_name=user_name,
        element_id=element_id,
        element_type=element_type,
        active_module=active_module,
        edited_at=utc_now_iso(),
    )


def _upsert_session_on_state(
    state: CollaborationProjectState,
    *,
    user_id: str,
    active_module: str,
    user_name: Optional[str] = None,
    active_element_id: Optional[str] = None,
) -> None:
    now = utc_now_iso()
    existing = state.sessions.get(user_id)
    state.sessions[user_id] = CollaborationSessionState(
        user_id=user_id,
        user_name=user_name or (existing.user_name if existing else None),
        project_id=state.project_id,
        active_module=active_module,
        active_element_id=active_element_id,
        joined_at=existing.joined_at if existing else now,
        last_seen_at=now,
    )


def upsert_collaboration_session(
    project_id: str,
    *,
    user_id: str,
    active_module: str,
    user_name: Optional[str] = None,
    active_element_id: Optional[str] = None,
) -> Dict[str, Any]:
    state = load_collaboration_state(project_id)
    existing = state.sessions.get(user_id)
    _upsert_session_on_state(
        state,
        user_id=user_id,
        active_module=active_module,
        user_name=user_name,
        active_element_id=active_element_id,
    )
    if active_element_id:
        _touch_last_editor(
            state,
            user_id=user_id,
            user_name=user_name or (existing.user_name if existing else None),
            active_module=active_module,
            element_id=active_element_id,
            element_type="bim_element",
        )
    save_collaboration_state(state)
    return _summary_from_state(state)


def leave_collaboration_session(project_id: str, user_id: str) -> Dict[str, Any]:
    state = load_collaboration_state(project_id)
    state.sessions.pop(user_id, None)
    state.locks = {
        element_id: lock
        for element_id, lock in state.locks.items()
        if lock.user_id != user_id
    }
    save_collaboration_state(state)
    return _summary_from_state(state)


def acquire_collaboration_lock(
    project_id: str,
    *,
    element_id: str,
    user_id: str,
    active_module: str,
    element_type: str = "bim_element",
    user_name: Optional[str] = None,
) -> Dict[str, Any]:
    state = load_collaboration_state(project_id)
    existing = state.locks.get(element_id)
    if existing and existing.user_id != user_id:
        return {
            "ok": False,
            "lock": existing.model_dump(),
            "summary": _summary_from_state(state),
        }

    now = utc_now_iso()
    state.locks[element_id] = CollaborationLockState(
        element_id=element_id,
        element_type=element_type or "bim_element",
        user_id=user_id,
        user_name=user_name or (existing.user_name if existing else None),
        active_module=active_module,
        acquired_at=existing.acquired_at if existing else now,
        updated_at=now,
    )
    _upsert_session_on_state(
        state,
        user_id=user_id,
        active_module=active_module,
        user_name=user_name,
        active_element_id=element_id,
    )
    _touch_last_editor(
        state,
        user_id=user_id,
        user_name=user_name or state.sessions[user_id].user_name,
        active_module=active_module,
        element_id=element_id,
        element_type=element_type or "bim_element",
    )
    save_collaboration_state(state)
    return {
        "ok": True,
        "lock": state.locks[element_id].model_dump(),
        "summary": _summary_from_state(state),
    }


def release_collaboration_lock(project_id: str, *, element_id: str, user_id: str) -> Dict[str, Any]:
    state = load_collaboration_state(project_id)
    existing = state.locks.get(element_id)
    if not existing:
        return {"ok": False, "reason": "lock_not_found", "summary": _summary_from_state(state)}
    if existing.user_id != user_id:
        return {
            "ok": False,
            "reason": "lock_owned_by_other_user",
            "lock": existing.model_dump(),
            "summary": _summary_from_state(state),
        }

    del state.locks[element_id]
    save_collaboration_state(state)
    return {"ok": True, "summary": _summary_from_state(state)}

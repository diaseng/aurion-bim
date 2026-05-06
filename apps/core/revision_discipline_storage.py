from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Set

from . import project_model as core_project_model
from . import revisions as core_revisions


def resolve_revision_context(project_id: str, revision_id: str) -> Path:
    project = core_project_model.get_project(project_id)
    if not project:
        raise ValueError(f"Project {project_id} not found")

    revision = core_revisions.get_revision(project_id, revision_id)
    if not revision:
        raise ValueError(f"Revision {revision_id} not found for project {project_id}")

    return core_revisions.get_revision_dir(project_id, revision_id)


def discipline_store_dir(project_id: str, revision_id: str) -> Path:
    revision_dir = resolve_revision_context(project_id, revision_id)
    root = revision_dir / "discipline_engines"
    root.mkdir(parents=True, exist_ok=True)
    return root


def discipline_store_path(project_id: str, revision_id: str, discipline: str) -> Path:
    normalized = str(discipline or "").strip().lower() or "unknown"
    return discipline_store_dir(project_id, revision_id) / f"{normalized}.json"


def load_discipline_store(
    project_id: str,
    revision_id: str,
    discipline: str,
    default_payload: Dict[str, Any],
) -> Dict[str, Any]:
    path = discipline_store_path(project_id, revision_id, discipline)
    if not path.exists():
        payload = dict(default_payload)
        payload["project_id"] = project_id
        payload["revision_id"] = revision_id
        payload["discipline"] = str(discipline or "").strip().lower()
        return payload

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        data = {}

    payload = dict(default_payload)
    payload.update(data if isinstance(data, dict) else {})
    payload["project_id"] = project_id
    payload["revision_id"] = revision_id
    payload["discipline"] = str(discipline or "").strip().lower()
    return payload


def save_discipline_store(
    project_id: str,
    revision_id: str,
    discipline: str,
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    path = discipline_store_path(project_id, revision_id, discipline)
    normalized = dict(payload)
    normalized["project_id"] = project_id
    normalized["revision_id"] = revision_id
    normalized["discipline"] = str(discipline or "").strip().lower()
    path.write_text(json.dumps(normalized, indent=2, ensure_ascii=False), encoding="utf-8")
    return normalized


def collect_revision_discipline_element_ids(project_id: str, revision_id: str) -> Set[str]:
    root = core_revisions.get_revision_dir(project_id, revision_id) / "discipline_engines"
    if not root.exists():
        return set()

    element_ids: Set[str] = set()
    for path in root.glob("*.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue

        element_index = payload.get("element_index")
        if not isinstance(element_index, list):
            continue

        for item in element_index:
            if not isinstance(item, dict):
                continue
            element_id = str(item.get("id") or "").strip()
            if element_id:
                element_ids.add(element_id)

    return element_ids

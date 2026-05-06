"""
Aurion BIM Core - Revision Management

Handles revision creation, tracking, and latest.json management.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from aurion_core.paths import ensure_dirs

from .contracts import Revision
from .project_model import get_project, project_manager, update_project, utc_now_iso


class RevisionManager:
    """Manages revisions for a project."""

    def __init__(self, project_id: str):
        """Initialize revision manager for a project."""
        self.project_id = project_id
        self.revisions_dir = project_manager.get_revisions_dir(project_id)
        ensure_dirs(self.revisions_dir)

    def create_revision(
        self,
        description: Optional[str] = None,
        created_by: Optional[str] = None,
        parent_revision: Optional[str] = None,
        discipline: Optional[str] = None,
        delta_payload: Optional[Dict[str, Any]] = None,
        budget_snapshot: Optional[Dict[str, Any]] = None,
        quantities: Optional[Dict[str, Any]] = None,
        sinapi_refs: Optional[List[str]] = None,
        total_cost: Optional[float] = None,
        timestamp: Optional[str] = None,
        copy_from_revision: Optional[str] = None,
    ) -> Revision:
        """
        Create a new revision.

        Args:
            description: Optional revision description
            created_by: Optional creator identifier
            parent_revision: Optional parent revision ID

        Returns:
            Created Revision instance
        """
        # Generate revision ID
        existing_revisions = self.list_revisions()
        revision_number = len(existing_revisions) + 1
        revision_id = f"r{revision_number:04d}"

        revision_timestamp = timestamp or utc_now_iso()

        # Create revision metadata
        revision = Revision(
            revision_id=revision_id,
            project_id=self.project_id,
            created_at=revision_timestamp,
            created_by=created_by,
            description=description,
            parent_revision=parent_revision,
            discipline=discipline,
            timestamp=revision_timestamp,
            delta_payload=dict(delta_payload or {}),
            budget_snapshot=budget_snapshot,
            quantities=dict(quantities or {}),
            sinapi_refs=list(sinapi_refs or []),
            total_cost=total_cost,
        )

        # Create revision directory
        revision_dir = self.revisions_dir / revision_id
        ensure_dirs(revision_dir)
        if copy_from_revision:
            self._copy_revision_state(copy_from_revision, revision_id)

        # Save revision metadata
        revision_path = revision_dir / "revision.json"
        revision_path.write_text(revision.model_dump_json(indent=2), encoding="utf-8")

        # Update latest.json
        self._update_latest(revision_id)

        project = get_project(self.project_id)
        if project:
            project.active_revision = revision_id
            if discipline and discipline not in project.disciplines:
                project.disciplines.append(discipline)
            update_project(project)

        return revision

    def _copy_revision_state(self, source_revision_id: str, target_revision_id: str) -> None:
        """Copy central model state and discipline deltas from one revision to another."""
        source_dir = self.get_revision_dir(source_revision_id)
        target_dir = self.get_revision_dir(target_revision_id)
        if not source_dir.exists():
            return

        source_central_model = source_dir / "central_model.json"
        if source_central_model.exists():
            shutil.copy2(source_central_model, target_dir / "central_model.json")

        source_disciplines = source_dir / "disciplines"
        target_disciplines = target_dir / "disciplines"
        if source_disciplines.exists():
            shutil.copytree(source_disciplines, target_disciplines, dirs_exist_ok=True)

    def get_revision(self, revision_id: str) -> Optional[Revision]:
        """
        Get revision by ID.

        Args:
            revision_id: Revision identifier

        Returns:
            Revision instance or None if not found
        """
        revision_path = self.revisions_dir / revision_id / "revision.json"

        if not revision_path.exists():
            return None

        try:
            data = json.loads(revision_path.read_text(encoding="utf-8"))
            return Revision(**data)
        except Exception:
            return None

    def list_revisions(self) -> List[Revision]:
        """
        List all revisions for this project.

        Returns:
            List of Revision instances
        """
        revisions = []

        if not self.revisions_dir.exists():
            return revisions

        for revision_dir in sorted(self.revisions_dir.iterdir()):
            if revision_dir.is_dir():
                revision_path = revision_dir / "revision.json"
                if revision_path.exists():
                    try:
                        data = json.loads(revision_path.read_text(encoding="utf-8"))
                        revisions.append(Revision(**data))
                    except Exception:
                        continue

        return revisions

    def get_latest_revision(self) -> Optional[Revision]:
        """
        Get the latest revision.

        Returns:
            Latest Revision instance or None if no revisions exist
        """
        latest_path = self.revisions_dir.parent / "latest.json"

        if not latest_path.exists():
            return None

        try:
            data = json.loads(latest_path.read_text(encoding="utf-8"))
            revision_id = data.get("revision_id")
            if revision_id:
                return self.get_revision(revision_id)
        except Exception:
            pass

        return None

    def _update_latest(self, revision_id: str) -> None:
        """
        Update latest.json with the given revision.

        Args:
            revision_id: Revision identifier
        """
        latest_path = self.revisions_dir.parent / "latest.json"

        latest_data = {
            "project_id": self.project_id,
            "revision_id": revision_id,
            "updated_at": utc_now_iso()
        }

        latest_path.write_text(json.dumps(latest_data, indent=2), encoding="utf-8")

    def get_revision_dir(self, revision_id: str) -> Path:
        """
        Get revision directory path.

        Args:
            revision_id: Revision identifier

        Returns:
            Path to revision directory
        """
        return self.revisions_dir / revision_id


def create_revision(project_id: str, description: Optional[str] = None,
                   created_by: Optional[str] = None) -> Revision:
    """Create a new revision for a project."""
    manager = RevisionManager(project_id)
    return manager.create_revision(description, created_by)


def create_revision_snapshot(
    project_id: str,
    discipline: str,
    description: Optional[str] = None,
    created_by: Optional[str] = None,
    delta_payload: Optional[Dict[str, Any]] = None,
    budget_snapshot: Optional[Dict[str, Any]] = None,
    quantities: Optional[Dict[str, Any]] = None,
    sinapi_refs: Optional[List[str]] = None,
    total_cost: Optional[float] = None,
    base_revision_id: Optional[str] = None,
    timestamp: Optional[str] = None,
) -> Revision:
    """Create a new revision inheriting the latest (or provided) revision state."""
    manager = RevisionManager(project_id)
    parent_revision = base_revision_id
    if parent_revision is None:
        latest = manager.get_latest_revision()
        parent_revision = latest.revision_id if latest else None

    description_value = description or f"{discipline} publish"
    return manager.create_revision(
        description=description_value,
        created_by=created_by,
        parent_revision=parent_revision,
        discipline=discipline,
        delta_payload=delta_payload,
        budget_snapshot=budget_snapshot,
        quantities=quantities,
        sinapi_refs=sinapi_refs,
        total_cost=total_cost,
        timestamp=timestamp,
        copy_from_revision=parent_revision,
    )


def get_revision(project_id: str, revision_id: str) -> Optional[Revision]:
    """Get revision by ID."""
    manager = RevisionManager(project_id)
    return manager.get_revision(revision_id)


def list_revisions(project_id: str) -> List[Revision]:
    """List all revisions for a project."""
    manager = RevisionManager(project_id)
    return manager.list_revisions()


def get_latest_revision(project_id: str) -> Optional[Revision]:
    """Get the latest revision for a project."""
    manager = RevisionManager(project_id)
    return manager.get_latest_revision()


def get_revision_dir(project_id: str, revision_id: str) -> Path:
    """Get revision directory path."""
    manager = RevisionManager(project_id)
    return manager.get_revision_dir(revision_id)

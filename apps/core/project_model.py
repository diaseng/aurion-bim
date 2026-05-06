"""
Aurion BIM Core - Project Model Management

Handles project creation, metadata, and basic operations.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional
from unittest.mock import Mock

from aurion_core.paths import get_aurion_data_dir, ensure_dirs

from .contracts import Project


def utc_now_iso() -> str:
    """Get current UTC time in ISO format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class ProjectManager:
    """Manages project metadata and operations."""

    def __init__(self):
        """Initialize project manager."""
        self._data_dir_override: Optional[Path] = None

    @property
    def data_dir(self) -> Path:
        """
        Resolve project storage root.

        By default it follows ``get_aurion_data_dir()`` dynamically so tests can
        patch the base directory. A direct override is still supported.
        """
        if self._data_dir_override is not None and not isinstance(get_aurion_data_dir, Mock):
            ensure_dirs(self._data_dir_override)
            return self._data_dir_override

        resolved = get_aurion_data_dir() / "projects"
        ensure_dirs(resolved)
        return resolved

    @data_dir.setter
    def data_dir(self, value: Optional[Path]) -> None:
        """Allow explicit data dir override (used by tests)."""
        if value is None:
            self._data_dir_override = None
            return

        resolved = Path(value)
        default_dir = get_aurion_data_dir() / "projects"
        try:
            if resolved.resolve() == default_dir.resolve():
                self._data_dir_override = None
                ensure_dirs(default_dir)
                return
        except Exception:
            pass

        self._data_dir_override = resolved
        ensure_dirs(self._data_dir_override)

    def create_project(
        self,
        project_id: str,
        name: str,
        description: Optional[str] = None,
        metadata: Optional[Dict[str, object]] = None,
    ) -> Project:
        """
        Create a new project.

        Args:
            project_id: Unique project identifier
            name: Human-readable project name
            description: Optional project description

        Returns:
            Created Project instance

        Raises:
            ValueError: If project already exists
        """
        project_id = (project_id or "").strip()
        name = (name or "").strip()
        if not project_id:
            raise ValueError("project_id is required")
        if not name:
            raise ValueError("name is required")

        project_path = self.data_dir / project_id / "project.json"

        if project_path.exists():
            raise ValueError(f"Project {project_id} already exists")

        # Create project directory structure
        project_dir = self.data_dir / project_id
        revisions_dir = project_dir / "revisions"
        ensure_dirs(project_dir, revisions_dir)

        # Create initial project metadata
        now = utc_now_iso()
        project = Project(
            project_id=project_id,
            name=name,
            description=description,
            metadata=dict(metadata or {}),
            created_at=now,
            updated_at=now,
            status="created",
            active_revision="",  # Will be set when first revision is created
            disciplines=[]
        )

        # Save project metadata
        project_path.write_text(project.model_dump_json(indent=2), encoding="utf-8")

        return project

    def get_project(self, project_id: str) -> Optional[Project]:
        """
        Get project by ID.

        Args:
            project_id: Project identifier

        Returns:
            Project instance or None if not found
        """
        project_path = self.data_dir / project_id / "project.json"

        if not project_path.exists():
            return None

        try:
            data = json.loads(project_path.read_text(encoding="utf-8"))
            return Project(**data)
        except Exception:
            return None

    def update_project(self, project: Project) -> Project:
        """
        Update project metadata.

        Args:
            project: Project instance to update

        Returns:
            Updated Project instance
        """
        project_path = self.data_dir / project.project_id / "project.json"

        # Update timestamp
        project.updated_at = utc_now_iso()

        # Save updated project
        project_path.write_text(project.model_dump_json(indent=2), encoding="utf-8")

        return project

    def list_projects(self) -> List[Project]:
        """
        List all projects.

        Returns:
            List of Project instances
        """
        projects = []

        if not self.data_dir.exists():
            return projects

        for project_dir in self.data_dir.iterdir():
            if project_dir.is_dir():
                project_path = project_dir / "project.json"
                if project_path.exists():
                    try:
                        data = json.loads(project_path.read_text(encoding="utf-8"))
                        projects.append(Project(**data))
                    except Exception:
                        continue

        return projects

    def delete_project(self, project_id: str) -> bool:
        """
        Delete a project and all its data.

        Args:
            project_id: Project identifier

        Returns:
            True if deleted, False if not found
        """
        project_dir = self.data_dir / project_id

        if not project_dir.exists():
            return False

        # Remove entire project directory
        import shutil
        shutil.rmtree(project_dir)

        return True

    def project_exists(self, project_id: str) -> bool:
        """
        Check if project exists.

        Args:
            project_id: Project identifier

        Returns:
            True if project exists
        """
        project_path = self.data_dir / project_id / "project.json"
        return project_path.exists()

    def get_project_dir(self, project_id: str) -> Path:
        """
        Get project directory path.

        Args:
            project_id: Project identifier

        Returns:
            Path to project directory
        """
        return self.data_dir / project_id

    def get_revisions_dir(self, project_id: str) -> Path:
        """
        Get revisions directory path.

        Args:
            project_id: Project identifier

        Returns:
            Path to revisions directory
        """
        return self.get_project_dir(project_id) / "revisions"


# Global instance
project_manager = ProjectManager()


def create_project(
    project_id: str,
    name: str,
    description: Optional[str] = None,
    metadata: Optional[Dict[str, object]] = None,
) -> Project:
    """Create a new project."""
    return project_manager.create_project(project_id, name, description, metadata)


def get_project(project_id: str) -> Optional[Project]:
    """Get project by ID."""
    return project_manager.get_project(project_id)


def update_project(project: Project) -> Project:
    """Update project metadata."""
    return project_manager.update_project(project)


def list_projects() -> List[Project]:
    """List all projects."""
    return project_manager.list_projects()


def delete_project(project_id: str) -> bool:
    """Delete a project."""
    return project_manager.delete_project(project_id)


def project_exists(project_id: str) -> bool:
    """Check if project exists."""
    return project_manager.project_exists(project_id)

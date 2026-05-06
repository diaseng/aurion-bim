"""
Tests for Aurion BIM Core - Project Model Management
"""

import json
import pytest
import tempfile
from pathlib import Path

from apps.core.project_model import (
    ProjectManager,
    project_manager,
    create_project,
    get_project,
    list_projects,
)


class TestProjectManager:
    """Test ProjectManager functionality."""

    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.manager = ProjectManager()
        # Mock the data directory
        self.manager.data_dir = self.temp_dir / "projects"

    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_create_project(self):
        """Test project creation."""
        project = self.manager.create_project("P001", "Test Project", "A test project")

        assert project.project_id == "P001"
        assert project.name == "Test Project"
        assert project.description == "A test project"
        assert project.active_revision == ""

        # Check file was created
        project_path = self.manager.data_dir / "P001" / "project.json"
        assert project_path.exists()

        # Check content
        data = json.loads(project_path.read_text())
        assert data["project_id"] == "P001"
        assert data["name"] == "Test Project"

    def test_create_duplicate_project_fails(self):
        """Test that creating duplicate project fails."""
        self.manager.create_project("P001", "Test Project")

        with pytest.raises(ValueError, match="already exists"):
            self.manager.create_project("P001", "Another Project")

    def test_get_project(self):
        """Test project retrieval."""
        created = self.manager.create_project("P001", "Test Project")

        retrieved = self.manager.get_project("P001")
        assert retrieved is not None
        assert retrieved.project_id == created.project_id
        assert retrieved.name == created.name

    def test_get_nonexistent_project(self):
        """Test retrieving nonexistent project."""
        assert self.manager.get_project("NONEXISTENT") is None

    def test_list_projects(self):
        """Test listing projects."""
        self.manager.create_project("P001", "Project 1")
        self.manager.create_project("P002", "Project 2")

        projects = self.manager.list_projects()
        assert len(projects) == 2
        project_ids = {p.project_id for p in projects}
        assert project_ids == {"P001", "P002"}

    def test_update_project(self):
        """Test project update."""
        project = self.manager.create_project("P001", "Original Name")

        project.name = "Updated Name"
        updated = self.manager.update_project(project)

        assert updated.name == "Updated Name"

        # Check persistence
        retrieved = self.manager.get_project("P001")
        assert retrieved.name == "Updated Name"

    def test_delete_project(self):
        """Test project deletion."""
        self.manager.create_project("P001", "Test Project")

        assert self.manager.delete_project("P001") is True
        assert self.manager.get_project("P001") is None
        assert self.manager.delete_project("P001") is False  # Already deleted

    def test_project_exists(self):
        """Test project existence check."""
        assert not self.manager.project_exists("P001")

        self.manager.create_project("P001", "Test Project")
        assert self.manager.project_exists("P001")


class TestProjectFunctions:
    """Test global project functions."""

    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        project_manager.data_dir = self.temp_dir / "projects"

    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        project_manager.data_dir = None
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_create_project_function(self):
        """Test create_project function."""
        project = create_project("P001_create", "Test Project")

        assert project.project_id == "P001_create"
        assert project.name == "Test Project"

    def test_get_project_function(self):
        """Test get_project function."""
        created = create_project("P001", "Test Project")
        retrieved = get_project("P001")

        assert retrieved.project_id == created.project_id

    def test_list_projects_function(self):
        """Test list_projects function."""
        create_project("P001", "Project 1")
        create_project("P002", "Project 2")

        projects = list_projects()
        assert len(projects) == 2

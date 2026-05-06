"""
Tests for Aurion BIM Core - Federation and Delta Management
"""

import json
import pytest
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch

from apps.core.contracts import (
    CentralModel, Element, DisciplineDelta, DeltaOperation,
    FederationResult
)
from apps.core.federation import FederationManager, get_federation_manager
from apps.core.project_model import create_project
from apps.core.revisions import create_revision


class TestFederationManager:
    """Test FederationManager functionality."""

    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())

        # Create test project and revision
        project_id = f"P001_fed_{uuid.uuid4().hex[:4]}"
        with patch('apps.core.project_model.get_aurion_data_dir', return_value=self.temp_dir):
            project = create_project(project_id, "Test Project")
            revision = create_revision(project_id, "Test revision")

        self.project_id = project_id
        self.revision_id = revision.revision_id
        self.manager = FederationManager(self.project_id, self.revision_id)

    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_initialize_central_model(self):
        """Test central model initialization."""
        central_model = self.manager.initialize_central_model(["vesta", "saturno"])

        assert central_model.project_id == self.project_id
        assert central_model.revision_id == self.revision_id
        assert central_model.disciplines == ["vesta", "saturno"]
        assert len(central_model.elements) == 0

        # Check persistence
        loaded = self.manager.get_central_model()
        assert loaded is not None
        assert loaded.project_id == central_model.project_id

    def test_apply_discipline_delta_upsert(self):
        """Test applying upsert delta operations."""
        # Initialize central model
        self.manager.initialize_central_model()

        # Create test element
        element = Element(
            id="W001",
            discipline="vesta",
            element_type="wall",
            ifc_class="IfcWall",
            params={"x1": 0, "y1": 0, "x2": 5, "y2": 0},
            created_at="2024-01-01T00:00:00Z",
            updated_by="vesta"
        )

        # Create delta
        delta = DisciplineDelta(
            discipline="vesta",
            revision_id=self.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id="W001",
                    element=element
                )
            ],
            created_at="2024-01-01T00:00:00Z",
            created_by="vesta"
        )

        # Apply delta
        result = self.manager.apply_discipline_delta(delta)

        assert result.success is True
        assert result.merged_elements == 1
        assert len(result.errors) == 0

        # Check central model was updated
        central_model = self.manager.get_central_model()
        assert len(central_model.elements) == 1
        assert central_model.elements[0].id == "W001"
        assert central_model.disciplines == ["vesta"]

    def test_apply_discipline_delta_delete(self):
        """Test applying delete delta operations."""
        # Initialize central model with element
        self.manager.initialize_central_model()

        element = Element(
            id="W001",
            discipline="vesta",
            element_type="wall",
            ifc_class="IfcWall",
            params={"x1": 0, "y1": 0, "x2": 5, "y2": 0},
            created_at="2024-01-01T00:00:00Z",
            updated_by="vesta"
        )

        # Add element first
        delta_upsert = DisciplineDelta(
            discipline="vesta",
            revision_id=self.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id="W001",
                    element=element
                )
            ],
            created_at="2024-01-01T00:00:00Z",
            created_by="vesta"
        )
        self.manager.apply_discipline_delta(delta_upsert)

        # Now delete it
        delta_delete = DisciplineDelta(
            discipline="vesta",
            revision_id=self.revision_id,
            operations=[
                DeltaOperation(
                    operation="delete",
                    element_id="W001"
                )
            ],
            created_at="2024-01-01T00:00:01Z",
            created_by="vesta"
        )

        result = self.manager.apply_discipline_delta(delta_delete)

        assert result.success is True
        assert result.merged_elements == 1

        # Check element was removed
        central_model = self.manager.get_central_model()
        assert len(central_model.elements) == 0

    def test_get_discipline_elements(self):
        """Test filtering elements by discipline."""
        # Initialize central model
        self.manager.initialize_central_model()

        # Add elements from different disciplines
        elements = [
            Element(
                id="W001",
                discipline="vesta",
                element_type="wall",
                ifc_class="IfcWall",
                params={},
                created_at="2024-01-01T00:00:00Z",
                updated_by="vesta"
            ),
            Element(
                id="P001",
                discipline="saturno",
                element_type="budget",
                ifc_class="IfcCostItem",
                params={},
                created_at="2024-01-01T00:00:00Z",
                updated_by="saturno"
            )
        ]

        # Apply deltas
        for element in elements:
            delta = DisciplineDelta(
                discipline=element.discipline,
                revision_id=self.revision_id,
                operations=[
                    DeltaOperation(
                        operation="upsert",
                        element_id=element.id,
                        element=element
                    )
                ],
                created_at="2024-01-01T00:00:00Z",
                created_by=element.discipline
            )
            self.manager.apply_discipline_delta(delta)

        # Test filtering
        vesta_elements = self.manager.get_discipline_elements("vesta")
        saturno_elements = self.manager.get_discipline_elements("saturno")

        assert len(vesta_elements) == 1
        assert vesta_elements[0].id == "W001"
        assert len(saturno_elements) == 1
        assert saturno_elements[0].id == "P001"

    def test_get_last_discipline_delta(self):
        """Test retrieving last delta for a discipline."""
        # Initialize central model
        self.manager.initialize_central_model()

        # Apply multiple deltas
        for i in range(3):
            delta = DisciplineDelta(
                discipline="vesta",
                revision_id=self.revision_id,
                operations=[],
                created_at=f"2024-01-01T00:00:0{i}Z",
                created_by="vesta"
            )
            self.manager.apply_discipline_delta(delta)

        # Get last delta
        last_delta = self.manager.get_last_discipline_delta("vesta")

        assert last_delta is not None
        assert last_delta.created_at == "2024-01-01T00:00:02Z"


class TestMultidisciplineWorkflow:
    """Test multi-discipline independent workflow."""

    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.project_id = f"P001_indep_{uuid.uuid4().hex[:4]}"

    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('apps.core.project_model.get_aurion_data_dir')
    @patch('apps.core.revisions.get_revision_dir')
    def test_independent_discipline_workflow(self, mock_revision_dir, mock_data_dir):
        """Test that disciplines can work independently."""
        mock_data_dir.return_value = self.temp_dir

        # Create project and revision
        project = create_project(self.project_id, "Test Project")
        revision = create_revision(self.project_id, "Test revision")

        mock_revision_dir.return_value = self.temp_dir / "projects" / self.project_id / "revisions" / revision.revision_id

        manager = get_federation_manager(self.project_id, revision.revision_id)
        manager.initialize_central_model()

        # Vesta publishes architectural elements
        vesta_elements = [
            Element(
                id="W001",
                discipline="vesta",
                element_type="wall",
                ifc_class="IfcWall",
                params={"length": 5.0},
                created_at="2024-01-01T00:00:00Z",
                updated_by="vesta"
            )
        ]

        vesta_delta = DisciplineDelta(
            discipline="vesta",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id=elem.id,
                    element=elem
                ) for elem in vesta_elements
            ],
            created_at="2024-01-01T00:00:00Z",
            created_by="vesta"
        )

        vesta_result = manager.apply_discipline_delta(vesta_delta)
        assert vesta_result.success is True

        # Saturno publishes budget elements independently
        saturno_elements = [
            Element(
                id="B001",
                discipline="saturno",
                element_type="budget_item",
                ifc_class="IfcCostItem",
                params={"cost": 1000.0},
                created_at="2024-01-01T00:00:01Z",
                updated_by="saturno"
            )
        ]

        saturno_delta = DisciplineDelta(
            discipline="saturno",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id=elem.id,
                    element=elem
                ) for elem in saturno_elements
            ],
            created_at="2024-01-01T00:00:01Z",
            created_by="saturno"
        )

        saturno_result = manager.apply_discipline_delta(saturno_delta)
        assert saturno_result.success is True

        # Check final central model has both disciplines
        central_model = manager.get_central_model()
        assert len(central_model.elements) == 2
        assert central_model.disciplines == ["vesta", "saturno"]

        # Check elements are preserved
        element_ids = {e.id for e in central_model.elements}
        assert element_ids == {"W001", "B001"}
"""
Tests for Aurion BIM Core - Multidiscipline Workflow
"""

import tempfile
from pathlib import Path
from unittest.mock import patch

from apps.core.contracts import (
    Element, DisciplineDelta, DeltaOperation,
)
from apps.core.federation import get_federation_manager
from apps.core.project_model import create_project, project_manager
from apps.core.revisions import create_revision


class TestMultidisciplineWorkflow:
    """Test multi-discipline workflow scenarios."""

    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        project_manager.data_dir = self.temp_dir / "projects"

    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        project_manager.data_dir = None
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('apps.core.federation.get_revision_dir')
    def test_complete_multidiscipline_workflow(self, mock_revision_dir):
        """Test complete workflow from project creation to IFC export."""
        # Step 1: Create project
        project = create_project("P001", "Multidiscipline Test Project")

        # Step 2: Create revision
        revision = create_revision("P001", "Initial revision")

        mock_revision_dir.return_value = self.temp_dir / "projects" / "P001" / "revisions" / revision.revision_id

        # Step 3: Initialize federation manager
        manager = get_federation_manager("P001", revision.revision_id)
        manager.initialize_central_model(["vesta", "saturno", "mercurio"])

        # Step 4: Vesta publishes architectural elements
        vesta_elements = [
            Element(
                id="W001",
                discipline="vesta",
                element_type="wall",
                ifc_class="IfcWall",
                params={"length": 5.0, "height": 3.0},
                created_at="2024-01-01T00:00:00Z",
                updated_by="vesta"
            ),
            Element(
                id="D001",
                discipline="vesta",
                element_type="door",
                ifc_class="IfcDoor",
                params={"width": 0.9, "height": 2.1},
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
        assert vesta_result.merged_elements == 2

        # Step 5: Saturno publishes budget elements
        saturno_elements = [
            Element(
                id="B001",
                discipline="saturno",
                element_type="budget_item",
                ifc_class="IfcCostItem",
                params={"cost": 1500.0, "category": "walls"},
                created_at="2024-01-01T00:00:01Z",
                updated_by="saturno"
            ),
            Element(
                id="B002",
                discipline="saturno",
                element_type="budget_item",
                ifc_class="IfcCostItem",
                params={"cost": 300.0, "category": "doors"},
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
        assert saturno_result.merged_elements == 2

        # Step 6: Mercurio publishes IFC import elements
        mercurio_elements = [
            Element(
                id="I001",
                discipline="mercurio",
                element_type="ifc_import",
                ifc_class="IfcBuilding",
                params={"ifc_file": "building.ifc", "version": "IFC4"},
                created_at="2024-01-01T00:00:02Z",
                updated_by="mercurio"
            )
        ]

        mercurio_delta = DisciplineDelta(
            discipline="mercurio",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id=elem.id,
                    element=elem
                ) for elem in mercurio_elements
            ],
            created_at="2024-01-01T00:00:02Z",
            created_by="mercurio"
        )

        mercurio_result = manager.apply_discipline_delta(mercurio_delta)
        assert mercurio_result.success is True
        assert mercurio_result.merged_elements == 1

        # Step 7: Verify final central model
        central_model = manager.get_central_model()
        assert len(central_model.elements) == 5
        assert set(central_model.disciplines) == {"vesta", "saturno", "mercurio"}

        # Check element counts by discipline
        vesta_count = len([e for e in central_model.elements if e.discipline == "vesta"])
        saturno_count = len([e for e in central_model.elements if e.discipline == "saturno"])
        mercurio_count = len([e for e in central_model.elements if e.discipline == "mercurio"])

        assert vesta_count == 2
        assert saturno_count == 2
        assert mercurio_count == 1

        # Step 8: Test IFC export (mock)
        with patch.object(manager, "_export_ifc_file", return_value="/path/to/exported.ifc") as mock_export:
            export_path = manager.export_ifc()
            assert export_path == "/path/to/exported.ifc"
            mock_export.assert_called_once()

    @patch('apps.core.federation.get_revision_dir')
    def test_discipline_update_workflow(self, mock_revision_dir):
        """Test discipline updating elements in existing model."""
        # Create project and revision
        project = create_project("P002", "Update Test Project")
        revision = create_revision("P002", "Initial revision")

        mock_revision_dir.return_value = self.temp_dir / "projects" / "P002" / "revisions" / revision.revision_id

        manager = get_federation_manager("P002", revision.revision_id)
        manager.initialize_central_model(["vesta"])

        # Initial publication
        initial_element = Element(
            id="W001",
            discipline="vesta",
            element_type="wall",
            ifc_class="IfcWall",
            params={"length": 5.0, "height": 3.0},
            created_at="2024-01-01T00:00:00Z",
            updated_by="vesta"
        )

        initial_delta = DisciplineDelta(
            discipline="vesta",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id="W001",
                    element=initial_element
                )
            ],
            created_at="2024-01-01T00:00:00Z",
            created_by="vesta"
        )

        manager.apply_discipline_delta(initial_delta)

        # Update element
        updated_element = Element(
            id="W001",
            discipline="vesta",
            element_type="wall",
            ifc_class="IfcWall",
            params={"length": 6.0, "height": 3.0},  # Length changed
            created_at="2024-01-01T00:01:00Z",
            updated_by="vesta"
        )

        update_delta = DisciplineDelta(
            discipline="vesta",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id="W001",
                    element=updated_element
                )
            ],
            created_at="2024-01-01T00:01:00Z",
            created_by="vesta"
        )

        update_result = manager.apply_discipline_delta(update_delta)
        assert update_result.success is True
        assert update_result.merged_elements == 1

        # Verify update
        central_model = manager.get_central_model()
        assert len(central_model.elements) == 1
        updated_elem = central_model.elements[0]
        assert updated_elem.params["length"] == 6.0
        assert updated_elem.created_at == "2024-01-01T00:01:00Z"

    @patch('apps.core.federation.get_revision_dir')
    def test_discipline_deletion_workflow(self, mock_revision_dir):
        """Test discipline deleting elements."""
        # Create project and revision
        project = create_project("P003", "Deletion Test Project")
        revision = create_revision("P003", "Initial revision")

        mock_revision_dir.return_value = self.temp_dir / "projects" / "P003" / "revisions" / revision.revision_id

        manager = get_federation_manager("P003", revision.revision_id)
        manager.initialize_central_model(["vesta"])

        # Add elements
        elements = [
            Element(
                id=f"W00{i}",
                discipline="vesta",
                element_type="wall",
                ifc_class="IfcWall",
                params={"length": 5.0},
                created_at="2024-01-01T00:00:00Z",
                updated_by="vesta"
            ) for i in range(1, 4)
        ]

        add_delta = DisciplineDelta(
            discipline="vesta",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id=elem.id,
                    element=elem
                ) for elem in elements
            ],
            created_at="2024-01-01T00:00:00Z",
            created_by="vesta"
        )

        manager.apply_discipline_delta(add_delta)

        # Delete one element
        delete_delta = DisciplineDelta(
            discipline="vesta",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="delete",
                    element_id="W002"
                )
            ],
            created_at="2024-01-01T00:01:00Z",
            created_by="vesta"
        )

        delete_result = manager.apply_discipline_delta(delete_delta)
        assert delete_result.success is True
        assert delete_result.merged_elements == 1

        # Verify deletion
        central_model = manager.get_central_model()
        assert len(central_model.elements) == 2
        element_ids = {e.id for e in central_model.elements}
        assert element_ids == {"W001", "W003"}

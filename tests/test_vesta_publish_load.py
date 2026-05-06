import json
import pytest
import tempfile
import uuid
from pathlib import Path
from unittest.mock import patch, MagicMock, AsyncMock

from apps.core.contracts import (
    CentralModel, Element, DisciplineDelta, DeltaOperation,
    FederationResult
)
from apps.core.federation import get_federation_manager
from apps.core.project_model import create_project
from apps.core.revisions import create_revision


class TestVestaFederationIntegration:
    """Test Vesta engine federation endpoints integration."""

    def setup_method(self):
        """Set up test environment."""
        self.temp_dir = Path(tempfile.mkdtemp())
        self.project_id_1 = f"P001_vesta_{uuid.uuid4().hex[:4]}"
        self.project_id_2 = f"P002_vesta_{uuid.uuid4().hex[:4]}"
        self.project_id_3 = f"P003_vesta_{uuid.uuid4().hex[:4]}"

    def teardown_method(self):
        """Clean up test environment."""
        import shutil
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('apps.core.project_model.get_aurion_data_dir')
    @patch('apps.core.revisions.get_revision_dir')
    def test_vesta_publish_elements(self, mock_revision_dir, mock_data_dir):
        """Test Vesta publishing elements to federation."""
        mock_data_dir.return_value = self.temp_dir

        # Create project and revision
        project = create_project(self.project_id_1, "Vesta Test Project")
        revision = create_revision(self.project_id_1, "Test revision")

        mock_revision_dir.return_value = self.temp_dir / "projects" / self.project_id_1 / "revisions" / revision.revision_id

        manager = get_federation_manager(self.project_id_1, revision.revision_id)
        manager.initialize_central_model(["vesta"])

        # Mock Vesta engine data (simulating what Vesta would send)
        vesta_data = {
            "elements": [
                {
                    "id": "wall_001",
                    "type": "wall",
                    "geometry": {
                        "start": {"x": 0, "y": 0, "z": 0},
                        "end": {"x": 5, "y": 0, "z": 0},
                        "height": 3.0
                    },
                    "material": "concrete",
                    "thickness": 0.2
                },
                {
                    "id": "door_001",
                    "type": "door",
                    "geometry": {
                        "position": {"x": 2.5, "y": 0, "z": 0},
                        "width": 0.9,
                        "height": 2.1
                    },
                    "material": "wood"
                }
            ],
            "metadata": {
                "created_by": "vesta",
                "timestamp": "2024-01-01T00:00:00Z"
            }
        }

        # Simulate Vesta's _vesta_to_central_elements conversion
        def _vesta_to_central_elements(vesta_elements):
            """Convert Vesta elements to central model format."""
            central_elements = []
            for vesta_elem in vesta_elements:
                # Map Vesta types to IFC classes
                ifc_class_map = {
                    "wall": "IfcWall",
                    "door": "IfcDoor",
                    "window": "IfcWindow",
                    "floor": "IfcSlab",
                    "roof": "IfcRoof"
                }

                element = Element(
                    id=vesta_elem["id"],
                    discipline="vesta",
                    element_type=vesta_elem["type"],
                    ifc_class=ifc_class_map.get(vesta_elem["type"], "IfcBuildingElement"),
                    params=vesta_elem,  # Store full Vesta data
                    created_at=vesta_data["metadata"]["timestamp"],
                    updated_by="vesta"
                )
                central_elements.append(element)
            return central_elements

        # Convert Vesta data to central elements
        central_elements = _vesta_to_central_elements(vesta_data["elements"])

        # Create delta
        delta = DisciplineDelta(
            discipline="vesta",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id=elem.id,
                    element=elem
                ) for elem in central_elements
            ],
            created_at=vesta_data["metadata"]["timestamp"],
            created_by="vesta"
        )

        # Apply delta (simulating publish endpoint)
        result = manager.apply_discipline_delta(delta)

        assert result.success is True
        assert result.merged_elements == 2

        # Verify central model
        central_model = manager.get_central_model()
        assert len(central_model.elements) == 2
        assert central_model.disciplines == ["vesta"]

        # Check element conversion
        wall_elem = next(e for e in central_model.elements if e.id == "wall_001")
        door_elem = next(e for e in central_model.elements if e.id == "door_001")

        assert wall_elem.element_type == "wall"
        assert wall_elem.ifc_class == "IfcWall"
        assert wall_elem.params["geometry"]["height"] == 3.0

        assert door_elem.element_type == "door"
        assert door_elem.ifc_class == "IfcDoor"
        assert door_elem.params["material"] == "wood"

    @patch('apps.core.project_model.get_aurion_data_dir')
    @patch('apps.core.revisions.get_revision_dir')
    def test_vesta_load_elements(self, mock_revision_dir, mock_data_dir):
        """Test Vesta loading elements from federation."""
        mock_data_dir.return_value = self.temp_dir

        # Create project and revision
        project = create_project(self.project_id_2, "Vesta Load Test Project")
        revision = create_revision(self.project_id_2, "Test revision")

        mock_revision_dir.return_value = self.temp_dir / "projects" / self.project_id_2 / "revisions" / revision.revision_id

        manager = get_federation_manager(self.project_id_2, revision.revision_id)
        manager.initialize_central_model(["vesta", "saturno"])

        # Add some elements from different disciplines
        elements = [
            Element(
                id="wall_001",
                discipline="vesta",
                element_type="wall",
                ifc_class="IfcWall",
                params={"geometry": {"height": 3.0}, "material": "concrete"},
                created_at="2024-01-01T00:00:00Z",
                updated_by="vesta"
            ),
            Element(
                id="budget_001",
                discipline="saturno",
                element_type="budget_item",
                ifc_class="IfcCostItem",
                params={"cost": 1000.0},
                created_at="2024-01-01T00:00:01Z",
                updated_by="saturno"
            )
        ]

        # Add elements via deltas
        for elem in elements:
            delta = DisciplineDelta(
                discipline=elem.discipline,
                revision_id=revision.revision_id,
                operations=[
                    DeltaOperation(
                        operation="upsert",
                        element_id=elem.id,
                        element=elem
                    )
                ],
                created_at=elem.created_at,
                created_by=elem.updated_by
            )
            manager.apply_discipline_delta(delta)

        # Simulate Vesta load endpoint - get only Vesta elements
        vesta_elements = manager.get_discipline_elements("vesta")

        # Convert back to Vesta format (simulating load response)
        def _central_to_vesta_elements(central_elements):
            """Convert central elements back to Vesta format."""
            vesta_elements = []
            for elem in central_elements:
                if elem.discipline == "vesta":
                    vesta_elem = {
                        "id": elem.id,
                        "type": elem.element_type,
                        **elem.params  # Restore full Vesta data
                    }
                    vesta_elements.append(vesta_elem)
            return vesta_elements

        loaded_vesta_data = _central_to_vesta_elements(vesta_elements)

        # Verify loaded data
        assert len(loaded_vesta_data) == 1
        wall_data = loaded_vesta_data[0]
        assert wall_data["id"] == "wall_001"
        assert wall_data["type"] == "wall"
        assert wall_data["geometry"]["height"] == 3.0
        assert wall_data["material"] == "concrete"

    @patch('apps.core.project_model.get_aurion_data_dir')
    @patch('apps.core.revisions.get_revision_dir')
    def test_vesta_update_elements(self, mock_revision_dir, mock_data_dir):
        """Test Vesta updating existing elements."""
        mock_data_dir.return_value = self.temp_dir

        # Create project and revision
        project = create_project(self.project_id_3, "Vesta Update Test Project")
        revision = create_revision(self.project_id_3, "Test revision")

        mock_revision_dir.return_value = self.temp_dir / "projects" / self.project_id_3 / "revisions" / revision.revision_id

        manager = get_federation_manager(self.project_id_3, revision.revision_id)
        manager.initialize_central_model(["vesta"])

        # Initial publication
        initial_vesta_data = {
            "id": "wall_001",
            "type": "wall",
            "geometry": {"height": 3.0},
            "material": "concrete"
        }

        initial_element = Element(
            id="wall_001",
            discipline="vesta",
            element_type="wall",
            ifc_class="IfcWall",
            params=initial_vesta_data,
            created_at="2024-01-01T00:00:00Z",
            updated_by="vesta"
        )

        initial_delta = DisciplineDelta(
            discipline="vesta",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id="wall_001",
                    element=initial_element
                )
            ],
            created_at="2024-01-01T00:00:00Z",
            created_by="vesta"
        )

        manager.apply_discipline_delta(initial_delta)

        # Update element
        updated_vesta_data = {
            "id": "wall_001",
            "type": "wall",
            "geometry": {"height": 3.5},  # Height changed
            "material": "concrete",
            "thickness": 0.25  # Added thickness
        }

        updated_element = Element(
            id="wall_001",
            discipline="vesta",
            element_type="wall",
            ifc_class="IfcWall",
            params=updated_vesta_data,
            created_at="2024-01-01T00:01:00Z",
            updated_by="vesta"
        )

        update_delta = DisciplineDelta(
            discipline="vesta",
            revision_id=revision.revision_id,
            operations=[
                DeltaOperation(
                    operation="upsert",
                    element_id="wall_001",
                    element=updated_element
                )
            ],
            created_at="2024-01-01T00:01:00Z",
            created_by="vesta"
        )

        update_result = manager.apply_discipline_delta(update_delta)
        assert update_result.success is True

        # Verify update
        central_model = manager.get_central_model()
        assert len(central_model.elements) == 1
        updated_elem = central_model.elements[0]
        assert updated_elem.params["geometry"]["height"] == 3.5
        assert updated_elem.params["thickness"] == 0.25
        assert updated_elem.created_at == "2024-01-01T00:01:00Z"
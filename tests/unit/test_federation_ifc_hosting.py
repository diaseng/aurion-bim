from pathlib import Path
from unittest.mock import patch

from apps.core.contracts import CentralModel, Element, Level
from apps.core.federation import FederationManager


def test_basic_ifc_includes_opening_void_and_fill_relationships(tmp_path):
    revision_dir = tmp_path / "projects" / "IFC_HOSTING" / "revisions" / "r0001"

    with patch("apps.core.federation.get_revision_dir", return_value=revision_dir):
        manager = FederationManager("IFC_HOSTING", "r0001")

    central_model = CentralModel(
        project_id="IFC_HOSTING",
        revision_id="r0001",
        disciplines=["vesta", "mercurio"],
        levels=[Level(id="L1", name="Level 1", elevation=0.0)],
        grids=[],
        phases=[],
        elements=[],
        metadata={},
        created_at="2026-04-02T00:00:00Z",
        updated_at="2026-04-02T00:00:00Z",
    )

    wall = Element(
        id="W_WALL_HOST",
        discipline="vesta",
        element_type="wall",
        ifc_class="IfcWall",
        params={"x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0, "height": 3.0, "thickness": 0.2},
        level_id="L1",
        related_element_ids=[],
        created_at="2026-04-02T00:00:00Z",
        updated_by="vesta",
    )
    window = Element(
        id="WN_WINDOW_HOST",
        discipline="vesta",
        element_type="window",
        ifc_class="IfcWindow",
        params={"host_id": "WALL_HOST", "wall_id": "WALL_HOST", "width": 1.2, "height": 1.0},
        level_id="L1",
        related_element_ids=["W_WALL_HOST"],
        created_at="2026-04-02T00:00:00Z",
        updated_by="vesta",
    )

    ifc = manager._generate_basic_ifc(central_model, [wall, window])

    assert "IFCOPENINGELEMENT" in ifc
    assert "IFCRELVOIDSELEMENT" in ifc
    assert "IFCRELFILLSELEMENT" in ifc
    assert "WN_WINDOW_HOST_OPENING" in ifc

from __future__ import annotations

from apps.core.element_service import update_revision_element
from apps.core.project_model import project_manager
from apps.core.revisions import RevisionManager
from apps.engines.interior import get_interior_snapshot, upsert_interior_layout


def _bootstrap_revision(monkeypatch, tmp_path, project_id: str) -> str:
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))
    if project_manager.get_project(project_id) is None:
        project_manager.create_project(project_id, "Parametric Behavior Test")
    revision = RevisionManager(project_id).create_revision(description="parametric", created_by="unit-test")
    return revision.revision_id


def test_update_revision_element_hosts_door_on_wall_and_updates_openings(monkeypatch, tmp_path):
    project_id = "parametric_behavior_project"
    revision_id = _bootstrap_revision(monkeypatch, tmp_path, project_id)

    upsert_interior_layout(
        project_id,
        revision_id,
        {
            "id": "INT_PARAM",
            "space_id": "ROOM_01",
            "layout_type": "furniture_layout",
            "furniture": [
                {
                    "id": "WALL_MAIN",
                    "type": "wall",
                    "position": [0.0, 0.0, 0.0],
                    "dimensions": [4.0, 0.14, 2.8],
                },
                {
                    "id": "DOOR_A",
                    "type": "door",
                    "position": [0.2, 0.5, 0.0],
                    "dimensions": [0.8, 0.14, 2.1],
                },
            ],
            "zones": [{"id": "ZONE_01", "name": "ROOM_01", "origin": [-2.0, -2.0, 0.0], "width_m": 4.0, "depth_m": 4.0}],
        },
    )

    payload = update_revision_element(
        project_id,
        revision_id,
        element_id="DOOR_A",
        discipline="interior",
        position=[0.8, 0.12, 0.0],
        dimensions=[0.8, 0.14, 2.1],
    )

    assert payload["element"]["host_id"] == "WALL_MAIN"
    assert payload["element"]["host_type"] == "wall"
    assert payload["element"]["wall_cut"] is True

    snapshot = get_interior_snapshot(project_id, revision_id)
    wall = next(item for item in snapshot["layouts"][0]["furniture"] if item["id"] == "WALL_MAIN")
    assert "DOOR_A" in wall["openings"]


def test_update_revision_element_keeps_layered_wall_parameters(monkeypatch, tmp_path):
    project_id = "parametric_wall_layers_project"
    revision_id = _bootstrap_revision(monkeypatch, tmp_path, project_id)

    upsert_interior_layout(
        project_id,
        revision_id,
        {
            "id": "INT_LAYERS",
            "space_id": "ROOM_02",
            "layout_type": "furniture_layout",
            "furniture": [{"id": "WALL_LAYERED", "type": "wall", "position": [0.0, 0.0, 0.0], "dimensions": [3.0, 0.15, 2.8]}],
            "zones": [{"id": "ZONE_02", "name": "ROOM_02", "origin": [-2.0, -2.0, 0.0], "width_m": 4.0, "depth_m": 4.0}],
        },
    )

    payload = update_revision_element(
        project_id,
        revision_id,
        element_id="WALL_LAYERED",
        discipline="interior",
        parameters={
            "wall_layers": [
                {"name": "massa_interna", "material_preset": "plaster_smooth_white", "thickness_m": 0.015},
                {"name": "nucleo", "material_preset": "masonry_ceramic_block", "thickness_m": 0.09},
                {"name": "massa_externa", "material_preset": "wall_paint_offwhite", "thickness_m": 0.015},
            ]
        },
    )

    layers = payload["element"]["wall_layers"]
    assert len(layers) == 3
    assert round(sum(layer["thickness_m"] for layer in layers), 3) == 0.12

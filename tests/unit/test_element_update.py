from __future__ import annotations

from apps.core.element_service import update_revision_element
from apps.core.project_model import project_manager
from apps.core.revisions import RevisionManager
from apps.engines.electrical import get_electrical_snapshot, upsert_electrical_circuit, upsert_electrical_point
from apps.engines.structural import get_structural_snapshot, upsert_structural_analysis


def _bootstrap_revision(monkeypatch, tmp_path, project_id: str = "element_update_project") -> str:
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    if project_manager.get_project(project_id) is None:
        project_manager.create_project(project_id, "Element Update Test")
    revision = RevisionManager(project_id).create_revision(description="element update", created_by="unit-test")
    return revision.revision_id


def test_update_revision_element_updates_electrical_point(monkeypatch, tmp_path):
    project_id = "element_update_electrical"
    revision_id = _bootstrap_revision(monkeypatch, tmp_path, project_id)

    upsert_electrical_circuit(project_id, revision_id, {"id": "CIR_UNIT", "path_start": [0, 0, 2.6], "path_end": [4, 0, 2.6]})
    upsert_electrical_point(
        project_id,
        revision_id,
        {"id": "PNT_UNIT", "point_type": "outlet", "position": [0, 0, 0.3], "power_w": 100, "circuit_id": "CIR_UNIT"},
    )

    payload = update_revision_element(
        project_id,
        revision_id,
        element_id="PNT_UNIT",
        discipline="electrical",
        position=[2.0, 1.5, 0.4],
        parameters={"power_w": 240, "circuit_id": "CIR_UNIT"},
    )

    assert payload["discipline"] == "electrical"
    snapshot = get_electrical_snapshot(project_id, revision_id)
    point = next(item for item in snapshot["points"] if item["id"] == "PNT_UNIT")
    assert point["position"] == [2.0, 1.5, 0.4]
    assert point["power_w"] == 240.0


def test_update_revision_element_updates_structural_beam_geometry(monkeypatch, tmp_path):
    project_id = "element_update_structural"
    revision_id = _bootstrap_revision(monkeypatch, tmp_path, project_id)

    upsert_structural_analysis(
        project_id,
        revision_id,
        {
            "id": "STR_UNIT",
            "columns": [{"id": "COL_UNIT", "position": [0, 0, 0], "width_m": 0.3, "depth_m": 0.3, "height_m": 3}],
            "beams": [{"id": "BEAM_UNIT", "start": [0, 0, 3], "end": [4, 0, 3], "width_m": 0.25, "height_m": 0.45}],
            "foundations": [{"id": "FND_UNIT", "position": [0, 0, -0.6], "width_m": 1.2, "depth_m": 1.2, "height_m": 0.6}],
        },
    )

    payload = update_revision_element(
        project_id,
        revision_id,
        element_id="BEAM_UNIT",
        discipline="structural",
        start=[1.0, 0.0, 3.2],
        end=[5.5, 0.0, 3.2],
        dimensions=[4.5, 0.35, 0.55],
        parameters={"floor": "L2"},
    )

    assert payload["discipline"] == "structural"
    snapshot = get_structural_snapshot(project_id, revision_id)
    beam = next(item for item in snapshot["analyses"][0]["beams"] if item["id"] == "BEAM_UNIT")
    assert beam["start"] == [1.0, 0.0, 3.2]
    assert beam["end"] == [5.5, 0.0, 3.2]
    assert beam["width_m"] == 0.35
    assert beam["height_m"] == 0.55
    assert beam["floor"] == "L2"

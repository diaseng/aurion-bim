from __future__ import annotations

from apps.core.analysis_service import get_electrical_analysis, get_hydraulic_analysis, get_structural_analysis
from apps.core.project_model import project_manager
from apps.core.revisions import RevisionManager
from apps.engines.electrical import run_electrical_dimensioning, upsert_electrical_circuit, upsert_electrical_point
from apps.engines.hydraulic import upsert_hydraulic_network
from apps.engines.structural import upsert_structural_analysis


def _bootstrap_revision(monkeypatch, tmp_path, project_id: str) -> str:
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    if project_manager.get_project(project_id) is None:
      project_manager.create_project(project_id, "Engine Analysis Test")
    revision = RevisionManager(project_id).create_revision(description="analysis", created_by="unit-test")
    return revision.revision_id


def test_engine_analysis_surfaces_warnings_and_highlights(monkeypatch, tmp_path):
    project_id = "analysis_project"
    revision_id = _bootstrap_revision(monkeypatch, tmp_path, project_id)

    upsert_electrical_circuit(project_id, revision_id, {"id": "CIR_WARN", "path_start": [0, 0, 2.6], "path_end": [4, 0, 2.6]})
    upsert_electrical_point(
        project_id,
        revision_id,
        {"id": "PNT_WARN_1", "point_type": "outlet", "position": [0, 0, 0.3], "power_w": 2400, "circuit_id": "CIR_WARN"},
    )
    upsert_electrical_point(
        project_id,
        revision_id,
        {"id": "PNT_WARN_2", "point_type": "outlet", "position": [1, 0, 0.3], "power_w": 2200, "circuit_id": "CIR_WARN"},
    )
    run_electrical_dimensioning(project_id, revision_id, {})

    upsert_hydraulic_network(
        project_id,
        revision_id,
        {
            "id": "HYD_WARN",
            "segments": [{"id": "PIPE_WARN", "start": [0, 0, 0], "end": [12, 0, 0], "diameter_mm": 20, "flow_lpm": 40}],
            "reservoirs": [],
            "pumps": [],
            "fixtures": [{"id": "FXT_WARN", "fixture_type": "tap", "position": [12, 0, 0], "flow_lpm": 40}],
        },
    )

    upsert_structural_analysis(
        project_id,
        revision_id,
        {
            "id": "STR_WARN",
            "columns": [{"id": "COL_WARN", "position": [0, 0, 0], "width_m": 0.3, "depth_m": 0.3, "height_m": 3}],
            "beams": [{"id": "BEAM_WARN", "start": [5, 0, 3], "end": [9, 0, 3], "width_m": 0.25, "height_m": 0.45}],
            "foundations": [],
        },
    )

    electrical = get_electrical_analysis(project_id, revision_id)
    assert electrical["warnings"]
    assert any(item["element_id"] == "CIR_WARN" for item in electrical["highlighted_elements"])

    hydraulic = get_hydraulic_analysis(project_id, revision_id)
    assert hydraulic["warnings"]
    assert any(item["element_id"] == "PIPE_WARN" for item in hydraulic["highlighted_elements"])

    structural = get_structural_analysis(project_id, revision_id)
    assert structural["warnings"]
    assert any(item["element_id"] == "BEAM_WARN" for item in structural["highlighted_elements"])

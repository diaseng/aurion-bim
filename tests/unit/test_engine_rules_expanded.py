from __future__ import annotations

from apps.core.analysis_service import (
    get_electrical_analysis,
    get_hydraulic_analysis,
    get_interior_analysis,
    get_structural_analysis,
)
from apps.core.project_model import project_manager
from apps.core.revisions import RevisionManager
from apps.engines.electrical import run_electrical_dimensioning, upsert_electrical_circuit, upsert_electrical_point
from apps.engines.hydraulic import upsert_hydraulic_network
from apps.engines.interior import upsert_interior_layout
from apps.engines.structural import upsert_structural_analysis


def _bootstrap_revision(monkeypatch, tmp_path, project_id: str) -> str:
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))
    if project_manager.get_project(project_id) is None:
        project_manager.create_project(project_id, "Rules Expanded Test")
    revision = RevisionManager(project_id).create_revision(description="rules", created_by="unit-test")
    return revision.revision_id


def test_engine_rules_expanded_surface_issue_groups_and_severity(monkeypatch, tmp_path):
    project_id = "rules_expanded_project"
    revision_id = _bootstrap_revision(monkeypatch, tmp_path, project_id)

    upsert_electrical_circuit(project_id, revision_id, {"id": "CIR_RULES_1", "path_start": [0, 0, 2.6], "path_end": [4, 0, 2.6]})
    upsert_electrical_circuit(project_id, revision_id, {"id": "CIR_RULES_2", "path_start": [0, 3, 2.6], "path_end": [4, 3, 2.6]})
    for index in range(9):
        upsert_electrical_point(
            project_id,
            revision_id,
            {
                "id": f"PNT_RULES_{index}",
                "point_type": "outlet",
                "position": [index * 0.2, 0, 0.3],
                "power_w": 750,
                "circuit_id": "CIR_RULES_1",
            },
        )
    run_electrical_dimensioning(project_id, revision_id, {})

    upsert_hydraulic_network(
        project_id,
        revision_id,
        {
            "id": "HYD_RULES",
            "segments": [{"id": "PIPE_RULES", "start": [0, 0, 0], "end": [8, 0, 0], "diameter_mm": 25, "flow_lpm": 42}],
            "reservoirs": [],
            "pumps": [],
            "fixtures": [{"id": "FXT_RULES", "fixture_type": "tap", "position": [8, 2.5, 0], "flow_lpm": 42}],
        },
    )

    upsert_structural_analysis(
        project_id,
        revision_id,
        {
            "id": "STR_RULES",
            "columns": [{"id": "COL_RULES", "position": [0, 0, 0], "width_m": 0.3, "depth_m": 0.3, "height_m": 3.0}],
            "beams": [{"id": "BEAM_RULES", "start": [4, 0, 3], "end": [8, 0, 3], "width_m": 0.25, "height_m": 0.45}],
            "foundations": [{"id": "FND_RULES", "position": [10, 10, -0.6], "width_m": 1.2, "depth_m": 1.2, "height_m": 0.6}],
        },
    )

    upsert_interior_layout(
        project_id,
        revision_id,
        {
            "id": "INT_RULES",
            "analysis": {"circulation_clearance_m": 0.72},
            "furniture": [
                {
                    "id": "DOOR_RULES",
                    "type": "door",
                    "category": "door",
                    "position": [1.0, 1.0, 0.0],
                    "dimensions": [0.7, 0.14, 2.1],
                }
            ],
            "zones": [{"id": "ZONE_RULES", "name": "Hall", "origin": [0, 0, 0], "width_m": 2.0, "depth_m": 3.0}],
        },
    )

    electrical = get_electrical_analysis(project_id, revision_id)
    assert electrical["issue_groups"]
    assert electrical["severity_counts"]["medium"] >= 1
    assert any(group["group"] == "distribution" for group in electrical["issue_groups"])
    assert any(highlight["severity"] in {"medium", "high"} for highlight in electrical["highlighted_elements"])

    hydraulic = get_hydraulic_analysis(project_id, revision_id)
    assert hydraulic["issue_groups"]
    assert any(group["group"] == "connections" for group in hydraulic["issue_groups"])
    assert hydraulic["severity_counts"]["medium"] >= 1

    structural = get_structural_analysis(project_id, revision_id)
    assert structural["issue_groups"]
    assert structural["severity_counts"]["high"] >= 1
    assert any(group["group"] in {"support", "continuity"} for group in structural["issue_groups"])

    interior = get_interior_analysis(project_id, revision_id)
    assert interior["issue_groups"]
    assert interior["severity_counts"]["high"] >= 1
    assert any(group["group"] == "abnt_accessibility" for group in interior["issue_groups"])

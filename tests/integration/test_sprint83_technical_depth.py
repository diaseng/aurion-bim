from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path, rel_file: str, module_prefix: str):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"{module_prefix}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(project_root / rel_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {rel_file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def test_sprint83_technical_depth_feedback_surfaces_are_stable(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    orchestrator_app = _load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "sprint83_technical_depth")
    client = TestClient(orchestrator_app)

    project_id = "SPRINT83_TECH_DEPTH"
    create_project = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "Sprint 83 Technical Depth",
            "description": "technical module maturity",
        },
    )
    assert create_project.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "sprint83 technical depth", "created_by": "integration-test"},
    )
    assert revision.status_code == 200
    revision_id = revision.json()["revision_id"]

    structural_project = client.post(
        "/structural/project/from_reference",
        json={"project_id": project_id, "revision_id": revision_id, "level_id": "L1", "grid_spacing_m": 4.0},
    )
    assert structural_project.status_code == 200

    for position in ([0.0, 0.0, 0.0], [4.0, 0.0, 0.0]):
        column = client.post(
            "/structural/columns/place",
            json={
                "project_id": project_id,
                "revision_id": revision_id,
                "level_id": "L1",
                "position": position,
                "width_m": 0.3,
                "depth_m": 0.3,
                "height_m": 3.0,
            },
        )
        assert column.status_code == 200

    beam = client.post(
        "/structural/beams/place",
        json={
            "project_id": project_id,
            "revision_id": revision_id,
            "level_id": "L1",
            "start": [0.0, 0.0, 3.0],
            "end": [4.0, 0.0, 3.0],
            "width_m": 0.25,
            "height_m": 0.45,
        },
    )
    assert beam.status_code == 200

    for position in ([0.0, 0.0, -0.6], [4.0, 0.0, -0.6]):
        foundation = client.post(
            "/structural/foundations/place",
            json={
                "project_id": project_id,
                "revision_id": revision_id,
                "level_id": "L1",
                "position": position,
                "width_m": 1.2,
                "depth_m": 1.2,
                "height_m": 0.6,
            },
        )
        assert foundation.status_code == 200

    precheck = client.post(
        "/structural/precheck/run",
        json={"project_id": project_id, "revision_id": revision_id, "notes": "validate grid and supports"},
    )
    assert precheck.status_code == 200
    assert precheck.json()["grid_coherence"]["status"] == "stable"
    assert precheck.json()["connection_feedback"]["status"] == "stable"

    structural_summary = client.get(f"/structural/project/{project_id}/summary?revision_id={revision_id}")
    assert structural_summary.status_code == 200
    structural_payload = structural_summary.json()["summary"]
    assert structural_payload["grid_coherence"]["aligned_column_count"] >= 2
    assert structural_payload["connection_feedback"]["supported_beam_count"] >= 1

    electrical_project = client.post(
        "/electrical/project/create",
        json={"project_id": project_id, "revision_id": revision_id, "level_id": "L1"},
    )
    assert electrical_project.status_code == 200

    point_ids = []
    for payload in (
        {"id": "PNT_83_A", "point_type": "outlet", "position": [1.0, 0.0, 0.3], "power_w": 180, "floor": "L1"},
        {"id": "PNT_83_B", "point_type": "light", "position": [3.5, 0.0, 2.6], "power_w": 120, "floor": "L1"},
    ):
        point = client.post(f"/projects/{project_id}/revisions/{revision_id}/electrical/points", json=payload)
        assert point.status_code == 200
        point_ids.append(payload["id"])

    assign = client.post(
        "/electrical/circuits/assign",
        json={
            "project_id": project_id,
            "revision_id": revision_id,
            "circuit_id": "CIR_83_MAIN",
            "panel_id": "PANEL_MAIN",
            "point_ids": point_ids,
            "floor": "L1",
        },
    )
    assert assign.status_code == 200
    assert assign.json()["connection_feedback"]["connected_point_count"] == 2

    conduit = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/condutos",
        json={
            "id": "CDT_83_MAIN",
            "floor": "L1",
            "start": [0.0, 0.0, 2.6],
            "end": [4.0, 0.0, 2.6],
            "diameter_mm": 25,
            "circuit_id": "CIR_83_MAIN",
        },
    )
    assert conduit.status_code == 200

    dimension = client.post(
        "/electrical/circuits/dimension",
        json={
            "project_id": project_id,
            "revision_id": revision_id,
            "circuit_id": "CIR_83_MAIN",
            "panel_id": "PANEL_MAIN",
            "point_ids": point_ids,
            "floor": "L1",
        },
    )
    assert dimension.status_code == 200
    assert dimension.json()["connection_feedback"]["status"] == "stable"

    electrical_summary = client.get(f"/electrical/project/{project_id}/summary?revision_id={revision_id}")
    assert electrical_summary.status_code == 200
    electrical_payload = electrical_summary.json()["summary"]
    assert electrical_payload["connection_feedback"]["connected_point_count"] == 2
    assert electrical_payload["connection_feedback"]["routed_circuit_count"] >= 1

    hydraulic_project = client.post(
        "/hydraulic/project/create",
        json={"project_id": project_id, "revision_id": revision_id, "level_id": "L1"},
    )
    assert hydraulic_project.status_code == 200

    column = client.post(
        "/hydraulic/columns/place",
        json={
            "project_id": project_id,
            "revision_id": revision_id,
            "floor": "L1",
            "network_type": "cold_water",
            "start": [0.0, 0.0, 0.0],
            "end": [0.0, 0.0, 3.0],
            "diameter_mm": 40,
        },
    )
    assert column.status_code == 200

    pipe = client.post(
        "/hydraulic/pipes/route",
        json={
            "project_id": project_id,
            "revision_id": revision_id,
            "floor": "L1",
            "network_type": "cold_water",
            "start": [0.0, 0.0, 3.0],
            "end": [4.0, 0.0, 3.0],
            "diameter_mm": 32,
            "flow_lpm": 6.0,
            "slope_pct": 1.0,
        },
    )
    assert pipe.status_code == 200
    assert pipe.json()["vertical_logic"]["vertical_segment_count"] >= 1

    fixture = client.post(
        "/hydraulic/fixtures/place",
        json={
            "project_id": project_id,
            "revision_id": revision_id,
            "floor": "L1",
            "network_type": "cold_water",
            "fixture_type": "tap",
            "position": [4.0, 0.0, 3.0],
            "flow_lpm": 6.0,
        },
    )
    assert fixture.status_code == 200

    assign_network = client.post(
        "/hydraulic/network/assign",
        json={"project_id": project_id, "revision_id": revision_id, "floor": "L1", "network_type": "cold_water"},
    )
    assert assign_network.status_code == 200

    dimension_network = client.post(
        "/hydraulic/network/dimension",
        json={"project_id": project_id, "revision_id": revision_id, "floor": "L1", "network_type": "cold_water"},
    )
    assert dimension_network.status_code == 200
    assert dimension_network.json()["vertical_logic"]["status"] == "stable"

    hydraulic_summary = client.get(f"/hydraulic/project/{project_id}/summary?revision_id={revision_id}")
    assert hydraulic_summary.status_code == 200
    hydraulic_payload = hydraulic_summary.json()["summary"]
    assert hydraulic_payload["vertical_logic"]["vertical_segment_count"] >= 1
    assert hydraulic_payload["vertical_logic"]["connected_fixture_count"] == hydraulic_payload["vertical_logic"]["fixture_count"]

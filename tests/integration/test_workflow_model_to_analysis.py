from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path, rel_file: str, module_prefix: str):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    os.environ["AURION_UNIFIED_CATALOG_REGISTRY"] = str(tmpdir / "unified_catalog_registry.json")

    module_name = f"{module_prefix}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(project_root / rel_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {rel_file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def test_workflow_model_to_analysis_surface_includes_knowledge_actions(tmp_path):
    client = TestClient(_load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "workflow_model_analysis"))

    project_id = "WORKFLOW_MODEL_ANALYSIS"
    create_project = client.post(
        "/projects",
        json={"project_id": project_id, "name": "Workflow Model Analysis", "description": "integration"},
    )
    assert create_project.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "workflow", "created_by": "integration-test"},
    )
    assert revision.status_code == 200
    revision_id = revision.json()["revision_id"]

    knowledge = client.get("/knowledge/summary")
    assert knowledge.status_code == 200
    assert knowledge.json()["source_count"] >= 1

    materials = client.get("/ai/materials/library", params={"discipline": "interior", "category": "wall"})
    assert materials.status_code == 200
    assert materials.json()["count"] >= 1

    catalog = client.get("/catalog/items")
    assert catalog.status_code == 200
    preset_ids = {item["item_id"] for item in catalog.json()["items"]}
    assert "preset-door-standard-br" in preset_ids

    create_layout = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/interior/layout",
        json={
            "id": "INT_WORKFLOW",
            "space_id": "ROOM_01",
            "layout_type": "furniture_layout",
            "furniture": [
                {"id": "WALL_A", "type": "wall", "position": [0.0, 0.0, 0.0], "dimensions": [4.0, 0.14, 2.8]},
                {"id": "DOOR_A", "type": "door", "position": [0.2, 0.8, 0.0], "dimensions": [0.8, 0.14, 2.1]},
            ],
            "zones": [{"id": "ZONE_A", "name": "ROOM_01", "origin": [-2.0, -2.0, 0.0], "width_m": 4.0, "depth_m": 4.0}],
        },
    )
    assert create_layout.status_code == 200

    hosted = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/elements/update",
        json={"element_id": "DOOR_A", "discipline": "interior", "position": [0.8, 0.1, 0.0]},
    )
    assert hosted.status_code == 200
    assert hosted.json()["element"]["host_id"] == "WALL_A"

    create_circuit = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/circuits",
        json={"id": "CIR_A", "path_start": [0, 0, 2.6], "path_end": [4, 0, 2.6]},
    )
    assert create_circuit.status_code == 200
    for index in range(9):
        response = client.post(
            f"/projects/{project_id}/revisions/{revision_id}/electrical/points",
            json={
                "id": f"PNT_{index}",
                "point_type": "outlet",
                "position": [index * 0.2, 0.0, 0.3],
                "power_w": 900,
                "circuit_id": "CIR_A",
            },
        )
        assert response.status_code == 200

    dimensioning = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning",
        json={},
    )
    assert dimensioning.status_code == 200

    analysis = client.get(f"/projects/{project_id}/revisions/{revision_id}/analysis/electrical")
    assert analysis.status_code == 200
    payload = analysis.json()
    assert payload["issue_groups"]
    assert any(group.get("knowledge_refs") for group in payload["issue_groups"])
    assert any(group.get("next_actions") for group in payload["issue_groups"])

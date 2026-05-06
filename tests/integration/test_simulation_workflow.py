from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

import apps.orchestrator.orchestrator_app as modular_orchestrator


def test_simulation_workflow_create_project_to_district(monkeypatch):
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)
    client = TestClient(modular_orchestrator.app)

    project_id = f"SIM_FLOW_{uuid.uuid4().hex[:8]}"
    create_payload = {
        "project_id": project_id,
        "name": "Simulation Workflow Project",
        "description": "Workflow integration validation",
        "metadata": {"scenario": "workflow"},
    }

    create_response = client.post("/projects", json=create_payload)
    assert create_response.status_code == 200
    created_project = create_response.json()
    assert created_project["project_id"] == project_id

    city_model_response = client.get("/simulation/city-model", params={"project_id": project_id})
    assert city_model_response.status_code == 200
    city_model_payload = city_model_response.json()
    assert city_model_payload["status"] == "generated"
    assert city_model_payload["city_model"]["project_id"] == project_id

    metrics_response = client.post(
        "/simulation/urban-metrics",
        json={"project_id": project_id, "city_model": city_model_payload["city_model"]},
    )
    assert metrics_response.status_code == 200
    metrics_payload = metrics_response.json()
    assert set(metrics_payload.keys()) == {"density", "floor_area_ratio", "open_space_ratio"}

    buildings = city_model_payload["city_model"].get("buildings", [])
    energy_response = client.post(
        "/simulation/energy-district",
        json={"project_id": project_id, "buildings": buildings},
    )
    assert energy_response.status_code == 200
    energy_payload = energy_response.json()
    assert set(energy_payload.keys()) == {"energy_demand", "peak_load", "warnings"}
    assert isinstance(energy_payload["warnings"], list)

from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.orchestrator_app as stage5_orchestrator


def _clients(monkeypatch):
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)
    return [
        TestClient(stage5_orchestrator.app),
        TestClient(modular_orchestrator.app),
        TestClient(backend_orchestrator.app),
    ]


def test_simulation_city_model_contract_across_entrypoints(monkeypatch):
    for client in _clients(monkeypatch):
        response = client.get("/simulation/city-model", params={"project_id": "SIM_CONTRACT_001"})
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "generated"
        assert isinstance(payload["city_model"], dict)
        assert isinstance(payload["warnings"], list)


def test_simulation_urban_metrics_contract_across_entrypoints(monkeypatch):
    metrics_payload = {
        "project_id": "SIM_CONTRACT_002",
        "city_model": {
            "plots": [{"id": "P1", "area": 200.0}, {"id": "P2", "area": 200.0}],
            "buildings": [{"id": "B1", "floor_area": 100.0}, {"id": "B2", "floor_area": 80.0}],
            "geometry": {"site_area": 400.0},
        },
    }

    for client in _clients(monkeypatch):
        response = client.post("/simulation/urban-metrics", json=metrics_payload)
        assert response.status_code == 200
        payload = response.json()
        assert set(payload.keys()) == {"density", "floor_area_ratio", "open_space_ratio"}
        assert payload["density"] == 1.0
        assert payload["floor_area_ratio"] == 0.45
        assert 0.0 <= payload["open_space_ratio"] <= 1.0


def test_simulation_energy_district_contract_across_entrypoints(monkeypatch):
    energy_payload = {
        "project_id": "SIM_CONTRACT_003",
        "buildings": [
            {"id": "B1", "floor_area": 100.0, "usage": "residential"},
            {"id": "B2", "floor_area": 200.0, "usage": "office"},
        ],
    }

    for client in _clients(monkeypatch):
        response = client.post("/simulation/energy-district", json=energy_payload)
        assert response.status_code == 200
        payload = response.json()
        assert set(payload.keys()) == {"energy_demand", "peak_load", "warnings"}
        assert payload["energy_demand"] == 35000.0
        assert payload["peak_load"] == 7000.0
        assert isinstance(payload["warnings"], list)


def test_simulation_invalid_payload_rejected(monkeypatch):
    for client in _clients(monkeypatch):
        response = client.post("/simulation/urban-metrics", json={"project_id": "", "city_model": {}})
        assert response.status_code == 400


def test_simulation_invalid_project_id_rejected(monkeypatch):
    for client in _clients(monkeypatch):
        response = client.get("/simulation/city-model", params={"project_id": ""})
        assert response.status_code == 400

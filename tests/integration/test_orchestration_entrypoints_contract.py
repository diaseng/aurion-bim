"""
Minimum contract checks for orchestration entrypoints.

Goal: keep compatibility while documenting current differences across
the three active entrypoints.
"""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

import apps.orchestrator_app as stage5_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.backend_orchestrator.app as backend_orchestrator


def _assert_basic_health_payload(data: dict) -> None:
    assert isinstance(data, dict)
    assert data.get("status") == "ok"
    assert isinstance(data.get("service"), str)


def test_orchestration_entrypoints_health_and_registry_contract(monkeypatch):
    # Avoid external engine probing during contract checks.
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)

    clients = [
        TestClient(stage5_orchestrator.app),
        TestClient(modular_orchestrator.app),
        TestClient(backend_orchestrator.app),
    ]

    for client in clients:
        health = client.get("/health")
        assert health.status_code == 200
        _assert_basic_health_payload(health.json())

        registry = client.get("/registry")
        assert registry.status_code == 200
        assert isinstance(registry.json(), dict)
        assert "engines" in registry.json()

        engines_health = client.get("/api/health/engines")
        assert engines_health.status_code == 200
        assert isinstance(engines_health.json(), dict)

        registry_health = client.get("/registry/health")
        assert registry_health.status_code == 200
        assert isinstance(registry_health.json(), dict)


def _project_view(payload: dict) -> dict:
    if isinstance(payload.get("project"), dict):
        view = dict(payload["project"])
        if "project_id" not in view and "id" in view:
            view["project_id"] = view["id"]
        if "status" not in view and isinstance(payload.get("status"), str):
            view["status"] = payload["status"]
        return view
    return payload


def test_project_create_canonical_contract_across_entrypoints(monkeypatch):
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)

    clients = [
        TestClient(stage5_orchestrator.app),
        TestClient(modular_orchestrator.app),
        TestClient(backend_orchestrator.app),
    ]

    for idx, client in enumerate(clients):
        payload = {
            "name": f"S3 Canonical {idx}",
            "description": "canonical contract validation",
            "metadata": {"source": "test", "run_id": str(uuid.uuid4())},
        }
        response = client.post("/projects", json=payload)
        assert response.status_code == 200

        project = _project_view(response.json())
        assert isinstance(project.get("project_id"), str)
        assert project["project_id"]
        assert project.get("name") == payload["name"]
        assert isinstance(project.get("created_at"), str)
        assert project.get("created_at")
        assert project.get("status") == "created"


def test_project_create_legacy_payloads_remain_accepted(monkeypatch):
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)

    stage5_client = TestClient(stage5_orchestrator.app)
    modular_client = TestClient(modular_orchestrator.app)
    backend_client = TestClient(backend_orchestrator.app)

    stage5_legacy = {
        "project_id": f"legacy_stage5_{uuid.uuid4().hex[:8]}",
        "name": "Legacy Stage5",
        "description": "legacy payload",
        "address": "Test Address",
    }
    assert stage5_client.post("/projects", json=stage5_legacy).status_code == 200

    modular_legacy = {
        "project_id": f"legacy_mod_{uuid.uuid4().hex[:8]}",
        "name": "Legacy Modular",
        "description": "legacy payload",
    }
    assert modular_client.post("/projects", json=modular_legacy).status_code == 200

    backend_legacy = {
        "id": f"legacy_backend_{uuid.uuid4().hex[:8]}",
        "name": "Legacy Backend",
        "description": "legacy payload",
        "created_at": "2026-03-10T00:00:00Z",
        "updated_at": "2026-03-10T00:00:00Z",
    }
    assert backend_client.post("/projects", json=backend_legacy).status_code == 200

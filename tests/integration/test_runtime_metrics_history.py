from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.orchestrator_app as stage5_orchestrator
from apps.core.runtime_metrics import reset_runtime_metrics


def _clients(monkeypatch):
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.delenv("AURION_ADMIN_TOKEN", raising=False)
    reset_runtime_metrics()
    return [
        TestClient(stage5_orchestrator.app),
        TestClient(modular_orchestrator.app),
        TestClient(backend_orchestrator.app),
    ]


def test_system_metrics_history_contract_across_entrypoints(monkeypatch):
    for client in _clients(monkeypatch):
        client.get("/health")
        client.get("/this-route-does-not-exist")

        response = client.get("/system/metrics/history", params={"limit": 20})
        assert response.status_code == 200
        payload = response.json()

        assert "samples" in payload
        assert "ts" in payload
        assert isinstance(payload["samples"], list)
        assert payload["samples"]

        latest = payload["samples"][-1]
        assert "timestamp" in latest
        assert "request_count" in latest
        assert "error_count" in latest
        assert "active_plugins" in latest
        assert "simulation_runs" in latest
        assert isinstance(latest["request_count"], int)
        assert isinstance(latest["error_count"], int)
        assert latest["request_count"] >= 1


def test_system_metrics_history_invalid_limit(monkeypatch):
    for client in _clients(monkeypatch):
        response = client.get("/system/metrics/history", params={"limit": 0})
        assert response.status_code == 400

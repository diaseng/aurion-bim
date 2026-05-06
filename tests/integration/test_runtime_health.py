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


def test_system_health_contract_across_entrypoints(monkeypatch):
    for client in _clients(monkeypatch):
        response = client.get("/system/health")
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "ok"
        assert "uptime" in payload
        assert "engines" in payload
        assert "plugins" in payload
        assert "simulation" in payload


def test_system_ready_contract_across_entrypoints(monkeypatch):
    for client in _clients(monkeypatch):
        response = client.get("/system/ready")
        assert response.status_code == 200
        payload = response.json()
        assert isinstance(payload.get("ready"), bool)
        checks = payload.get("checks", {})
        assert checks.get("core_modules_loaded") is True
        assert checks.get("rbac_active") is True
        assert checks.get("audit_logger_accessible") is True
        assert checks.get("plugins_registry_available") is True


def test_system_metrics_basic_contract_across_entrypoints(monkeypatch):
    for client in _clients(monkeypatch):
        # Trigger at least one request before reading metrics.
        _ = client.get("/health")

        response = client.get("/system/metrics/basic")
        assert response.status_code == 200
        payload = response.json()
        assert "request_count" in payload
        assert "error_count" in payload
        assert "active_plugins" in payload
        assert "simulation_runs" in payload
        assert isinstance(payload["request_count"], int)
        assert isinstance(payload["error_count"], int)
        assert isinstance(payload["active_plugins"], int)
        assert isinstance(payload["simulation_runs"], int)

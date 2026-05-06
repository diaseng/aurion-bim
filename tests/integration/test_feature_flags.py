from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
from apps.core.feature_flags import get_feature_flags, is_feature_enabled


def test_feature_flags_default_true(monkeypatch):
    monkeypatch.delenv("AURION_FEATURE_FLAGS", raising=False)
    flags = get_feature_flags()

    assert flags["ENABLE_AI"] is True
    assert flags["ENABLE_SIMULATION"] is True
    assert flags["ENABLE_PLUGINS"] is True
    assert is_feature_enabled("ENABLE_SIMULATION") is True


def test_feature_flags_env_override(monkeypatch):
    monkeypatch.setenv(
        "AURION_FEATURE_FLAGS",
        '{"ENABLE_AI": false, "ENABLE_SIMULATION": false, "ENABLE_PLUGINS": true}',
    )
    flags = get_feature_flags()

    assert flags["ENABLE_AI"] is False
    assert flags["ENABLE_SIMULATION"] is False
    assert flags["ENABLE_PLUGINS"] is True


def test_simulation_feature_flag_disables_endpoint(monkeypatch):
    monkeypatch.setenv("AURION_FEATURE_FLAGS", "ENABLE_SIMULATION=false")
    monkeypatch.delenv("AURION_ADMIN_TOKEN", raising=False)
    client = TestClient(backend_orchestrator.app)

    response = client.get("/simulation/city-model", params={"project_id": "FLAG_SIM_001"})
    assert response.status_code == 503


def test_plugins_feature_flag_disables_endpoint(monkeypatch):
    monkeypatch.setenv("AURION_FEATURE_FLAGS", "ENABLE_PLUGINS=false")
    monkeypatch.delenv("AURION_ADMIN_TOKEN", raising=False)
    client = TestClient(backend_orchestrator.app)

    response = client.get("/plugins/list")
    assert response.status_code == 503

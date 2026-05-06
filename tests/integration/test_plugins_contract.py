from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.orchestrator_app as stage5_orchestrator


def _client() -> TestClient:
    return TestClient(backend_orchestrator.app)


def _first_plugin_name(client: TestClient) -> str:
    response = client.get("/plugins/list")
    assert response.status_code == 200
    payload = response.json()
    plugins = payload.get("plugins") or []
    assert isinstance(plugins, list)
    assert plugins
    return plugins[0]["name"]


def test_plugins_list_contract():
    client = _client()

    response = client.get("/plugins/list")
    assert response.status_code == 200

    payload = response.json()
    assert "plugins" in payload
    assert isinstance(payload["plugins"], list)
    assert payload["plugins"]

    first = payload["plugins"][0]
    assert isinstance(first.get("name"), str)
    assert isinstance(first.get("description"), str)
    assert isinstance(first.get("version"), str)
    assert first.get("status") in ("available", "installed")


def test_plugins_install_with_valid_payload():
    client = _client()
    plugin_name = _first_plugin_name(client)

    response = client.post("/plugins/install", json={"plugin_name": plugin_name})
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "installed"
    assert payload["plugin_name"] == plugin_name


def test_plugins_install_accepts_legacy_name_payload():
    client = _client()
    plugin_name = _first_plugin_name(client)

    response = client.post("/plugins/install", json={"name": plugin_name})
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "installed"
    assert payload["plugin_name"] == plugin_name


def test_plugins_install_rejects_invalid_payload():
    client = _client()

    response = client.post("/plugins/install", json={})
    assert response.status_code == 400


def test_plugins_execute_with_valid_payload():
    client = _client()
    plugin_name = _first_plugin_name(client)
    install_response = client.post("/plugins/install", json={"plugin_name": plugin_name})
    assert install_response.status_code == 200

    response = client.post(
        "/plugins/execute",
        json={"plugin_name": plugin_name, "payload": {"sample": "value"}},
    )
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "executed"
    assert payload["plugin_name"] == plugin_name
    assert isinstance(payload["result"], dict)


def test_plugins_execute_with_unknown_plugin_returns_404():
    client = _client()

    response = client.post(
        "/plugins/execute",
        json={"plugin_name": "plugin_that_does_not_exist", "payload": {}},
    )
    assert response.status_code == 404


def test_plugins_list_available_across_orchestrator_entrypoints(monkeypatch):
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)

    clients = [
        TestClient(stage5_orchestrator.app),
        TestClient(modular_orchestrator.app),
        TestClient(backend_orchestrator.app),
    ]

    for client in clients:
        response = client.get("/plugins/list")
        assert response.status_code == 200
        payload = response.json()
        assert isinstance(payload.get("plugins"), list)

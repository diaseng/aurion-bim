from __future__ import annotations

import json
import uuid

from fastapi.testclient import TestClient
import requests

import apps.backend_orchestrator.app as backend_orchestrator


class _MockProxyResponse:
    def __init__(self, payload: dict, status_code: int = 200):
        self.status_code = status_code
        self.headers = {"content-type": "application/json"}
        self.content = json.dumps(payload).encode("utf-8")


def test_backend_latest_route_and_revision_create_follow_core_state(tmp_path, monkeypatch):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    backend_orchestrator.projects_db.clear()

    client = TestClient(backend_orchestrator.app)
    project_id = f"BACKEND_REV_{uuid.uuid4().hex[:8]}"

    create_response = client.post(
        "/projects",
        json={"project_id": project_id, "name": "Backend Revision Hardening"},
    )
    assert create_response.status_code == 200

    no_revision_response = client.get(f"/projects/{project_id}/latest")
    assert no_revision_response.status_code == 404

    revision_response = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "initial backend revision", "created_by": "integration-test"},
    )
    assert revision_response.status_code == 200, revision_response.text
    revision_payload = revision_response.json()
    assert revision_payload["project_id"] == project_id
    assert revision_payload["revision_id"] == "r0001"

    latest_response = client.get(f"/projects/{project_id}/latest")
    assert latest_response.status_code == 200, latest_response.text
    latest_payload = latest_response.json()
    assert latest_payload["revision_id"] == "r0001"
    assert latest_payload["latest_revision"]["revision_id"] == "r0001"
    assert latest_payload["project"]["project_id"] == project_id
    assert latest_payload["project"]["active_revision"] == "r0001"

    project_response = client.get(f"/projects/{project_id}")
    assert project_response.status_code == 200, project_response.text
    assert project_response.json()["active_revision"] == "r0001"

    revisions_response = client.get(f"/projects/{project_id}/revisions")
    assert revisions_response.status_code == 200, revisions_response.text
    revisions_payload = revisions_response.json()
    assert len(revisions_payload) == 1
    assert revisions_payload[0]["revision_id"] == "r0001"


def test_backend_module_proxy_defaults_include_mercurio_and_saturno(monkeypatch):
    captured: list[tuple[str, str]] = []

    def fake_request(method: str, url: str, **_: object):
        captured.append((method.upper(), url))
        return _MockProxyResponse({"ok": True, "proxied_url": url, "method": method.upper()})

    monkeypatch.setattr(backend_orchestrator.requests, "request", fake_request)
    client = TestClient(backend_orchestrator.app)

    saturno_response = client.post("/saturno/projects/PROXY_ROUTE_001/publish", json={})
    assert saturno_response.status_code == 200, saturno_response.text
    assert saturno_response.json()["proxied_url"].endswith("/saturno/projects/PROXY_ROUTE_001/publish")

    mercurio_response = client.post("/mercurio/projects/PROXY_ROUTE_001/load", json={})
    assert mercurio_response.status_code == 200, mercurio_response.text
    assert mercurio_response.json()["proxied_url"].endswith("/mercurio/projects/PROXY_ROUTE_001/load")

    assert ("POST", "http://127.0.0.1:8001/saturno/projects/PROXY_ROUTE_001/publish") in captured
    assert ("POST", "http://127.0.0.1:7040/mercurio/projects/PROXY_ROUTE_001/load") in captured


def test_backend_module_proxy_returns_503_when_upstream_is_unavailable(monkeypatch):
    def failing_request(method: str, url: str, **_: object):
        raise requests.ConnectionError(f"connection refused for {url}")

    monkeypatch.setattr(backend_orchestrator.requests, "request", failing_request)
    client = TestClient(backend_orchestrator.app)

    response = client.post("/mercurio/projects/PROXY_ROUTE_503/load", json={})
    assert response.status_code == 503, response.text
    payload = response.json()
    assert payload["error"] == "upstream_unavailable"
    assert payload["detail"]["failure_class"] == "proxy_mismatch"
    assert payload["detail"]["module"] == "mercurio"


def test_vesta_proxy_returns_503_when_engine_is_unavailable(monkeypatch):
    def failing_request(method: str, url: str, **_: object):
        raise requests.ConnectionError(f"connection refused for {url}")

    monkeypatch.setattr(backend_orchestrator.requests, "request", failing_request)
    client = TestClient(backend_orchestrator.app)

    response = client.post("/vesta/scene/default", json={"project_id": "PROXY_VESTA_503"})
    assert response.status_code == 503, response.text
    payload = response.json()
    assert payload["error"] == "upstream_unavailable"
    assert payload["detail"]["failure_class"] == "proxy_mismatch"
    assert payload["detail"]["module"] == "vesta"

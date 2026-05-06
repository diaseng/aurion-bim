from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
from apps.admin import admin_app
from apps.core.audit import reset_audit_logger


TEST_ADMIN_TOKEN = "audit-read-token"


def _auth_headers(role: str, actor: str = "tester") -> dict:
    return {
        "Authorization": f"Bearer {TEST_ADMIN_TOKEN}",
        "X-Aurion-Role": role,
        "X-Aurion-Actor": actor,
    }


def test_admin_audit_logs_filtering(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_AUDIT_PATH", str(tmp_path / "audit"))
    reset_audit_logger()

    backend_client = TestClient(backend_orchestrator.app)
    admin_client = TestClient(admin_app.app)

    operator_headers = _auth_headers(role="operator", actor="operator_user")
    viewer_headers = _auth_headers(role="viewer", actor="viewer_user")
    audit_reader_headers = _auth_headers(role="viewer", actor="audit_reader")

    assert backend_client.get("/plugins/list", headers=operator_headers).status_code == 200
    assert (
        backend_client.get(
            "/simulation/city-model",
            params={"project_id": "AUDIT_READ_001"},
            headers=operator_headers,
        ).status_code
        == 200
    )
    assert (
        backend_client.post(
            "/plugins/execute",
            json={"plugin_name": "ifc_validator", "payload": {}},
            headers=viewer_headers,
        ).status_code
        == 403
    )

    actor_filtered = admin_client.get(
        "/admin/audit/logs",
        params={"actor": "operator_user", "limit": 20},
        headers=audit_reader_headers,
    )
    assert actor_filtered.status_code == 200
    actor_payload = actor_filtered.json()
    assert actor_payload["count"] >= 1
    assert all(entry.get("actor") == "operator_user" for entry in actor_payload["logs"])

    denied_filtered = admin_client.get(
        "/admin/audit/logs",
        params={"action": "plugins.execute", "status": "denied:403", "limit": 20},
        headers=audit_reader_headers,
    )
    assert denied_filtered.status_code == 200
    denied_payload = denied_filtered.json()
    assert denied_payload["count"] >= 1
    assert all(entry.get("action") == "plugins.execute" for entry in denied_payload["logs"])
    assert all(entry.get("status") == "denied:403" for entry in denied_payload["logs"])


def test_admin_audit_logs_invalid_limit(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_AUDIT_PATH", str(tmp_path / "audit"))
    reset_audit_logger()

    admin_client = TestClient(admin_app.app)
    response = admin_client.get("/admin/audit/logs", params={"limit": 0}, headers=_auth_headers("admin", "owner"))
    assert response.status_code == 400

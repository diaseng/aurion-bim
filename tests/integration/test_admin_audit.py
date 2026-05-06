from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
from apps.admin import admin_app
from apps.core.audit import get_recent_admin_actions, reset_audit_logger


TEST_ADMIN_TOKEN = "rbac-audit-token"


def _auth_headers(role: str, actor: str = "tester") -> dict:
    return {
        "Authorization": f"Bearer {TEST_ADMIN_TOKEN}",
        "X-Aurion-Role": role,
        "X-Aurion-Actor": actor,
    }


def test_operator_allowed_actions_are_audited(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    reset_audit_logger()

    client = TestClient(backend_orchestrator.app)
    headers = _auth_headers(role="operator", actor="operator_user")

    plugins_resp = client.get("/plugins/list", headers=headers)
    assert plugins_resp.status_code == 200

    simulation_resp = client.get(
        "/simulation/city-model",
        params={"project_id": "RBAC_SIM_001"},
        headers=headers,
    )
    assert simulation_resp.status_code == 200

    logs = get_recent_admin_actions(limit=20)
    assert logs

    plugins_log = next((entry for entry in logs if entry.get("action") == "plugins.read"), None)
    simulation_log = next((entry for entry in logs if entry.get("action") == "simulation.run"), None)

    assert plugins_log is not None
    assert plugins_log["status"] == "success"
    assert plugins_log["actor"] == "operator_user"
    assert plugins_log["role"] == "operator"

    assert simulation_log is not None
    assert simulation_log["status"] == "success"
    assert simulation_log["actor"] == "operator_user"
    assert simulation_log["role"] == "operator"


def test_viewer_denied_execute_is_audited(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    reset_audit_logger()

    client = TestClient(backend_orchestrator.app)
    headers = _auth_headers(role="viewer", actor="viewer_user")

    denied_resp = client.post(
        "/plugins/execute",
        json={"plugin_name": "ifc_validator", "payload": {}},
        headers=headers,
    )
    assert denied_resp.status_code == 403

    logs = get_recent_admin_actions(limit=20)
    denied_log = next((entry for entry in logs if entry.get("action") == "plugins.execute"), None)
    assert denied_log is not None
    assert denied_log["status"] == "denied:403"
    assert denied_log["actor"] == "viewer_user"
    assert denied_log["role"] == "viewer"


def test_viewer_can_read_admin_endpoints_and_audit_is_recorded(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(admin_app.orchestrator_app, "ENGINES", [], raising=False)
    reset_audit_logger()

    client = TestClient(admin_app.app)
    headers = _auth_headers(role="viewer", actor="viewer_reader")

    response = client.get("/admin/system/health", headers=headers)
    assert response.status_code == 200

    logs = get_recent_admin_actions(limit=20)
    admin_log = next((entry for entry in logs if entry.get("action") == "admin.read.system_health"), None)
    assert admin_log is not None
    assert admin_log["status"] == "success"
    assert admin_log["actor"] == "viewer_reader"
    assert admin_log["role"] == "viewer"

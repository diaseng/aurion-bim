from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
from apps.admin import admin_app
from apps.core.audit import reset_audit_logger
from apps.core.runtime_metrics import reset_runtime_metrics


TEST_ADMIN_TOKEN = "backup-token"


def _auth_headers(role: str, actor: str = "tester") -> dict:
    return {
        "Authorization": f"Bearer {TEST_ADMIN_TOKEN}",
        "X-Aurion-Role": role,
        "X-Aurion-Actor": actor,
    }


def test_admin_backup_creates_local_snapshot(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_AUDIT_PATH", str(tmp_path / "audit"))
    reset_audit_logger()
    reset_runtime_metrics()

    backend_client = TestClient(backend_orchestrator.app)
    admin_client = TestClient(admin_app.app)

    seed_headers = _auth_headers(role="admin", actor="backup_seed")
    assert backend_client.get("/plugins/list", headers=seed_headers).status_code == 200
    assert backend_client.get("/system/metrics/basic").status_code == 200

    response = admin_client.post("/admin/system/backup", headers=_auth_headers(role="admin", actor="backup_admin"))
    assert response.status_code == 200
    payload = response.json()

    assert payload["status"] == "created"
    backup_path = Path(payload["path"])
    assert backup_path.exists()
    assert (backup_path / "config" / "runtime_config.json").exists()
    assert (backup_path / "metrics" / "runtime_metrics_history.json").exists()
    assert (backup_path / "manifest.json").exists()

    audit_files = list((backup_path / "audit").glob("*.jsonl"))
    assert audit_files


def test_backup_denied_for_viewer_role(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_AUDIT_PATH", str(tmp_path / "audit"))
    reset_audit_logger()

    admin_client = TestClient(admin_app.app)
    response = admin_client.post("/admin/system/backup", headers=_auth_headers(role="viewer", actor="viewer_user"))
    assert response.status_code == 403

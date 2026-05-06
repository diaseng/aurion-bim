from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
from apps.admin import admin_app
from apps.core.audit import reset_audit_logger
from apps.core.runtime_metrics import reset_runtime_metrics


TEST_ADMIN_TOKEN = "restore-token"


def _auth_headers(role: str, actor: str = "tester") -> dict:
    return {
        "Authorization": f"Bearer {TEST_ADMIN_TOKEN}",
        "X-Aurion-Role": role,
        "X-Aurion-Actor": actor,
    }


def test_backup_restore_roundtrip(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_AUDIT_PATH", str(tmp_path / "audit"))
    monkeypatch.setenv("AURION_BACKUP_PATH", str(tmp_path / "backups"))
    reset_audit_logger()
    reset_runtime_metrics()

    backend_client = TestClient(backend_orchestrator.app)
    admin_client = TestClient(admin_app.app)

    headers = _auth_headers(role="admin", actor="restore_admin")
    assert backend_client.get("/plugins/list", headers=headers).status_code == 200
    assert (
        backend_client.get(
            "/simulation/city-model",
            params={"project_id": "RESTORE_001"},
            headers=headers,
        ).status_code
        == 200
    )

    pre_backup_metrics = backend_client.get("/system/metrics/basic").json()
    backup_response = admin_client.post("/admin/system/backup", headers=headers)
    assert backup_response.status_code == 200
    backup_payload = backup_response.json()
    backup_path = Path(backup_payload["path"])

    assert (backup_path / "backup_manifest.json").exists()
    assert (backup_path / "manifest.json").exists()

    # Disturb runtime state before restore.
    reset_runtime_metrics()
    audit_dir = Path(tmp_path / "audit")
    for file_path in audit_dir.glob("*.jsonl"):
        file_path.unlink(missing_ok=True)

    restore_response = admin_client.post(
        "/admin/system/restore",
        json={"path": str(backup_path)},
        headers=headers,
    )
    assert restore_response.status_code == 200
    restore_payload = restore_response.json()
    assert restore_payload["status"] == "restored"
    assert restore_payload["restored_audit_files"] >= 1

    post_restore_metrics = backend_client.get("/system/metrics/basic").json()
    assert post_restore_metrics["request_count"] >= pre_backup_metrics["request_count"]
    assert list(audit_dir.glob("*.jsonl"))
    assert (tmp_path / "config" / "runtime_config_restored.json").exists()
    assert (tmp_path / "metrics" / "runtime_metrics_history_restored.json").exists()


def test_restore_rejects_invalid_path(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ADMIN_TOKEN", TEST_ADMIN_TOKEN)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_AUDIT_PATH", str(tmp_path / "audit"))
    monkeypatch.setenv("AURION_BACKUP_PATH", str(tmp_path / "backups"))
    reset_audit_logger()

    admin_client = TestClient(admin_app.app)
    response = admin_client.post(
        "/admin/system/restore",
        json={"path": str(tmp_path / "backups" / "missing_backup")},
        headers=_auth_headers(role="admin", actor="restore_admin"),
    )
    assert response.status_code == 400

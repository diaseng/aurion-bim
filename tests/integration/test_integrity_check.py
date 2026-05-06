from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.orchestrator_app as stage5_orchestrator
from apps.core.runtime_metrics import reset_runtime_metrics


def _clients(monkeypatch, tmp_path):
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.delenv("AURION_ADMIN_TOKEN", raising=False)
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_AUDIT_PATH", str(tmp_path / "audit"))
    monkeypatch.setenv("AURION_BACKUP_PATH", str(tmp_path / "backups"))
    reset_runtime_metrics()
    return [
        TestClient(stage5_orchestrator.app),
        TestClient(modular_orchestrator.app),
        TestClient(backend_orchestrator.app),
    ]


def test_system_integrity_contract_across_entrypoints(monkeypatch, tmp_path):
    for client in _clients(monkeypatch, tmp_path):
        response = client.get("/system/integrity")
        assert response.status_code == 200
        payload = response.json()
        assert payload["integrity"] == "ok"
        assert "checks" in payload
        checks = payload["checks"]
        assert checks["audit_path_accessible"] is True
        assert checks["backup_path_accessible"] is True
        assert checks["config_loaded"] is True
        assert checks["feature_flags_valid"] is True

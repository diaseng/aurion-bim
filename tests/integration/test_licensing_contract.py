from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.orchestrator_app as stage5_orchestrator


def _clients(monkeypatch, tmp_path, licensing_api_enabled: bool = True, dev_mode: bool = False):
    monkeypatch.setenv("AURION_LICENSES_PATH", str(tmp_path / "licenses.json"))
    monkeypatch.setenv("AURION_ENV", "dev")
    monkeypatch.setenv("AURION_DEV_LICENSE_PATH", str(tmp_path / "dev_license.json"))
    if dev_mode:
        monkeypatch.setenv("AURION_DEV_MODE", "true")
    else:
        monkeypatch.delenv("AURION_DEV_MODE", raising=False)
    enabled_value = "true" if licensing_api_enabled else "false"
    monkeypatch.setenv("AURION_FEATURE_FLAGS", f"ENABLE_LICENSING_API={enabled_value}")
    monkeypatch.setenv("AURION_FEATURE_FLAGS_DEV", f"ENABLE_LICENSING_API={enabled_value}")
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)
    return [
        TestClient(stage5_orchestrator.app),
        TestClient(modular_orchestrator.app),
        TestClient(backend_orchestrator.app),
    ]


def test_licensing_trial_creation_contract_across_entrypoints(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path)):
        tenant_id = f"tenant_trial_{index}"
        response = client.post("/licensing/trial/start", json={"tenant_id": tenant_id, "days": 10})
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "started"
        assert payload["tenant_id"] == tenant_id
        assert payload["plan"] == "trial"
        assert payload["trial_active"] is True
        assert isinstance(payload.get("trial_expires"), str)
        assert payload["feature_enabled"] is True


def test_licensing_plan_update_contract_across_entrypoints(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path)):
        tenant_id = f"tenant_plan_{index}"
        response = client.post(
            "/licensing/plan/update",
            json={
                "tenant_id": tenant_id,
                "plan": "pro",
                "licensed_modules": ["solar", "esportes"],
            },
        )
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "updated"
        assert payload["tenant_id"] == tenant_id
        assert payload["plan"] == "pro"
        assert payload["trial_active"] is False
        assert payload["feature_enabled"] is True
        assert payload["entitlements"]["simulacao"] is True
        assert payload["entitlements"]["solar"] is True


def test_licensing_entitlement_check_contract_across_entrypoints(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path)):
        tenant_id = f"tenant_entitlement_{index}"
        update_response = client.post(
            "/licensing/plan/update",
            json={"tenant_id": tenant_id, "plan": "starter"},
        )
        assert update_response.status_code == 200

        allowed_response = client.post(
            "/licensing/check",
            json={"tenant_id": tenant_id, "module": "ifc"},
        )
        assert allowed_response.status_code == 200
        allowed_payload = allowed_response.json()
        assert allowed_payload["allowed"] is True
        assert allowed_payload["plan"] == "starter"
        assert allowed_payload["feature_enabled"] is True

        denied_response = client.post(
            "/licensing/check",
            json={"tenant_id": tenant_id, "module": "simulacao"},
        )
        assert denied_response.status_code == 200
        denied_payload = denied_response.json()
        assert denied_payload["allowed"] is False
        assert denied_payload["reason"] == "module_not_in_plan"


def test_licensing_feature_disabled_returns_fallback(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path, licensing_api_enabled=False)):
        tenant_id = f"tenant_disabled_{index}"
        response = client.get("/licensing/status", params={"tenant_id": tenant_id})
        assert response.status_code == 200
        payload = response.json()
        assert payload["tenant_id"] == tenant_id
        assert payload["feature_enabled"] is False
        assert payload["source"] == "fallback"


def test_licensing_invalid_check_payload_rejected(monkeypatch, tmp_path):
    for client in _clients(monkeypatch, tmp_path):
        response = client.post("/licensing/check", json={"tenant_id": "tenant_invalid", "module": ""})
        assert response.status_code == 422


def test_licensing_trial_reset_is_blocked_after_first_activation(monkeypatch, tmp_path):
    monkeypatch.delenv("AURION_ALLOW_TRIAL_RESET", raising=False)
    for index, client in enumerate(_clients(monkeypatch, tmp_path)):
        tenant_id = f"tenant_trial_lock_{index}"

        first_response = client.post(
            "/licensing/trial/start",
            json={
                "tenant_id": tenant_id,
                "days": 10,
                "device_fingerprint": f"device-{index}",
            },
        )
        assert first_response.status_code == 200
        first_payload = first_response.json()
        assert first_payload["status"] == "started"
        assert first_payload["trial_reset_blocked"] is False

        second_response = client.post(
            "/licensing/trial/start",
            json={
                "tenant_id": tenant_id,
                "days": 45,
                "device_fingerprint": f"device-{index}",
            },
        )
        assert second_response.status_code == 200
        second_payload = second_response.json()
        assert second_payload["status"] == "already_active"
        assert second_payload["trial_reset_blocked"] is True
        assert second_payload["trial_expires"] == first_payload["trial_expires"]
        assert second_payload["trial_activation_count"] == 1


def test_licensing_session_start_and_validate_across_entrypoints(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path)):
        tenant_id = f"tenant_session_{index}"
        device_fingerprint = f"device-session-{index}"

        start_response = client.post(
            "/licensing/session/start",
            json={
                "tenant_id": tenant_id,
                "device_fingerprint": device_fingerprint,
                "ttl_minutes": 30,
            },
        )
        assert start_response.status_code == 200
        start_payload = start_response.json()
        assert start_payload["valid"] is True
        assert isinstance(start_payload["session_id"], str)
        assert start_payload["feature_enabled"] is True
        assert start_payload["device_fingerprint_hash"]

        validate_response = client.post(
            "/licensing/session/validate",
            json={
                "tenant_id": tenant_id,
                "session_id": start_payload["session_id"],
                "device_fingerprint": device_fingerprint,
            },
        )
        assert validate_response.status_code == 200
        validate_payload = validate_response.json()
        assert validate_payload["valid"] is True
        assert validate_payload["reasons"] == []
        assert validate_payload["session_id"] == start_payload["session_id"]


def test_dev_license_mode_bypasses_trial_expiration_and_exposes_dev_mode(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path, dev_mode=True)):
        tenant_id = f"tenant_dev_{index}"
        status_response = client.get("/licensing/status", params={"tenant_id": tenant_id})
        assert status_response.status_code == 200
        status_payload = status_response.json()
        assert status_payload["license_mode"] == "dev"
        assert status_payload["license_source"].startswith("dev_")
        assert status_payload["commercial_status"] == "dev"
        assert status_payload["trial_active"] is False
        assert status_payload["payment_status"] == "active_subscription"

        trial_response = client.post("/licensing/trial/start", json={"tenant_id": tenant_id, "days": 1})
        assert trial_response.status_code == 200
        trial_payload = trial_response.json()
        assert trial_payload["status"] == "dev_mode"
        assert trial_payload["license_mode"] == "dev"

        session_response = client.post("/licensing/session/start", json={"tenant_id": tenant_id})
        assert session_response.status_code == 200
        session_payload = session_response.json()
        assert session_payload["valid"] is True
        assert session_payload["license_mode"] == "dev"


def test_dev_license_mode_is_blocked_in_production_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_ENV", "prod")
    monkeypatch.setenv("AURION_LICENSES_PATH", str(tmp_path / "licenses.json"))
    monkeypatch.setenv("AURION_DEV_LICENSE_PATH", str(tmp_path / "dev_license.json"))
    monkeypatch.setenv("AURION_DEV_MODE", "true")
    monkeypatch.setenv("AURION_FEATURE_FLAGS", "ENABLE_LICENSING_API=true")
    monkeypatch.setenv("AURION_FEATURE_FLAGS_PROD", "ENABLE_LICENSING_API=true")

    response = TestClient(backend_orchestrator.app).get("/licensing/status", params={"tenant_id": "tenant_prod"})
    assert response.status_code == 200
    payload = response.json()
    assert payload["license_mode"] == "trial"
    assert payload["license_source"] == "store"
    assert payload["trial_active"] is True

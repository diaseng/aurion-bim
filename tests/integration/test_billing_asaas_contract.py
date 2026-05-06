from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.orchestrator_app as stage5_orchestrator
from apps.licensing import asaas_client


def _clients(monkeypatch, tmp_path, billing_enabled: bool = True):
    monkeypatch.setenv("AURION_LICENSES_PATH", str(tmp_path / "licenses.json"))
    monkeypatch.setenv("AURION_BILLING_EVENTS_PATH", str(tmp_path / "billing_events.json"))
    monkeypatch.setenv("AURION_ENV", "dev")
    enabled_value = "true" if billing_enabled else "false"
    monkeypatch.setenv(
        "AURION_FEATURE_FLAGS",
        f"ENABLE_LICENSING_API=true,ENABLE_ASAAS_BILLING={enabled_value}",
    )
    monkeypatch.setenv(
        "AURION_FEATURE_FLAGS_DEV",
        f"ENABLE_LICENSING_API=true,ENABLE_ASAAS_BILLING={enabled_value}",
    )
    monkeypatch.setenv("ASAAS_MOCK_MODE", "true")
    monkeypatch.delenv("ASAAS_API_KEY", raising=False)
    monkeypatch.setattr(asaas_client, "_asaas_client", None, raising=False)
    monkeypatch.setattr(stage5_orchestrator, "ENGINES", [], raising=False)
    monkeypatch.setattr(modular_orchestrator, "ENGINES", [], raising=False)
    return [
        TestClient(stage5_orchestrator.app),
        TestClient(modular_orchestrator.app),
        TestClient(backend_orchestrator.app),
    ]


def _checkout_payload(tenant_id: str = "tenant_checkout"):
    return {
        "tenant_id": tenant_id,
        "plan": "pro",
        "billing_cycle": "monthly",
        "customer": {
            "name": "Billing Test",
            "email": "billing@aurion.local",
            "cpfCnpj": "00000000000",
        },
    }


def test_billing_checkout_session_contract_across_entrypoints(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path, billing_enabled=True)):
        tenant_id = f"tenant_checkout_{index}"
        response = client.post("/billing/checkout/session", json=_checkout_payload(tenant_id=tenant_id))
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "created"
        assert payload["provider"] == "asaas"
        assert payload["tenant_id"] == tenant_id
        assert isinstance(payload["checkout_url"], str)
        assert payload["feature_enabled"] is True

        status_response = client.get("/licensing/status", params={"tenant_id": tenant_id})
        assert status_response.status_code == 200
        status_payload = status_response.json()
        assert status_payload["payment_status"] == "pending_payment"
        assert status_payload["pending_plan"] == "pro"
        assert status_payload["external_checkout_id"]

        current_response = client.get("/billing/subscriptions/current", params={"tenant_id": tenant_id})
        assert current_response.status_code == 200
        current_payload = current_response.json()
        assert current_payload["tenant_id"] == tenant_id
        assert current_payload["payment_status"] == "pending_payment"


def test_billing_checkout_payload_invalid_rejected(monkeypatch, tmp_path):
    for client in _clients(monkeypatch, tmp_path, billing_enabled=True):
        response = client.post(
            "/billing/checkout/session",
            json={
                "tenant_id": "tenant_invalid",
                "plan": "pro",
                "billing_cycle": "monthly",
                "customer": {"name": "A"},
            },
        )
        assert response.status_code == 422


def test_billing_feature_flag_disabled(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path, billing_enabled=False)):
        tenant_id = f"tenant_disabled_{index}"
        response = client.post("/billing/checkout/session", json=_checkout_payload(tenant_id=tenant_id))
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "disabled"
        assert payload["feature_enabled"] is False


def test_billing_subscription_create_contract(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path, billing_enabled=True)):
        tenant_id = f"tenant_subscription_{index}"
        response = client.post("/billing/subscriptions/create", json=_checkout_payload(tenant_id=tenant_id))
        assert response.status_code == 200
        payload = response.json()
        assert payload["status"] == "created"
        assert payload["provider"] == "asaas"
        assert payload["tenant_id"] == tenant_id
        assert payload["external_subscription_id"]

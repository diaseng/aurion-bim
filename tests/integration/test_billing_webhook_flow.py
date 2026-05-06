from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.orchestrator_app as stage5_orchestrator
from apps.licensing import asaas_client


def _clients(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_LICENSES_PATH", str(tmp_path / "licenses.json"))
    monkeypatch.setenv("AURION_BILLING_EVENTS_PATH", str(tmp_path / "billing_events.json"))
    monkeypatch.setenv("AURION_ENV", "dev")
    monkeypatch.setenv(
        "AURION_FEATURE_FLAGS",
        "ENABLE_LICENSING_API=true,ENABLE_ASAAS_BILLING=true",
    )
    monkeypatch.setenv(
        "AURION_FEATURE_FLAGS_DEV",
        "ENABLE_LICENSING_API=true,ENABLE_ASAAS_BILLING=true",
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


def _checkout_payload(tenant_id: str):
    return {
        "tenant_id": tenant_id,
        "plan": "pro",
        "billing_cycle": "monthly",
        "customer": {
            "name": "Webhook Test",
            "email": "webhook@aurion.local",
            "cpfCnpj": "00000000000",
        },
    }


def test_billing_webhook_payment_confirmed_updates_licensing(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path)):
        tenant_id = f"tenant_webhook_{index}"
        checkout_response = client.post("/billing/checkout/session", json=_checkout_payload(tenant_id))
        assert checkout_response.status_code == 200
        checkout_payload = checkout_response.json()
        assert checkout_payload["status"] == "created"

        status_before = client.get("/licensing/status", params={"tenant_id": tenant_id})
        assert status_before.status_code == 200
        status_before_payload = status_before.json()
        assert status_before_payload["payment_status"] == "pending_payment"
        assert status_before_payload["pending_plan"] == "pro"

        webhook_payload = {
            "id": f"evt_pay_confirmed_{index}",
            "event": "PAYMENT_CONFIRMED",
            "payment": {
                "id": f"pay_{index}",
                "externalReference": tenant_id,
                "customer": status_before_payload.get("external_customer_id"),
                "subscription": f"sub_{index}",
                "paymentLink": checkout_payload.get("external_id"),
            },
        }
        webhook_response = client.post("/billing/webhooks/asaas", json=webhook_payload)
        assert webhook_response.status_code == 200
        webhook_result = webhook_response.json()
        assert webhook_result["status"] == "processed"
        assert webhook_result["payment_status"] == "active_subscription"

        webhook_duplicate = client.post("/billing/webhooks/asaas", json=webhook_payload)
        assert webhook_duplicate.status_code == 200
        duplicate_payload = webhook_duplicate.json()
        assert duplicate_payload["status"] == "ignored"
        assert duplicate_payload["reason"] == "duplicate"

        status_after = client.get("/licensing/status", params={"tenant_id": tenant_id})
        assert status_after.status_code == 200
        status_after_payload = status_after.json()
        assert status_after_payload["plan"] == "pro"
        assert status_after_payload["payment_status"] == "active_subscription"
        assert status_after_payload["commercial_status"] == "active_subscription"
        assert status_after_payload["pending_plan"] is None

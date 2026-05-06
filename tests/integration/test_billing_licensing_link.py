from __future__ import annotations

from fastapi.testclient import TestClient

import apps.backend_orchestrator.app as backend_orchestrator
import apps.orchestrator.orchestrator_app as modular_orchestrator
import apps.orchestrator_app as stage5_orchestrator
from apps.licensing import asaas_client


def _client(monkeypatch, tmp_path) -> TestClient:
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
    return TestClient(backend_orchestrator.app)


def _checkout_payload(tenant_id: str):
    return {
        "tenant_id": tenant_id,
        "plan": "pro",
        "billing_cycle": "quarterly",
        "customer": {
            "name": "Billing Link",
            "email": "link@aurion.local",
            "cpfCnpj": "00000000000",
        },
    }


def test_billing_webhook_links_active_subscription_to_licensing(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    tenant_id = "tenant_link_active"

    checkout_response = client.post("/billing/checkout/session", json=_checkout_payload(tenant_id))
    assert checkout_response.status_code == 200
    checkout_payload = checkout_response.json()
    assert checkout_payload["status"] == "created"
    assert checkout_payload["pending_plan"] == "pro"
    assert checkout_payload["billing_cycle"] == "quarterly"

    webhook_response = client.post(
        "/billing/webhooks/asaas",
        json={
            "id": "evt_link_confirmed",
            "event": "PAYMENT_CONFIRMED",
            "payment": {
                "customer": checkout_payload["external_customer_id"],
                "subscription": "sub_link_active",
                "paymentLink": checkout_payload["external_id"],
                "value": 840.0,
                "dueDate": "2026-06-17",
                "externalReference": tenant_id,
            },
            "subscription": {
                "id": "sub_link_active",
                "customer": checkout_payload["external_customer_id"],
                "cycle": "QUARTERLY",
                "value": 840.0,
                "status": "ACTIVE",
                "nextDueDate": "2026-06-17",
                "externalReference": tenant_id,
            },
        },
    )
    assert webhook_response.status_code == 200
    webhook_payload = webhook_response.json()
    assert webhook_payload["status"] == "processed"
    assert webhook_payload["payment_status"] == "active_subscription"
    assert webhook_payload["plan"] == "pro"

    licensing_response = client.get("/licensing/status", params={"tenant_id": tenant_id})
    assert licensing_response.status_code == 200
    licensing_payload = licensing_response.json()
    assert licensing_payload["plan"] == "pro"
    assert licensing_payload["payment_status"] == "active_subscription"
    assert licensing_payload["billing_cycle"] == "quarterly"
    assert licensing_payload["billing_amount"] == 840.0
    assert licensing_payload["billing_currency"] == "BRL"
    assert licensing_payload["next_due_date"] == "2026-06-17"
    assert licensing_payload["external_subscription_id"] == "sub_link_active"
    assert licensing_payload["pending_plan"] is None

    current_response = client.get("/billing/subscriptions/current", params={"tenant_id": tenant_id})
    assert current_response.status_code == 200
    current_payload = current_response.json()
    assert current_payload["plan"] == "pro"
    assert current_payload["amount"] == 840.0
    assert current_payload["next_due_date"] == "2026-06-17"


def test_billing_webhook_overdue_reflects_in_licensing_state(monkeypatch, tmp_path):
    client = _client(monkeypatch, tmp_path)
    tenant_id = "tenant_link_overdue"

    client.post("/billing/checkout/session", json=_checkout_payload(tenant_id))
    client.post(
        "/billing/webhooks/asaas",
        json={
            "id": "evt_link_active",
            "event": "PAYMENT_CONFIRMED",
            "payment": {
                "customer": "cus_active",
                "subscription": "sub_active",
                "paymentLink": "chk_active",
                "value": 840.0,
                "dueDate": "2026-06-17",
                "externalReference": tenant_id,
            },
            "subscription": {
                "id": "sub_active",
                "customer": "cus_active",
                "cycle": "QUARTERLY",
                "value": 840.0,
                "status": "ACTIVE",
                "nextDueDate": "2026-06-17",
                "externalReference": tenant_id,
            },
        },
    )

    overdue_response = client.post(
        "/billing/webhooks/asaas",
        json={
            "id": "evt_link_overdue",
            "event": "PAYMENT_OVERDUE",
            "payment": {
                "customer": "cus_active",
                "subscription": "sub_active",
                "paymentLink": "chk_active",
                "value": 840.0,
                "dueDate": "2026-06-17",
                "externalReference": tenant_id,
            },
            "subscription": {
                "id": "sub_active",
                "customer": "cus_active",
                "cycle": "QUARTERLY",
                "value": 840.0,
                "status": "OVERDUE",
                "nextDueDate": "2026-06-17",
                "externalReference": tenant_id,
            },
        },
    )
    assert overdue_response.status_code == 200
    overdue_payload = overdue_response.json()
    assert overdue_payload["payment_status"] == "overdue"

    licensing_response = client.get("/licensing/status", params={"tenant_id": tenant_id})
    assert licensing_response.status_code == 200
    licensing_payload = licensing_response.json()
    assert licensing_payload["plan"] == "pro"
    assert licensing_payload["payment_status"] == "overdue"
    assert licensing_payload["commercial_status"] == "overdue"

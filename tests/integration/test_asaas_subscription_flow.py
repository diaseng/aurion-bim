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


def _subscription_payload(tenant_id: str):
    return {
        "tenant_id": tenant_id,
        "plan": "pro",
        "billing_cycle": "quarterly",
        "customer": {
            "name": "Quarterly Billing",
            "email": "quarterly@aurion.local",
            "cpfCnpj": "00000000000",
        },
    }


def test_asaas_subscription_flow_supports_quarterly_and_cancel(monkeypatch, tmp_path):
    for index, client in enumerate(_clients(monkeypatch, tmp_path)):
        tenant_id = f"tenant_quarterly_flow_{index}"

        create_response = client.post("/billing/subscriptions/create", json=_subscription_payload(tenant_id))
        assert create_response.status_code == 200
        create_payload = create_response.json()
        assert create_payload["status"] == "created"
        assert create_payload["billing_cycle"] == "quarterly"
        assert create_payload["amount"] == 840.0
        assert create_payload["currency"] == "BRL"
        assert create_payload["pending_plan"] == "pro"
        assert create_payload["external_subscription_id"]

        licensing_response = client.get("/licensing/status", params={"tenant_id": tenant_id})
        assert licensing_response.status_code == 200
        licensing_payload = licensing_response.json()
        assert licensing_payload["pending_plan"] == "pro"
        assert licensing_payload["billing_cycle"] == "quarterly"
        assert licensing_payload["billing_amount"] == 840.0
        assert licensing_payload["billing_currency"] == "BRL"
        assert licensing_payload["payment_status"] == "pending_payment"

        current_response = client.get("/billing/subscriptions/current", params={"tenant_id": tenant_id})
        assert current_response.status_code == 200
        current_payload = current_response.json()
        assert current_payload["billing_cycle"] == "quarterly"
        assert current_payload["amount"] == 840.0
        assert current_payload["pending_plan"] == "pro"

        cancel_response = client.post(
            "/billing/subscriptions/cancel",
            json={"tenant_id": tenant_id},
        )
        assert cancel_response.status_code == 200
        cancel_payload = cancel_response.json()
        assert cancel_payload["status"] == "canceled"
        assert cancel_payload["payment_status"] == "canceled"

        licensing_after_cancel = client.get("/licensing/status", params={"tenant_id": tenant_id})
        assert licensing_after_cancel.status_code == 200
        licensing_after_cancel_payload = licensing_after_cancel.json()
        assert licensing_after_cancel_payload["payment_status"] == "canceled"
        assert licensing_after_cancel_payload["commercial_status"] == "canceled"

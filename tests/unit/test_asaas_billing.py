from __future__ import annotations

from apps.licensing.asaas_client import AsaasClient, parse_webhook_payload


def test_asaas_client_mock_subscription_supports_quarterly_cycle():
    client = AsaasClient(api_key="")

    payload = client.create_subscription(
        tenant_id="tenant_quarterly",
        plan="pro",
        billing_cycle="quarterly",
        customer_id="cus_mock_001",
        amount=840.0,
        next_due_date="2026-06-17",
    )

    assert payload["status"] == "PENDING"
    assert payload["cycle"] == "QUARTERLY"
    assert payload["value"] == 840.0
    assert payload["nextDueDate"] == "2026-06-17"


def test_parse_webhook_payload_maps_overdue_quarterly_subscription():
    normalized = parse_webhook_payload(
        {
            "id": "evt_overdue_001",
            "event": "PAYMENT_OVERDUE",
            "payment": {
                "customer": "cus_001",
                "subscription": "sub_001",
                "paymentLink": "chk_001",
                "value": 840.0,
                "dueDate": "2026-06-17",
            },
            "subscription": {
                "id": "sub_001",
                "customer": "cus_001",
                "cycle": "QUARTERLY",
                "value": 840.0,
                "status": "OVERDUE",
                "externalReference": "tenant_quarterly",
                "nextDueDate": "2026-06-17",
            },
        }
    )

    assert normalized["tenant_id"] == "tenant_quarterly"
    assert normalized["payment_status"] == "overdue"
    assert normalized["billing_cycle"] == "quarterly"
    assert normalized["amount"] == 840.0
    assert normalized["next_due_date"] == "2026-06-17"


def test_parse_webhook_payload_maps_canceled_subscription_event():
    normalized = parse_webhook_payload(
        {
            "id": "evt_cancel_001",
            "event": "SUBSCRIPTION_CANCELED",
            "subscription": {
                "id": "sub_002",
                "customer": "cus_002",
                "status": "INACTIVE",
                "externalReference": "tenant_cancelled",
            },
        }
    )

    assert normalized["tenant_id"] == "tenant_cancelled"
    assert normalized["external_subscription_id"] == "sub_002"
    assert normalized["payment_status"] == "canceled"

from __future__ import annotations

import os
import uuid
from datetime import date, timedelta
from typing import Any, Dict, Optional

import requests


DEFAULT_ASAAS_BASE_URL = "https://api.asaas.com/v3"
DEFAULT_TIMEOUT_SECONDS = 20
DEFAULT_BILLING_TYPE = "BOLETO"
CYCLE_TO_ASAAS = {
    "monthly": "MONTHLY",
    "quarterly": "QUARTERLY",
    "yearly": "YEARLY",
}
ASAAS_TO_CYCLE = {value: key for key, value in CYCLE_TO_ASAAS.items()}


def _normalize_text(value: Any) -> str:
    return str(value or "").strip()


def _mock_mode_enabled(api_key: str) -> bool:
    # SAFE MODE: allow deterministic local behavior when API key is not configured.
    forced = _normalize_text(os.getenv("ASAAS_MOCK_MODE", ""))
    if forced.lower() in {"1", "true", "yes", "on"}:
        return True
    return not bool(_normalize_text(api_key))


def _resolve_cycle_from_payload(value: Any) -> Optional[str]:
    normalized = _normalize_text(value).upper()
    if not normalized:
        return None
    return ASAAS_TO_CYCLE.get(normalized)


def _resolve_payment_status(event_name: str, raw_status: str) -> str:
    normalized_status = _normalize_text(raw_status).upper()
    if normalized_status == "OVERDUE":
        return "overdue"
    if normalized_status in {"ACTIVE", "RECEIVED", "CONFIRMED", "PAID"}:
        return "active_subscription"
    if normalized_status in {"INACTIVE", "CANCELED", "DELETED", "REMOVED", "EXPIRED"}:
        return "canceled"
    if normalized_status in {"PENDING", "AWAITING_PAYMENT"}:
        return "pending_payment"

    pending_events = {
        "PAYMENT_CREATED",
        "PAYMENT_AWAITING_RISK_ANALYSIS",
        "CHECKOUT_CREATED",
        "SUBSCRIPTION_CREATED",
    }
    active_events = {
        "PAYMENT_CONFIRMED",
        "PAYMENT_RECEIVED",
        "PAYMENT_APPROVED",
        "CHECKOUT_PAID",
        "SUBSCRIPTION_UPDATED",
    }
    overdue_events = {
        "PAYMENT_OVERDUE",
    }
    canceled_events = {
        "PAYMENT_REFUNDED",
        "PAYMENT_DELETED",
        "PAYMENT_CANCELED",
        "SUBSCRIPTION_DELETED",
        "SUBSCRIPTION_INACTIVATED",
        "SUBSCRIPTION_CANCELED",
    }
    if event_name in active_events:
        return "active_subscription"
    if event_name in pending_events:
        return "pending_payment"
    if event_name in overdue_events:
        return "overdue"
    if event_name in canceled_events:
        return "canceled"
    return "pending_payment"


class AsaasClient:
    def __init__(
        self,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: int = DEFAULT_TIMEOUT_SECONDS,
    ):
        self.base_url = _normalize_text(
            base_url or os.getenv("ASAAS_BASE_URL", DEFAULT_ASAAS_BASE_URL)
        ).rstrip("/")
        self.api_key = _normalize_text(api_key or os.getenv("ASAAS_API_KEY", ""))
        self.timeout = int(timeout)
        self.mock_mode = _mock_mode_enabled(self.api_key)

    def _headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "access_token": self.api_key,
        }

    def _request(
        self,
        method: str,
        path: str,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            response = requests.request(
                method=method.upper(),
                url=url,
                json=payload,
                headers=self._headers(),
                timeout=self.timeout,
            )
            response.raise_for_status()
            if not response.content:
                return {}
            body = response.json()
            if isinstance(body, dict):
                return body
            raise RuntimeError("Asaas response is not a JSON object")
        except Exception as exc:
            raise RuntimeError(f"Asaas request failed for {path}: {str(exc)}") from exc

    def _post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        return self._request("POST", path, payload)

    def _get(self, path: str) -> Dict[str, Any]:
        return self._request("GET", path, None)

    def _delete(self, path: str) -> Dict[str, Any]:
        return self._request("DELETE", path, None)

    def _resolve_cycle(self, billing_cycle: str) -> str:
        normalized = _normalize_text(billing_cycle).lower()
        return CYCLE_TO_ASAAS.get(normalized, "MONTHLY")

    def _default_due_date(self, billing_cycle: str) -> str:
        normalized = _normalize_text(billing_cycle).lower()
        if normalized == "yearly":
            days = 365
        elif normalized == "quarterly":
            days = 90
        else:
            days = 30
        return (date.today() + timedelta(days=days)).isoformat()

    def create_customer(self, tenant_id: str, customer: Dict[str, Any]) -> Dict[str, Any]:
        safe_tenant = _normalize_text(tenant_id).lower() or "tenant_default"
        payload = {
            "name": _normalize_text(customer.get("name")),
            "email": _normalize_text(customer.get("email")),
            "cpfCnpj": _normalize_text(customer.get("cpfCnpj")),
            "externalReference": safe_tenant,
        }
        if self.mock_mode:
            mock_id = f"cus_mock_{uuid.uuid4().hex[:12]}"
            return {
                "id": mock_id,
                "name": payload["name"] or "Aurion Customer",
                "email": payload["email"] or "billing@aurion.local",
                "cpfCnpj": payload["cpfCnpj"] or "00000000000",
                "externalReference": safe_tenant,
                "provider": "asaas",
                "mode": "mock",
            }
        return self._post("/customers", payload)

    def create_checkout_session(
        self,
        tenant_id: str,
        plan: str,
        billing_cycle: str,
        customer_id: str,
        amount: float,
        next_due_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        safe_tenant = _normalize_text(tenant_id).lower() or "tenant_default"
        payload = {
            "name": f"Aurion {plan} {billing_cycle}",
            "description": f"Aurion BIM plan={plan} cycle={billing_cycle}",
            "externalReference": safe_tenant,
            "billingType": "UNDEFINED",
            "chargeType": "RECURRENT",
            "subscriptionCycle": self._resolve_cycle(billing_cycle),
            "value": float(amount),
            "customer": customer_id,
        }
        if next_due_date:
            payload["dueDateLimitDays"] = 7
        if self.mock_mode:
            checkout_id = f"chk_mock_{uuid.uuid4().hex[:12]}"
            return {
                "id": checkout_id,
                "url": f"https://sandbox.asaas.mock/checkout/{checkout_id}",
                "externalReference": safe_tenant,
                "value": float(amount),
                "cycle": self._resolve_cycle(billing_cycle),
                "nextDueDate": next_due_date or self._default_due_date(billing_cycle),
                "provider": "asaas",
                "mode": "mock",
            }
        return self._post("/paymentLinks", payload)

    def create_subscription(
        self,
        tenant_id: str,
        plan: str,
        billing_cycle: str,
        customer_id: str,
        amount: float,
        next_due_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        safe_tenant = _normalize_text(tenant_id).lower() or "tenant_default"
        billing_type = _normalize_text(
            os.getenv("ASAAS_DEFAULT_BILLING_TYPE", DEFAULT_BILLING_TYPE)
        ).upper() or DEFAULT_BILLING_TYPE
        payload = {
            "customer": customer_id,
            "billingType": billing_type,
            "cycle": self._resolve_cycle(billing_cycle),
            "value": float(amount),
            "description": f"Aurion BIM subscription plan={plan}",
            "externalReference": safe_tenant,
        }
        if next_due_date:
            payload["nextDueDate"] = next_due_date
        if self.mock_mode:
            sub_id = f"sub_mock_{uuid.uuid4().hex[:12]}"
            return {
                "id": sub_id,
                "status": "PENDING",
                "value": float(amount),
                "cycle": self._resolve_cycle(billing_cycle),
                "nextDueDate": next_due_date or self._default_due_date(billing_cycle),
                "externalReference": safe_tenant,
                "provider": "asaas",
                "mode": "mock",
            }
        return self._post("/subscriptions", payload)

    def get_subscription(self, subscription_id: str) -> Dict[str, Any]:
        resolved_subscription_id = _normalize_text(subscription_id)
        if not resolved_subscription_id:
            raise ValueError("subscription_id required")
        if self.mock_mode:
            return {
                "id": resolved_subscription_id,
                "status": "ACTIVE",
                "provider": "asaas",
                "mode": "mock",
            }
        return self._get(f"/subscriptions/{resolved_subscription_id}")

    def update_subscription(
        self,
        subscription_id: str,
        plan: str,
        billing_cycle: str,
        amount: float,
        next_due_date: Optional[str] = None,
    ) -> Dict[str, Any]:
        resolved_subscription_id = _normalize_text(subscription_id)
        if not resolved_subscription_id:
            raise ValueError("subscription_id required")
        payload = {
            "cycle": self._resolve_cycle(billing_cycle),
            "value": float(amount),
            "description": f"Aurion BIM subscription plan={plan}",
        }
        if next_due_date:
            payload["nextDueDate"] = next_due_date
        if self.mock_mode:
            return {
                "id": resolved_subscription_id,
                "status": "PENDING",
                "value": float(amount),
                "cycle": self._resolve_cycle(billing_cycle),
                "nextDueDate": next_due_date or self._default_due_date(billing_cycle),
                "provider": "asaas",
                "mode": "mock",
            }
        return self._post(f"/subscriptions/{resolved_subscription_id}", payload)

    def cancel_subscription(self, subscription_id: str) -> Dict[str, Any]:
        resolved_subscription_id = _normalize_text(subscription_id)
        if not resolved_subscription_id:
            raise ValueError("subscription_id required")
        if self.mock_mode:
            return {
                "id": resolved_subscription_id,
                "status": "INACTIVATED",
                "provider": "asaas",
                "mode": "mock",
            }
        return self._delete(f"/subscriptions/{resolved_subscription_id}")


def parse_webhook_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    event_name = _normalize_text(payload.get("event")).upper()
    event_id = _normalize_text(payload.get("id") or payload.get("eventId"))
    payment = payload.get("payment") if isinstance(payload.get("payment"), dict) else {}
    subscription = payload.get("subscription") if isinstance(payload.get("subscription"), dict) else {}
    customer = payload.get("customer") if isinstance(payload.get("customer"), dict) else {}

    external_reference = _normalize_text(
        payload.get("externalReference")
        or payment.get("externalReference")
        or subscription.get("externalReference")
        or customer.get("externalReference")
        or payload.get("tenant_id")
    ).lower()

    external_customer_id = _normalize_text(
        payment.get("customer")
        or subscription.get("customer")
        or customer.get("id")
        or payload.get("customer")
    )
    external_subscription_id = _normalize_text(
        payment.get("subscription")
        or subscription.get("id")
        or payload.get("subscription")
    )
    external_checkout_id = _normalize_text(
        payment.get("paymentLink")
        or payload.get("checkout_id")
        or payload.get("paymentLink")
    )
    raw_status = _normalize_text(
        payment.get("status")
        or subscription.get("status")
        or payload.get("status")
    )
    amount = payment.get("value") or subscription.get("value") or payload.get("value")
    next_due_date = _normalize_text(
        payment.get("dueDate")
        or subscription.get("nextDueDate")
        or payload.get("nextDueDate")
    )
    currency = _normalize_text(
        payment.get("currency")
        or subscription.get("currency")
        or payload.get("currency")
        or "BRL"
    ).upper() or "BRL"
    billing_cycle = _resolve_cycle_from_payload(
        subscription.get("cycle")
        or payload.get("cycle")
        or payload.get("subscriptionCycle")
    )
    payment_status = _resolve_payment_status(event_name, raw_status)

    if not event_id:
        event_id = f"{event_name.lower() or 'event'}_{uuid.uuid4().hex[:12]}"

    return {
        "event_id": event_id,
        "event": event_name or "UNKNOWN",
        "tenant_id": external_reference or None,
        "payment_status": payment_status,
        "external_customer_id": external_customer_id or None,
        "external_subscription_id": external_subscription_id or None,
        "external_checkout_id": external_checkout_id or None,
        "amount": float(amount) if amount not in (None, "") else None,
        "currency": currency,
        "next_due_date": next_due_date or None,
        "billing_cycle": billing_cycle,
        "raw": payload,
    }


_asaas_client: Optional[AsaasClient] = None


def get_asaas_client() -> AsaasClient:
    global _asaas_client
    if _asaas_client is None:
        _asaas_client = AsaasClient()
    return _asaas_client

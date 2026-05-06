from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, Optional

from apps.core.feature_flags import is_feature_enabled
from apps.licensing.asaas_client import get_asaas_client, parse_webhook_payload
from apps.licensing.billing_model import BillingSubscriptionModel, CommercialPlan
from apps.licensing.billing_store import (
    find_subscription_by_external_ids,
    has_processed_event,
    load_subscription,
    mark_processed_event,
    save_subscription,
)
from apps.licensing.license_model import BillingCycle, LicensePlan
from apps.licensing.licensing_service import (
    PAYMENT_STATUS_ACTIVE,
    PAYMENT_STATUS_CANCELED,
    PAYMENT_STATUS_INACTIVE,
    PAYMENT_STATUS_OVERDUE,
    PAYMENT_STATUS_PENDING,
    PAYMENT_STATUS_TRIAL,
    build_safe_default_license,
    get_license_status,
    update_plan,
)
from apps.licensing.licensing_store import find_license_by_external_ids, save_license


PLAN_PRICING: Dict[CommercialPlan, Dict[BillingCycle, float]] = {
    "starter": {"monthly": 149.0, "quarterly": 420.0, "yearly": 1590.0},
    "pro": {"monthly": 299.0, "quarterly": 840.0, "yearly": 3190.0},
    "enterprise": {"monthly": 899.0, "quarterly": 2550.0, "yearly": 9690.0},
}
DEFAULT_CURRENCY = "BRL"


def billing_feature_enabled() -> bool:
    return is_feature_enabled("ENABLE_ASAAS_BILLING", default=False)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _normalize_tenant_id(value: Optional[str]) -> str:
    normalized = str(value or "").strip().lower()
    return normalized or "tenant_default"


def _normalize_billing_cycle(value: str) -> BillingCycle:
    text = str(value or "").strip().lower()
    if text == "yearly":
        return "yearly"
    if text == "quarterly":
        return "quarterly"
    return "monthly"


def _normalize_payment_status(value: Optional[str], trial_active: bool = False) -> str:
    normalized = str(value or "").strip().lower()
    if normalized in {
        PAYMENT_STATUS_TRIAL,
        PAYMENT_STATUS_PENDING,
        PAYMENT_STATUS_ACTIVE,
        PAYMENT_STATUS_OVERDUE,
        PAYMENT_STATUS_CANCELED,
        PAYMENT_STATUS_INACTIVE,
    }:
        return normalized
    if trial_active:
        return PAYMENT_STATUS_TRIAL
    return PAYMENT_STATUS_INACTIVE


def _plan_amount(plan: CommercialPlan, billing_cycle: BillingCycle) -> float:
    return float(PLAN_PRICING[plan][billing_cycle])


def _default_next_due_date(billing_cycle: BillingCycle) -> str:
    days = 30
    if billing_cycle == "quarterly":
        days = 90
    elif billing_cycle == "yearly":
        days = 365
    return (date.today() + timedelta(days=days)).isoformat()


def _trial_safe_due_date(trial_expires: Optional[str]) -> Optional[str]:
    return str(trial_expires or "").strip() or None


def _build_subscription_from_license(tenant_id: str) -> BillingSubscriptionModel:
    license_status = get_license_status(tenant_id)
    amount = 0.0
    if license_status.plan in PLAN_PRICING and license_status.billing_cycle:
        amount = _plan_amount(license_status.plan, license_status.billing_cycle)
    return BillingSubscriptionModel(
        tenant_id=tenant_id,
        plan_id=license_status.plan,
        billing_cycle=license_status.billing_cycle,
        amount=license_status.billing_amount if license_status.billing_amount is not None else amount,
        currency=license_status.billing_currency or DEFAULT_CURRENCY,
        status=_normalize_payment_status(license_status.payment_status, license_status.trial_active),
        external_subscription_id=license_status.external_subscription_id,
        external_customer_id=license_status.external_customer_id,
        external_checkout_id=license_status.external_checkout_id,
        trial_active=license_status.trial_active,
        next_due_date=license_status.next_due_date or _trial_safe_due_date(license_status.trial_expires),
        provider=license_status.billing_provider or "local",
        pending_plan_id=license_status.pending_plan if license_status.pending_plan in PLAN_PRICING else None,
        updated_at=_utc_now_iso(),
    )


def _subscription_payload(
    subscription: BillingSubscriptionModel,
    source: str,
    status: str = "ok",
    message: Optional[str] = None,
) -> Dict[str, Any]:
    payload = {
        "status": status,
        "tenant_id": subscription.tenant_id,
        "plan": subscription.plan_id,
        "plan_id": subscription.plan_id,
        "pending_plan": subscription.pending_plan_id,
        "payment_status": subscription.status,
        "commercial_status": subscription.status,
        "billing_cycle": subscription.billing_cycle,
        "amount": subscription.amount,
        "currency": subscription.currency,
        "provider": subscription.provider,
        "external_customer_id": subscription.external_customer_id,
        "external_subscription_id": subscription.external_subscription_id,
        "external_checkout_id": subscription.external_checkout_id,
        "checkout_url": subscription.checkout_url or "",
        "trial_active": subscription.trial_active,
        "next_due_date": subscription.next_due_date,
        "source": source,
    }
    if subscription.external_checkout_id:
        payload["external_id"] = subscription.external_checkout_id
    elif subscription.external_subscription_id:
        payload["external_id"] = subscription.external_subscription_id
    else:
        payload["external_id"] = ""
    if message:
        payload["message"] = message
    return payload


def _ensure_customer_id(tenant_id: str, customer: Dict[str, Any]) -> tuple[str, Any]:
    license_status = get_license_status(tenant_id)
    client = get_asaas_client()
    customer_id = license_status.external_customer_id
    if not customer_id:
        created_customer = client.create_customer(tenant_id, customer)
        customer_id = str(created_customer.get("id") or "").strip()
        if not customer_id:
            raise ValueError("Asaas customer id not returned")
        license_status.external_customer_id = customer_id
        license_status.billing_provider = "asaas"
        save_license(license_status)
    return customer_id, client


def _mirror_subscription_to_license(
    tenant_id: str,
    subscription: BillingSubscriptionModel,
    event_id: Optional[str] = None,
) -> None:
    license_status = get_license_status(tenant_id)
    payment_status = _normalize_payment_status(subscription.status, subscription.trial_active)

    if payment_status == PAYMENT_STATUS_ACTIVE and subscription.plan_id != "trial":
        license_status = update_plan(
            tenant_id=tenant_id,
            plan=subscription.plan_id,
            billing_cycle=subscription.billing_cycle,
            payment_status=PAYMENT_STATUS_ACTIVE,
        )
        license_status.pending_plan = None
    elif payment_status == PAYMENT_STATUS_PENDING:
        license_status.pending_plan = subscription.pending_plan_id or (
            subscription.plan_id if subscription.plan_id != "trial" else None
        )
        license_status.payment_status = PAYMENT_STATUS_PENDING
        license_status.commercial_status = PAYMENT_STATUS_PENDING
    elif payment_status == PAYMENT_STATUS_OVERDUE:
        license_status.payment_status = PAYMENT_STATUS_OVERDUE
        license_status.commercial_status = PAYMENT_STATUS_OVERDUE
    elif payment_status in {PAYMENT_STATUS_CANCELED, PAYMENT_STATUS_INACTIVE}:
        downgraded = build_safe_default_license(tenant_id)
        downgraded.trial_active = False
        downgraded.trial_expires = None
        downgraded.payment_status = payment_status
        downgraded.commercial_status = payment_status
        downgraded.pending_plan = None
        license_status = downgraded

    license_status.external_customer_id = subscription.external_customer_id
    license_status.external_subscription_id = subscription.external_subscription_id
    license_status.external_checkout_id = subscription.external_checkout_id
    license_status.billing_cycle = subscription.billing_cycle
    license_status.billing_amount = subscription.amount
    license_status.billing_currency = subscription.currency or DEFAULT_CURRENCY
    license_status.next_due_date = subscription.next_due_date
    license_status.billing_provider = subscription.provider or "asaas"
    if payment_status == PAYMENT_STATUS_PENDING and license_status.plan == "trial":
        license_status.trial_active = True
    if event_id:
        license_status.last_billing_event_id = event_id
    save_license(license_status)


def create_checkout_session(
    tenant_id: str,
    plan: CommercialPlan,
    billing_cycle: BillingCycle,
    customer: Dict[str, Any],
) -> Dict[str, Any]:
    resolved_tenant = _normalize_tenant_id(tenant_id)
    if not billing_feature_enabled():
        disabled = _build_subscription_from_license(resolved_tenant)
        disabled.provider = "asaas"
        return _subscription_payload(
            disabled,
            source="feature_flag",
            status="disabled",
            message="Asaas billing disabled",
        )

    customer_id, client = _ensure_customer_id(resolved_tenant, customer)
    amount = _plan_amount(plan, billing_cycle)
    next_due_date = _default_next_due_date(billing_cycle)
    checkout = client.create_checkout_session(
        tenant_id=resolved_tenant,
        plan=plan,
        billing_cycle=billing_cycle,
        customer_id=customer_id,
        amount=amount,
        next_due_date=next_due_date,
    )
    checkout_id = str(checkout.get("id") or checkout.get("external_id") or "").strip()
    checkout_url = str(
        checkout.get("url")
        or checkout.get("checkout_url")
        or checkout.get("invoiceUrl")
        or ""
    ).strip()
    if not checkout_id:
        raise ValueError("Asaas checkout id not returned")

    current_license = get_license_status(resolved_tenant)
    subscription = BillingSubscriptionModel(
        tenant_id=resolved_tenant,
        plan_id=current_license.plan,
        billing_cycle=billing_cycle,
        amount=amount,
        currency=DEFAULT_CURRENCY,
        status=PAYMENT_STATUS_PENDING,
        external_customer_id=customer_id,
        external_checkout_id=checkout_id,
        checkout_url=checkout_url or None,
        trial_active=current_license.trial_active,
        next_due_date=str(checkout.get("nextDueDate") or next_due_date),
        provider="asaas",
        pending_plan_id=plan,
        created_at=_utc_now_iso(),
        updated_at=_utc_now_iso(),
    )
    save_subscription(subscription)
    _mirror_subscription_to_license(resolved_tenant, subscription)
    return _subscription_payload(
        subscription,
        source="asaas_mock" if client.mock_mode else "asaas",
        status="created",
    )


def create_subscription(
    tenant_id: str,
    plan: CommercialPlan,
    billing_cycle: BillingCycle,
    customer: Dict[str, Any],
) -> Dict[str, Any]:
    resolved_tenant = _normalize_tenant_id(tenant_id)
    if not billing_feature_enabled():
        disabled = _build_subscription_from_license(resolved_tenant)
        disabled.provider = "asaas"
        return _subscription_payload(
            disabled,
            source="feature_flag",
            status="disabled",
            message="Asaas billing disabled",
        )

    customer_id, client = _ensure_customer_id(resolved_tenant, customer)
    amount = _plan_amount(plan, billing_cycle)
    next_due_date = _default_next_due_date(billing_cycle)
    created = client.create_subscription(
        tenant_id=resolved_tenant,
        plan=plan,
        billing_cycle=billing_cycle,
        customer_id=customer_id,
        amount=amount,
        next_due_date=next_due_date,
    )
    subscription_id = str(created.get("id") or "").strip()
    if not subscription_id:
        raise ValueError("Asaas subscription id not returned")

    current_license = get_license_status(resolved_tenant)
    subscription = BillingSubscriptionModel(
        tenant_id=resolved_tenant,
        plan_id=current_license.plan,
        billing_cycle=billing_cycle,
        amount=amount,
        currency=DEFAULT_CURRENCY,
        status=PAYMENT_STATUS_PENDING,
        external_customer_id=customer_id,
        external_subscription_id=subscription_id,
        trial_active=current_license.trial_active,
        next_due_date=str(created.get("nextDueDate") or next_due_date),
        provider="asaas",
        pending_plan_id=plan,
        created_at=_utc_now_iso(),
        updated_at=_utc_now_iso(),
    )
    save_subscription(subscription)
    _mirror_subscription_to_license(resolved_tenant, subscription)
    return _subscription_payload(
        subscription,
        source="asaas_mock" if client.mock_mode else "asaas",
        status="created",
    )


def cancel_current_subscription(tenant_id: str) -> Dict[str, Any]:
    resolved_tenant = _normalize_tenant_id(tenant_id)
    if not billing_feature_enabled():
        disabled = _build_subscription_from_license(resolved_tenant)
        disabled.provider = "asaas"
        return _subscription_payload(
            disabled,
            source="feature_flag",
            status="disabled",
            message="Asaas billing disabled",
        )

    current = load_subscription(resolved_tenant) or _build_subscription_from_license(resolved_tenant)
    client = get_asaas_client()
    if current.external_subscription_id:
        client.cancel_subscription(current.external_subscription_id)

    current.status = PAYMENT_STATUS_CANCELED
    current.provider = "asaas"
    current.pending_plan_id = None
    current.canceled_at = _utc_now_iso()
    current.updated_at = current.canceled_at
    save_subscription(current)
    _mirror_subscription_to_license(resolved_tenant, current)
    return _subscription_payload(
        current,
        source="asaas_mock" if client.mock_mode else "asaas",
        status="canceled",
    )


def get_current_subscription(tenant_id: str) -> Dict[str, Any]:
    resolved_tenant = _normalize_tenant_id(tenant_id)
    current = load_subscription(resolved_tenant) or _build_subscription_from_license(resolved_tenant)
    if current.plan_id == "trial":
        current.next_due_date = current.next_due_date or _trial_safe_due_date(
            get_license_status(resolved_tenant).trial_expires
        )
    payload = _subscription_payload(current, source="store")
    payload["feature_enabled"] = billing_feature_enabled()
    return payload


def _resolve_tenant_for_webhook(normalized_event: Dict[str, Any]) -> Optional[str]:
    tenant_id = _normalize_tenant_id(normalized_event.get("tenant_id"))
    if tenant_id != "tenant_default" or normalized_event.get("tenant_id"):
        return tenant_id

    matched_subscription = find_subscription_by_external_ids(
        customer_id=normalized_event.get("external_customer_id"),
        subscription_id=normalized_event.get("external_subscription_id"),
        checkout_id=normalized_event.get("external_checkout_id"),
    )
    if matched_subscription is not None:
        return _normalize_tenant_id(matched_subscription.tenant_id)

    matched_license = find_license_by_external_ids(
        customer_id=normalized_event.get("external_customer_id"),
        subscription_id=normalized_event.get("external_subscription_id"),
        checkout_id=normalized_event.get("external_checkout_id"),
    )
    if matched_license is None:
        return None
    return _normalize_tenant_id(matched_license.tenant_id)


def process_asaas_webhook(payload: Dict[str, Any]) -> Dict[str, Any]:
    if not billing_feature_enabled():
        return {
            "status": "disabled",
            "provider": "asaas",
            "feature_enabled": False,
        }

    normalized = parse_webhook_payload(payload)
    event_id = str(normalized.get("event_id") or "").strip()
    if not event_id:
        return {
            "status": "ignored",
            "reason": "event_id_required",
            "provider": "asaas",
        }
    if has_processed_event(event_id):
        return {
            "status": "ignored",
            "reason": "duplicate",
            "event_id": event_id,
            "provider": "asaas",
        }

    tenant_id = _resolve_tenant_for_webhook(normalized)
    if not tenant_id:
        mark_processed_event(
            event_id,
            {
                "status": "ignored",
                "reason": "tenant_not_resolved",
                "event": normalized.get("event"),
            },
        )
        return {
            "status": "ignored",
            "reason": "tenant_not_resolved",
            "event_id": event_id,
            "provider": "asaas",
        }

    current = load_subscription(tenant_id) or _build_subscription_from_license(tenant_id)
    license_status = get_license_status(tenant_id)
    target_plan: LicensePlan = current.pending_plan_id or license_status.pending_plan or current.plan_id

    current.plan_id = target_plan
    current.status = _normalize_payment_status(
        normalized.get("payment_status"),
        current.trial_active,
    )
    current.external_customer_id = normalized.get("external_customer_id") or current.external_customer_id
    current.external_subscription_id = normalized.get("external_subscription_id") or current.external_subscription_id
    current.external_checkout_id = normalized.get("external_checkout_id") or current.external_checkout_id
    if target_plan in PLAN_PRICING:
        current.billing_cycle = _normalize_billing_cycle(
            normalized.get("billing_cycle") or current.billing_cycle or "monthly"
        )
    current.amount = float(
        normalized.get("amount")
        if normalized.get("amount") is not None
        else current.amount
    )
    if current.amount == 0.0 and target_plan in PLAN_PRICING and current.billing_cycle:
        current.amount = _plan_amount(target_plan, current.billing_cycle)
    current.currency = str(normalized.get("currency") or current.currency or DEFAULT_CURRENCY)
    current.next_due_date = normalized.get("next_due_date") or current.next_due_date
    current.provider = "asaas"
    current.pending_plan_id = None if current.status == PAYMENT_STATUS_ACTIVE else current.pending_plan_id
    current.updated_at = _utc_now_iso()
    current.last_event = str(normalized.get("event") or "")
    current.last_event_id = event_id
    if not current.created_at:
        current.created_at = current.updated_at
    if current.status == PAYMENT_STATUS_CANCELED and not current.canceled_at:
        current.canceled_at = current.updated_at

    save_subscription(current)
    _mirror_subscription_to_license(tenant_id, current, event_id=event_id)

    mark_processed_event(
        event_id,
        {
            "tenant_id": tenant_id,
            "event": normalized.get("event"),
            "payment_status": current.status,
        },
    )
    result = _subscription_payload(current, source="webhook", status="processed")
    result["event_id"] = event_id
    return result

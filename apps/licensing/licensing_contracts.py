from __future__ import annotations

import os
from typing import Any, Dict, Optional

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from apps.core.feature_flags import is_feature_enabled
from apps.licensing.billing_service import (
    billing_feature_enabled,
    cancel_current_subscription,
    create_checkout_session,
    create_subscription,
    get_current_subscription,
    process_asaas_webhook,
)
from apps.licensing.billing_model import CommercialPlan
from apps.licensing.license_model import LicensePlan
from apps.licensing.licensing_service import (
    DEFAULT_TRIAL_DAYS,
    DEFAULT_SESSION_TTL_MINUTES,
    build_safe_default_license,
    check_entitlement,
    get_license_status,
    start_trial,
    start_session,
    update_plan,
    validate_session,
)


router = APIRouter(tags=["licensing"])


class TrialStartRequest(BaseModel):
    tenant_id: Optional[str] = None
    days: int = DEFAULT_TRIAL_DAYS
    device_fingerprint: Optional[str] = None
    force_reset: bool = False


class PlanUpdateRequest(BaseModel):
    tenant_id: Optional[str] = None
    plan: LicensePlan
    licensed_modules: Optional[list[str]] = None
    entitlements: Optional[Dict[str, bool]] = None


class EntitlementCheckRequest(BaseModel):
    tenant_id: Optional[str] = None
    module: str = Field(..., min_length=1)
    session_id: Optional[str] = None
    device_fingerprint: Optional[str] = None


class LicensingSessionStartRequest(BaseModel):
    tenant_id: Optional[str] = None
    device_fingerprint: Optional[str] = None
    ttl_minutes: int = DEFAULT_SESSION_TTL_MINUTES


class LicensingSessionValidateRequest(BaseModel):
    tenant_id: Optional[str] = None
    session_id: Optional[str] = None
    device_fingerprint: Optional[str] = None


class BillingCustomerRequest(BaseModel):
    name: str = Field(..., min_length=2)
    email: str = Field(..., min_length=5)
    cpfCnpj: str = Field(..., min_length=11)


class BillingCheckoutSessionRequest(BaseModel):
    tenant_id: Optional[str] = None
    plan: CommercialPlan
    billing_cycle: str = Field(default="monthly")
    customer: BillingCustomerRequest


class BillingSubscriptionCreateRequest(BaseModel):
    tenant_id: Optional[str] = None
    plan: CommercialPlan
    billing_cycle: str = Field(default="monthly")
    customer: BillingCustomerRequest


class BillingSubscriptionCancelRequest(BaseModel):
    tenant_id: Optional[str] = None


def _feature_enabled() -> bool:
    return is_feature_enabled("ENABLE_LICENSING_API", default=True)


def _billing_enabled() -> bool:
    return billing_feature_enabled()


def _resolve_billing_cycle(raw_value: str) -> str:
    normalized = str(raw_value or "").strip().lower()
    if normalized == "yearly":
        return "yearly"
    if normalized == "quarterly":
        return "quarterly"
    return "monthly"


def _validate_asaas_webhook(request: Request) -> None:
    expected = os.getenv("ASAAS_WEBHOOK_TOKEN", "").strip()
    if not expected:
        return
    candidates = [
        request.headers.get("asaas-access-token"),
        request.headers.get("Asaas-Access-Token"),
        request.headers.get("X-Asaas-Access-Token"),
    ]
    for candidate in candidates:
        if str(candidate or "").strip() == expected:
            return
    raise HTTPException(status_code=401, detail="Invalid Asaas webhook token")


def _resolve_tenant_id(request: Request, explicit_tenant_id: Optional[str] = None) -> str:
    candidates = [
        explicit_tenant_id,
        request.query_params.get("tenant_id"),
        request.headers.get("X-Aurion-Tenant"),
        request.headers.get("X-Tenant-ID"),
        "tenant_default",
    ]
    for candidate in candidates:
        value = (candidate or "").strip().lower()
        if value:
            return value
    return "tenant_default"


def _license_payload(license_status, feature_enabled: bool, source: str) -> Dict[str, Any]:
    payload = license_status.model_dump()
    payload["feature_enabled"] = feature_enabled
    payload["source"] = source
    return payload


def _resolve_device_fingerprint(request: Request, explicit_value: Optional[str] = None) -> Optional[str]:
    candidates = [
        explicit_value,
        request.headers.get("X-Aurion-Device"),
        request.headers.get("X-Aurion-Device-Fingerprint"),
    ]
    for candidate in candidates:
        value = str(candidate or "").strip()
        if value:
            return value
    return None


def _resolve_session_id(request: Request, explicit_value: Optional[str] = None) -> Optional[str]:
    candidates = [
        explicit_value,
        request.headers.get("X-Aurion-Session"),
        request.headers.get("X-Session-ID"),
    ]
    for candidate in candidates:
        value = str(candidate or "").strip()
        if value:
            return value
    return None


@router.get("/licensing/status")
def licensing_status(request: Request, tenant_id: Optional[str] = None):
    resolved_tenant_id = _resolve_tenant_id(request, tenant_id)
    if _feature_enabled():
        status = get_license_status(resolved_tenant_id)
        return _license_payload(status, feature_enabled=True, source="store")

    fallback = build_safe_default_license(resolved_tenant_id)
    return _license_payload(fallback, feature_enabled=False, source="fallback")


@router.post("/licensing/trial/start")
def licensing_trial_start(req: TrialStartRequest, request: Request):
    resolved_tenant_id = _resolve_tenant_id(request, req.tenant_id)
    device_fingerprint = _resolve_device_fingerprint(request, req.device_fingerprint)
    if _feature_enabled():
        status, started, reset_blocked = start_trial(
            resolved_tenant_id,
            req.days,
            device_fingerprint=device_fingerprint,
            force_reset=req.force_reset,
        )
        payload = _license_payload(status, feature_enabled=True, source="store")
        payload["status"] = "dev_mode" if payload.get("license_mode") == "dev" else "started" if started else "already_active"
        payload["trial_reset_blocked"] = reset_blocked
        return payload

    fallback = build_safe_default_license(resolved_tenant_id)
    payload = _license_payload(fallback, feature_enabled=False, source="fallback")
    payload["status"] = "disabled"
    return payload


@router.post("/licensing/plan/update")
def licensing_plan_update(req: PlanUpdateRequest, request: Request):
    resolved_tenant_id = _resolve_tenant_id(request, req.tenant_id)
    if _feature_enabled():
        status = update_plan(
            tenant_id=resolved_tenant_id,
            plan=req.plan,
            licensed_modules=req.licensed_modules,
            entitlements=req.entitlements,
        )
        payload = _license_payload(status, feature_enabled=True, source="store")
        payload["status"] = "updated"
        return payload

    fallback = build_safe_default_license(resolved_tenant_id)
    payload = _license_payload(fallback, feature_enabled=False, source="fallback")
    payload["status"] = "disabled"
    return payload


@router.post("/licensing/check")
def licensing_check(req: EntitlementCheckRequest, request: Request):
    resolved_tenant_id = _resolve_tenant_id(request, req.tenant_id)
    session_id = _resolve_session_id(request, req.session_id)
    device_fingerprint = _resolve_device_fingerprint(request, req.device_fingerprint)

    if _feature_enabled():
        result = check_entitlement(
            resolved_tenant_id,
            req.module,
            session_id=session_id,
            device_fingerprint=device_fingerprint,
        )
        result["feature_enabled"] = True
        result["source"] = "store"
        return result

    fallback = build_safe_default_license(resolved_tenant_id)
    module_name = req.module.strip().lower()
    allowed = bool(fallback.entitlements.get(module_name, False))
    return {
        "tenant_id": resolved_tenant_id,
        "module": module_name,
        "allowed": allowed,
        "reason": "fallback_feature_disabled" if allowed else "module_not_in_plan",
        "plan": fallback.plan,
        "trial_active": fallback.trial_active,
        "feature_enabled": False,
        "source": "fallback",
    }


@router.post("/licensing/session/start")
def licensing_session_start(req: LicensingSessionStartRequest, request: Request):
    resolved_tenant_id = _resolve_tenant_id(request, req.tenant_id)
    device_fingerprint = _resolve_device_fingerprint(request, req.device_fingerprint)
    if _feature_enabled():
        payload = start_session(
            resolved_tenant_id,
            device_fingerprint=device_fingerprint,
            ttl_minutes=req.ttl_minutes,
        )
        payload["feature_enabled"] = True
        payload["source"] = "store"
        return payload

    return {
        "tenant_id": resolved_tenant_id,
        "session_id": None,
        "session_expires_at": None,
        "device_fingerprint_hash": None,
        "valid": False,
        "feature_enabled": False,
        "source": "fallback",
    }


@router.post("/licensing/session/validate")
def licensing_session_validate(req: LicensingSessionValidateRequest, request: Request):
    resolved_tenant_id = _resolve_tenant_id(request, req.tenant_id)
    session_id = _resolve_session_id(request, req.session_id)
    device_fingerprint = _resolve_device_fingerprint(request, req.device_fingerprint)
    if _feature_enabled():
        payload = validate_session(
            resolved_tenant_id,
            session_id=session_id,
            device_fingerprint=device_fingerprint,
        )
        payload["feature_enabled"] = True
        payload["source"] = "store"
        return payload

    return {
        "tenant_id": resolved_tenant_id,
        "session_id": session_id,
        "session_expires_at": None,
        "device_fingerprint_hash": None,
        "valid": False,
        "reasons": ["licensing_feature_disabled"],
        "feature_enabled": False,
        "source": "fallback",
    }


@router.post("/billing/checkout/session")
def billing_checkout_session(req: BillingCheckoutSessionRequest, request: Request):
    resolved_tenant_id = _resolve_tenant_id(request, req.tenant_id)
    billing_cycle = _resolve_billing_cycle(req.billing_cycle)
    if not _billing_enabled():
        return {
            "status": "disabled",
            "checkout_url": "",
            "external_id": "",
            "provider": "asaas",
            "tenant_id": resolved_tenant_id,
            "feature_enabled": False,
        }
    try:
        payload = create_checkout_session(
            tenant_id=resolved_tenant_id,
            plan=req.plan,
            billing_cycle=billing_cycle,  # type: ignore[arg-type]
            customer=req.customer.model_dump(),
        )
        payload["feature_enabled"] = True
        return payload
    except Exception as exc:
        return {
            "status": "error",
            "provider": "asaas",
            "tenant_id": resolved_tenant_id,
            "feature_enabled": True,
            "detail": str(exc),
        }


@router.post("/billing/subscriptions/create")
def billing_subscription_create(req: BillingSubscriptionCreateRequest, request: Request):
    resolved_tenant_id = _resolve_tenant_id(request, req.tenant_id)
    billing_cycle = _resolve_billing_cycle(req.billing_cycle)
    if not _billing_enabled():
        return {
            "status": "disabled",
            "external_subscription_id": "",
            "provider": "asaas",
            "tenant_id": resolved_tenant_id,
            "feature_enabled": False,
        }
    try:
        payload = create_subscription(
            tenant_id=resolved_tenant_id,
            plan=req.plan,
            billing_cycle=billing_cycle,  # type: ignore[arg-type]
            customer=req.customer.model_dump(),
        )
        payload["feature_enabled"] = True
        return payload
    except Exception as exc:
        return {
            "status": "error",
            "provider": "asaas",
            "tenant_id": resolved_tenant_id,
            "feature_enabled": True,
            "detail": str(exc),
        }


@router.post("/billing/subscriptions/cancel")
def billing_subscription_cancel(req: BillingSubscriptionCancelRequest, request: Request):
    resolved_tenant_id = _resolve_tenant_id(request, req.tenant_id)
    if not _billing_enabled():
        return {
            "status": "disabled",
            "provider": "asaas",
            "tenant_id": resolved_tenant_id,
            "feature_enabled": False,
        }
    try:
        payload = cancel_current_subscription(resolved_tenant_id)
        payload["feature_enabled"] = True
        return payload
    except Exception as exc:
        return {
            "status": "error",
            "provider": "asaas",
            "tenant_id": resolved_tenant_id,
            "feature_enabled": True,
            "detail": str(exc),
        }


@router.get("/billing/subscriptions/current")
def billing_subscription_current(request: Request, tenant_id: Optional[str] = None):
    resolved_tenant_id = _resolve_tenant_id(request, tenant_id)
    payload = get_current_subscription(resolved_tenant_id)
    payload["feature_enabled"] = _billing_enabled()
    return payload


@router.post("/billing/webhooks/asaas")
def billing_webhook_asaas(payload: Dict[str, Any], request: Request):
    _validate_asaas_webhook(request)
    result = process_asaas_webhook(payload or {})
    result["feature_enabled"] = _billing_enabled()
    return result


@router.post("/webhooks/asaas")
def billing_webhook_asaas_alias(payload: Dict[str, Any], request: Request):
    return billing_webhook_asaas(payload, request)

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

from apps.licensing.dev_license import resolve_dev_license_context
from apps.licensing.license_model import BillingCycle, LicenseModel, LicensePlan
from apps.licensing.licensing_store import load_license, save_license


DEFAULT_TRIAL_DAYS = 14
DEFAULT_SESSION_TTL_MINUTES = 12 * 60
PAYMENT_STATUS_TRIAL = "trial"
PAYMENT_STATUS_PENDING = "pending_payment"
PAYMENT_STATUS_ACTIVE = "active_subscription"
PAYMENT_STATUS_OVERDUE = "overdue"
PAYMENT_STATUS_CANCELED = "canceled"
PAYMENT_STATUS_INACTIVE = "inactive"
MAX_DEVICE_FINGERPRINTS = 8
MODULE_CATALOG = [
    "arquitetura",
    "orcamento",
    "ifc",
    "mep",
    "simulacao",
    "paisagismo",
    "terreno",
    "interiores",
    "solar",
    "esportes",
]

PLAN_MODULES: Dict[LicensePlan, set[str]] = {
    "trial": {"arquitetura", "orcamento", "ifc"},
    "starter": {"arquitetura", "orcamento", "ifc", "terreno"},
    "pro": {
        "arquitetura",
        "orcamento",
        "ifc",
        "terreno",
        "mep",
        "simulacao",
        "paisagismo",
        "interiores",
    },
    "enterprise": set(MODULE_CATALOG),
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _parse_bool_env(name: str, default: bool = False) -> bool:
    raw = str(os.getenv(name, "")).strip().lower()
    if not raw:
        return default
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return default


def _normalize_tenant_id(tenant_id: str) -> str:
    normalized = (tenant_id or "").strip().lower()
    return normalized or "tenant_default"


def _normalize_modules(modules: Optional[List[str]]) -> List[str]:
    if not modules:
        return []
    cleaned = {
        str(item).strip().lower()
        for item in modules
        if str(item).strip()
    }
    return sorted(cleaned)


def _normalize_trial_days(days: int) -> int:
    if days < 1:
        return DEFAULT_TRIAL_DAYS
    if days > 365:
        return 365
    return int(days)


def _trial_expires_iso(days: int) -> str:
    safe_days = _normalize_trial_days(days)
    return (datetime.now(timezone.utc) + timedelta(days=safe_days)).isoformat().replace("+00:00", "Z")


def _session_expires_iso(ttl_minutes: int) -> str:
    safe_minutes = max(5, min(int(ttl_minutes), 7 * 24 * 60))
    return (datetime.now(timezone.utc) + timedelta(minutes=safe_minutes)).isoformat().replace("+00:00", "Z")


def _normalize_device_fingerprint(raw_value: Optional[str]) -> Optional[str]:
    value = str(raw_value or "").strip().lower()
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _dedupe_fingerprints(values: List[str]) -> List[str]:
    normalized: List[str] = []
    seen = set()
    for value in values:
        current = str(value or "").strip().lower()
        if not current or current in seen:
            continue
        seen.add(current)
        normalized.append(current)
    if len(normalized) > MAX_DEVICE_FINGERPRINTS:
        normalized = normalized[-MAX_DEVICE_FINGERPRINTS:]
    return normalized


def _touch_device(license_status: LicenseModel, device_fingerprint: Optional[str]) -> LicenseModel:
    fingerprint = _normalize_device_fingerprint(device_fingerprint)
    if not fingerprint:
        return license_status
    license_status.device_fingerprints = _dedupe_fingerprints(
        [*license_status.device_fingerprints, fingerprint]
    )
    if not license_status.primary_device_fingerprint:
        license_status.primary_device_fingerprint = fingerprint
    license_status.last_seen_at = utc_now_iso()
    return license_status


def _clear_session(license_status: LicenseModel) -> LicenseModel:
    license_status.active_session_id = None
    license_status.session_started_at = None
    license_status.session_expires_at = None
    return license_status


def _parse_iso_datetime(value: Optional[str]) -> Optional[datetime]:
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _is_expired(value: Optional[str]) -> bool:
    parsed = _parse_iso_datetime(value)
    if parsed is None:
        return False
    return parsed <= datetime.now(timezone.utc)


def _allow_trial_reset(force_reset: bool = False) -> bool:
    return force_reset or _parse_bool_env("AURION_ALLOW_TRIAL_RESET", default=False)


def _build_entitlements(
    plan: LicensePlan,
    licensed_modules: List[str],
    overrides: Optional[Dict[str, bool]] = None,
) -> Dict[str, bool]:
    allowed = set(PLAN_MODULES.get(plan, set()))
    allowed.update(_normalize_modules(licensed_modules))

    entitlements = {module: (module in allowed) for module in MODULE_CATALOG}
    if isinstance(overrides, dict):
        for key, value in overrides.items():
            normalized = str(key).strip().lower()
            if not normalized:
                continue
            entitlements[normalized] = bool(value)
    return entitlements


def _commercial_status_from_payment(license_status: LicenseModel) -> str:
    if str(license_status.license_mode or "").strip().lower() == "dev":
        return "dev"
    payment = str(license_status.payment_status or "").strip().lower()
    if payment == PAYMENT_STATUS_ACTIVE:
        return PAYMENT_STATUS_ACTIVE
    if payment == PAYMENT_STATUS_PENDING:
        return PAYMENT_STATUS_PENDING
    if payment == PAYMENT_STATUS_OVERDUE:
        return PAYMENT_STATUS_OVERDUE
    if payment == PAYMENT_STATUS_CANCELED:
        return PAYMENT_STATUS_CANCELED
    if license_status.trial_active:
        return PAYMENT_STATUS_TRIAL
    return PAYMENT_STATUS_INACTIVE


def _normalize_billing_fields(license_status: LicenseModel) -> LicenseModel:
    license_status.device_fingerprints = _dedupe_fingerprints(license_status.device_fingerprints)
    mode = str(license_status.license_mode or "").strip().lower()
    if mode != "dev":
        mode = "trial" if license_status.plan == "trial" else "commercial"
    license_status.license_mode = mode
    source = str(license_status.license_source or "").strip().lower()
    license_status.license_source = source or "store"
    status = str(license_status.payment_status or "").strip().lower()
    if status not in {
        PAYMENT_STATUS_TRIAL,
        PAYMENT_STATUS_PENDING,
        PAYMENT_STATUS_ACTIVE,
        PAYMENT_STATUS_OVERDUE,
        PAYMENT_STATUS_CANCELED,
        PAYMENT_STATUS_INACTIVE,
    }:
        status = PAYMENT_STATUS_TRIAL if license_status.trial_active else PAYMENT_STATUS_INACTIVE
    license_status.payment_status = status
    license_status.commercial_status = _commercial_status_from_payment(license_status)
    if license_status.billing_cycle not in {"monthly", "quarterly", "yearly"}:
        license_status.billing_cycle = None
    if not license_status.billing_currency:
        license_status.billing_currency = "BRL"
    if not license_status.billing_provider:
        license_status.billing_provider = "local"
    return license_status


def _apply_trial_expiration(license_status: LicenseModel) -> Tuple[LicenseModel, bool]:
    changed = False
    if str(license_status.license_mode or "").strip().lower() == "dev":
        return license_status, changed
    if license_status.plan == "trial" and license_status.trial_active and _is_expired(license_status.trial_expires):
        license_status.trial_active = False
        license_status.payment_status = PAYMENT_STATUS_INACTIVE
        license_status.commercial_status = PAYMENT_STATUS_INACTIVE
        changed = True
    if license_status.active_session_id and _is_expired(license_status.session_expires_at):
        _clear_session(license_status)
        changed = True
    return license_status, changed


def build_safe_default_license(tenant_id: str) -> LicenseModel:
    normalized_tenant = _normalize_tenant_id(tenant_id)
    licensed_modules = sorted(PLAN_MODULES["trial"])
    return _normalize_billing_fields(
        LicenseModel(
            tenant_id=normalized_tenant,
            plan="trial",
            trial_active=True,
            license_mode="trial",
            license_source="store",
            trial_started_at=None,
            trial_expires=_trial_expires_iso(DEFAULT_TRIAL_DAYS),
            trial_activation_count=0,
            licensed_modules=licensed_modules,
            entitlements=_build_entitlements("trial", licensed_modules),
            primary_device_fingerprint=None,
            device_fingerprints=[],
            active_session_id=None,
            session_started_at=None,
            session_expires_at=None,
            last_seen_at=None,
            last_verified_at=None,
            external_customer_id=None,
            external_subscription_id=None,
            external_checkout_id=None,
            machine_fingerprint=None,
            payment_status=PAYMENT_STATUS_TRIAL,
            billing_cycle=None,
            billing_amount=None,
            billing_currency="BRL",
            next_due_date=_trial_expires_iso(DEFAULT_TRIAL_DAYS),
            billing_provider="local",
            pending_plan=None,
            commercial_status=PAYMENT_STATUS_TRIAL,
            last_billing_event_id=None,
        )
    )


def build_dev_license(tenant_id: str) -> LicenseModel:
    context = resolve_dev_license_context()
    normalized_tenant = _normalize_tenant_id(context.tenant_id or tenant_id)
    licensed_modules = _normalize_modules(list(context.licensed_modules))
    if not licensed_modules:
        licensed_modules = sorted(PLAN_MODULES.get(context.plan, set()) or set(MODULE_CATALOG))
    entitlements = _build_entitlements(context.plan, licensed_modules, overrides={module: True for module in licensed_modules})
    if context.plan == "enterprise":
        entitlements = {module: True for module in MODULE_CATALOG}
        licensed_modules = sorted(set([*licensed_modules, *MODULE_CATALOG]))
    return _normalize_billing_fields(
        LicenseModel(
            tenant_id=normalized_tenant,
            plan=context.plan,
            trial_active=False,
            license_mode="dev",
            license_source=f"dev_{context.source}",
            trial_started_at=None,
            trial_expires=None,
            trial_activation_count=0,
            licensed_modules=licensed_modules,
            entitlements=entitlements,
            primary_device_fingerprint=context.machine_fingerprint,
            device_fingerprints=[context.machine_fingerprint],
            active_session_id=None,
            session_started_at=None,
            session_expires_at=None,
            last_seen_at=utc_now_iso(),
            last_verified_at=utc_now_iso(),
            external_customer_id=None,
            external_subscription_id=None,
            external_checkout_id=None,
            machine_fingerprint=context.machine_fingerprint,
            payment_status=PAYMENT_STATUS_ACTIVE,
            billing_cycle=None,
            billing_amount=None,
            billing_currency="BRL",
            next_due_date=None,
            billing_provider="local_dev",
            pending_plan=None,
            commercial_status="dev",
            last_billing_event_id=None,
        )
    )


def get_license_status(tenant_id: str) -> LicenseModel:
    normalized_tenant = _normalize_tenant_id(tenant_id)
    dev_context = resolve_dev_license_context()
    if dev_context.enabled:
        return build_dev_license(normalized_tenant)

    current = load_license(normalized_tenant)
    if current is not None:
        current.entitlements = _build_entitlements(
            current.plan,
            current.licensed_modules,
            current.entitlements,
        )
        current, changed = _apply_trial_expiration(_normalize_billing_fields(current))
        if changed:
            return save_license(_normalize_billing_fields(current))
        return _normalize_billing_fields(current)

    created = build_safe_default_license(normalized_tenant)
    return save_license(created)


def start_trial(
    tenant_id: str,
    days: int = DEFAULT_TRIAL_DAYS,
    device_fingerprint: Optional[str] = None,
    force_reset: bool = False,
) -> tuple[LicenseModel, bool, bool]:
    normalized_tenant = _normalize_tenant_id(tenant_id)
    if resolve_dev_license_context().enabled:
        dev_license = build_dev_license(normalized_tenant)
        return dev_license, False, False
    current = get_license_status(normalized_tenant)
    current = _touch_device(current, device_fingerprint)

    already_started = current.trial_activation_count > 0 or bool(current.trial_started_at)
    if already_started and not _allow_trial_reset(force_reset):
        current.last_verified_at = utc_now_iso()
        return save_license(_normalize_billing_fields(current)), False, True

    current.plan = "trial"
    current.trial_active = True
    current.trial_started_at = utc_now_iso()
    current.trial_expires = _trial_expires_iso(days)
    current.trial_activation_count = max(1, int(current.trial_activation_count or 0) + 1)

    trial_modules = set(current.licensed_modules)
    trial_modules.update(PLAN_MODULES["trial"])
    current.licensed_modules = sorted(trial_modules)
    current.entitlements = _build_entitlements("trial", current.licensed_modules)
    current.payment_status = PAYMENT_STATUS_TRIAL
    current.commercial_status = PAYMENT_STATUS_TRIAL
    current.billing_amount = None
    current.billing_currency = "BRL"
    current.next_due_date = current.trial_expires
    current.pending_plan = None
    current.billing_provider = current.billing_provider or "local"
    current.last_verified_at = current.trial_started_at
    return save_license(_normalize_billing_fields(current)), True, False


def update_plan(
    tenant_id: str,
    plan: LicensePlan,
    licensed_modules: Optional[List[str]] = None,
    entitlements: Optional[Dict[str, bool]] = None,
    billing_cycle: Optional[BillingCycle] = None,
    payment_status: Optional[str] = None,
) -> LicenseModel:
    normalized_tenant = _normalize_tenant_id(tenant_id)
    if resolve_dev_license_context().enabled:
        return build_dev_license(normalized_tenant)
    current = get_license_status(normalized_tenant)

    current.plan = plan
    if plan == "trial":
        current.trial_active = True
        if not current.trial_expires:
            current.trial_expires = _trial_expires_iso(DEFAULT_TRIAL_DAYS)
    else:
        current.trial_active = False
        current.trial_expires = None

    if licensed_modules is not None:
        current.licensed_modules = _normalize_modules(licensed_modules)
    current.entitlements = _build_entitlements(plan, current.licensed_modules, entitlements)
    if billing_cycle in ("monthly", "quarterly", "yearly"):
        current.billing_cycle = billing_cycle
    if payment_status:
        current.payment_status = str(payment_status).strip().lower()
    elif plan == "trial":
        current.payment_status = PAYMENT_STATUS_TRIAL
    else:
        current.payment_status = PAYMENT_STATUS_ACTIVE
    current.commercial_status = _commercial_status_from_payment(current)
    return save_license(_normalize_billing_fields(current))


def start_session(
    tenant_id: str,
    device_fingerprint: Optional[str] = None,
    ttl_minutes: int = DEFAULT_SESSION_TTL_MINUTES,
) -> Dict[str, object]:
    normalized_tenant = _normalize_tenant_id(tenant_id)
    if resolve_dev_license_context().enabled:
        started_at = utc_now_iso()
        dev_license = build_dev_license(normalized_tenant)
        return {
            "tenant_id": dev_license.tenant_id,
            "session_id": f"dev-{uuid.uuid4().hex}",
            "session_started_at": started_at,
            "session_expires_at": _session_expires_iso(ttl_minutes),
            "device_fingerprint_hash": _normalize_device_fingerprint(device_fingerprint),
            "plan": dev_license.plan,
            "trial_active": dev_license.trial_active,
            "valid": True,
            "license_mode": dev_license.license_mode,
        }
    current = get_license_status(normalized_tenant)
    fingerprint_hash = _normalize_device_fingerprint(device_fingerprint)
    current = _touch_device(current, device_fingerprint)
    started_at = utc_now_iso()
    current.active_session_id = uuid.uuid4().hex
    current.session_started_at = started_at
    current.session_expires_at = _session_expires_iso(ttl_minutes)
    current.last_verified_at = started_at
    current.last_seen_at = started_at
    saved = save_license(_normalize_billing_fields(current))
    return {
        "tenant_id": saved.tenant_id,
        "session_id": saved.active_session_id,
        "session_started_at": saved.session_started_at,
        "session_expires_at": saved.session_expires_at,
        "device_fingerprint_hash": fingerprint_hash,
        "plan": saved.plan,
        "trial_active": saved.trial_active,
        "valid": True,
    }


def validate_session(
    tenant_id: str,
    session_id: Optional[str] = None,
    device_fingerprint: Optional[str] = None,
) -> Dict[str, object]:
    normalized_tenant = _normalize_tenant_id(tenant_id)
    if resolve_dev_license_context().enabled:
        dev_license = build_dev_license(normalized_tenant)
        if not session_id:
            return {
                "tenant_id": dev_license.tenant_id,
                "session_id": None,
                "session_expires_at": None,
                "device_fingerprint_hash": _normalize_device_fingerprint(device_fingerprint),
                "valid": False,
                "reasons": ["session_missing"],
                "plan": dev_license.plan,
                "trial_active": dev_license.trial_active,
                "license_mode": dev_license.license_mode,
            }
        return {
            "tenant_id": dev_license.tenant_id,
            "session_id": session_id,
            "session_expires_at": _session_expires_iso(DEFAULT_SESSION_TTL_MINUTES),
            "device_fingerprint_hash": _normalize_device_fingerprint(device_fingerprint),
            "valid": True,
            "reasons": [],
            "plan": dev_license.plan,
            "trial_active": dev_license.trial_active,
            "license_mode": dev_license.license_mode,
        }
    current = get_license_status(normalized_tenant)
    fingerprint_hash = _normalize_device_fingerprint(device_fingerprint)
    reasons: List[str] = []

    if not current.active_session_id:
        reasons.append("session_missing")
    elif not session_id or session_id != current.active_session_id:
        reasons.append("session_mismatch")
    elif _is_expired(current.session_expires_at):
        reasons.append("session_expired")

    if current.primary_device_fingerprint and fingerprint_hash:
        if fingerprint_hash not in current.device_fingerprints:
            reasons.append("device_unrecognized")

    if current.plan == "trial" and not current.trial_active:
        reasons.append("trial_inactive")

    valid = len(reasons) == 0
    if valid:
        current = _touch_device(current, device_fingerprint)
        current.last_verified_at = utc_now_iso()
        current.last_seen_at = current.last_verified_at
        current = save_license(_normalize_billing_fields(current))
    elif "session_expired" in reasons and current.active_session_id:
        current = save_license(_normalize_billing_fields(_clear_session(current)))

    return {
        "tenant_id": normalized_tenant,
        "session_id": current.active_session_id,
        "session_expires_at": current.session_expires_at,
        "device_fingerprint_hash": fingerprint_hash,
        "valid": valid,
        "reasons": reasons,
        "plan": current.plan,
        "trial_active": current.trial_active,
    }


def check_entitlement(
    tenant_id: str,
    module_name: str,
    session_id: Optional[str] = None,
    device_fingerprint: Optional[str] = None,
) -> Dict[str, object]:
    normalized_tenant = _normalize_tenant_id(tenant_id)
    normalized_module = str(module_name or "").strip().lower()
    if not normalized_module:
        return {
            "tenant_id": normalized_tenant,
            "module": normalized_module,
            "allowed": False,
            "reason": "module_required",
        }

    license_status = get_license_status(normalized_tenant)
    session_state = None
    if session_id:
        session_state = validate_session(
            normalized_tenant,
            session_id=session_id,
            device_fingerprint=device_fingerprint,
        )
    trial_usable = license_status.plan != "trial" or license_status.trial_active
    allowed = bool(license_status.entitlements.get(normalized_module, False)) and trial_usable
    if session_state and not bool(session_state.get("valid")):
        allowed = False
        reason = "session_invalid"
    elif not trial_usable:
        reason = "trial_inactive"
    else:
        reason = "entitled" if allowed else "module_not_in_plan"
    payload = {
        "tenant_id": normalized_tenant,
        "module": normalized_module,
        "allowed": allowed,
        "reason": reason,
        "plan": license_status.plan,
        "trial_active": license_status.trial_active,
        "license_mode": license_status.license_mode,
    }
    if session_state is not None:
        payload["session_valid"] = bool(session_state.get("valid"))
        payload["session_reasons"] = session_state.get("reasons", [])
    return payload

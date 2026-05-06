from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from apps.licensing.billing_model import BillingSubscriptionModel


MAX_PROCESSED_EVENTS = 1000


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def get_billing_events_path() -> Path:
    configured = os.getenv("AURION_BILLING_EVENTS_PATH", "").strip()
    if configured:
        return Path(configured).expanduser()
    return Path(__file__).resolve().parents[2] / "data" / "billing_events.json"


def _ensure_storage(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text('{"processed_events": {}, "subscriptions": {}}', encoding="utf-8")


def _read_state() -> Dict[str, Any]:
    path = get_billing_events_path()
    _ensure_storage(path)
    try:
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            return {"processed_events": {}, "subscriptions": {}}
        payload = json.loads(raw)
        if not isinstance(payload, dict):
            return {"processed_events": {}, "subscriptions": {}}
        if not isinstance(payload.get("processed_events"), dict):
            payload["processed_events"] = {}
        if not isinstance(payload.get("subscriptions"), dict):
            payload["subscriptions"] = {}
        return payload
    except Exception:
        return {"processed_events": {}, "subscriptions": {}}


def _write_state(state: Dict[str, Any]) -> None:
    path = get_billing_events_path()
    _ensure_storage(path)
    path.write_text(
        json.dumps(state, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )


def has_processed_event(event_id: str) -> bool:
    normalized = (event_id or "").strip()
    if not normalized:
        return False
    state = _read_state()
    processed = state.get("processed_events", {})
    return normalized in processed


def mark_processed_event(event_id: str, payload: Dict[str, Any]) -> None:
    normalized = (event_id or "").strip()
    if not normalized:
        return
    state = _read_state()
    processed = state.setdefault("processed_events", {})
    processed[normalized] = {
        "processed_at": _utc_now_iso(),
        "payload": payload,
    }

    # Keep only the most recent MAX_PROCESSED_EVENTS records.
    if len(processed) > MAX_PROCESSED_EVENTS:
        keys = list(processed.keys())
        overflow = len(processed) - MAX_PROCESSED_EVENTS
        for key in keys[:overflow]:
            processed.pop(key, None)

    _write_state(state)


def load_subscription(tenant_id: str) -> Optional[BillingSubscriptionModel]:
    normalized = (tenant_id or "").strip().lower()
    if not normalized:
        return None
    state = _read_state()
    row = state.get("subscriptions", {}).get(normalized)
    if not isinstance(row, dict):
        return None
    try:
        return BillingSubscriptionModel(**row)
    except Exception:
        return None


def save_subscription(subscription: BillingSubscriptionModel) -> BillingSubscriptionModel:
    normalized = subscription.tenant_id.strip().lower()
    state = _read_state()
    subscriptions = state.setdefault("subscriptions", {})
    subscriptions[normalized] = subscription.model_dump()
    _write_state(state)
    return subscription


def list_subscriptions() -> List[BillingSubscriptionModel]:
    state = _read_state()
    rows: List[BillingSubscriptionModel] = []
    for tenant_id, row in state.get("subscriptions", {}).items():
        if not isinstance(row, dict):
            continue
        try:
            model = BillingSubscriptionModel(**row)
            if not model.tenant_id:
                model.tenant_id = str(tenant_id).strip().lower()
            rows.append(model)
        except Exception:
            continue
    return rows


def find_subscription_by_external_ids(
    customer_id: Optional[str] = None,
    subscription_id: Optional[str] = None,
    checkout_id: Optional[str] = None,
) -> Optional[BillingSubscriptionModel]:
    target_customer = (customer_id or "").strip()
    target_subscription = (subscription_id or "").strip()
    target_checkout = (checkout_id or "").strip()
    if not (target_customer or target_subscription or target_checkout):
        return None

    for subscription in list_subscriptions():
        if target_customer and subscription.external_customer_id == target_customer:
            return subscription
        if target_subscription and subscription.external_subscription_id == target_subscription:
            return subscription
        if target_checkout and subscription.external_checkout_id == target_checkout:
            return subscription
    return None

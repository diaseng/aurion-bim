from __future__ import annotations

from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


LicensePlan = Literal["trial", "starter", "pro", "enterprise"]
BillingCycle = Literal["monthly", "quarterly", "yearly"]


class LicenseModel(BaseModel):
    tenant_id: str
    plan: LicensePlan
    trial_active: bool
    license_mode: str = "trial"
    license_source: str = "store"
    trial_started_at: Optional[str] = None
    trial_expires: Optional[str] = None
    trial_activation_count: int = 0
    licensed_modules: List[str] = Field(default_factory=list)
    entitlements: Dict[str, bool] = Field(default_factory=dict)
    primary_device_fingerprint: Optional[str] = None
    device_fingerprints: List[str] = Field(default_factory=list)
    active_session_id: Optional[str] = None
    session_started_at: Optional[str] = None
    session_expires_at: Optional[str] = None
    last_seen_at: Optional[str] = None
    last_verified_at: Optional[str] = None
    external_customer_id: Optional[str] = None
    external_subscription_id: Optional[str] = None
    external_checkout_id: Optional[str] = None
    machine_fingerprint: Optional[str] = None
    payment_status: str = "trial"
    billing_cycle: Optional[BillingCycle] = None
    billing_amount: Optional[float] = None
    billing_currency: str = "BRL"
    next_due_date: Optional[str] = None
    billing_provider: str = "local"
    pending_plan: Optional[LicensePlan] = None
    commercial_status: str = "trial"
    last_billing_event_id: Optional[str] = None

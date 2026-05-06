from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field

from apps.licensing.license_model import BillingCycle, LicensePlan


CommercialPlan = Literal["starter", "pro", "enterprise"]
BillingStatus = Literal[
    "trial",
    "pending_payment",
    "active_subscription",
    "overdue",
    "canceled",
    "inactive",
]


class BillingSubscriptionModel(BaseModel):
    tenant_id: str
    plan_id: LicensePlan
    billing_cycle: Optional[BillingCycle] = None
    amount: float = 0.0
    currency: str = "BRL"
    status: BillingStatus = "trial"
    external_subscription_id: Optional[str] = None
    external_customer_id: Optional[str] = None
    external_checkout_id: Optional[str] = None
    checkout_url: Optional[str] = None
    trial_active: bool = False
    next_due_date: Optional[str] = None
    provider: str = "local"
    pending_plan_id: Optional[CommercialPlan] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    canceled_at: Optional[str] = None
    last_event: Optional[str] = None
    last_event_id: Optional[str] = None
    metadata: dict[str, str] = Field(default_factory=dict)

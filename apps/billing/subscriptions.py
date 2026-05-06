from typing import Dict, Any

PLANS = ["free", "professional", "enterprise"]

class Subscription:
    def __init__(self, org_id: str, plan: str, users: int):
        self.org_id = org_id
        self.plan = plan
        self.users = users

_subscriptions: Dict[str, Subscription] = {}

def create_subscription(data: Dict[str, Any]) -> Subscription:
    sub = Subscription(data["org_id"], data["plan"], data["users"])
    _subscriptions[sub.org_id] = sub
    return sub

def upgrade_plan(org_id: str, new_plan: str) -> bool:
    sub = _subscriptions.get(org_id)
    if sub and new_plan in PLANS:
        sub.plan = new_plan
        return True
    return False

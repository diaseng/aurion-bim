import sys
import os
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from apps.billing.subscriptions import create_subscription, upgrade_plan

def test_create_subscription():
    sub = create_subscription({"org_id": "ORG01", "plan": "free", "users": 2})
    assert sub.plan == "free"

def test_upgrade_plan():
    create_subscription({"org_id": "ORG02", "plan": "free", "users": 3})
    assert upgrade_plan("ORG02", "professional")

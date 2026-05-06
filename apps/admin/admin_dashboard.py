from apps.auth.users import _users
from apps.auth.organizations import _orgs
from apps.metrics.usage_metrics import _metrics

def list_users():
    return list(_users.values())

def list_orgs():
    return list(_orgs.values())

def platform_metrics():
    return _metrics

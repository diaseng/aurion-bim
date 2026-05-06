from typing import Dict

ROLES = ["admin", "engineer", "viewer"]

_permissions: Dict[str, str] = {}

def check_permission(user_role: str, required_role: str) -> bool:
    role_hierarchy = {"admin": 3, "engineer": 2, "viewer": 1}
    return role_hierarchy.get(user_role, 0) >= role_hierarchy.get(required_role, 0)

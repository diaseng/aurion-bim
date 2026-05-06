"""
Minimal RBAC layer for administrative actions.

SAFE MODE:
- Static role-permission map (no user DB).
- Deterministic checks via ``check_permission(role, action)``.
"""

from __future__ import annotations

from typing import Dict, Set


ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "admin": {"*"},
    "operator": {
        "admin.read.*",
        "projects.read",
        "plugins.read",
        "plugins.execute",
        "simulation.run",
    },
    "viewer": {
        "admin.read.*",
        "projects.read",
        "plugins.read",
    },
}


def normalize_role(role: str | None) -> str:
    normalized = (role or "").strip().lower()
    return normalized


def role_exists(role: str | None) -> bool:
    return normalize_role(role) in ROLE_PERMISSIONS


def check_permission(role: str | None, action: str) -> bool:
    """
    Return True when role is allowed to execute action.

    Examples:
    - admin + any action -> True
    - operator + plugins.execute -> True
    - viewer + plugins.execute -> False
    """
    normalized_role = normalize_role(role)
    normalized_action = str(action or "").strip().lower()
    if not normalized_role or not normalized_action:
        return False

    permissions = ROLE_PERMISSIONS.get(normalized_role)
    if not permissions:
        return False

    if "*" in permissions:
        return True

    if normalized_action in permissions:
        return True

    for perm in permissions:
        if perm.endswith(".*"):
            prefix = perm[:-2]
            if normalized_action == prefix or normalized_action.startswith(prefix + "."):
                return True

    return False

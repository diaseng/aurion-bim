"""
Admin authentication guard for administrative endpoints.

SAFE MODE:
- Minimal Bearer-token validation using environment variable only.
- No external services or dependencies.
"""

from __future__ import annotations

import os
import secrets
from typing import Any, Dict, Optional

from fastapi import HTTPException, Request
from apps.core.rbac import check_permission, role_exists


def _extract_bearer_token(authorization_header: Optional[str]) -> Optional[str]:
    if not authorization_header:
        return None

    value = authorization_header.strip()
    if not value:
        return None

    parts = value.split(" ", 1)
    if len(parts) != 2:
        return None

    scheme, token = parts[0], parts[1].strip()
    if scheme.lower() != "bearer":
        return None
    if not token:
        return None
    return token


def _resolve_role(request: Request) -> str:
    role_value = (
        request.headers.get("X-Aurion-Role")
        or request.headers.get("X-Aurion-Admin-Role")
        or os.getenv("AURION_ADMIN_DEFAULT_ROLE", "admin")
    )
    normalized = (role_value or "").strip().lower()
    if not role_exists(normalized):
        raise HTTPException(status_code=403, detail="Forbidden")
    return normalized


def _resolve_actor(request: Request, role: str) -> str:
    actor = (request.headers.get("X-Aurion-Actor") or "").strip()
    if actor:
        return actor
    return f"admin:{role}"


def require_admin_auth(
    request: Request,
    action: str = "admin.read",
    allow_when_unconfigured: bool = False,
) -> Dict[str, Any]:
    """
    Require Authorization: Bearer <token> where token == AURION_ADMIN_TOKEN.

    Returns:
        actor context when request is authorized.

    Raises:
        HTTPException(401) when token is missing, not configured, or invalid.
        HTTPException(403) when role has no permission for action.
    """
    expected_token = os.getenv("AURION_ADMIN_TOKEN", "").strip()
    authorization_header = request.headers.get("Authorization")
    provided_token = _extract_bearer_token(authorization_header)
    role = _resolve_role(request)
    actor = _resolve_actor(request, role)

    if not expected_token:
        if not allow_when_unconfigured:
            raise HTTPException(status_code=401, detail="Unauthorized")
        if action and not check_permission(role, action):
            raise HTTPException(status_code=403, detail="Forbidden")
        return {"actor": actor, "role": role, "authenticated": False}

    if (
        not provided_token
        or not secrets.compare_digest(provided_token, expected_token)
    ):
        raise HTTPException(status_code=401, detail="Unauthorized")

    if action and not check_permission(role, action):
        raise HTTPException(status_code=403, detail="Forbidden")

    return {"actor": actor, "role": role, "authenticated": True}

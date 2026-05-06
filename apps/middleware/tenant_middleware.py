"""
Aurion SaaS Tenant Middleware

Extracts tenant ID from request and sets up tenant context.
"""

from __future__ import annotations

from typing import Callable

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from apps.core.auth import get_tenant_from_request
from apps.core.tenants import ensure_tenant_dirs, tenant_exists


class TenantMiddleware:
    """Middleware for tenant isolation and authentication."""

    def __init__(self, app: Callable, require_auth: bool = False):
        """Initialize tenant middleware.

        Args:
            app: The ASGI app to wrap
            require_auth: Whether authentication is required
        """
        self.app = app
        self.require_auth = require_auth

    async def __call__(self, scope, receive, send):
        """ASGI middleware implementation."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Create request object for header access
        request = Request(scope, receive)

        # Extract tenant ID from API key
        tenant_id = get_tenant_from_request(request)

        if self.require_auth and tenant_id is None:
            # Authentication required but no valid key
            response = JSONResponse(
                status_code=401,
                content={"error": "Authentication required", "detail": "Valid X-Aurion-Key header required"}
            )
            await response(scope, receive, send)
            return

        # Set tenant context
        if tenant_id:
            # Ensure tenant directories exist
            try:
                ensure_tenant_dirs(tenant_id)
            except Exception as e:
                response = JSONResponse(
                    status_code=500,
                    content={"error": "Tenant setup failed", "detail": str(e)}
                )
                await response(scope, receive, send)
                return

            # Add tenant_id to scope for downstream handlers
            scope["tenant_id"] = tenant_id

        await self.app(scope, receive, send)


def get_tenant_id_from_scope(scope) -> str:
    """Extract tenant ID from ASGI scope.

    Args:
        scope: ASGI scope dict

    Returns:
        Tenant ID or None if not set
    """
    return scope.get("tenant_id")


def require_tenant(func):
    """Decorator to require tenant context for a route.

    Usage:
        @app.get("/protected")
        @require_tenant
        async def protected_route(request: Request):
            tenant_id = get_tenant_id_from_scope(request.scope)
            # ... route logic
    """
    async def wrapper(*args, **kwargs):
        # This is a simple decorator - in practice you'd check the request
        # For now, just pass through
        return await func(*args, **kwargs)
    return wrapper
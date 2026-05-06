"""
Aurion SaaS Request Context Middleware

Handles request timing and audit logging.
"""

from __future__ import annotations

import time
from typing import Callable

from fastapi import Request, Response

from apps.core.audit import log_request
from apps.middleware.tenant_middleware import get_tenant_id_from_scope


class RequestContextMiddleware:
    """Middleware for request timing and audit logging."""

    def __init__(self, app: Callable, enable_audit: bool = True):
        """Initialize request context middleware.

        Args:
            app: The ASGI app to wrap
            enable_audit: Whether to enable audit logging
        """
        self.app = app
        self.enable_audit = enable_audit

    async def __call__(self, scope, receive, send):
        """ASGI middleware implementation."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Record start time
        start_time = time.time()

        # Create request for header access
        request = Request(scope, receive)

        # Track response details
        response_details = {"status_code": 200, "content_length": 0}

        async def send_wrapper(message):
            """Intercept response messages to capture status and size."""
            if message["type"] == "http.response.start":
                response_details["status_code"] = message["status"]
            elif message["type"] == "http.response.body":
                response_details["content_length"] += len(message.get("body", b""))

            await send(message)

        # Call the app
        await self.app(scope, receive, send_wrapper)

        # Calculate duration
        duration_ms = (time.time() - start_time) * 1000

        # Log request if audit is enabled
        if self.enable_audit:
            tenant_id = get_tenant_id_from_scope(scope)
            endpoint = f"{request.method} {request.url.path}"
            user_agent = request.headers.get("user-agent")
            remote_ip = self._get_remote_ip(request)

            log_request(
                tenant_id=tenant_id,
                endpoint=endpoint,
                method=request.method,
                response_code=response_details["status_code"],
                duration_ms=duration_ms,
                payload_size=response_details["content_length"],
                user_agent=user_agent,
                remote_ip=remote_ip
            )

    def _get_remote_ip(self, request: Request) -> str:
        """Extract remote IP from request."""
        # Check common headers for forwarded IP
        for header in ["x-forwarded-for", "x-real-ip", "cf-connecting-ip"]:
            ip = request.headers.get(header)
            if ip:
                # Take first IP if comma-separated
                return ip.split(",")[0].strip()

        # Fallback to direct connection
        return getattr(request.client, "host", "unknown") if request.client else "unknown"
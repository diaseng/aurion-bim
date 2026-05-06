from __future__ import annotations

import hashlib
import hmac
import os
import time
from collections import deque
from threading import Lock
from typing import Deque, Dict

from fastapi import Request
from fastapi.responses import JSONResponse, Response


_RATE_LIMIT_LOCK = Lock()
_RATE_LIMIT_BUCKETS: Dict[str, Deque[float]] = {}
_EXEMPT_PREFIXES = (
    "/health",
    "/system/health",
    "/system/ready",
    "/capabilities",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/billing/webhooks/asaas",
    "/webhooks/asaas",
)


def _parse_bool_env(name: str, default: bool = False) -> bool:
    raw = str(os.getenv(name, "")).strip().lower()
    if not raw:
        return default
    if raw in {"1", "true", "yes", "on"}:
        return True
    if raw in {"0", "false", "no", "off"}:
        return False
    return default


def _should_skip_path(path: str) -> bool:
    normalized = str(path or "").strip() or "/"
    return any(normalized.startswith(prefix) for prefix in _EXEMPT_PREFIXES)


def _client_identifier(request: Request) -> str:
    forwarded = str(request.headers.get("x-forwarded-for") or "").split(",")[0].strip()
    client_host = forwarded or (request.client.host if request.client else "local")
    bucket = request.url.path.strip("/").split("/", 1)[0] or "root"
    return f"{client_host}:{bucket}"


def _rate_limit_response(limit: int, window_seconds: int) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={
            "detail": "Rate limit exceeded",
            "limit_per_window": limit,
            "window_seconds": window_seconds,
        },
    )


def _verify_rate_limit(request: Request) -> JSONResponse | None:
    if _should_skip_path(request.url.path):
        return None

    limit = max(30, int(os.getenv("AURION_API_RATE_LIMIT_PER_MINUTE", "6000")))
    window_seconds = max(10, int(os.getenv("AURION_API_RATE_LIMIT_WINDOW_SECONDS", "60")))
    now = time.time()
    key = _client_identifier(request)

    with _RATE_LIMIT_LOCK:
        bucket = _RATE_LIMIT_BUCKETS.setdefault(key, deque())
        while bucket and now - bucket[0] > window_seconds:
            bucket.popleft()
        if len(bucket) >= limit:
            return _rate_limit_response(limit, window_seconds)
        bucket.append(now)

    return None


def _signature_required_for_request(request: Request) -> bool:
    if _should_skip_path(request.url.path):
        return False
    if request.method.upper() in {"GET", "HEAD", "OPTIONS"}:
        return False
    return _parse_bool_env("AURION_REQUIRE_REQUEST_SIGNATURE", default=False)


def _signature_error(detail: str, status_code: int = 401) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"detail": detail})


async def _verify_request_signature(request: Request) -> JSONResponse | None:
    if not _signature_required_for_request(request):
        return None

    secret = str(os.getenv("AURION_REQUEST_SIGNING_SECRET", "")).strip()
    if not secret:
        return _signature_error("Request signing secret not configured", status_code=503)

    signature = str(request.headers.get("X-Aurion-Signature") or "").strip().lower()
    timestamp = str(request.headers.get("X-Aurion-Timestamp") or "").strip()
    if not signature or not timestamp:
        return _signature_error("Missing request signature headers")

    try:
        sent_at = int(timestamp)
    except ValueError:
        return _signature_error("Invalid request signature timestamp")

    skew_seconds = max(30, int(os.getenv("AURION_REQUEST_SIGNING_CLOCK_SKEW_SECONDS", "300")))
    now = int(time.time())
    if abs(now - sent_at) > skew_seconds:
        return _signature_error("Expired request signature")

    body = await request.body()
    body_hash = hashlib.sha256(body).hexdigest()
    payload = "\n".join(
        [
            request.method.upper(),
            request.url.path,
            timestamp,
            body_hash,
        ]
    ).encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest().lower()
    if not hmac.compare_digest(signature, expected):
        return _signature_error("Invalid request signature")
    return None


async def apply_http_request_security(request: Request) -> JSONResponse | None:
    limited = _verify_rate_limit(request)
    if limited is not None:
        return limited
    return await _verify_request_signature(request)


def append_http_security_headers(response: Response) -> None:
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "same-origin")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault(
        "X-Aurion-RateLimit-Limit",
        str(max(30, int(os.getenv("AURION_API_RATE_LIMIT_PER_MINUTE", "6000")))),
    )

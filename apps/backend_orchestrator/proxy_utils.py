from __future__ import annotations

from fastapi.responses import JSONResponse
import requests


def upstream_error_response(module: str, target_url: str, error: Exception) -> JSONResponse:
    normalized_module = str(module or "module").strip().lower() or "module"
    module_label = normalized_module.capitalize()

    if isinstance(error, requests.Timeout):
        status_code = 504
        error_code = "upstream_timeout"
        failure_class = "route_failure"
        message = f"{module_label} upstream timeout while loading {target_url}."
    elif isinstance(error, requests.ConnectionError):
        status_code = 503
        error_code = "upstream_unavailable"
        failure_class = "proxy_mismatch"
        message = f"{module_label} upstream unavailable at {target_url}."
    else:
        status_code = 502
        error_code = "upstream_proxy_error"
        failure_class = "route_failure"
        message = f"Falha ao encaminhar a requisicao para {module_label}."

    detail = {
        "message": message,
        "module": normalized_module,
        "target_url": target_url,
        "failure_class": failure_class,
        "upstream_error_type": error.__class__.__name__,
        "upstream_error": str(error) or None,
    }

    return JSONResponse(
        status_code=status_code,
        content={
            "ok": False,
            "error": error_code,
            "message": message,
            "detail": detail,
        },
    )

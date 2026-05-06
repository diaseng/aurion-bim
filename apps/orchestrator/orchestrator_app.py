"""
Aurion BIM Orchestrator (FastAPI)

Goals
- Load engines from AURION_ENGINES_JSON robustly (Windows-friendly quoting/escaping).
- Provide registry + health aggregation for engines.
- Provide a generic engine proxy: /engine/{engine}/{path:path}
- Provide module-friendly proxy: /vesta/{path:path} (and future modules via MODULE_PROXY_ALLOWLIST)
- Keep lightweight job orchestration API (submit/get/cancel) as a thin wrapper over engine jobs when needed.
- Avoid proxy-related localhost issues by disabling env proxies for this process.

This file is designed to be dropped-in as:
  apps/orchestrator/orchestrator_app.py
and launched with:
  python -m uvicorn apps.orchestrator.orchestrator_app:app --host 127.0.0.1 --port 7005
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import time
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

import httpx
from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from apps.plugins.http_contracts import (
    execute_plugin_contract,
    install_plugin_contract,
    list_plugins_contract,
)
from apps.core.admin_auth import require_admin_auth
from apps.core.audit import log_admin_action
from apps.core.config import get_runtime_config
from apps.core.feature_flags import get_feature_flags, is_feature_enabled
from apps.core.http_security import apply_http_request_security, append_http_security_headers
from apps.core.maintenance import check_operational_integrity
from apps.core.rbac import check_permission
from apps.core.runtime_metrics import (
    get_runtime_metrics,
    get_runtime_metrics_history,
    increment_error,
    increment_request,
    increment_simulation_runs,
    set_active_plugins,
)
from apps.urban.http_contracts import (
    city_model_contract,
    energy_district_contract,
    urban_metrics_contract,
)
from apps.core.collaboration_contracts import router as collaboration_router
from apps.core.coordination_contracts import router as coordination_router
from apps.core.analysis_contracts import router as analysis_router
from apps.core.element_contracts import router as element_router
from apps.core.review_contracts import router as review_router
from apps.core.revision_discipline_contracts import router as revision_discipline_router
from apps.core.module_registry import router as module_registry_router
from apps.kernel.endpoints_parametric import router as kernel_router
from apps.catalog.catalog_contracts import router as catalog_router
from apps.ifc.contracts import router as ifc_router
from apps.licensing.licensing_contracts import router as licensing_router
from apps.knowledge.contracts import router as knowledge_router
from apps.ai.materials.contracts import router as ai_materials_router


# ============================================================
# 0) HARD DISABLE PROXY in this process (httpx is used heavily)
#    Prevent localhost checks from going through corporate proxies.
# ============================================================
for k in (
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
    "http_proxy", "https_proxy", "all_proxy",
    "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE",
):
    if k in os.environ:
        os.environ.pop(k, None)

# Ensure localhost bypass
os.environ.setdefault("NO_PROXY", "127.0.0.1,localhost")
os.environ.setdefault("no_proxy", "127.0.0.1,localhost")

# Optional: reduce noisy telemetry in some environments
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")


# ============================================================
# Models
# ============================================================
class EngineSpec(BaseModel):
    name: str
    module: str
    base_url: str
    enabled: bool = True

    @property
    def health_url(self) -> str:
        return self.base_url.rstrip("/") + "/health"

    @property
    def capabilities_url(self) -> str:
        return self.base_url.rstrip("/") + "/capabilities"


class EnginesEnvelope(BaseModel):
    ts: str
    engines: List[EngineSpec]
    parse_error: Optional[str] = None


class HealthResult(BaseModel):
    module: str
    ok: bool
    status: int
    url: str
    error: Optional[str] = None
    body_preview: Optional[str] = None


class RegistryHealthEnvelope(BaseModel):
    ts: str
    count: int
    results: List[HealthResult]


class PluginInstallRequest(BaseModel):
    plugin_name: Optional[str] = None
    name: Optional[str] = None
    plugin: Optional[str] = None


class PluginExecuteRequest(BaseModel):
    plugin_name: Optional[str] = None
    name: Optional[str] = None
    plugin: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)


class UrbanMetricsRequest(BaseModel):
    project_id: str
    city_model: Dict[str, Any] = Field(default_factory=dict)


class EnergyDistrictRequest(BaseModel):
    project_id: str
    buildings: List[Any] = Field(default_factory=list)


# Explicit rebuild avoids edge cases when the module is loaded dynamically in tests.
for _model in (UrbanMetricsRequest, EnergyDistrictRequest):
    _model.model_rebuild()


# ============================================================
# Config
# ============================================================
AURION_GATEWAY_HEADER_NAME = os.getenv("AURION_GATEWAY_HEADER_NAME", "x-aurion-gateway")
AURION_GATEWAY_HEADER_VALUE = os.getenv("AURION_GATEWAY_HEADER_VALUE", "aurion-local-dev")

# NOTE: Module-friendly paths that should proxy to engines (start with Vesta only).
MODULE_PROXY_ALLOWLIST = set(
    x.strip().lower()
    for x in os.getenv("AURION_MODULE_PROXY_ALLOWLIST", "vesta").split(",")
    if x.strip()
)

DEFAULT_ENGINES = [
    # Keep projects as "core" if you use a dedicated service, otherwise it can be disabled.
    {"name": "projects", "module": "projects", "base_url": "http://127.0.0.1:7070"},
    {"name": "vesta", "module": "vesta", "base_url": "http://127.0.0.1:7010"},
    {"name": "mercurio", "module": "mercurio", "base_url": "http://127.0.0.1:7040"},
    {"name": "minerva", "module": "minerva", "base_url": "http://127.0.0.1:7050"},
]

HTTP_TIMEOUT_S = float(os.getenv("AURION_HTTP_TIMEOUT_S", "30"))
HTTP_LONG_TIMEOUT_S = float(os.getenv("AURION_HTTP_LONG_TIMEOUT_S", "120"))
APP_STARTED_AT = time.time()


# ============================================================
# Helpers: robust env JSON parsing (Windows-friendly)
# ============================================================
def _ts() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _try_parse_json(s: str) -> Any:
    """
    Try a few strategies because Windows 'set' often leads to:
      - escaped quotes: {\"engines\":[...]}
      - outer quotes:   "{\"engines\":[...]}"
    """
    s = (s or "").strip()
    if not s:
        raise ValueError("empty")

    # Strip optional surrounding quotes
    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
        s = s[1:-1].strip()

    # If it looks like it was escaped (\"), unescape.
    if '\\"' in s:
        s = s.replace('\\"', '"')

    # Some shells escape braces weirdly; normalize common patterns.
    s = re.sub(r"\\{2,}", r"\\", s)

    return json.loads(s)


def load_engines_from_env() -> Tuple[List[EngineSpec], Optional[str]]:
    raw = os.getenv("AURION_ENGINES_JSON", "").strip()
    if not raw:
        return [EngineSpec(**x) for x in DEFAULT_ENGINES], None

    try:
        data = _try_parse_json(raw)
        engines_raw = data.get("engines") if isinstance(data, dict) else None
        if not isinstance(engines_raw, list):
            raise ValueError("expected object with key 'engines' as a list")
        engines: List[EngineSpec] = []
        for it in engines_raw:
            if not isinstance(it, dict):
                continue
            # accept either "url" or "base_url"
            if "base_url" not in it and "url" in it:
                it["base_url"] = it["url"]
            engines.append(EngineSpec(**it))
        if not engines:
            raise ValueError("no valid engines found")
        return engines, None
    except Exception as e:
        # Never crash import-time; fall back to defaults and expose parse_error.
        return [EngineSpec(**x) for x in DEFAULT_ENGINES], f"{type(e).__name__}: {e}"


ENGINES, ENGINES_PARSE_ERROR = load_engines_from_env()
ENGINE_BY_NAME: Dict[str, EngineSpec] = {e.name.lower(): e for e in ENGINES}
ENGINE_BY_MODULE: Dict[str, EngineSpec] = {e.module.lower(): e for e in ENGINES}


def get_engine_by_name(name: str) -> EngineSpec:
    e = ENGINE_BY_NAME.get((name or "").lower())
    if not e or not e.enabled:
        raise HTTPException(status_code=404, detail=f"Engine '{name}' not registered or disabled")
    return e


def get_engine_by_module(module: str) -> EngineSpec:
    e = ENGINE_BY_MODULE.get((module or "").lower())
    if not e or not e.enabled:
        raise HTTPException(status_code=404, detail=f"Module '{module}' engine not registered or disabled")
    return e


def _extract_plugin_name(raw: Any) -> str:
    return (
        (getattr(raw, "plugin_name", None) or "")
        or (getattr(raw, "name", None) or "")
        or (getattr(raw, "plugin", None) or "")
    ).strip()


def _uptime_seconds() -> int:
    return int(max(0.0, time.time() - APP_STARTED_AT))


def _assert_feature_enabled(flag_name: str, feature_name: str) -> None:
    if not is_feature_enabled(flag_name, default=True):
        raise HTTPException(status_code=503, detail=f"{feature_name} feature disabled")


def _authorize_action(request: Request, action: str) -> Dict[str, Any]:
    try:
        return require_admin_auth(
            request,
            action=action,
            allow_when_unconfigured=True,
        )
    except HTTPException as exc:
        log_admin_action(
            endpoint=request.url.path,
            actor=(request.headers.get("X-Aurion-Actor") or "anonymous"),
            action=action,
            status=f"denied:{exc.status_code}",
            method=request.method,
            role=(request.headers.get("X-Aurion-Role") or request.headers.get("X-Aurion-Admin-Role") or "unknown"),
        )
        raise


def _audit_success(
    request: Request,
    actor_ctx: Dict[str, Any],
    action: str,
    extra_data: Optional[Dict[str, Any]] = None,
) -> None:
    log_admin_action(
        endpoint=request.url.path,
        actor=str(actor_ctx.get("actor", "unknown")),
        action=action,
        status="success",
        method=request.method,
        role=str(actor_ctx.get("role", "unknown")),
        extra_data=extra_data,
    )


def _audit_failure(
    request: Request,
    actor_ctx: Dict[str, Any],
    action: str,
    status_code: int,
    detail: str,
) -> None:
    log_admin_action(
        endpoint=request.url.path,
        actor=str(actor_ctx.get("actor", "unknown")),
        action=action,
        status=f"error:{status_code}",
        method=request.method,
        role=str(actor_ctx.get("role", "unknown")),
        extra_data={"detail": detail},
    )


def _readiness_snapshot() -> Dict[str, Any]:
    core_modules_loaded = True
    rbac_active = check_permission("admin", "plugins.execute")
    try:
        from apps.core.audit import get_audit_logger
        audit_logger_accessible = get_audit_logger() is not None
    except Exception:
        audit_logger_accessible = False

    try:
        plugins_registry = list_plugins_contract()
        plugins_registry_available = isinstance(plugins_registry, list)
    except Exception:
        plugins_registry_available = False

    ready = all(
        [
            core_modules_loaded,
            rbac_active,
            audit_logger_accessible,
            plugins_registry_available,
        ]
    )
    return {
        "ready": ready,
        "checks": {
            "core_modules_loaded": core_modules_loaded,
            "rbac_active": rbac_active,
            "audit_logger_accessible": audit_logger_accessible,
            "plugins_registry_available": plugins_registry_available,
        },
    }


async def _fetch_json(client: httpx.AsyncClient, url: str, timeout_s: float = HTTP_TIMEOUT_S) -> Tuple[int, Any]:
    r = await client.get(url, timeout=timeout_s)
    return r.status_code, r.json() if "application/json" in (r.headers.get("content-type") or "") else r.text


def _make_client() -> httpx.AsyncClient:
    # trust_env=False to ignore proxy env vars entirely
    return httpx.AsyncClient(follow_redirects=True, timeout=HTTP_TIMEOUT_S, trust_env=False)


def _copy_headers_for_proxy(req: Request) -> Dict[str, str]:
    """
    Copy request headers to forward, dropping hop-by-hop and host-specific ones.
    Also injects AURION_GATEWAY_HEADER.
    """
    drop = {
        "host", "connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
        "te", "trailers", "transfer-encoding", "upgrade",
    }
    out: Dict[str, str] = {}
    for k, v in req.headers.items():
        lk = k.lower()
        if lk in drop:
            continue
        out[k] = v
    out[AURION_GATEWAY_HEADER_NAME] = AURION_GATEWAY_HEADER_VALUE
    return out


async def proxy_request(
    engine: EngineSpec,
    request: Request,
    path: str,
) -> Response:
    """
    Forward the incoming request to engine.base_url + path (preserving method/body/query).
    """
    target = engine.base_url.rstrip("/") + "/" + path.lstrip("/")
    method = request.method.upper()
    headers = _copy_headers_for_proxy(request)
    params = dict(request.query_params)

    body = await request.body()

    async with _make_client() as client:
        try:
            r = await client.request(
                method,
                target,
                params=params,
                content=body if body else None,
                headers=headers,
                timeout=HTTP_LONG_TIMEOUT_S if method in ("POST", "PUT", "PATCH") else HTTP_TIMEOUT_S,
            )
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e

    # Return raw response (preserve content-type)
    return Response(
        content=r.content,
        status_code=r.status_code,
        media_type=r.headers.get("content-type"),
    )


# ============================================================
# FastAPI app
# ============================================================
def _resolve_local_cors_origins() -> list[str]:
    configured = str(os.getenv("AURION_ALLOWED_ORIGINS", "")).strip()
    if configured:
        return [origin.strip() for origin in configured.split(",") if origin.strip()]
    dev_cors = str(os.getenv("AURION_DEV_CORS", "1")).strip().lower()
    if dev_cors in {"1", "true", "yes", "on", "dev", "development", "local"}:
        return ["*"]
    return [
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://127.0.0.1:5180",
        "http://localhost:5180",
    ]


LOCAL_CORS_ORIGINS = _resolve_local_cors_origins()

app = FastAPI(
    title="Aurion BIM Orchestrator",
    version=os.getenv("AURION_ORCH_VERSION", "0.2.0"),
    description="Gateway + orchestration layer for Aurion BIM engines.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=LOCAL_CORS_ORIGINS,
    allow_credentials="*" not in LOCAL_CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)
app.include_router(licensing_router)
app.include_router(catalog_router)
app.include_router(ifc_router)
app.include_router(knowledge_router)
app.include_router(ai_materials_router)
app.include_router(collaboration_router)
app.include_router(coordination_router)
app.include_router(analysis_router)
app.include_router(element_router)
app.include_router(review_router)
app.include_router(revision_discipline_router)
app.include_router(module_registry_router)
app.include_router(kernel_router)


@app.middleware("http")
async def runtime_metrics_middleware(request: Request, call_next):
    security_response = await apply_http_request_security(request)
    increment_request()
    if security_response is not None:
        increment_error()
        append_http_security_headers(security_response)
        return security_response
    response = await call_next(request)
    if response.status_code >= 400:
        increment_error()
    append_http_security_headers(response)
    return response


@app.get("/health")
async def health():
    return {"status": "ok", "service": "backend_orchestrator", "ts": _ts()}


@app.get("/system/health")
async def system_health():
    runtime_cfg = get_runtime_config()
    flags = get_feature_flags()
    plugins = list_plugins_contract()
    set_active_plugins(len(plugins))
    return {
        "status": "ok",
        "service": "backend_orchestrator",
        "ts": _ts(),
        "uptime": _uptime_seconds(),
        "engines": {
            "total": len([e for e in ENGINES if e.enabled]),
            "configured": [e.name for e in ENGINES if e.enabled],
        },
        "plugins": {
            "enabled": flags.get("ENABLE_PLUGINS", True),
            "available": len(plugins),
        },
        "simulation": {
            "enabled": flags.get("ENABLE_SIMULATION", True),
            "endpoints": [
                "/simulation/city-model",
                "/simulation/urban-metrics",
                "/simulation/energy-district",
            ],
        },
        "runtime_env": runtime_cfg.get("aurion_env", "development"),
    }


@app.get("/system/ready")
async def system_ready():
    payload = _readiness_snapshot()
    payload["ts"] = _ts()
    payload["service"] = "backend_orchestrator"
    return payload


@app.get("/system/metrics/basic")
async def system_metrics_basic():
    plugins = list_plugins_contract()
    set_active_plugins(len(plugins))
    payload = get_runtime_metrics()
    payload["ts"] = _ts()
    return payload


@app.get("/system/metrics/history")
async def system_metrics_history(limit: int = 100):
    if limit < 1 or limit > 1000:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 1000")
    return {"samples": get_runtime_metrics_history(limit=limit), "ts": _ts()}


@app.get("/system/integrity")
async def system_integrity():
    payload = check_operational_integrity()
    payload["ts"] = _ts()
    payload["service"] = "backend_orchestrator"
    return payload


@app.get("/engines", response_model=EnginesEnvelope)
@app.get("/registry", response_model=EnginesEnvelope)  # backward-compatible alias
async def engines():
    return EnginesEnvelope(ts=_ts(), engines=ENGINES, parse_error=ENGINES_PARSE_ERROR)


@app.get("/registry/health", response_model=RegistryHealthEnvelope)
async def registry_health():
    """
    Pings each engine /health. Does NOT require engines to be up.
    """
    async with _make_client() as client:
        tasks = []
        for e in ENGINES:
            url = e.health_url
            tasks.append((e.module, url, client.get(url, timeout=5.0)))
        results: List[HealthResult] = []
        for module, url, coro in tasks:
            try:
                r = await coro
                preview = r.text[:500] if r.text else ""
                results.append(HealthResult(module=module, ok=(200 <= r.status_code < 300), status=r.status_code, url=url, body_preview=preview))
            except Exception as ex:
                results.append(HealthResult(module=module, ok=False, status=0, url=url, error=str(ex)))
        return RegistryHealthEnvelope(ts=_ts(), count=len(results), results=results)


@app.get("/api/health/engines")
async def api_health_engines():
    """
    Compatibility alias for legacy backend contract:
    returns a module-keyed map with engine health states.
    """
    envelope = await registry_health()
    return {
        item.module: {
            "ok": item.ok,
            "status": item.status,
            "url": item.url,
            "error": item.error,
        }
        for item in envelope.results
    }


@app.get("/capabilities")
async def capabilities():
    """
    Returns orchestrator-level capabilities + known engines.
    """
    return {
        "ts": _ts(),
        "orchestrator": {
            "module_proxy_allowlist": sorted(MODULE_PROXY_ALLOWLIST),
            "gateway_header_name": AURION_GATEWAY_HEADER_NAME,
        },
        "contracts": {
            "federation": [
                "/projects/{project_id}/federation",
                "/ifc/federation/{project_id}",
                "/ifc/federation/merge",
                "/ifc/federation/clash-detection",
            ]
        },
        "engines": [e.model_dump() for e in ENGINES],
    }


@app.get("/plugins/list")
def plugins_list(request: Request):
    _assert_feature_enabled("ENABLE_PLUGINS", "Plugins")
    action = "plugins.read"
    actor_ctx = _authorize_action(request, action)
    payload = {"plugins": list_plugins_contract()}
    set_active_plugins(len(payload["plugins"]))
    _audit_success(request, actor_ctx, action, extra_data={"plugins_count": len(payload["plugins"])})
    return payload


@app.post("/plugins/install")
def plugins_install(req: PluginInstallRequest, request: Request):
    _assert_feature_enabled("ENABLE_PLUGINS", "Plugins")
    action = "plugins.execute"
    actor_ctx = _authorize_action(request, action)
    plugin_name = _extract_plugin_name(req)
    if not plugin_name:
        _audit_failure(request, actor_ctx, action, 400, "plugin_name is required")
        raise HTTPException(status_code=400, detail="plugin_name is required")

    try:
        payload = install_plugin_contract(plugin_name)
        _audit_success(request, actor_ctx, action, extra_data={"plugin_name": plugin_name})
        return payload
    except LookupError as exc:
        _audit_failure(request, actor_ctx, action, 404, str(exc))
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        _audit_failure(request, actor_ctx, action, 400, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        _audit_failure(request, actor_ctx, action, 409, str(exc))
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/plugins/execute")
def plugins_execute(req: PluginExecuteRequest, request: Request):
    _assert_feature_enabled("ENABLE_PLUGINS", "Plugins")
    action = "plugins.execute"
    actor_ctx = _authorize_action(request, action)
    plugin_name = _extract_plugin_name(req)
    if not plugin_name:
        _audit_failure(request, actor_ctx, action, 400, "plugin_name is required")
        raise HTTPException(status_code=400, detail="plugin_name is required")

    try:
        payload = execute_plugin_contract(plugin_name, req.payload)
        _audit_success(request, actor_ctx, action, extra_data={"plugin_name": plugin_name})
        return payload
    except LookupError as exc:
        _audit_failure(request, actor_ctx, action, 404, str(exc))
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        _audit_failure(request, actor_ctx, action, 400, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        _audit_failure(request, actor_ctx, action, 409, str(exc))
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/simulation/city-model")
def simulation_city_model(project_id: str, request: Request):
    _assert_feature_enabled("ENABLE_SIMULATION", "Simulation")
    action = "simulation.run"
    actor_ctx = _authorize_action(request, action)
    try:
        payload = city_model_contract(project_id)
        increment_simulation_runs()
        _audit_success(request, actor_ctx, action, extra_data={"project_id": project_id})
        return payload
    except ValueError as exc:
        _audit_failure(request, actor_ctx, action, 400, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        _audit_failure(request, actor_ctx, action, 500, str(exc))
        raise HTTPException(status_code=500, detail=f"Failed to generate city model: {str(exc)}") from exc


@app.post("/simulation/urban-metrics")
def simulation_urban_metrics(req: UrbanMetricsRequest, request: Request):
    _assert_feature_enabled("ENABLE_SIMULATION", "Simulation")
    action = "simulation.run"
    actor_ctx = _authorize_action(request, action)
    try:
        payload = urban_metrics_contract(req.model_dump())
        increment_simulation_runs()
        _audit_success(request, actor_ctx, action, extra_data={"project_id": req.project_id})
        return payload
    except ValueError as exc:
        _audit_failure(request, actor_ctx, action, 400, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        _audit_failure(request, actor_ctx, action, 500, str(exc))
        raise HTTPException(status_code=500, detail=f"Failed to compute urban metrics: {str(exc)}") from exc


@app.post("/simulation/energy-district")
def simulation_energy_district(req: EnergyDistrictRequest, request: Request):
    _assert_feature_enabled("ENABLE_SIMULATION", "Simulation")
    action = "simulation.run"
    actor_ctx = _authorize_action(request, action)
    try:
        payload = energy_district_contract(req.model_dump())
        increment_simulation_runs()
        _audit_success(request, actor_ctx, action, extra_data={"project_id": req.project_id})
        return payload
    except ValueError as exc:
        _audit_failure(request, actor_ctx, action, 400, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        _audit_failure(request, actor_ctx, action, 500, str(exc))
        raise HTTPException(status_code=500, detail=f"Failed to compute energy district: {str(exc)}") from exc


# ============================================================
# Generic engine proxy (debug / power-user)
# ============================================================
@app.api_route("/engine/{engine_name}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def engine_proxy(engine_name: str, path: str, request: Request):
    engine = get_engine_by_name(engine_name)
    return await proxy_request(engine, request, path)


# ============================================================
# Projects API (Federated Model Core)
# ============================================================

from apps.core.project_model import create_project, get_project, list_projects, update_project
from apps.core.revisions import create_revision, get_latest_revision, list_revisions
from apps.core.federation import (
    build_federation_surface,
    export_central_model_to_ifc,
    load_discipline_data,
    publish_discipline_delta,
)
from apps.core.contracts import (
    Project, Revision, DisciplineLoadRequest, DisciplineLoadResponse,
    DisciplinePublishRequest, DisciplinePublishResponse, FederationSurfaceResponse,
    IFCExportRequest, IFCExportResponse
)


class CreateProjectRequest(BaseModel):
    project_id: Optional[str] = Field(None, description="Unique project identifier")
    id: Optional[str] = Field(None, description="Legacy alias for project identifier")
    name: str = Field(..., description="Human-readable project name")
    description: Optional[str] = Field("", description="Optional project description")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Optional project metadata")


def _normalize_project_id(req: CreateProjectRequest) -> str:
    candidate = (req.project_id or req.id or "").strip()
    return candidate or f"prj_{uuid.uuid4().hex[:12]}"


class CreateRevisionRequest(BaseModel):
    description: Optional[str] = Field(None, description="Revision description")
    created_by: Optional[str] = Field(None, description="Creator identifier")


# Explicit rebuild avoids edge cases when the module is loaded dynamically in tests.
for _model in (CreateProjectRequest, CreateRevisionRequest):
    _model.model_rebuild()


@app.post("/projects", response_model=Project)
async def projects_create(req: CreateProjectRequest):
    """Create a new project."""
    try:
        project = create_project(
            _normalize_project_id(req),
            req.name,
            req.description,
            req.metadata,
        )
        return project
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/projects", response_model=List[Project])
async def projects_list():
    """List all projects."""
    return list_projects()


@app.get("/projects/{project_id}", response_model=Project)
async def projects_get(project_id: str):
    """Get project by ID."""
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    return project


@app.get("/projects/{project_id}/latest")
async def projects_get_latest(project_id: str):
    """Get latest revision info for project."""
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    latest_revision = get_latest_revision(project_id)
    if not latest_revision:
        raise HTTPException(status_code=404, detail=f"No revisions found for project {project_id}")

    return {
        "project": project,
        "latest_revision": latest_revision,
        "revision_id": latest_revision.revision_id
    }


@app.post("/projects/{project_id}/revisions/create", response_model=Revision)
async def projects_create_revision(project_id: str, req: CreateRevisionRequest):
    """Create a new revision for a project."""
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    try:
        revision = create_revision(project_id, req.description, req.created_by)

        # Update project's active revision
        project.active_revision = revision.revision_id
        update_project(project)

        return revision
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create revision: {str(e)}")


@app.get("/projects/{project_id}/revisions", response_model=List[Revision])
async def projects_list_revisions(project_id: str):
    """List all revisions for a project."""
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    return list_revisions(project_id)


@app.get("/projects/{project_id}/federation", response_model=FederationSurfaceResponse)
async def projects_get_federation(project_id: str, revision_id: Optional[str] = None):
    """Get unified federation payload for the latest or requested revision."""
    project = get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    try:
        return build_federation_surface(project_id, revision_id=revision_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to build federation surface: {str(e)}")


@app.post("/projects/{project_id}/load", response_model=DisciplineLoadResponse)
async def projects_load_discipline(project_id: str, req: DisciplineLoadRequest):
    """Load discipline-specific data from central model."""
    try:
        req.project_id = project_id  # Ensure project_id matches path
        return load_discipline_data(req)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load discipline data: {str(e)}")


@app.post("/projects/{project_id}/publish", response_model=DisciplinePublishResponse)
async def projects_publish_discipline(project_id: str, req: DisciplinePublishRequest):
    """Publish discipline delta to central model."""
    try:
        req.project_id = project_id  # Ensure project_id matches path
        return publish_discipline_delta(req)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to publish discipline delta: {str(e)}")


@app.post("/projects/{project_id}/export-ifc", response_model=IFCExportResponse)
async def projects_export_ifc(project_id: str, req: IFCExportRequest):
    """Export central model to IFC format."""
    try:
        req.project_id = project_id  # Ensure project_id matches path
        return export_central_model_to_ifc(req)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to export IFC: {str(e)}")


# ============================================================
# Module-friendly proxy (start with Vesta)
#   /vesta/...  -> engine(module="vesta").base_url + /vesta/...
#
# This stays after orchestrator-owned routes so /projects/*, /jobs/* etc.
# remain reachable before the generic module proxy kicks in.
# ============================================================
@app.api_route("/{module}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def module_proxy(module: str, path: str, request: Request):
    m = (module or "").lower()
    normalized_path = str(path or "").strip("/")

    if m == "templates":
        if normalized_path == "examples":
            from apps.core.core_app import list_example_templates

            return list_example_templates()
        if normalized_path.startswith("examples/"):
            from apps.core.core_app import get_example_template

            template_id = normalized_path.split("/", 1)[1].strip()
            return get_example_template(template_id)
        raise HTTPException(status_code=404, detail="Template path not found")

    if m == "core":
        if normalized_path.startswith("propagation/"):
            from apps.core.core_app import core_propagation_get

            project_id = normalized_path.split("/", 1)[1].strip()
            revision_id = request.query_params.get("revision_id")
            return core_propagation_get(project_id, revision_id)
        raise HTTPException(status_code=404, detail="Not a core proxy path")

    if m == "tools":
        if normalized_path == "mercurio/status":
            engine = get_engine_by_name("mercurio")
            target = engine.base_url.rstrip("/") + "/tools/mercurio/status"
            async with _make_client() as client:
                try:
                    r = await client.get(
                        target,
                        timeout=HTTP_TIMEOUT_S,
                        headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE},
                    )
                except httpx.RequestError as e:
                    raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
            return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)

        if normalized_path == "mercurio/convert" and request.method.upper() == "POST":
            engine = get_engine_by_name("mercurio")
            payload = await request.json()
            target = engine.base_url.rstrip("/") + "/tools/mercurio/convert"
            async with _make_client() as client:
                try:
                    r = await client.post(
                        target,
                        json=payload,
                        timeout=HTTP_LONG_TIMEOUT_S,
                        headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE},
                    )
                except httpx.RequestError as e:
                    raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
            return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)

        if normalized_path == "blender/run" and request.method.upper() == "POST":
            engine = get_engine_by_name("mercurio")
            payload = await request.json()
            target = engine.base_url.rstrip("/") + "/tools/blender/run"
            async with _make_client() as client:
                try:
                    r = await client.post(
                        target,
                        json=payload,
                        timeout=int(payload.get("timeout_s", 600)),
                        headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE},
                    )
                except httpx.RequestError as e:
                    raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
            return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)

    if m in {
        "health", "openapi.json", "docs", "redoc", "registry", "engines", "capabilities",
        "engine", "projects", "jobs", "events", "coordination", "tools", "plugins", "simulation", "system",
    }:
        raise HTTPException(status_code=404, detail="Not a module proxy path")

    if m not in MODULE_PROXY_ALLOWLIST:
        raise HTTPException(status_code=404, detail=f"Module proxy disabled for '{module}'")

    engine = get_engine_by_module(m)
    full_path = f"/{m}/{path}".lstrip("/")
    return await proxy_request(engine, request, full_path)
class SubmitJobReq(BaseModel):
    engine: Optional[str] = Field(default=None, description="Engine name. If omitted, defaults to 'vesta'.")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Job payload forwarded to engine.")


@app.post("/jobs/submit")
async def jobs_submit(req: SubmitJobReq = Body(...)):
    engine_name = (req.engine or "vesta").lower()
    engine = get_engine_by_name(engine_name)
    # Convention: engines expose /jobs/submit
    fake_req = _request_from_json({"payload": req.payload}, request_headers={})
    # Instead of recreating Request, call httpx directly:
    target = engine.base_url.rstrip("/") + "/jobs/submit"
    async with _make_client() as client:
        try:
            r = await client.post(target, json=req.payload, timeout=HTTP_LONG_TIMEOUT_S, headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE})
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
    return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)


@app.get("/jobs/{job_id}")
async def jobs_get(job_id: str, engine: str = "vesta"):
    engine = get_engine_by_name(engine)
    target = engine.base_url.rstrip("/") + f"/jobs/{job_id}"
    async with _make_client() as client:
        try:
            r = await client.get(target, timeout=HTTP_TIMEOUT_S, headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE})
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
    return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)


@app.post("/jobs/{job_id}/cancel")
async def jobs_cancel(job_id: str, engine: str = "vesta"):
    engine = get_engine_by_name(engine)
    target = engine.base_url.rstrip("/") + f"/jobs/{job_id}/cancel"
    async with _make_client() as client:
        try:
            r = await client.post(target, timeout=HTTP_TIMEOUT_S, headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE})
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
    return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)


# ============================================================
# Tool endpoints (optional): keep them here because they are shared infra.
# If you already have these implemented elsewhere, you can delete safely.
# ============================================================
class BlenderRunReq(BaseModel):
    args: List[str] = Field(default_factory=list)
    script: Optional[str] = None
    timeout_s: int = 600


@app.post("/tools/blender/run")
async def tools_blender_run(req: BlenderRunReq):
    """
    Placeholder endpoint for invoking Blender headless via an engine dedicated to tools.
    In local dev you may point 'mercurio' engine to host Blender/IfcOpenShell utilities.
    """
    # For now, route to 'mercurio' if present; else fail clearly.
    try:
        engine = get_engine_by_name("mercurio")
    except HTTPException:
        raise HTTPException(status_code=501, detail="No engine configured for Blender tools (expected engine 'mercurio').")

    target = engine.base_url.rstrip("/") + "/tools/blender/run"
    async with _make_client() as client:
        try:
            r = await client.post(target, json=req.model_dump(), timeout=req.timeout_s, headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE})
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
    return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)


class MercurioConvertReq(BaseModel):
    src_path: str
    dst_path: str
    fmt: str = "glb"
    options: Dict[str, Any] = Field(default_factory=dict)


@app.post("/tools/mercurio/convert")
async def tools_mercurio_convert(req: MercurioConvertReq):
    engine = get_engine_by_name("mercurio")
    target = engine.base_url.rstrip("/") + "/tools/mercurio/convert"
    async with _make_client() as client:
        try:
            r = await client.post(target, json=req.model_dump(), timeout=HTTP_LONG_TIMEOUT_S, headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE})
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
    return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)


@app.get("/tools/mercurio/status")
async def tools_mercurio_status():
    engine = get_engine_by_name("mercurio")
    target = engine.base_url.rstrip("/") + "/tools/mercurio/status"
    async with _make_client() as client:
        try:
            r = await client.get(target, timeout=HTTP_TIMEOUT_S, headers={AURION_GATEWAY_HEADER_NAME: AURION_GATEWAY_HEADER_VALUE})
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Engine '{engine.name}' unreachable: {e}") from e
    return JSONResponse(content=_safe_json_response(r), status_code=r.status_code)


# ============================================================
# Internal helpers
# ============================================================
def _safe_json_response(r: httpx.Response) -> Any:
    ct = (r.headers.get("content-type") or "").lower()
    if "application/json" in ct:
        try:
            return r.json()
        except Exception:
            return {"_raw": r.text, "_status": r.status_code}
    return {"_raw": r.text, "_status": r.status_code}


# This is intentionally unused in the current implementation, but kept for future:
def _request_from_json(payload: Any, request_headers: Dict[str, str]) -> Any:
    return payload

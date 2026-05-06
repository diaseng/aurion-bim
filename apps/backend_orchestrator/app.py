from __future__ import annotations
from fastapi import Body, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from .proxy_vesta import router as vesta_proxy_router
from .proxy_vesta import router as vesta_proxy
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import uuid
from datetime import datetime, timezone

from fastapi.responses import JSONResponse
import os
import requests
import time
from .proxy_utils import upstream_error_response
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

app = FastAPI(title="Aurion BIM - Backend Orchestrator", version="0.1")
APP_STARTED_AT = time.time()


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


def _append_local_cors_headers(response: Response, origin: Optional[str]) -> None:
    if not origin:
        return
    if "*" not in LOCAL_CORS_ORIGINS and origin not in LOCAL_CORS_ORIGINS:
        return
    response.headers["Access-Control-Allow-Origin"] = "*" if "*" in LOCAL_CORS_ORIGINS else origin
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE"
    response.headers["Access-Control-Allow-Headers"] = "*"

app.add_middleware(
    CORSMiddleware,
    allow_origins=LOCAL_CORS_ORIGINS,
    allow_credentials="*" not in LOCAL_CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(vesta_proxy_router)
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

REGISTRY = {}

# Data models
class Project(BaseModel):
    project_id: str
    id: str
    name: str
    description: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    location: Optional[str] = None
    area_m2: Optional[float] = None
    created_at: str
    updated_at: str
    status: str = "created"
    active_revision: Optional[str] = None
    disciplines: List[str] = Field(default_factory=list)


class ProjectCreateRequest(BaseModel):
    name: str
    description: Optional[str] = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    project_id: Optional[str] = None
    id: Optional[str] = None
    location: Optional[str] = None
    area_m2: Optional[float] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    status: Optional[str] = None

class LegalAcceptance(BaseModel):
    user_id: str
    terms_version: str
    accepted_at: str
    ip_address: Optional[str] = None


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

# In-memory storage (in production, use database)
projects_db = {}
legal_acceptances_db = {}
module_authoring_db = {
    "lares_furniture": [],
    "lares_ergonomics": [],
    "naiade_pools": [],
    "naiade_spas": [],
    "naiade_water_features": [],
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _module_items(bucket_key: str) -> List[Dict[str, Any]]:
    return [dict(item) for item in module_authoring_db.get(bucket_key, [])]


def _create_module_item(prefix: str, bucket_key: str, payload: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    bucket = module_authoring_db.setdefault(bucket_key, [])
    now = utc_now_iso()
    raw = dict(payload or {})
    item_id = str(raw.get("id") or f"{prefix}-{uuid.uuid4().hex[:8]}").strip()
    item = {
        **raw,
        "id": item_id,
        "level_id": str(raw.get("level_id") or raw.get("base_level_id") or "level_0"),
        "created_at": str(raw.get("created_at") or now),
        "updated_at": now,
    }
    bucket.append(item)
    return dict(item)


def _delete_module_item(bucket_key: str, item_id: str) -> Dict[str, Any]:
    bucket = module_authoring_db.setdefault(bucket_key, [])
    before = len(bucket)
    module_authoring_db[bucket_key] = [item for item in bucket if str(item.get("id")) != str(item_id)]
    return {"ok": True, "deleted": before != len(module_authoring_db[bucket_key])}


@app.get("/lares/furniture")
def list_lares_furniture():
    furniture = _module_items("lares_furniture")
    return {"furniture": furniture, "items": furniture, "count": len(furniture)}


@app.post("/lares/furniture")
def create_lares_furniture(payload: Optional[Dict[str, Any]] = Body(default=None)):
    item = _create_module_item("FURNITURE", "lares_furniture", payload)
    return {"item": item}


@app.delete("/lares/furniture/{item_id}")
def delete_lares_furniture(item_id: str):
    return _delete_module_item("lares_furniture", item_id)


@app.get("/lares/ergonomics")
def list_lares_ergonomics():
    analyses = _module_items("lares_ergonomics")
    return {"analyses": analyses, "items": analyses, "count": len(analyses)}


@app.post("/lares/ergonomics")
def create_lares_ergonomics(payload: Optional[Dict[str, Any]] = Body(default=None)):
    item = _create_module_item("LAY", "lares_ergonomics", payload)
    return {"item": item, "analysis": item}


@app.delete("/lares/ergonomics/{item_id}")
def delete_lares_ergonomics(item_id: str):
    return _delete_module_item("lares_ergonomics", item_id)


@app.get("/naiade/pools")
def list_naiade_pools():
    items = _module_items("naiade_pools")
    return {"items": items, "count": len(items)}


@app.post("/naiade/pools")
def create_naiade_pool(payload: Optional[Dict[str, Any]] = Body(default=None)):
    return {"item": _create_module_item("POOL", "naiade_pools", payload)}


@app.delete("/naiade/pools/{item_id}")
def delete_naiade_pool(item_id: str):
    return _delete_module_item("naiade_pools", item_id)


@app.get("/naiade/spas")
def list_naiade_spas():
    items = _module_items("naiade_spas")
    return {"items": items, "count": len(items)}


@app.post("/naiade/spas")
def create_naiade_spa(payload: Optional[Dict[str, Any]] = Body(default=None)):
    return {"item": _create_module_item("SPA", "naiade_spas", payload)}


@app.delete("/naiade/spas/{item_id}")
def delete_naiade_spa(item_id: str):
    return _delete_module_item("naiade_spas", item_id)


@app.get("/naiade/water-features")
def list_naiade_water_features():
    items = _module_items("naiade_water_features")
    return {"items": items, "count": len(items)}


@app.post("/naiade/water-features")
def create_naiade_water_feature(payload: Optional[Dict[str, Any]] = Body(default=None)):
    return {"item": _create_module_item("WF", "naiade_water_features", payload)}


@app.delete("/naiade/water-features/{item_id}")
def delete_naiade_water_feature(item_id: str):
    return _delete_module_item("naiade_water_features", item_id)


@app.get("/naiade/water/summary")
def get_naiade_water_summary():
    return {
        "counts": {
            "pools": len(module_authoring_db["naiade_pools"]),
            "spas": len(module_authoring_db["naiade_spas"]),
            "water_features": len(module_authoring_db["naiade_water_features"]),
        },
        "status": "ready",
    }


def _core_project_to_backend_payload(project: Any) -> Dict[str, Any]:
    raw = project.model_dump() if hasattr(project, "model_dump") else dict(project or {})
    project_id = str(raw.get("project_id") or raw.get("id") or "").strip()
    created_at = str(raw.get("created_at") or utc_now_iso())
    updated_at = str(raw.get("updated_at") or created_at)
    return {
        "project_id": project_id,
        "id": project_id,
        "name": str(raw.get("name") or "Novo Projeto"),
        "description": raw.get("description") or "",
        "metadata": raw.get("metadata") if isinstance(raw.get("metadata"), dict) else {},
        "location": raw.get("location"),
        "area_m2": raw.get("area_m2"),
        "created_at": created_at,
        "updated_at": updated_at,
        "status": str(raw.get("status") or "created"),
        "active_revision": str(raw.get("active_revision") or "").strip() or None,
        "disciplines": [str(item) for item in (raw.get("disciplines") or []) if str(item).strip()],
    }


def _sync_project_cache(project_id: str) -> Optional[Dict[str, Any]]:
    from apps.core.project_model import get_project as core_get_project

    project = core_get_project(project_id)
    if not project:
        return None

    payload = _core_project_to_backend_payload(project)
    projects_db[project_id] = payload
    return payload


def _uptime_seconds() -> int:
    return int(max(0.0, time.time() - APP_STARTED_AT))


def _extract_plugin_name(raw: Any) -> str:
    return (
        (getattr(raw, "plugin_name", None) or "")
        or (getattr(raw, "name", None) or "")
        or (getattr(raw, "plugin", None) or "")
    ).strip()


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


@app.middleware("http")
async def runtime_metrics_middleware(request: Request, call_next):
    security_response = await apply_http_request_security(request)
    increment_request()
    if security_response is not None:
        increment_error()
        append_http_security_headers(security_response)
        _append_local_cors_headers(security_response, request.headers.get("origin"))
        return security_response
    response = await call_next(request)
    if response.status_code >= 400:
        increment_error()
    append_http_security_headers(response)
    _append_local_cors_headers(response, request.headers.get("origin"))
    return response

@app.get("/health")
def health():
    return {"status":"ok","service":"backend_orchestrator"}


@app.get("/system/health")
def system_health():
    runtime_cfg = get_runtime_config()
    flags = get_feature_flags()

    plugins = list_plugins_contract()
    set_active_plugins(len(plugins))

    engines_payload = registry().get("engines", {})
    return {
        "status": "ok",
        "service": "backend_orchestrator",
        "ts": utc_now_iso(),
        "uptime": _uptime_seconds(),
        "engines": {
            "total": len(engines_payload),
            "configured": sorted(list(engines_payload.keys())),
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
def system_ready():
    payload = _readiness_snapshot()
    payload["ts"] = utc_now_iso()
    payload["service"] = "backend_orchestrator"
    return payload


@app.get("/system/metrics/basic")
def system_metrics_basic():
    plugins = list_plugins_contract()
    set_active_plugins(len(plugins))
    payload = get_runtime_metrics()
    payload["ts"] = utc_now_iso()
    return payload


@app.get("/system/metrics/history")
def system_metrics_history(limit: int = 100):
    if limit < 1 or limit > 1000:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 1000")
    return {"samples": get_runtime_metrics_history(limit=limit), "ts": utc_now_iso()}


@app.get("/system/integrity")
def system_integrity():
    payload = check_operational_integrity()
    payload["ts"] = utc_now_iso()
    payload["service"] = "backend_orchestrator"
    return payload

@app.get("/capabilities")
def capabilities():
    return {
        "service":"backend_orchestrator",
        "routes":[
            "/health",
            "/system/health",
            "/system/ready",
            "/system/metrics/basic",
            "/system/metrics/history",
            "/system/integrity",
            "/capabilities",
            "/registry",
            "/registry/health",
            "/api/health/engines",
            "/projects",
            "/projects/{project_id}",
            "/projects/{project_id}/latest",
            "/projects/{project_id}/revisions",
            "/projects/{project_id}/revisions/create",
            "/projects/{project_id}/export-ifc",
            "/projects/{project_id}/collaboration",
            "/projects/{project_id}/collaboration/session",
            "/projects/{project_id}/collaboration/session/{user_id}",
            "/projects/{project_id}/collaboration/locks",
            "/projects/{project_id}/collaboration/locks/{element_id}",
            "/tools/mercurio/convert",
            "/tools/mercurio/status",
            "/system/modules",
            "/system/modules/{module_id}/compliance",
            "/ifc/federation/{project_id}",
            "/ifc/federation/merge",
            "/ifc/federation/clash-detection",
            "/legal/commercial",
            "/legal/privacy",
            "/legal/product-spec",
            "/legal/terms",
            "/legal/accept",
            "/plugins/list",
            "/plugins/install",
            "/plugins/execute",
            "/simulation/city-model",
            "/simulation/urban-metrics",
            "/simulation/energy-district",
            "/licensing/status",
            "/licensing/trial/start",
            "/licensing/session/start",
            "/licensing/session/validate",
            "/licensing/plan/update",
            "/licensing/check",
            "/templates/examples",
            "/templates/examples/{template_id}",
            "/billing/checkout/session",
            "/billing/subscriptions/create",
            "/billing/subscriptions/current",
            "/billing/webhooks/asaas",
            "/webhooks/asaas",
        ]
    }

@app.get("/registry")
def registry():
    reg = dict(REGISTRY)
    for k, v in os.environ.items():
        if k.startswith("AURION_ENGINE_") and v.strip():
            name = k.replace("AURION_ENGINE_", "").lower()
            reg[name] = {"url": v.strip()}
    return {"engines": reg}

@app.get("/api/health/engines")
def engines_health():
    reg = registry()["engines"]
    out = {}
    for name, meta in reg.items():
        url = meta["url"].rstrip("/")
        try:
            r = requests.get(url + "/health", timeout=5)
            out[name] = {"ok": r.ok, "status": r.status_code, "json": r.json() if r.ok else None}
        except Exception as e:
            out[name] = {"ok": False, "error": str(e)}
    return JSONResponse(out)


@app.get("/registry/health")
def registry_health():
    """Compatibility alias for orchestrator variants."""
    return engines_health()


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

# Project endpoints
@app.post("/projects")
def create_project(project: ProjectCreateRequest):
    from apps.core.project_model import create_project as core_create_project

    canonical_project_id = (project.project_id or project.id or "").strip() or f"prj_{uuid.uuid4().hex[:12]}"
    if canonical_project_id in projects_db:
        raise HTTPException(status_code=400, detail="Project already exists")

    created_at = project.created_at or utc_now_iso()
    updated_at = project.updated_at or created_at
    normalized = Project(
        project_id=canonical_project_id,
        id=canonical_project_id,
        name=project.name,
        description=project.description,
        metadata=project.metadata,
        location=project.location,
        area_m2=project.area_m2,
        created_at=created_at,
        updated_at=updated_at,
        status=project.status or "created",
    )
    projects_db[canonical_project_id] = normalized.model_dump()

    try:
        core_create_project(
            canonical_project_id,
            project.name,
            project.description,
            project.metadata,
        )
    except ValueError:
        # SAFE MODE: if the canonical project already exists in the core storage,
        # keep the backend entrypoint aligned without breaking the Product Hub flow.
        synced = _sync_project_cache(canonical_project_id)
        if synced is not None:
            projects_db[canonical_project_id] = synced

    return {
        "message": "Project created",
        "project": normalized.model_dump(),
        "project_id": normalized.project_id,
        "name": normalized.name,
        "created_at": normalized.created_at,
        "status": normalized.status,
    }

@app.get("/projects")
def list_projects():
    from apps.core.project_model import list_projects as core_list_projects

    merged = dict(projects_db)
    for project in core_list_projects():
        payload = _core_project_to_backend_payload(project)
        merged[payload["project_id"]] = payload
    return {"projects": list(merged.values())}

@app.get("/projects/{project_id}")
def get_project(project_id: str):
    if project_id in projects_db:
        return projects_db[project_id]
    synced = _sync_project_cache(project_id)
    if synced is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return synced


@app.get("/projects/{project_id}/latest")
def get_project_latest(project_id: str):
    from apps.core.project_model import get_project as core_get_project
    from apps.core.revisions import get_latest_revision

    project = core_get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    latest_revision = get_latest_revision(project_id)
    if not latest_revision:
        raise HTTPException(status_code=404, detail=f"No revisions found for project {project_id}")

    return {
        "project": _sync_project_cache(project_id) or _core_project_to_backend_payload(project),
        "latest_revision": latest_revision,
        "revision_id": latest_revision.revision_id,
    }


@app.get("/projects/{project_id}/revisions")
def get_project_revisions(project_id: str):
    from apps.core.project_model import get_project as core_get_project
    from apps.core.revisions import list_revisions

    if not core_get_project(project_id):
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")
    return list_revisions(project_id)


@app.post("/projects/{project_id}/revisions/create")
def create_project_revision(project_id: str, payload: Optional[Dict[str, Any]] = None):
    from apps.core.project_model import get_project as core_get_project
    from apps.core.revisions import create_revision

    if not core_get_project(project_id):
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    request_payload = dict(payload or {})
    try:
        revision = create_revision(
            project_id,
            request_payload.get("description"),
            request_payload.get("created_by"),
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to create revision: {str(exc)}") from exc

    _sync_project_cache(project_id)
    return revision


@app.get("/projects/{project_id}/federation")
def get_project_federation(project_id: str, revision_id: Optional[str] = None):
    from apps.core.federation import build_federation_surface
    from apps.core.project_model import get_project as core_get_project

    if not core_get_project(project_id):
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    try:
        return build_federation_surface(project_id, revision_id=revision_id)
    except ValueError:
        return {
            "project_id": project_id,
            "revision_id": revision_id,
            "disciplines": [],
            "merged_elements": 0,
            "central_model": {
                "disciplines": [],
                "elements": [],
                "metadata": {
                    "status": "empty",
                    "reason": "no_published_revision",
                },
            },
            "discipline_states": [],
            "layers": [],
            "linked_models": [],
            "shared_coordinates": {
                "status": "pending",
            },
            "clash_detection": {
                "revision_id": revision_id,
                "run_available": False,
                "compared_pairs": [],
                "total_clashes": 0,
                "open_clashes": 0,
                "resolved_clashes": 0,
                "warnings": ["no published revision available"],
            },
            "compliance_by_module": {},
        }


@app.post("/projects/{project_id}/export-ifc")
def export_project_ifc(project_id: str, payload: Optional[Dict[str, Any]] = None):
    from apps.core.contracts import IFCExportRequest
    from apps.core.federation import export_central_model_to_ifc
    from apps.core.project_model import get_project as core_get_project

    if not core_get_project(project_id):
        raise HTTPException(status_code=404, detail=f"Project {project_id} not found")

    request_payload = dict(payload or {})
    request_payload["project_id"] = project_id

    try:
        request = IFCExportRequest(**request_payload)
        return export_central_model_to_ifc(request)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to export IFC: {str(exc)}") from exc


def _resolve_engine_url(engine_name: str, default_url: str) -> str:
    engine_payload = registry().get("engines", {}).get(engine_name, {})
    return str(engine_payload.get("url") or default_url).rstrip("/")


def _proxy_engine_json(method: str, target_url: str, payload: Optional[Dict[str, Any]] = None):
    try:
        response = requests.request(method, target_url, json=payload, timeout=60)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Engine unreachable: {str(exc)}") from exc

    try:
        data = response.json()
    except ValueError:
        data = {"raw": response.text}

    return JSONResponse(content=data, status_code=response.status_code)


@app.post("/tools/mercurio/convert")
def tools_mercurio_convert(payload: Dict[str, Any]):
    target = _resolve_engine_url("mercurio", "http://127.0.0.1:7040") + "/tools/mercurio/convert"
    return _proxy_engine_json("POST", target, payload)


@app.get("/tools/mercurio/status")
def tools_mercurio_status():
    target = _resolve_engine_url("mercurio", "http://127.0.0.1:7040") + "/tools/mercurio/status"
    return _proxy_engine_json("GET", target)


@app.get("/core/propagation/{project_id}")
def get_core_propagation(project_id: str, revision_id: Optional[str] = None):
    from apps.core.core_app import core_propagation_get

    return core_propagation_get(project_id, revision_id)

@app.put("/projects/{project_id}")
def update_project(project_id: str, updates: Dict[str, Any]):
    if project_id not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    project = projects_db[project_id]
    project.update(updates)
    project["updated_at"] = datetime.now().isoformat()
    return {"message": "Project updated", "project": project}

@app.delete("/projects/{project_id}")
def delete_project(project_id: str):
    if project_id not in projects_db:
        raise HTTPException(status_code=404, detail="Project not found")
    del projects_db[project_id]
    return {"message": "Project deleted"}

# Legal endpoints
@app.get("/legal/commercial")
def get_commercial_terms():
    return {
        "version": "1.0",
        "title": "Commercial Terms",
        "content": "These are the commercial terms for Aurion BIM SaaS...",
        "last_updated": "2026-03-09"
    }

@app.get("/legal/privacy")
def get_privacy_policy():
    return {
        "version": "1.0",
        "title": "Privacy Policy",
        "content": "This privacy policy explains how Aurion BIM collects and uses your data...",
        "last_updated": "2026-03-09"
    }

@app.get("/legal/product-spec")
def get_product_specifications():
    return {
        "version": "1.0",
        "title": "Product Specifications",
        "content": "Aurion BIM provides comprehensive BIM modeling and simulation capabilities...",
        "last_updated": "2026-03-09"
    }

@app.get("/legal/terms")
def get_terms_of_service():
    return {
        "version": "1.0",
        "title": "Terms of Service",
        "content": "By using Aurion BIM, you agree to these terms...",
        "last_updated": "2026-03-09"
    }

@app.post("/legal/accept")
def accept_legal_terms(acceptance: LegalAcceptance):
    key = f"{acceptance.user_id}_{acceptance.terms_version}"
    legal_acceptances_db[key] = acceptance.model_dump()
    return {"message": "Legal terms accepted", "acceptance": acceptance}


@app.get("/templates/examples")
def list_templates_examples():
    from apps.core.core_app import list_example_templates

    return list_example_templates()


@app.get("/templates/examples/{template_id}")
def get_templates_example(template_id: str):
    from apps.core.core_app import get_example_template

    return get_example_template(template_id)

app.include_router(vesta_proxy)

MODULE_PROXY_ALLOWLIST = set(
    item.strip().lower()
    for item in os.getenv("AURION_MODULE_PROXY_ALLOWLIST", "vesta,mercurio,saturno").split(",")
    if item.strip()
)


def _module_proxy_target(module: str) -> str | None:
    normalized = str(module or "").strip().lower()
    if not normalized or normalized not in MODULE_PROXY_ALLOWLIST:
        return None
    env_key = f"AURION_ENGINE_{normalized.upper()}"
    target = os.getenv(env_key, "").strip()
    if target:
        return target.rstrip("/")
    reg = registry().get("engines", {})
    meta = reg.get(normalized) if isinstance(reg, dict) else None
    url = meta.get("url") if isinstance(meta, dict) else None
    if url:
        return str(url).rstrip("/")
    default_targets = {
        "vesta": "http://127.0.0.1:7010",
        "mercurio": "http://127.0.0.1:7040",
        "saturno": "http://127.0.0.1:8001",
    }
    target = default_targets.get(normalized)
    return target.rstrip("/") if target else None


@app.api_route("/{module}/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy_module_contracts(module: str, path: str, req: Request) -> Response:
    normalized = str(module or "").strip().lower()
    if normalized in {
        "health",
        "system",
        "registry",
        "capabilities",
        "projects",
        "legal",
        "plugins",
        "simulation",
        "licensing",
        "billing",
        "admin",
        "abnt",
        "docs",
        "catalog",
        "templates",
        "ifc",
        "knowledge",
        "coordination",
        "collaboration",
        "review",
        "analysis",
        "elements",
        "engine",
        "events",
        "jobs",
    }:
        raise HTTPException(status_code=404, detail="Not a module proxy path")

    target_base = _module_proxy_target(normalized)
    if not target_base:
        raise HTTPException(status_code=404, detail=f"Module proxy disabled for '{module}'")

    url = f"{target_base}/{normalized}/{path}".rstrip("/")
    data = await req.body()
    headers: Dict[str, str] = {}
    if req.headers.get("X-Token"):
        headers["X-Token"] = req.headers["X-Token"]

    try:
        response = requests.request(
            req.method.upper(),
            url,
            headers=headers,
            params=dict(req.query_params),
            data=data,
            timeout=60,
        )
    except requests.RequestException as error:
        return upstream_error_response(normalized, url, error)
    return Response(
        content=response.content,
        status_code=response.status_code,
        media_type=response.headers.get("content-type", "application/json"),
    )

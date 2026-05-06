"""
Aurion BIM — Orchestrator (Stage5 Turbo)
- FastAPI gateway/orchestrator
- Modules/Engines independent + integrated
- Registry + Capabilities + Jobs + Events + Project Central State
- Optional tool adapters: IfcConvert/IfcOpenShell + Blender headless (Bonsai/BlenderBIM)

Run:
  set AURION_ENGINES_JSON=...
  uvicorn orchestrator_app:app --host 0.0.0.0 --port 7005
"""

from __future__ import annotations

import os
import json
import time
import uuid
import shutil
import asyncio
import hashlib
import logging
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Literal, Callable

import httpx
from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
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

# -----------------------------------------------------------------------------
# Logging
# -----------------------------------------------------------------------------
LOG_LEVEL = os.getenv("AURION_LOG_LEVEL", "INFO").upper()
logging.basicConfig(level=LOG_LEVEL, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger("aurion-orchestrator")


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

# -----------------------------------------------------------------------------
# Paths & Storage
# -----------------------------------------------------------------------------
ROOT_DIR = Path(os.getenv("AURION_ROOT_DIR", Path.cwd())).resolve()
DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(ROOT_DIR / "aurion_data"))).resolve()
PROJECTS_DIR = DATA_DIR / "projects"
JOBS_DIR = DATA_DIR / "jobs"
EVENTS_DIR = DATA_DIR / "events"
ARTIFACTS_DIR = DATA_DIR / "artifacts"

for d in (DATA_DIR, PROJECTS_DIR, JOBS_DIR, EVENTS_DIR, ARTIFACTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

# -----------------------------------------------------------------------------
# Security / Gateway header to engines (simple shared secret / header)
# -----------------------------------------------------------------------------
GATEWAY_HEADER_NAME = os.getenv("AURION_GATEWAY_HEADER_NAME", "X-Aurion-Gateway")
GATEWAY_HEADER_VALUE = os.getenv("AURION_GATEWAY_HEADER_VALUE", "aurion-local-dev")

# -----------------------------------------------------------------------------
# HTTP Client defaults
# -----------------------------------------------------------------------------
DEFAULT_TIMEOUT_S = float(os.getenv("AURION_HTTP_TIMEOUT_S", "45"))
DEFAULT_RETRIES = int(os.getenv("AURION_HTTP_RETRIES", "2"))
APP_STARTED_AT = time.time()

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

def stable_hash(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def _uptime_seconds() -> int:
    return int(max(0.0, time.time() - APP_STARTED_AT))

# -----------------------------------------------------------------------------
# Engine Registry
# -----------------------------------------------------------------------------
class EngineSpec(BaseModel):
    name: str
    base_url: str
    module: str  # vesta/saturno/minerva/topos/...
    health_path: str = "/health"
    capabilities_path: str = "/capabilities"
    jobs_submit_path: str = "/jobs/submit"
    jobs_get_path: str = "/jobs/{job_id}"
    # Optional "run" endpoint (some engines use /run)
    run_path: Optional[str] = None
    enabled: bool = True

def load_engines_from_env() -> List[EngineSpec]:
    raw = os.getenv("AURION_ENGINES_JSON", "").strip()
    if not raw:
        # Minimal local defaults
        return [
            EngineSpec(name="vesta", module="vesta", base_url="http://127.0.0.1:7010"),
            EngineSpec(name="saturno", module="saturno", base_url="http://127.0.0.1:7020"),
            EngineSpec(name="topos", module="topos", base_url="http://127.0.0.1:7030"),
            EngineSpec(name="mercurio", module="mercurio", base_url="http://127.0.0.1:7040"),
            EngineSpec(name="minerva", module="minerva", base_url="http://127.0.0.1:7050"),
        ]
    try:
        data = json.loads(raw)
        if isinstance(data, dict) and "engines" in data:
            data = data["engines"]
        if not isinstance(data, list):
            raise ValueError("AURION_ENGINES_JSON must be a list or {engines:[...]}")
        return [EngineSpec(**x) for x in data]
    except Exception as e:
        raise RuntimeError(f"Invalid AURION_ENGINES_JSON: {e}")

ENGINES: List[EngineSpec] = load_engines_from_env()

def get_engine(module_or_name: str) -> EngineSpec:
    key = (module_or_name or "").strip().lower()
    for e in ENGINES:
        if not e.enabled:
            continue
        if e.module.lower() == key or e.name.lower() == key:
            return e
    raise HTTPException(status_code=404, detail=f"Engine not found/enabled: {module_or_name}")

# -----------------------------------------------------------------------------
# Models: Project Central State (Minerva/Orchestrator owns this)
# -----------------------------------------------------------------------------
class ProjectCreate(BaseModel):
    project_id: Optional[str] = None
    id: Optional[str] = None  # Legacy alias
    name: str
    description: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    address: str = ""
    # Optional: initialize with terrain or imported IFC path
    initial_ifc_path: Optional[str] = None
    initial_terrain_path: Optional[str] = None

class ProjectState(BaseModel):
    project_id: str
    name: str
    description: str = ""
    metadata: Dict[str, Any] = Field(default_factory=dict)
    address: str = ""
    created_at: str
    updated_at: str
    status: str = "created"

    # Central model: can start as JSON stub, evolve to IFC central
    model: Dict[str, Any] = Field(default_factory=dict)

    # Cross-module bindings & catalogs
    sinapi_bindings: Dict[str, Any] = Field(default_factory=dict)
    materials: Dict[str, Any] = Field(default_factory=dict)
    textures: Dict[str, Any] = Field(default_factory=dict)

    # Discipline snapshots (lightweight)
    vesta: Dict[str, Any] = Field(default_factory=dict)
    vulcano: Dict[str, Any] = Field(default_factory=dict)
    netuno: Dict[str, Any] = Field(default_factory=dict)
    jupiter: Dict[str, Any] = Field(default_factory=dict)
    apolo: Dict[str, Any] = Field(default_factory=dict)
    flora: Dict[str, Any] = Field(default_factory=dict)
    topos: Dict[str, Any] = Field(default_factory=dict)
    naiade: Dict[str, Any] = Field(default_factory=dict)
    lares: Dict[str, Any] = Field(default_factory=dict)
    stadium: Dict[str, Any] = Field(default_factory=dict)
    hermes: Dict[str, Any] = Field(default_factory=dict)
    mercurio: Dict[str, Any] = Field(default_factory=dict)

def project_path(project_id: str) -> Path:
    return PROJECTS_DIR / project_id / "project.json"

def load_project(project_id: str) -> ProjectState:
    p = project_path(project_id)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    data = json.loads(p.read_text(encoding="utf-8"))
    return ProjectState(**data)

def save_project(state: ProjectState) -> None:
    p = project_path(state.project_id)
    p.parent.mkdir(parents=True, exist_ok=True)
    state.updated_at = utc_now_iso()
    p.write_text(json.dumps(state.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")

# -----------------------------------------------------------------------------
# Models: Events (simple broker + webhooks)
# -----------------------------------------------------------------------------
EventType = Literal[
    # Core project lifecycle
    "project.created", "project.updated",
    # Architecture (Vesta)
    "vesta.element.created", "vesta.element.updated", "vesta.element.deleted",
    "vesta.levels.updated", "scene.updated",
    # Terrain/Topos
    "topos.imported", "topos.modified", "topos.levels.set",
    # Cost (Saturno)
    "saturno.cost.updated", "saturno.rules.alert",
    # Interop (Mercurio)
    "mercurio.import.completed", "mercurio.export.completed", "mercurio.convert.completed",
    # Cross-discipline triggers
    "coordination.sync.requested", "coordination.sync.completed",
]

class EventEnvelope(BaseModel):
    event_id: str
    ts: str
    project_id: Optional[str] = None
    type: EventType
    source: str
    payload: Dict[str, Any] = Field(default_factory=dict)

class WebhookSub(BaseModel):
    sub_id: str
    created_at: str
    url: str
    # filter (optional)
    project_id: Optional[str] = None
    types: Optional[List[str]] = None
    secret: Optional[str] = None
    enabled: bool = True

WEBHOOKS_PATH = EVENTS_DIR / "webhooks.json"

def load_webhooks() -> List[WebhookSub]:
    if not WEBHOOKS_PATH.exists():
        return []
    data = json.loads(WEBHOOKS_PATH.read_text(encoding="utf-8"))
    return [WebhookSub(**x) for x in data]

def save_webhooks(subs: List[WebhookSub]) -> None:
    WEBHOOKS_PATH.write_text(
        json.dumps([s.model_dump() for s in subs], ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

WEBHOOKS: List[WebhookSub] = load_webhooks()

async def post_webhook(sub: WebhookSub, ev: EventEnvelope) -> None:
    if not sub.enabled:
        return
    if sub.project_id and ev.project_id and sub.project_id != ev.project_id:
        return
    if sub.types and ev.type not in sub.types:
        return

    headers = {"Content-Type": "application/json"}
    if sub.secret:
        headers["X-Aurion-Webhook-Secret"] = sub.secret

    try:
        async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT_S) as client:
            await client.post(sub.url, json=ev.model_dump(), headers=headers)
    except Exception as e:
        log.warning("Webhook failed sub_id=%s url=%s err=%s", sub.sub_id, sub.url, e)

async def emit_event(ev: EventEnvelope) -> None:
    # Persist
    day = datetime.now(timezone.utc).strftime("%Y%m%d")
    f = EVENTS_DIR / f"{day}.jsonl"
    f.write_text("", encoding="utf-8") if not f.exists() else None
    with f.open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(ev.model_dump(), ensure_ascii=False) + "\n")

    # Fan-out
    tasks = [post_webhook(s, ev) for s in WEBHOOKS if s.enabled]
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)

# -----------------------------------------------------------------------------
# Models: Jobs (Orchestrator-level jobs + proxy to engines)
# -----------------------------------------------------------------------------
JobStatus = Literal["queued", "running", "done", "failed", "canceled"]

class JobRecord(BaseModel):
    job_id: str
    created_at: str
    updated_at: str
    project_id: Optional[str] = None

    # Orchestrator job "type" can be:
    # - engine.<module>.<action> (proxy)
    # - composite.<name> (multi-module)
    kind: str

    status: JobStatus = "queued"
    progress: float = 0.0
    message: str = ""

    # Request/Result
    request: Dict[str, Any] = Field(default_factory=dict)
    result: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None

def job_path(job_id: str) -> Path:
    return JOBS_DIR / f"{job_id}.json"

def load_job(job_id: str) -> JobRecord:
    p = job_path(job_id)
    if not p.exists():
        raise HTTPException(status_code=404, detail="Job not found")
    return JobRecord(**json.loads(p.read_text(encoding="utf-8")))

def save_job(job: JobRecord) -> None:
    job.updated_at = utc_now_iso()
    job_path(job.job_id).write_text(json.dumps(job.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")

# -----------------------------------------------------------------------------
# Engine client (retry + gateway header)
# -----------------------------------------------------------------------------
async def engine_request(method: str, url: str, json_body: Any = None, headers: Optional[Dict[str, str]] = None) -> httpx.Response:
    hdrs = headers.copy() if headers else {}
    hdrs[GATEWAY_HEADER_NAME] = GATEWAY_HEADER_VALUE

    last_err: Optional[Exception] = None
    for attempt in range(DEFAULT_RETRIES + 1):
        try:
            async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT_S) as client:
                resp = await client.request(method, url, json=json_body, headers=hdrs)
                return resp
        except Exception as e:
            last_err = e
            await asyncio.sleep(0.35 * (attempt + 1))
    raise RuntimeError(f"engine_request failed: {last_err}")

async def engine_health(e: EngineSpec) -> Dict[str, Any]:
    url = e.base_url.rstrip("/") + e.health_path
    try:
        r = await engine_request("GET", url)
        return {"ok": r.status_code == 200, "status": r.status_code, "body": _safe_json(r), "url": url}
    except Exception as ex:
        return {"ok": False, "status": 0, "error": str(ex), "url": url}

def _safe_json(resp: httpx.Response) -> Any:
    try:
        return resp.json()
    except Exception:
        return {"_raw": resp.text, "_status": resp.status_code}

# -----------------------------------------------------------------------------
# Optional tools: Mercurio convert + Blender headless
# -----------------------------------------------------------------------------
def which(cmd: str) -> Optional[str]:
    return shutil.which(cmd)

IFCCONVERT = os.getenv("AURION_IFCCONVERT", "") or (which("IfcConvert") or which("ifcconvert") or "")
BLENDER = os.getenv("AURION_BLENDER", "") or (which("blender") or "")

class ConvertRequest(BaseModel):
    project_id: Optional[str] = None
    in_path: str
    out_path: str
    # best effort: ifc->glb/obj/dxf etc
    args: List[str] = Field(default_factory=list)

class BlenderRunRequest(BaseModel):
    project_id: Optional[str] = None
    script_path: str
    args: List[str] = Field(default_factory=list)
    background: bool = True

# -----------------------------------------------------------------------------
# Composite flows (integration logic)
# -----------------------------------------------------------------------------
class CoordinationRequest(BaseModel):
    project_id: str
    # Which modules to sync/recompute
    modules: List[str] = Field(default_factory=lambda: ["saturno"])
    # Optional: change-set descriptor
    change: Dict[str, Any] = Field(default_factory=dict)

async def run_composite_coordination(job: JobRecord, req: CoordinationRequest) -> None:
    """
    Orchestrator composite job:
    - Loads project
    - Emits coordination.sync.requested
    - For each module:
        - calls engine jobs/submit with project snapshot + change-set
        - polls engine job until done
        - merges lightweight result into project state
    - Saves project
    - Emits coordination.sync.completed
    """
    job.status = "running"
    job.progress = 0.05
    job.message = "Starting coordination"
    save_job(job)

    state = load_project(req.project_id)

    await emit_event(EventEnvelope(
        event_id=str(uuid.uuid4()),
        ts=utc_now_iso(),
        project_id=req.project_id,
        type="coordination.sync.requested",
        source="orchestrator",
        payload={"modules": req.modules, "change": req.change},
    ))

    results: Dict[str, Any] = {}
    total = max(len(req.modules), 1)
    done_count = 0

    for mod in req.modules:
        e = get_engine(mod)
        submit_url = e.base_url.rstrip("/") + e.jobs_submit_path

        payload = {
            "project_id": state.project_id,
            "project": state.model_dump(),
            "change": req.change,
            "requested_by": "orchestrator",
            "requested_at": utc_now_iso(),
        }

        # Submit
        r = await engine_request("POST", submit_url, json_body=payload)
        if r.status_code >= 400:
            raise RuntimeError(f"Engine submit failed mod={mod} status={r.status_code} body={r.text}")

        jr = _safe_json(r)
        engine_job_id = jr.get("job_id") or jr.get("id") or jr.get("jid")
        if not engine_job_id:
            raise RuntimeError(f"Engine job has no id mod={mod} payload={jr}")

        # Poll
        get_url = e.base_url.rstrip("/") + e.jobs_get_path.format(job_id=engine_job_id)
        t0 = time.time()
        timeout_s = float(os.getenv("AURION_COORD_TIMEOUT_S", "180"))
        while True:
            pr = await engine_request("GET", get_url)
            st = _safe_json(pr)
            status = (st.get("status") or st.get("state") or "").lower()
            if status in ("done", "completed", "success", "succeeded"):
                results[mod] = st
                break
            if status in ("error", "failed", "failure"):
                raise RuntimeError(f"Engine job failed mod={mod} job={engine_job_id} st={st}")
            if time.time() - t0 > timeout_s:
                raise RuntimeError(f"Timeout polling mod={mod} job={engine_job_id}")

            await asyncio.sleep(1.0)

        # Merge lightweight result into central state
        # Convention: engine returns "project_patch" partial dict to be deep-merged
        patch = (results[mod].get("project_patch") or {})
        if patch:
            # minimal deep merge
            state_dict = state.model_dump()
            _deep_merge(state_dict, patch)
            state = ProjectState(**state_dict)

        done_count += 1
        job.progress = 0.05 + 0.85 * (done_count / total)
        job.message = f"Synced {done_count}/{total}"
        save_job(job)

    save_project(state)

    await emit_event(EventEnvelope(
        event_id=str(uuid.uuid4()),
        ts=utc_now_iso(),
        project_id=req.project_id,
        type="coordination.sync.completed",
        source="orchestrator",
        payload={"modules": req.modules, "result_keys": list(results.keys())},
    ))

    job.status = "done"
    job.progress = 1.0
    job.message = "Coordination completed"
    job.result = {"modules": req.modules, "results": results}
    save_job(job)

def _deep_merge(dst: Dict[str, Any], src: Dict[str, Any]) -> Dict[str, Any]:
    for k, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(k), dict):
            _deep_merge(dst[k], v)
        else:
            dst[k] = v
    return dst

# -----------------------------------------------------------------------------
# FastAPI app
# -----------------------------------------------------------------------------
app = FastAPI(title="Aurion BIM Orchestrator", version="stage5-turbo")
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
async def add_std_headers(request: Request, call_next: Callable):
    security_response = await apply_http_request_security(request)
    increment_request()
    if security_response is not None:
        increment_error()
        append_http_security_headers(security_response)
        security_response.headers["X-Aurion-Time"] = utc_now_iso()
        security_response.headers["X-Aurion-Engines"] = str(len([e for e in ENGINES if e.enabled]))
        return security_response
    resp = await call_next(request)
    if resp.status_code >= 400:
        increment_error()
    append_http_security_headers(resp)
    resp.headers["X-Aurion-Time"] = utc_now_iso()
    resp.headers["X-Aurion-Engines"] = str(len([e for e in ENGINES if e.enabled]))
    return resp

@app.get("/health")
def health():
    return {"status": "ok", "service": "backend_orchestrator", "ts": utc_now_iso()}

@app.get("/system/health")
async def system_health():
    """System-wide health check including all engines and queues."""
    from apps.core.tenants import list_tenants
    from apps.core.config import get_saas_config

    config = get_saas_config()
    runtime_cfg = get_runtime_config()
    flags = get_feature_flags()
    tenants = list_tenants()

    # Get engine health
    engines_health_map = {}
    for e in ENGINES:
        if not e.enabled:
            continue
        try:
            health_status = await engine_health(e)
            engines_health_map[e.name] = health_status
        except Exception as ex:
            engines_health_map[e.name] = {"ok": False, "error": str(ex)}

    # Count jobs in queue
    jobs_queued = 0
    jobs_running = 0
    jobs_done = 0
    jobs_failed = 0

    if JOBS_DIR.exists():
        for job_file in JOBS_DIR.glob("*.json"):
            try:
                with open(job_file, 'r') as f:
                    job_data = json.load(f)
                    status = job_data.get("status", "unknown")
                    if status == "queued":
                        jobs_queued += 1
                    elif status == "running":
                        jobs_running += 1
                    elif status == "done":
                        jobs_done += 1
                    elif status == "failed":
                        jobs_failed += 1
            except:
                pass

    # Count artifacts
    artifacts_count = 0
    if ARTIFACTS_DIR.exists():
        artifacts_count = len(list(ARTIFACTS_DIR.glob("*")))

    plugins = list_plugins_contract()
    set_active_plugins(len(plugins))

    return {
        "status": "ok",
        "service": "aurion_saas_orchestrator",
        "ts": utc_now_iso(),
        "uptime": _uptime_seconds(),
        "engines": {
            "total": len([e for e in ENGINES if e.enabled]),
            "available": config.available_engines,
            "health": engines_health_map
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
        "jobs_queue": {
            "queued": jobs_queued,
            "running": jobs_running,
            "done": jobs_done,
            "failed": jobs_failed,
            "total": jobs_queued + jobs_running + jobs_done + jobs_failed
        },
        "tenants": {
            "count": len(tenants),
            "list": tenants[:10]  # Limit for security
        },
        "storage": {
            "artifacts_count": artifacts_count,
            "data_dir": str(DATA_DIR)
        },
        "runtime_env": runtime_cfg.get("aurion_env", "development"),
    }


@app.get("/system/ready")
def system_ready():
    payload = _readiness_snapshot()
    payload["ts"] = utc_now_iso()
    payload["service"] = "aurion_saas_orchestrator"
    return payload


@app.get("/api/health/engines")
async def api_health_engines():
    """
    Compatibility alias for legacy backend contract:
    returns a name-keyed map with engine health states.
    """
    out: Dict[str, Any] = {}
    for e in ENGINES:
        if not e.enabled:
            continue
        try:
            out[e.name] = await engine_health(e)
        except Exception as ex:
            out[e.name] = {"ok": False, "error": str(ex)}
    return JSONResponse(out)

@app.get("/system/metrics")
def system_metrics():
    """System metrics for monitoring and observability."""
    from apps.core.audit import get_audit_logger
    from apps.core.tenants import list_tenants

    tenants = list_tenants()
    audit_logger = get_audit_logger()

    # Get recent audit logs for metrics
    recent_logs = audit_logger.get_recent_logs(limit=1000)

    # Calculate metrics
    total_requests = len(recent_logs)
    requests_by_endpoint = {}
    requests_by_tenant = {}
    response_codes = {}
    avg_response_time = 0

    if recent_logs:
        total_time = 0
        for log in recent_logs:
            # Count by endpoint
            endpoint = log.get("endpoint", "unknown")
            requests_by_endpoint[endpoint] = requests_by_endpoint.get(endpoint, 0) + 1

            # Count by tenant
            tenant = log.get("tenant_id", "unauthenticated")
            requests_by_tenant[tenant] = requests_by_tenant.get(tenant, 0) + 1

            # Count response codes
            code = log.get("response_code", 0)
            response_codes[code] = response_codes.get(code, 0) + 1

            # Sum response times
            total_time += log.get("duration_ms", 0)

        avg_response_time = total_time / len(recent_logs)

    # Count jobs
    jobs_queued = 0
    jobs_running = 0
    jobs_done = 0
    jobs_failed = 0

    if JOBS_DIR.exists():
        for job_file in JOBS_DIR.glob("*.json"):
            try:
                with open(job_file, 'r') as f:
                    job_data = json.load(f)
                    status = job_data.get("status", "unknown")
                    if status == "queued":
                        jobs_queued += 1
                    elif status == "running":
                        jobs_running += 1
                    elif status == "done":
                        jobs_done += 1
                    elif status == "failed":
                        jobs_failed += 1
            except:
                pass

    return {
        "ts": utc_now_iso(),
        "requests": {
            "total": total_requests,
            "avg_response_time_ms": round(avg_response_time, 2),
            "by_endpoint": dict(sorted(requests_by_endpoint.items(), key=lambda x: x[1], reverse=True)[:10]),
            "by_tenant": dict(sorted(requests_by_tenant.items(), key=lambda x: x[1], reverse=True)[:10]),
            "response_codes": response_codes
        },
        "jobs": {
            "queued": jobs_queued,
            "running": jobs_running,
            "completed": jobs_done,
            "failed": jobs_failed,
            "total_active": jobs_queued + jobs_running
        },
        "tenants": {
            "active": len(tenants),
            "list": tenants
        },
        "engines": {
            "registered": len([e for e in ENGINES if e.enabled]),
            "available": [e.name for e in ENGINES if e.enabled]
        }
    }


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
    payload["service"] = "aurion_saas_orchestrator"
    return payload

# -----------------------------------------------------------------------------
# Registry / Capabilities
# -----------------------------------------------------------------------------
@app.get("/registry")
def registry():
    return {
        "ts": utc_now_iso(),
        "engines": [e.model_dump() for e in ENGINES if e.enabled],
    }

@app.get("/registry/health")
async def registry_health():
    out = {}
    for e in ENGINES:
        if not e.enabled:
            continue
        out[e.name] = await engine_health(e)
    ok = all(v.get("ok") for v in out.values()) if out else True
    return {"ok": ok, "ts": utc_now_iso(), "health": out}

@app.get("/capabilities")
async def capabilities():
    caps: Dict[str, Any] = {}
    for e in ENGINES:
        if not e.enabled:
            continue
        url = e.base_url.rstrip("/") + e.capabilities_path
        try:
            r = await engine_request("GET", url)
            caps[e.name] = _safe_json(r)
        except Exception as ex:
            caps[e.name] = {"ok": False, "error": str(ex), "url": url}
    return {"ts": utc_now_iso(), "capabilities": caps}


# -----------------------------------------------------------------------------
# Projects (central state)
# -----------------------------------------------------------------------------
@app.post("/projects")
async def create_project(req: ProjectCreate):
    pid = (req.project_id or req.id or "").strip() or ("prj_" + uuid.uuid4().hex[:12])
    st = ProjectState(
        project_id=pid,
        name=req.name,
        description=req.description,
        metadata=req.metadata,
        address=req.address,
        created_at=utc_now_iso(),
        updated_at=utc_now_iso(),
        status="created",
        model={
            "schema": "aurion.project.stub",
            "levels": [],
            "site": {},
            "ifc_central": None,  # can become path/id later
        },
    )
    save_project(st)

    await emit_event(EventEnvelope(
        event_id=str(uuid.uuid4()),
        ts=utc_now_iso(),
        project_id=pid,
        type="project.created",
        source="orchestrator",
        payload={"name": req.name},
    ))

    # Optional: import initial IFC / terrain via Mercurio/Topos composite flow (future)
    return st.model_dump()

@app.get("/projects/{project_id}")
def get_project(project_id: str):
    return load_project(project_id).model_dump()

class ProjectPatch(BaseModel):
    patch: Dict[str, Any]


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


def _extract_plugin_name(raw: Any) -> str:
    return (
        (getattr(raw, "plugin_name", None) or "")
        or (getattr(raw, "name", None) or "")
        or (getattr(raw, "plugin", None) or "")
    ).strip()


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


def _assert_feature_enabled(flag_name: str, feature_name: str) -> None:
    if not is_feature_enabled(flag_name, default=True):
        raise HTTPException(status_code=503, detail=f"{feature_name} feature disabled")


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

@app.patch("/projects/{project_id}")
async def patch_project(project_id: str, req: ProjectPatch):
    st = load_project(project_id)
    st_dict = st.model_dump()
    _deep_merge(st_dict, req.patch)
    st2 = ProjectState(**st_dict)
    save_project(st2)

    await emit_event(EventEnvelope(
        event_id=str(uuid.uuid4()),
        ts=utc_now_iso(),
        project_id=project_id,
        type="project.updated",
        source="orchestrator",
        payload={"patch_hash": stable_hash(req.patch)},
    ))
    return st2.model_dump()

# -----------------------------------------------------------------------------
# Events (webhook subscriptions)
# -----------------------------------------------------------------------------
class WebhookCreate(BaseModel):
    url: str
    project_id: Optional[str] = None
    types: Optional[List[str]] = None
    secret: Optional[str] = None

@app.get("/events/webhooks")
def list_webhooks():
    return {"ts": utc_now_iso(), "webhooks": [w.model_dump() for w in WEBHOOKS]}

@app.post("/events/webhooks")
def create_webhook(req: WebhookCreate):
    sub = WebhookSub(
        sub_id="wh_" + uuid.uuid4().hex[:12],
        created_at=utc_now_iso(),
        url=req.url,
        project_id=req.project_id,
        types=req.types,
        secret=req.secret,
        enabled=True,
    )
    WEBHOOKS.append(sub)
    save_webhooks(WEBHOOKS)
    return sub.model_dump()

@app.delete("/events/webhooks/{sub_id}")
def delete_webhook(sub_id: str):
    global WEBHOOKS
    before = len(WEBHOOKS)
    WEBHOOKS = [w for w in WEBHOOKS if w.sub_id != sub_id]
    save_webhooks(WEBHOOKS)
    return {"ok": len(WEBHOOKS) != before, "ts": utc_now_iso()}

# Manual emit (useful for debugging)
class EmitRequest(BaseModel):
    project_id: Optional[str] = None
    type: EventType
    source: str = "manual"
    payload: Dict[str, Any] = Field(default_factory=dict)

@app.post("/events/emit")
async def emit(req: EmitRequest):
    ev = EventEnvelope(
        event_id=str(uuid.uuid4()),
        ts=utc_now_iso(),
        project_id=req.project_id,
        type=req.type,
        source=req.source,
        payload=req.payload,
    )
    await emit_event(ev)
    return {"ok": True, "event": ev.model_dump()}

# -----------------------------------------------------------------------------
# Jobs (orchestrator-level)
# -----------------------------------------------------------------------------
class JobSubmit(BaseModel):
    kind: str
    project_id: Optional[str] = None
    request: Dict[str, Any] = Field(default_factory=dict)

@app.post("/jobs/submit")
async def submit_job(req: JobSubmit, bg: BackgroundTasks):
    job = JobRecord(
        job_id="job_" + uuid.uuid4().hex[:12],
        created_at=utc_now_iso(),
        updated_at=utc_now_iso(),
        project_id=req.project_id,
        kind=req.kind,
        status="queued",
        request=req.request,
    )
    save_job(job)

    # Dispatch
    if req.kind.startswith("composite.coordination"):
        payload = CoordinationRequest(project_id=req.project_id, **req.request)
        bg.add_task(_run_job_async, job.job_id, run_composite_coordination, payload)
    elif req.kind.startswith("engine."):
        # Proxy to engine: kind = engine.<module>.<action>
        bg.add_task(_run_job_async, job.job_id, run_engine_proxy_job, req)
    else:
        # Unknown -> fail fast
        job.status = "failed"
        job.error = f"Unknown job kind: {req.kind}"
        save_job(job)

    return {"job_id": job.job_id, "status": job.status}

async def _run_job_async(job_id: str, fn: Callable, payload: Any):
    job = load_job(job_id)
    try:
        await fn(job, payload)
    except Exception as e:
        job.status = "failed"
        job.error = str(e)
        job.message = "Job failed"
        save_job(job)

@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    return load_job(job_id).model_dump()

@app.post("/jobs/{job_id}/cancel")
def cancel_job(job_id: str):
    job = load_job(job_id)
    if job.status in ("done", "failed", "canceled"):
        return {"ok": False, "status": job.status}
    job.status = "canceled"
    job.message = "Canceled by user"
    save_job(job)
    return {"ok": True, "status": job.status}

# -----------------------------------------------------------------------------
# Engine proxy jobs (submit+poll to a single module)
# -----------------------------------------------------------------------------
async def run_engine_proxy_job(job: JobRecord, req: JobSubmit) -> None:
    """
    kind = engine.<module>.<action>
    request: { ... } passed to engine /jobs/submit with project snapshot
    """
    job.status = "running"
    job.progress = 0.05
    job.message = "Submitting to engine"
    save_job(job)

    parts = req.kind.split(".")
    if len(parts) < 3:
        raise RuntimeError(f"Invalid engine job kind: {req.kind}")
    module = parts[1]
    action = ".".join(parts[2:])

    e = get_engine(module)
    submit_url = e.base_url.rstrip("/") + e.jobs_submit_path

    project_snapshot = None
    if req.project_id:
        project_snapshot = load_project(req.project_id).model_dump()

    payload = {
        "project_id": req.project_id,
        "action": action,
        "request": req.request,
        "project": project_snapshot,
        "requested_by": "orchestrator",
        "requested_at": utc_now_iso(),
    }

    r = await engine_request("POST", submit_url, json_body=payload)
    if r.status_code >= 400:
        raise RuntimeError(f"Engine submit failed status={r.status_code} body={r.text}")
    jr = _safe_json(r)
    engine_job_id = jr.get("job_id") or jr.get("id") or jr.get("jid")
    if not engine_job_id:
        raise RuntimeError(f"Engine job has no id: {jr}")

    job.progress = 0.2
    job.message = f"Polling engine job {engine_job_id}"
    save_job(job)

    get_url = e.base_url.rstrip("/") + e.jobs_get_path.format(job_id=engine_job_id)
    t0 = time.time()
    timeout_s = float(req.request.get("timeout_s") or os.getenv("AURION_ENGINE_JOB_TIMEOUT_S", "180"))

    while True:
        pr = await engine_request("GET", get_url)
        st = _safe_json(pr)
        status = (st.get("status") or st.get("state") or "").lower()
        if status in ("done", "completed", "success", "succeeded"):
            job.status = "done"
            job.progress = 1.0
            job.message = "Engine job completed"
            job.result = {"engine": module, "engine_job_id": engine_job_id, "engine_result": st}
            save_job(job)
            return
        if status in ("error", "failed", "failure"):
            raise RuntimeError(f"Engine job failed: {st}")
        if time.time() - t0 > timeout_s:
            raise RuntimeError(f"Timeout polling engine job {engine_job_id}")

        # update progress if engine reports
        p = st.get("progress")
        if isinstance(p, (int, float)):
            job.progress = max(job.progress, min(0.95, float(p)))
        save_job(job)
        await asyncio.sleep(1.0)

# -----------------------------------------------------------------------------
# Mercurio tool endpoints (local helpers)
# -----------------------------------------------------------------------------
@app.get("/tools/mercurio/status")
def mercurio_status():
    return {
        "ts": utc_now_iso(),
        "IfcConvert": IFCCONVERT or None,
        "blender": BLENDER or None,
    }

@app.post("/tools/mercurio/convert")
def mercurio_convert(req: ConvertRequest):
    if not IFCCONVERT:
        raise HTTPException(status_code=400, detail="IfcConvert not found. Install IfcOpenShell or set AURION_IFCCONVERT.")
    in_path = Path(req.in_path).expanduser().resolve()
    out_path = Path(req.out_path).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [IFCCONVERT, str(in_path), str(out_path)] + list(req.args or [])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        ok = proc.returncode == 0
        return {
            "ok": ok,
            "cmd": cmd,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-5000:],
            "stderr": proc.stderr[-5000:],
            "out_exists": out_path.exists(),
            "ts": utc_now_iso(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------------------------------------------------------
# Blender headless runner (for flora / assets / procedural)
# -----------------------------------------------------------------------------
@app.post("/tools/blender/run")
def blender_run(req: BlenderRunRequest):
    if not BLENDER:
        raise HTTPException(status_code=400, detail="Blender not found. Install Blender or set AURION_BLENDER.")
    script = Path(req.script_path).expanduser().resolve()
    if not script.exists():
        raise HTTPException(status_code=404, detail=f"Script not found: {script}")

    cmd = [BLENDER]
    if req.background:
        cmd += ["--background"]
    cmd += ["--python", str(script)]
    if req.args:
        cmd += ["--"] + req.args

    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        ok = proc.returncode == 0
        return {
            "ok": ok,
            "cmd": cmd,
            "returncode": proc.returncode,
            "stdout": proc.stdout[-8000:],
            "stderr": proc.stderr[-8000:],
            "ts": utc_now_iso(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------------------------------------------------------
# Convenience endpoint: request coordination sync (Saturno, etc.)
# -----------------------------------------------------------------------------
class CoordinationSubmit(BaseModel):
    project_id: str
    modules: List[str] = Field(default_factory=lambda: ["saturno"])
    change: Dict[str, Any] = Field(default_factory=dict)

@app.post("/coordination/sync")
async def coordination_sync(req: CoordinationSubmit, bg: BackgroundTasks):
    job_submit = JobSubmit(
        kind="composite.coordination.v1",
        project_id=req.project_id,
        request={"project_id": req.project_id, "modules": req.modules, "change": req.change},
    )
    # reuse submit_job logic
    return await submit_job(job_submit, bg)

# -----------------------------------------------------------------------------
# Error handler (always JSON)
# -----------------------------------------------------------------------------
@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    log.exception("Unhandled error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"ok": False, "error": str(exc), "path": str(request.url), "ts": utc_now_iso()},
    )

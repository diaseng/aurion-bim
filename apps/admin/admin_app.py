from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

import apps.orchestrator_app as orchestrator_app
from apps.core.admin_auth import require_admin_auth
from apps.core.audit import get_admin_actions, log_admin_action
from apps.core.backup import create_operational_backup, restore_backup
from apps.core.project_model import list_projects


APP_VERSION = "0.1.0"
APP_STARTED_AT = datetime.now(timezone.utc)

app = FastAPI(title="Aurion BIM - Admin Panel API", version=APP_VERSION)


class RestoreRequest(BaseModel):
    path: str


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _uptime_human() -> str:
    total_seconds = int((datetime.now(timezone.utc) - APP_STARTED_AT).total_seconds())
    return f"{total_seconds}s"


def _configured_engines() -> List[Dict[str, Any]]:
    registry_payload = orchestrator_app.registry()
    engines = registry_payload.get("engines", []) if isinstance(registry_payload, dict) else []
    return engines if isinstance(engines, list) else []


async def _safe_engines_health() -> Dict[str, Any]:
    try:
        health_payload = await asyncio.wait_for(orchestrator_app.registry_health(), timeout=2.0)
        if isinstance(health_payload, dict) and isinstance(health_payload.get("health"), dict):
            return health_payload["health"]
    except Exception:
        pass
    return {
        engine.get("name", "unknown"): {"ok": None, "status": "unknown"}
        for engine in _configured_engines()
    }


def _active_jobs_total() -> int:
    jobs_dir = Path(getattr(orchestrator_app, "JOBS_DIR", Path("aurion_data") / "jobs"))
    if not jobs_dir.exists():
        return 0

    total = 0
    for job_file in jobs_dir.glob("*.json"):
        try:
            payload = json.loads(job_file.read_text(encoding="utf-8"))
        except Exception:
            continue
        status = str(payload.get("status", "")).lower()
        if status in {"queued", "running"}:
            total += 1
    return total


def _authorize_admin(request: Request, action: str) -> Dict[str, Any]:
    try:
        return require_admin_auth(request, action=action)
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


def _audit_success(request: Request, actor_ctx: Dict[str, Any], action: str, extra_data: Dict[str, Any] | None = None) -> None:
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


@app.get("/admin/system/health")
async def admin_system_health(request: Request):
    action = "admin.read.system_health"
    actor_ctx = _authorize_admin(request, action)
    orchestrator_health = orchestrator_app.health()
    engines_health = await _safe_engines_health()
    system_status = "ok"
    if any(item.get("ok") is False for item in engines_health.values()):
        system_status = "degraded"

    payload = {
        "status": system_status,
        "orchestrator": orchestrator_health.get("service", "backend_orchestrator"),
        "engines": engines_health,
        "version": APP_VERSION,
        "uptime": _uptime_human(),
        "ts": _utc_now_iso(),
    }
    _audit_success(request, actor_ctx, action, extra_data={"result_status": system_status})
    return payload


@app.get("/admin/engines")
async def admin_engines(request: Request):
    action = "admin.read.engines"
    actor_ctx = _authorize_admin(request, action)
    configured = _configured_engines()
    health_map = await _safe_engines_health()
    rows = []

    for engine in configured:
        name = engine.get("name", "unknown")
        health = health_map.get(name, {})
        ok_value = health.get("ok")
        if ok_value is True:
            status = "online"
        elif ok_value is False:
            status = "offline"
        else:
            status = "unknown"
        rows.append({"name": name, "status": status})

    payload = {"engines": rows}
    _audit_success(request, actor_ctx, action, extra_data={"engines_count": len(rows)})
    return payload


@app.get("/admin/projects")
def admin_projects(request: Request):
    action = "projects.read"
    actor_ctx = _authorize_admin(request, action)
    projects = list_projects()
    rows = []
    for project in projects:
        rows.append(
            {
                "project_id": project.project_id,
                "name": project.name,
                "created_at": project.created_at,
                "status": project.status,
            }
        )
    payload = {"projects": rows}
    _audit_success(request, actor_ctx, action, extra_data={"projects_count": len(rows)})
    return payload


@app.get("/admin/metrics/basic")
def admin_metrics_basic(request: Request):
    action = "admin.read.metrics"
    actor_ctx = _authorize_admin(request, action)
    projects_total = len(list_projects())
    engines_total = len(_configured_engines())
    active_jobs = _active_jobs_total()
    payload = {
        "projects_total": projects_total,
        "engines_total": engines_total,
        "active_jobs": active_jobs,
        "ts": _utc_now_iso(),
    }
    _audit_success(
        request,
        actor_ctx,
        action,
        extra_data={"projects_total": projects_total, "engines_total": engines_total, "active_jobs": active_jobs},
    )
    return payload


@app.get("/admin/audit/logs")
def admin_audit_logs(
    request: Request,
    actor: str | None = None,
    action: str | None = None,
    status: str | None = None,
    limit: int = 100,
):
    permission_action = "admin.read.audit_logs"
    actor_ctx = _authorize_admin(request, permission_action)
    if limit < 1 or limit > 1000:
        _audit_failure(request, actor_ctx, permission_action, 400, "limit must be between 1 and 1000")
        raise HTTPException(status_code=400, detail="limit must be between 1 and 1000")

    logs = get_admin_actions(limit=limit, actor=actor, action=action, status=status)
    payload = {
        "logs": logs,
        "count": len(logs),
        "ts": _utc_now_iso(),
    }
    _audit_success(
        request,
        actor_ctx,
        permission_action,
        extra_data={
            "count": len(logs),
            "filters": {"actor": actor, "action": action, "status": status, "limit": limit},
        },
    )
    return payload


@app.post("/admin/system/backup")
def admin_system_backup(request: Request):
    action = "admin.execute.backup"
    actor_ctx = _authorize_admin(request, action)
    try:
        payload = create_operational_backup()
        payload["ts"] = _utc_now_iso()
        _audit_success(request, actor_ctx, action, extra_data={"backup_path": payload.get("path", "")})
        return payload
    except Exception as exc:
        _audit_failure(request, actor_ctx, action, 500, str(exc))
        raise HTTPException(status_code=500, detail="Failed to create backup") from exc


@app.post("/admin/system/restore")
def admin_system_restore(payload: RestoreRequest, request: Request):
    action = "admin.execute.restore"
    actor_ctx = _authorize_admin(request, action)

    backup_path = str(payload.path or "").strip()
    if not backup_path:
        _audit_failure(request, actor_ctx, action, 400, "path is required")
        raise HTTPException(status_code=400, detail="path is required")

    try:
        result = restore_backup(backup_path)
        result["ts"] = _utc_now_iso()
        _audit_success(request, actor_ctx, action, extra_data={"restore_path": backup_path})
        return result
    except ValueError as exc:
        _audit_failure(request, actor_ctx, action, 400, str(exc))
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        _audit_failure(request, actor_ctx, action, 500, str(exc))
        raise HTTPException(status_code=500, detail="Failed to restore backup") from exc

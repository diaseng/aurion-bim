from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional
import os
import json
import uuid
import math
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# import shared utils for timestamps, etc.
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))
from common.engine_module_utils import now_iso as _now_iso
from aurion_core import (
    engine_root,
    jobs_root,
    jobs_dir,
    artifacts_dir,
    ensure_dirs,
    write_job,
    find_job,
    JOB_STATUS_QUEUED,
    JOB_STATUS_RUNNING,
    JOB_STATUS_DONE,
    JOB_STATUS_FAILED,
    JOB_STATUSES,
    log,
)
from apps.ai.project_generator import generate_project
from apps.ai.layout_optimizer import optimize_floorplan

# === ENGINE CONFIGURATION ===
ENGINE_NAME = "minerva"          # e.g. "vesta" or "saturno"
VERSION = "1.0.0"                # engine version string

# resolved paths
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)


def _list_queued_jobs() -> List[str]:
    """List job IDs in the queued folder."""
    q = jobs_dir(ENGINE_NAME, JOB_STATUS_QUEUED)
    if not q.exists():
        return []
    return [p.stem for p in q.glob("*.json")]


# ====================================================================
# FastAPI application
# ====================================================================

app = FastAPI(title=f"Aurion {ENGINE_NAME.title()} Engine", version=VERSION)


def init_dirs():
    """Initialize all job status directories and artifacts directory."""
    ensure_dirs(*[jobs_dir(ENGINE_NAME, s) for s in JOB_STATUSES])
    ensure_dirs(ARTIFACTS_DIR)
    log(f"[{ENGINE_NAME.upper()}] initialized: data_dir={ENGINE_DIR}")


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_dirs()
    yield


app.router.lifespan_context = lifespan


# ====================================================================
# Standard endpoints (health, capabilities, info)
# ====================================================================

@app.get("/capabilities")
async def capabilities():
    """List all capabilities and routes for this engine."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "routes": [
            f"/{ENGINE_NAME}/health (GET)",
            f"/{ENGINE_NAME}/capabilities (GET)",
            f"/{ENGINE_NAME}/info (GET)",
            f"/{ENGINE_NAME}/jobs/submit (POST)",
            f"/{ENGINE_NAME}/jobs/{{job_id}} (GET)",
            f"/{ENGINE_NAME}/jobs/queue (GET)",
        ],
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
    }


@app.get(f"/{ENGINE_NAME}/health")
async def health():
    """Health check endpoint."""
    return {"ok": True, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/capabilities")
async def engine_capabilities():
    """Engine-scoped capabilities endpoint."""
    return await capabilities()


@app.get(f"/{ENGINE_NAME}/version")
async def version():
    """Return engine version."""
    return {"service": f"engine_{ENGINE_NAME}", "version": VERSION, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/info")
async def info():
    """Return engine information and configuration."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "ts": _now_iso(),
        "data_dir": str(ENGINE_DIR),
        "artifacts_dir": str(ARTIFACTS_DIR),
        "jobs_dir": str(JOBS_ROOT),
    }


# ====================================================================
# Job-related schemas and endpoints
# ====================================================================

class SubmitJobIn(BaseModel):
    kind: str = "noop"
    data: Optional[Dict[str, Any]] = None


SubmitJobIn.model_rebuild()


def _safe_number(value: Any, default: float = 0.0) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(parsed):
        return default
    return parsed


def _safe_list(value: Any) -> List[Any]:
    return list(value) if isinstance(value, list) else []


def _normalize_review_payload(data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    payload = dict(data or {})
    snapshot = payload.get("snapshot") if isinstance(payload.get("snapshot"), dict) else {}
    summary = payload.get("scene_summary") if isinstance(payload.get("scene_summary"), dict) else {}
    manifest = payload.get("manifest") if isinstance(payload.get("manifest"), dict) else {}
    athena_results = payload.get("athena_results") if isinstance(payload.get("athena_results"), dict) else {}

    walls = _safe_list(snapshot.get("walls"))
    slabs = _safe_list(snapshot.get("slabs"))
    doors = _safe_list(snapshot.get("doors"))
    windows = _safe_list(snapshot.get("windows"))
    counts = summary.get("counts") if isinstance(summary.get("counts"), dict) else {}
    entities = manifest.get("entities_count") if isinstance(manifest.get("entities_count"), dict) else {}

    wall_count = max(len(walls), int(_safe_number(counts.get("walls"), _safe_number(entities.get("IfcWall"), 0))))
    slab_count = max(len(slabs), int(_safe_number(counts.get("slabs"), _safe_number(entities.get("IfcSlab"), 0))))
    door_count = max(len(doors), int(_safe_number(counts.get("doors"), _safe_number(entities.get("IfcDoor"), 0))))
    window_count = max(len(windows), int(_safe_number(counts.get("windows"), _safe_number(entities.get("IfcWindow"), 0))))

    return {
        "project_id": str(payload.get("project_id") or "UNKNOWN").strip() or "UNKNOWN",
        "import_id": str(payload.get("import_id") or manifest.get("import_id") or "").strip(),
        "manifest": manifest,
        "snapshot": {
            "walls": walls,
            "slabs": slabs,
            "doors": doors,
            "windows": windows,
        },
        "scene_summary": summary,
        "athena_results": athena_results,
        "counts": {
            "walls": wall_count,
            "slabs": slab_count,
            "doors": door_count,
            "windows": window_count,
        },
    }


def _default_rooms_for_review(counts: Dict[str, int]) -> List[str]:
    if counts.get("walls", 0) >= 4:
        return ["living", "kitchen", "bedroom", "bathroom"]
    if counts.get("walls", 0) >= 2:
        return ["living", "bedroom"]
    return ["multiuse"]


def _wall_length(wall: Dict[str, Any]) -> float:
    x1 = _safe_number(wall.get("x1"))
    y1 = _safe_number(wall.get("y1"))
    x2 = _safe_number(wall.get("x2"))
    y2 = _safe_number(wall.get("y2"))
    return math.hypot(x2 - x1, y2 - y1)


def _build_wall_update_payload(wall: Dict[str, Any], target_length: float) -> Dict[str, Any]:
    x1 = _safe_number(wall.get("x1"))
    y1 = _safe_number(wall.get("y1"))
    x2 = _safe_number(wall.get("x2"), x1 + target_length)
    y2 = _safe_number(wall.get("y2"), y1)
    dx = x2 - x1
    dy = y2 - y1
    current_length = math.hypot(dx, dy)
    if current_length <= 0.001:
        dx = target_length
        dy = 0.0
        current_length = target_length
    scale = target_length / current_length
    return {
        "id": str(wall.get("id") or ""),
        "x1": round(x1, 6),
        "y1": round(y1, 6),
        "x2": round(x1 + dx * scale, 6),
        "y2": round(y1 + dy * scale, 6),
        "apply_snapping": True,
        "snap_to_grid": 0.1,
        "snap_vertex_tolerance": 0.05,
        "snap_edge_tolerance": 0.05,
    }


def _build_ai_review_results(data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    normalized = _normalize_review_payload(data)
    counts = normalized["counts"]
    rooms = _default_rooms_for_review(counts)
    project_id = normalized["project_id"]
    athena_results = normalized["athena_results"]
    snapshot = normalized["snapshot"]

    project_payload = {
        "project_id": project_id,
        "project_type": "ifc_review",
        "constraints": {
            "min_living": 18,
            "min_bedroom": 12,
            "min_bathroom": 6,
        },
        "requirements": {
            "site_area": max(90, counts["walls"] * 24),
            "floors": 1,
            "rooms": rooms,
        },
    }
    proposal = generate_project(project_payload)

    room_targets = proposal.get("proposal", {}).get("room_targets", [])
    layout_payload = {
        "project_id": project_id,
        "layout": {
            "project_id": project_id,
            "rooms": [
                {
                    "type": str(room.get("type") or "multiuse"),
                    "area": _safe_number(room.get("target_area"), 12),
                }
                for room in room_targets
            ],
        },
        "constraints": {f"min_{room['type']}": room.get("target_area", 12) for room in room_targets if room.get("type")},
        "goals": {
            "compactness": 0.8,
            "circulation": 0.75,
            "daylight": 0.7 if counts["windows"] > 0 else 0.45,
        },
    }
    optimized_layout = optimize_floorplan(layout_payload)

    issues: List[Dict[str, Any]] = []
    suggestions: List[Dict[str, Any]] = []

    if counts["doors"] == 0:
        issues.append(
            {
                "id": f"AI_ISSUE_{project_id}_DOORS",
                "title": "Modelo sem portas detectadas",
                "severity": "medium",
                "discipline": "ai",
                "description": "O snapshot atual nao apresenta portas. Revisar a abertura do modelo importado antes de publicar.",
                "target_element_id": None,
            }
        )
    if counts["windows"] == 0:
        issues.append(
            {
                "id": f"AI_ISSUE_{project_id}_WINDOWS",
                "title": "Modelo sem janelas detectadas",
                "severity": "medium",
                "discipline": "ai",
                "description": "Nao foram encontradas janelas no snapshot atual; o fluxo AI considera isso um risco para ventilacao e daylight.",
                "target_element_id": None,
            }
        )
    if counts["slabs"] == 0:
        issues.append(
            {
                "id": f"AI_ISSUE_{project_id}_SLABS",
                "title": "Modelo sem lajes detectadas",
                "severity": "high",
                "discipline": "ai",
                "description": "Nao foi identificada nenhuma laje no snapshot Vesta carregado a partir do IFC.",
                "target_element_id": None,
            }
        )

    for index, wall in enumerate(snapshot["walls"][:3]):
        length = _wall_length(wall)
        if length < 3.2:
            issue_id = f"AI_ISSUE_{project_id}_WALL_{index + 1}"
            issues.append(
                {
                    "id": issue_id,
                    "title": "Parede curta para layout base",
                    "severity": "medium",
                    "discipline": "ai",
                    "description": f"Parede {wall.get('id')} com comprimento {length:.2f} m abaixo do alvo minimo de 3.20 m.",
                    "target_element_id": wall.get("id"),
                    "current_length_m": round(length, 3),
                    "target_length_m": 3.2,
                }
            )
            suggestions.append(
                {
                    "id": f"AI_SUGGESTION_{project_id}_WALL_{index + 1}",
                    "title": "Alinhar e estender parede",
                    "kind": "update_wall",
                    "target_element_id": wall.get("id"),
                    "reason": "Aplicacao segura usando o endpoint canonico /vesta/walls/update.",
                    "apply_payload": _build_wall_update_payload(wall, 3.2),
                    "related_issue_id": issue_id,
                }
            )

    if not suggestions and snapshot["walls"]:
        first_wall = snapshot["walls"][0]
        suggestions.append(
            {
                "id": f"AI_SUGGESTION_{project_id}_GRID",
                "title": "Reaplicar snapping parametrico na primeira parede",
                "kind": "update_wall",
                "target_element_id": first_wall.get("id"),
                "reason": "Nenhuma parede curta foi encontrada; aplicar snapping mantem o modelo coerente e rastreavel.",
                "apply_payload": _build_wall_update_payload(first_wall, max(_wall_length(first_wall), 3.2)),
                "related_issue_id": None,
            }
        )

    if optimized_layout.get("score", 0.0) < 0.7:
        issues.append(
            {
                "id": f"AI_ISSUE_{project_id}_LAYOUT",
                "title": "Score de layout abaixo do desejado",
                "severity": "low",
                "discipline": "ai",
                "description": f"O layout sintetizado pelo workflow AI ficou com score {optimized_layout.get('score', 0.0):.3f}.",
                "target_element_id": None,
            }
        )

    athena_recommendations = _safe_list(athena_results.get("design_recommendations"))
    warnings = list(proposal.get("warnings", [])) + list(optimized_layout.get("warnings", []))
    warnings.extend([str(item) for item in athena_recommendations[:3]])

    return {
        "project_id": project_id,
        "import_id": normalized["import_id"],
        "scene_overview": counts,
        "project_proposal": proposal,
        "optimized_layout": optimized_layout,
        "issues": issues,
        "suggestions": suggestions,
        "warnings": warnings,
        "athena_highlights": athena_recommendations[:3],
        "summary": {
            "issue_count": len(issues),
            "suggestion_count": len(suggestions),
            "layout_score": optimized_layout.get("score", 0.0),
            "actionable_suggestions": sum(1 for suggestion in suggestions if suggestion.get("apply_payload")),
        },
    }


@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(inp: SubmitJobIn):
    """Submit a new job to the queue."""
    job_id = str(uuid.uuid4())

    # Base job metadata
    job: Dict[str, Any] = {
        "job_id": job_id,
        "status": JOB_STATUS_QUEUED,
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
        "kind": inp.kind,
    }

    write_job(ENGINE_NAME, job_id, job, status=JOB_STATUS_QUEUED)
    if inp.kind == "ai_review":
        results = _build_ai_review_results(inp.data)
        job.update(
            {
                "status": JOB_STATUS_DONE,
                "updated_at": _now_iso(),
                "message": "AI review completed successfully",
                "progress": 100.0,
                "results": results,
                "manifest": {
                    "issue_count": results["summary"]["issue_count"],
                    "suggestion_count": results["summary"]["suggestion_count"],
                    "layout_score": results["summary"]["layout_score"],
                },
            }
        )
        write_job(ENGINE_NAME, job_id, job, status=JOB_STATUS_DONE)
    log(f"[{ENGINE_NAME.upper()}] queued job: {job_id}")
    return {"ok": True, "job_id": job_id, "ts": _now_iso()}


@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
async def get_job(job_id: str):
    """Get job status by ID."""
    result = find_job(ENGINE_NAME, job_id)
    if result is None:
        raise HTTPException(status_code=404, detail="job not found")
    status, path, job = result
    job["status"] = status
    if status != JOB_STATUS_DONE:
        job.pop("manifest", None)
    return job


@app.get(f"/{ENGINE_NAME}/jobs/queue")
async def get_queue():
    """List currently queued jobs."""
    queued = _list_queued_jobs()
    return {"queued_jobs": queued, "count": len(queued), "ts": _now_iso()}


# ====================================================================
# Engine-specific routes (add below this marker)
# ====================================================================
# ROUTES


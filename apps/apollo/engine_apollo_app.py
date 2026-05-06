"""Apollo Engine - Rendering Engine."""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional
import os
import json
import uuid
from pathlib import Path
from datetime import datetime
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Import shared utilities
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

# === ENGINE CONFIGURATION ===
ENGINE_NAME = "apollo"
VERSION = "1.0.0"
ENGINE_DESCRIPTION = "High-quality rendering and visualization engine"

# Resolved paths
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)

# Pydantic models
class RenderRequest(BaseModel):
    """Request for rendering."""
    scene_data: Dict[str, Any]  # 3D scene data
    camera_settings: Dict[str, Any]  # Camera position, angle, etc.
    lighting_setup: List[Dict[str, Any]] = []  # Lighting configuration
    render_settings: Dict[str, Any] = {
        "resolution": [1920, 1080],
        "samples": 128,
        "format": "png"
    }  # Render parameters
    materials: List[Dict[str, Any]] = []  # Material definitions

class RenderResponse(BaseModel):
    """Response from rendering."""
    job_id: str
    status: str
    estimated_time_seconds: int

# FastAPI app
app = FastAPI(
    title="Aurion Apollo Engine",
    version=VERSION,
    description="High-quality rendering and visualization for BIM models"
)

async def startup_event():
    """Initialize job status directories on startup."""
    ensure_dirs(ENGINE_DIR)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await startup_event()
    yield


app.router.lifespan_context = lifespan

# ------------------------------------------------------------------------------
# Standard Endpoints
# ------------------------------------------------------------------------------

@app.get(f"/{ENGINE_NAME}/health")
def health():
    """Engine health check."""
    return {
        "status": "ok",
        "engine": ENGINE_NAME,
        "version": VERSION,
        "description": ENGINE_DESCRIPTION,
        "ts": _now_iso()
    }

@app.get(f"/{ENGINE_NAME}/capabilities")
def capabilities():
    """Engine capabilities and supported operations."""
    return {
        "service": f"engine_{ENGINE_NAME}",
        "version": VERSION,
        "description": ENGINE_DESCRIPTION,
        "ts": _now_iso(),
        "routes": [
            f"/{ENGINE_NAME}/health (GET)",
            f"/{ENGINE_NAME}/capabilities (GET)",
            f"/{ENGINE_NAME}/jobs/submit (POST)",
            f"/{ENGINE_NAME}/jobs/{{job_id}} (GET)",
            f"/{ENGINE_NAME}/jobs/queue (GET)",
            f"/{ENGINE_NAME}/artifacts/{{filename}} (GET)",
        ],
        "supported_formats": ["png", "jpg", "tiff", "exr", "hdr"],
        "supported_resolutions": ["720p", "1080p", "4K", "8K"],
        "max_samples": 4096,
        "supported_lighting": ["natural", "artificial", "studio", "hdr_environment"],
        "features": ["ray_tracing", "global_illumination", "depth_of_field", "motion_blur"]
    }

@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(request: RenderRequest, background_tasks: BackgroundTasks):
    """Submit rendering job."""
    try:
        job_id = str(uuid.uuid4())

        # Create job record
        job_data = {
            "job_id": job_id,
            "engine": ENGINE_NAME,
            "status": JOB_STATUS_QUEUED,
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
            "request": request.model_dump(),
            "progress": 0.0,
            "message": "Job queued for rendering"
        }

        # Save job
        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_QUEUED)

        # Start background processing
        background_tasks.add_task(process_render, job_id, request)

        return RenderResponse(
            job_id=job_id,
            status=JOB_STATUS_QUEUED,
            estimated_time_seconds=240  # 4 minutes estimate
        )

    except Exception as e:
        log(f"[APOLLO] Error submitting job: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
def get_job_status(job_id: str):
    """Get job status and results."""
    # Compatibility guard: preserve /jobs/queue even when dynamic route matches first.
    if job_id == "queue":
        return list_jobs()
    try:
        result = find_job(ENGINE_NAME, job_id)
        if not result:
            raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

        status, job_path, job_data = result
        return {
            "job_id": job_id,
            "status": status,
            "created_at": job_data.get("created_at"),
            "updated_at": job_data.get("updated_at"),
            "progress": job_data.get("progress", 0.0),
            "message": job_data.get("message", ""),
            "results": job_data.get("results", {}),
            "artifacts": job_data.get("artifacts", [])
        }

    except HTTPException:
        raise
    except Exception as e:
        log(f"[APOLLO] Error getting job status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get(f"/{ENGINE_NAME}/jobs/queue")
def list_jobs(status: Optional[str] = None, limit: int = 50):
    """List jobs with optional status filter."""
    try:
        jobs = []

        # Check all status directories
        status_dirs = [JOB_STATUS_QUEUED, JOB_STATUS_RUNNING, JOB_STATUS_DONE, JOB_STATUS_FAILED]
        if status:
            status_dirs = [status] if status in status_dirs else []

        for status_dir in status_dirs:
            status_path = jobs_dir(ENGINE_NAME, status_dir)
            if status_path.exists():
                for job_file in status_path.glob("*.json"):
                    try:
                        with open(job_file, 'r') as f:
                            job_data = json.load(f)
                        jobs.append({
                            "job_id": job_data["job_id"],
                            "status": status_dir,
                            "created_at": job_data.get("created_at"),
                            "message": job_data.get("message", "")
                        })
                    except Exception as e:
                        log(f"[APOLLO] Error reading job file {job_file}: {e}")

        # Sort by creation time, most recent first
        jobs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return {"jobs": jobs[:limit]}

    except Exception as e:
        log(f"[APOLLO] Error listing jobs: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get(f"/{ENGINE_NAME}/artifacts/{{filename}}")
def get_artifact(filename: str):
    """Download job artifacts."""
    try:
        artifact_path = ARTIFACTS_DIR / filename
        if not artifact_path.exists():
            raise HTTPException(status_code=404, detail=f"Artifact {filename} not found")

        return FileResponse(
            path=artifact_path,
            filename=filename,
            media_type='application/octet-stream'
        )

    except HTTPException:
        raise
    except Exception as e:
        log(f"[APOLLO] Error serving artifact: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ------------------------------------------------------------------------------
# Engine-Specific Processing Logic
# ------------------------------------------------------------------------------

def process_render(job_id: str, request: RenderRequest):
    """Process rendering job."""
    try:
        # Update job status to running
        result = find_job(ENGINE_NAME, job_id)
        if not result:
            log(f"[APOLLO] Job {job_id} not found")
            return

        status, job_path, job_data = result
        job_data["status"] = JOB_STATUS_RUNNING
        job_data["updated_at"] = _now_iso()
        job_data["progress"] = 5.0
        job_data["message"] = "Initializing render engine"

        # Move to running directory
        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_RUNNING)

        # Simulate rendering steps
        steps = [
            (15.0, "Loading scene geometry"),
            (25.0, "Setting up camera and lighting"),
            (40.0, "Applying materials and textures"),
            (60.0, "Rendering with ray tracing"),
            (85.0, "Applying post-processing effects"),
            (95.0, "Finalizing output")
        ]

        results = {
            "resolution": request.render_settings.get("resolution", [1920, 1080]),
            "samples": request.render_settings.get("samples", 128),
            "format": request.render_settings.get("format", "png"),
            "render_time_seconds": 187.3,
            "peak_memory_mb": 2048,
            "lighting_setup": len(request.lighting_setup),
            "materials_applied": len(request.materials),
            "render_quality": "production",
            "warnings": []
        }

        artifacts = []

        for progress, message in steps:
            job_data["progress"] = progress
            job_data["message"] = message
            job_data["updated_at"] = _now_iso()
            write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_RUNNING)

            # Simulate processing time
            import time
            time.sleep(0.4)

        # Generate render output
        render_report = {
            "job_id": job_id,
            "timestamp": _now_iso(),
            "results": results,
            "input_summary": {
                "scene_elements": len(request.scene_data.get("elements", [])),
                "camera_settings": request.camera_settings,
                "lighting_count": len(request.lighting_setup),
                "materials_count": len(request.materials),
                "render_settings": request.render_settings
            }
        }

        # Save render report
        report_filename = f"render_report_{job_id}.json"
        report_path = ARTIFACTS_DIR / report_filename
        with open(report_path, 'w') as f:
            json.dump(render_report, f, indent=2)

        artifacts.append(report_filename)

        # Generate mock render output file
        render_filename = f"render_output_{job_id}.{request.render_settings.get('format', 'png')}"
        render_path = ARTIFACTS_DIR / render_filename

        # Create a mock render metadata file (in real implementation, this would be the actual image)
        render_metadata = {
            "render_id": job_id,
            "generated_at": _now_iso(),
            "resolution": request.render_settings.get("resolution", [1920, 1080]),
            "format": request.render_settings.get("format", "png"),
            "file_size_bytes": 2048576,  # Mock 2MB file
            "render_stats": {
                "samples": request.render_settings.get("samples", 128),
                "render_time": "3m 7.3s",
                "peak_memory": "2.0 GB"
            }
        }

        with open(render_path, 'w') as f:
            json.dump(render_metadata, f, indent=2)

        artifacts.append(render_filename)

        # Complete job
        job_data["status"] = JOB_STATUS_DONE
        job_data["progress"] = 100.0
        job_data["message"] = "Rendering completed successfully"
        job_data["results"] = results
        job_data["artifacts"] = artifacts
        job_data["updated_at"] = _now_iso()

        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_DONE)

        log(f"[APOLLO] Completed rendering job {job_id}")

    except Exception as e:
        log(f"[APOLLO] Error processing job {job_id}: {e}")

        # Mark job as failed
        try:
            result = find_job(ENGINE_NAME, job_id)
            if result:
                status, job_path, job_data = result
                job_data["status"] = JOB_STATUS_FAILED
                job_data["message"] = f"Rendering failed: {str(e)}"
                job_data["updated_at"] = _now_iso()
                write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_FAILED)
        except Exception as fail_e:
            log(f"[APOLLO] Error marking job {job_id} as failed: {fail_e}")


"""Hephaestus Engine - Construction Detailing Engine."""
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
ENGINE_NAME = "hephaestus"
VERSION = "1.0.0"
ENGINE_DESCRIPTION = "Construction detailing and documentation engine"

# Resolved paths
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)

# Pydantic models
class ConstructionDetailingRequest(BaseModel):
    """Request for construction detailing."""
    model_data: Dict[str, Any]  # BIM model data
    detail_types: List[str] = ["plans", "sections", "elevations"]  # Types of details to generate
    scale: str = "1:100"  # Drawing scale
    format: str = "pdf"  # Output format
    include_dimensions: bool = True
    include_annotations: bool = True

class ConstructionDetailingResponse(BaseModel):
    """Response from construction detailing."""
    job_id: str
    status: str
    estimated_time_seconds: int

# FastAPI app
app = FastAPI(
    title="Aurion Hephaestus Engine",
    version=VERSION,
    description="Construction detailing and documentation for BIM models"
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
        "supported_detail_types": ["plans", "sections", "elevations", "details", "schedules"],
        "supported_scales": ["1:50", "1:100", "1:200", "1:500"],
        "supported_formats": ["pdf", "dwg", "svg", "png"],
        "max_model_size_mb": 200,
        "features": ["automatic_dimensioning", "annotation_generation", "material_schedules"]
    }

@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(request: ConstructionDetailingRequest, background_tasks: BackgroundTasks):
    """Submit construction detailing job."""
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
            "message": "Job queued for construction detailing"
        }

        # Save job
        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_QUEUED)

        # Start background processing
        background_tasks.add_task(process_construction_detailing, job_id, request)

        return ConstructionDetailingResponse(
            job_id=job_id,
            status=JOB_STATUS_QUEUED,
            estimated_time_seconds=180  # 3 minutes estimate
        )

    except Exception as e:
        log(f"[HEPHAESTUS] Error submitting job: {e}")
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
        log(f"[HEPHAESTUS] Error getting job status: {e}")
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
                        log(f"[HEPHAESTUS] Error reading job file {job_file}: {e}")

        # Sort by creation time, most recent first
        jobs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return {"jobs": jobs[:limit]}

    except Exception as e:
        log(f"[HEPHAESTUS] Error listing jobs: {e}")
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
        log(f"[HEPHAESTUS] Error serving artifact: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ------------------------------------------------------------------------------
# Engine-Specific Processing Logic
# ------------------------------------------------------------------------------

def process_construction_detailing(job_id: str, request: ConstructionDetailingRequest):
    """Process construction detailing job."""
    try:
        # Update job status to running
        result = find_job(ENGINE_NAME, job_id)
        if not result:
            log(f"[HEPHAESTUS] Job {job_id} not found")
            return

        status, job_path, job_data = result
        job_data["status"] = JOB_STATUS_RUNNING
        job_data["updated_at"] = _now_iso()
        job_data["progress"] = 10.0
        job_data["message"] = "Starting construction detailing"

        # Move to running directory
        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_RUNNING)

        # Simulate detailing steps
        steps = [
            (20.0, "Analyzing model geometry"),
            (40.0, "Generating floor plans"),
            (60.0, "Creating sections and elevations"),
            (80.0, "Adding dimensions and annotations"),
            (95.0, "Exporting drawings")
        ]

        results = {
            "detail_types_generated": request.detail_types,
            "scale": request.scale,
            "format": request.format,
            "sheets_generated": len(request.detail_types),
            "total_dimensions": 247,
            "total_annotations": 89,
            "material_schedule_items": 34,
            "warnings": ["Some elements may need manual adjustment"]
        }

        artifacts = []

        for progress, message in steps:
            job_data["progress"] = progress
            job_data["message"] = message
            job_data["updated_at"] = _now_iso()
            write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_RUNNING)

            # Simulate processing time
            import time
            time.sleep(0.3)

        # Generate artifacts
        detailing_report = {
            "job_id": job_id,
            "timestamp": _now_iso(),
            "results": results,
            "input_summary": {
                "detail_types": request.detail_types,
                "scale": request.scale,
                "format": request.format,
                "include_dimensions": request.include_dimensions,
                "include_annotations": request.include_annotations
            }
        }

        # Save detailing report
        report_filename = f"detailing_report_{job_id}.json"
        report_path = ARTIFACTS_DIR / report_filename
        with open(report_path, 'w') as f:
            json.dump(detailing_report, f, indent=2)

        artifacts.append(report_filename)

        # Generate mock drawing files (in real implementation, these would be actual CAD files)
        for detail_type in request.detail_types:
            drawing_filename = f"{detail_type}_{request.scale.replace(':', '_')}_{job_id}.{request.format}"
            drawing_path = ARTIFACTS_DIR / drawing_filename

            # Create a mock file with metadata
            mock_content = {
                "drawing_type": detail_type,
                "scale": request.scale,
                "format": request.format,
                "generated_at": _now_iso(),
                "elements_count": 156,
                "dimensions_count": 42
            }

            with open(drawing_path, 'w') as f:
                json.dump(mock_content, f, indent=2)

            artifacts.append(drawing_filename)

        # Complete job
        job_data["status"] = JOB_STATUS_DONE
        job_data["progress"] = 100.0
        job_data["message"] = "Construction detailing completed successfully"
        job_data["results"] = results
        job_data["artifacts"] = artifacts
        job_data["updated_at"] = _now_iso()

        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_DONE)

        log(f"[HEPHAESTUS] Completed construction detailing job {job_id}")

    except Exception as e:
        log(f"[HEPHAESTUS] Error processing job {job_id}: {e}")

        # Mark job as failed
        try:
            result = find_job(ENGINE_NAME, job_id)
            if result:
                status, job_path, job_data = result
                job_data["status"] = JOB_STATUS_FAILED
                job_data["message"] = f"Detailing failed: {str(e)}"
                job_data["updated_at"] = _now_iso()
                write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_FAILED)
        except Exception as fail_e:
            log(f"[HEPHAESTUS] Error marking job {job_id} as failed: {fail_e}")

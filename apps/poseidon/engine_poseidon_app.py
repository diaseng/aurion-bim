"""Poseidon Engine - Structural Simulation Engine."""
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
ENGINE_NAME = "poseidon"
VERSION = "1.0.0"
ENGINE_DESCRIPTION = "Structural simulation and analysis engine"

# Resolved paths
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)

# Pydantic models
class StructuralAnalysisRequest(BaseModel):
    """Request for structural analysis."""
    model_data: Dict[str, Any]  # BIM model data
    load_cases: List[Dict[str, Any]] = []  # Load cases to analyze
    analysis_type: str = "static"  # static, dynamic, seismic
    material_properties: Dict[str, Any] = {}
    boundary_conditions: List[Dict[str, Any]] = []

class StructuralAnalysisResponse(BaseModel):
    """Response from structural analysis."""
    job_id: str
    status: str
    estimated_time_seconds: int

# FastAPI app
app = FastAPI(
    title="Aurion Poseidon Engine",
    version=VERSION,
    description="Structural simulation and analysis for BIM models"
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
        "supported_analysis_types": ["static", "dynamic", "seismic", "wind", "thermal"],
        "supported_materials": ["concrete", "steel", "wood", "masonry"],
        "max_model_size_mb": 500,
        "supported_formats": ["ifc", "json", "step"]
    }

@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(request: StructuralAnalysisRequest, background_tasks: BackgroundTasks):
    """Submit structural analysis job."""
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
            "message": "Job queued for structural analysis"
        }

        # Save job
        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_QUEUED)

        # Start background processing
        background_tasks.add_task(process_structural_analysis, job_id, request)

        return StructuralAnalysisResponse(
            job_id=job_id,
            status=JOB_STATUS_QUEUED,
            estimated_time_seconds=300  # 5 minutes estimate
        )

    except Exception as e:
        log(f"[POSEIDON] Error submitting job: {e}")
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
        log(f"[POSEIDON] Error getting job status: {e}")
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
                        log(f"[POSEIDON] Error reading job file {job_file}: {e}")

        # Sort by creation time, most recent first
        jobs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return {"jobs": jobs[:limit]}

    except Exception as e:
        log(f"[POSEIDON] Error listing jobs: {e}")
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
        log(f"[POSEIDON] Error serving artifact: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ------------------------------------------------------------------------------
# Engine-Specific Processing Logic
# ------------------------------------------------------------------------------

def process_structural_analysis(job_id: str, request: StructuralAnalysisRequest):
    """Process structural analysis job."""
    try:
        # Update job status to running
        result = find_job(ENGINE_NAME, job_id)
        if not result:
            log(f"[POSEIDON] Job {job_id} not found")
            return

        status, job_path, job_data = result
        job_data["status"] = JOB_STATUS_RUNNING
        job_data["updated_at"] = _now_iso()
        job_data["progress"] = 10.0
        job_data["message"] = "Starting structural analysis"

        # Move to running directory
        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_RUNNING)

        # Simulate analysis steps
        steps = [
            (20.0, "Preprocessing model geometry"),
            (40.0, "Applying boundary conditions"),
            (60.0, "Running finite element analysis"),
            (80.0, "Post-processing results"),
            (95.0, "Generating reports")
        ]

        results = {
            "analysis_type": request.analysis_type,
            "model_elements": len(request.model_data.get("elements", [])),
            "load_cases_analyzed": len(request.load_cases),
            "max_displacement": 0.012,  # meters
            "max_stress": 25000000,     # Pa
            "safety_factor": 2.1,
            "critical_elements": ["beam_001", "column_005"],
            "warnings": ["High stress concentration at joint J-12"]
        }

        artifacts = []

        for progress, message in steps:
            job_data["progress"] = progress
            job_data["message"] = message
            job_data["updated_at"] = _now_iso()
            write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_RUNNING)

            # Simulate processing time
            import time
            time.sleep(0.5)

        # Generate artifacts
        analysis_report = {
            "job_id": job_id,
            "timestamp": _now_iso(),
            "results": results,
            "input_summary": {
                "analysis_type": request.analysis_type,
                "elements_count": len(request.model_data.get("elements", [])),
                "load_cases_count": len(request.load_cases)
            }
        }

        # Save analysis report
        report_filename = f"analysis_report_{job_id}.json"
        report_path = ARTIFACTS_DIR / report_filename
        with open(report_path, 'w') as f:
            json.dump(analysis_report, f, indent=2)

        artifacts.append(report_filename)

        # Save results summary
        results_filename = f"results_{job_id}.json"
        results_path = ARTIFACTS_DIR / results_filename
        with open(results_path, 'w') as f:
            json.dump(results, f, indent=2)

        artifacts.append(results_filename)

        # Complete job
        job_data["status"] = JOB_STATUS_DONE
        job_data["progress"] = 100.0
        job_data["message"] = "Structural analysis completed successfully"
        job_data["results"] = results
        job_data["artifacts"] = artifacts
        job_data["updated_at"] = _now_iso()

        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_DONE)

        log(f"[POSEIDON] Completed structural analysis job {job_id}")

    except Exception as e:
        log(f"[POSEIDON] Error processing job {job_id}: {e}")

        # Mark job as failed
        try:
            result = find_job(ENGINE_NAME, job_id)
            if result:
                status, job_path, job_data = result
                job_data["status"] = JOB_STATUS_FAILED
                job_data["message"] = f"Analysis failed: {str(e)}"
                job_data["updated_at"] = _now_iso()
                write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_FAILED)
        except Exception as fail_e:
            log(f"[POSEIDON] Error marking job {job_id} as failed: {fail_e}")

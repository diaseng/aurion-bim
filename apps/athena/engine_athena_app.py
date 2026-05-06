"""Athena Engine - AI Design Engine."""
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
ENGINE_NAME = "athena"
VERSION = "1.0.0"
ENGINE_DESCRIPTION = "AI-powered design optimization and generation engine"

# Resolved paths
ENGINE_DIR = engine_root(ENGINE_NAME)
JOBS_ROOT = jobs_root(ENGINE_NAME)
ARTIFACTS_DIR = artifacts_dir(ENGINE_NAME)


def init_dirs() -> None:
    """Ensure job status folders and artifacts dir exist for this engine."""
    ensure_dirs(*[jobs_dir(ENGINE_NAME, status) for status in JOB_STATUSES])
    ensure_dirs(ARTIFACTS_DIR)

# Pydantic models
class AIDesignRequest(BaseModel):
    """Request for AI design optimization."""
    design_problem: str  # Description of the design challenge
    constraints: Dict[str, Any]  # Design constraints and requirements
    objectives: List[str] = ["cost", "performance", "sustainability"]  # Optimization objectives
    model_type: str = "parametric"  # Type of AI model to use
    iterations: int = 100  # Number of design iterations
    population_size: int = 50  # Population size for genetic algorithms

class AIDesignResponse(BaseModel):
    """Response from AI design optimization."""
    job_id: str
    status: str
    estimated_time_seconds: int


for _model in (AIDesignRequest, AIDesignResponse):
    _model.model_rebuild()

# FastAPI app
app = FastAPI(
    title="Aurion Athena Engine",
    version=VERSION,
    description="AI-powered design optimization and generation for BIM models"
)

async def startup_event():
    """Initialize job status directories on startup."""
    init_dirs()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await startup_event()
    yield


app.router.lifespan_context = lifespan


init_dirs()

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
        "supported_model_types": ["parametric", "generative", "optimization", "ml_prediction"],
        "supported_objectives": ["cost", "performance", "sustainability", "aesthetics", "constructability"],
        "supported_algorithms": ["genetic_algorithm", "gradient_descent", "bayesian_optimization", "neural_network"],
        "max_iterations": 1000,
        "max_population_size": 200,
        "features": ["multi-objective_optimization", "constraint_satisfaction", "design_space_exploration"]
    }

@app.post(f"/{ENGINE_NAME}/jobs/submit")
async def submit_job(request: AIDesignRequest, background_tasks: BackgroundTasks):
    """Submit AI design optimization job."""
    try:
        init_dirs()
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
            "message": "Job queued for AI design optimization"
        }

        # Save job
        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_QUEUED)

        # Start background processing
        background_tasks.add_task(process_ai_design, job_id, request)

        return AIDesignResponse(
            job_id=job_id,
            status=JOB_STATUS_QUEUED,
            estimated_time_seconds=300  # 5 minutes estimate
        )

    except Exception as e:
        log(f"[ATHENA] Error submitting job: {e}")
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
        log(f"[ATHENA] Error getting job status: {e}")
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
                        log(f"[ATHENA] Error reading job file {job_file}: {e}")

        # Sort by creation time, most recent first
        jobs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return {"jobs": jobs[:limit]}

    except Exception as e:
        log(f"[ATHENA] Error listing jobs: {e}")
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
        log(f"[ATHENA] Error serving artifact: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ------------------------------------------------------------------------------
# Engine-Specific Processing Logic
# ------------------------------------------------------------------------------

def process_ai_design(job_id: str, request: AIDesignRequest):
    """Process AI design optimization job."""
    try:
        init_dirs()
        # Update job status to running
        result = find_job(ENGINE_NAME, job_id)
        if not result:
            log(f"[ATHENA] Job {job_id} not found")
            return

        status, job_path, job_data = result
        job_data["status"] = JOB_STATUS_RUNNING
        job_data["updated_at"] = _now_iso()
        job_data["progress"] = 5.0
        job_data["message"] = "Initializing AI design optimization"

        # Move to running directory
        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_RUNNING)

        # Simulate AI design optimization steps
        steps = [
            (15.0, "Analyzing design constraints"),
            (30.0, "Setting up optimization algorithm"),
            (50.0, "Running design iterations"),
            (75.0, "Evaluating objective functions"),
            (90.0, "Refining optimal solutions"),
            (98.0, "Generating final design recommendations")
        ]

        # Mock optimization results
        results = {
            "design_problem": request.design_problem,
            "objectives_optimized": request.objectives,
            "algorithm_used": "genetic_algorithm" if request.model_type == "parametric" else "neural_network",
            "iterations_completed": request.iterations,
            "population_size": request.population_size,
            "best_solutions": [
                {
                    "solution_id": "sol_001",
                    "fitness_score": 0.92,
                    "objectives": {
                        "cost": 0.85,
                        "performance": 0.94,
                        "sustainability": 0.89
                    },
                    "parameters": {
                        "material_thickness": 0.15,
                        "structural_members": 24,
                        "connection_type": "bolted"
                    }
                },
                {
                    "solution_id": "sol_002",
                    "fitness_score": 0.89,
                    "objectives": {
                        "cost": 0.82,
                        "performance": 0.91,
                        "sustainability": 0.92
                    },
                    "parameters": {
                        "material_thickness": 0.18,
                        "structural_members": 22,
                        "connection_type": "welded"
                    }
                }
            ],
            "convergence_metrics": {
                "final_fitness": 0.92,
                "improvement_rate": 0.034,
                "computation_time_seconds": 245.7
            },
            "design_recommendations": [
                "Consider using lighter materials for cost optimization",
                "Structural performance can be improved with additional bracing",
                "Sustainability score indicates good material recycling potential"
            ]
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

        # Generate optimization report
        optimization_report = {
            "job_id": job_id,
            "timestamp": _now_iso(),
            "results": results,
            "input_summary": {
                "design_problem": request.design_problem,
                "objectives": request.objectives,
                "model_type": request.model_type,
                "iterations": request.iterations,
                "population_size": request.population_size
            }
        }

        # Save optimization report
        report_filename = f"ai_design_report_{job_id}.json"
        report_path = ARTIFACTS_DIR / report_filename
        with open(report_path, 'w') as f:
            json.dump(optimization_report, f, indent=2)

        artifacts.append(report_filename)

        # Generate design alternatives file
        alternatives_filename = f"design_alternatives_{job_id}.json"
        alternatives_path = ARTIFACTS_DIR / alternatives_filename

        alternatives_data = {
            "job_id": job_id,
            "generated_at": _now_iso(),
            "alternatives": results["best_solutions"],
            "optimization_summary": {
                "total_alternatives": len(results["best_solutions"]),
                "best_fitness": max(sol["fitness_score"] for sol in results["best_solutions"]),
                "average_fitness": sum(sol["fitness_score"] for sol in results["best_solutions"]) / len(results["best_solutions"])
            }
        }

        with open(alternatives_path, 'w') as f:
            json.dump(alternatives_data, f, indent=2)

        artifacts.append(alternatives_filename)

        # Complete job
        job_data["status"] = JOB_STATUS_DONE
        job_data["progress"] = 100.0
        job_data["message"] = "AI design optimization completed successfully"
        job_data["results"] = results
        job_data["artifacts"] = artifacts
        job_data["updated_at"] = _now_iso()

        write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_DONE)

        log(f"[ATHENA] Completed AI design optimization job {job_id}")

    except Exception as e:
        log(f"[ATHENA] Error processing job {job_id}: {e}")

        # Mark job as failed
        try:
            result = find_job(ENGINE_NAME, job_id)
            if result:
                status, job_path, job_data = result
                job_data["status"] = JOB_STATUS_FAILED
                job_data["message"] = f"AI design optimization failed: {str(e)}"
                job_data["updated_at"] = _now_iso()
                write_job(ENGINE_NAME, job_id, job_data, JOB_STATUS_FAILED)
        except Exception as fail_e:
            log(f"[ATHENA] Error marking job {job_id} as failed: {fail_e}")

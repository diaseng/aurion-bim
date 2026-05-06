"""
Aurion Engine Template v2.0

Standardized template for all Aurion engines with SaaS support.
All new engines should follow this pattern.

Features:
- Tenant isolation
- Standardized endpoints (health, capabilities, jobs, artifacts)
- Audit logging
- Error handling
- Configuration management
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
import os
import json
import uuid
from pathlib import Path
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# Import SaaS components
from apps.core.tenants import (
    get_tenant_engine_dir,
    get_tenant_jobs_dir,
    get_tenant_artifacts_dir
)
from apps.middleware.tenant_middleware import get_tenant_id_from_scope

# Engine configuration - override these in your engine
ENGINE_NAME = "template_engine"
ENGINE_VERSION = "2.0.0"
ENGINE_DESCRIPTION = "Template engine following Aurion SaaS standards"

# Job status constants
JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_DONE = "done"
JOB_STATUS_FAILED = "failed"
JOB_STATUSES = (JOB_STATUS_QUEUED, JOB_STATUS_RUNNING, JOB_STATUS_DONE, JOB_STATUS_FAILED)

# Pydantic models
class JobRequest(BaseModel):
    """Standard job request model."""
    parameters: Dict[str, Any] = {}
    priority: int = 1
    callback_url: Optional[str] = None

class JobStatus(BaseModel):
    """Standard job status model."""
    job_id: str
    status: str
    created_at: str
    updated_at: str
    progress: Optional[float] = None
    message: Optional[str] = None
    result: Optional[Dict[str, Any]] = None

class EngineCapabilities(BaseModel):
    """Standard engine capabilities model."""
    name: str
    version: str
    description: str
    endpoints: List[str]
    supported_formats: List[str] = []
    max_file_size_mb: Optional[int] = None
    rate_limit_per_minute: Optional[int] = None

# FastAPI app
app = FastAPI(
    title=f"Aurion {ENGINE_NAME.title()} Engine",
    version=ENGINE_VERSION,
    description=ENGINE_DESCRIPTION
)

# ------------------------------------------------------------------------------
# Utility Functions
# ------------------------------------------------------------------------------

def get_tenant_id(request) -> str:
    """Get tenant ID from request scope."""
    tenant_id = get_tenant_id_from_scope(request.scope)
    if not tenant_id:
        raise HTTPException(status_code=401, detail="Tenant context required")
    return tenant_id

def get_engine_dirs(tenant_id: str):
    """Get tenant-specific engine directories."""
    engine_dir = get_tenant_engine_dir(tenant_id, ENGINE_NAME)
    jobs_dir = get_tenant_jobs_dir(tenant_id, ENGINE_NAME)
    artifacts_dir = get_tenant_artifacts_dir(tenant_id, ENGINE_NAME)

    # Ensure directories exist
    for d in [engine_dir, jobs_dir, artifacts_dir]:
        d.mkdir(parents=True, exist_ok=True)

    return {
        "engine": engine_dir,
        "jobs": jobs_dir,
        "artifacts": artifacts_dir
    }

def create_job_record(job_id: str, tenant_id: str, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Create a standard job record."""
    now = datetime.now().isoformat()
    return {
        "job_id": job_id,
        "tenant_id": tenant_id,
        "engine": ENGINE_NAME,
        "status": JOB_STATUS_QUEUED,
        "created_at": now,
        "updated_at": now,
        "parameters": parameters,
        "progress": 0.0,
        "message": "Job queued"
    }

def update_job_status(job_id: str, tenant_id: str, status: str, **updates) -> None:
    """Update job status and save to file."""
    dirs = get_engine_dirs(tenant_id)
    job_file = dirs["jobs"] / f"{job_id}.json"

    if not job_file.exists():
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")

    # Load current job
    with open(job_file, 'r') as f:
        job = json.load(f)

    # Update fields
    job["status"] = status
    job["updated_at"] = datetime.now().isoformat()

    for key, value in updates.items():
        job[key] = value

    # Save updated job
    with open(job_file, 'w') as f:
        json.dump(job, f, indent=2)

# ------------------------------------------------------------------------------
# Standard Endpoints
# ------------------------------------------------------------------------------

@app.get(f"/{ENGINE_NAME}/health")
def health():
    """Engine health check."""
    return {
        "status": "ok",
        "engine": ENGINE_NAME,
        "version": ENGINE_VERSION,
        "ts": datetime.now().isoformat()
    }

@app.get(f"/{ENGINE_NAME}/capabilities")
def capabilities():
    """Engine capabilities and supported operations."""
    return EngineCapabilities(
        name=ENGINE_NAME,
        version=ENGINE_VERSION,
        description=ENGINE_DESCRIPTION,
        endpoints=[
            f"/{ENGINE_NAME}/health",
            f"/{ENGINE_NAME}/capabilities",
            f"/{ENGINE_NAME}/jobs",
            f"/{ENGINE_NAME}/jobs/{{job_id}}",
            f"/{ENGINE_NAME}/artifacts/{{filename}}"
        ],
        supported_formats=[],  # Override in your engine
        max_file_size_mb=100,  # Override in your engine
        rate_limit_per_minute=60  # Override in your engine
    ).model_dump()

@app.post(f"/{ENGINE_NAME}/jobs")
def submit_job(request: JobRequest):
    """Submit a new job for processing."""
    # This is a template - override in your engine
    raise HTTPException(status_code=501, detail="Job submission not implemented in template")

@app.get(f"/{ENGINE_NAME}/jobs/{{job_id}}")
def get_job_status(job_id: str):
    """Get job status and results."""
    # This would be implemented in your engine
    raise HTTPException(status_code=501, detail="Job status not implemented in template")

@app.get(f"/{ENGINE_NAME}/jobs")
def list_jobs(status: Optional[str] = None, limit: int = 50):
    """List jobs with optional status filter."""
    # This would be implemented in your engine
    raise HTTPException(status_code=501, detail="Job listing not implemented in template")

@app.get(f"/{ENGINE_NAME}/artifacts/{{filename}}")
def get_artifact(filename: str):
    """Download job artifacts."""
    # This would be implemented in your engine
    raise HTTPException(status_code=501, detail="Artifact download not implemented in template")

# ------------------------------------------------------------------------------
# Template Instructions
# ------------------------------------------------------------------------------

"""
To create a new engine using this template:

1. Copy this file to apps/your_engine/engine_your_engine_app.py
2. Update the configuration constants at the top:
   - ENGINE_NAME = "your_engine"
   - ENGINE_VERSION = "1.0.0"
   - ENGINE_DESCRIPTION = "Description of your engine"

3. Implement the job processing logic by overriding:
   - submit_job() - Create job record and start processing
   - get_job_status() - Return job status and results
   - list_jobs() - Return list of jobs
   - get_artifact() - Serve job artifacts

4. Add engine-specific endpoints as needed
5. Update capabilities() to reflect your engine's features

Example implementation:

@app.post(f"/{ENGINE_NAME}/jobs")
def submit_job(request: JobRequest, tenant_id: str = Depends(get_tenant_id)):
    job_id = str(uuid.uuid4())
    job_record = create_job_record(job_id, tenant_id, request.parameters)

    # Save job record
    dirs = get_engine_dirs(tenant_id)
    job_file = dirs["jobs"] / f"{job_id}.json"
    with open(job_file, 'w') as f:
        json.dump(job_record, f, indent=2)

    # Start background processing (implement your logic here)
    # ...

    return {"job_id": job_id, "status": "queued"}

The template handles tenant isolation, directory management, and standard endpoints.
"""
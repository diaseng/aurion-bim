#!/usr/bin/env python3
"""
Scaffold Generator for Aurion Engine Modules

Usage:
    python scaffold_engine_module.py saturno
    python scaffold_engine_module.py minerva
    
This creates:
    - apps/<module>/engine_<module>_app.py
    - Properly configured with module-specific paths and endpoints
"""

import sys
import os
import re
from pathlib import Path
from typing import Dict, Any


def generate_module_scaffold(module_name: str, base_dir: Path, description: str = None) -> Path:
    """
    Generate a new engine module scaffold.
    
    Args:
        module_name: Name of the module (e.g., "saturno")
        base_dir: Base directory for the workspace (e.g., Path(__file__).parent.parent)
        description: Module description (auto-generated if not provided)
        
    Returns:
        Path to created app file
    """
    module_name = module_name.lower().strip()
    
    # Validate module name
    if not re.match(r'^[a-z][a-z0-9_]*$', module_name):
        raise ValueError(f"Invalid module name: {module_name}. Must be lowercase alphanumeric + underscore")
    
    # Setup module directory
    module_upper = module_name.upper()
    module_caps = module_name.title()
    
    if not description:
        description = f"{module_caps} BIM processing engine module"
    
    # App directory
    app_dir = base_dir / "apps" / module_name
    app_dir.mkdir(parents=True, exist_ok=True)
    
    app_file = app_dir / f"engine_{module_name}_app.py"
    
    # Build module template with careful escaping
    lines = [
        '"""',
        f'Aurion Engine {module_caps}: {description}',
        '',
        'A standardized engine module following the Aurion Engine pattern.',
        'See: ../../libs/common/engine_module_utils.py',
        '"""',
        '',
        'import json',
        'import os',
        'from pathlib import Path',
        'from typing import Any, Dict, List, Optional',
        '',
        'from fastapi import FastAPI, HTTPException',
        'from pydantic import BaseModel, Field',
        '',
        '# Import shared utilities',
        'import sys',
        'sys.path.insert(0, str(Path(__file__).parent.parent.parent / "libs"))',
        'from contextlib import asynccontextmanager',
        'from common.engine_module_utils import (',
        '    _read_json, _write_json, _list_items, _find_item, _upsert_item, _delete_item,',
        '    _write_job, _read_job,',
        '    now_iso, generate_job_id, ensure_module_dirs,',
        '    ListResponse, CreateResponse, UpdateResponse, DeleteResponse,',
        '    HealthResponse, InfoResponse',
        ')',
        '',
        '# =========================================================================',
        '# Configuration',
        '# =========================================================================',
        '',
        f'APP_NAME = "engine_{module_name}"',
        'APP_VERSION = "1.0.0"',
        '',
        'AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))',
        f'MODULE_DIR = ensure_module_dirs("{module_name}", AURION_DATA_DIR)',
        '',
        f'{module_upper}_DIR = MODULE_DIR["data_dir"]',
        'JOBS_DIR = MODULE_DIR["jobs_dir"]',
        'ARTIFACTS_DIR = MODULE_DIR["artifacts_dir"]',
        '',
        '# Entity-specific JSON files',
        f'ITEMS_FILE = {module_upper}_DIR / "items.json"',
        '',
        '# Initialize directories',
        f'for p in ({module_upper}_DIR, JOBS_DIR, ARTIFACTS_DIR):',
        '    p.mkdir(parents=True, exist_ok=True)',
        '',
        '# =========================================================================',
        '# Pydantic Models',
        '# =========================================================================',
        '',
        'class ItemBase(BaseModel):',
        '    """Base model for items in this module."""',
        '    id: str = Field(..., description="Unique identifier")',
        '    ',
        '    class Config:',
        '        json_schema_extra = {"example": {"id": "' + module_name + '_001"}}',
        '',
        '# =========================================================================',
        '# FastAPI Application',
        '# =========================================================================',
        '',
        'app = FastAPI(',
        '    title=f"Aurion Engine {APP_NAME}",',
        '    version=APP_VERSION,',
        f'    description="{description}"',
        ')',
        '',
        '@app.get("/health")',
        'async def health():',
        '    """Health check endpoint."""',
        '    return {"status": "ok", "service": APP_NAME, "ts": now_iso()}',
        '',
        f'@app.get("/{module_name}/health")',
        'async def module_health():',
        '    """Module-specific health check."""',
        '    return {"status": "ok", "service": APP_NAME, "ts": now_iso()}',
        '',
        f'@app.get("/{module_name}/info")',
        'async def module_info():',
        '    """Get module information and capabilities."""',
        '    return {',
        '        "service": APP_NAME,',
        '        "version": APP_VERSION,',
        f'        "data_dir": str({module_upper}_DIR),',
        '        "jobs_dir": str(JOBS_DIR),',
        '        "artifacts_dir": str(ARTIFACTS_DIR),',
        '        "ts": now_iso(),',
        '    }',
        '',
        '# =========================================================================',
        '# Item Management Endpoints (Placeholder)',
        '# =========================================================================',
        '',
        '# TODO: Define entity models and implement CRUD endpoints',
        '# For reference, see apps/vesta/engine_vesta_app.py',
        '',
        '# =========================================================================',
        '# Job Management Endpoints',
        '# =========================================================================',
        '',
        f'@app.post("/{module_name}/jobs/{{job_name}}")',
        'async def submit_job(job_name: str, payload: Dict[str, Any] = None):',
        '    """',
        '    Submit a job for async processing.',
        '    ',
        '    Args:',
        '        job_name: Name of the job type (e.g., "export_glb", "generate_report")',
        '        payload: Job parameters',
        '        ',
        '    Returns:',
        '        Job ID for status polling',
        '    """',
        '    job_id = generate_job_id()',
        '    payload = payload or {}',
        '    ',
        '    job_data = {',
        '        "job_id": job_id,',
        '        "name": job_name,',
        '        "status": "pending",',
        '        "created_at": now_iso(),',
        '        "payload": payload,',
        '        "manifest": {},',
        '    }',
        '    ',
        '    _write_job(JOBS_DIR, job_id, job_data)',
        '    ',
        '    # TODO: Implement actual job processing',
        '    # For now, just return job ID',
        '    ',
        '    return {"ok": True, "job_id": job_id, "ts": now_iso()}',
        '',
        f'@app.get("/{module_name}/jobs/{{job_id}}")',
        'async def get_job(job_id: str):',
        '    """Get job status and result."""',
        '    try:',
        '        return _read_job(JOBS_DIR, job_id)',
        '    except FileNotFoundError:',
        '        raise HTTPException(status_code=404, detail="Job not found")',
        '',
        f'@app.get("/{module_name}/artifacts/{{artifact_id}}")',
        'async def get_artifact(artifact_id: str):',
        '    """Get artifact by ID."""',
        f'    artifact_path = ARTIFACTS_DIR / artifact_id',
        '    if not artifact_path.exists():',
        '        raise HTTPException(status_code=404, detail="Artifact not found")',
        '    ',
        '    # Return file or error',
        '    from fastapi.responses import FileResponse',
        '    return FileResponse(str(artifact_path))',
        '',
        '# =========================================================================',
        '# Lifecycle',
        '# =========================================================================',
        '',
        'async def startup():',
        '    """Initialize module on startup."""',
        '    pass',
        '',
        '@asynccontextmanager',
        'async def lifespan(_: FastAPI):',
        '    await startup()',
        '    yield',
        '',
        'app.router.lifespan_context = lifespan',
        '',
        '',
        'if __name__ == "__main__":',
        '    import uvicorn',
        '    ',
        f'    port = int(os.getenv("{module_upper}_PORT", "8000"))',
        '    uvicorn.run(',
        '        app,',
        '        host="0.0.0.0",',
        '        port=port,',
        '        log_level="info"',
        '    )',
    ]
    
    content = '\n'.join(lines)
    
    # Write file
    app_file.write_text(content, encoding="utf-8")
    
    print(f"✓ Created: {app_file}")
    
    # Create __init__.py if needed
    init_file = app_dir / "__init__.py"
    if not init_file.exists():
        init_file.write_text("", encoding="utf-8")
        print(f"✓ Created: {init_file}")
    
    # Create data directories
    data_dir = base_dir / "aurion_data" / module_name
    jobs_dir = data_dir / "jobs"
    artifacts_dir = data_dir / "artifacts"
    
    for d in (data_dir, jobs_dir, artifacts_dir):
        d.mkdir(parents=True, exist_ok=True)
        print(f"✓ Created dir: {d}")
    
    return app_file


def main():
    """Main entry point."""
    if len(sys.argv) < 2:
        print(__doc__)
        print("Usage: python scaffold_engine_module.py <module_name> [description]")
        print("\nExample:")
        print("  python scaffold_engine_module.py saturno")
        print("  python scaffold_engine_module.py minerva 'AI model training engine'")
        sys.exit(1)
    
    module_name = sys.argv[1]
    description = sys.argv[2] if len(sys.argv) > 2 else None
    
    # Base directory is workspace root
    workspace_root = Path(__file__).parent.parent
    
    try:
        app_file = generate_module_scaffold(module_name, workspace_root, description)
        print(f"\n✓ Bootstrap complete!")
        print(f"  Module: {module_name}")
        print(f"  App file: {app_file}")
        print(f"\nNext steps:")
        print(f"  1. Edit {app_file} to add entity models and CRUD endpoints")
        print(f"  2. Run: python {app_file}")
        print(f"  3. Visit: http://localhost:8000/docs")
        
    except Exception as e:
        print(f"✗ Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

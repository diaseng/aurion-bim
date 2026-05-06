#!/usr/bin/env python3
"""
Blender Job Worker: Polls for queued Vesta jobs and executes them via headless Blender.

Usage:
    python tools/blender_worker.py [--blender /path/to/blender] [--interval 2]

Environment:
    AURION_DATA_DIR: Path to aurion_data directory (default: ./aurion_data)
    BLENDER_EXE: Path to Blender executable (use this to override default)

This worker:
    1. Polls aurion_data/vesta/jobs/ for .json spec files
    2. Checks if job has .status.json (if yes, skip)
    3. Creates .status.json with status=running + timestamp
    4. Calls Blender headless with blender_job_runner.py
    5. Updates .status.json with status=done/failed + result
    6. Sleeps and repeats

Job Status States:
    - queued: Initial state (spec .json exists, no .status.json)
    - running: .status.json created with running state
    - done: Job completed successfully, manifest added to .json
    - failed: Job failed, error recorded in .status.json
"""

import json
import os
import sys
import time
import subprocess
import argparse
from pathlib import Path
from datetime import datetime


# job status constants (matching Vesta engine template)
JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_DONE = "done"
JOB_STATUS_FAILED = "failed"
JOB_STATUSES = (JOB_STATUS_QUEUED, JOB_STATUS_RUNNING, JOB_STATUS_DONE, JOB_STATUS_FAILED)

def get_jobs_dir():
    """Get Vesta jobs root directory from AURION_DATA_DIR."""
    aurion_data = Path(os.environ.get("AURION_DATA_DIR", "./aurion_data"))
    jobs_root = aurion_data / "vesta" / "jobs"
    jobs_root.mkdir(parents=True, exist_ok=True)
    # also ensure status subfolders exist
    for s in JOB_STATUSES:
        (jobs_root / s).mkdir(parents=True, exist_ok=True)
    return jobs_root


def now_iso():
    """Return current timestamp in ISO format."""
    return datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.000Z")


def status_file_path(job_id: str):
    """Return path to job status file."""
    return get_jobs_dir() / f"{job_id}.status.json"


def _jobs_dir(status: str) -> Path:
    """Return directory for a given job status."""
    return get_jobs_dir() / status


def spec_file_path(job_id: str):
    """Return path to job spec file located in queued folder."""
    return _jobs_dir(JOB_STATUS_QUEUED) / f"{job_id}.json"


def read_spec(job_id: str) -> dict:
    """Read job spec from queued folder (or wherever exists)."""
    path = spec_file_path(job_id)
    if not path.exists():
        # try searching other status dirs just in case
        for s in ("queued", "running", "done", "failed"):
            p = get_jobs_dir() / s / f"{job_id}.json"
            if p.exists():
                path = p
                break
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        print(f"Error reading spec {job_id}: {e}")
        return None


def write_status(job_id: str, status: str, error: str = None, manifest: dict = None):
    """Write job status file."""
    path = status_file_path(job_id)
    data = {
        "job_id": job_id,
        "status": status,
        "updated_at": now_iso(),
    }
    if error:
        data["error"] = error
    if manifest:
        data["manifest"] = manifest
    try:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    except Exception as e:
        print(f"Error writing status {job_id}: {e}")


def find_queued_jobs():
    """Find all jobs that are currently queued."""
    queued_folder = _jobs_dir(JOB_STATUS_QUEUED)
    queued = []
    for spec_file in queued_folder.glob("*.json"):
        job_id = spec_file.stem
        spec = read_spec(job_id)
        if spec and spec.get("kind") in ("scene_glb_blender", "family_glb_blender"):
            queued.append(job_id)
    return queued


def execute_blender_job(job_id: str, spec: dict, blender_exec: str, runner_script: str) -> tuple:
    """
    Execute Blender job.
    
    Returns: (success: bool, manifest_or_error: dict|str)
    """
    try:
        # Call Blender headless with the job runner script
        # Pass job_id and spec as environment variables
        env = os.environ.copy()
        env["VESTA_JOB_ID"] = job_id
        env["VESTA_JOB_SPEC"] = json.dumps(spec)
        
        cmd = [
            blender_exec,
            "--background",                          # headless mode
            "-noaudio",                               # disable audio
            "--python", str(runner_script),
        ]
        
        print(f"[{job_id}] Executing: {' '.join(cmd)}")
        result = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )
        
        if result.returncode != 0:
            error_msg = result.stderr or result.stdout or "Unknown error"
            print(f"[{job_id}] Blender failed with code {result.returncode}: {error_msg}")
            return False, error_msg
        
        # Success: parse stdout for manifest (runner script should output JSON)
        try:
            output_lines = result.stdout.strip().split("\n")
            # Find JSON output (last valid JSON object in output)
            for line in reversed(output_lines):
                try:
                    manifest = json.loads(line)
                    if isinstance(manifest, dict) and "glb_path" in manifest:
                        return True, manifest
                except json.JSONDecodeError:
                    continue
            
            # If no manifest found, return generic success
            return True, {
                "glb_path": spec.get("output_glb"),
                "glb_filename": Path(spec.get("output_glb")).name,
            }
        except Exception as e:
            print(f"[{job_id}] Error parsing Blender output: {e}")
            return True, {
                "glb_path": spec.get("output_glb"),
                "glb_filename": Path(spec.get("output_glb")).name,
            }
    
    except subprocess.TimeoutExpired:
        error_msg = f"Blender job timed out after 300 seconds"
        print(f"[{job_id}] {error_msg}")
        return False, error_msg
    except Exception as e:
        error_msg = str(e)
        print(f"[{job_id}] Error executing Blender: {error_msg}")
        return False, error_msg


def _move_spec(job_id: str, status: str):
    """Move spec file from queued to given status subdir."""
    src = spec_file_path(job_id)
    dest_dir = _jobs_dir(status)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{job_id}.json"
    if src.exists():
        try:
            src.replace(dest)
        except Exception:
            src.unlink()
    return dest


def process_job(job_id: str, blender_exec: str, runner_script: str):
    """Process a single queued job."""
    try:
        spec = read_spec(job_id)
        if not spec:
            print(f"[VESTA][JOBS] {job_id} ERROR: Cannot read spec file")
            write_status(job_id, JOB_STATUS_FAILED, error="Cannot read spec file")
            _move_spec(job_id, JOB_STATUS_FAILED)
            return
        
        # Mark as running
        write_status(job_id, JOB_STATUS_RUNNING)
        print(f"[VESTA][JOBS] {job_id} Status: running")
        
        # Execute Blender job
        success, result = execute_blender_job(job_id, spec, blender_exec, runner_script)
        
        if success:
            write_status(job_id, JOB_STATUS_DONE, manifest=result)
            print(f"[VESTA][JOBS] {job_id} Status: done")
            print(f"[VESTA][JOBS] {job_id} Output: {result.get('glb_path')}")
            _move_spec(job_id, JOB_STATUS_DONE)
        else:
            write_status(job_id, JOB_STATUS_FAILED, error=result)
            print(f"[VESTA][JOBS] {job_id} Status: failed - {result}")
            _move_spec(job_id, JOB_STATUS_FAILED)
    
    except Exception as e:
        print(f"[VESTA][JOBS] {job_id} Unexpected error: {e}")
        write_status(job_id, JOB_STATUS_FAILED, error=str(e))
        _move_spec(job_id, JOB_STATUS_FAILED)


def main():
    # Determine default Blender path
    blender_default = os.getenv("BLENDER_EXE")
    if not blender_default:
        blender_default = "C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe"
    
    parser = argparse.ArgumentParser(description="Blender Vesta Job Worker")
    parser.add_argument("--blender", default=blender_default,
                        help="Path to Blender executable (default: BLENDER_EXE env var if set, else Windows default path)")
    parser.add_argument("--interval", type=int, default=2,
                        help="Polling interval in seconds (default: 2)")
    parser.add_argument("--once", action="store_true",
                        help="Process once and exit (for testing)")
    args = parser.parse_args()
    
    # Find runner script
    runner_script = Path(__file__).parent / "blender_job_runner.py"
    if not runner_script.exists():
        print(f"ERROR: Runner script not found at {runner_script}")
        sys.exit(1)
    
    # Verify Blender executable exists
    blender_path = args.blender
    if not os.path.exists(blender_path):
        print(f"ERROR: Blender executable not found at: {blender_path}")
        print(f"       Set BLENDER_EXE environment variable or use --blender option")
        print(f"       Example: set BLENDER_EXE=C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe")
        sys.exit(2)
    
    # Verify Blender is callable
    result = subprocess.run([blender_path, "--version"], capture_output=True, text=True)
    if result.returncode != 0:
        print(f"ERROR: Blender executable not working: {blender_path}")
        print(f"       Check that the path is correct and Blender is properly installed")
        sys.exit(2)
    
    print(f"[VESTA][JOBS] Blender Worker Started")
    print(f"  Blender: {blender_path}")
    print(f"  Runner: {runner_script}")
    print(f"  Jobs Dir: {get_jobs_dir()}")  # already prefixed above
    print(f"  Interval: {args.interval}s")
    print()
    
    try:
        iteration = 0
        while True:
            iteration += 1
            queued = find_queued_jobs()
            
            if queued:
                print(f"[{now_iso()}] Found {len(queued)} queued job(s)")
                for job_id in queued:
                    process_job(job_id, blender_path, runner_script)
            else:
                print(f"[{now_iso()}] No queued jobs, sleeping {args.interval}s...")
            
            if args.once:
                break
            
            time.sleep(args.interval)
    
    except KeyboardInterrupt:
        print("\nWorker stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"Worker error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

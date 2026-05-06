# Vesta Blender Queue Pipeline Guide

**Status:** Production Ready (Phase 5)  
**Date:** March 2026  
**Purpose:** Async GLB export via headless Blender without blocking FastAPI

---

## Overview

The Blender Queue Pipeline enables asynchronous 3D model generation through Blender while keeping the FastAPI server responsive. This system uses job queuing, status tracking, and a separate worker process to handle heavy Blender operations.

### When to Use

- **scene_glb_blender:** Generate complex scenes with visual boolean operations (doors/windows cutting through walls)
- **family_glb_blender:** Generate parameterized family geometries with full Blender rendering capabilities
- **Comparison with scene_glb:**
  - `scene_glb` (sync): Instant trimesh export, simple geometric solids
  - `scene_glb_blender` (async): Queued Blender export, proper boolean cuts, photorealistic materials

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI (Vesta Server)                     │
│  POST /vesta/jobs/submit  [kind=scene_glb_blender]           │
│         ↓                                                    │
│    Create job spec JSON + return status=queued               │
│    (Non-blocking, returns immediately)                       │
└────────────┬─────────────────────────────────────────────────┘
             │
             ├─→ JOBS_DIR/{job_id}.json (spec)
             │
             │
┌────────────▼──────────────────────────────────────────────────┐
│     Blender Worker (tools/blender_worker.py)                  │
│     Polls every N seconds for queued jobs                     │
│     Creates {job_id}.status.json = running                    │
│            ↓                                                  │
│     Calls Blender headless with blender_job_runner.py        │
│            ↓                                                  │
└─────────────┬──────────────────────────────────────────────────┘
              │
┌─────────────▼──────────────────────────────────────────────────┐
│     Blender Instance (tools/blender_job_runner.py)            │
│     1. Read VESTA_JOB_SPEC environment variable              │
│     2. Create scene geometry (walls, doors, windows)           │
│     3. Apply boolean operations                               │
│     4. Export GLB to ARTIFACTS_DIR                            │
│     5. Output manifest JSON to stdout                         │
└────────────┬──────────────────────────────────────────────────┘
             │
             ├─→ ARTIFACTS_DIR/{job_id}_scene_blender.glb
             │
    ┌────────▼────────────────────────────────────────────────┐
    │    Worker updates {job_id}.status.json = done            │
    │    Includes manifest with glb_path, bytes, etc.          │
    └────────┬────────────────────────────────────────────────┘
             │
└────────────▼─────────────────────────────────────────────────┐
             Client polls GET /vesta/jobs/{job_id}
             Status transitions: queued → running → done
             When done, manifest includes glb_path + metadata
```

---

## Job State Machine

```
queued → running → done
            ↓
           failed (on error)

State Diagram:
  [queued] ──submit──────→ job_spec.json created
  [queued] ──worker───────→ [running] (mark status.json running)
  [running] ──blender.exe─→ [done] (export + update status.json)
              ──error────→ [failed] (write error to status.json)

Status File Locations:
  - input:  JOBS_DIR/{job_id}.json (spec created by submit_job)
  - output: JOBS_DIR/{job_id}.status.json (created/updated by worker)
  - result: ARTIFACTS_DIR/{job_id}_scene_blender.glb (Blender export)
```

---

## Complete Workflow

### 1. Server Setup (One Time)

```bash
cd /path/to/aurion_bim

# Ensure Blender is installed
blender --version
# Output: Blender 3.0+ (or similar)

# Optional: Set Blender path in environment
export BLENDER_EXEC=/usr/bin/blender  # or wherever Blender is installed
```

### 2. Start Vesta Server

```bash
python -m uvicorn apps.vesta.engine_vesta_app:app --host 0.0.0.0 --port 8000
# Server runs at http://localhost:8000
```

### 3. Start Blender Worker (Separate Terminal)

```bash
# Terminal 2
cd /path/to/aurion_bim

# Start worker with 2-second polling interval
python tools/blender_worker.py --interval 2

# Alternative with explicit Blender path:
BLENDER_EXEC=/usr/bin/blender python tools/blender_worker.py --interval 5

# Test mode (process one job and exit):
python tools/blender_worker.py --once
```

### 4. Create Scene

```bash
# Terminal 3 - Build your scene
curl -X POST http://localhost:8000/vesta/levels \
  -H "Content-Type: application/json" \
  -d '{"id":"L0","name":"Ground","elevation_m":0.0}'

curl -X POST http://localhost:8000/vesta/walls \
  -H "Content-Type: application/json" \
  -d '{
    "id":"W1","level_id":"L0",
    "x1":0, "y1":0, "x2":6, "y2":0,
    "height_m":3, "thickness_m":0.15
  }'

curl -X POST http://localhost:8000/vesta/doors \
  -H "Content-Type: application/json" \
  -d '{
    "id":"D1","wall_id":"W1",
    "offset_m":1.5, "width_m":0.9, "height_m":2.1
  }'
```

### 5. Submit Blender Job

```bash
# Submit scene to Blender queue
JOB_RESPONSE=$(curl -s -X POST http://localhost:8000/vesta/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind":"scene_glb_blender"}')

echo $JOB_RESPONSE | jq .

# Output:
# {
#   "ok": true,
#   "job_id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
#   "status": "queued",
#   "ts": "2026-03-03T12:34:56.000Z"
# }

JOB_ID=$(echo $JOB_RESPONSE | jq -r .job_id)
echo "Job ID: $JOB_ID"
```

### 6. Monitor Job Progress

```bash
# Poll job status (check every 1-2 seconds)
while true; do
  STATUS=$(curl -s http://localhost:8000/vesta/jobs/$JOB_ID | jq .status)
  echo "Status: $STATUS"
  
  if [ "$STATUS" = '"done"' ] || [ "$STATUS" = '"failed"' ]; then
    break
  fi
  
  sleep 1
done

# Status sequence: queued → running → done
```

### 7. Retrieve Results

```bash
# Get complete job result
curl -s http://localhost:8000/vesta/jobs/$JOB_ID | jq .

# Output when status=done:
# {
#   "job_id": "...",
#   "status": "done",
#   "created_at": "2026-03-03T12:34:56.000Z",
#   "kind": "scene_glb_blender",
#   "manifest": {
#     "glb_path": "/absolute/path/to/artifacts/..._scene_blender.glb",
#     "glb_filename": "..._scene_blender.glb",
#     "bytes": 51234
#   }
# }

# Download GLB file
GLB_FILENAME=$(curl -s http://localhost:8000/vesta/jobs/$JOB_ID | jq -r '.manifest.glb_filename')
curl -O http://localhost:8000/vesta/artifacts/$GLB_FILENAME

# Can now open in viewers: Blender, Babylon.js, Three.js, etc.
```

---

## API Reference

### POST /vesta/jobs/submit

Submit a new job to the queue.

**Request:**
```json
{
  "kind": "scene_glb_blender",
  "spec": null  // optional, for family_glb_blender
}
```

**Response (Immediate - Non-blocking):**
```json
{
  "ok": true,
  "job_id": "uuid-string",
  "status": "queued",
  "ts": "2026-03-03T12:34:56.000Z"
}
```

**Status Codes:**
- `200` - Job queued successfully
- `400` - Invalid kind or missing required parameters
- `404` - Family not found (for family_glb_blender)
- `500` - Server error

### GET /vesta/jobs/{job_id}

Get job status and results.

**Response (While Queued):**
```json
{
  "job_id": "uuid",
  "status": "queued",
  "created_at": "2026-03-03T12:34:56.000Z",
  "kind": "scene_glb_blender",
  "manifest": {}
}
```

**Response (While Running):**
```json
{
  "job_id": "uuid",
  "status": "running",
  "created_at": "2026-03-03T12:34:56.000Z",
  "status_updated_at": "2026-03-03T12:34:57.000Z",
  "kind": "scene_glb_blender"
}
```

**Response (When Done):**
```json
{
  "job_id": "uuid",
  "status": "done",
  "created_at": "2026-03-03T12:34:56.000Z",
  "status_updated_at": "2026-03-03T12:35:05.000Z",
  "kind": "scene_glb_blender",
  "manifest": {
    "glb_path": "/absolute/path/to/job_uuid_scene_blender.glb",
    "glb_filename": "job_uuid_scene_blender.glb",
    "bytes": 51234
  }
}
```

**Response (On Failure):**
```json
{
  "job_id": "uuid",
  "status": "failed",
  "created_at": "2026-03-03T12:34:56.000Z",
  "status_updated_at": "2026-03-03T12:35:05.000Z",
  "error": "Blender timeout after 30 seconds",
  "kind": "scene_glb_blender"
}
```

---

## File Structure

```
<repo>/
├── apps/vesta/
│   └── engine_vesta_app.py
│       ├── POST /vesta/jobs/submit      # Creates job spec
│       └── GET /vesta/jobs/{job_id}     # Reads status file
│
├── tools/
│   ├── blender_worker.py                # Main worker script
│   │   └── Polls for queued jobs
│   │   └── Spawns Blender process
│   │   └── Updates status files
│   │
│   └── blender_job_runner.py            # Blender script
│       └── Runs inside Blender instance
│       └── Builds geometry
│       └── Exports GLB
│
└── aurion_data/vesta/jobs/
    ├── {job_id}.json                    # Job spec (created by server)
    ├── {job_id}.status.json             # Job status (created by worker)
    └── ...
```

---

## Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `AURION_DATA_DIR` | `./aurion_data` | Root data directory |
| `BLENDER_EXEC` | `blender` | Path to Blender executable |
| `VESTA_JOB_ID` | (set by worker) | Job ID for Blender script |
| `VESTA_JOB_SPEC` | (set by worker) | Job spec JSON for Blender script |

---

## Worker Script Options

```bash
python tools/blender_worker.py [options]

Options:
  --blender PATH    Path to Blender executable (default: BLENDER_EXEC env or 'blender')
  --interval SECS   Polling interval in seconds (default: 2)
  --once            Process one job and exit (for testing)
  --help            Show help message
```

### Examples

```bash
# Standard operation
python tools/blender_worker.py

# Faster polling (every 1 second - higher CPU but lower latency)
python tools/blender_worker.py --interval 1

# Slower polling (every 10 seconds - lower CPU but higher latency)
python tools/blender_worker.py --interval 10

# With explicit Blender path
BLENDER_EXEC=/opt/blender/blender python tools/blender_worker.py

# Test mode (single job, then exit) - useful for debugging
python tools/blender_worker.py --once

# Background execution with log redirection
nohup python tools/blender_worker.py > logs/blender_worker.log 2>&1 &
```

---

## Troubleshooting

### Issue: Job stays in "queued" state

**Cause:** Worker is not running or not processing jobs

**Solution:**
```bash
# Check if worker is running
ps aux | grep blender_worker

# Verify Blender executable exists
blender --version

# Try running worker with explicit path
BLENDER_EXEC=/usr/bin/blender python tools/blender_worker.py --once

# Check job directory exists
ls -la aurion_data/vesta/jobs/
```

### Issue: Job status is "failed"

**Cause:** Blender crashed or encountered an error

**Solution:**
```bash
# Check error message
curl -s http://localhost:8000/vesta/jobs/{job_id} | jq .error

# Inspect status file
cat aurion_data/vesta/jobs/{job_id}.status.json

# Common issues:
# - Blender not found: verify BLENDER_EXEC environment variable
# - Scene invalid: check wall/door/window data (e.g., zero-length walls)
# - Timeout: increase timeout in blender_worker.py (default 300s)
```

### Issue: Worker crashes with import errors

**Cause:** Common libraries not available in Blender Python

**Solution:**
```bash
# The worker script (blender_worker.py) runs in system Python
# Only blender_job_runner.py runs in Blender's Python environment
# 
# If blender_worker.py fails:
#   - Check system Python version: python --version
#   - Check required packages: pip list (should need only stdlib)
# 
# If blender_job_runner.py fails:
#   - Blender Python has limited stdlib
#   - Only use bpy (Blender API) and built-ins
```

### Issue: Blender takes too long / command times out

**Cause:** Complex scene or slow system

**Solution:**
```bash
# Increase timeout in blender_worker.py line ~170:
#   timeout=600  # changed from 300

# Or simplify scene:
# - Use fewer/simpler polygons
# - Reduce number of doors/windows
# - Consider using scene_glb (sync) for simple exports
```

### Issue: "BLENDER_EXEC not found"

**Cause:** Blender executable not on PATH

**Solution:**
```bash
# Find Blender location
which blender          # Linux/macOS
where blender.exe      # Windows

# Or locate installed version
find /usr -name blender 2>/dev/null  # Linux
find /Applications -name Blender.app  # macOS
"C:\Program Files\Blender Foundation\Blender*\blender.exe"  # Windows

# Set environment variable
export BLENDER_EXEC=/full/path/to/blender
python tools/blender_worker.py
```

---

## Performance Tuning

### Polling Interval

- **High frequency (1-2s):** Lower latency, jobs complete faster, higher CPU usage
- **Low frequency (5-10s):** Higher latency, conserves CPU, better for background operation

```bash
# Responsive: check every 1 second
python tools/blender_worker.py --interval 1

# Balanced: check every 2-3 seconds (recommended)
python tools/blender_worker.py --interval 2

# Efficient: check every 10 seconds for low-frequency jobs
python tools/blender_worker.py --interval 10
```

### Blender Optimization

Edit `blender_job_runner.py` to optimize for your system:

```python
# Reduce resolution for faster export
bpy.ops.export_scene.gltf(
    filepath=str(output_path),
    export_format='GLB',
    # Add these for faster export:
    # export_image_format='WEBP',  # Smaller textures
    # export_mesh_attributes=False,  # Fewer data
)
```

### Monitor Resource Usage

```bash
# Terminal: monitor worker CPU/memory
watch -n 1 'ps aux | grep blender'

# Or use system tools
top -p $(pgrep -f blender_worker)
```

---

## Testing & Validation

### Test 1: Worker Startup

```bash
# Verify worker starts and finds no jobs
cd aurion_bim
python tools/blender_worker.py --once
# Expected: "No queued jobs" message, then exit cleanly
```

### Test 2: Single Job

```bash
# Terminal 1: Start server
python -m uvicorn apps.vesta.engine_vesta_app:app --host 0.0.0.0 --port 8000 &

# Terminal 2: Start worker once
python tools/blender_worker.py --once &

# Terminal 3: Create job and poll
JOB=$(curl -s -X POST http://localhost:8000/vesta/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind":"scene_glb_blender"}' | jq -r .job_id)

# Check completed within 5 seconds
sleep 5
curl -s http://localhost:8000/vesta/jobs/$JOB | jq .status
# Expected: "done" (if scene elements exist) or "error"
```

### Test 3: Multiple Concurrent Jobs

```bash
# Submit 3 jobs rapid-fire
for i in {1..3}; do
  curl -s -X POST http://localhost:8000/vesta/jobs/submit \
    -H "Content-Type: application/json" \
    -d '{"kind":"scene_glb_blender"}' &
done

# Monitor queue (should process sequentially, not parallel)
watch -n 1 'curl -s http://localhost:8000/vesta/jobs | jq length'

# Blender runs single-threaded; worker processes one at a time
```

---

## Appendix: File Formats

### Job Spec (.json)

```json
{
  "job_id": "uuid-string",
  "kind": "scene_glb_blender",
  "output_glb": "/absolute/path/artifacts/uuid_scene_blender.glb",
  "scene": {
    "levels": [
      {"id": "L0", "name": "Ground", "elevation_m": 0.0}
    ],
    "walls": [
      {
        "id": "W1",
        "level_id": "L0",
        "x1": 0, "y1": 0, "x2": 6, "y2": 0,
        "height_m": 3,
        "thickness_m": 0.15
      }
    ],
    "doors": [...],
    "windows": [...],
    "slabs": [...]
  }
}
```

### Status File (.status.json)

```json
{
  "job_id": "uuid-string",
  "status": "done",  // or "queued", "running", "failed"
  "updated_at": "2026-03-03T12:35:05.000Z",
  "manifest": {
    "glb_path": "/full/path/to/job_uuid_scene_blender.glb",
    "glb_filename": "job_uuid_scene_blender.glb",
    "bytes": 51234
  },
  "error": null  // or error message if failed
}
```

---

## Next Steps

1. **Deploy:** Run worker as systemd service or Docker container for production
2. **Scale:** Run multiple worker instances (each processes jobs sequentially)
3. **Enhance:** Add material/texture export support
4. **Integrate:** Connect with Aurion pipeline for automated model generation

---

*End of Guide*

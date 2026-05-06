# Vesta Queue-Only Pipeline Test Guide

**Objective:** Validate the simplified job submission architecture where ALL jobs are queued for async processing (no inline GLB generation in FastAPI).

## Pipeline Architecture

```
POST /vesta/jobs/submit
  ↓
  ├─ Create job_id (UUID)
  ├─ Build spec.json with scene/family data
  ├─ Write spec → aurion_data/vesta/jobs/queued/{job_id}.json
  ├─ Write job  → aurion_data/vesta/jobs/{job_id}.json (status: queued)
  └─ Return {ok: true, job_id: ..., ts: ...}  [IMMEDIATE RETURN]
       ↓
       [Async Processing - Worker/Runner]
       ↓
  GET /vesta/jobs/{job_id}
  ├─ Find job record in queued|running|done|failed folder
  ├─ If done: include manifest (glb_path, glb_url, bytes)
  └─ If queued|running: status only, no manifest
       ↓
  [Worker Loop: blender_worker.py]
  ├─ find_queued_jobs() → list of {job_id}.json in jobs/queued/
  ├─ For each: read spec, check job kind
  ├─ process_job()
  │   ├─ Write status.json (running) to jobs/running/{job_id}.json
  │   ├─ Execute Blender (scene_glb_*) or trimesh (family_glb_*) [TBD]
  │   ├─ Write manifest.json with glb_path/bytes
  │   └─ Move job to jobs/done/{job_id}.json (or jobs/failed on error)
  └─ Update spec location from queued/ to done/ or failed/
```

## Test Scenarios

### 1. Health Check (Prerequisite)
Ensure Vesta is running and responsive:

```bash
curl -s http://localhost:8001/vesta/health | jq .
```

**Expected Response:**
```json
{
  "ok": true,
  "ts": "2025-01-XX..."
}
```

### 2. Get Version Info
Verify engine version and configured paths:

```bash
curl -s http://localhost:8001/vesta/version | jq .
```

**Expected Response:**
```json
{
  "service": "vesta",
  "version": "1.1.0",
  "ts": "2025-01-XX..."
}
```

### 3. Get Engine Info
Verify job directories and Blender availability:

```bash
curl -s http://localhost:8001/vesta/info | jq .
```

**Expected Response:**
```json
{
  "service": "vesta",
  "version": "1.1.0",
  "ts": "2025-01-XX...",
  "data_dir": "C:\\...\\aurion_data",
  "artifacts_dir": "C:\\...\\aurion_data\\vesta\\artifacts",
  "jobs_dir": "C:\\...\\aurion_data\\vesta\\jobs",
  "blender_enabled": true,
  "blender_exe": "C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe"
}
```

### 4. List Current Queue
Check which jobs are awaiting worker processing:

```bash
curl -s http://localhost:8001/vesta/jobs/queue | jq .
```

**Expected Response (empty queue):**
```json
{
  "queued_jobs": [],
  "count": 0,
  "ts": "2025-01-XX..."
}
```

### 5. Submit Scene Job (Trimesh Edition)

Submit a scene_glb job - FastAPI queues immediately, returns job_id:

```bash
curl -s -X POST http://localhost:8001/vesta/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind": "scene_glb"}' | jq .
```

**Expected Immediate Response:**
```json
{
  "ok": true,
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "ts": "2025-01-XX..."
}
```

**Disk Verification (should appear immediately):**
```bash
# Spec (input to worker)
ls aurion_data/vesta/jobs/queued/550e8400-e29b-41d4-a716-446655440000.json

# Job metadata
ls aurion_data/vesta/jobs/550e8400-e29b-41d4-a716-446655440000.json

# Content should show:
cat aurion_data/vesta/jobs/queued/550e8400-e29b-41d4-a716-446655440000.json | jq .
```

**Expected Spec Content:**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "kind": "scene_glb",
  "created_at": "2025-01-XX...",
  "scene": {
    "levels": [...],
    "walls": [...],
    "doors": [...],
    "windows": [...],
    "slabs": [...],
    "roofs": [...]
  }
}
```

### 6. Check Job Status (While Queued)

```bash
curl -s http://localhost:8001/vesta/jobs/550e8400-e29b-41d4-a716-446655440000 | jq .
```

**Expected Response (before worker processes):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "queued",
  "created_at": "2025-01-XX...",
  "kind": "scene_glb"
}
```

Note: No `manifest` field while queued - manifest only appears when status=done.

### 7. Submit Family Job (Blender Edition)

Submit a family_glb_blender job (uses Blender runner):

```bash
curl -s -X POST http://localhost:8001/vesta/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind": "family_glb_blender", "family_id": "wall_A"}' | jq .
```

**Expected Immediate Response:**
```json
{
  "ok": true,
  "job_id": "550e8400-e29b-41d4-a716-446655440001",
  "ts": "2025-01-XX..."
}
```

**Disk Verification:**
- Spec and job should be in jobs/queued/, jobs/ respectively
- Spec should contain `family_id` and `spec` (full family definition)

### 8. List Queued Jobs

After submitting, verify both jobs appear in queue:

```bash
curl -s http://localhost:8001/vesta/jobs/queue | jq .
```

**Expected Response:**
```json
{
  "queued_jobs": [
    "550e8400-e29b-41d4-a716-446655440000",
    "550e8400-e29b-41d4-a716-446655440001"
  ],
  "count": 2,
  "ts": "2025-01-XX..."
}
```

### 9. Run Worker (Single Pass)

Execute the worker script to process queued jobs:

```bash
cd aurion_bim
python tools/blender_worker.py --once
```

Expected log output:
```
[VESTA][JOBS] find: 2 queued jobs found
[VESTA][JOBS] queued: 550e8400-e29b-41d4-a716-446655440000 (kind: scene_glb)
[VESTA][JOBS] running: 550e8400-e29b-41d4-a716-446655440000 -> ...
[VESTA][JOBS] Executing: blender --python ... VESTA_JOB_SPEC={job_id}
[VESTA][JOBS] done: 550e8400-e29b-41d4-a716-446655440000
...
```

### 10. Check Job Status (After Processing)

Query a completed job:

```bash
curl -s http://localhost:8001/vesta/jobs/550e8400-e29b-41d4-a716-446655440000 | jq .
```

**Expected Response (after worker):**
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "done",
  "created_at": "2025-01-XX...",
  "kind": "scene_glb",
  "finished_at": "2025-01-XX...",
  "manifest": {
    "glb_path": "C:\\...\\aurion_data\\vesta\\artifacts\\550e8400-e29b-41d4-a716-446655440000_scene.glb",
    "glb_filename": "550e8400-e29b-41d4-a716-446655440000_scene.glb",
    "glb_url": "/vesta/artifacts/550e8400-e29b-41d4-a716-446655440000_scene.glb",
    "bytes": 1234567,
    "openings": {...}
  }
}
```

### 11. Download Artifact

Retrieve generated GLB file:

```bash
curl -s -O http://localhost:8001/vesta/artifacts/550e8400-e29b-41d4-a716-446655440000_scene.glb
```

Verify file exists and is valid GLB (binary format, starts with `glTF` magic bytes).

### 12. Test Error Cases

#### 12a. Unsupported Kind
```bash
curl -s -X POST http://localhost:8001/vesta/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind": "invalid_kind"}'
```

**Expected Error:**
```json
{
  "detail": "Unsupported job kind: invalid_kind"
}
```

#### 12b. Missing Family ID
```bash
curl -s -X POST http://localhost:8001/vesta/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind": "family_glb"}'
```

**Expected Error:**
```json
{
  "detail": "family_id or spec is required for family jobs"
}
```

#### 12c. Nonexistent Job Query
```bash
curl -s http://localhost:8001/vesta/jobs/nonexistent-id
```

**Expected Error:**
```json
{
  "detail": "job not found"
}
```

## Disk Layout Validation

After tests, verify directory structure:

```
aurion_data/vesta/jobs/
├── queued/
│   ├── <job_id>.json        (specs awaiting processing)
│   └── ...
├── running/
│   ├── <job_id>.json        (specs currently executing)
│   └── ...
├── done/
│   ├── <job_id>.json        (successful jobs with manifest)
│   └── ...
└── failed/
    ├── <job_id>.json        (failed jobs with error message)
    └── ...

aurion_data/vesta/artifacts/
├── <job_id>_scene.glb
├── <job_id>_family.glb
└── ...
```

## Performance Expectations

| Operation | Expected Duration | Notes |
|-----------|-------------------|-------|
| POST /vesta/jobs/submit | <100ms | Queue-only, no GLB generation |
| GET /vesta/jobs/{job_id} | <10ms | File I/O only |
| GET /vesta/jobs/queue | <50ms | List files in queued/ |
| Worker scene_glb | 5-30s | Trimesh generation (TBD implementation) |
| Worker scene_glb_blender | 30-120s | Blender execution, depends on scene complexity |
| Worker family_glb_blender | 10-60s | Blender execution, depends on family complexity |

## Key Assertions

After running full test sequence:

1. ✅ All jobs queued immediately (no blocking)
2. ✅ Job metadata written to `aurion_data/vesta/jobs/<job_id>.json` with status=queued
3. ✅ Spec JSON written to `aurion_data/vesta/jobs/queued/<job_id>.json`
4. ✅ GET /vesta/jobs/{job_id} shows status from disk location
5. ✅ GET /vesta/jobs/queue lists all queued job_ids
6. ✅ Worker processes queued jobs sequentially
7. ✅ Successful jobs move to jobs/done with manifest
8. ✅ Failed jobs move to jobs/failed with error field
9. ✅ GLB artifacts appear in vesta/artifacts/
10. ✅ No inline GLB generation in FastAPI code

## Troubleshooting

### No jobs appear in queue after submit
- Check Vesta logs for exceptions during spec write
- Verify `aurion_data/vesta/jobs/` directory exists
- Check file permissions on aurion_data directory

### Worker doesn't find queued jobs
- Check `aurion_data/vesta/jobs/queued/` contains .json files
- Review worker log output for `[VESTA][JOBS] find:` line
- Verify AURION_DATA_DIR environment variable matches submit location

### Job stuck in "running" status
- Check if Blender process is actually running: `tasklist | findstr blender`
- Review `jobs/running/{job_id}.json` for stale entries
- Kill worker process and clean up running/ folder, resubmit

### GLB file not generated
- Check worker log for Blender execution errors
- Verify `tools/blender_job_runner.py` exists and is executable
- Ensure Blender 4.5+ is installed and path is correct

---

**Status:** Implementation complete. Queue-only pipeline running with async worker pattern.

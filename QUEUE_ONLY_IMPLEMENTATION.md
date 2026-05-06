# Vesta Queue-Only Pipeline - Implementation Summary

## Overview

The Vesta engine has been refactored to implement a **unified, queue-only architecture** where:

1. **Submit Endpoint** (`POST /vesta/jobs/submit`): Queues jobs immediately, returns in <100ms with no inline GLB generation
2. **Status Tracking** (`GET /vesta/jobs/{job_id}`): Returns job status from persistent disk storage
3. **Queue Listing** (`GET /vesta/jobs/queue`): Lists currently queued job IDs
4. **Async Processing**: Separate worker process (`tools/blender_worker.py`) polls queue and executes jobs
5. **Status Lifecycle**: `queued` → `running` → `done` | `failed` (one directory per status)

## Key Changes

### 1. Engine (`apps/vesta/engine_vesta_app.py`)

#### Constants (Lines 114-124)
```python
JOB_STATUS_QUEUED = "queued"
JOB_STATUS_RUNNING = "running"
JOB_STATUS_DONE = "done"
JOB_STATUS_FAILED = "failed"
JOB_STATUSES = (JOB_STATUS_QUEUED, JOB_STATUS_RUNNING, JOB_STATUS_DONE, JOB_STATUS_FAILED)
```

#### Helpers
- `_jobs_dir(status: str) -> Path`: Returns `JOBS_ROOT / status`
- `_write_job(job_id, data, status=None) -> Path`: Persists job to status folder, removes from other folders
- `_read_job(job_id) -> Dict`: Loads job from whichever status folder contains it
- `_list_queued_jobs() -> List[str]`: Returns list of job IDs in queued folder
- `_move_job_status(job_id, from_status, to_status) -> Path`: Atomic job movement between status folders

#### Simplified `submit_job()` Endpoint (Lines 2115-2174)
- **Before**: Discriminated between sync (scene_glb, family_glb via trimesh) and async (scene_glb_blender, family_glb_blender via Blender)
- **Now**: All job kinds follow identical pipeline
  1. Create spec JSON with scene/family data
  2. Write spec to `jobs/queued/{job_id}.json`
  3. Write job metadata to `jobs/{job_id}.json` with status=queued
  4. Return `{ok: true, job_id: "...", ts: "..."}` immediately
  5. **No GLB generation in FastAPI**

#### New Informational Endpoints
- `GET /vesta/version`: Returns `{service, version, ts}`
- `GET /vesta/info`: Returns `{service, version, ts, data_dir, artifacts_dir, jobs_dir, blender_enabled, blender_exe}`
- `GET /vesta/jobs/queue`: Returns `{queued_jobs: [...], count: N, ts: "..."}`

#### Startup Event
Automatically creates four status subdirectories on app startup:
```
aurion_data/vesta/jobs/
├── queued/    (jobs awaiting worker processing)
├── running/   (jobs currently executing)
├── done/      (successful jobs with manifest)
└── failed/    (failed jobs with error details)
```

### 2. Worker (`tools/blender_worker.py`)

#### Mirrored Constants
- Same JOB_STATUS_* and JOB_STATUSES as engine (ensures alignment)

#### New Helpers
- `_jobs_dir(status: str)`: Helper returning job directory for status
- `_move_spec(job_id, status)`: Relocates spec file from queued to target status folder

#### Updated Processing Loop
1. **Scan**: `find_queued_jobs()` reads `jobs/queued/{job_id}.json` specs
2. **Validate**: Check job kind is supported (scene_glb, scene_glb_blender, family_glb, family_glb_blender)
3. **Execute**: 
   - Write status.json to `jobs/running/` with timestamp
   - Call Blender (for `*_blender` kinds) or trimesh processor (for base kinds)
   - Capture output manifest (glb_path, bytes, etc.)
4. **Finalize**:
   - Move job from status=queued to status=done (with manifest)
   - Move job from status=queued to status=failed (with error) on exception
   - Move spec file from jobs/queued/ to target status folder

#### Logging Standard
All operations prefixed with `[VESTA][JOBS]` for consistent traceability:
```
[VESTA][JOBS] find: 2 queued jobs found
[VESTA][JOBS] queued: job_id_1 (kind: scene_glb)
[VESTA][JOBS] running: job_id_1 -> /path/to/jobs/running/job_id_1.json
[VESTA][JOBS] done: job_id_1 -> /path/to/jobs/done/job_id_1.json
```

## Disk Persistence Design

### Job Record Structure
```json
{
  "job_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "queued",
  "created_at": "2025-01-15T10:30:45.123456Z",
  "kind": "scene_glb",
  "finished_at": "2025-01-15T10:35:12.654321Z",  // Only when done/failed
  "manifest": { ... },                            // Only when done
  "error": "detailed error message"               // Only when failed
}
```

### Spec Structure (Queued Jobs)

**Scene Job:**
```json
{
  "job_id": "...",
  "kind": "scene_glb",
  "created_at": "...",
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

**Family Job:**
```json
{
  "job_id": "...",
  "kind": "family_glb_blender",
  "created_at": "...",
  "family_id": "wall_A",
  "spec": {
    "id": "wall_A",
    "vertices": [...],
    "faces": [...],
    ...
  }
}
```

## Status Lifecycle

```
┌─────────────────────────────────────────────────────────┐
│                    JOB SUBMISSION                       │
│  POST /vesta/jobs/submit → Returns immediately         │
│  Writes: jobs/queued/{job_id}.json (spec)              │
│  Writes: jobs/{job_id}.json (metadata, status=queued)  │
└──────────────────────┬──────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────┐
│               WORKER POLLING LOOP                       │
│  find_queued_jobs() → Process one at a time            │
│  Moves: jobs/queued/{job_id}.json → jobs/running/      │
│  Changes: status = running, updates timestamp          │
└──────────────────────┬──────────────────────────────────┘
                       │
           ┌───────────┴────────────┐
           │                        │
           ▼                        ▼
    ┌─────────────────────┐   ┌──────────────────┐
    │  Blender Runner     │   │  Trimesh Worker  │
    │  (for *_blender)    │   │  (for base kinds)│
    │  Executes Blender   │   │  Generates GLB   │
    │  Monitors process   │   │  Computes bytes  │
    │  Captures manifest  │   │  Returns manifest│
    └─────────────────────┘   └──────────────────┘
           │                        │
           └───────────┬────────────┘
                       │
           ┌───────────┴────────────┐
           │                        │
      [SUCCESS]               [FAILURE]
           │                        │
           ▼                        ▼
┌──────────────────────┐   ┌──────────────────────┐
│  Status = done       │   │  Status = failed     │
│  Write manifest      │   │  Write error field   │
│  Move job to done/   │   │  Move job to failed/ │
│  Move spec to done/  │   │  Move spec to failed/│
└──────────────────────┘   └──────────────────────┘
           │                        │
           └───────────┬────────────┘
                       │
       ┌───────────────┴────────────────┐
       │                                │
  GET /vesta/jobs/{job_id}          GET /vesta/jobs/{job_id}
  ├─ Returns status=done            ├─ Returns status=failed
  ├─ Includes manifest              ├─ Includes error field
  └─ GLB ready for download         └─ Reason for failure
```

## Architectural Benefits

| Feature | Before | After |
|---------|--------|-------|
| Job Submission | Blocks while generating GLB (~30-120s) | Returns in <100ms |
| Execution Model | Dual path (sync + async) | Unified queue-first |
| Endpoint Response | Varies by kind | Consistent for all kinds |
| Worker Role | Optional post-processing | Primary processor |
| Scalability | Limited (sync blocking) | Better (async pooling) |
| Error Handling | Inline exceptions | Deferred to worker status |
| Job Tracking | Status inferred from request | Status from disk |

## Template Reusability

This implementation serves as a **template for other engines** (Saturno, Mercurio, etc.) because:

1. **Constants defined consistently** - Copy JOB_STATUS_* and JOB_STATUSES
2. **Helpers are generic** - _jobs_dir(), _write_job(), _read_job() work for any job kind
3. **Logging standard** - [ENGINE][JOBS] prefix makes debugging consistent across platform
4. **Disk layout is portable** - Status-based directory structure works anywhere
5. **Worker pattern is reusable** - Same polling model scales to other engines
6. **No engine-specific dependencies** - Only requires AURION_DATA_DIR and job spec format

## Testing & Validation

See `QUEUE_ONLY_PIPELINE_TEST.md` for comprehensive test scenarios covering:

- Health and version endpoints
- All four job kinds (scene_glb, scene_glb_blender, family_glb, family_glb_blender)
- Queue listing and job status queries
- Worker execution and artifact generation
- Error cases and troubleshooting

## Code Cleanliness

✅ Removed all dead code (old sync/async discriminated paths)
✅ Simplified submit_job from ~200 lines to ~60 lines
✅ Single return path (no multiple return statements)
✅ Clear separation: FastAPI handles queuing, worker handles processing
✅ No syntax errors, passes Pylance validation

## Backward Compatibility

Response schema remains unchanged:
- `POST /vesta/jobs/submit` returns `{ok: true, job_id: "...", ts: "..."}`
- `GET /vesta/jobs/{job_id}` returns job metadata (status, created_at, kind, manifest if done)
- Clients can poll GET endpoint for status without code changes

---

**Status: Implementation Complete**

The Vesta engine is now running a pure queue-first architecture where all job processing is deferred to the async worker, making the API fast, scalable, and template-ready for other engines.

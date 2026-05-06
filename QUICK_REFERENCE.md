# Vesta Queue-Only Pipeline - Quick Reference

## What Changed

| Aspect | Before | After |
|--------|--------|-------|
| **submit_job behavior** | Sync GLB generation (30-120s) | Async queue (returns in <100ms) |
| **Supported kinds** | 2 (blender only) | 4 (all kinds) |
| **Queue model** | Dual path (sync/async) | Unified (always queue) |
| **Code size** | ~220 lines + handlers | ~60 lines |
| **Inline processing** | Heavy (trimesh, GLB export) | None (data only) |
| **Error handling** | FastAPI try/except | Worker deferred |

## Quick Start

### 1. Start Vesta Engine
```bash
cd aurion_bim
python -m uvicorn apps.vesta.engine_vesta_app:app --host 0.0.0.0 --port 8001
```

### 2. Submit a Job (Returns Immediately)
```bash
curl -X POST http://localhost:8001/vesta/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind": "scene_glb"}'
```

Returns:
```json
{"ok": true, "job_id": "...", "ts": "2025-01-..."}
```

### 3. Check Job Status
```bash
curl http://localhost:8001/vesta/jobs/{job_id}
```

**While queued:**
```json
{"job_id": "...", "status": "queued", "created_at": "...", "kind": "scene_glb"}
```

**After processing:**
```json
{
  "job_id": "...",
  "status": "done",
  "created_at": "...",
  "kind": "scene_glb",
  "finished_at": "...",
  "manifest": {
    "glb_path": "...",
    "glb_url": "/vesta/artifacts/...",
    "bytes": 1234567
  }
}
```

### 4. Run Worker (Async Processing)
```bash
python tools/blender_worker.py --once
```

Or continuous:
```bash
python tools/blender_worker.py --interval 2
```

## All Supported Job Kinds

```python
# Scene-based jobs (build from persistent levels/walls/doors/windows/slabs/roofs)
POST /vesta/jobs/submit { "kind": "scene_glb" }              # Trimesh ✓
POST /vesta/jobs/submit { "kind": "scene_glb_blender" }      # Blender (worker only)

# Family-based jobs (build from family spec)
POST /vesta/jobs/submit { "kind": "family_glb", "family_id": "wall_A" }              # Trimesh ✓
POST /vesta/jobs/submit { "kind": "family_glb_blender", "family_id": "wall_A" }      # Blender (worker only)
```

## Informational Endpoints

```bash
# Engine version
curl http://localhost:8001/vesta/version
# {"service": "vesta", "version": "1.1.0", "ts": "..."}

# Engine info (paths, Blender status)
curl http://localhost:8001/vesta/info
# {service, version, ts, data_dir, artifacts_dir, jobs_dir, blender_enabled, blender_exe}

# Health check
curl http://localhost:8001/vesta/health
# {"ok": true, "ts": "..."}

# Current queue
curl http://localhost:8001/vesta/jobs/queue
# {"queued_jobs": [...], "count": N, "ts": "..."}
```

## Disk Locations

```
aurion_data/vesta/jobs/
├── {job_id}.json               ← Job metadata (status, created_at, kind)
├── queued/
│   └── {job_id}.json           ← Spec (scene/family data for worker)
├── running/
│   └── {job_id}.json           ← Job being processed
├── done/
│   ├── {job_id}.json           ← Completed job (+ manifest)
│   └── {job_id}.json (spec)    ← Input spec for audit
└── failed/
    ├── {job_id}.json           ← Failed job (+ error field)
    └── {job_id}.json (spec)    ← Input spec for debugging

aurion_data/vesta/artifacts/
└── {job_id}_{scene|family}.glb  ← Generated GLB file
```

## Status Flow

```
SUBMIT
  ↓
[queued/]  ← Job sits here until worker picks it up
  ↓
[running/] ← Worker processing (Blender or Trimesh)
  ↓
[done/]    ← SUCCESS: GLB file generated, manifest available
   OR
[failed/]  ← ERROR: Error field populated, no GLB
```

## Testing Checklist

- [ ] Engine starts (health check passes)
- [ ] Queue endpoint returns empty list initially
- [ ] Submit scene_glb job → job_id returned
- [ ] Job appears in queue endpoint
- [ ] Job status shows "queued"
- [ ] Run worker once
- [ ] Job status changes to "done"
- [ ] Manifest appears with glb_url
- [ ] GLB file exists in artifacts/
- [ ] Submit family_glb_blender job
- [ ] Worker processes and generates GLB

## Architecture Decision Pending

**Current State:** Engine complete, worker needs update
- Worker currently processes Blender jobs only (`*_blender` kinds)
- Need to add trimesh processing for base kinds (`scene_glb`, `family_glb`)

**Decision Matrix:** See WORKER_IMPLEMENTATION_NOTES.md
- **Option A:** Worker handles all kinds (recommended)
- **Option B:** Separate trimesh worker (complex deployment)
- **Option C:** Hybrid (coupled processing)

## Common Issues

| Problem | Solution |
|---------|----------|
| submit returns error | Check Vesta logs for exceptions during spec write |
| Job stuck in queued | Start worker daemon: `python tools/blender_worker.py` |
| GLB not generated | Check worker logs, verify Blender path |
| Can't find job | Job moved to done/failed folder; check status endpoint |

## Key Files

| File | Purpose | Status |
|------|---------|--------|
| `apps/vesta/engine_vesta_app.py` | FastAPI engine, job submission, status tracking | ✅ Complete |
| `tools/blender_worker.py` | Worker daemon, job processing, async execution | ⏳ Needs update |
| `tools/blender_job_runner.py` | Blender-in-process execution script | ✅ No changes |
| `QUEUE_ONLY_IMPLEMENTATION.md` | Architecture documentation | ✅ Complete |
| `QUEUE_ONLY_PIPELINE_TEST.md` | Test scenarios and examples | ✅ Complete |
| `WORKER_IMPLEMENTATION_NOTES.md` | Worker design options and decisions | ✅ Complete |

## Next Steps

1. **Review:** Read QUEUE_ONLY_IMPLEMENTATION.md and WORKER_IMPLEMENTATION_NOTES.md
2. **Decide:** Choose Option A, B, or C for worker (Option A recommended)
3. **Test:** Follow QUEUE_ONLY_PIPELINE_TEST.md scenarios
4. **Update Worker:** If Option A chosen, I can implement the remaining code
5. **Template Other Engines:** Apply same pattern to Saturno, Mercurio, etc.

---

**Implementation Status: Phase 1 Complete ✅**

Engine refactored to queue-only architecture. Ready for worker implementation.


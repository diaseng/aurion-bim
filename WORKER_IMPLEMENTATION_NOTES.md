# Worker Implementation Notes - Unified Queue Model

## Current Status

The Vesta engine now queues ALL job kinds uniformly:
- `scene_glb` (trimesh-based scene generation)
- `scene_glb_blender` (Blender-based scene generation)
- `family_glb` (trimesh-based family generation)
- `family_glb_blender` (Blender-based family generation)

However, the worker (`tools/blender_worker.py`) currently:
- Filters for `*_blender` kinds only in `find_queued_jobs()` (line 118)
- Always calls `execute_blender_job()` in `process_job()` (line 222)

## Design Decision Needed

### Option A: Worker Handles All Kinds (Recommended)

Update worker to process all four kinds:

```python
def find_queued_jobs():
    """Find all jobs that are currently queued."""
    queued_folder = _jobs_dir(JOB_STATUS_QUEUED)
    queued = []
    for spec_file in queued_folder.glob("*.json"):
        job_id = spec_file.stem
        spec = read_spec(job_id)
        if spec and spec.get("kind") in ("scene_glb", "scene_glb_blender", "family_glb", "family_glb_blender"):
            queued.append(job_id)
    return queued

def process_job(job_id: str, blender_exec: str, runner_script: str):
    """Process a single queued job."""
    spec = read_spec(job_id)
    kind = spec.get("kind")
    
    write_status(job_id, JOB_STATUS_RUNNING)
    
    if kind in ("scene_glb_blender", "family_glb_blender"):
        # Use Blender runner
        success, result = execute_blender_job(job_id, spec, blender_exec, runner_script)
    elif kind in ("scene_glb", "family_glb"):
        # Use trimesh generator (inline or separate function)
        success, result = execute_trimesh_job(job_id, spec)
    else:
        success, result = False, f"Unknown job kind: {kind}"
    
    if success:
        write_status(job_id, JOB_STATUS_DONE, manifest=result)
        _move_spec(job_id, JOB_STATUS_DONE)
    else:
        write_status(job_id, JOB_STATUS_FAILED, error=result)
        _move_spec(job_id, JOB_STATUS_FAILED)
```

**Pros:**
- Single worker process handles all job kinds
- No need for separate trimesh processor
- Simpler deployment

**Cons:**
- Requires implementing `execute_trimesh_job()` in Python worker
- Adds trimesh dependency to worker (already used in engine anyway)
- Slower for trimesh jobs if Blender process overhead is avoided

**Implementation Tasks:**
1. Update `find_queued_jobs()` to include all four kinds
2. Add `execute_trimesh_job()` function that:
   - Reads spec (scene or family data)
   - Builds mesh using trimesh
   - Exports GLB
   - Returns manifest dict
3. Update `process_job()` to dispatch on kind
4. Test all four job kinds end-to-end

---

### Option B: Separate Processors (Current Implied Design)

Keep worker for Blender-only, create separate trimesh processor:

```
POST /vesta/jobs/submit
├─ scene_glb, family_glb → jobs/queued/
│   └─ Processed by: trimesh_worker.py (separate daemon)
│
└─ scene_glb_blender, family_glb_blender → jobs/queued/
    └─ Processed by: blender_worker.py (current)
```

**Pros:**
- Clear separation of concerns
- Blender process isolated from Python
- Can scale workers independently

**Cons:**
- Requires two different worker processes running
- More complex deployment
- Job kind routing logic needed

**Implementation Tasks:**
1. Create `tools/trimesh_worker.py` that:
   - Finds scene_glb and family_glb jobs
   - Builds meshes using trimesh and _build_scene(), _mesh_for_family()
   - Exports GLBs
   - Updates job status
2. Update current `blender_worker.py` to filter only *_blender kinds
3. Document running both workers in production

---

### Option C: Hybrid (Pragmatic)

Support both in worker with trimesh as fallback:

```python
def process_job(job_id: str, blender_exec: str, runner_script: str):
    """Process a single queued job."""
    spec = read_spec(job_id)
    kind = spec.get("kind")
    
    write_status(job_id, JOB_STATUS_RUNNING)
    
    if kind.endswith("_blender"):
        # Use Blender
        success, result = execute_blender_job(job_id, spec, blender_exec, runner_script)
    else:
        # Fall back to trimesh
        success, result = execute_trimesh_job(job_id, spec)
    
    # ... standard finalization
```

**Pros:**
- Single worker process
- Backward compatible with existing Blender jobs
- Flexibly supports both paths

**Cons:**
- Couples trimesh and Blender processing
- Blender process still runs even for trimesh jobs (if not carefully optimized)

---

## Current File References

**Worker:** `tools/blender_worker.py`
- Line 118: `find_queued_jobs()` filters for `*_blender` only
- Line 222: `process_job()` always calls Blender
- Line 65-71: `_jobs_dir(status)` helper (good)
- Line 192-203: `_move_spec(job_id, status)` helper (good)
- Line 112-176: `execute_blender_job()` function (reusable)

**Engine:** `apps/vesta/engine_vesta_app.py`
- Line 2115-2174: `submit_job()` queues all four kinds uniformly
- Contains logic for building specs from scene/family data

---

## Recommendation

**Implement Option A: Worker Handles All Kinds**

Rationale:
1. Simplest deployment (single worker process)
2. Follows unified queue philosophy
3. Trimesh dependency already in project
4. engine_vesta_app.py already has the functions needed (_build_scene, _mesh_for_family)
5. Worker can import from engine module or copy implementations

## Next Steps

**If implementing Option A:**
1. ✅ Verify engine changes are complete (DONE)
2. ⏳ Update worker's `find_queued_jobs()` to include all kinds
3. ⏳ Implement `execute_trimesh_job()` in worker using spec data
4. ⏳ Update `process_job()` routing logic
5. ⏳ Test scene_glb submission → worker processing → artifact
6. ⏳ Test family_glb submission → worker processing → artifact

---

**Status:** Engine refactoring complete. Worker implementation decision pending user input.

If you proceed with implementing Option A, I can:
- Update worker `find_queued_jobs()` and `process_job()`
- Add `execute_trimesh_job()` function with proper error handling
- Create test suite validating all four job kinds


# Quick Start: Engine Modules

## What's New?

- ✅ Shared utilities library (`libs/common/engine_module_utils.py`)
- ✅ Scaffolding tool (`tools/scaffold_engine_module.py`)
- ✅ Vesta refactored to use shared utilities (backward compatible)
- ✅ Saturno example generated from scaffold
- ✅ Full pattern documentation (`ENGINE_MODULES_PATTERN.md`)

---

## Create Your Own Module in 3 Steps

### Step 1: Generate Scaffold

```bash
cd /path/to/aurion_bim
python tools/scaffold_engine_module.py minerva "AI training module"
```

This creates:
- `apps/minerva/engine_minerva_app.py`
- `aurion_data/minerva/` (data directory)

### Step 2: Customize

Edit `apps/minerva/engine_minerva_app.py`:

```python
# 1. Add your Pydantic models
class ModelSpec(BaseModel):
    id: str
    input_data: Dict[str, Any]
    # ... your fields

# 2. Create entity file constants
MODELS_FILE = MINERVA_DIR / "models.json"

# 3. Implement CRUD endpoints
@app.get("/minerva/models")
async def list_models():
    items = _list_items(MODELS_FILE)
    return {"items": items, "count": len(items), "ts": now_iso()}

@app.post("/minerva/models")
async def create_model(spec: ModelSpec):
    out = _upsert_item(MODELS_FILE, spec.model_dump())
    return {"ok": True, "created": True, "item": out, "ts": now_iso()}

# ... implement GET, PUT, DELETE similarly
```

### Step 3: Run It

```bash
# Development (with hot-reload)
python apps/minerva/engine_minerva_app.py

# Visit http://localhost:8000/docs for interactive API docs
```

---

## Using Module Endpoints

### Health & Info

```bash
# Check if module is running
curl http://localhost:8000/minerva/health

# Get module info
curl http://localhost:8000/minerva/info
```

### Entity CRUD

Assuming you implemented models CRUD:

```bash
# List all models
curl http://localhost:8000/minerva/models

# Create model
curl -X POST http://localhost:8000/minerva/models \
  -H "Content-Type: application/json" \
  -d '{"id": "model_001", "input_data": {...}}'

# Get single model
curl http://localhost:8000/minerva/models/model_001

# Update model
curl -X PUT http://localhost:8000/minerva/models/model_001 \
  -H "Content-Type: application/json" \
  -d '{"id": "model_001", "input_data": {...}}'

# Delete model
curl -X DELETE http://localhost:8000/minerva/models/model_001
```

### Job Submission

```bash
# Submit a job
curl -X POST http://localhost:8000/minerva/jobs/train \
  -H "Content-Type: application/json" \
  -d '{"param1": "value1"}'

# Response: {"ok": true, "job_id": "uuid-...", "ts": "..."}

# Check job status
curl http://localhost:8000/minerva/jobs/uuid-...
```

---

## File Structure

After running scaffold:

```
apps/minerva/
├── engine_minerva_app.py            # Your module app
└── __init__.py

aurion_data/minerva/
├── items.json                       # Entity data (auto-created)
├── jobs/                            # Job status files
└── artifacts/                       # Generated outputs
```

---

## Shared Utilities API

Import from `libs/common/engine_module_utils.py`:

```python
from common.engine_module_utils import (
    # JSON I/O
    _read_json(path, default={}),
    _write_json(path, data),
    
    # CRUD helpers
    _list_items(path),              # Get all items
    _find_item(path, item_id),      # Get one item
    _upsert_item(path, item),       # Create/update
    _delete_item(path, item_id),    # Delete
    
    # Jobs
    _write_job(jobs_dir, job_id, data),
    _read_job(jobs_dir, job_id),
    
    # Utils
    now_iso(),                       # Current timestamp (ISO 8601)
    generate_job_id(),               # Generate unique ID
    ensure_module_dirs(name, base),  # Setup directory structure
    
    # Response models
    HealthResponse,
    InfoResponse,
    ListResponse,
    CreateResponse,
    UpdateResponse,
    DeleteResponse,
)
```

---

## Standard Endpoint Pattern

Every module should have these endpoints:

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/<module>/health` | GET | Health check |
| `/<module>/info` | GET | Module info & metadata |
| `/<module>/<entity>` | GET | List entities |
| `/<module>/<entity>` | POST | Create entity |
| `/<module>/<entity>/{id}` | GET | Get single entity |
| `/<module>/<entity>/{id}` | PUT | Update entity |
| `/<module>/<entity>/{id}` | DELETE | Delete entity |
| `/<module>/jobs/{job_name}` | POST | Submit job |
| `/<module>/jobs/{job_id}` | GET | Get job status |
| `/<module>/artifacts/{id}` | GET | Get artifact |

---

## Example Response Format

**List:**
```json
{
  "items": [{...}, {...}],
  "count": 2,
  "ts": "2026-03-03T10:30:00+00:00"
}
```

**Create:**
```json
{
  "ok": true,
  "created": true,
  "item": {...},
  "ts": "2026-03-03T10:30:00+00:00"
}
```

**Error:**
```json
{"detail": "Item not found"}
```

---

## Reference Implementations

- **Vesta** (`apps/vesta/engine_vesta_app.py`) — Full reference with complex logic
- **Saturno** (`apps/saturno/engine_saturno_app.py`) — Generated example from scaffold

---

## Environment Variables

Modules use these env vars (optional):

```bash
# Data directory (default: ./aurion_data)
export AURION_DATA_DIR=/path/to/data

# Module-specific port (default: 8000)
export MINERVA_PORT=8001

# Logging level
export LOG_LEVEL=info
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Module import fails | Make sure `libs/common/` is in Python path (scaffold handles this) |
| Data files not created | Use `ensure_module_dirs()` during app startup |
| JSON file is empty | Use `_read_json(path, default={"items": []})` |
| Port already in use | Change port via `<MODULE>_PORT` env var |
| 404 errors on endpoints | Check the path matches your module name (case-sensitive) |

---

## Next: Read Full Documentation

See [ENGINE_MODULES_PATTERN.md](ENGINE_MODULES_PATTERN.md) for comprehensive guide:

- Detailed pattern specification
- Best practices
- Common pitfalls
- Testing strategies
- Advanced customization

---

## Summary

1. **Bootstrap**: `python tools/scaffold_engine_module.py <name>`
2. **Implement**: Add models, CRUD endpoints, business logic
3. **Run**: `python apps/<name>/engine_<name>_app.py`
4. **Test**: Visit `http://localhost:8000/docs`
5. **Reference**: Check Vesta or see ENGINE_MODULES_PATTERN.md

Happy building! 🚀

# Aurion Engine Modules Pattern

## Overview

This document describes the standard pattern for implementing Aurion Engine modules (e.g., Vesta, Saturno, Minerva, etc). Following this pattern ensures:

- **Consistency**: All modules follow the same structure and conventions
- **Interoperability**: Modules can be composed and orchestrated easily
- **Maintainability**: Standardized patterns reduce complexity
- **Reusability**: Shared utilities minimize code duplication

---

## 1. Module Structure

Each engine module should have:

### 1.1 Directory Layout

```
apps/<module>/
├── engine_<module>_app.py    # Main FastAPI application
├── __init__.py               # Package marker
└── [optional app-specific modules]

aurion_data/<module>/
├── items.json                # Data storage (main entities)
├── jobs/                     # Job status files (job_id.json)
└── artifacts/                # Generated outputs (GLB, IFC, etc)
```

### 1.2 Configuration Constants

```python
APP_NAME = "engine_<module>"
APP_VERSION = "1.0.0"

AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
MODULE_DIR = ensure_module_dirs("<module>", AURION_DATA_DIR)

<MODULE>_DIR = MODULE_DIR["data_dir"]
JOBS_DIR = MODULE_DIR["jobs_dir"]
ARTIFACTS_DIR = MODULE_DIR["artifacts_dir"]

# Entity-specific files
ITEMS_FILE = <MODULE>_DIR / "items.json"
# ... other entity files
```

---

## 2. Endpoints Pattern

### 2.1 Standard Endpoints (Required)

Every module MUST implement these endpoints:

#### Health & Info

```python
GET  /<module>/health          # Returns {"status": "ok", "service": "...", "ts": "..."}
GET  /<module>/info            # Returns module metadata (version, paths, entity counts)
```

#### Jobs

```python
POST /<module>/jobs/<job_name>           # Submit a job, returns {"ok": True, "job_id": "..."}
GET  /<module>/jobs/{job_id}             # Get job status and result
GET  /<module>/artifacts/{artifact_id}   # Retrieve generated artifact
```

#### CRUD by Entity

For each entity (e.g., "walls", "rooms", "items"), implement:

```python
GET    /<module>/<entity>           # List all items
POST   /<module>/<entity>           # Create item
GET    /<module>/<entity>/{id}      # Get single item
PUT    /<module>/<entity>/{id}      # Update item
DELETE /<module>/<entity>/{id}      # Delete item
```

### 2.2 Standard Response Format

All responses follow this pattern:

**List Response:**
```json
{
  "items": [...],
  "count": 5,
  "ts": "2026-03-03T10:30:00+00:00"
}
```

**Create/Update Response:**
```json
{
  "ok": true,
  "created": true,
  "item": {...},
  "ts": "2026-03-03T10:30:00+00:00"
}
```

**Error Response:**
```json
{"detail": "Item not found"}
```

**Job Response:**
```json
{
  "job_id": "uuid-...",
  "status": "pending|running|done|error",
  "created_at": "2026-03-03T10:30:00+00:00",
  "finished_at": null,
  "kind": "...",
  "manifest": {...},
  "error": null
}
```

---

## 3. Data Persistence

### 3.1 JSON Format

All entity data is stored in JSON files with this structure:

```json
{
  "items": [
    {
      "id": "wall_001",
      "property1": "value1",
      ...
    },
    {...}
  ]
}
```

### 3.2 Using Shared Utilities

Import and use shared utilities from `libs/common/engine_module_utils.py`:

```python
from common.engine_module_utils import (
    _read_json, _write_json,      # Low-level JSON I/O
    _list_items, _find_item,       # Item queries
    _upsert_item, _delete_item,    # Item mutations
    _write_job, _read_job,         # Job persistence
    now_iso, generate_job_id,       # Utilities
)
```

### 3.3 CRUD Patterns

**List items:**
```python
items = _list_items(ITEMS_FILE)
return {"items": items, "count": len(items), "ts": now_iso()}
```

**Find item:**
```python
item = _find_item(ITEMS_FILE, item_id)
if not item:
    raise HTTPException(status_code=404, detail="item not found")
return item
```

**Create/Update:**
```python
item_dict = spec.model_dump()
item_dict["id"] = item_id
out = _upsert_item(ITEMS_FILE, item_dict)
return {"ok": True, "created": True, "item": out, "ts": now_iso()}
```

**Delete:**
```python
ok = _delete_item(ITEMS_FILE, item_id)
if not ok:
    raise HTTPException(status_code=404, detail="item not found")
return {"ok": True, "deleted": True, "id": item_id, "ts": now_iso()}
```

---

## 4. Creating a New Module

### 4.1 Using the Scaffold Generator

Use the provided scaffold generator to bootstrap a new module:

```bash
cd /path/to/aurion_bim
python tools/scaffold_engine_module.py <module_name> [description]
```

**Examples:**

```bash
# Basic usage
python tools/scaffold_engine_module.py saturno

# With custom description
python tools/scaffold_engine_module.py minerva "AI model training engine"
```

This creates:

- `apps/<module>/engine_<module>_app.py` — Main app with boilerplate endpoints
- `apps/<module>/__init__.py` — Package marker
- `aurion_data/<module>/` — Data directories (jobs, artifacts)

### 4.2 Customizing the Generated Module

Edit `apps/<module>/engine_<module>_app.py` to:

1. **Define Pydantic models** for your entities:
   ```python
   class WallSpec(BaseModel):
       id: str
       level_id: str = "L1"
       x1: float = 0.0
       y1: float = 0.0
       x2: float = 3.0
       y2: float = 0.0
       # ... more fields
   ```

2. **Create entity file constants**:
   ```python
   WALLS_FILE = <MODULE>_DIR / "walls.json"
   DOORS_FILE = <MODULE>_DIR / "doors.json"
   # ... other entities
   ```

3. **Implement CRUD endpoints**:
   ```python
   @app.get("/<module>/walls")
   async def list_walls():
       items = _list_items(WALLS_FILE)
       return {"items": items, "count": len(items), "ts": now_iso()}
   
   # ... GET by id, POST, PUT, DELETE
   ```

4. **Implement domain-specific logic**:
   - Job handlers
   - Complex computations
   - Integrations with other modules

### 4.3 Running the Module

```bash
# Direct execution (development)
python apps/saturno/engine_saturno_app.py

# With custom port and data directory
SATURNO_PORT=8001 AURION_DATA_DIR=/tmp/aurion python apps/saturno/engine_saturno_app.py

# Using uvicorn directly
uvicorn apps.saturno.engine_saturno_app:app --host 0.0.0.0 --port 8001
```

---

## 5. Shared Utilities Reference

### 5.1 JSON Persistence

**Read JSON (with default fallback):**
```python
data = _read_json(path, default={})
```

**Write JSON (creates parent dirs automatically):**
```python
_write_json(path, {"items": [...]})
```

### 5.2 CRUD Helpers

**List items from file:**
```python
items: List[Dict] = _list_items(ITEMS_FILE)
```

**Find single item by id:**
```python
item: Optional[Dict] = _find_item(ITEMS_FILE, "item_001")
```

**Create or update item:**
```python
item = {"id": "item_001", "name": "Wall", ...}
saved = _upsert_item(ITEMS_FILE, item)
```

**Delete item:**
```python
deleted: bool = _delete_item(ITEMS_FILE, "item_001")
```

### 5.3 Job Helpers

**Write job status:**
```python
_write_job(JOBS_DIR, job_id, {
    "job_id": job_id,
    "status": "running",
    "created_at": now_iso(),
    ...
})
```

**Read job status:**
```python
try:
    job = _read_job(JOBS_DIR, job_id)
except FileNotFoundError:
    raise HTTPException(status_code=404, detail="Job not found")
```

### 5.4 Utilities

**Generate ISO 8601 timestamp:**
```python
ts = now_iso()  # "2026-03-03T10:30:00+00:00"
```

**Generate unique job ID:**
```python
job_id = generate_job_id()  # UUID4 string
```

**Ensure & initialize module directories:**
```python
dirs = ensure_module_dirs("my_module", AURION_DATA_DIR)
# Returns: {"data_dir": ..., "jobs_dir": ..., "artifacts_dir": ...}
```

---

## 6. Example: Vesta Module

The [Vesta](../../apps/vesta/engine_vesta_app.py) module is the reference implementation.

It demonstrates:

- ✅ Entity models (FamilySpec, WallSpec, LevelSpec, etc)
- ✅ Consistent CRUD endpoints
- ✅ Complex domain logic (scene generation, GLB export, IFC generation)
- ✅ Job system with async processing
- ✅ Shared utility imports
- ✅ Standard response formats

---

## 7. Example: Generated Saturno Module

The [Saturno](../../apps/saturno/engine_saturno_app.py) module was generated from the scaffold and shows:

- ✅ Boilerplate structure
- ✅ Health/info endpoints
- ✅ Job submission endpoints
- ✅ Ready-to-customize CRUD framework

---

## 8. Best Practices

### 8.1 Data Validation

Use Pydantic models for all inputs:

```python
class WallSpec(BaseModel):
    id: str = Field(..., description="Unique ID")
    x1: float = Field(default=0.0)
    # ... validation rules via Field/validator
    
    @model_validator(mode="after")
    def validate_endpoints(self) -> "WallSpec":
        if self.x1 == self.x2 and self.y1 == self.y2:
            raise ValueError("Wall must have non-zero length")
        return self
```

### 8.2 Error Handling

Be consistent with HTTP status codes:

```python
# 404 - Not found
raise HTTPException(status_code=404, detail="Item not found")

# 400 - Bad request / validation
raise HTTPException(status_code=400, detail="Invalid input")

# 500 - Server error
raise HTTPException(status_code=500, detail="Processing failed")
```

### 8.3 Directory Structure

Keep modules self-contained:

```
apps/<module>/
├── engine_<module>_app.py      # All code in one file (recommended for MVP)
├── models.py                     # OR split: Pydantic models
├── handlers.py                   # OR split: Endpoint handlers
├── utils.py                      # OR split: Internal utilities
└── tests/
    └── test_<module>.py
```

### 8.4 Configuration via Environment

Support environment variables for flexibility:

```python
AURION_DATA_DIR = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
PORT = int(os.getenv(f"{MODULE_UPPER}_PORT", "8000"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "info")
```

---

## 9. Testing

### 9.1 Manual Testing

Use FastAPI's automatic docs:

```bash
# Run module
python apps/saturno/engine_saturno_app.py

# Visit: http://localhost:8000/docs (Swagger UI)
# Or: http://localhost:8000/redoc (ReDoc)
```

### 9.2 Integration Testing

Example test structure:

```python
import pytest
from fastapi.testclient import TestClient
from apps.saturno.engine_saturno_app import app

client = TestClient(app)

def test_health():
    resp = client.get("/saturno/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

def test_create_item():
    resp = client.post("/saturno/items", json={"id": "test_001", ...})
    assert resp.status_code == 200
    assert resp.json()["ok"] is True
```

---

## 10. Common Pitfalls

| Issue | Solution |
|-------|----------|
| Module paths not found | Use `sys.path.insert(0, ...)` before imports |
| Data directory doesn't exist | Use `ensure_module_dirs()` or manually create during init |
| JSON file not found (during reads) | Use `_read_json(..., default={})` to provide fallback |
| Concurrent access issues | Use atomic writes (temp file + rename) or add locking if needed |
| Inconsistent timestamps | Always use `now_iso()` from utils |
| Different error response formats | Use `HTTPException` with consistent status codes and messages |

---

## 11. Next Steps

- [ ] Create your module: `python tools/scaffold_engine_module.py <name>`
- [ ] Define your domain models (Pydantic classes)
- [ ] Implement CRUD endpoints for your entities
- [ ] Add domain-specific logic (jobs, complex operations)
- [ ] Write tests
- [ ] Document your module's API

---

## References

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Shared Utilities](../../libs/common/engine_module_utils.py)
- [Vesta Reference Implementation](../../apps/vesta/engine_vesta_app.py)
- [Saturno Generated Example](../../apps/saturno/engine_saturno_app.py)

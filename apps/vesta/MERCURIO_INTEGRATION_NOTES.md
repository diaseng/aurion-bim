# Vesta from_mercurio_import Endpoint - Implementation Summary

## Overview
Added a new endpoint to Vesta that integrates with Mercurio imports. The endpoint reads an IFC file imported by Mercurio and creates a minimal scene with proxy elements.

## Files Modified/Created

### 1. [apps/vesta/engine_vesta_app.py](../engine_vesta_app.py)
**Added:**
- New endpoint: `POST /vesta/scene/from_mercurio_import`
- New Pydantic model: `FromMercurioImportInput`
- Handler function: `scene_from_mercurio_import()`

**No breaking changes:**
- All existing endpoints remain unchanged
- No modification to existing schemas or routes
- New endpoint is isolated and self-contained

### 2. Test Scripts
- [test_from_mercurio.ps1](../test_from_mercurio.ps1) - PowerShell test suite (Windows)
- [test_from_mercurio_curl.sh](../test_from_mercurio_curl.sh) - Bash/curl examples

## Endpoint Details

### POST /vesta/scene/from_mercurio_import

**Purpose:** Build a minimal Vesta scene from a Mercurio IFC import

**Request Body:**
```json
{
  "import_id": "550e8400-e29b-41d4-a716-446655440000",
  "level_id": "L1"
}
```

**Response:**
```json
{
  "ok": true,
  "ts": "2026-03-04T12:00:00Z",
  "import_id": "550e8400-e29b-41d4-a716-446655440000",
  "created_counts": {
    "walls": 2,
    "slabs": 1,
    "doors": 1,
    "windows": 1,
    "levels": 1
  },
  "notes": [
    "Created default level L1",
    "Created 2 walls (approx from IFC count)",
    "Created 1 slabs (approx from IFC count)",
    "Created 1 doors (approx from IFC count: 1)",
    "Created 1 windows (approx from IFC count: 1)",
    "All dimensions are approximate and may need refinement"
  ]
}
```

## Implementation Details

### Behavior

1. **Locate Import**
   - Reads from: `<AURION_DATA_DIR>/mercurio/imports/{import_id}.ifc`
   - Also checks manifest: `<AURION_DATA_DIR>/mercurio/imports/{import_id}.json` (optional)

2. **Parse IFC**
   - Lightweight string counting: IfcWall, IfcSlab, IfcDoor, IfcWindow
   - Deterministic count-based entity creation

3. **Create Level** 
   - Checks if `level_id` (default "L1") exists
   - Creates it if missing with elevation 0.0

4. **Create Elements**
   - **Walls:** One per detected IfcWall in IFC
     - ID: `W_MERC_{import_id_prefix}_{seq}`
     - Default: 3m length, 2.8m height, 0.15m thickness
     - Positioned sequentially along X axis (4m spacing)
   
   - **Slabs:** One per detected IfcSlab in IFC
     - ID: `S_MERC_{import_id_prefix}_{seq}`
     - Default: 6m × 4m polygon, 0.12m thickness
   
   - **Doors:** Up to 3, spread across walls
     - ID: `D_MERC_{import_id_prefix}_{seq}`
     - Attached to first N walls
     - Default: 0.9m wide, 2.1m high
   
   - **Windows:** Up to 3, spread across walls
     - ID: `WIN_MERC_{import_id_prefix}_{seq}`
     - Attached to first N walls
     - Default: 1.2m wide, 1.0m high, 1.1m sill

5. **Return Summary**
   - Count of created elements
   - List of notes explaining what was created
   - All with approximate/placeholder dimensions

### Design Decisions

- **Proxy Elements:** Uses default dimensions because IFC lightweight parsing doesn't extract geometry
- **Stable IDs:** Uses import_id prefix + sequence to ensure deterministic IDs
- **Limits:** Caps doors/windows at 3 to avoid excessive creation from large IFC files
- **No Mutation of Mercurio:** Only reads from Mercurio, doesn't modify its data
- **Idempotent:** Can be called multiple times (elements will be upserted)

## Pipeline Integration

### Typical Flow
```
User/API
  ↓
POST /mercurio/import/ifc (upload IFC)
  ↓
GET /mercurio/imports/{import_id}/manifest
  (get entity counts)
  ↓
POST /vesta/scene/from_mercurio_import
  (build approximate scene)
  ↓
User refines scene in Vesta UI
  ↓
GET /vesta/scene/summary or POST /vesta/jobs/submit
  (export or render)
```

### Energy Flow: Mercurio → Vesta → Saturno
```
Mercurio (IFC Input)
  ├─ imports/{import_id}.ifc
  └─ imports/{import_id}.json (manifest)
      ↓
Vesta (Scene Assembly)
  ├─ levels.json (L1 created)
  ├─ walls.json (W_MERC_* created)
  ├─ slabs.json (S_MERC_* created)
  ├─ doors.json (D_MERC_* created)
  └─ windows.json (WIN_MERC_* created)
      ↓
Saturno (Cost Estimation)
  └─ Can now estimate from refined scene
      or read original /vesta/scene/from_mercurio_import output
```

## Testing

### Quick Test (PowerShell)
```powershell
# Run the full integration test
& "C:\path\to\apps\vesta\test_from_mercurio.ps1"
```

This test will:
1. Create a test IFC import with Mercurio
2. Build a scene from that import
3. Verify all elements were created
4. Display summary

### Manual Test (curl)
```bash
# 1. First, import IFC with Mercurio
curl -X POST "http://localhost:8002/mercurio/import/ifc?filename=test.ifc" \
  -H "Content-Type: text/plain" \
  -d "ISO-10303-21; ... END-ISO-10303-21;"

# Returns: { "ok": true, "import_id": "..." }
IMPORT_ID="550e8400-e29b-41d4-a716-446655440000"

# 2. Build scene from that import
curl -X POST http://localhost:8000/vesta/scene/from_mercurio_import \
  -H "Content-Type: application/json" \
  -d '{"import_id": "'$IMPORT_ID'", "level_id": "L1"}'

# 3. Verify elements
curl http://localhost:8000/vesta/walls
curl http://localhost:8000/vesta/slabs
curl http://localhost:8000/vesta/doors
curl http://localhost:8000/vesta/windows
```

## Safety & Compatibility

✅ **No Breaking Changes:**
- All existing endpoints unchanged
- No modification to existing schemas
- New endpoint is additive only

✅ **Data Isolation:**
- Only reads from Mercurio (doesn't write)
- Creates new Vesta elements (doesn't modify existing)
- Idempotent (safe to call multiple times)

✅ **Error Handling:**
- Returns 404 if import_id not found
- Returns 400 for other errors
- Includes detailed notes in response

## Known Limitations

1. **No Geometry Extraction:** Uses default/approximate dimensions
2. **Lightweight Parsing:** Only counts entities, doesn't extract properties
3. **Limited Element Creation:** Caps doors/windows at 3
4. **No Coordinate Transform:** Uses local coordinates only
5. **No Material Mapping:** Uses generic materials

## Future Enhancements

- [ ] IfcOpenShell integration for geometry extraction
- [ ] Automatic coordinate extraction from IFC
- [ ] Material/property mapping
- [ ] Automatic spatial arrangement (no overlap)
- [ ] Face geometry extraction (walls as quads, not lines)
- [ ] Opening/void handling
- [ ] Relationship preservation (door→wall, window→wall)

## Code Snippet

```python
@app.post("/vesta/scene/from_mercurio_import")
async def scene_from_mercurio_import(inp: FromMercurioImportInput):
    # 1. Locate Mercurio import file
    # 2. Read and count IFC entities
    # 3. Ensure Level exists
    # 4. Create placeholder walls, slabs, doors, windows
    # 5. Return summary with created_counts and notes
```

## Status

✅ **v1.0.0 - COMPLETE**
- Core endpoint implemented
- Safe integration with Mercurio
- No breaking changes
- Test suite included
- Documentation complete

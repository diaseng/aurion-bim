# Saturno v1 (5D) Engine - Implementation Summary

## Overview
Implemented Saturno v1 with:
- Simple cost estimation engine for BIM elements
- Two input sources: SceneSpec JSON and IFC files
- Deterministic calculations without heavy dependencies
- Stable JSON schema for future extension

## Files Modified/Created

### 1. [apps/saturno/engine_saturno_app.py](../engine_saturno_app.py)
**Main engine implementation** with:
- 3 new endpoints (GET /pricebook, POST /estimate/from_scene_spec, POST /estimate/from_ifc)
- Pydantic models for data validation
- Helper functions for area/cost calculations
- Basic IFC parsing (element counting)
- Error handling and logging

### 2. [aurion_data/saturno/pricebook.json](../../aurion_data/saturno/pricebook.json)
**Default pricebook** with 4 SINAPI items:
- SINAPI_001: Parede (wall) - m2 @ R$150
- SINAPI_002: Laje (slab) - m2 @ R$200
- SINAPI_003: Porta (door) - un @ R$500
- SINAPI_004: Janela (window) - un @ R$300

### 3. Test Scripts
- [test_saturno.ps1](../test_saturno.ps1) - PowerShell test suite (Windows)
- [test_saturno_curl.sh](../test_saturno_curl.sh) - Bash/curl examples

## Endpoints

### GET /{ENGINE_NAME}/pricebook
Retrieve current pricebook with all pricing items.

**Response:**
```json
{
  "ok": true,
  "ts": "2026-03-04T...Z",
  "schema": "saturno.pricebook.v1",
  "currency": "BRL",
  "items": [...],
  "count": 4
}
```

### POST /{ENGINE_NAME}/estimate/from_scene_spec
Calculate cost estimate from SceneSpec v1 JSON.

**Input:**
```json
{
  "scene_spec": {
    "walls": [{"id": "W1", "x1": 0, "y1": 0, "x2": 10, "y2": 0, "height_m": 3.0}],
    "slabs": [{"id": "S1", "polygon": [[0, 0], [10, 0], [10, 8], [0, 8]]}],
    "doors": [{"id": "D1", ...}],
    "windows": [{"id": "WIN1", ...}]
  }
}
```

**Output:**
```json
{
  "ok": true,
  "ts": "2026-03-04T...Z",
  "source": "scene_spec",
  "totals": {"cost_total": 4050.0, "currency": "BRL"},
  "items": [
    {
      "code": "SINAPI_001",
      "name": "Parede alvenaria (m2)",
      "unit": "m2",
      "qty": 86.0,
      "unit_cost": 150.0,
      "cost": 12900.0,
      "links": {"element_ids": ["W1", "W2"]}
    },
    ...
  ],
  "notes": []
}
```

### POST /{ENGINE_NAME}/estimate/from_ifc
Calculate cost estimate from IFC file content or URL.

**Input (with content):**
```json
{
  "ifc_content": "IfcWall\nIfcWall\nIfcSlab\nIfcDoor\nIfcDoor\nIfcWindow"
}
```

**Input (with URL):**
```json
{
  "ifc_url": "https://example.com/model.ifc"
}
```

**Note:** IFC parsing is currently basic - counts IfcWall/IfcSlab/IfcDoor/IfcWindow elements and applies standard avg dimensions:
- Wall: 12 m2 per element (3m height × 4m length)
- Slab: 50 m2 per element

## Calculation Logic

### Walls (from_scene_spec)
- Formula: **length × height**
- Length: √((x2-x1)² + (y2-y1)²)
- Aggregated by SINAPI_001

### Slabs (from_scene_spec)
- Formula: Shoelace polygon area (XY plane)
- Aggregated by SINAPI_002

### Doors
- Simply counted (units)
- Applied at SINAPI_003

### Windows
- Simply counted (units)
- Applied at SINAPI_004

### Total Cost
- Sum of (qty × unit_cost) for all items

## Testing

### Quick Test (PowerShell Windows)
```powershell
# Run the test suite
& "C:\path\to\apps\saturno\test_saturno.ps1"
```

### Manual Test (curl)
```bash
# Get pricebook
curl http://localhost:8001/saturno/pricebook

# Estimate from scene_spec
curl -X POST http://localhost:8001/saturno/estimate/from_scene_spec \
  -H "Content-Type: application/json" \
  -d '{"scene_spec": {...}}'

# Estimate from IFC
curl -X POST http://localhost:8001/saturno/estimate/from_ifc \
  -H "Content-Type: application/json" \
  -d '{"ifc_content": "..."}'
```

## Schema Design (Stable)

Output schema is designed for backward compatibility:
- ✅ Can add new fields to `items` (client ignores unknown fields)
- ✅ Can add new top-level fields to response
- ✅ `totals` dict is extensible (e.g., add "tax_rate")
- ❌ DO NOT remove/rename existing required fields
- ❌ DO NOT change `source` enum values without versioning

## Known Limitations

1. **IFC Parsing**: Currently counts elements only, does not extract geometry
2. **Scene Spec**: Only processes walls, slabs, doors, windows (roofs/stairs not yet implemented)
3. **Pricebook**: Hard-coded SINAPI codes in calculation logic (would need refactor for dynamic CUSTOM codes)
4. **Async IFC Fetch**: URL support is logged but not fetched (infrastructure for future)

## Future Enhancements

- [ ] Full IFC geometry extraction (with ifcopenshell or lightweight parser)
- [ ] Dynamic pricebook item matching by category
- [ ] Tax/fee calculation
- [ ] Multi-phase estimates
- [ ] Discount/adjustment factors
- [ ] Export to PDF/Excel
- [ ] Historical cost tracking

## Dependencies

- FastAPI (already in project)
- Pydantic (already in project)
- Standard library only (json, math, pathlib)

No new external dependencies required.

## Integration Notes

- Engine follows Aurion standard module pattern
- Reuses `aurion_core` helpers (logging, paths, timestamps)
- Respects `AURION_DATA_DIR` environment variable
- Does not modify other modules

# Aurion BIM System Architecture

Complete system architecture diagram showing data flow between all components.

---

## High-Level System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     AURION BIM Pipeline                         │
└─────────────────────────────────────────────────────────────────┘

    User Input
    ┌─────────────────┐
    │  BIM Model      │
    │  (Revit/etc)    │
    └────────┬────────┘
             │
             ▼
    ┌─────────────────────────────────────────┐
    │   MERCURIO v1                           │
    │   IFC Import Gateway                    │
    │                                         │
    │   POST /mercurio/import/ifc            │
    │   ↓                                    │
    │   • Parse IFC                          │
    │   • Count entities (W/S/D/WIN)        │
    │   • Extract BBox                       │
    │   • Create manifest                    │
    │   ↓                                    │
    │   aurion_data/mercurio/imports/       │
    │   ├── {import_id}.ifc                  │
    │   └── {import_id}.json                 │
    └────────┬─────────────────────────────┘
             │ (import_id)
             ▼
    ┌─────────────────────────────────────────┐
    │   VESTA v2                              │
    │   Scene Assembly                        │
    │                                         │
    │  POST /vesta/scene/from_mercurio      │
    │   ↓                                    │
    │   • Read Mercurio .ifc                │
    │   • Count entities                     │
    │   • Create Level L1 (default)         │
    │   • Generate proxy elements:          │
    │     - Walls (W_MERC_*)                │
    │     - Slabs (S_MERC_*)                │
    │     - Doors (D_MERC_*)                │
    │     - Windows (WIN_MERC_*)            │
    │   ↓                                    │
    │   aurion_data/vesta/                  │
    │   ├── walls/                          │
    │   ├── slabs/                          │
    │   ├── doors/                          │
    │   ├── windows/                        │
    │   └── levels/                         │
    └────────┬─────────────────────────────┘
             │ (scene with elements)
             ▼
    ┌─────────────────────────────────────────┐
    │   SATURNO v1                            │
    │   Cost Estimation Engine                │
    │                                         │
    │  POST /saturno/estimate/from_scene    │
    │   ↓                                    │
    │   • Parse scene elements               │
    │   • Calculate quantities:              │
    │     - Area (m²) for walls/slabs       │
    │     - Count for doors/windows         │
    │   • Look up prices from SINAPI        │
    │   • Aggregate costs                   │
    │   ↓                                    │
    │   Response: {                         │
    │     total_cost, items[], warnings[]  │
    │   }                                   │
    └────────┬─────────────────────────────┘
             │
    ┌────────▼─────────────────────────────────┐
    │        SINAPI Database (Prices)          │
    │                                          │
    │   aurion_data/sinapi/db/sinapi.sqlite   │
    │   ├── sinapi_prices                     │
    │   ├── sinapi_compositions               │
    │   └── sinapi_sources                    │
    └────────────────────────────────────────┘
```

---

## Detailed Component Architecture

### 1. MERCURIO (IFC Import Gateway)

**Location:** `apps/mercurio/engine_mercurio_app.py`

**HTTP Endpoints:**
```
POST   /mercurio/import/ifc               Import IFC file
GET    /mercurio/imports/{import_id}      Retrieve IFC
GET    /mercurio/imports/{import_id}/manifest   Get metadata
```

**Internal Data Flow:**
```
Request (IFC file)
    ↓
validate_file()
    ↓
parse_ifc_lightweight()
    │
    ├─→ extract_entity_counts()
    │   ├─ IfcWall count (regex-based)
    │   ├─ IfcSlab count
    │   ├─ IfcDoor count
    │   └─ IfcWindow count
    │
    └─→ extract_bounding_box()
        ├─ Min/Max X, Y, Z coords
        └─ from VERTEX/IFCCARTESIANPOINT

save_import()
    │
    ├─→ aurion_data/mercurio/imports/{import_id}.ifc
    │
    └─→ aurion_data/mercurio/imports/{import_id}.json
        {
          "import_id": "abc123...",
          "filename": "model.ifc",
          "timestamp": "2026-01-15T10:30:00",
          "file_size_bytes": 524288,
          "sha256": "def456...",
          "entity_counts": {
            "walls": 12,
            "slabs": 4,
            "doors": 8,
            "windows": 16
          },
          "bounding_box": {
            "min_x": 0.0, "max_x": 100.0,
            "min_y": 0.0, "max_y": 80.0,
            "min_z": 0.0, "max_z": 12.0
          }
        }

Response
    ↓
{
  "ok": true,
  "import_id": "abc123...",
  "manifest": { ... }
}
```

---

### 2. VESTA (Scene Assembly)

**Location:** `apps/vesta/engine_vesta_app.py`

**New Endpoint:**
```
POST /vesta/scene/from_mercurio_import

Request JSON:
{
  "import_id": "abc123...",
  "level_id": "L1" (optional, defaults to "L1")
}

Response:
{
  "ok": true,
  "ts": "2026-01-15T10:35:00",
  "created_counts": {
    "walls": 12,
    "slabs": 4,
    "doors": 8,
    "windows": 16,
    "levels": 1
  },
  "notes": []
}
```

**Internal Data Flow:**
```
Request (import_id)
    ↓
load_mercurio_manifest()
    ↓ (read {import_id}.json)
extract_entity_counts()
    ↓ (walls, slabs, doors, windows)
    
create_or_use_level()
    │
    ├─→ Check if level_id exists
    ├─→ If not: create with default settings
    └─→ Record level in aurion_data/vesta/levels/

generate_proxy_walls()
    │
    ├─→ For each of N walls:
    │   │
    │   ├─ ID: W_MERC_{import_id[:8]}_{seq}
    │   ├─ Dimensions: 3.0m width × 2.8m height
    │   ├─ Position: sequential along X axis (0m, 3m, 6m, ...)
    │   ├─ Level: L1
    │   └─ (upsert to aurion_data/vesta/walls/)
    │
    └─→ Created walls list

generate_proxy_slabs()
    │
    ├─→ For each of N slabs:
    │   │
    │   ├─ ID: S_MERC_{import_id[:8]}_{seq}
    │   ├─ Dimensions: 6.0m × 4.0m
    │   ├─ Level: L1
    │   └─ (upsert to aurion_data/vesta/slabs/)
    │
    └─→ Created slabs list

generate_proxy_doors()
    │
    ├─→ For each of N doors:
    │   │
    │   ├─ ID: D_MERC_{import_id[:8]}_{seq}
    │   ├─ Dimensions: 0.9m width × 2.1m height
    │   ├─ Attach to: first N walls (if available)
    │   ├─ Offset: 0.5m from wall start
    │   ├─ Level: L1
    │   └─ (upsert to aurion_data/vesta/doors/)
    │
    └─→ Created doors list

generate_proxy_windows()
    │
    ├─→ For each of N windows:
    │   │
    │   ├─ ID: WIN_MERC_{import_id[:8]}_{seq}
    │   ├─ Dimensions: 1.2m width × 1.0m height
    │   ├─ Sill height: 1.1m
    │   ├─ Attach to: first N walls (if available)
    │   ├─ Offset: 0.5m from wall start
    │   ├─ Level: L1
    │   └─ (upsert to aurion_data/vesta/windows/)
    │
    └─→ Created windows list

Return response with all created counts
```

**Storage Structure After Scene Creation:**
```
aurion_data/vesta/
├── levels/
│   └── L1.json
│       {
│         "id": "L1",
│         "name": "Level 1",
│         "elevation_m": 0.0,
│         "height_m": 3.2,
│         "elements_count": 40
│       }
│
├── walls/
│   ├── W_MERC_abc12345_001.json  (3.0m × 2.8m @ x=0.0m)
│   ├── W_MERC_abc12345_002.json  (3.0m × 2.8m @ x=3.0m)
│   └── ... (12 total)
│
├── slabs/
│   ├── S_MERC_abc12345_001.json  (6.0m × 4.0m)
│   └── ... (4 total)
│
├── doors/
│   ├── D_MERC_abc12345_001.json  (0.9m × 2.1m, on wall W_*_001)
│   └── ... (8 total)
│
└── windows/
    ├── WIN_MERC_abc12345_001.json (1.2m × 1.0m @ sill 1.1m, on wall W_*_001)
    └── ... (16 total)
```

---

### 3. SATURNO (Cost Estimation)

**Location:** `apps/saturno/engine_saturno_app.py`

**HTTP Endpoints:**
```
GET    /saturno/pricebook                           Fetch current prices
POST   /saturno/estimate/from_scene_spec           Estimate from JSON
POST   /saturno/estimate/from_ifc                   Estimate from IFC file
```

**From Scene Spec Flow:**
```
POST /saturno/estimate/from_scene_spec
{
  "walls": [
    {
      "id": "W1",
      "x1": 0.0, "y1": 0.0,
      "x2": 10.0, "y2": 0.0,
      "height_m": 3.0
    }
  ],
  "slabs": [...],
  "doors": [...],
  "windows": [...]
}
    ↓
parse_request()
    ↓
for each wall:
  calc_length_m() = sqrt((x2-x1)² + (y2-y1)²)
  calc_area_m2() = length × height
    ↓ (10m × 3m = 30m²)
    
for each slab:
  calc_polygon_area_m2() = shoelace formula
    ↓ (e.g., 80m²)
    
count doors: N
count windows: N
    ↓
lookup_prices(uf="SP", month="auto")
  SINAPI_001 (wall) → R$ 150.00/m²
  SINAPI_002 (slab) → R$ 200.00/m²
  SINAPI_003 (door) → R$ 500.00/un
  SINAPI_004 (window) → R$ 300.00/un
    ↓
calculate_costs()
  walls:   30m² × R$150 = R$4,500
  slabs:   80m² × R$200 = R$16,000
  doors:    1un × R$500 = R$500
  windows:  1un × R$300 = R$300
  ┌─────────────────────────
  TOTAL: R$21,300
    ↓
return {
  "ok": true,
  "total_cost": 21300.00,
  "currency": "BRL",
  "items": [
    {
      "type": "wall",
      "code": "SINAPI_001A",
      "description": "Alvenaria comum",
      "unit": "m²",
      "qty": 30,
      "unit_price": 150.00,
      "cost": 4500.00
    },
    ...
  ],
  "warnings": []
}
```

**From IFC Flow:**
```
POST /saturno/estimate/from_ifc
{
  "ifc_content": "STEP file content..."
}
    ↓
parse_ifc_lightweight()
    │
    ├─→ count_ifcwall() = 12
    ├─→ count_ifcslab() = 4
    ├─→ count_ifcdoor() = 8
    └─→ count_ifcwindow() = 16
    ↓
apply_standard_dimensions()
    │
    ├─→ walls: 12 × (3m × 2.8m × density) → area m²
    ├─→ slabs: 4 × (6m × 4m) → area m²
    ├─→ doors: 8 × 1 unit
    └─→ windows: 16 × 1 unit
    ↓
lookup_prices_and_aggregate()
    ↓
return estimate response (same format as scene_spec)
```

**Next Integration (Planned):**
```
Replace hardcoded pricebook with SINAPI database:

load_pricebook() [CURRENT]
    ├─ Return hardcoded JSON {SINAPI_001: 150, ...}
    └─ Static prices

↓↓↓ BECOMES ↓↓↓

query_sinapi_prices() [PLANNED]
    ├─ Connect to aurion_data/sinapi/db/sinapi.sqlite
    ├─ SELECT WHERE month=?, uf=?, code=?
    ├─ If found: return SINAPI price
    └─ If not found: return CUSTOM_* estimate or warn
```

---

### 4. SINAPI (Pricing Database)

**Location:** `tools/sinapi_ingest.py`

**Pipeline Phases:**

```
Phase 1: File Scanning
    ↓
scan_sinapi_docs()
    │
    ├─ Recurse sinapi/ folder
    ├─ Index all files: .pdf, .xlsx, .csv, .txt, .md, .doc, .docx, .json, .png, .jpg
    ├─ Compute SHA256 per file
    └─ Record metadata
    ↓
    [file_index.json]
    {
      "files": [
        {
          "path": "SINAPI-2026-01-precos/sinapi_sp_2026_01.xlsx",
          "filename": "sinapi_sp_2026_01.xlsx",
          "size_bytes": 2048576,
          "mtime": 1700000000,
          "sha256": "abc123...",
          "tags": ["xlsx", "2026-01", "SP"],
          "month": "2026-01"
        },
        ...
      ]
    }

┌──────────────────────────────────────────────────────┐

Phase 2: PDF Extraction (Optional)
    ↓
extract_pdf_text() [for each .pdf]
    │
    ├─ PyPDF2.extract_pages()
    ├─ Per page: extract text
    ├─ Chunk into ~500 chars
    └─ Write JSONL with metadata
    ↓
    aurion_data/sinapi/kb_jsonl/sinapi_docs_2026-01.jsonl
    {
      "id": "chunk_001",
      "text": "Código 001 - Alvenaria...",
      "metadata": {
        "source_path": "...",
        "sha256": "...",
        "chunk_index": 0,
        "tags": ["pdf", "2026-01"]
      }
    }
    {
      "id": "chunk_002",
      ...
    }

┌──────────────────────────────────────────────────────┐

Phase 3: XLSX Ingestion (Core)
    ↓
find_xlsx_files()
    ↓ (locate in SINAPI-2026-01-formato-xlsx/)
    ├─ sinapi_sp_2026_01.xlsx
    ├─ sinapi_rj_2026_01.xlsx
    ├─ sinapi_mg_2026_01.xlsx
    └─ sinapi_rs_2026_01.xlsx
    ↓
for_each_xlsx():
    │
    ├─ detect_column_mapping()
    │   └─ Regex heuristics find:
    │       code ← 'código' | 'code' | 'código.*'
    │       description ← 'descrição' | 'description' | 'desc.*'
    │       unit ← 'unidade' | 'unit' | 'und.*'
    │       value ← 'valor' | 'value' | 'preço' | 'price'
    │
    ├─ read_with_pandas()
    │
    ├─ normalize_data()
    │   ├─ strip whitespace
    │   ├─ lowercase strings
    │   └─ convert value to float
    │
    └─ insert_or_replace_into_db()
        └─ UNIQUE(month, uf, code)
            ↓ (enables idempotent monthly updates)

    Database INSERT:
    ↓
    INSERT OR REPLACE INTO sinapi_prices
      (month, uf, code, description, unit, value, source_file, inserted_at)
    VALUES ('2026-01', 'SP', '001', 'Alvenaria...', 'm²', 150.50, '...', now())

┌──────────────────────────────────────────────────────┐

Phase 4: Parquet Export
    ↓
export_parquet()
    │
    ├─ Query SQLite for month
    ├─ Convert to Pandas DataFrame
    └─ Write to Parquet (columnar format)
    ↓
    aurion_data/sinapi/parquet/
    ├── sinapi_prices_2026-01.parquet
    ├── sinapi_compositions_2026-01.parquet
    └── sinapi_sources_2026-01.parquet

┌──────────────────────────────────────────────────────┐

Phase 5: Report Generation
    ↓
generate_reports()
    │
    ├─ report.json
    │   {
    │     "timestamp": "2026-01-15T12:00:00",
    │     "month": "2026-01",
    │     "files": {
    │       "total": 42,
    │       "by_type": {"xlsx": 4, "pdf": 38}
    │     },
    │     "database": {
    │       "prices_inserted": 2500,
    │       "compositions_inserted": 150,
    │       "sources_inserted": 42
    │     },
    │     "errors": {
    │       "total": 2,
    │       "scan_errors": [],
    │       "ingest_errors": [...]
    │     }
    │   }
    │
    ├─ report.md
    │   (human-readable summary with error list)
    │
    ├─ sample_queries.sql
    │   (SATURNO integration queries)
    │   - Top 20 items by price
    │   - Items by unit type
    │   - Missing unit values
    │   - Keyword search examples
    │   - By UF distribution
    │
    └─ sanity_checks.txt
        (data quality report)
        - Top 20 by price
        - Count missing units
        - Distribution by state

    ↓
    aurion_data/sinapi/reports/2026-01/
    ├── report.json
    ├── report.md
    ├── sample_queries.sql
    └── sanity_checks.txt
```

**Database Schema:**
```sql
CREATE TABLE sinapi_prices (
  month TEXT,                    -- YYYY-MM
  uf TEXT,                       -- BR state (SP, RJ, MG, etc.)
  code TEXT,                     -- SINAPI code (e.g., "001A")
  description TEXT,              -- Item description
  unit TEXT,                     -- Unit (m², un, m, etc.)
  value REAL,                    -- Price in BRL
  source_file TEXT,              -- Origin XLSX
  inserted_at TEXT,              -- Timestamp
  
  UNIQUE(month, uf, code)        -- Enable idempotent updates
);

CREATE TABLE sinapi_compositions (
  month TEXT,
  uf TEXT,
  composition_code TEXT,         -- Composite item code
  component_code TEXT,           -- Component code
  coefficient REAL,              -- Qty coefficient
  
  UNIQUE(month, uf, composition_code, component_code)
);

CREATE TABLE sinapi_sources (
  month TEXT,
  filename TEXT,                 -- Original filename
  sha256 TEXT,                   -- File checksum
  size_bytes INTEGER,            -- File size
  source_path TEXT,              -- Full path
  ingested_at TEXT,              -- Timestamp
  
  UNIQUE(month, sha256)          -- Prevent re-ingestion
);
```

---

## Integration Points

### Mercurio → Vesta
```
Endpoint: POST /vesta/scene/from_mercurio_import

Input: {import_id}
  ↓
Mercurio provides: {entity_counts, bounding_box, manifest}
  ↓
Vesta creates: proxy elements with stable IDs
  ↓
Output: {created_counts}
```

### Vesta → Saturno
```
Scene (created by Vesta)
  ├─ walls: [W_MERC_*, ...]
  ├─ slabs: [S_MERC_*, ...]
  ├─ doors: [D_MERC_*, ...]
  └─ windows: [WIN_MERC_*, ...]
    ↓
Saturno consumes: scene_spec JSON
    ↓
Calculates: quantities, looks up prices, aggregates costs
```

### Saturno → SINAPI
```
Current: Hardcoded pricebook (4 items)

Future: SQL queries
  SELECT value FROM sinapi_prices
  WHERE month=?, uf=?, code=?

Fallback: CUSTOM_* codes if not found
```

---

## Data Storage Hierarchy

```
aurion_data/
│
├── mercurio/
│   └── imports/
│       ├── abc12345.ifc        (raw IFC file)
│       └── abc12345.json       (metadata manifest)
│
├── vesta/
│   ├── levels/
│   │   └── L1.json
│   ├── walls/
│   │   ├── W_MERC_abc123_001.json
│   │   └── ...
│   ├── slabs/
│   │   ├── S_MERC_abc123_001.json
│   │   └── ...
│   ├── doors/
│   │   ├── D_MERC_abc123_001.json
│   │   └── ...
│   └── windows/
│       ├── WIN_MERC_abc123_001.json
│       └── ...
│
├── saturno/
│   ├── pricebook.json          (hardcoded, pre-SINAPI)
│   └── estimates/              (optional output)
│       └── estimate_20260115.json
│
└── sinapi/
    ├── db/
    │   └── sinapi.sqlite       (main database)
    ├── kb_jsonl/
    │   └── sinapi_docs_2026-01.jsonl
    ├── parquet/
    │   ├── sinapi_prices_2026-01.parquet
    │   ├── sinapi_compositions_2026-01.parquet
    │   └── sinapi_sources_2026-01.parquet
    └── reports/
        └── 2026-01/
            ├── report.json
            ├── report.md
            ├── sample_queries.sql
            └── sanity_checks.txt
```

---

## Error Handling Strategy

```
┌─────────────────────────────────────────┐
│         Error Scenario                   │
└─────────────────────────────────────────┘

Mercurio:
  Invalid IFC → Error response + HTTP 400
  Encoding issues → Auto-detect + retry
  Missing entities → Zeros in manifest

Vesta:
  Mercurio import not found → Error response + HTTP 404
  Invalid level_id → Create default L1
  Upsert conflict → Replace existing element

Saturno:
  Scene parse error → Error response + HTTP 400
  Missing price in SINAPI → Warning + use fallback
  Invalid dimensions → Validation error

SINAPI:
  PDF extraction fails → Log error, continue
  XLSX column not found → Heuristic mapping warns, continues
  Database write fails → Record in error list
  All errors collected → Reported in report.json
```

---

## Performance Characteristics

| Operation | Time | Notes |
|-----------|------|-------|
| Mercurio import | < 1 sec | IFC parsing via regex |
| Vesta scene assembly | < 1 sec | Proxy element generation |
| Saturno cost calc | < 100 ms | Depends on SINAPI queries |
| SINAPI full ingest | 1-3 min | Depends on file count (4 XLSX, 38+ PDFs) |
| SINAPI monthly update | 10-30 sec | Idempotent upsert with UNIQUE constraints |

---

## Idempotency Guarantees

```
MERCURIO:
  Same IFC import_id → Returns existing manifest (immutable)

VESTA:
  Same import_id + level_id → Upserts elements (overwrites)
  Deterministic element IDs → Same input = same IDs

SINAPI:
  Monthly updates (YYYY-MM) → UNIQUE constraints enable upsert
  Re-run same month → Updates existing prices (rows replaced)
  Dry-run mode → No DB writes at all
```

---

## Deployment Checklist

- [ ] Populate `sinapi/` folder with actual documentation/XLSX
- [ ] Run `python tools/sinapi_ingest.py --month auto`
- [ ] Verify `aurion_data/sinapi/db/sinapi.sqlite` created
- [ ] Test Mercurio upload: `POST /mercurio/import/ifc`
- [ ] Test Vesta scene: `POST /vesta/scene/from_mercurio_import`
- [ ] Test Saturno estimate: `POST /saturno/estimate/from_scene_spec`
- [ ] (Optional) Modify Saturno to query SINAPI instead of hardcoded
- [ ] (Optional) Set up monthly SINAPI update job

---

## Conclusion

This architecture provides a **complete end-to-end pipeline** for BIM cost estimation:

1. **Import** (Mercurio) - Lightweight IFC parsing
2. **Assemble** (Vesta) - Generate proxy scene elements
3. **Estimate** (Saturno) - Calculate costs from scene
4. **Ingest** (SINAPI) - Maintain pricing database

All components are **independent, testable, and scalable**.

# Saturno + SINAPI Pipeline Integration

This guide explains how to integrate real SINAPI pricing data into Saturno for 5D cost estimation.

## Overview

The pipeline flows as follows:

```
1. SINAPI Data Ingestion (tools/sinapi_ingest.py)
   └─> Database: aurion_data/sinapi/db/sinapi.sqlite
       Tables: sinapi_prices, sinapi_compositions, sinapi_sources

2. Vesta Scene Assembly (apps/vesta/engine_vesta_app.py)
   └─> Scene JSON with quantities: walls, slabs, doors, windows

3. Saturno Cost Estimation (apps/saturno/engine_saturno_app.py)
   └─> New endpoints:
       - GET /saturno/sinapi/price (direct SINAPI lookup)
       - GET /saturno/sinapi/search (search by keyword)
       - POST /saturno/budget/from_vesta (full budget from scene)
   └─> Returns: cost breakdown by item, missing prices count, source (SINAPI/custom)
```

---

## Prerequisites

1. **Python 3.8+** with FastAPI, Pydantic, requests
2. **Vesta engine** running (or accessible via HTTP)
3. **SINAPI data** ingested via `tools/sinapi_ingest.py`

### Environment Variables

```bash
# Optional - set these before running engines
export AURION_DATA_DIR=/path/to/aurion_data
export VESTA_URL=http://127.0.0.1:7010
export SATURNO_DEFAULT_UF=SP
```

---

## Step 1: Ingest SINAPI Data

Before using Saturno's SINAPI features, you must populate the database:

### Prepare SINAPI Files

1. Create folder structure:
   ```bash
   mkdir -p sinapi/SINAPI-2026-01-formato-xlsx
   mkdir -p sinapi/pdf_docs
   ```

2. Copy XLSX price sheets to `sinapi/SINAPI-2026-01-formato-xlsx/`:
   ```
   - sinapi_sp_2026_01.xlsx
   - sinapi_rj_2026_01.xlsx
   - sinapi_mg_2026_01.xlsx
   - sinapi_rs_2026_01.xlsx
   ```

3. Copy documentation (PDF, TXT, etc.) to `sinapi/pdf_docs/`

### Run Ingestion

```bash
# Ingest all files for current month
python tools/sinapi_ingest.py --month auto --verbose

# Or specify explicit month
python tools/sinapi_ingest.py --month 2026-01 --verbose

# Dry-run (no database writes, just validation)
python tools/sinapi_ingest.py --month 2026-01 --dry-run
```

Expected output:
```
[SINAPI_INGEST] Scanning files...
[SINAPI_INGEST] Found 42 files in sinapi/
[SINAPI_INGEST] Extracting PDFs...
[SINAPI_INGEST] Processing sinapi_sp_2026_01.xlsx...
[SINAPI_INGEST] Inserted 2344 prices into database
[SINAPI_INGEST] Reports written to aurion_data/sinapi/reports/2026-01/
```

### Verify Database

```bash
# Check SINAPI database was created
sqlite3 aurion_data/sinapi/db/sinapi.sqlite
> SELECT COUNT(*) FROM sinapi_prices;
> SELECT DISTINCT uf FROM sinapi_prices;
> SELECT DISTINCT month FROM sinapi_prices;
```

---

## Step 2: Run Vesta Engine

Vesta scene assembly with proxy elements for cost estimation:

```bash
# Terminal 1: Start Vesta (port 7010 by default)
cd apps/vesta
export AURION_DATA_DIR=$(pwd)/../../aurion_data
python -m uvicorn engine_vesta_app:app --host 127.0.0.1 --port 7010 --reload
```

Test Vesta:
```bash
curl -X GET http://127.0.0.1:7010/vesta/health
```

---

## Step 3: Run Saturno Engine

Saturno cost estimation with SINAPI integration:

```bash
# Terminal 2: Start Saturno (port 8001 by default, or set SATURNO_PORT)
cd apps/saturno
export AURION_DATA_DIR=$(pwd)/../../aurion_data
export VESTA_URL=http://127.0.0.1:7010
python -m uvicorn engine_saturno_app:app --host 127.0.0.1 --port 8001 --reload
```

Test Saturno:
```bash
curl -X GET http://127.0.0.1:8001/saturno/health
curl -X GET http://127.0.0.1:8001/saturno/capabilities
```

---

## End-to-End Examples

### Example 1: Direct SINAPI Price Query

```bash
# Get price for a specific SINAPI code
curl -X GET "http://127.0.0.1:8001/saturno/sinapi/price?month=2026-01&uf=SP&code=SINAPI_001"

# Response:
{
  "ok": true,
  "ts": "2026-03-04T10:30:00",
  "code": "SINAPI_001",
  "month": "2026-01",
  "uf": "SP",
  "price": 150.0,
  "unit": "m2",
  "source": "sinapi",
  "description": "Parede alvenaria",
  "found": true
}
```

### Example 2: Search SINAPI

```bash
# Search for concrete items
curl -X GET "http://127.0.0.1:8001/saturno/sinapi/search?q=concreto&month=2026-01&uf=SP&limit=5"

# Response:
{
  "ok": true,
  "ts": "2026-03-04T10:31:00",
  "query": "concreto",
  "month": "2026-01",
  "uf": "SP",
  "count": 4,
  "items": [
    {
      "code": "SINAPI_002A",
      "description": "Laje concreto armado",
      "unit": "m2",
      "value": 200.0
    },
    ...
  ]
}
```

### Example 3: Create Vesta Scene

First, create a simple scene in Vesta:

```bash
# Create a level
curl -X POST http://127.0.0.1:7010/vesta/level/create \
  -H "Content-Type: application/json" \
  -d '{"id": "L1", "name": "Level 1", "elevation_m": 0.0, "height_m": 3.0}'

# Create walls
curl -X POST http://127.0.0.1:7010/vesta/wall/create \
  -H "Content-Type: application/json" \
  -d '{
    "id": "W1",
    "level_id": "L1",
    "x1": 0, "y1": 0,
    "x2": 10, "y2": 0,
    "height_m": 3.0
  }'

# Create a slab
curl -X POST http://127.0.0.1:7010/vesta/slab/create \
  -H "Content-Type: application/json" \
  -d '{
    "id": "S1",
    "level_id": "L1",
    "polygon": [[0, 0], [10, 0], [10, 8], [0, 8]]
  }'

# Add doors and windows
curl -X POST http://127.0.0.1:7010/vesta/door/create \
  -H "Content-Type: application/json" \
  -d '{"id": "D1", "level_id": "L1", "wall_id": "W1"}'

curl -X POST http://127.0.0.1:7010/vesta/window/create \
  -H "Content-Type: application/json" \
  -d '{"id": "WIN1", "level_id": "L1", "wall_id": "W1"}'
```

### Example 4: Budget from Vesta Scene

After creating a scene, generate a budget using SINAPI pricing:

```bash
# Option A: Fetch scene from Vesta automatically
curl -X POST http://127.0.0.1:8001/saturno/budget/from_vesta \
  -H "Content-Type: application/json" \
  -d '{
    "month": "2026-01",
    "uf": "SP"
  }'

# Option B: Send scene directly
curl -X POST http://127.0.0.1:8001/saturno/budget/from_vesta \
  -H "Content-Type: application/json" \
  -d '{
    "month": "2026-01",
    "uf": "SP",
    "scene": {
      "walls": [
        {"id": "W1", "x1": 0, "y1": 0, "x2": 10, "y2": 0, "height_m": 3.0}
      ],
      "slabs": [
        {"id": "S1", "polygon": [[0, 0], [10, 0], [10, 8], [0, 8]]}
      ],
      "doors": [{"id": "D1"}],
      "windows": [{"id": "WIN1"}]
    }
  }'

# Response:
{
  "ok": true,
  "ts": "2026-03-04T10:35:00",
  "month": "2026-01",
  "uf": "SP",
  "totals": {
    "cost_subtotal": 20500.0,
    "missing_prices_count": 0,
    "currency": "BRL"
  },
  "items": [
    {
      "id": "budget_walls",
      "name": "Walls (Area)",
      "qty": 30.0,
      "unit": "m2",
      "sinapi_code": "SINAPI_001",
      "price": 150.0,
      "total": 4500.0,
      "source": "sinapi",
      "description": "Parede alvenaria com reboco"
    },
    {
      "id": "budget_slabs",
      "name": "Slabs (Area)",
      "qty": 80.0,
      "unit": "m2",
      "sinapi_code": "SINAPI_002",
      "price": 200.0,
      "total": 16000.0,
      "source": "sinapi",
      "description": "Laje de concreto армado"
    },
    {
      "id": "budget_doors",
      "name": "Doors (Units)",
      "qty": 1.0,
      "unit": "un",
      "sinapi_code": "SINAPI_003",
      "price": 500.0,
      "total": 500.0,
      "source": "sinapi",
      "description": "Porta de madeira"
    },
    {
      "id": "budget_windows",
      "name": "Windows (Units)",
      "qty": 1.0,
      "unit": "un",
      "sinapi_code": "SINAPI_004",
      "price": 300.0,
      "total": 300.0,
      "source": "sinapi",
      "description": "Janela aluminio"
    }
  ],
  "notes": [],
  "sinapi_available": true
}
```

### Example 5: Budget with Custom Fallback

If SINAPI price is not found, Saturno uses custom_price or returns missing:

```bash
# Budget with custom prices for items not in SINAPI
curl -X POST http://127.0.0.1:8001/saturno/budget/from_vesta \
  -H "Content-Type: application/json" \
  -d '{
    "month": "2026-01",
    "uf": "SP",
    "items": [
      {
        "id": "foundation",
        "name": "Foundation",
        "qty": 1.0,
        "unit": "un",
        "sinapi_code": "SINAPI_999"
      },
      {
        "id": "custom_structure",
        "name": "Custom Structure",
        "qty": 50.0,
        "unit": "m3",
        "sinapi_code": "CUSTOM_STRUCTURE",
        "custom_price": 2500.0
      }
    ]
  }'

# Response shows:
# - SINAPI_999: found=false, source=missing
# - CUSTOM_STRUCTURE: found=true, source=custom, price=2500.0
```

---

## Troubleshooting

### SINAPI Database Not Found

```
Error: SINAPI database not found: /path/to/aurion_data/sinapi/db/sinapi.sqlite
```

**Solution:**
1. Ensure SINAPI files are in `sinapi/` folder
2. Run `python tools/sinapi_ingest.py --month auto`
3. Verify database: `sqlite3 aurion_data/sinapi/db/sinapi.sqlite ".tables"`

### Cannot Connect to Vesta

```
Error: Could not fetch from Vesta: [Errno -2] Name or service not known
```

**Solution:**
1. Ensure Vesta is running: `curl http://127.0.0.1:7010/vesta/health`
2. Set VESTA_URL environment variable: `export VESTA_URL=http://your_vesta_url:7010`
3. Check Vesta is listening on correct port

### Missing Prices in Budget

```json
{
  "missing_prices_count": 2,
  "notes": [
    "Missing price: budget_walls (SINAPI_001)",
    "Missing price: budget_slabs (SINAPI_002)"
  ]
}
```

**Solution:**
1. Check SINAPI database has data for the requested month/state:
   ```bash
   sqlite3 aurion_data/sinapi/db/sinapi.sqlite
   > SELECT DISTINCT month, uf FROM sinapi_prices LIMIT 5;
   ```
2. Try different state: `"uf": "RJ"`
3. Use custom_price fallback in your items

---

## Testing

### Run Unit Tests

```bash
# Test SINAPI DB and pricing modules
pytest tests/test_saturno_sinapi_smoke.py -v

# Test specific test class
pytest tests/test_saturno_sinapi_smoke.py::TestSinapiDB -v
```

### Test Endpoints with curl

```bash
# All health checks
bash apps/saturno/test_saturno_curl.sh
bash apps/vesta/test_from_mercurio_curl.sh
```

### Integration Test

```bash
# Full end-to-end: Vesta scene -> Saturno budget
bash -c '
  # 1. Create scene in Vesta
  # 2. Call Saturno budget endpoint
  # 3. Verify cost calculation
  python tests/test_saturno_sinapi_smoke.py -v
'
```

---

## Configuration

### Saturno Environment Variables

| Variable | Default | Purpose |
|----------|---------|---------|
| `AURION_DATA_DIR` | `./aurion_data` | Base data directory |
| `VESTA_URL` | `http://127.0.0.1:7010` | Vesta service URL |
| `SATURNO_DEFAULT_UF` | `SP` | Default state for SINAPI lookups |
| `SATURNO_PORT` | `8001` | Saturno service port |

### Database Settings

SINAPI database is always located at:
```
<AURION_DATA_DIR>/sinapi/db/sinapi.sqlite
```

Tables:
- `sinapi_prices` - Price items by month/state/code
- `sinapi_compositions` - Component breakdowns
- `sinapi_sources` - File sources and metadata

---

## Performance Notes

- **SINAPI lookups:** ~5ms (cached after first query)
- **Budget generation:** ~100ms for typical scene (20-50 items)
- **Vesta fetch:** ~500ms depending on scene size
- **Database size:** ~500MB for 12 months × 27 states × 2500 items/state

### Optimization Tips

1. **Cache queries:** PricingResolver has LRU cache for (month, uf, code) lookups
2. **Batch operations:** Use `get_prices_bulk()` for multiple items
3. **Limit search results:** Always set `limit` parameter in search queries
4. **Monthly snapshots:** Archive old months to separate Parquet files

---

## Next Steps

1. **Wire Dashboard:** Connect Orchestrator UI to Saturno endpoints
2. **Scheduler:** Set up monthly SINAPI ingestion (cron job)
3. **Reporting:** Export budgets to PDF/Excel
4. **Materialization:** Pre-compute budgets for common scenarios
5. **Integration:** Connect to ERP/accounting systems

---

## Related Documentation

- [SINAPI_QUICKSTART.md](../SINAPI_QUICKSTART.md) - SINAPI ingestion overview
- [tools/SINAPI_INGEST_README.md](../tools/SINAPI_INGEST_README.md) - Detailed ingestion guide
- [SYSTEM_ARCHITECTURE.md](../SYSTEM_ARCHITECTURE.md) - Full pipeline architecture
- [apps/saturno/IMPLEMENTATION_NOTES.md](../apps/saturno/IMPLEMENTATION_NOTES.md) - Saturno details
- [apps/vesta/MERCURIO_INTEGRATION_NOTES.md](../apps/vesta/MERCURIO_INTEGRATION_NOTES.md) - Vesta details

---

## Support

For questions or issues:

1. Check database with `sqlite3 aurion_data/sinapi/db/sinapi.sqlite`
2. Review logs in `aurion_data/sinapi/reports/`
3. Test components individually (SinapiDB, PricingResolver)
4. Verify environment variables with `env | grep -E "AURION|VESTA|SATURNO"`

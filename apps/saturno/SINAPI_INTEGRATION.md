# Saturno SINAPI Integration - README

## Quick Start

### 1. Prepare SINAPI Data

```bash
mkdir -p sinapi/SINAPI-2026-01-formato-xlsx
# Copy your XLSX price sheets to this folder
```

### 2. Ingest SINAPI

```bash
python tools/sinapi_ingest.py --month auto --verbose
```

This creates `aurion_data/sinapi/db/sinapi.sqlite` with pricing data.

### 3. Start Saturno

```bash
cd apps/saturno
export AURION_DATA_DIR=$(pwd)/../../aurion_data
python -m uvicorn engine_saturno_app:app --host 127.0.0.1 --port 8001
```

### 4. Use New Endpoints

#### Get Price
```bash
curl http://127.0.0.1:8001/saturno/sinapi/price?month=2026-01&uf=SP&code=SINAPI_001
```

#### Search
```bash
curl http://127.0.0.1:8001/saturno/sinapi/search?q=parede&month=2026-01&uf=SP
```

#### Generate Budget
```bash
curl -X POST http://127.0.0.1:8001/saturno/budget/from_vesta \
  -H "Content-Type: application/json" \
  -d '{
    "month": "2026-01",
    "uf": "SP",
    "items": [
      {"id": "W1", "name": "Walls", "qty": 30.0, "unit": "m2", "sinapi_code": "SINAPI_001"}
    ]
  }'
```

## Files Created/Modified

### New Files:
- `apps/saturno/sinapi_db.py` - SINAPI database interface
- `apps/saturno/pricing.py` - Price resolution with fallback
- `tests/test_saturno_sinapi_smoke.py` - Pytest test suite
- `tests/test_saturno_sinapi_smoke_local.py` - Standalone smoke test
- `docs/SATURNO_SINAPI_PIPELINE.md` - Full integration guide

### Modified:
- `apps/saturno/engine_saturno_app.py` - Added SINAPI endpoints

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/saturno/sinapi/price` | Lookup price by code |
| GET | `/saturno/sinapi/search` | Search by keyword |
| POST | `/saturno/budget/from_vesta` | Generate budget from scene |

## Design

1. **SinapiDB** - Lightweight SQLite wrapper with LRU cache
2. **PricingResolver** - Fallback strategy (SINAPI → custom → missing)
3. **Saturno Endpoints** - RESTful API for integration

## Testing

```bash
# Standalone smoke test (no dependencies)
python tests/test_saturno_sinapi_smoke_local.py

# Full test suite (requires pytest)
pytest tests/test_saturno_sinapi_smoke.py -v
```

## Fallback Strategy

Budget calculation falls back gracefully:
1. **SINAPI**: If item has `sinapi_code` and found in database
2. **Custom**: If item has `custom_price` defined
3. **Missing**: If neither (still included in budget with `price=null`)

Example response:
```json
{
  "items": [
    {
      "id": "W1",
      "qty": 30.0,
      "price": 150.0,
      "source": "sinapi"
    },
    {
      "id": "W2",
      "qty": 20.0,
      "price": 175.0,
      "source": "custom"
    },
    {
      "id": "W3",
      "qty": 10.0,
      "price": null,
      "source": "missing"
    }
  ],
  "totals": {
    "cost_subtotal": 8750.0,
    "missing_prices_count": 1
  }
}
```

## Configuration

| Env Var | Default | Purpose |
|---------|---------|---------|
| `AURION_DATA_DIR` | `./aurion_data` | Data directory |
| `VESTA_URL` | `http://127.0.0.1:7010` | Vesta service |
| `SATURNO_DEFAULT_UF` | `SP` | Default state for SINAPI |

## Troubleshooting

**"SINAPI database not found"**
→ Run `python tools/sinapi_ingest.py --month auto`

**"Cannot fetch from Vesta"**
→ Ensure Vesta is running on `VESTA_URL`

**"Missing prices in budget"**
→ Check database contains data for requested month/state, or add `custom_price` to items

## Next Steps

1. Wire UI dashboard to Saturno endpoints
2. Set up monthly SINAPI ingestion job
3. Export budgets to PDF/Excel
4. Connect to accounting/ERP systems

## Documentation

- [Full Pipeline Guide](docs/SATURNO_SINAPI_PIPELINE.md)
- [SINAPI Ingestion](tools/SINAPI_INGEST_README.md)
- [Architecture Overview](SYSTEM_ARCHITECTURE.md)

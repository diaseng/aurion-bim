# SINAPI Integration Pipeline Guide

**Transforming Saturno into a real 5D engine with monthly SINAPI pricing updates**

## Overview

This document explains how to integrate real SINAPI (Sistema Nacional de Pesquisa de Custos e Índices da Construção Civil) pricing data into Saturno for cost estimation.

The pipeline:
1. **Discovers** SINAPI XLSX files (monthly distributions)
2. **Ingests** pricing data into local SQLite database
3. **Exposes** pricing via REST API endpoints
4. **Supports** monthly updates with idempotent upsert
5. **Validates** via quality gates and sample data tests

## Directory Structure

```
<AURION_DATA_DIR>/
├── saturno/
│   ├── sinapi/
│   │   ├── raw/
│   │   │   └── 2026-01/          # Original XLSX files (copy)
│   │   │       ├── SINAPI_Referência_2026_01.xlsx
│   │   │       ├── SINAPI_mao_de_obra_2026_01.xlsx
│   │   │       ├── SINAPI_familias_e_coeficientes_2026_01.xlsx
│   │   │       └── SINAPI_Manutenções_2026_01.xlsx
│   │   ├── processed/
│   │   │   └── 2026-01/          # Normalized CSV exports
│   │   │       ├── precos.csv     # Pricing table
│   │   │       ├── servicos.csv   # Labor services
│   │   │       ├── composicoes.csv
│   │   │       └── index.json     # Metadata
│   │   ├── db/
│   │   │   └── sinapi.sqlite      # Main database (queryable)
│   │   ├── reports/
│   │   │   └── 2026-01/
│   │   │       ├── report.json    # Ingestion summary
│   │   │       ├── report.md      # Human-readable report
│   │   │       └── sample_queries.sql
│   │   └── latest/
│   │       └── latest.json        # Points to most recent period
│   └── price_catalog.json         # Custom price catalog (for fallback)
├── sinapi/                        # Source PDFs, docs, and XLSX files
│   ├── SINAPI-2026-01-formato-xlsx/
│   │   └── [4 XLSX files]
│   └── [technical PDFs, manuals]
```

## Installation & Setup

### Prerequisites

```bash
pip install openpyxl pandas sqlite3  # Already in Aurion dependencies
```

### Environment Variables

Set `AURION_DATA_DIR` to your data storage location:

```bash
# Windows
set AURION_DATA_DIR=.\aurion_data

# Linux/Mac
export AURION_DATA_DIR=/path/to/aurion_data
```

## Monthly Ingestion Flow

### Step 1: Place SINAPI Files

Download the monthly SINAPI XLSX distribution and extract to:
```
<PROJECT_ROOT>/sinapi/SINAPI-2026-01-formato-xlsx/
```

Expected files:
- `SINAPI_Referência_2026_01.xlsx` (pricing)
- `SINAPI_mao_de_obra_2026_01.xlsx` (labor)
- `SINAPI_familias_e_coeficientes_2026_01.xlsx` (compositions)
- `SINAPI_Manutenções_2026_01.xlsx` (maintenance)

### Step 2: Run Ingestion Script

```bash
# Real data mode
python tools/sinapi_ingest.py --root "<PROJECT_ROOT>/sinapi" --period 2026-01

# Or auto-detect current month
python tools/sinapi_ingest.py --period auto

# Sample/test mode (no external files needed)
python tools/sinapi_ingest.py --sample
```

#### Output

- SQLite database populated: `<AURION_DATA_DIR>/saturno/sinapi/db/sinapi.sqlite`
- CSV exports: `<AURION_DATA_DIR>/saturno/sinapi/processed/2026-01/`
- Reports: `<AURION_DATA_DIR>/saturno/sinapi/reports/2026-01/`
- Latest pointer updated: `<AURION_DATA_DIR>/saturno/sinapi/latest/latest.json`

### Step 3: Query via Saturno API

#### Status Check

```bash
curl http://localhost:8001/saturno/sinapi/status
```

Response:
```json
{
  "ok": true,
  "available": true,
  "latest_period": "2026-01",
  "db_path": "/path/to/sinapi.sqlite"
}
```

#### Search for Items

```bash
curl "http://localhost:8001/saturno/sinapi/search?q=concreto&month=2026-01&uf=SP"
```

#### Get Price for Specific Code

```bash
curl "http://localhost:8001/saturno/sinapi/price?code=SINAPI:92929&month=2026-01&uf=SP"
```

#### List Available Months

```bash
curl http://localhost:8001/saturno/sinapi/months
```

#### Reload Database (after new ingestion)

```bash
curl -X POST http://localhost:8001/saturno/sinapi/reload
```

## API Endpoints (New/Enhanced)

### `/saturno/sinapi/status` (GET)

Returns database availability and latest period:

```json
{
  "ok": true,
  "ts": "2026-03-05T10:30:00",
  "available": true,
  "latest_period": "2026-01",
  "db_path": "<path to sinapi.sqlite>"
}
```

### `/saturno/sinapi/reload` (POST)

Clears cache and reconnects to SINAPI database:

```json
{
  "ok": true,
  "ts": "2026-03-05T10:30:00",
  "message": "SINAPI database reloaded"
}
```

### `/saturno/sinapi/search` (GET)

Searches pricing items by keyword:

**Query params:**
- `q` (required): search term
- `month` (optional, default: current month)
- `uf` (optional, default: "SP")
- `limit` (optional, default: 20)

### `/saturno/sinapi/price` (GET)

Looks up specific price by code:

**Query params:**
- `code` (required): SINAPI code (e.g., "SINAPI:92929")
- `month` (optional)
- `uf` (optional)

## Budget Estimation with SINAPI Data

### Scenario: Cost Estimate from Vesta Scene

1. **Vesta** generates scene quantities:
   - walls: 120 m²
   - slabs: 50 m²
   - doors: 3 units
   - windows: 8 units

2. **Saturno** maps to SINAPI codes:
   - Wall → "SINAPI:93001" (parede de alvenaria)
   - Slab → "SINAPI:94050" (laje de concreto)
   - Door → "SINAPI:95100"
   - Window → "SINAPI:95200"

3. **Price Lookup**:
   - Find price for "SINAPI:93001" in month "2026-01", state "SP"
   - Calculate: 120 m² × R$ 125.00/m² = R$ 15,000.00

4. **Return Budget Estimate**:
   ```json
   {
     "ok": true,
     "total": 15000.00,
     "currency": "BRL",
     "items": [
       {
         "code": "SINAPI:93001",
         "quantity": 120,
         "unit_price": 125.00,
         "subtotal": 15000.00
       }
     ],
     "missing": []
   }
   ```

## Testing

### Run Sample Mode (No External Files)

```bash
python tools/sinapi_ingest.py --sample
```

### Run Tests

```bash
# SINAPI ingestion tests
pytest tests/test_sinapi_ingest_sample.py -v

# Saturno endpoints tests
pytest tests/test_saturno_sinapi_search.py tests/test_saturno_price_lookup.py -v
```

### Quality Gate

```bash
# Compile + pytest
python tools/quality_gate.py

# Include SINAPI sample test
python tools/quality_gate.py --with-sinapi-sample
```

## Data Validation

After ingestion, verify data quality:

### Check Ingestion Report

```bash
cat <AURION_DATA_DIR>/saturno/sinapi/reports/2026-01/report.json
cat <AURION_DATA_DIR>/saturno/sinapi/reports/2026-01/report.md
```

### Sample SQL Queries

```sql
-- Top 20 most expensive items
SELECT code, description, unit, value FROM sinapi_prices
  WHERE month = '2026-01' AND value IS NOT NULL
  ORDER BY value DESC LIMIT 20;

-- Items by state
SELECT uf, COUNT(*) as count FROM sinapi_prices
  WHERE month = '2026-01' GROUP BY uf;

-- Items missing unit (data quality)
SELECT code, description FROM sinapi_prices
  WHERE month = '2026-01' AND (unit IS NULL OR unit = '');

-- Search by keyword
SELECT code, description, unit, value FROM sinapi_prices
  WHERE month = '2026-01' AND description LIKE '%parede%';
```

## Monthly Update Cycle

Each month, when new SINAPI data is released:

1. Download XLSX files to `sinapi/SINAPI-YYYY-MM-formato-xlsx/`
2. Run: `python tools/sinapi_ingest.py --period YYYY-MM`
3. Verify: Check `reports/YYYY-MM/report.json`
4. Update API: Saturno automatically picks up new period or call `/saturno/sinapi/reload`
5. Test: Run `pytest` to validate

## Architecture Notes

### Database Schema

The SQLite database uses idempotent upsert with unique constraint on `(month, uf, code)`:

```sql
CREATE TABLE sinapi_prices (
  id INTEGER PRIMARY KEY,
  month TEXT NOT NULL,
  uf TEXT NOT NULL,
  code TEXT NOT NULL,
  description TEXT,
  unit TEXT,
  value REAL,
  source_file TEXT,
  inserted_at TEXT,
  UNIQUE(month, uf, code)
)
```

### Pricing Resolution

When looking up a price for a code not found in the specified state, the resolver:

1. Tries to find price in the requested state (e.g., "SP")
2. Falls back to "BR" (all-Brazil entry) if not found
3. Returns a "not found" response if still missing
4. Custom catalog can provide fallback prices for missing SINAPI codes

### CSV Export

Processed CSV files preserve the key columns for external tooling:

```csv
code,description,unit,price,state
SINAPI:92929,Concreto usinado,m3,350.0,BR
SINAPI:93001,Parede de alvenaria,m2,125.0,SP
```

## Troubleshooting

### SINAPI Database Not Found

**Issue**: `GET /saturno/sinapi/status` returns `available: false`

**Solution**:
1. Verify `AURION_DATA_DIR` is set correctly
2. Check that `<AURION_DATA_DIR>/saturno/sinapi/db/sinapi.sqlite` exists
3. Run sample mode to generate test data: `python tools/sinapi_ingest.py --sample`
4. Restart Saturno service

### Price Not Found

**Issue**: `GET /saturno/sinapi/price` returns empty result

**Solution**:
1. Verify code spelling (case-sensitive): use `SINAPI:XXXXX` format
2. Check month is available: `GET /saturno/sinapi/months`
3. Try fallback state ("BR") or use custom catalog entry
4. Search for related items: `GET /saturno/sinapi/search?q=<keyword>`

### Ingestion Failed

**Issue**: `python tools/sinapi_ingest.py --period 2026-01` returns error

**Solution**:
1. Verify form XLSX files are in `sinapi/SINAPI-2026-01-formato-xlsx/`
2. Check file permissions (readable)
3. Ensure openpyxl installed: `pip install openpyxl`
4. Run with verbose: `python tools/sinapi_ingest.py --period 2026-01 --verbose`

## Future Enhancements

- [ ] Web UI for SINAPI data browsing
- [ ] Bulk price import/export
- [ ] Historical price trending
- [ ] Composition/recipe expansion (convert families into line items)
- [ ] Regional cost adjustment factors
- [ ] Integration with Blender for 3D cost visualization

## References

- SINAPI Official: https://www.gov.br/obras-publicas/pt-br/assuntos/custos/sinapi
- Project Documentation: [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md)
- Engine Integration: [ENGINE_MODULES_PATTERN.md](ENGINE_MODULES_PATTERN.md)

---

**Last Updated**: March 5, 2026  
**Version**: Saturno 1.1.0 (SINAPI Integration Phase)

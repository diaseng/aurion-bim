# SINAPI Integration - Quick Start

## Overview

The Aurion BIM project now includes a comprehensive SINAPI ingestion pipeline that:

- **Scans** documentation folders for technical files (PDFs, Excel sheets, CSVs, etc.)
- **Indexes** files with metadata (SHA256, size, modification time, tags)
- **Extracts** PDF text into a knowledge base (JSONL format) for AI/search
- **Ingests** 4 SINAPI price sheets (XLSX format) with automatic column detection
- **Persists** data in SQLite and Parquet for Saturno cost estimation engine
- **Generates** reports (JSON, Markdown, SQL samples, data quality checks)

## Data Flow

```
sinapi/
  ├─ (source docs: PDFs, Excel sheets, CSVs)
  │
  └─> sinapi_ingest.py
        ├─> File scanning + hashing
        ├─> PDF text extraction → kb_jsonl/
        ├─> XLSX price ingestion → db/sinapi.sqlite
        ├─> Parquet export → parquet/
        └─> Report generation → reports/
              ├─ report.json (machine-readable)
              ├─ report.md (human-readable)
              ├─ sample_queries.sql (Saturno examples)
              └─ sanity_checks.txt (data quality)
  
Downstream: Saturno engine reads sinapi.sqlite for cost estimation
```

## Installation (First Time Only)

```bash
# Install Python dependencies
pip install pandas openpyxl PyPDF2

# Verify installation
python tools/sinapi_ingest.py --help
```

## Quick Start

### Run for current month (auto)
```bash
python tools/sinapi_ingest.py --month auto
```

### Run for specific month
```bash
python tools/sinapi_ingest.py --month 2026-01
```

### Test without database writes (dry-run)
```bash
python tools/sinapi_ingest.py --month 2026-01 --dry-run
```

### Verbose logging
```bash
python tools/sinapi_ingest.py --month 2026-01 --verbose
```

## Expected File Structure

```
PROJECT_ROOT/
├─ sinapi/                        # Source folder
│  ├─ SINAPI-2026-01-formato-xlsx/  # Price sheets (XLSX)
│  │  ├─ composicoes_2026-01.xlsx
│  │  ├─ insumos_2026-01.xlsx
│  │  ├─ servicos_2026-01.xlsx
│  │  └─ precos_2026-01.xlsx
│  ├─ technical_docs/             # Any PDFs, docs, etc.
│  │  ├─ instruction_manual.pdf
│  │  └─ column_definitions.pdf
│  └─ README.md                   # Documentation
│
├─ aurion_data/                   # Output folder (auto-created)
│  └─ sinapi/
│     ├─ db/
│     │  └─ sinapi.sqlite        # Main database ⭐
│     ├─ parquet/
│     │  ├─ sinapi_prices_2026-01.parquet
│     │  └─ sinapi_sources_2026-01.parquet
│     ├─ kb_jsonl/
│     │  └─ sinapi_docs_2026-01.jsonl
│     ├─ raw_snapshot/
│     │  └─ 2026-01/
│     └─ reports/
│        └─ 2026-01/
│           ├─ report.json
│           ├─ report.md
│           ├─ sample_queries.sql
│           └─ sanity_checks.txt
└─ tools/
   ├─ sinapi_ingest.py           # Main script
   └─ SINAPI_INGEST_README.md    # Full documentation
```

## Database Queries (Saturno Integration)

### Query by SINAPI Code
```sql
SELECT code, description, unit, value
FROM sinapi_prices
WHERE code = 'SINAPI_12345' 
  AND uf = 'SP'
  AND month = '2026-01';
```

### Top 20 Most Expensive Items
```sql
SELECT code, description, unit, value
FROM sinapi_prices
WHERE month = '2026-01'
ORDER BY value DESC
LIMIT 20;
```

### Items by Unit Type
```sql
SELECT unit, COUNT(*) as count
FROM sinapi_prices
WHERE month = '2026-01'
GROUP BY unit
ORDER BY count DESC;
```

See `reports/<YYYY-MM>/sample_queries.sql` for more examples.

## Python Integration (Saturno)

### Using SQLite directly
```python
import sqlite3

conn = sqlite3.connect("aurion_data/sinapi/db/sinapi.sqlite")
cursor = conn.cursor()

# Find price by code, UF, month
cursor.execute("""
    SELECT value FROM sinapi_prices
    WHERE code = ? AND uf = ? AND month = ?
""", ("SINAPI_ABC123", "SP", "2026-01"))

price = cursor.fetchone()[0] if cursor.fetchone() else None
```

### Using Pandas
```python
import pandas as pd

# Load all prices for a month
df = pd.read_parquet("aurion_data/sinapi/parquet/sinapi_prices_2026-01.parquet")

# Filter by code and UF
filtered = df[(df['code'] == 'SINAPI_ABC123') & (df['uf'] == 'SP')]
price = filtered['value'].iloc[0] if not filtered.empty else None
```

## Fallback Logic for Missing Codes

If Saturno cannot find a SINAPI code:

1. **Log warning**: "SINAPI code not found: SINAPI_ABC123"
2. **Use fallback**: Create a `CUSTOM_<description>` code instead
3. **Cost estimation**: Use average price or user-provided estimate
4. **Report note**: Mark as "approximate" in final estimate

See `apps/saturno/IMPLEMENTATION_NOTES.md` for details.

## Monthly Updates

The script is **idempotent** (safe to run multiple times):

```bash
# Initial ingest for January
python tools/sinapi_ingest.py --month 2026-01

# 2 weeks later: updated file arrives, re-run
python tools/sinapi_ingest.py --month 2026-01
# ✅ Updates existing prices (UNIQUE key: month+uf+code)

# Next month: new ingest
python tools/sinapi_ingest.py --month 2026-02
# ✅ Creates separate records for new month
```

## Testing

Run smoke tests to verify setup:

```bash
pytest tests/test_sinapi_ingest_smoke.py -v
```

Tests include:
- Database schema validation
- JSONL formatting
- Month parsing
- Column detection heuristics

## Reports

Each run generates:

### report.json
Machine-readable summary:
```json
{
  "timestamp": "2026-03-04T12:00:00",
  "month": "2026-01",
  "files": {"total": 42, "by_type": {".pdf": 15, ".xlsx": 4}},
  "knowledge_base": {"pdf_chunks": 5432},
  "database": {"prices_inserted": 289534},
  "errors": {"total": 5}
}
```

### report.md
Human-readable summary with file distribution and error list

### sample_queries.sql
Useful SQL examples for common queries

### sanity_checks.txt
Data quality checks:
- Top 20 expensive items with prices
- Count of items missing unit (QA)
- Price distribution by state (UF)

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "No XLSX files found" | Check `sinapi/SINAPI-2026-01-formato-xlsx/` folder exists |
| ImportError: pandas | Run: `pip install pandas openpyxl` |
| ImportError: PyPDF2 | Run: `pip install PyPDF2` |
| "SINAPI source root not found" | Ensure `sinapi/` folder exists in project root |
| Database locked | Close other processes accessing `sinapi.sqlite` |
| Slow performance | First run scans all files; subsequent runs use UNIQUE constraints |

## Performance

Typical runtimes (for ~50 XLSX files with 5,000 rows each):

- **File scanning**: 30-60 seconds
- **XLSX ingestion**: 30-60 seconds
- **PDF extraction**: 5-15 seconds (if PDFs present)
- **Report generation**: < 5 seconds
- **Total**: < 3 minutes

Database size: 50-100 MB (SQLite) + 10-20 MB (Parquet)

## Next Steps

1. **Populate** `sinapi/` folder with documentation and price sheets
2. **Run** `python tools/sinapi_ingest.py --month auto`
3. **Verify** database: `sqlite3 aurion_data/sinapi/db/sinapi.sqlite "SELECT COUNT(*) FROM sinapi_prices;"`
4. **Integrate** with Saturno endpoint (`/saturno/estimate/from_scene_spec`)

## Documentation

- **Full details**: [`tools/SINAPI_INGEST_README.md`](tools/SINAPI_INGEST_README.md)
- **Script code**: [`tools/sinapi_ingest.py`](tools/sinapi_ingest.py) (with Saturno integration notes at EOF)
- **Test suite**: [`tests/test_sinapi_ingest_smoke.py`](tests/test_sinapi_ingest_smoke.py)

## Support

For issues:
1. Check logs (use `--verbose` flag)
2. Review `reports/<YYYY-MM>/report.md` for errors
3. Run smoke tests: `pytest tests/test_sinapi_ingest_smoke.py -v`
4. Check console output for `[SINAPI]` prefixed messages

---

**Latest Update**: March 2026  
**Version**: 1.0.0  
**Status**: Production-ready

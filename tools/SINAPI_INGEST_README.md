# SINAPI Ingestion Tool

## Overview

The SINAPI ingestion tool (`tools/sinapi_ingest.py`) is a comprehensive script that:

1. **Scans** all documentation in the SINAPI source folder (PDFs, Excel sheets, CSVs, etc.)
2. **Indexes** files with metadata (SHA256, size, timestamps, tags)
3. **Extracts** text from PDFs into a knowledge base (JSONL chunks)
4. **Ingests** 4 SINAPI price sheets (XLSX) with automatic column detection
5. **Generates** reports (JSON, Markdown, SQL samples, sanity checks)
6. **Exports** data to SQLite and Parquet for easy consumption

## Directory Structure

```
AURION_DATA_DIR/sinapi/
├── raw_snapshot/
│   └── 2026-01/          # Month-specific snapshot records
├── db/
│   └── sinapi.sqlite     # Main database (prices, compositions, sources)
├── parquet/
│   ├── sinapi_prices_2026-01.parquet
│   └── sinapi_sources_2026-01.parquet
├── kb_jsonl/
│   └── sinapi_docs_2026-01.jsonl   # PDF text chunks
└── reports/
    └── 2026-01/
        ├── report.json
        ├── report.md
        ├── sample_queries.sql
        └── sanity_checks.txt
```

## Installation

```bash
# Base requirements
pip install pandas openpyxl PyPDF2

# Optional: for better PDF extraction
pip install pdfplumber
```

## Usage

### Basic: Auto-detect current month
```bash
python tools/sinapi_ingest.py --month auto
```

### Specific month
```bash
python tools/sinapi_ingest.py --month 2026-01
```

### Dry-run (scan only, no database writes)
```bash
python tools/sinapi_ingest.py --month 2026-01 --dry-run
```

### Verbose logging
```bash
python tools/sinapi_ingest.py --month 2026-01 --verbose
```

## Input Formats

### SINAPI Source Folder Structure
Expected layout:
```
sinapi/
├── SINAPI-2026-01-formato-xlsx/
│   ├── composicoes_2026-01.xlsx
│   ├── insumos_2026-01.xlsx
│   ├── servicos_2026-01.xlsx
│   └── precos_2026-01.xlsx
├── technical_docs/
│   ├── instruction_manual.pdf
│   └── column_definitions.pdf
├── README.md
└── ...other docs
```

### Supported File Types
- `.xlsx`, `.xls` - Price sheets (4 expected per month)
- `.pdf` - Technical documentation (text extraction)
- `.csv`, `.txt` - Data files
- `.md`, `.json` - Documentation
- `.doc`, `.docx` - Word documents
- `.png`, `.jpg` - Images (indexed only, not extracted)

## Database Schema

### sinapi_prices
```sql
CREATE TABLE sinapi_prices (
    id INTEGER PRIMARY KEY,
    month TEXT NOT NULL,        -- e.g., "2026-01"
    uf TEXT NOT NULL,           -- State, e.g., "SP"
    code TEXT NOT NULL,         -- SINAPI code, e.g., "SINAPI_1234"
    description TEXT,           -- Item name
    unit TEXT,                  -- Unit of measure (m2, m3, un, etc.)
    value REAL,                 -- Price in BRL
    source_file TEXT,           -- Source XLSX filename
    inserted_at TEXT,           -- Timestamp
    UNIQUE(month, uf, code)     -- Idempotent constraint
);
```

### sinapi_compositions
```sql
CREATE TABLE sinapi_compositions (
    id INTEGER PRIMARY KEY,
    month TEXT NOT NULL,
    uf TEXT,
    composition_code TEXT NOT NULL,   -- Code of the composite item
    component_code TEXT NOT NULL,     -- Component/ingredient code
    coefficient REAL,                 -- How much of component in composite
    source_file TEXT,
    inserted_at TEXT,
    UNIQUE(month, uf, composition_code, component_code)
);
```

### sinapi_sources
```sql
CREATE TABLE sinapi_sources (
    id INTEGER PRIMARY KEY,
    month TEXT NOT NULL,
    filename TEXT,              -- Original XLSX filename
    sha256 TEXT,                -- File integrity hash
    size_bytes INTEGER,
    source_path TEXT,
    ingested_at TEXT,
    UNIQUE(month, sha256)
);
```

## Output: Reports

Generated in `<AURION_DATA_DIR>/sinapi/reports/<YYYY-MM>/`:

### report.json
Machine-readable summary:
```json
{
  "timestamp": "2026-03-04T12:00:00",
  "month": "2026-01",
  "files": {
    "total": 42,
    "by_type": {".pdf": 15, ".xlsx": 4, ".csv": 8, ...}
  },
  "knowledge_base": {"pdf_chunks": 5432},
  "database": {"prices_inserted": 289534, "errors": 5},
  "errors": {"total": 5, "scan_errors": 0, "ingest_errors": 5}
}
```

### report.md
Human-readable summary with file distribution and errors

### sample_queries.sql
Useful SQL examples for Saturno:
- Top 20 most expensive items
- Items by unit type
- Items without unit (QA)
- Keyword searches (e.g., "parede")
- Distribution by UF

### sanity_checks.txt
Data quality checks:
- Top 20 expensive items (with prices)
- Count of items missing unit
- Distribution by state (UF)

## Knowledge Base (JSONL)

File: `sinapi_docs_<YYYY-MM>.jsonl`

Each line is a valid JSON object (one per chunk):
```json
{
  "id": "abc123def456_0",
  "text": "...chunk of text from PDF...",
  "metadata": {
    "source_path": "docs/manual_page_5.pdf",
    "sha256": "abc123def456...",
    "chunk_index": 0,
    "tags": ["technical_doc"]
  }
}
```

Use case: Feed to Saturno or LLM for context-aware price estimation.

## Idempotency & Monthly Updates

The script is designed to be run multiple times safely:

1. **UNIQUE constraints** on database tables ensure upserts don't create duplicates
2. **Running again with same month** updates existing prices, compositions
3. **New month** creates new records in separate KB files and report folders
4. **Parquet files** are overwritten (full refresh per month)

Example workflow:
```bash
# Initial ingest for 2026-01
python tools/sinapi_ingest.py --month 2026-01

# ... Later, corrected XLSX file is found ...
# Re-run: it updates the database (same month, uf, code)
python tools/sinapi_ingest.py --month 2026-01

# New month arrives
python tools/sinapi_ingest.py --month 2026-02
```

## Integration with Saturno Engine

See comments in `tools/sinapi_ingest.py` (bottom of file) for integration details.

Saturno can consume SINAPI data via:

### 1. SQLite Queries
```python
import sqlite3

conn = sqlite3.connect("aurion_data/sinapi/db/sinapi.sqlite")
cursor = conn.cursor()

# Find price by code, UF, month
cursor.execute("""
    SELECT value FROM sinapi_prices
    WHERE code = ? AND uf = ? AND month = ?
""", ("SINAPI_12345", "SP", "2026-01"))

price = cursor.fetchone()[0]
```

### 2. Parquet Bulk Load
```python
import pandas as pd

df = pd.read_parquet("aurion_data/sinapi/parquet/sinapi_prices_2026-01.parquet")
df_filtered = df[(df['code'] == 'SINAPI_12345') & (df['uf'] == 'SP')]
```

### 3. Fallback for Missing Codes
If a SINAPI code is not found, Saturno should:
- Log a warning
- Use a `CUSTOM_<description>` code instead
- Note in the estimate report that it's approximate

## Testing

Run smoke tests:
```bash
pytest tests/test_sinapi_ingest_smoke.py -v
```

Tests cover:
- Dry-run mode
- Database schema
- JSONL chunk format
- Month parsing
- Column detection heuristics

## Error Handling

The script logs errors but **does not fail completely**:

1. **File scanning**: Skips files it can't read, records error
2. **PDF extraction**: Gracefully handles malformed PDFs
3. **XLSX ingestion**: Logs row errors, continues with next rows
4. **Column detection**: Falls back to heuristics if exact names not found

All errors are recorded in:
- Console logs (with `[SINAPI]` prefix)
- `report.json` (error counts)
- `report.md` (first 10 errors listed)

## Performance Notes

- **File scanning**: ~100ms per file (with SHA256 hashing)
- **PDF extraction**: ~1KB/second of text (PyPDF2 is light)
- **XLSX ingestion**: ~100ms per sheet (depends on row count)
- **DB operations**: Uses batch inserts with REPLACE INTO

For 50 XLSX files with 5,000 rows each (~250k items):
- Expected runtime: ~30-60 seconds
- Database size: ~50-100 MB
- Parquet files: ~10-20 MB

## Limitations & Future Work

Current (v1.0):
- ✅ Text extraction from PDFs (basic, no OCR)
- ✅ Column detection by heuristic
- ✅ Monthly snapshots with idempotent upsert
- ✅ Lightweight, no heavy ML dependencies

Not yet implemented:
- [ ] Full PDF table extraction (could use pdfplumber)
- [ ] Composition relationships (partial schema exists)
- [ ] IfcOpenShell integration for geometry mapping
- [ ] Web UI for data inspection
- [ ] Automated monthly download from SINAPI official source
- [ ] Cost index tracking (price history)

## Troubleshooting

### "SINAPI source root not found"
- Ensure `sinapi/` folder exists in project root
- Check path: `PROJECT_ROOT/sinapi/`

### "No XLSX files found"
- Check folder: `PROJECT_ROOT/sinapi/SINAPI-2026-01-formato-xlsx/`
- Files must be `.xlsx` (Excel 2007+)

### "pandas not installed"
- Run: `pip install pandas openpyxl`

### "No PDF files to process"
- Expected if no PDFs in sinapi/ folder
- Not an error; script continues normally

## Support

For issues or questions:
1. Check logs (use `--verbose` flag)
2. Review `report.md` in the reports folder
3. Run smoke tests: `pytest tests/test_sinapi_ingest_smoke.py`

---

**Generated**: March 2026
**Version**: 1.0.0
**Author**: Aurion BIM Team

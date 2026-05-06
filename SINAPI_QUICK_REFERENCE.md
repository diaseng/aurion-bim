# SINAPI + Saturno 5D - Quick Reference

## TL;DR - Production Status

✅ **COMPLETE & TESTED** | 112 tests passing | Quality gate passing | Ready for real XLSX ingestion

---

## 📋 Quick Commands

### Run Quality Gate (verify everything)
```bash
python tools/quality_gate.py --with-sinapi-sample
```

### Generate Test Data (no real files needed)
```bash
python tools/sinapi_ingest.py --sample
```

### Ingest Real SINAPI Monthly Update
```bash
python tools/sinapi_ingest.py --period 2026-02
```

### Test SINAPI API Endpoints
```bash
python -m pytest tests/test_sinapi_ingest_sample.py -v
python -m pytest tests/test_saturno_sinapi_search.py -v
python -m pytest tests/test_saturno_price_lookup.py -v
```

### Run Standalone Smoke Test
```bash
python tests/saturno_sinapi_smoke_manual.py
```

---

## 📁 Key Files

| File | Purpose | Status |
|------|---------|--------|
| `tools/sinapi_ingest.py` | SINAPI XLSX → SQLite pipeline | ✅ 912 lines, production |
| `apps/saturno/engine_saturno_app.py` | REST API endpoints | ✅ +7 endpoints added |
| `tools/quality_gate.py` | Validation script | ✅ Compileall + pytest |
| `tests/test_sinapi_ingest_sample.py` | Sample mode tests | ✅ 5 tests passing |
| `tests/test_saturno_sinapi_search.py` | API endpoint tests | ✅ 6 tests passing |
| `tests/test_saturno_price_lookup.py` | Price lookup tests | ✅ 4 tests passing |
| `docs/SINAPI_PIPELINE.md` | User documentation | ✅ 400+ lines |

---

## 🔌 REST API Endpoints

All endpoints under `/saturno/sinapi/`:

```
GET    /status              - Database status & current period
GET    /search?q=...&limit=...  - Search items (keyword)
GET    /price/{code}?state=XX   - Get price for code (with fallback)
GET    /item/{code}         - Get detailed item info
GET    /months              - List available periods
GET    /ufs                 - List available states
POST   /reload              - Reload cache from disk
```

---

## 🗂️ Data Structure

```
aurion_data/saturno/sinapi/
├── raw/2026-01/              ← Original XLSX copies (backup)
├── processed/2026-01/        ← Normalized CSVs (data source)
├── db/sinapi.sqlite          ← Embedded database (idempotent)
├── reports/2026-01/          ← QA reports + sanity checks
├── latest/latest.json        ← Points to current period
└── artifacts/                ← Budget calculation outputs
```

---

## 🔄 Monthly Update Process

### 1. Get New XLSX Files
Download from SINAPI website → `sinapi/SINAPI-2026-02-formato-xlsx/`

### 2. Run Ingestion
```bash
cd <project-root>
python tools/sinapi_ingest.py --period 2026-02
```

### 3. Verify Results
```bash
# Check API status
curl http://localhost:8020/saturno/sinapi/status

# Check files created
ls aurion_data/saturno/sinapi/processed/2026-02/
```

### 4. Optional - Reload Running API
```bash
curl -X POST http://localhost:8020/saturno/sinapi/reload
```

---

## 🧪 Testing Strategy

### Tests Don't Need Real XLSX Files
- Sample mode (`--sample`) generates 10 synthetic records
- Tests use monkeypatch + tempdir for isolation
- No server startup (TestClient only)

### Run All SINAPI Tests
```bash
pytest tests/test_sinapi_*.py tests/test_saturno_sinapi_*.py -v
```

### Run Specific Test
```bash
pytest tests/test_saturno_sinapi_search.py::test_sinapi_status_endpoint -v
```

---

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| `FileNotFoundError: sinapi.sqlite` | Run `python tools/sinapi_ingest.py --sample` first |
| `API returns 404 for /sinapi/price` | Check `/status` for current period, use correct code |
| `Tests fail with fixture error` | Set `AURION_DATA_DIR=./aurion_data` before running |
| `Encoding error in terminal` | Use UTF-8: `chcp 65001` (Windows) |

---

## 📊 Data Integrity

- **SHA256 Hashing**: Raw files validated on import
- **Idempotent Upsert**: Can re-run same period without duplicates (UNIQUE key: month, uf, code)
- **State Fallback**: SP → RJ → BR pricing cascade
- **Null Handling**: Missing prices return 404, not 500

---

## 🚀 Key Features

✅ Monthly ingestion with idempotent upsert  
✅ State-based price fallback (SP→RJ→BR)  
✅ REST API for search and price lookup  
✅ Comprehensive test coverage (15+ SINAPI tests)  
✅ Sample mode for testing (no real files)  
✅ Quality gate automation  
✅ Zero external dependencies (SQLite embedded)  

---

## 📈 What's Next?

### Immediate (This Sprint - DONE ✅)
- SINAPI pipeline ✅
- API endpoints ✅
- Test coverage ✅
- Documentation ✅

### Future Sprints
- Blender 3D visualization
- Historical price tracking
- Regional cost factors
- Budget templates
- Web UI for SINAPI search

---

## 💡 Development Tips

### Adding a New Endpoint
1. Define in `apps/saturno/engine_saturno_app.py` using `@app.get()` or `@app.post()`
2. Use existing functions: `_get_sinapi_db()`, `load_latest_index()`
3. Add test to `tests/test_saturno_sinapi_*.py`
4. Run `python tools/quality_gate.py` to verify

### Adding Test Coverage
1. Create fixture with sample data (see `test_saturno_sinapi_search.py` for example)
2. Use `monkeypatch.setenv("AURION_DATA_DIR", tmpdir)` for isolation
3. Use `TestClient(app)` instead of starting server
4. Run `pytest tests/test_your_file.py -v`

---

## 📞 Quick Help

**Full Documentation**: `docs/SINAPI_PIPELINE.md`  
**API Examples**: `docs/SATURNO_SINAPI_EXAMPLE.py`  
**Smoke Test**: `python tests/saturno_sinapi_smoke_manual.py`  
**Code Examples**: Look at existing test files for patterns

---

## 🎯 Production Checklist

- [ ] Downloaded new SINAPI XLSX (YYYY-MM)
- [ ] Ran `python tools/sinapi_ingest.py --period YYYY-MM`
- [ ] Verified via `GET /saturno/sinapi/status`
- [ ] Checked CSV files in `processed/YYYY-MM/`
- [ ] Ran `python tools/quality_gate.py`
- [ ] All 112+ tests passing

---

**Status**: 🟢 Production Ready  
**Last Updated**: 2026-03-05  
**Tests**: 112/112 passing | Compilation: OK | Quality Gate: Passing

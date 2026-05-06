# AI endpoints

Generated at: 2026-04-10T13:06:36.629233+00:00
Total unique endpoints: 8

| Method | Path | Module | Source file | Occurrences |
|---|---|---|---|---|
| GET | `/ai/materials/library` | ai | `apps/ai/materials/contracts.py:12` | 1 |
| GET | `/minerva/capabilities` | ai | `apps/minerva/engine_minerva_app.py:107` | 1 |
| GET | `/minerva/health` | ai | `apps/minerva/engine_minerva_app.py:101` | 1 |
| GET | `/minerva/info` | ai | `apps/minerva/engine_minerva_app.py:119` | 1 |
| GET | `/minerva/jobs/queue` | ai | `apps/minerva/engine_minerva_app.py:449` | 1 |
| POST | `/minerva/jobs/submit` | ai | `apps/minerva/engine_minerva_app.py:400` | 1 |
| GET | `/minerva/jobs/{job_id}` | ai | `apps/minerva/engine_minerva_app.py:436` | 1 |
| GET | `/minerva/version` | ai | `apps/minerva/engine_minerva_app.py:113` | 1 |

> Source of truth: code in `apps/**` extracted by `tools/extract_fastapi_endpoints.py`.

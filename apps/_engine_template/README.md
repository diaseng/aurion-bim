# Engine Template

This template provides a minimal engine FastAPI application to scaffold new engines.

Usage:
- Copy this file to `apps/<engine>/engine_<engine>_app.py` using `tools/scaffold_engine.py`.
- The scaffold will replace `ENGINE_NAME` and `VERSION` placeholders.

Endpoints:
- `/<engine>/health` - health check
- `/<engine>/capabilities` - list routes
- `/<engine>/jobs/submit` - submit a job (creates jobs/queued/<job_id>.json)
- `/<engine>/jobs/{job_id}` - get job status
- `/<engine>/artifacts/{filename}` - serve artifacts

Notes:
- Uses `AURION_DATA_DIR` environment variable to determine `data_dir`.
- Creates `jobs/queued`, `jobs/running`, `jobs/done`, `jobs/failed` and `artifacts` directories on init.

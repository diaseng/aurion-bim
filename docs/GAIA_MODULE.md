# Gaia Engine Module

**Purpose**: Lightweight Aurion engine module providing standard job submission, tracking, and artifact management infrastructure.

**Endpoints**:
- `GET /gaia/health` - Health check status
- `GET /gaia/capabilities` - List routes and capabilities
- `POST /gaia/jobs/submit` - Submit a new job
- `GET /gaia/jobs/{job_id}` - Get job status and details
- `GET /gaia/artifacts/{filename}` - Retrieve artifact file

**Example Usage**:
```bash
curl http://127.0.0.1:7040/gaia/health
curl http://127.0.0.1:7040/gaia/capabilities
curl -X POST http://127.0.0.1:7040/gaia/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind":"process","payload":{"input":"data"}}'
```

**Running**:
```bash
python -m uvicorn apps.gaia.engine_gaia_app:app --host 127.0.0.1 --port 7040
```

**Storage**: Jobs and artifacts stored in `AURION_DATA_DIR/gaia/` with subdirectories for queued/done/failed jobs and artifacts.

# Hermes Engine Module

**Purpose**: Lightweight Aurion engine module providing standard job submission, tracking, and artifact management infrastructure.

**Endpoints**:
- `GET /hermes/health` - Health check status
- `GET /hermes/capabilities` - List routes and capabilities
- `POST /hermes/jobs/submit` - Submit a new job
- `GET /hermes/jobs/{job_id}` - Get job status and details
- `GET /hermes/artifacts/{filename}` - Retrieve artifact file

**Example Usage**:
```bash
curl http://127.0.0.1:7060/hermes/health
curl http://127.0.0.1:7060/hermes/capabilities
curl -X POST http://127.0.0.1:7060/hermes/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind":"process","payload":{"input":"data"}}'
```

**Running**:
```bash
python -m uvicorn apps.hermes.engine_hermes_app:app --host 127.0.0.1 --port 7060
```

**Storage**: Jobs and artifacts stored in `AURION_DATA_DIR/hermes/` with subdirectories for queued/done/failed jobs and artifacts.

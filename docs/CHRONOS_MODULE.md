# Chronos Engine Module

**Purpose**: Lightweight Aurion engine module providing standard job submission, tracking, and artifact management infrastructure.

**Endpoints**:
- `GET /chronos/health` - Health check status
- `GET /chronos/capabilities` - List routes and capabilities
- `POST /chronos/jobs/submit` - Submit a new job
- `GET /chronos/jobs/{job_id}` - Get job status and details
- `GET /chronos/artifacts/{filename}` - Retrieve artifact file

**Example Usage**:
```bash
curl http://127.0.0.1:7070/chronos/health
curl http://127.0.0.1:7070/chronos/capabilities
curl -X POST http://127.0.0.1:7070/chronos/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind":"process","payload":{"input":"data"}}'
```

**Running**:
```bash
python -m uvicorn apps.chronos.engine_chronos_app:app --host 127.0.0.1 --port 7070
```

**Storage**: Jobs and artifacts stored in `AURION_DATA_DIR/chronos/` with subdirectories for queued/done/failed jobs and artifacts.

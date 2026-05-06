# Vulcano Engine Module

**Purpose**: Lightweight Aurion engine module providing standard job submission, tracking, and artifact management infrastructure.

**Endpoints**:
- `GET /vulcano/health` - Health check status
- `GET /vulcano/capabilities` - List routes and capabilities
- `POST /vulcano/jobs/submit` - Submit a new job
- `GET /vulcano/jobs/{job_id}` - Get job status and details
- `GET /vulcano/artifacts/{filename}` - Retrieve artifact file

**Example Usage**:
```bash
curl http://127.0.0.1:7030/vulcano/health
curl http://127.0.0.1:7030/vulcano/capabilities
curl -X POST http://127.0.0.1:7030/vulcano/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind":"process","payload":{"input":"data"}}'
```

**Running**:
```bash
python -m uvicorn apps.vulcano.engine_vulcano_app:app --host 127.0.0.1 --port 7030
```

**Storage**: Jobs and artifacts stored in `AURION_DATA_DIR/vulcano/` with subdirectories for queued/done/failed jobs and artifacts.

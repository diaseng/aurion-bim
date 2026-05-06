# Netuno Engine Module

**Purpose**: Lightweight Aurion engine module providing standard job submission, tracking, and artifact management infrastructure.

**Endpoints**:
- `GET /netuno/health` - Health check status
- `GET /netuno/capabilities` - List routes and capabilities
- `POST /netuno/jobs/submit` - Submit a new job
- `GET /netuno/jobs/{job_id}` - Get job status and details
- `GET /netuno/artifacts/{filename}` - Retrieve artifact file

**Example Usage**:
```bash
curl http://127.0.0.1:7020/netuno/health
curl http://127.0.0.1:7020/netuno/capabilities
curl -X POST http://127.0.0.1:7020/netuno/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind":"process","payload":{"input":"data"}}'
```

**Running**:
```bash
python -m uvicorn apps.netuno.engine_netuno_app:app --host 127.0.0.1 --port 7020
```

**Storage**: Jobs and artifacts stored in `AURION_DATA_DIR/netuno/` with subdirectories for queued/done/failed jobs and artifacts.

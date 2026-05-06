# Atlas Engine Module

**Purpose**: Lightweight Aurion engine module providing standard job submission, tracking, and artifact management infrastructure.

**Endpoints**:
- `GET /atlas/health` - Health check status
- `GET /atlas/capabilities` - List routes and capabilities
- `POST /atlas/jobs/submit` - Submit a new job
- `GET /atlas/jobs/{job_id}` - Get job status and details
- `GET /atlas/artifacts/{filename}` - Retrieve artifact file

**Example Usage**:
```bash
curl http://127.0.0.1:7050/atlas/health
curl http://127.0.0.1:7050/atlas/capabilities
curl -X POST http://127.0.0.1:7050/atlas/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"kind":"process","payload":{"input":"data"}}'
```

**Running**:
```bash
python -m uvicorn apps.atlas.engine_atlas_app:app --host 127.0.0.1 --port 7050
```

**Storage**: Jobs and artifacts stored in `AURION_DATA_DIR/atlas/` with subdirectories for queued/done/failed jobs and artifacts.

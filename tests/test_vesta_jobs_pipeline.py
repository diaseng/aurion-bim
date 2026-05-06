import json
import os
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient

import pytest

from apps.vesta import engine_vesta_app as vesta

client = TestClient(vesta.app)


def test_submit_job_creates_queued_file(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        # point AURION_DATA_DIR to temp
        monkeypatch.setenv("AURION_DATA_DIR", tmpdir)
        # ensure module rebind paths
        q = Path(tmpdir) / "vesta" / "jobs" / "queued"
        q.mkdir(parents=True, exist_ok=True)

        resp = client.post("/vesta/jobs/submit", json={"kind": "scene_glb"})
        assert resp.status_code == 200
        body = resp.json()
        assert body.get("ok") is True
        job_id = body.get("job_id")
        assert job_id

        job_path = Path(tmpdir) / "vesta" / "jobs" / "queued" / f"{job_id}.json"
        assert job_path.exists(), f"expected queued job file at {job_path}"

        job = json.loads(job_path.read_text(encoding="utf-8"))
        # minimal keys
        assert job.get("job_id") == job_id
        assert job.get("status") == "queued"
        assert job.get("engine") == "vesta"
        assert job.get("version")
        assert job.get("payload")

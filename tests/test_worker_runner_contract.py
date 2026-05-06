import json
import tempfile
from pathlib import Path
from fastapi.testclient import TestClient

from apps.vesta import engine_vesta_app as vesta

client = TestClient(vesta.app)


def test_job_contract_contains_required_fields(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        monkeypatch.setenv("AURION_DATA_DIR", tmpdir)
        resp = client.post("/vesta/jobs/submit", json={"kind": "scene_glb"})
        assert resp.status_code == 200
        job_id = resp.json().get("job_id")
        p = Path(tmpdir) / "vesta" / "jobs" / "queued" / f"{job_id}.json"
        assert p.exists()
        job = json.loads(p.read_text(encoding="utf-8"))
        # required contract
        for k in ("job_id", "kind", "status", "created_at", "payload", "engine", "version"):
            assert k in job, f"Missing {k} in job file"

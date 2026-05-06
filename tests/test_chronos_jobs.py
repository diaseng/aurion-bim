import os
import importlib.util
from pathlib import Path
from fastapi.testclient import TestClient


def _load_app(tmpdir):
    project_root = Path(__file__).parent.parent
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_chronos_app",
        str(project_root / "apps" / "chronos" / "engine_chronos_app.py"),
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.app


def test_chronos_submit_and_get_job(tmp_path):
    app = _load_app(tmp_path)
    client = TestClient(app)

    payload = {"kind": "noop", "payload": {"x": 1}}
    r = client.post("/chronos/jobs/submit", json=payload)
    assert r.status_code == 200
    data = r.json()
    job_id = data.get("job_id")
    assert job_id

    job_file = tmp_path / "chronos" / "jobs" / "queued" / f"{job_id}.json"
    assert job_file.exists()

    r2 = client.get(f"/chronos/jobs/{job_id}")
    assert r2.status_code == 200
    j = r2.json()
    assert j.get("status") == "queued"
    assert j.get("job_id") == job_id

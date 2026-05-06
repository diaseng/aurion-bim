import os
import tempfile
import importlib.util
from pathlib import Path
from fastapi.testclient import TestClient


def _load_app(tmpdir):
    project_root = Path(__file__).parent.parent
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location("engine_netuno_app", str(project_root / "apps" / "netuno" / "engine_netuno_app.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.app


def test_netuno_submit_and_get_job(tmp_path):
    app = _load_app(tmp_path)
    client = TestClient(app)

    payload = {"kind": "noop", "payload": {"x": 1}}
    r = client.post("/netuno/jobs/submit", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body.get("ok") is True
    job_id = body.get("job_id")
    assert job_id

    # verify file exists in queued directory
    job_file = tmp_path / "netuno" / "jobs" / "queued" / f"{job_id}.json"
    assert job_file.exists()

    r2 = client.get(f"/netuno/jobs/{job_id}")
    assert r2.status_code == 200
    jb = r2.json()
    assert jb.get("status") == "queued"
    assert jb.get("job_id") == job_id

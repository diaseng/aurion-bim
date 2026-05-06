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


def test_netuno_health(tmp_path):
    app = _load_app(tmp_path)
    client = TestClient(app)
    r = client.get("/netuno/health")
    assert r.status_code == 200
    json_data = r.json()
    assert json_data.get("status") == "ok"
    assert "service" in json_data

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


def test_chronos_capabilities(tmp_path):
    app = _load_app(tmp_path)
    client = TestClient(app)
    r = client.get("/chronos/capabilities")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data.get("routes"), list)
    assert any("/chronos/health" in route for route in data.get("routes", []))

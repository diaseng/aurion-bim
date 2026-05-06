import os
import importlib.util
from pathlib import Path
from fastapi.testclient import TestClient


def _load_app(tmpdir):
    project_root = Path(__file__).parent.parent
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_gaia_app",
        str(project_root / "apps" / "gaia" / "engine_gaia_app.py"),
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.app


def test_gaia_capabilities(tmp_path):
    app = _load_app(tmp_path)
    client = TestClient(app)
    r = client.get("/gaia/capabilities")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data.get("routes"), list)
    assert any("/gaia/health" in route for route in data.get("routes", []))

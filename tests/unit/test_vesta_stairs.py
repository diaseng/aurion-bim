import importlib.util
import os
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_vesta_app_test",
        str(project_root / "apps" / "vesta" / "engine_vesta_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_vesta_stairs_crud_and_summary(tmp_path):
    client = TestClient(_load_app(tmp_path))

    response = client.post(
        "/vesta/stairs",
        json={
            "id": "STAIR_TEST_01",
            "base_level_id": "L1",
            "top_level_id": "L2",
            "width_m": 1.2,
            "riser_m": 0.175,
            "tread_m": 0.28,
            "steps": 16,
            "location_xy": [1.0, 2.0],
            "rotation_deg": 90.0,
            "material": "Concrete",
        },
    )
    assert response.status_code == 200
    assert response.json()["item"]["id"] == "STAIR_TEST_01"

    listing = client.get("/vesta/stairs")
    assert listing.status_code == 200
    assert listing.json()["count"] == 1

    summary = client.get("/vesta/scene/summary")
    assert summary.status_code == 200
    payload = summary.json()
    assert payload["counts"]["stairs"] == 1
    assert payload["quantities"]["stairs_run_m"] == 4.48
    assert payload["quantities"]["stairs_rise_m"] == 2.8

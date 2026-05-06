import importlib.util
import os
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_vulcano_app_test",
        str(project_root / "apps" / "vulcano" / "engine_vulcano_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_vulcano_structural_summary(tmp_path):
    client = TestClient(_load_app(tmp_path))

    assert client.post(
        "/vulcano/columns",
        json={
            "id": "COL_01",
            "level_id": "L1",
            "x_m": 0.0,
            "y_m": 0.0,
            "z_m": 0.0,
            "width_m": 0.3,
            "depth_m": 0.3,
            "height_m": 3.0,
            "material": "concrete",
            "source": "manual",
        },
    ).status_code == 200

    assert client.post(
        "/vulcano/beams",
        json={
            "id": "BEAM_01",
            "level_id": "L1",
            "start": [0.0, 0.0, 3.0],
            "end": [4.0, 0.0, 3.0],
            "width_m": 0.25,
            "height_m": 0.45,
            "material": "concrete",
            "source": "manual",
        },
    ).status_code == 200

    assert client.post(
        "/vulcano/foundations",
        json={
            "id": "FND_01",
            "level_id": "L1",
            "x_m": 0.0,
            "y_m": 0.0,
            "z_m": -0.6,
            "width_m": 1.2,
            "depth_m": 1.2,
            "height_m": 0.6,
            "kind": "isolated_footing",
            "material": "concrete",
        },
    ).status_code == 200

    summary = client.get("/vulcano/structural/summary")
    assert summary.status_code == 200
    payload = summary.json()
    assert payload["counts"] == {"columns": 1, "beams": 1, "foundations": 1}
    assert payload["quantities"]["total_structural_volume_m3"] > 0

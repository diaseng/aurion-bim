import importlib.util
import os
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_naiade_app_test",
        str(project_root / "apps" / "naiade" / "engine_naiade_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_naiade_water_features_and_infra_hooks(tmp_path):
    client = TestClient(_load_app(tmp_path))

    assert client.post(
        "/naiade/pools",
        json={
            "id": "POOL_01",
            "level_id": "L1",
            "position": [0.0, 0.0, 0.0],
            "length_m": 8.0,
            "width_m": 3.0,
            "depth_m": 1.4,
            "finish": "tile",
            "hydraulic_hook_id": "PUMP_01",
            "electrical_hook_id": "LIGHT_01",
            "saturno_category": "pools",
        },
    ).status_code == 200

    assert client.post(
        "/naiade/spas",
        json={
            "id": "SPA_01",
            "level_id": "L1",
            "position": [1.0, 1.0, 0.0],
            "diameter_m": 2.4,
            "depth_m": 0.9,
            "seats": 6,
            "hydraulic_hook_id": "PUMP_02",
            "electrical_hook_id": "PANEL_01",
            "saturno_category": "spa",
        },
    ).status_code == 200

    assert client.post(
        "/naiade/water-features",
        json={
            "id": "WF_01",
            "level_id": "L1",
            "position": [2.0, 2.0, 0.0],
            "length_m": 6.0,
            "width_m": 4.0,
            "depth_m": 0.5,
            "kind": "reflecting_pool",
            "hydraulic_hook_id": "CONN_01",
            "electrical_hook_id": "",
            "saturno_category": "water_feature",
        },
    ).status_code == 200

    summary = client.get("/naiade/water/summary")
    assert summary.status_code == 200
    payload = summary.json()
    assert payload["counts"] == {"pools": 1, "spas": 1, "water_features": 1}
    assert payload["quantities"]["pool_volume_m3"] == 33.6

    integration = client.get("/naiade/integration/infra")
    assert integration.status_code == 200
    hooks = integration.json()["hooks"]
    assert hooks["netuno"]["linked_items"] == 3
    assert hooks["jupiter"]["linked_items"] == 2
    assert hooks["saturno"]["linked_items"] == 3

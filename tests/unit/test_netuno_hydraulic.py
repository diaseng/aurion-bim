import importlib.util
import os
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_netuno_app_test",
        str(project_root / "apps" / "netuno" / "engine_netuno_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_netuno_hydraulic_summary(tmp_path):
    client = TestClient(_load_app(tmp_path))

    assert client.post(
        "/netuno/pipes",
        json={
            "id": "PIPE_01",
            "level_id": "L1",
            "start": [0.0, 0.0, 0.0],
            "end": [3.0, 4.0, 0.0],
            "diameter_mm": 32.0,
            "material": "pvc",
            "system": "cold_water",
            "slope_pct": 0.0,
            "source": "manual",
        },
    ).status_code == 200

    assert client.post(
        "/netuno/reservoirs",
        json={
            "id": "RES_01",
            "level_id": "L1",
            "position": [0.0, 0.0, 0.0],
            "capacity_l": 1500.0,
            "width_m": 1.5,
            "depth_m": 1.5,
            "height_m": 1.4,
            "material": "polyethylene",
            "kind": "upper_tank",
        },
    ).status_code == 200

    assert client.post(
        "/netuno/pumps",
        json={
            "id": "PUMP_01",
            "level_id": "L1",
            "position": [0.0, 0.0, 0.0],
            "flow_rate_m3h": 2.5,
            "head_m": 12.0,
            "power_kw": 0.75,
            "pump_type": "centrifugal",
            "material": "cast_iron",
        },
    ).status_code == 200

    assert client.post(
        "/netuno/connections",
        json={
            "id": "CONN_01",
            "from_type": "reservoir",
            "from_id": "RES_01",
            "to_type": "pump",
            "to_id": "PUMP_01",
            "system": "cold_water",
            "relation": "supply",
        },
    ).status_code == 200

    summary = client.get("/netuno/hydraulic/summary")
    assert summary.status_code == 200
    payload = summary.json()
    assert payload["counts"] == {"pipes": 1, "reservoirs": 1, "pumps": 1, "connections": 1}
    assert payload["quantities"]["pipe_length_m"] == 5.0
    assert payload["quantities"]["reservoir_capacity_l"] == 1500.0

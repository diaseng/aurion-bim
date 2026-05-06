import importlib.util
import os
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_jupiter_app_test",
        str(project_root / "apps" / "jupiter" / "engine_jupiter_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_jupiter_electrical_summary(tmp_path):
    client = TestClient(_load_app(tmp_path))

    assert client.post(
        "/jupiter/conduits",
        json={
            "id": "CDT_01",
            "level_id": "L1",
            "start": [0.0, 0.0, 2.6],
            "end": [3.0, 4.0, 2.6],
            "diameter_mm": 25.0,
            "material": "pvc",
            "circuit": "C1",
        },
    ).status_code == 200

    assert client.post(
        "/jupiter/cables",
        json={
            "id": "CBL_01",
            "level_id": "L1",
            "start": [0.0, 0.0, 2.6],
            "end": [3.0, 4.0, 2.6],
            "section_mm2": 2.5,
            "material": "copper",
            "circuit": "C1",
        },
    ).status_code == 200

    assert client.post(
        "/jupiter/panels",
        json={
            "id": "PANEL_01",
            "level_id": "L1",
            "position": [0.0, 0.0, 1.5],
            "phases": 3,
            "breakers": 12,
            "voltage_v": 220.0,
            "panel_type": "distribution",
        },
    ).status_code == 200

    assert client.post(
        "/jupiter/outlets",
        json={
            "id": "OUT_01",
            "level_id": "L1",
            "position": [1.0, 0.0, 0.3],
            "power_w": 100.0,
            "voltage_v": 127.0,
            "outlet_type": "general",
        },
    ).status_code == 200

    assert client.post(
        "/jupiter/lights",
        json={
            "id": "LIGHT_01",
            "level_id": "L1",
            "position": [1.0, 1.0, 2.8],
            "power_w": 18.0,
            "luminous_flux_lm": 1600.0,
            "light_type": "led_panel",
        },
    ).status_code == 200

    assert client.post(
        "/jupiter/spda",
        json={
            "id": "SPDA_01",
            "level_id": "ROOF",
            "position": [0.0, 0.0, 6.0],
            "height_m": 1.5,
            "protection_radius_m": 10.0,
            "conductor_section_mm2": 50.0,
            "spda_type": "franklin_rod",
        },
    ).status_code == 200

    summary = client.get("/jupiter/electrical/summary")
    assert summary.status_code == 200
    payload = summary.json()
    assert payload["counts"] == {
        "conduits": 1,
        "cables": 1,
        "panels": 1,
        "outlets": 1,
        "lights": 1,
        "spda": 1,
    }
    assert payload["quantities"]["installed_power_w"] == 118.0

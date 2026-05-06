import importlib.util
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_vesta_app_sprint81",
        str(project_root / "apps" / "vesta" / "engine_vesta_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_hosted_window_tracks_wall_updates_and_rotation(tmp_path):
    client = TestClient(_load_app(tmp_path))

    wall = client.post(
        "/vesta/walls",
        json={
            "id": "W_HOST",
            "level_id": "L1",
            "x1": 0.0,
            "y1": 0.0,
            "x2": 4.0,
            "y2": 0.0,
            "height_m": 3.0,
            "thickness_m": 0.2,
            "material": "Concrete Block",
        },
    )
    assert wall.status_code == 200

    window = client.post(
        "/vesta/windows",
        json={
            "id": "WIN_HOST",
            "level_id": "L1",
            "wall_id": "W_HOST",
            "offset_m": 1.2,
            "sill_m": 1.1,
            "width_m": 1.2,
            "height_m": 1.0,
        },
    )
    assert window.status_code == 200
    created_window = window.json()["item"]
    assert created_window["host_id"] == "W_HOST"
    assert created_window["host_type"] == "wall"
    assert created_window["wall_cut"] is True
    assert created_window["x"] == pytest.approx(1.2, abs=1e-6)
    assert created_window["y"] == pytest.approx(0.0, abs=1e-6)
    assert created_window["rotation_deg"] == pytest.approx(0.0, abs=1e-6)

    moved = client.post(
        "/vesta/walls/update",
        json={
            "id": "W_HOST",
            "x1": 2.0,
            "y1": 1.0,
            "x2": 6.0,
            "y2": 1.0,
            "apply_snapping": False,
        },
    )
    assert moved.status_code == 200
    hosted_after_move = moved.json()["hosted_updates"]["windows"]
    assert hosted_after_move
    assert hosted_after_move[0]["x"] == pytest.approx(3.2, abs=1e-6)
    assert hosted_after_move[0]["y"] == pytest.approx(1.0, abs=1e-6)

    rotated = client.post(
        "/vesta/walls/update",
        json={
            "id": "W_HOST",
            "x1": 2.0,
            "y1": 1.0,
            "x2": 2.0,
            "y2": 6.0,
            "apply_snapping": False,
        },
    )
    assert rotated.status_code == 200

    updated_window = client.get("/vesta/windows/WIN_HOST")
    assert updated_window.status_code == 200
    payload = updated_window.json()
    assert payload["x"] == pytest.approx(2.0, abs=1e-6)
    assert payload["y"] == pytest.approx(2.2, abs=1e-6)
    assert payload["rotation_deg"] == pytest.approx(90.0, abs=1e-6)

import math
import importlib.util
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_vesta_app_sprint82",
        str(project_root / "apps" / "vesta" / "engine_vesta_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_vesta_ramps_crud_grips_and_ifc_export(tmp_path):
    client = TestClient(_load_app(tmp_path))

    created = client.post(
        "/vesta/ramps",
        json={
            "id": "RAMP_01",
            "base_level_id": "L1",
            "top_level_id": "L2",
            "path_start": [0.0, 0.0],
            "path_end": [4.0, 0.0],
            "width_m": 1.4,
            "rise_m": 0.8,
            "run_m": 4.0,
            "thickness_m": 0.12,
            "material": "Concrete",
        },
    )
    assert created.status_code == 200
    item = created.json()["item"]
    assert item["run_m"] == pytest.approx(4.0, abs=1e-6)
    assert item["slope_ratio"] == pytest.approx(0.2, abs=1e-6)
    assert item["rotation_deg"] == pytest.approx(0.0, abs=1e-6)

    grip = client.post(
        "/vesta/grips/update",
        json={
            "target_type": "ramp",
            "target_id": "RAMP_01",
            "grip_kind": "vertex",
            "vertex_index": 1,
            "position": [6.0, 2.0],
        },
    )
    assert grip.status_code == 200
    updated = grip.json()["item"]
    assert updated["path_end"] == [6.0, 2.0]
    assert updated["run_m"] == pytest.approx((40 ** 0.5), abs=1e-6)

    summary = client.get("/vesta/scene/summary")
    assert summary.status_code == 200
    payload = summary.json()
    assert payload["counts"]["ramps"] == 1
    assert payload["quantities"]["ramps_rise_m"] == pytest.approx(0.8, abs=1e-6)

    ifc = client.get("/vesta/scene/ifc")
    assert ifc.status_code == 200
    assert "IFCRAMP" in ifc.text


def test_wall_join_hardening_snaps_corner_and_tracks_hosted_window(tmp_path):
    client = TestClient(_load_app(tmp_path))

    wall_main = client.post(
        "/vesta/walls",
        json={
            "id": "W_JOIN_MAIN",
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
    assert wall_main.status_code == 200

    wall_branch = client.post(
        "/vesta/walls",
        json={
            "id": "W_JOIN_BRANCH",
            "level_id": "L1",
            "x1": 4.05,
            "y1": 0.04,
            "x2": 4.05,
            "y2": 3.0,
            "height_m": 3.0,
            "thickness_m": 0.2,
            "material": "Concrete Block",
        },
    )
    assert wall_branch.status_code == 200
    join_payload = wall_branch.json()["join_hardening"]
    assert "W_JOIN_BRANCH" in join_payload["updated_wall_ids"]

    joined_wall = client.get("/vesta/walls/W_JOIN_BRANCH")
    assert joined_wall.status_code == 200
    joined_item = joined_wall.json()
    assert joined_item["x1"] == pytest.approx(4.0, abs=1e-6)
    assert joined_item["y1"] == pytest.approx(0.0, abs=1e-6)
    assert joined_item["joins"]

    window = client.post(
        "/vesta/windows",
        json={
            "id": "WIN_JOIN",
            "level_id": "L1",
            "wall_id": "W_JOIN_BRANCH",
            "offset_m": 1.0,
            "sill_m": 1.1,
            "width_m": 1.2,
            "height_m": 1.0,
        },
    )
    assert window.status_code == 200

    moved_branch = client.post(
        "/vesta/walls/update",
        json={
            "id": "W_JOIN_BRANCH",
            "x1": 4.0,
            "y1": 0.0,
            "x2": 5.0,
            "y2": 3.0,
            "apply_snapping": False,
        },
    )
    assert moved_branch.status_code == 200
    hosted_windows = moved_branch.json()["hosted_updates"]["windows"]
    assert hosted_windows
    assert hosted_windows[0]["wall_id"] == "W_JOIN_BRANCH"
    assert hosted_windows[0]["y"] > 0.0


def test_roof_normalization_tracks_solver_metadata(tmp_path):
    client = TestClient(_load_app(tmp_path))

    created = client.post(
        "/vesta/roofs",
        json={
            "id": "ROOF_82",
            "level_id": "L1",
            "footprint": [[0, 0], [10, 0], [10, 4], [0, 4]],
            "height_m": 1.0,
            "slope_ratio": 0.2,
            "height_offset_m": 0.3,
            "thickness_m": 0.08,
            "material": "Ceramic Tile",
        },
    )
    assert created.status_code == 200
    roof = created.json()["item"]
    assert roof["ridge_axis"] == "x"
    assert roof["span_m"] == pytest.approx(4.0, abs=1e-6)
    assert roof["rise_m"] == pytest.approx(1.4, abs=1e-6)

    updated = client.put(
        "/vesta/roofs/ROOF_82",
        json={
            "id": "ROOF_82",
            "level_id": "L1",
            "footprint": [[0, 0], [4, 0], [4, 10], [0, 10]],
            "height_m": 1.0,
            "slope_ratio": 0.1,
            "height_offset_m": 0.5,
            "thickness_m": 0.1,
            "material": "Ceramic Tile",
        },
    )
    assert updated.status_code == 200
    updated_roof = updated.json()["item"]
    assert updated_roof["ridge_axis"] == "y"
    assert updated_roof["span_m"] == pytest.approx(4.0, abs=1e-6)
    assert updated_roof["rise_m"] == pytest.approx(1.2, abs=1e-6)


def test_wall_join_hardening_snaps_t_intersection_and_tracks_summary(tmp_path):
    client = TestClient(_load_app(tmp_path))

    wall_main = client.post(
        "/vesta/walls",
        json={
            "id": "W_T_MAIN",
            "level_id": "L1",
            "x1": 0.0,
            "y1": 0.0,
            "x2": 6.0,
            "y2": 0.0,
            "height_m": 3.0,
            "thickness_m": 0.2,
            "material": "Concrete Block",
        },
    )
    assert wall_main.status_code == 200

    wall_branch = client.post(
        "/vesta/walls",
        json={
            "id": "W_T_BRANCH",
            "level_id": "L1",
            "x1": 3.02,
            "y1": 0.06,
            "x2": 3.02,
            "y2": 3.0,
            "height_m": 3.0,
            "thickness_m": 0.2,
            "material": "Concrete Block",
        },
    )
    assert wall_branch.status_code == 200
    join_payload = wall_branch.json()["join_hardening"]
    assert "W_T_BRANCH" in join_payload["updated_wall_ids"]

    joined_branch = client.get("/vesta/walls/W_T_BRANCH")
    assert joined_branch.status_code == 200
    branch_item = joined_branch.json()
    assert branch_item["x1"] == pytest.approx(3.02, abs=1e-6)
    assert branch_item["y1"] == pytest.approx(0.0, abs=1e-6)
    join_types = {entry.get("join_type") for entry in branch_item.get("joins", [])}
    assert "t_intersection" in join_types
    assert branch_item["join_summary"]["t_intersection_count"] >= 1
    assert branch_item["join_summary"]["status"] in {"stable", "guarded"}


def test_ramp_level_integration_and_roof_ridge_axis_stay_stable(tmp_path):
    client = TestClient(_load_app(tmp_path))

    for level_id, elevation in (("L1", 0.0), ("L2", 3.0)):
        created_level = client.post(
            "/vesta/levels",
            json={"id": level_id, "name": level_id, "elevation_m": elevation},
        )
        assert created_level.status_code == 200

    ramp = client.post(
        "/vesta/ramps",
        json={
            "id": "RAMP_83",
            "base_level_id": "L1",
            "top_level_id": "L2",
            "path_start": [0.0, 0.0],
            "path_end": [30.0, 0.0],
            "width_m": 1.5,
            "run_m": 30.0,
            "slope_ratio": 0.1,
            "thickness_m": 0.15,
            "material": "Concrete",
        },
    )
    assert ramp.status_code == 200
    ramp_item = ramp.json()["item"]
    assert ramp_item["rise_m"] == pytest.approx(3.0, abs=1e-6)
    assert ramp_item["top_elevation_m"] == pytest.approx(3.0, abs=1e-6)
    assert ramp_item["level_integration_status"] == "linked"
    assert ramp_item["slope_percent"] == pytest.approx(10.0, abs=1e-6)
    assert ramp_item["accessibility_status"] == "guarded"

    roof = client.post(
        "/vesta/roofs",
        json={
            "id": "ROOF_83",
            "level_id": "L1",
            "footprint": [[0, 0], [4, 0], [4, 10], [0, 10]],
            "height_m": 1.0,
            "slope_ratio": 0.1,
            "height_offset_m": 0.5,
            "ridge_axis": "y",
            "eave_overhang_m": 0.3,
            "thickness_m": 0.1,
            "material": "Ceramic Tile",
        },
    )
    assert roof.status_code == 200
    roof_item = roof.json()["item"]
    assert roof_item["ridge_axis"] == "y"
    assert roof_item["ridge_line"] == [[2.0, -0.3], [2.0, 10.3]]
    assert roof_item["pitch_deg"] == pytest.approx(math.degrees(math.atan(0.1)), abs=1e-6)
    assert roof_item["rise_m"] == pytest.approx(1.2, abs=1e-6)
    assert roof_item["roof_solver_status"] == "stable"

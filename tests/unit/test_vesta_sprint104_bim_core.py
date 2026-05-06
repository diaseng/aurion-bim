import importlib.util
import os
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_vesta_app_sprint104",
        str(project_root / "apps" / "vesta" / "engine_vesta_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_vesta_sprint104_level_based_bim_core(tmp_path):
    client = TestClient(_load_app(tmp_path))

    bootstrap = client.post("/vesta/scene/default", json={"project_id": "SPRINT104", "reset_existing": True})
    assert bootstrap.status_code == 200
    levels = client.get("/vesta/levels").json()["items"]
    assert {level["id"] for level in levels} >= {"level_0", "level_1"}

    wall = client.post(
        "/vesta/walls",
        json={
            "id": "W104",
            "level_id": "level_0",
            "base_level_id": "level_0",
            "top_level_id": "level_1",
            "x1": 0,
            "y1": 0,
            "x2": 5,
            "y2": 0,
            "thickness_m": 0.15,
        },
    )
    assert wall.status_code == 200
    wall_item = wall.json()["item"]
    assert wall_item["ifc_class"] == "IfcWall"
    assert wall_item["height_m"] == 3.0

    door = client.post("/vesta/doors", json={"id": "D104", "wall_id": "W104", "offset_m": 1.5})
    window = client.post("/vesta/windows", json={"id": "WIN104", "wall_id": "W104", "offset_m": 3.2})
    assert door.status_code == 200
    assert window.status_code == 200
    assert door.json()["item"]["host_id"] == "W104"
    assert window.json()["item"]["wall_cut"] is True

    polygon = [[0, 0], [5, 0], [5, 4], [0, 4]]
    floor = client.post("/vesta/floors", json={"id": "F104", "level_id": "level_0", "polygon": polygon})
    slab = client.post("/vesta/slabs", json={"id": "S104", "level_id": "level_1", "polygon": polygon})
    ceiling = client.post(
        "/vesta/ceilings",
        json={"id": "C104", "level_id": "level_0", "top_level_id": "level_1", "polygon": polygon},
    )
    stair = client.post(
        "/vesta/stairs",
        json={
            "id": "STAIR104",
            "base_level_id": "level_0",
            "top_level_id": "level_1",
            "location_xy": [1.0, 1.0],
            "auto_height": True,
        },
    )
    assert floor.status_code == 200
    assert floor.json()["item"]["predefined_type"] == "FLOOR"
    assert slab.status_code == 200
    assert ceiling.status_code == 200
    assert ceiling.json()["item"]["ifc_class"] == "IfcCovering"
    assert stair.status_code == 200
    assert stair.json()["item"]["height_m"] == 3.0

    summary = client.get("/vesta/scene/summary")
    assert summary.status_code == 200
    counts = summary.json()["counts"]
    assert counts["walls"] == 1
    assert counts["slabs"] == 2
    assert counts["ceilings"] == 1
    assert counts["stairs"] == 1

    ifc = client.get("/vesta/scene/ifc")
    assert ifc.status_code == 200
    assert "IFCWALL" in ifc.text
    assert "IFCSLAB" in ifc.text
    assert "IFCCOVERING" in ifc.text
    assert "IFCSTAIR" in ifc.text
    assert "IFCRELVOIDSELEMENT" in ifc.text

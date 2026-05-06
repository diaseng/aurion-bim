from __future__ import annotations

import importlib.util
import json
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


def _load_vesta_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"engine_vesta_app_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(
        module_name,
        str(project_root / "apps" / "vesta" / "engine_vesta_app.py"),
    )
    if spec is None or spec.loader is None:
        raise RuntimeError("Unable to load Vesta app")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def test_vesta_massing_clear_and_reset(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    app = _load_vesta_app(tmp_path)
    client = TestClient(app)

    generate_response = client.post(
        "/vesta/massing/generate-building",
        json={
            "project_id": "DEMO_SAFE",
            "geometry_ref": {
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[0, 0], [12, 0], [12, 8], [0, 8], [0, 0]]],
                }
            },
            "floors": 2,
            "use_type": "residential",
        },
    )
    assert generate_response.status_code == 200
    massing_payload = generate_response.json()
    assert massing_payload["ok"] is True
    assert massing_payload["massing_session"]["project_id"] == "DEMO_SAFE"
    assert massing_payload["timing"]["flow"] == "massing_generation"

    massing = massing_payload["massing"]
    for level in massing["levels"]:
        assert client.post("/vesta/levels", json=level).status_code == 200
    for grid in massing["grids"]:
        assert client.post("/vesta/grids", json=grid).status_code == 200
    for wall in massing["walls"]:
        assert client.post("/vesta/walls", json=wall).status_code == 200
    for slab in massing["slabs"]:
        assert client.post("/vesta/slabs", json=slab).status_code == 200
    for room in massing["zones"]:
        assert (
            client.post(
                "/vesta/rooms",
                json={
                    "id": room["id"],
                    "level_id": room["level_id"],
                    "name": room["name"],
                    "polygon": room["polygon"],
                    "height_m": room["height_m"],
                },
            ).status_code
            == 200
        )
    assert (
        client.post(
            "/vesta/stairs",
            json={
                "id": massing["circulation_core"]["id"],
                "base_level_id": massing["circulation_core"]["base_level_id"],
                "top_level_id": massing["circulation_core"]["top_level_id"],
                "width_m": massing["circulation_core"]["width_m"],
                "riser_m": massing["circulation_core"]["riser_m"],
                "tread_m": massing["circulation_core"]["tread_m"],
                "steps": massing["circulation_core"]["steps"],
                "location_xy": massing["circulation_core"]["location_xy"],
                "rotation_deg": massing["circulation_core"]["rotation_deg"],
                "material": "Concrete",
            },
        ).status_code
        == 200
    )

    assert client.get("/vesta/walls").json()["count"] == len(massing["walls"])
    clear_response = client.post("/vesta/massing/clear", json={"project_id": "DEMO_SAFE"})
    assert clear_response.status_code == 200
    clear_payload = clear_response.json()
    assert clear_payload["cleared"] is True
    assert clear_payload["deleted"]["walls"] == len(massing["walls"])
    assert client.get("/vesta/walls").json()["count"] == 0
    assert client.get("/vesta/slabs").json()["count"] == 0
    assert client.get("/vesta/rooms").json()["count"] == 0
    assert client.get("/vesta/stairs").json()["count"] == 0

    reset_response = client.post("/vesta/massing/reset", json={"project_id": "DEMO_SAFE"})
    assert reset_response.status_code == 200
    reset_payload = reset_response.json()
    assert reset_payload["reset"] is True
    assert reset_payload["timing"]["flow"] == "massing_reset"

    state_file = tmp_path / "vesta" / "massing_state.json"
    state_payload = json.loads(state_file.read_text(encoding="utf-8"))
    assert state_payload["projects"] == {}

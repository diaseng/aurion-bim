from __future__ import annotations

import importlib.util
import os
from pathlib import Path

from fastapi.testclient import TestClient


def _load_app(tmpdir: Path):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)
    spec = importlib.util.spec_from_file_location(
        "engine_vesta_app_sprint87_catalog",
        str(project_root / "apps" / "vesta" / "engine_vesta_app.py"),
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module.app


def test_vesta_wall_creation_preserves_catalog_authoring_metadata(tmp_path):
    client = TestClient(_load_app(tmp_path))

    response = client.post(
        "/vesta/walls",
        json={
            "id": "W_CAT_001",
            "level_id": "L1",
            "x1": 0.0,
            "y1": 0.0,
            "x2": 4.2,
            "y2": 0.0,
            "height_m": 2.8,
            "thickness_m": 0.14,
            "material": "Bloco ceramico",
            "sinapi_code": "SINAPI_WALL_014",
            "family_id": "wall_internal",
            "family_type": "masonry_14cm",
            "family_name": "Parede interna",
            "display_name": "Parede interna 14 cm",
            "ifc_class": "IfcWall",
            "catalog": {
                "family_id": "wall_internal",
                "family_type": "masonry_14cm",
                "ifc_class": "IfcWall",
                "sinapi_code": "SINAPI_WALL_014",
                "lod": 300,
                "dimensions": {"thickness": 0.14, "height": 2.8},
                "material_profile": {"label": "Bloco ceramico"},
            },
        },
    )
    assert response.status_code == 200
    payload = response.json()["item"]
    assert payload["family_id"] == "wall_internal"
    assert payload["family_type"] == "masonry_14cm"
    assert payload["family_name"] == "Parede interna"
    assert payload["display_name"] == "Parede interna 14 cm"
    assert payload["ifc_class"] == "IfcWall"
    assert payload["catalog"]["lod"] == 300
    assert payload["catalog"]["dimensions"]["thickness"] == 0.14

    persisted = client.get("/vesta/walls/W_CAT_001")
    assert persisted.status_code == 200
    wall = persisted.json()
    assert wall["sinapi_code"] == "SINAPI_WALL_014"
    assert wall["family_id"] == "wall_internal"
    assert wall["catalog"]["material_profile"]["label"] == "Bloco ceramico"

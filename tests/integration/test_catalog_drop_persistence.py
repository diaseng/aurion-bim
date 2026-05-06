from __future__ import annotations

import importlib.util
import os
import uuid
from pathlib import Path

from fastapi.testclient import TestClient

from tools.blender.catalog_asset_job import run_catalog_asset_job


def _load_app(tmpdir: Path, rel_file: str, module_prefix: str):
    project_root = Path(__file__).resolve().parents[2]
    os.environ["AURION_DATA_DIR"] = str(tmpdir)

    module_name = f"{module_prefix}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, str(project_root / rel_file))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module from {rel_file}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.app


def test_catalog_drop_persistence_keeps_catalog_reference(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))
    monkeypatch.setenv("AURION_CATALOG_GENERATED_ROOT", str(tmp_path / "generated_catalog"))

    registered = run_catalog_asset_job(
        {
            "item_id": "chair_productized_basic",
            "name": "Chair Productized Basic",
            "category": "furniture",
            "discipline": "interior",
            "family_type": "chair",
            "version": "v1",
            "source_type": "blender_generated",
            "placeholder": False,
            "dimensions_m": {
                "width": 0.52,
                "depth": 0.56,
                "seat_height": 0.46,
            },
        },
        allow_blender=False,
    )["item"]

    client = TestClient(_load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "catalog_drop_persistence"))

    project_id = "CATALOG_DROP_PERSISTENCE"
    create_project = client.post(
        "/projects",
        json={
            "project_id": project_id,
            "name": "Catalog Drop Persistence",
            "description": "catalog persistence integration",
        },
    )
    assert create_project.status_code == 200

    revision = client.post(
        f"/projects/{project_id}/revisions/create",
        json={"description": "catalog drop bootstrap", "created_by": "integration-test"},
    )
    assert revision.status_code == 200
    revision_id = revision.json()["revision_id"]

    payload = {
        "id": "INT_CATALOG_DROP",
        "space_id": "LIVING_01",
        "layout_type": "furniture_layout",
        "furniture": [
            {
                "id": "INT_CATALOG_DROP_ITEM",
                "type": "chair",
                "position": [1.5, 2.0, 0.0],
                "dimensions": [0.52, 0.56, 0.9],
                "material": "fabric",
                "catalog": {
                    "item_id": registered["item_id"],
                    "name": registered["name"],
                    "category": registered["category"],
                    "discipline": registered["discipline"],
                    "family_type": registered["family_type"],
                    "version": registered["version"],
                    "source_type": registered["source_type"],
                    "source_ref": registered.get("source_ref"),
                    "preview_asset": registered.get("preview_asset"),
                    "placeholder": registered["placeholder"],
                    "asset_representations": registered["asset_representations"],
                },
            }
        ],
        "zones": [
            {
                "id": "INT_CATALOG_DROP_ZONE",
                "name": "LIVING_01",
                "origin": [0.0, 0.0, 0.0],
                "width_m": 5.0,
                "depth_m": 4.0,
            }
        ],
    }

    create_layout = client.post(
        f"/projects/{project_id}/revisions/{revision_id}/interior/layout",
        json=payload,
    )
    assert create_layout.status_code == 200

    snapshot = client.get(f"/projects/{project_id}/revisions/{revision_id}/interior/layout")
    assert snapshot.status_code == 200
    layouts = snapshot.json()["layouts"]
    assert layouts
    furniture = layouts[0]["furniture"][0]
    assert furniture["catalog"]["item_id"] == "chair_productized_basic"
    assert furniture["catalog"]["preview_asset"]

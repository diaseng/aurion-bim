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


def test_catalog_asset_registration_flow(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))
    monkeypatch.setenv("AURION_CATALOG_GENERATED_ROOT", str(tmp_path / "generated_catalog"))

    run_catalog_asset_job(
        {
            "item_id": "door_safe_enterprise",
            "name": "Door Safe Enterprise",
            "category": "door",
            "discipline": "interior",
            "family_type": "single",
            "version": "v2",
            "source_type": "blender_generated",
            "placeholder": False,
            "dimensions_m": {
                "width": 0.95,
                "height": 2.15,
                "thickness": 0.05,
            },
        },
        allow_blender=False,
    )

    client = TestClient(_load_app(tmp_path, "apps/orchestrator/orchestrator_app.py", "catalog_asset_registration"))

    listing = client.get(
        "/catalog/items",
        params={
            "category": "door",
            "source_type": "blender_generated",
        },
    )
    assert listing.status_code == 200
    payload = listing.json()
    assert payload["count"] >= 1
    assert any(item["item_id"] == "door_safe_enterprise" for item in payload["items"])

    detail = client.get("/catalog/items/door_safe_enterprise")
    assert detail.status_code == 200
    detail_payload = detail.json()
    assert detail_payload["item"]["version"] == "v2"
    assert detail_payload["item"]["asset_representations"]["metadata_json"]

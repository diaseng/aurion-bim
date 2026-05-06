from __future__ import annotations

from pathlib import Path

from tools.blender.catalog_asset_job import run_catalog_asset_job


def _resolve_generated_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return Path(__file__).resolve().parents[2] / value


def test_blender_pipeline_foundation_generates_safe_mode_assets(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))
    monkeypatch.setenv("AURION_CATALOG_GENERATED_ROOT", str(tmp_path / "generated_catalog"))

    result = run_catalog_asset_job(
        {
            "item_id": "vegetation-basic-safe",
            "name": "Vegetation Basic Safe",
            "category": "vegetation",
            "discipline": "interior",
            "family_type": "basic",
            "version": "v1",
            "source_type": "blender_generated",
            "placeholder": False,
            "dimensions_m": {
                "width": 1.4,
                "depth": 1.4,
                "height": 2.2,
            },
        },
        allow_blender=False,
    )

    item = result["item"]
    assert result["used_blender"] is False
    assert item["item_id"] == "vegetation-basic-safe"
    assert item["placeholder"] is True

    metadata_path = _resolve_generated_path(str(item["asset_representations"]["metadata_json"]))
    proxy_path = _resolve_generated_path(str(item["asset_representations"]["proxy_glb"]))
    hero_path = _resolve_generated_path(str(item["asset_representations"]["hero_glb"]))

    assert metadata_path.exists()
    assert proxy_path.exists()
    assert hero_path.exists()
    assert item["preview_asset"] == item["asset_representations"]["hero_glb"]

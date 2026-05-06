from __future__ import annotations

from pathlib import Path

from apps.catalog.catalog_registry import get_registry_item, list_registry_items, register_catalog_item


def _resolve_catalog_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return Path(__file__).resolve().parents[2] / value


def test_catalog_registry_merges_real_assets_and_safe_placeholders(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))

    payload = list_registry_items()

    assert payload["count"] >= 10
    categories = {item["category"] for item in payload["items"]}
    assert {"door", "window", "light", "column"}.issubset(categories)
    assert any(item["placeholder"] is True and item["source_type"] == "native" for item in payload["items"])
    assert any(item["placeholder"] is False and item["source_type"] == "blender_generated" for item in payload["items"])

    door_item = next(
        item
        for item in payload["items"]
        if item["category"] == "door" and item["placeholder"] is False
    )
    assert door_item["preview_asset"]
    assert _resolve_catalog_path(str(door_item["asset_representations"]["hero_glb"])).exists()


def test_catalog_registry_registers_versioned_external_item(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))

    registered = register_catalog_item(
        {
            "item_id": "external-window-enterprise",
            "name": "External Window Enterprise",
            "category": "window",
            "discipline": "interior",
            "family_type": "enterprise",
            "version": "v3",
            "source_type": "external_reference",
            "source_ref": "external://vendor/window-enterprise",
            "placeholder": False,
            "default_parameters": {
                "space_id": "FACADE_02",
                "layout_type": "window_layout",
                "furniture_type": "window",
                "dimensions": [1.4, 0.18, 1.2],
            },
        }
    )

    assert registered["item_id"] == "external-window-enterprise"
    assert registered["source_type"] == "external_reference"
    assert registered["version"] == "v3"

    loaded = get_registry_item("external-window-enterprise")
    assert loaded["item"]["family_type"] == "enterprise"
    assert loaded["item"]["default_parameters"]["dimensions"] == [1.4, 0.18, 1.2]

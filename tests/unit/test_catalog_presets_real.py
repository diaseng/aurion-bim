from __future__ import annotations

from apps.catalog.catalog_registry import list_registry_items


def test_catalog_registry_exposes_knowledge_driven_presets(monkeypatch, tmp_path):
    monkeypatch.setenv("AURION_UNIFIED_CATALOG_REGISTRY", str(tmp_path / "unified_catalog_registry.json"))

    payload = list_registry_items()
    items = {item["item_id"]: item for item in payload["items"]}

    assert "preset-door-standard-br" in items
    assert "preset-wall-layered-br" in items
    assert "template-kitchen-complete-br" in items
    assert items["preset-door-standard-br"]["default_parameters"]["material_preset"] == "wood_joinery_oak"
    assert items["preset-wall-layered-br"]["generation_metadata"]["knowledge_driven"] is True
    assert items["template-kitchen-complete-br"]["generation_metadata"]["template_children"]

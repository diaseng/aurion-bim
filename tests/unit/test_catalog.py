from __future__ import annotations

from apps.catalog.catalog_service import get_catalog_item, list_catalog_items


def test_catalog_lists_items_and_filters_by_discipline():
    payload = list_catalog_items()
    assert payload["count"] >= 5

    electrical = list_catalog_items(discipline="electrical")
    assert electrical["count"] >= 1
    assert all(item["discipline"] == "electrical" for item in electrical["items"])

    search = list_catalog_items(query="janela")
    assert search["count"] >= 1
    assert any(item["proxy_type"] == "window" for item in search["items"])


def test_catalog_get_item_returns_default_parameters():
    payload = get_catalog_item("hydraulic-fixture-tap")
    item = payload["item"]
    assert item["discipline"] == "hydraulic"
    assert item["proxy_type"] == "hydraulic-fixture"
    assert "default_parameters" in item
    assert item["default_parameters"]["fixture_type"] == "tap"

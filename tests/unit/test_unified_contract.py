from __future__ import annotations

from apps.catalog.catalog_models import normalize_catalog_item
from apps.catalog.contracts_unified import apply_unified_element_contract


def test_normalize_catalog_item_populates_unified_marketplace_fields():
    item = normalize_catalog_item(
        {
            "item_id": "door-standard-enterprise",
            "name": "Porta Standard Enterprise",
            "category": "door",
            "discipline": "interior",
            "family_type": "swing",
            "version": "v3",
            "source_type": "blender_generated",
            "placeholder": False,
            "description": "Porta comercial pronta para marketplace.",
            "thumbnail": "catalog/door-standard-enterprise.png",
            "preview_asset": "catalog/door-standard-enterprise.glb",
            "asset_representations": {
                "proxy_glb": "catalog/door-standard-enterprise.proxy.glb",
                "hero_glb": "catalog/door-standard-enterprise.hero.glb",
            },
            "material_profile": {
                "label": "Madeira",
                "category": "wood",
            },
            "tags": ["door", "marketplace", "brazil"],
            "default_parameters": {
                "dimensions": [0.9, 0.14, 2.1],
            },
        }
    )

    assert item["catalog_item_id"] == "door-standard-enterprise"
    assert item["family_id"] == "swing"
    assert item["ifc_class"] == "IfcDoor"
    assert item["sinapi_code"] == "SINAPI_003"
    assert item["cost_composition"]["quantity_method"] == "count"
    assert item["marketplace_ready"] is True
    assert item["ifc_compatible"] is True


def test_apply_unified_element_contract_enriches_revision_element_payload():
    payload = apply_unified_element_contract(
        {
            "id": "BEAM_UNIT",
            "category": "beam",
            "type": "beam",
            "discipline": "structural",
            "start": [0.0, 0.0, 3.0],
            "end": [5.0, 0.0, 3.0],
            "width_m": 0.24,
            "height_m": 0.45,
            "material_profile": {"label": "Concreto"},
            "cost_composition": {"code": "SINAPI_002", "unit": "m", "quantity_method": "length"},
        },
        element_id="BEAM_UNIT",
        discipline="structural",
    )

    assert payload["element_id"] == "BEAM_UNIT"
    assert payload["catalog_item_id"] == "BEAM_UNIT"
    assert payload["family_id"] == "BEAM_UNIT"
    assert payload["ifc_class"] == "IfcBeam"
    assert payload["sinapi_code"] == "SINAPI_002"
    assert payload["geometry_ref"]["start"] == [0.0, 0.0, 3.0]
    assert payload["geometry_ref"]["end"] == [5.0, 0.0, 3.0]

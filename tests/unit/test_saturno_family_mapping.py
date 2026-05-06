from __future__ import annotations

from fastapi.testclient import TestClient

from apps.saturno.engine_saturno_app import app
from apps.saturno.mapping_engine import resolve_family_sinapi_mapping


def test_resolve_family_sinapi_mapping_prefers_json_table():
    binding = resolve_family_sinapi_mapping(
        discipline="vesta",
        category="wall",
        family_type="wall_brick_14cm",
    )

    assert binding["sinapi_code"] == "SINAPI_001"
    assert binding["unit"] == "m2"
    assert binding["quantity_method"] == "area"
    assert binding["source"] == "sinapi_table"
    assert binding["composition"][0]["item"] == "alvenaria_ceramica_14cm"


def test_saturno_sinapi_by_family_endpoint_returns_binding():
    client = TestClient(app)

    response = client.get(
        "/saturno/sinapi/by-family",
        params={
            "family_id": "electrical_panel_board_small",
            "discipline": "electrical",
            "category": "panel",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["ok"] is True
    assert payload["binding"]["sinapi_code"] == "CUSTOM_ELEC_PANEL"
    assert payload["binding"]["source"] == "sinapi_table"
    assert payload["applicable"] is True

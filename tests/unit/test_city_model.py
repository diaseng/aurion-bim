from __future__ import annotations

import pytest

from apps.urban.city_model import generate_city_block, generate_city_model


def test_city_model_valid_payload_returns_canonical_contract():
    payload = {
        "project_id": "P_URB_001",
        "geometry": {
            "plots": [{"id": "P1", "area": 120.0}, {"id": "P2", "area": 110.0}],
            "buildings": [{"id": "B1", "floor_area": 180.0}],
            "site_area": 250.0,
        },
        "metadata": {"scenario": "baseline"},
    }

    result = generate_city_model(payload)

    assert result["status"] == "generated"
    assert isinstance(result["city_model"], dict)
    assert isinstance(result["warnings"], list)
    assert result["city_model"]["project_id"] == "P_URB_001"
    assert result["city_model"]["metadata"]["scenario"] == "baseline"
    assert "project_exists" in result["city_model"]["metadata"]


def test_city_model_invalid_payload_raises():
    with pytest.raises(ValueError, match="city model payload must be an object"):
        generate_city_model(["invalid"])  # type: ignore[arg-type]


def test_city_model_output_is_deterministic():
    payload = {
        "project_id": "P_URB_002",
        "geometry": {"plots": ["P1", "P2"], "buildings": ["B1", "B2"]},
        "metadata": {},
    }

    first = generate_city_model(payload)
    second = generate_city_model(payload)

    assert first == second


def test_generate_city_block_legacy_and_geometry_compatibility():
    legacy = generate_city_block({"plots": [1, 2, 3], "buildings": ["A", "B"]})
    canonical_like = generate_city_block({"geometry": {"plots": [1, 2], "buildings": ["A"]}})

    assert len(legacy.plots) == 3
    assert len(legacy.buildings) == 2
    assert len(canonical_like.plots) == 2
    assert len(canonical_like.buildings) == 1

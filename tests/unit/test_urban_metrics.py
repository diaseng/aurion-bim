from __future__ import annotations

import pytest

from apps.urban.city_model import generate_city_model
from apps.urban.urban_metrics import compute_density, compute_urban_metrics


def test_urban_metrics_valid_payload_returns_expected_keys():
    city_model = {
        "plots": [{"id": "P1", "area": 200.0}, {"id": "P2", "area": 200.0}],
        "buildings": [{"id": "B1", "floor_area": 100.0}, {"id": "B2", "floor_area": 80.0}],
        "geometry": {"site_area": 400.0},
    }
    payload = {"project_id": "P_MET_001", "city_model": city_model}

    result = compute_urban_metrics(payload)

    assert set(result.keys()) == {"density", "floor_area_ratio", "open_space_ratio"}
    assert result["density"] == 1.0
    assert result["floor_area_ratio"] == 0.45
    assert 0.0 <= result["open_space_ratio"] <= 1.0


def test_urban_metrics_invalid_payload_raises():
    with pytest.raises(ValueError, match="urban metrics payload must be an object"):
        compute_urban_metrics("invalid")  # type: ignore[arg-type]


def test_urban_metrics_is_deterministic():
    payload = {
        "project_id": "P_MET_002",
        "city_model": {
            "plots": ["P1", "P2", "P3"],
            "buildings": ["B1", "B2"],
            "geometry": {"site_area": 300},
        },
    }

    first = compute_urban_metrics(payload)
    second = compute_urban_metrics(payload)

    assert first == second


def test_urban_metrics_minimum_integration_with_city_model_output():
    generated = generate_city_model(
        {
            "project_id": "P_MET_003",
            "geometry": {"plots": ["P1", "P2"], "buildings": ["B1"]},
            "metadata": {},
        }
    )

    result = compute_urban_metrics(
        {
            "project_id": "P_MET_003",
            "city_model": generated["city_model"],
        }
    )

    assert result["density"] == 0.5
    assert compute_density({"plots": [1, 2, 3], "buildings": ["A", "B"]}) == 2 / 3

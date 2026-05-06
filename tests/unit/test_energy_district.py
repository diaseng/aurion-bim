from __future__ import annotations

import pytest

from apps.urban.energy_district import (
    district_cooling_load,
    district_energy_balance,
    simulate_energy_district,
)


def test_energy_district_valid_payload_returns_canonical_contract():
    payload = {
        "project_id": "P_EN_001",
        "buildings": [
            {"id": "B1", "floor_area": 100.0, "usage": "residential"},
            {"id": "B2", "floor_area": 200.0, "usage": "office"},
        ],
    }

    result = simulate_energy_district(payload)

    assert set(result.keys()) == {"energy_demand", "peak_load", "warnings"}
    assert result["energy_demand"] == 35000.0
    assert result["peak_load"] == 7000.0
    assert isinstance(result["warnings"], list)


def test_energy_district_invalid_payload_raises():
    with pytest.raises(ValueError, match="energy district payload must be an object"):
        simulate_energy_district("invalid")  # type: ignore[arg-type]


def test_energy_district_is_deterministic():
    payload = {
        "project_id": "P_EN_002",
        "buildings": [{"id": "B1", "floor_area": 150.0}],
    }

    first = simulate_energy_district(payload)
    second = simulate_energy_district(payload)

    assert first == second


def test_energy_district_safe_fallback_and_legacy_compatibility():
    fallback = simulate_energy_district({"project_id": "P_EN_003", "buildings": []})

    assert fallback["energy_demand"] == 0.0
    assert fallback["peak_load"] == 0.0
    assert any("No buildings provided" in warning for warning in fallback["warnings"])
    assert district_energy_balance({"buildings": ["A", "B"]}) == 200.0
    assert district_cooling_load({"buildings": ["A", "B"]}) == 10000.0

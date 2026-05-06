from __future__ import annotations

import pytest

from apps.ai.layout_optimizer import optimize_floorplan, score_layout


def test_layout_optimizer_valid_contract_payload_is_deterministic():
    payload = {
        "project_id": "P_AI_001",
        "layout": {
            "rooms": [
                {"type": "living", "area": 24},
                {"type": "bedroom", "area": 14},
            ]
        },
        "constraints": {"min_living": 20, "min_bedroom": 12},
        "goals": {"compactness": 0.8, "daylight": 0.7},
    }

    first = optimize_floorplan(payload)
    second = optimize_floorplan(payload)

    assert first["status"] == "optimized"
    assert second["status"] == "optimized"
    assert first["layout"] == second["layout"]
    assert first["score"] == second["score"]
    assert isinstance(first["warnings"], list)
    assert 0.0 <= first["score"] <= 1.0


def test_layout_optimizer_invalid_layout_rooms_raises():
    with pytest.raises(ValueError, match="layout.rooms must be a list"):
        optimize_floorplan(
            {
                "project_id": "P_AI_002",
                "layout": {"rooms": "not-a-list"},
                "constraints": {},
                "goals": {},
            }
        )


def test_layout_optimizer_legacy_payload_supported():
    legacy_layout = {"rooms": [{"type": "living"}, {"type": "bedroom"}]}
    result = optimize_floorplan(legacy_layout)

    assert result["status"] == "optimized"
    assert "layout" in result
    assert "rooms" in result  # legacy mirror
    assert len(result["rooms"]) == 2


def test_layout_score_helper_returns_interpretable_range():
    value = score_layout({"rooms": [{"type": "living", "area": 20}, {"type": "bedroom", "area": 12}]})
    assert 0.5 <= value <= 1.0

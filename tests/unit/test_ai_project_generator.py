from __future__ import annotations

import pytest

from apps.ai.project_generator import ProjectRequest, generate_project


def test_project_generator_valid_contract_payload_is_deterministic():
    payload = {
        "project_type": "residential",
        "constraints": {"min_living": 18},
        "requirements": {
            "site_area": 240,
            "floors": 2,
            "rooms": ["living", "kitchen", "bedroom"],
        },
    }

    first = generate_project(payload)
    second = generate_project(payload)

    assert first["status"] == "generated"
    assert second["status"] == "generated"
    assert first["proposal"] == second["proposal"]
    assert first["warnings"] == second["warnings"]

    proposal = first["proposal"]
    assert proposal["project_type"] == "residential"
    assert proposal["floors"] == 2
    assert proposal["site_area"] == 240.0
    assert proposal["elements_estimate"] > 0


def test_project_generator_invalid_constraints_payload_raises():
    with pytest.raises(ValueError, match="constraints must be an object"):
        generate_project(
            {
                "project_type": "residential",
                "constraints": ["invalid"],
                "requirements": {"rooms": ["living"]},
            }
        )


def test_project_generator_legacy_request_object_keeps_compatibility_keys():
    request = ProjectRequest(800, 2, ["living", "kitchen", "bedroom"])
    result = generate_project(request)

    assert result["status"] == "generated"
    assert result["project_id"] == "AUTO001"
    assert result["elements_created"] > 0
    assert isinstance(result["proposal"], dict)
    assert "warnings" in result


def test_project_generator_missing_rooms_adds_warning_and_fallback():
    result = generate_project(
        {
            "project_type": "generic",
            "constraints": {},
            "requirements": {"site_area": 100, "floors": 1, "rooms": []},
        }
    )

    assert result["status"] == "generated"
    assert result["proposal"]["rooms"] == ["multiuse"]
    assert any("No rooms provided" in warning for warning in result["warnings"])

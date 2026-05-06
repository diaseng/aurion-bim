from __future__ import annotations

from apps.plugins import endpoints_godmode


def test_ai_project_generator_contract_via_service_stub():
    payload = {
        "project_type": "residential",
        "constraints": {"min_living": 20},
        "requirements": {
            "site_area": 180,
            "floors": 1,
            "rooms": ["living", "kitchen", "bedroom"],
        },
    }

    result = endpoints_godmode.post_ai_project_generate(payload)
    assert result["status"] == "generated"
    assert isinstance(result["proposal"], dict)
    assert isinstance(result["warnings"], list)


def test_ai_layout_optimizer_contract_via_service_stub():
    payload = {
        "project_id": "P_AI_INTEGRATION_001",
        "layout": {"rooms": [{"type": "living", "area": 24}, {"type": "bedroom", "area": 14}]},
        "constraints": {"min_living": 20},
        "goals": {"compactness": 0.9},
    }

    result = endpoints_godmode.post_ai_layout_optimize(payload)
    assert result["status"] == "optimized"
    assert isinstance(result["layout"], dict)
    assert isinstance(result["warnings"], list)
    assert isinstance(result["score"], float)

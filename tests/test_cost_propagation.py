"""Test automatic cost propagation from BIM edits to budget updates."""

import pytest
import requests
import json
from pathlib import Path
import time


class TestCostPropagation:
    """Test cost propagation pipeline: wall edit → quantities update → budget recalc."""

    @pytest.mark.skip(reason="Requires running Vesta server")
    def test_wall_edit_triggers_budget_update(self):
        """Test that editing a wall triggers automatic budget recalculation."""
        # This test verifies the complete pipeline:
        # 1. Wall edit in Vesta
        # 2. Quantities recalculation
        # 3. Saturno budget update
        # 4. Artifact persistence

        # Step 1: Create a test wall
        vesta_url = "http://127.0.0.1:7010"
        wall_data = {
            "id": "test_wall_cost_prop",
            "x1": 0.0,
            "y1": 0.0,
            "x2": 10.0,
            "y2": 0.0,
            "height_m": 3.0,
            "level_id": "L1"
        }

        # Create wall
        create_response = requests.post(
            f"{vesta_url}/vesta/walls",
            json=wall_data
        )
        assert create_response.status_code == 200
        assert create_response.json()["ok"] is True

        # Step 2: Edit the wall (change length)
        update_data = {
            "id": "test_wall_cost_prop",
            "x1": 0.0,
            "y1": 0.0,
            "x2": 20.0,  # Double the length
            "y2": 0.0,
            "height_m": 3.0,
            "apply_snapping": False
        }

        update_response = requests.put(
            f"{vesta_url}/vesta/walls/parametric",
            json=update_data
        )
        assert update_response.status_code == 200
        assert update_response.json()["ok"] is True

        # Step 3: Verify quantities were updated
        quantities_response = requests.get(f"{vesta_url}/vesta/scene/quantities")
        assert quantities_response.status_code == 200
        quantities = quantities_response.json()

        # Should have wall area
        assert "walls" in quantities
        assert "area_m2" in quantities["walls"]
        assert quantities["walls"]["area_m2"] > 0

        # Step 4: Check that budget was recalculated and saved
        saturno_url = "http://127.0.0.1:7012"
        budget_response = requests.post(
            f"{saturno_url}/saturno/budget/from_scene",
            json={"project_id": "test_project"}
        )
        assert budget_response.status_code == 200
        budget = budget_response.json()

        # Verify budget structure
        assert budget["ok"] is True
        assert "totals" in budget
        assert "items" in budget
        assert "artifact_path" in budget
        assert budget["artifact_path"] == "budget_live.json"

        # Should have wall budget item
        wall_items = [item for item in budget["items"] if item["id"] == "budget_walls"]
        assert len(wall_items) == 1
        wall_item = wall_items[0]
        assert wall_item["qty"] > 0
        assert wall_item["unit"] == "m2"

        # Step 5: Verify artifact was saved
        artifacts_response = requests.get(f"{saturno_url}/saturno/artifacts/budget_live.json")
        assert artifacts_response.status_code == 200
        saved_budget = artifacts_response.json()

        # Should match the calculated budget
        assert saved_budget["totals"]["cost_subtotal"] == budget["totals"]["cost_subtotal"]
        assert len(saved_budget["items"]) == len(budget["items"])

    @pytest.mark.skip(reason="Requires running Vesta and Saturno servers")
    def test_budget_calculation_accuracy(self):
        """Test that budget calculations are accurate for known quantities."""
        vesta_url = "http://127.0.0.1:7010"
        saturno_url = "http://127.0.0.1:7012"

        # Get current quantities
        quantities_response = requests.get(f"{vesta_url}/vesta/scene/quantities")
        assert quantities_response.status_code == 200
        quantities = quantities_response.json()

        # Calculate expected wall area manually
        walls_response = requests.get(f"{vesta_url}/vesta/walls")
        assert walls_response.status_code == 200
        walls = walls_response.json()

        expected_wall_area = 0.0
        for wall in walls:
            x1, y1 = wall["x1"], wall["y1"]
            x2, y2 = wall["x2"], wall["y2"]
            height = wall.get("height_m", 3.0)
            length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
            expected_wall_area += length * height

        # Verify quantities match
        assert abs(quantities["walls"]["area_m2"] - expected_wall_area) < 0.01

        # Calculate budget
        budget_response = requests.post(
            f"{saturno_url}/saturno/budget/from_scene",
            json={}
        )
        assert budget_response.status_code == 200
        budget = budget_response.json()

        # Find wall budget item
        wall_items = [item for item in budget["items"] if item["id"] == "budget_walls"]
        if wall_items:
            wall_item = wall_items[0]
            # Quantity should match expected area
            assert abs(wall_item["qty"] - expected_wall_area) < 0.01

    @pytest.mark.skip(reason="Requires running servers")
    def test_event_driven_propagation(self):
        """Test that scene.updated events trigger budget recalculation."""
        orchestrator_url = "http://127.0.0.1:7005"
        saturno_url = "http://127.0.0.1:7012"

        # Emit scene.updated event manually
        event_data = {
            "type": "scene.updated",
            "source": "test",
            "payload": {
                "element_type": "wall",
                "element_id": "test_wall",
                "action": "updated"
            }
        }

        event_response = requests.post(
            f"{orchestrator_url}/events/emit",
            json=event_data
        )
        assert event_response.status_code == 200

        # Give a moment for event processing
        time.sleep(0.5)

        # Check that budget was recalculated
        budget_response = requests.post(
            f"{saturno_url}/saturno/budget/from_scene",
            json={}
        )
        assert budget_response.status_code == 200
        budget = budget_response.json()
        assert budget["ok"] is True

    @pytest.mark.skip(reason="Requires Vesta integration for quantities")
    def test_budget_artifact_persistence(self, saturno_client):
        """Test that budget artifacts are properly persisted."""

        # Calculate budget
        budget_response = saturno_client.post(
            "/saturno/budget/from_scene",
            json={"month": "2024-01", "uf": "SP"}
        )
        assert budget_response.status_code == 200
        budget = budget_response.json()

        # Verify artifact exists and matches
        artifacts_response = saturno_client.get("/saturno/artifacts/budget_live.json")
        assert artifacts_response.status_code == 200
        saved_budget = artifacts_response.json()

        # Compare key fields
        assert saved_budget["month"] == budget["month"]
        assert saved_budget["uf"] == budget["uf"]
        assert saved_budget["totals"]["cost_subtotal"] == budget["totals"]["cost_subtotal"]
        assert len(saved_budget["items"]) == len(budget["items"])

        # Verify it's valid JSON
        assert isinstance(saved_budget, dict)
        assert "ts" in saved_budget
        assert "ok" in saved_budget
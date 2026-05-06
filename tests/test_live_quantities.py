"""
Test Live Quantities
====================

Tests for live quantity and cost calculation updates.
"""

import os
import sys
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import pytest
from unittest.mock import patch, MagicMock
from apps.kernel.live_quantities import (
    LiveQuantitiesManager, QuantityUpdate, CostUpdate,
    live_quantities_manager
)


class TestLiveQuantities:
    """Test cases for live quantities system"""

    def test_quantity_update_creation(self):
        """Test creating a quantity update"""
        update = QuantityUpdate(
            element_id="wall_1",
            quantity_type="area",
            new_value=15.0,
            unit="m2"
        )

        assert update.element_id == "wall_1"
        assert update.quantity_type == "area"
        assert update.new_value == 15.0
        assert update.unit == "m2"
        assert update.old_value is None

    def test_cost_update_creation(self):
        """Test creating a cost update"""
        update = CostUpdate(
            element_id="wall_1",
            cost_category="material",
            new_cost=1500.0,
            currency="BRL"
        )

        assert update.element_id == "wall_1"
        assert update.cost_category == "material"
        assert update.new_cost == 1500.0
        assert update.currency == "BRL"
        assert update.old_cost is None

    def test_live_quantities_manager_init(self):
        """Test live quantities manager initialization"""
        manager = LiveQuantitiesManager()

        assert len(manager.quantity_updates) == 0
        assert len(manager.cost_updates) == 0
        assert manager.saturno_endpoint == "http://localhost:8001"

    def test_update_quantities_after_edit(self):
        """Test updating quantities after element edit"""
        from apps.kernel.families import family_registry

        manager = LiveQuantitiesManager()

        # Create a wall instance
        instance = family_registry.create_instance("basic_wall", "Test Wall")
        instance.parameters["length"] = 10.0
        instance.parameters["height"] = 3.0
        instance.parameters["thickness"] = 0.15

        # Update quantities
        success = manager.update_quantities_after_edit(instance.instance_id)

        quantity_types = {u.quantity_type for u in manager.quantity_updates}

        # Test cost update
        with patch('requests.post') as mock_post:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_post.return_value = mock_response

            success = manager.trigger_cost_update(instance.instance_id)

        assert success
        assert len(manager.cost_updates) > 0

        # Check cost categories
        cost_categories = {u.cost_category for u in manager.cost_updates}
        assert "material" in cost_categories
        assert "labor" in cost_categories

    @patch('requests.post')
    def test_send_to_saturno_success(self, mock_post):
        """Test successful sending to Saturno"""
        manager = LiveQuantitiesManager()

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_post.return_value = mock_response

        costs = {"material": 1000.0, "labor": 500.0, "total": 1500.0}
        success = manager._send_to_saturno("wall_1", costs)

        assert success
        mock_post.assert_called_once()

        # Check call arguments
        call_args = mock_post.call_args
        assert call_args[0][0] == "http://localhost:8001/saturno/budget/from_scene"
        payload = call_args[1]["json"]
        assert payload["element_id"] == "wall_1"
        assert payload["costs"] == costs

    @patch('requests.post')
    def test_send_to_saturno_failure(self, mock_post):
        """Test failed sending to Saturno"""
        manager = LiveQuantitiesManager()

        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_post.return_value = mock_response

        costs = {"total": 1000.0}
        success = manager._send_to_saturno("wall_1", costs)

        assert not success

    @patch('requests.post', side_effect=Exception("Network error"))
    def test_send_to_saturno_network_error(self, mock_post):
        """Test network error when sending to Saturno"""
        manager = LiveQuantitiesManager()

        costs = {"total": 1000.0}
        success = manager._send_to_saturno("wall_1", costs)

        assert not success

    def test_calculate_costs(self):
        """Test cost calculation from quantities"""
        manager = LiveQuantitiesManager()

        quantity_updates = [
            QuantityUpdate(
                element_id="wall_1",
                quantity_type="area",
                new_value=20.0,
                unit="m2"
            ),
            QuantityUpdate(
                element_id="wall_1",
                quantity_type="length",
                new_value=10.0,
                unit="m"
            )
        ]

        costs = manager._calculate_costs(quantity_updates)

        assert "material" in costs
        assert "labor" in costs
        assert "total" in costs

        # Check calculations (area * 150 + length * 25 for material, etc.)
        expected_material = 20.0 * 150.0 + 10.0 * 25.0
        expected_labor = 20.0 * 50.0 + 10.0 * 15.0
        expected_total = expected_material + expected_labor

        assert costs["material"] == expected_material
        assert costs["labor"] == expected_labor
        assert costs["total"] == expected_total

    def test_get_quantity_updates(self):
        """Test getting quantity updates"""
        manager = LiveQuantitiesManager()

        # Add updates
        update1 = QuantityUpdate(element_id="wall_1", quantity_type="area", new_value=20.0, unit="m2")
        update2 = QuantityUpdate(element_id="wall_2", quantity_type="volume", new_value=10.0, unit="m3")
        manager.quantity_updates.extend([update1, update2])

        # Get all updates
        all_updates = manager.get_quantity_updates()
        assert len(all_updates) == 2

        # Get updates for specific element
        wall1_updates = manager.get_quantity_updates("wall_1")
        assert len(wall1_updates) == 1
        assert wall1_updates[0].element_id == "wall_1"

    def test_get_cost_updates(self):
        """Test getting cost updates"""
        manager = LiveQuantitiesManager()

        # Add updates
        update1 = CostUpdate(element_id="wall_1", cost_category="material", new_cost=1000.0)
        update2 = CostUpdate(element_id="wall_2", cost_category="labor", new_cost=500.0)
        manager.cost_updates.extend([update1, update2])

        # Get all updates
        all_updates = manager.get_cost_updates()
        assert len(all_updates) == 2

        # Get updates for specific element
        wall1_updates = manager.get_cost_updates("wall_1")
        assert len(wall1_updates) == 1
        assert wall1_updates[0].element_id == "wall_1"

    def test_clear_updates(self):
        """Test clearing all updates"""
        manager = LiveQuantitiesManager()

        # Add updates
        manager.quantity_updates.append(QuantityUpdate(element_id="wall_1", quantity_type="area", new_value=20.0, unit="m2"))
        manager.cost_updates.append(CostUpdate(element_id="wall_1", cost_category="material", new_cost=1000.0))

        assert len(manager.quantity_updates) == 1
        assert len(manager.cost_updates) == 1

        manager.clear_updates()

        assert len(manager.quantity_updates) == 0
        assert len(manager.cost_updates) == 0

    def test_set_saturno_endpoint(self):
        """Test setting Saturno endpoint"""
        manager = LiveQuantitiesManager()

        assert manager.saturno_endpoint == "http://localhost:8001"

        manager.set_saturno_endpoint("http://production-saturno:8001")

        assert manager.saturno_endpoint == "http://production-saturno:8001"

    def test_update_quantities_nonexistent_element(self):
        """Test updating quantities for non-existent element"""
        manager = LiveQuantitiesManager()

        success = manager.update_quantities_after_edit("nonexistent_element")

        assert not success

    def test_trigger_cost_update_no_quantities(self):
        """Test triggering cost update when no quantities exist"""
        manager = LiveQuantitiesManager()

        success = manager.trigger_cost_update("wall_1")

        assert not success  # No quantity updates to process

    def test_global_live_quantities_manager(self):
        """Test the global live quantities manager instance"""
        # Clear existing updates
        live_quantities_manager.clear_updates()

        assert len(live_quantities_manager.quantity_updates) == 0
        assert len(live_quantities_manager.cost_updates) == 0

        # Test setting endpoint
        live_quantities_manager.set_saturno_endpoint("http://test-endpoint:8001")
        assert live_quantities_manager.saturno_endpoint == "http://test-endpoint:8001"
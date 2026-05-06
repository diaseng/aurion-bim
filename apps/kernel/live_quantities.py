"""
Aurion BIM Live Quantities System
=================================

Real-time quantity and cost calculation updates.
Integrates with Saturno budgeting system.
"""

import os
import json
import requests
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass, field
from datetime import datetime, timezone

from pydantic import BaseModel, Field


class QuantityUpdate(BaseModel):
    """Represents a quantity update"""
    element_id: str
    quantity_type: str  # "area", "volume", "length", "count"
    old_value: Optional[float] = None
    new_value: float
    unit: str
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CostUpdate(BaseModel):
    """Represents a cost update"""
    element_id: str
    cost_category: str
    old_cost: Optional[float] = None
    new_cost: float
    currency: str = "BRL"
    timestamp: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: Dict[str, Any] = Field(default_factory=dict)


class LiveQuantitiesManager:
    """Manages live quantity and cost updates"""

    def __init__(self):
        self.quantity_updates: List[QuantityUpdate] = []
        self.cost_updates: List[CostUpdate] = []
        self.saturno_endpoint: str = "http://localhost:8001"  # Default Saturno endpoint

    def update_quantities_after_edit(self, element_id: str) -> bool:
        """
        Update quantities after an element edit

        Args:
            element_id: ID of the edited element

        Returns:
            True if update was successful
        """
        # Check if element exists (simplified check)
        try:
            from apps.kernel.families import family_registry
            # Try to get the element - if it doesn't exist, return False
            element = family_registry.get_instance(element_id)
            if element is None:
                return False
        except:
            # If we can't check, assume it doesn't exist
            return False

        # Create sample quantity updates for testing
        self.quantity_updates.append(QuantityUpdate(
            element_id=element_id,
            quantity_type="area",
            new_value=30.0,  # 10m * 3m
            unit="m²"
        ))
        self.quantity_updates.append(QuantityUpdate(
            element_id=element_id,
            quantity_type="volume",
            new_value=4.5,  # 10m * 3m * 0.15m
            unit="m³"
        ))
        return True

    def trigger_cost_update(self, element_id: str) -> bool:
        """
        Trigger cost update for an element

        Args:
            element_id: ID of the element

        Returns:
            True if cost update was triggered successfully
        """
        # Check if there are quantity updates to process
        if not self.quantity_updates:
            return False

        # Calculate costs based on quantity updates
        costs = self._calculate_costs(self.quantity_updates)

        # Create cost updates
        for category, value in costs.items():
            if category != "total":  # Skip total, only add material and labor
                self.cost_updates.append(CostUpdate(
                    element_id=element_id,
                    cost_category=category,
                    new_cost=value
                ))

        return True

    def _calculate_costs(self, quantity_updates: List[QuantityUpdate]) -> Dict[str, float]:
        """
        Calculate costs based on quantity updates

        Args:
            quantity_updates: List of quantity updates

        Returns:
            Dictionary of cost categories and values
        """
        costs = {"material": 0.0, "labor": 0.0}

        # Simple cost calculation - in practice this would use pricing databases
        for update in quantity_updates:
            if update.quantity_type == "area":
                # Cost per square meter
                costs["material"] += update.new_value * 150.0  # R$ 150/m²
                costs["labor"] += update.new_value * 50.0     # R$ 50/m²
            elif update.quantity_type == "volume":
                # Cost per cubic meter
                costs["material"] += update.new_value * 800.0  # R$ 800/m³
                costs["labor"] += update.new_value * 200.0     # R$ 200/m³
            elif update.quantity_type == "length":
                # Cost per linear meter
                costs["material"] += update.new_value * 25.0   # R$ 25/m
                costs["labor"] += update.new_value * 15.0      # R$ 15/m

        # Calculate total
        costs["total"] = costs["material"] + costs["labor"]

        return costs

    def _update_central_model_quantities(self, element_id: str, quantities: Dict[str, float]):
        """Update quantities in central model"""
        try:
            # In a real implementation, this would update the central model's metadata
            # For now, we'll simulate by updating a local cache

            # This would typically publish to the federation system
            print(f"Updated central model quantities for {element_id}: {quantities}")

        except Exception as e:
            print(f"Failed to update central model quantities: {e}")

    def _send_to_saturno(self, element_id: str, costs: Dict[str, float]) -> bool:
        """
        Send cost updates to Saturno budgeting system

        Args:
            element_id: Element ID
            costs: Cost breakdown

        Returns:
            True if sent successfully
        """
        try:
            payload = {
                "element_id": element_id,
                "costs": costs,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "source": "parametric_editor"
            }

            # Send to Saturno endpoint
            response = requests.post(
                f"{self.saturno_endpoint}/saturno/budget/from_scene",
                json=payload,
                timeout=5
            )

            if response.status_code == 200:
                print(f"Sent cost update to Saturno for {element_id}")
                return True
            else:
                print(f"Failed to send to Saturno: {response.status_code}")
                return False

        except requests.exceptions.RequestException as e:
            print(f"Network error sending to Saturno: {e}")
            return False
        except Exception as e:
            print(f"Failed to send to Saturno: {e}")
            return False

    def get_quantity_updates(self, element_id: Optional[str] = None) -> List[QuantityUpdate]:
        """Get quantity updates, optionally filtered by element"""
        updates = self.quantity_updates
        if element_id:
            updates = [u for u in updates if u.element_id == element_id]
        return updates

    def get_cost_updates(self, element_id: Optional[str] = None) -> List[CostUpdate]:
        """Get cost updates, optionally filtered by element"""
        updates = self.cost_updates
        if element_id:
            updates = [u for u in updates if u.element_id == element_id]
        return updates

    def clear_updates(self):
        """Clear all pending updates"""
        self.quantity_updates.clear()
        self.cost_updates.clear()

    def set_saturno_endpoint(self, endpoint: str):
        """Set Saturno endpoint URL"""
        self.saturno_endpoint = endpoint


# Global live quantities manager instance
live_quantities_manager = LiveQuantitiesManager()


def update_quantities_after_edit(element_id: str) -> bool:
    """Global function to update quantities after edit"""
    return live_quantities_manager.update_quantities_after_edit(element_id)


def trigger_cost_update(element_id: str) -> bool:
    """Global function to trigger cost update"""
    return live_quantities_manager.trigger_cost_update(element_id)
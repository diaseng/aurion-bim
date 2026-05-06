"""
Aurion BIM Auto Quantity Engine

Automatic quantity calculation for parametric BIM elements.
Computes areas, volumes, and other quantities for cost estimation.
"""

import math
from typing import List, Dict, Any, Optional
from dataclasses import dataclass

from apps.kernel.parametric_elements import ElementBase


@dataclass
class QuantityResult:
    """Result of quantity calculations."""
    element_id: str
    element_type: str
    quantities: Dict[str, float]
    unit_cost: Optional[float] = None
    total_cost: Optional[float] = None


@dataclass
class ProjectQuantities:
    """Aggregated quantities for entire project."""
    walls_area: float = 0.0
    walls_volume: float = 0.0
    doors_area: float = 0.0
    doors_count: int = 0
    windows_area: float = 0.0
    windows_count: int = 0
    slabs_area: float = 0.0
    slabs_volume: float = 0.0
    total_area: float = 0.0
    total_volume: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "walls_area": round(self.walls_area, 2),
            "walls_volume": round(self.walls_volume, 2),
            "doors_area": round(self.doors_area, 2),
            "doors_count": self.doors_count,
            "windows_area": round(self.windows_area, 2),
            "windows_count": self.windows_count,
            "slabs_area": round(self.slabs_area, 2),
            "slabs_volume": round(self.slabs_volume, 2),
            "total_area": round(self.total_area, 2),
            "total_volume": round(self.total_volume, 2)
        }


class QuantityEngine:
    """Engine for automatic quantity calculation."""

    def __init__(self):
        self.unit_costs = {
            "wall_concrete": 150.0,  # R$/m²
            "wall_brick": 120.0,
            "door_wood": 300.0,      # R$/unit
            "door_metal": 500.0,
            "window_glass": 200.0,   # R$/unit
            "window_aluminum": 400.0,
            "slab_concrete": 180.0,  # R$/m²
            "slab_steel": 250.0
        }

    def compute_element_quantities(self, element: ElementBase) -> QuantityResult:
        """
        Compute quantities for a single element.

        Args:
            element: Parametric element

        Returns:
            QuantityResult with computed quantities
        """
        element_type = element.__class__.__name__.replace("Parametric", "").lower()
        quantities = {}

        if element_type == "wall":
            quantities.update(self.compute_wall_quantities(element))
        elif element_type == "door":
            quantities.update(self.compute_door_quantities(element))
        elif element_type == "window":
            quantities.update(self.compute_window_quantities(element))
        elif element_type == "slab":
            quantities.update(self.compute_slab_quantities(element))

        # Calculate costs if SINAPI code is available
        unit_cost = None
        total_cost = None

        if hasattr(element.params, 'sinapi_code') and element.params.sinapi_code:
            unit_cost = self.unit_costs.get(element.params.sinapi_code)
            if unit_cost:
                # For area-based items, multiply by area
                if element_type in ["wall", "slab"]:
                    total_cost = unit_cost * quantities.get("area", 0)
                else:  # Count-based items
                    total_cost = unit_cost

        return QuantityResult(
            element_id=element.id,
            element_type=element_type,
            quantities=quantities,
            unit_cost=unit_cost,
            total_cost=total_cost
        )

    def compute_wall_quantities(self, wall: ElementBase) -> Dict[str, float]:
        """
        Compute quantities for a wall element.

        Args:
            wall: ParametricWall element

        Returns:
            Dictionary with wall quantities
        """
        if not hasattr(wall, 'geometry') or not wall.geometry:
            return {}

        # Wall dimensions
        start = wall.params.start
        end = wall.params.end
        height = wall.params.height
        thickness = wall.params.thickness

        # Length calculation
        length = math.sqrt(
            (end[0] - start[0])**2 +
            (end[1] - start[1])**2
        )

        # Areas (both sides + top/bottom)
        lateral_area = 2 * length * height  # Two lateral faces
        top_bottom_area = 2 * length * thickness  # Top and bottom faces
        end_areas = 2 * height * thickness  # Two end faces

        total_area = lateral_area + top_bottom_area + end_areas

        # Volume
        volume = length * height * thickness

        return {
            "length": round(length, 3),
            "height": round(height, 3),
            "thickness": round(thickness, 3),
            "area": round(total_area, 2),
            "volume": round(volume, 2),
            "lateral_area": round(lateral_area, 2),
            "surface_area": round(lateral_area, 2)  # For painting/finishing
        }

    def compute_door_quantities(self, door: ElementBase) -> Dict[str, float]:
        """
        Compute quantities for a door element.

        Args:
            door: ParametricDoor element

        Returns:
            Dictionary with door quantities
        """
        if not hasattr(door, 'geometry') or not door.geometry:
            return {}

        width = door.params.width
        height = door.params.height
        thickness = door.params.thickness

        # Door area (both sides)
        area = 2 * width * height

        # Frame perimeter (simplified)
        frame_perimeter = 2 * (width + height)

        # Volume
        volume = width * height * thickness

        return {
            "width": round(width, 3),
            "height": round(height, 3),
            "thickness": round(thickness, 3),
            "area": round(area, 2),
            "volume": round(volume, 2),
            "frame_perimeter": round(frame_perimeter, 2),
            "count": 1
        }

    def compute_window_quantities(self, window: ElementBase) -> Dict[str, float]:
        """
        Compute quantities for a window element.

        Args:
            window: ParametricWindow element

        Returns:
            Dictionary with window quantities
        """
        if not hasattr(window, 'geometry') or not window.geometry:
            return {}

        width = window.params.width
        height = window.params.height
        thickness = window.params.thickness

        # Window area (glass area)
        area = width * height

        # Frame perimeter
        frame_perimeter = 2 * (width + height)

        # Volume (frame volume, glass is thin)
        volume = width * height * thickness

        return {
            "width": round(width, 3),
            "height": round(height, 3),
            "thickness": round(thickness, 3),
            "area": round(area, 2),  # Glass area
            "volume": round(volume, 2),
            "frame_perimeter": round(frame_perimeter, 2),
            "count": 1
        }

    def compute_slab_quantities(self, slab: ElementBase) -> Dict[str, float]:
        """
        Compute quantities for a slab element.

        Args:
            slab: ParametricSlab element

        Returns:
            Dictionary with slab quantities
        """
        if not hasattr(slab, 'geometry') or not slab.geometry:
            return {}

        thickness = slab.params.thickness

        # Use geometry area and volume
        area = slab.geometry.area
        volume = slab.geometry.volume

        # Perimeter calculation (simplified for first face)
        if slab.geometry.faces and len(slab.geometry.faces) > 0:
            perimeter = 0
            face = slab.geometry.faces[0]  # Top face
            for i in range(len(face)):
                j = (i + 1) % len(face)
                p1 = face[i]
                p2 = face[j]
                perimeter += math.sqrt(
                    (p2[0] - p1[0])**2 + (p2[1] - p1[1])**2
                )
        else:
            perimeter = 0

        return {
            "thickness": round(thickness, 3),
            "area": round(area, 2),
            "volume": round(volume, 2),
            "perimeter": round(perimeter, 2)
        }

    def compute_project_quantities(self, elements: List[ElementBase]) -> ProjectQuantities:
        """
        Compute aggregated quantities for entire project.

        Args:
            elements: List of all parametric elements

        Returns:
            ProjectQuantities with aggregated results
        """
        quantities = ProjectQuantities()

        for element in elements:
            element_type = element.__class__.__name__.replace("Parametric", "").lower()
            element_quantities = self.compute_element_quantities(element)

            if element_type == "wall":
                quantities.walls_area += element_quantities.quantities.get("area", 0)
                quantities.walls_volume += element_quantities.quantities.get("volume", 0)
            elif element_type == "door":
                quantities.doors_area += element_quantities.quantities.get("area", 0)
                quantities.doors_count += 1
            elif element_type == "window":
                quantities.windows_area += element_quantities.quantities.get("area", 0)
                quantities.windows_count += 1
            elif element_type == "slab":
                quantities.slabs_area += element_quantities.quantities.get("area", 0)
                quantities.slabs_volume += element_quantities.quantities.get("volume", 0)

        # Calculate totals
        quantities.total_area = (
            quantities.walls_area + quantities.doors_area +
            quantities.windows_area + quantities.slabs_area
        )
        quantities.total_volume = (
            quantities.walls_volume + quantities.slabs_volume
        )

        return quantities

    def update_central_model_quantities(self, central_model: Any, elements: List[ElementBase]):
        """
        Update central model metadata with computed quantities.

        Args:
            central_model: Central model object
            elements: List of parametric elements
        """
        project_quantities = self.compute_project_quantities(elements)

        # Ensure metadata exists
        if not hasattr(central_model, 'metadata'):
            central_model.metadata = {}

        central_model.metadata['quantities'] = project_quantities.to_dict()
        central_model.metadata['quantities_updated'] = True

    def get_cost_estimate(self, elements: List[ElementBase]) -> Dict[str, Any]:
        """
        Generate cost estimate based on quantities and unit costs.

        Args:
            elements: List of parametric elements

        Returns:
            Cost estimate dictionary
        """
        total_cost = 0.0
        cost_breakdown = {}

        for element in elements:
            element_result = self.compute_element_quantities(element)
            if element_result.total_cost:
                element_type = element_result.element_type
                if element_type not in cost_breakdown:
                    cost_breakdown[element_type] = {
                        "count": 0,
                        "total_cost": 0.0,
                        "unit_cost": element_result.unit_cost
                    }
                cost_breakdown[element_type]["count"] += 1
                cost_breakdown[element_type]["total_cost"] += element_result.total_cost
                total_cost += element_result.total_cost

        return {
            "total_cost": round(total_cost, 2),
            "breakdown": cost_breakdown,
            "currency": "BRL",
            "notes": "Cost estimate based on SINAPI codes and parametric quantities"
        }
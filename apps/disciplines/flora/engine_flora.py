"""
Aurion BIM Flora Discipline - Landscape Architecture

Handles landscape elements: trees, plants, hardscape, irrigation, etc.
"""

from typing import List, Dict, Any, Optional
from apps.disciplines.base_discipline import DisciplineEngine
from apps.kernel.parametric_elements import ElementBase, ElementParams


class LandscapeParams(ElementParams):
    """Parameters for landscape elements."""
    position: List[float] = []
    size: List[float] = []  # [width, height, depth]
    species: str = ""
    planting_date: str = ""
    maintenance_schedule: str = ""


class ParametricTree(ElementBase):
    """Parametric tree element."""

    def __init__(self, element_id: str, params: LandscapeParams):
        super().__init__(element_id, "flora", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcBuildingElementProxy"  # Trees don't have specific IFC class

    def compute_geometry(self):
        """Compute tree geometry (simplified as bounding volume)."""
        from apps.kernel.parametric_elements import ElementGeometry
        pos = self.params.position
        size = self.params.size

        # Simple bounding box for tree
        vertices = [
            (pos[0] - size[0]/2, pos[1] - size[0]/2, pos[2]),
            (pos[0] + size[0]/2, pos[1] - size[0]/2, pos[2]),
            (pos[0] + size[0]/2, pos[1] + size[0]/2, pos[2]),
            (pos[0] - size[0]/2, pos[1] + size[0]/2, pos[2]),
            (pos[0] - size[0]/2, pos[1] - size[0]/2, pos[2] + size[1]),
            (pos[0] + size[0]/2, pos[1] - size[0]/2, pos[2] + size[1]),
            (pos[0] + size[0]/2, pos[1] + size[0]/2, pos[2] + size[1]),
            (pos[0] - size[0]/2, pos[1] + size[0]/2, pos[2] + size[1]),
        ]

        bounding_box = (
            (min(v[0] for v in vertices), min(v[1] for v in vertices), min(v[2] for v in vertices)),
            (max(v[0] for v in vertices), max(v[1] for v in vertices), max(v[2] for v in vertices))
        )

        # Simplified volume calculation
        volume = size[0] * size[0] * size[1] * 0.5  # Rough estimate

        return ElementGeometry(
            bounding_box=bounding_box,
            vertices=vertices,
            area=size[0] * size[0],  # Crown area
            volume=volume
        )


class ParametricPlant(ElementBase):
    """Parametric plant element."""

    def __init__(self, element_id: str, params: LandscapeParams):
        super().__init__(element_id, "flora", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcBuildingElementProxy"

    def compute_geometry(self):
        """Compute plant geometry."""
        from apps.kernel.parametric_elements import ElementGeometry
        pos = self.params.position
        size = self.params.size

        # Simple cylindrical volume for plants
        radius = size[0] / 2
        height = size[1]

        # Approximate bounding box
        bounding_box = (
            (pos[0] - radius, pos[1] - radius, pos[2]),
            (pos[0] + radius, pos[1] + radius, pos[2] + height)
        )

        # Cylindrical volume approximation
        volume = 3.14159 * radius * radius * height

        return ElementGeometry(
            bounding_box=bounding_box,
            area=3.14159 * radius * radius,  # Base area
            volume=volume
        )


class FloraEngine(DisciplineEngine):
    """Landscape Architecture discipline engine."""

    def __init__(self):
        super().__init__("flora")

    def get_discipline_prefix(self) -> str:
        return "F"

    def get_ifc_classes(self) -> List[str]:
        return ["IfcBuildingElementProxy"]  # Landscape elements

    def validate_elements(self, elements: List[ElementBase]) -> List[str]:
        """Validate landscape elements."""
        errors = []

        for elem in elements:
            if not hasattr(elem.params, 'position') or not elem.params.position:
                errors.append(f"Element {elem.id}: missing position")

            if hasattr(elem.params, 'species') and not elem.params.species:
                errors.append(f"Element {elem.id}: missing species")

            # Check for overlapping plants
            for other in elements:
                if elem.id != other.id and hasattr(elem.params, 'position') and hasattr(other.params, 'position'):
                    distance = ((elem.params.position[0] - other.params.position[0])**2 +
                              (elem.params.position[1] - other.params.position[1])**2)**0.5
                    if distance < 0.5:  # Minimum 50cm spacing
                        errors.append(f"Elements {elem.id} and {other.id}: too close together")

        return errors

    def _convert_to_parametric(self, central_elements):
        """Convert central elements to parametric landscape elements."""
        parametric_elements = []

        for elem in central_elements:
            if elem.element_type in ["tree", "plant"]:
                params = LandscapeParams(**elem.params)
                if elem.element_type == "tree":
                    parametric_elem = ParametricTree(elem.id, params)
                else:
                    parametric_elem = ParametricPlant(elem.id, params)

                parametric_elements.append(parametric_elem)

        return parametric_elements

    def create_tree(self, position: List[float], species: str, size: List[float]) -> ParametricTree:
        """Create a new tree element."""
        element_id = self.create_element_id("tree")
        params = LandscapeParams(
            position=position,
            size=size,
            species=species
        )
        return ParametricTree(element_id, params)

    def create_plant(self, position: List[float], species: str, size: List[float]) -> ParametricPlant:
        """Create a new plant element."""
        element_id = self.create_element_id("plant")
        params = LandscapeParams(
            position=position,
            size=size,
            species=species
        )
        return ParametricPlant(element_id, params)

    def get_landscape_quantities(self) -> Dict[str, Any]:
        """Get landscape-specific quantities."""
        quantities = self.compute_quantities()

        # Add landscape-specific metrics
        trees = self.get_elements_by_type("tree")
        plants = self.get_elements_by_type("plant")

        quantities["landscape_metrics"] = {
            "tree_count": len(trees),
            "plant_count": len(plants),
            "total_green_area": sum(
                elem.geometry.area for elem in self.parametric_elements
                if hasattr(elem, 'geometry') and elem.geometry
            ),
            "species_diversity": len(set(
                elem.params.species for elem in self.parametric_elements
                if hasattr(elem.params, 'species')
            ))
        }

        return quantities
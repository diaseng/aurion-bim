"""
Aurion BIM Netuno Discipline - MEP (Mechanical, Electrical, Plumbing)

Handles MEP systems: pipes, ducts, cables, equipment, etc.
"""

from typing import List, Dict, Any, Optional
from apps.disciplines.base_discipline import DisciplineEngine
from apps.kernel.parametric_elements import ElementBase, ElementParams


class MEPParams(ElementParams):
    """Parameters for MEP elements."""
    start: List[float] = []
    end: List[float] = []
    diameter: float = 0.0
    system_type: str = ""  # "water", "sewage", "electrical", "hvac"
    material: str = ""
    flow_rate: float = 0.0  # m³/h for fluids, A for electrical
    pressure: float = 0.0   # bar for fluids, V for electrical


class ParametricPipe(ElementBase):
    """Parametric pipe element."""

    def __init__(self, element_id: str, params: MEPParams):
        super().__init__(element_id, "netuno", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcPipeSegment"

    def compute_geometry(self):
        """Compute pipe geometry."""
        from apps.kernel.parametric_elements import ElementGeometry
        start = self.params.start
        end = self.params.end
        diameter = self.params.diameter

        # Pipe as line with diameter
        length = ((end[0] - start[0])**2 + (end[1] - start[1])**2 + (end[2] - start[2])**2)**0.5

        # Simplified cylindrical volume
        volume = 3.14159 * (diameter/2)**2 * length

        # Bounding box
        radius = diameter / 2
        bounding_box = (
            (min(start[0], end[0]) - radius, min(start[1], end[1]) - radius, min(start[2], end[2]) - radius),
            (max(start[0], end[0]) + radius, max(start[1], end[1]) + radius, max(start[2], end[2]) + radius)
        )

        return ElementGeometry(
            bounding_box=bounding_box,
            area=3.14159 * diameter * length,  # Surface area
            volume=volume
        )


class ParametricDuct(ElementBase):
    """Parametric duct element."""

    def __init__(self, element_id: str, params: MEPParams):
        super().__init__(element_id, "netuno", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcDuctSegment"

    def compute_geometry(self):
        """Compute duct geometry."""
        from apps.kernel.parametric_elements import ElementGeometry
        start = self.params.start
        end = self.params.end

        # Assume rectangular duct for simplicity
        width = self.params.diameter  # Using diameter as width
        height = self.params.diameter * 0.6  # Height ratio

        length = ((end[0] - start[0])**2 + (end[1] - start[1])**2 + (end[2] - start[2])**2)**0.5

        # Volume
        volume = width * height * length

        # Surface area (all faces)
        surface_area = 2 * (width * length + height * length + width * height)

        # Bounding box
        bounding_box = (
            (min(start[0], end[0]) - width/2, min(start[1], end[1]) - height/2, min(start[2], end[2]) - width/2),
            (max(start[0], end[0]) + width/2, max(start[1], end[1]) + height/2, max(start[2], end[2]) + width/2)
        )

        return ElementGeometry(
            bounding_box=bounding_box,
            area=surface_area,
            volume=volume
        )


class ParametricCable(ElementBase):
    """Parametric cable element."""

    def __init__(self, element_id: str, params: MEPParams):
        super().__init__(element_id, "netuno", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcCableSegment"

    def compute_geometry(self):
        """Compute cable geometry."""
        from apps.kernel.parametric_elements import ElementGeometry
        start = self.params.start
        end = self.params.end

        length = ((end[0] - start[0])**2 + (end[1] - start[1])**2 + (end[2] - start[2])**2)**0.5

        # Cables have negligible volume, focus on length
        volume = length * 0.0001  # Very small volume

        # Bounding box (very thin)
        radius = 0.01  # 1cm radius
        bounding_box = (
            (min(start[0], end[0]) - radius, min(start[1], end[1]) - radius, min(start[2], end[2]) - radius),
            (max(start[0], end[0]) + radius, max(start[1], end[1]) + radius, max(start[2], end[2]) + radius)
        )

        return ElementGeometry(
            bounding_box=bounding_box,
            area=3.14159 * 0.01 * length,  # Surface area
            volume=volume
        )


class NetunoEngine(DisciplineEngine):
    """MEP discipline engine."""

    def __init__(self):
        super().__init__("netuno")

    def get_discipline_prefix(self) -> str:
        return "N"

    def get_ifc_classes(self) -> List[str]:
        return ["IfcPipeSegment", "IfcDuctSegment", "IfcCableSegment", "IfcFlowTerminal"]

    def validate_elements(self, elements: List[ElementBase]) -> List[str]:
        """Validate MEP elements."""
        errors = []

        for elem in elements:
            if not hasattr(elem.params, 'start') or not elem.params.start:
                errors.append(f"Element {elem.id}: missing start point")

            if not hasattr(elem.params, 'end') or not elem.params.end:
                errors.append(f"Element {elem.id}: missing end point")

            if hasattr(elem.params, 'diameter') and elem.params.diameter <= 0:
                errors.append(f"Element {elem.id}: invalid diameter")

            if hasattr(elem.params, 'system_type') and not elem.params.system_type:
                errors.append(f"Element {elem.id}: missing system type")

            # Check for system consistency
            system_flows = {
                "water": ("flow_rate", "pressure"),
                "sewage": ("flow_rate",),
                "electrical": ("flow_rate",),  # current
                "hvac": ("flow_rate",)
            }

            if hasattr(elem.params, 'system_type') and elem.params.system_type in system_flows:
                required = system_flows[elem.params.system_type]
                for req in required:
                    if hasattr(elem.params, req) and getattr(elem.params, req) <= 0:
                        errors.append(f"Element {elem.id}: missing {req} for {elem.params.system_type} system")

        return errors

    def _convert_to_parametric(self, central_elements):
        """Convert central elements to parametric MEP elements."""
        parametric_elements = []

        for elem in central_elements:
            if elem.element_type in ["pipe", "duct", "cable"]:
                params = MEPParams(**elem.params)
                if elem.element_type == "pipe":
                    parametric_elem = ParametricPipe(elem.id, params)
                elif elem.element_type == "duct":
                    parametric_elem = ParametricDuct(elem.id, params)
                else:  # cable
                    parametric_elem = ParametricCable(elem.id, params)

                parametric_elements.append(parametric_elem)

        return parametric_elements

    def create_pipe(self, start: List[float], end: List[float], diameter: float,
                   system_type: str, material: str = "steel") -> ParametricPipe:
        """Create a new pipe element."""
        element_id = self.create_element_id("pipe")
        params = MEPParams(
            start=start,
            end=end,
            diameter=diameter,
            system_type=system_type,
            material=material
        )
        return ParametricPipe(element_id, params)

    def create_duct(self, start: List[float], end: List[float], diameter: float,
                   system_type: str = "hvac") -> ParametricDuct:
        """Create a new duct element."""
        element_id = self.create_element_id("duct")
        params = MEPParams(
            start=start,
            end=end,
            diameter=diameter,
            system_type=system_type
        )
        return ParametricDuct(element_id, params)

    def create_cable(self, start: List[float], end: List[float], diameter: float,
                    system_type: str = "electrical") -> ParametricCable:
        """Create a new cable element."""
        element_id = self.create_element_id("cable")
        params = MEPParams(
            start=start,
            end=end,
            diameter=diameter,
            system_type=system_type
        )
        return ParametricCable(element_id, params)

    def get_mep_quantities(self) -> Dict[str, Any]:
        """Get MEP-specific quantities."""
        quantities = self.compute_quantities()

        # Add MEP-specific metrics
        pipes = self.get_elements_by_type("pipe")
        ducts = self.get_elements_by_type("duct")
        cables = self.get_elements_by_type("cable")

        total_pipe_length = sum(
            ((elem.params.end[0] - elem.params.start[0])**2 +
             (elem.params.end[1] - elem.params.start[1])**2 +
             (elem.params.end[2] - elem.params.start[2])**2)**0.5
            for elem in pipes
        )

        total_duct_length = sum(
            ((elem.params.end[0] - elem.params.start[0])**2 +
             (elem.params.end[1] - elem.params.start[1])**2 +
             (elem.params.end[2] - elem.params.start[2])**2)**0.5
            for elem in ducts
        )

        total_cable_length = sum(
            ((elem.params.end[0] - elem.params.start[0])**2 +
             (elem.params.end[1] - elem.params.start[1])**2 +
             (elem.params.end[2] - elem.params.start[2])**2)**0.5
            for elem in cables
        )

        quantities["mep_metrics"] = {
            "pipe_count": len(pipes),
            "duct_count": len(ducts),
            "cable_count": len(cables),
            "total_pipe_length": round(total_pipe_length, 2),
            "total_duct_length": round(total_duct_length, 2),
            "total_cable_length": round(total_cable_length, 2),
            "system_types": list(set(
                elem.params.system_type for elem in self.parametric_elements
                if hasattr(elem.params, 'system_type')
            ))
        }

        return quantities
"""
Atlas Discipline Engine - Additional Systems
==========================================

Handles parametric additional systems including:
- Elevators and lifts
- Stairs and ramps
- Escalators
- Special systems (conveyors, cranes)
- Accessibility features
- Vertical transportation

Provides system integration and automatic quantity calculations.
"""

from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, validator
from abc import ABC, abstractmethod
import math
from pathlib import Path

# Import kernel components
from apps.kernel.parametric_elements import ElementBase
from apps.kernel.geometry import Point, Vector, Line
from apps.kernel.quantities import QuantityEngine
from apps.disciplines.base_discipline import DisciplineEngine, DisciplineElement


class SystemMaterial(BaseModel):
    """System material properties"""
    name: str
    type: str  # metal, glass, concrete, composite
    finish: str
    durability: str  # years
    maintenance: str  # frequency


class VerticalTransport(BaseModel):
    """Vertical transportation specifications"""
    type: str  # elevator, escalator, ramp, stair
    capacity: int  # persons
    speed: float  # m/s
    power: float  # kW
    accessibility: bool = True


class ParametricElevator(ParametricElement):
    """Parametric elevator system"""

    # Elevator parameters
    shaft_width: float = Field(..., gt=0, description="Elevator shaft width")
    shaft_depth: float = Field(..., gt=0, description="Elevator shaft depth")
    floors: int = Field(..., gt=0, description="Number of floors served")
    floor_height: float = Field(..., gt=0, description="Height per floor")
    transport: VerticalTransport

    # Materials
    shaft_material: SystemMaterial
    door_material: SystemMaterial

    def compute_geometry(self) -> ElementGeometry:
        """Compute elevator shaft geometry"""
        base_point = self.position
        height = self.floors * self.floor_height

        corners = [
            base_point,
            Point(base_point.x + self.shaft_width, base_point.y, base_point.z),
            Point(base_point.x + self.shaft_width, base_point.y + self.shaft_depth, base_point.z),
            Point(base_point.x, base_point.y + self.shaft_depth, base_point.z),
            Point(base_point.x, base_point.y, base_point.z + height),
            Point(base_point.x + self.shaft_width, base_point.y, base_point.z + height),
            Point(base_point.x + self.shaft_width, base_point.y + self.shaft_depth, base_point.z + height),
            Point(base_point.x, base_point.y + self.shaft_depth, base_point.z + height)
        ]

        faces = [
            [corners[0], corners[1], corners[2], corners[3]],  # bottom
            [corners[4], corners[5], corners[6], corners[7]],  # top
            [corners[0], corners[1], corners[5], corners[4]],  # front
            [corners[1], corners[2], corners[6], corners[5]],  # right
            [corners[2], corners[3], corners[7], corners[6]],  # back
            [corners[3], corners[0], corners[4], corners[7]]   # left
        ]

        volume = self.shaft_width * self.shaft_depth * height
        surface_area = 2 * (self.shaft_width * self.shaft_depth + self.shaft_width * height + self.shaft_depth * height)

        return ElementGeometry(
            vertices=corners,
            faces=faces,
            volume=volume,
            surface_area=surface_area,
            bounding_box=self._calculate_bounding_box(corners)
        )

    def validate_system(self) -> List[str]:
        """Validate elevator system requirements"""
        issues = []

        # Check accessibility requirements
        if not self.transport.accessibility:
            issues.append("Elevator must meet accessibility standards")

        # Check capacity vs building size
        if self.transport.capacity < 8:
            issues.append("Minimum elevator capacity is 8 persons for accessibility")

        # Check speed limits
        if self.transport.speed > 2.5:
            issues.append("Elevator speed exceeds safety limit of 2.5 m/s")

        return issues


class ParametricStair(ParametricElement):
    """Parametric stair system"""

    # Stair parameters
    total_rise: float = Field(..., gt=0, description="Total height to climb")
    total_run: float = Field(..., gt=0, description="Total horizontal distance")
    tread_depth: float = Field(..., gt=0, description="Tread depth (run per step)")
    riser_height: float = Field(..., gt=0, description="Riser height (rise per step)")
    width: float = Field(..., gt=0, description="Stair width")
    landings: int = Field(..., ge=0, description="Number of intermediate landings")

    # Materials
    tread_material: SystemMaterial
    riser_material: SystemMaterial
    stringer_material: SystemMaterial

    @validator('riser_height')
    def validate_riser_height(cls, v):
        if v > 0.18:  # Maximum riser height for safety
            raise ValueError("Riser height exceeds safety limit of 180mm")
        if v < 0.10:  # Minimum riser height
            raise ValueError("Riser height below minimum of 100mm")
        return v

    @validator('tread_depth')
    def validate_tread_depth(cls, v):
        if v < 0.25:  # Minimum tread depth
            raise ValueError("Tread depth below minimum of 250mm")
        return v

    def compute_geometry(self) -> ElementGeometry:
        """Compute stair geometry"""
        base_point = self.position

        # Calculate number of steps
        num_steps = int(self.total_rise / self.riser_height)
        actual_rise = self.total_rise / num_steps
        actual_run = self.total_run / num_steps

        # Create step geometries
        vertices = []
        faces = []

        current_z = base_point.z
        current_x = base_point.x

        for step in range(num_steps + 1):
            # Create tread
            tread_corners = [
                Point(current_x, base_point.y, current_z),
                Point(current_x + actual_run, base_point.y, current_z),
                Point(current_x + actual_run, base_point.y + self.width, current_z),
                Point(current_x, base_point.y + self.width, current_z)
            ]
            vertices.extend(tread_corners)

            # Create riser (except for top step)
            if step < num_steps:
                riser_corners = [
                    Point(current_x, base_point.y, current_z),
                    Point(current_x + actual_run, base_point.y, current_z),
                    Point(current_x + actual_run, base_point.y, current_z + actual_rise),
                    Point(current_x, base_point.y, current_z + actual_rise)
                ]
                vertices.extend(riser_corners)

            current_z += actual_rise
            current_x += actual_run

        # Simplified: create basic bounding geometry
        corners = [
            base_point,
            Point(base_point.x + self.total_run, base_point.y, base_point.z),
            Point(base_point.x + self.total_run, base_point.y + self.width, base_point.z),
            Point(base_point.x, base_point.y + self.width, base_point.z),
            Point(base_point.x, base_point.y, base_point.z + self.total_rise),
            Point(base_point.x + self.total_run, base_point.y, base_point.z + self.total_rise),
            Point(base_point.x + self.total_run, base_point.y + self.width, base_point.z + self.total_rise),
            Point(base_point.x, base_point.y + self.width, base_point.z + self.total_rise)
        ]

        faces = [
            [corners[0], corners[1], corners[2], corners[3]],  # bottom
            [corners[4], corners[5], corners[6], corners[7]],  # top
            [corners[0], corners[1], corners[5], corners[4]],  # front
            [corners[1], corners[2], corners[6], corners[5]],  # right
            [corners[2], corners[3], corners[7], corners[6]],  # back
            [corners[3], corners[0], corners[4], corners[7]]   # left
        ]

        volume = self.total_run * self.width * self.total_rise
        surface_area = 2 * (self.total_run * self.width + self.total_run * self.total_rise + self.width * self.total_rise)

        return ElementGeometry(
            vertices=corners,
            faces=faces,
            volume=volume,
            surface_area=surface_area,
            bounding_box=self._calculate_bounding_box(corners)
        )

    def validate_system(self) -> List[str]:
        """Validate stair system requirements"""
        issues = []

        # Check slope safety
        slope = self.total_rise / self.total_run
        if slope > 0.6:  # Maximum slope for stairs
            issues.append(f"Stair slope too steep: {slope:.2f} > 0.6")

        # Check riser/tread relationship
        if self.riser_height + self.tread_depth < 0.43:
            issues.append("Riser + tread sum below minimum of 430mm")

        # Check accessibility
        if self.tread_depth < 0.28:  # Accessible tread depth
            issues.append("Tread depth below accessibility requirement of 280mm")

        return issues


class ParametricRamp(ParametricElement):
    """Parametric ramp system"""

    # Ramp parameters
    length: float = Field(..., gt=0, description="Ramp length")
    width: float = Field(..., gt=0, description="Ramp width")
    height: float = Field(..., gt=0, description="Ramp height")
    slope: Optional[float] = Field(None, description="Ramp slope (auto-calculated if not provided)")

    # Materials
    surface_material: SystemMaterial
    edge_material: SystemMaterial

    @validator('slope', always=True)
    def validate_slope(cls, v, values):
        if v is None:
            # Auto-calculate slope
            length = values.get('length', 1)
            height = values.get('height', 0)
            if length > 0:
                v = height / length
        if v > 0.083:  # 1:12 slope maximum for accessibility
            raise ValueError("Ramp slope exceeds accessibility limit of 1:12 (8.3%)")
        return v

    def compute_geometry(self) -> ElementGeometry:
        """Compute ramp geometry"""
        base_point = self.position

        corners = [
            base_point,
            Point(base_point.x + self.length, base_point.y, base_point.z),
            Point(base_point.x + self.length, base_point.y + self.width, base_point.z),
            Point(base_point.x, base_point.y + self.width, base_point.z),
            Point(base_point.x, base_point.y, base_point.z + self.height),
            Point(base_point.x + self.length, base_point.y, base_point.z + self.height),
            Point(base_point.x + self.length, base_point.y + self.width, base_point.z + self.height),
            Point(base_point.x, base_point.y + self.width, base_point.z + self.height)
        ]

        faces = [
            [corners[0], corners[1], corners[2], corners[3]],  # bottom
            [corners[4], corners[5], corners[6], corners[7]],  # top
            [corners[0], corners[1], corners[5], corners[4]],  # front
            [corners[1], corners[2], corners[6], corners[5]],  # right
            [corners[2], corners[3], corners[7], corners[6]],  # back
            [corners[3], corners[0], corners[4], corners[7]]   # left
        ]

        volume = self.length * self.width * self.height / 2  # Approximate triangular prism
        surface_area = self.length * self.width + 2 * self.length * math.sqrt(self.height**2 + (self.width/2)**2) + 2 * self.width * math.sqrt(self.height**2 + (self.length/2)**2)

        return ElementGeometry(
            vertices=corners,
            faces=faces,
            volume=volume,
            surface_area=surface_area,
            bounding_box=self._calculate_bounding_box(corners)
        )

    def validate_system(self) -> List[str]:
        """Validate ramp system requirements"""
        issues = []

        # Check slope accessibility
        if self.slope > 0.083:  # 8.3% maximum
            issues.append(f"Ramp slope exceeds accessibility limit: {self.slope:.3f} > 0.083")

        # Check length for slope
        min_length = self.height / 0.083  # Minimum length for accessibility
        if self.length < min_length:
            issues.append(f"Ramp length too short for accessibility: {self.length:.2f} m < {min_length:.2f} m")

        # Check width accessibility
        if self.width < 1.2:  # Minimum width for accessibility
            issues.append("Ramp width below accessibility requirement of 1.2m")

        return issues


class ParametricEscalator(ParametricElement):
    """Parametric escalator system"""

    # Escalator parameters
    rise_height: float = Field(..., gt=0, description="Total rise height")
    incline_length: float = Field(..., gt=0, description="Incline length")
    step_width: float = Field(..., gt=0, description="Step width")
    transport: VerticalTransport

    # Materials
    truss_material: SystemMaterial
    step_material: SystemMaterial

    def compute_geometry(self) -> ElementGeometry:
        """Compute escalator geometry"""
        base_point = self.position

        # Create simplified escalator geometry
        corners = [
            base_point,
            Point(base_point.x + self.incline_length, base_point.y, base_point.z),
            Point(base_point.x + self.incline_length, base_point.y + self.step_width, base_point.z),
            Point(base_point.x, base_point.y + self.step_width, base_point.z),
            Point(base_point.x, base_point.y, base_point.z + self.rise_height),
            Point(base_point.x + self.incline_length, base_point.y, base_point.z + self.rise_height),
            Point(base_point.x + self.incline_length, base_point.y + self.step_width, base_point.z + self.rise_height),
            Point(base_point.x, base_point.y + self.step_width, base_point.z + self.rise_height)
        ]

        faces = [
            [corners[0], corners[1], corners[2], corners[3]],  # bottom
            [corners[4], corners[5], corners[6], corners[7]],  # top
            [corners[0], corners[1], corners[5], corners[4]],  # front
            [corners[1], corners[2], corners[6], corners[5]],  # right
            [corners[2], corners[3], corners[7], corners[6]],  # back
            [corners[3], corners[0], corners[4], corners[7]]   # left
        ]

        volume = self.incline_length * self.step_width * self.rise_height / 2
        surface_area = 2 * (self.incline_length * self.step_width + self.incline_length * math.sqrt(self.rise_height**2 + self.step_width**2) + self.step_width * self.rise_height)

        return ElementGeometry(
            vertices=corners,
            faces=faces,
            volume=volume,
            surface_area=surface_area,
            bounding_box=self._calculate_bounding_box(corners)
        )

    def validate_system(self) -> List[str]:
        """Validate escalator system requirements"""
        issues = []

        # Check angle safety
        angle = math.degrees(math.atan(self.rise_height / self.incline_length))
        if angle > 35:  # Maximum escalator angle
            issues.append(f"Escalator angle too steep: {angle:.1f}° > 35°")

        # Check capacity
        if self.transport.capacity < 4000:  # Persons per hour
            issues.append("Escalator capacity below minimum of 4000 persons/hour")

        return issues


class AtlasEngine(DisciplineEngine):
    """Atlas Additional Systems Discipline Engine"""

    def __init__(self, project_id: str):
        super().__init__(project_id, "atlas", "Additional Systems")
        self.quantity_engine = QuantityEngine()

        # Initialize system materials database
        self.materials = self._load_materials()

    def _load_materials(self) -> Dict[str, SystemMaterial]:
        """Load system materials database"""
        return {
            "Steel_Stainless": SystemMaterial(
                name="Stainless Steel",
                type="metal",
                finish="polished",
                durability="50",
                maintenance="annual"
            ),
            "Glass_Tempered": SystemMaterial(
                name="Tempered Glass",
                type="glass",
                finish="clear",
                durability="20",
                maintenance="biennial"
            ),
            "Concrete_Polished": SystemMaterial(
                name="Polished Concrete",
                type="concrete",
                finish="polished",
                durability="30",
                maintenance="annual"
            ),
            "Aluminum_Anodized": SystemMaterial(
                name="Anodized Aluminum",
                type="metal",
                finish="anodized",
                durability="25",
                maintenance="biennial"
            )
        }

    def create_parametric_element(self, element_type: str, parameters: Dict[str, Any]) -> Optional[ParametricElement]:
        """Create parametric system element"""
        try:
            if element_type == "elevator":
                return ParametricElevator(
                    id=f"elevator_{len(self.elements) + 1}",
                    name=parameters.get("name", f"Elevator {len(self.elements) + 1}"),
                    position=parameters["position"],
                    rotation=parameters.get("rotation", Vector(0, 0, 0)),
                    shaft_width=parameters["shaft_width"],
                    shaft_depth=parameters["shaft_depth"],
                    floors=parameters["floors"],
                    floor_height=parameters["floor_height"],
                    transport=VerticalTransport(**parameters["transport"]),
                    shaft_material=self.materials[parameters["shaft_material"]],
                    door_material=self.materials[parameters["door_material"]]
                )

            elif element_type == "stair":
                return ParametricStair(
                    id=f"stair_{len(self.elements) + 1}",
                    name=parameters.get("name", f"Stair {len(self.elements) + 1}"),
                    position=parameters["position"],
                    rotation=parameters.get("rotation", Vector(0, 0, 0)),
                    total_rise=parameters["total_rise"],
                    total_run=parameters["total_run"],
                    tread_depth=parameters["tread_depth"],
                    riser_height=parameters["riser_height"],
                    width=parameters["width"],
                    landings=parameters.get("landings", 0),
                    tread_material=self.materials[parameters["tread_material"]],
                    riser_material=self.materials[parameters["riser_material"]],
                    stringer_material=self.materials[parameters["stringer_material"]]
                )

            elif element_type == "ramp":
                return ParametricRamp(
                    id=f"ramp_{len(self.elements) + 1}",
                    name=parameters.get("name", f"Ramp {len(self.elements) + 1}"),
                    position=parameters["position"],
                    rotation=parameters.get("rotation", Vector(0, 0, 0)),
                    length=parameters["length"],
                    width=parameters["width"],
                    height=parameters["height"],
                    slope=parameters.get("slope"),
                    surface_material=self.materials[parameters["surface_material"]],
                    edge_material=self.materials[parameters["edge_material"]]
                )

            elif element_type == "escalator":
                return ParametricEscalator(
                    id=f"escalator_{len(self.elements) + 1}",
                    name=parameters.get("name", f"Escalator {len(self.elements) + 1}"),
                    position=parameters["position"],
                    rotation=parameters.get("rotation", Vector(0, 0, 0)),
                    rise_height=parameters["rise_height"],
                    incline_length=parameters["incline_length"],
                    step_width=parameters["step_width"],
                    transport=VerticalTransport(**parameters["transport"]),
                    truss_material=self.materials[parameters["truss_material"]],
                    step_material=self.materials[parameters["step_material"]]
                )

        except KeyError as e:
            self.logger.error(f"Missing required parameter: {e}")
        except Exception as e:
            self.logger.error(f"Error creating {element_type}: {e}")

        return None

    def validate_discipline_rules(self, element: ParametricElement) -> List[str]:
        """Validate additional systems rules"""
        issues = []

        if isinstance(element, ParametricElevator):
            issues.extend(element.validate_system())
        elif isinstance(element, ParametricStair):
            issues.extend(element.validate_system())
        elif isinstance(element, ParametricRamp):
            issues.extend(element.validate_system())
        elif isinstance(element, ParametricEscalator):
            issues.extend(element.validate_system())

        return issues

    def compute_quantities(self) -> Dict[str, Any]:
        """Compute system quantities"""
        quantities = {
            "elevators": {"count": 0, "volume": 0.0, "surface_area": 0.0},
            "stairs": {"count": 0, "volume": 0.0, "surface_area": 0.0},
            "ramps": {"count": 0, "volume": 0.0, "surface_area": 0.0},
            "escalators": {"count": 0, "volume": 0.0, "surface_area": 0.0}
        }

        for element in self.elements:
            geom = element.compute_geometry()

            if isinstance(element, ParametricElevator):
                quantities["elevators"]["count"] += 1
                quantities["elevators"]["volume"] += geom.volume
                quantities["elevators"]["surface_area"] += geom.surface_area
            elif isinstance(element, ParametricStair):
                quantities["stairs"]["count"] += 1
                quantities["stairs"]["volume"] += geom.volume
                quantities["stairs"]["surface_area"] += geom.surface_area
            elif isinstance(element, ParametricRamp):
                quantities["ramps"]["count"] += 1
                quantities["ramps"]["volume"] += geom.volume
                quantities["ramps"]["surface_area"] += geom.surface_area
            elif isinstance(element, ParametricEscalator):
                quantities["escalators"]["count"] += 1
                quantities["escalators"]["volume"] += geom.volume
                quantities["escalators"]["surface_area"] += geom.surface_area

        return quantities

    def perform_accessibility_analysis(self) -> Dict[str, Any]:
        """Perform accessibility analysis"""
        analysis_results = {
            "accessible_routes": 0,
            "accessibility_issues": [],
            "compliance_status": "pending"
        }

        issues = []
        accessible_count = 0

        for element in self.elements:
            if isinstance(element, (ParametricElevator, ParametricRamp)):
                accessible_count += 1
            elif isinstance(element, ParametricStair):
                # Check if stair has accessible alternative
                has_ramp_alternative = any(
                    isinstance(other, ParametricRamp) and
                    abs(other.position.z - element.position.z) < 0.1
                    for other in self.elements
                )
                if not has_ramp_alternative:
                    issues.append(f"Stair {element.id} lacks accessible alternative")

        analysis_results["accessible_routes"] = accessible_count
        analysis_results["accessibility_issues"] = issues
        analysis_results["compliance_status"] = "compliant" if len(issues) == 0 else "non-compliant"

        return analysis_results

    def export_ifc_systems(self, filepath: str) -> bool:
        """Export system elements to IFC format"""
        try:
            # This would implement IFC export for system elements
            # For now, just log the operation
            self.logger.info(f"Exporting {len(self.elements)} system elements to IFC: {filepath}")
            return True
        except Exception as e:
            self.logger.error(f"IFC export failed: {e}")
            return False
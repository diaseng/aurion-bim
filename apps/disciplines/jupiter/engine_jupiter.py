"""
Jupiter Discipline Engine - Structural Engineering
===============================================

Handles parametric structural elements including:
- Columns (parametric)
- Beams (parametric)
- Slabs (parametric)
- Foundations (parametric)
- Load-bearing walls
- Structural connections

Provides structural analysis integration and automatic quantity calculations.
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


class StructuralMaterial(BaseModel):
    """Structural material properties"""
    name: str
    type: str  # concrete, steel, wood, masonry
    grade: str
    density: float  # kg/m³
    compressive_strength: float  # MPa
    tensile_strength: float  # MPa
    modulus_elasticity: float  # MPa
    thermal_expansion: float  # 1/K


class StructuralLoad(BaseModel):
    """Structural load definition"""
    type: str  # dead, live, wind, seismic, snow
    magnitude: float  # kN or kN/m²
    direction: Vector
    location: Optional[Point] = None


class ParametricColumn(ParametricElement):
    """Parametric structural column"""

    # Structural parameters
    height: float = Field(..., gt=0, description="Column height in meters")
    cross_section: str = Field(..., description="Cross section type: rectangular, circular, I-beam")
    width: Optional[float] = Field(None, gt=0, description="Width for rectangular sections")
    depth: Optional[float] = Field(None, gt=0, description="Depth for rectangular sections")
    diameter: Optional[float] = Field(None, gt=0, description="Diameter for circular sections")
    material: StructuralMaterial

    # Loading
    loads: List[StructuralLoad] = Field(default_factory=list)

    @validator('width', 'depth', always=True)
    def validate_rectangular_section(cls, v, values):
        if values.get('cross_section') == 'rectangular':
            if v is None:
                raise ValueError("Width and depth required for rectangular sections")
        return v

    @validator('diameter', always=True)
    def validate_circular_section(cls, v, values):
        if values.get('cross_section') == 'circular':
            if v is None:
                raise ValueError("Diameter required for circular sections")
        return v

    def compute_geometry(self) -> ElementGeometry:
        """Compute column geometry based on parameters"""
        base_point = self.position

        if self.cross_section == 'rectangular':
            # Create rectangular column geometry
            width = self.width
            depth = self.depth
            height = self.height

            # Define corners of column
            corners = [
                base_point,
                Point(base_point.x + width, base_point.y, base_point.z),
                Point(base_point.x + width, base_point.y + depth, base_point.z),
                Point(base_point.x, base_point.y + depth, base_point.z),
                Point(base_point.x, base_point.y, base_point.z + height),
                Point(base_point.x + width, base_point.y, base_point.z + height),
                Point(base_point.x + width, base_point.y + depth, base_point.z + height),
                Point(base_point.x, base_point.y + depth, base_point.z + height)
            ]

            # Create faces
            faces = [
                [corners[0], corners[1], corners[2], corners[3]],  # bottom
                [corners[4], corners[5], corners[6], corners[7]],  # top
                [corners[0], corners[1], corners[5], corners[4]],  # front
                [corners[1], corners[2], corners[6], corners[5]],  # right
                [corners[2], corners[3], corners[7], corners[6]],  # back
                [corners[3], corners[0], corners[4], corners[7]]   # left
            ]

        elif self.cross_section == 'circular':
            # Create cylindrical column geometry (simplified as prism)
            diameter = self.diameter
            radius = diameter / 2
            height = self.height

            # Approximate cylinder with 16-sided prism
            corners = []
            for i in range(16):
                angle = 2 * math.pi * i / 16
                x = base_point.x + radius * math.cos(angle)
                y = base_point.y + radius * math.sin(angle)
                corners.append(Point(x, y, base_point.z))
                corners.append(Point(x, y, base_point.z + height))

            faces = []
            # Side faces
            for i in range(16):
                next_i = (i + 1) % 16
                faces.append([
                    corners[i * 2],
                    corners[next_i * 2],
                    corners[next_i * 2 + 1],
                    corners[i * 2 + 1]
                ])

            # Top and bottom faces (approximated)
            top_center = Point(base_point.x, base_point.y, base_point.z + height)
            bottom_center = Point(base_point.x, base_point.y, base_point.z)
            faces.append([corners[i] for i in range(0, 32, 2)])  # bottom
            faces.append([corners[i] for i in range(1, 33, 2)])  # top

        else:
            raise ValueError(f"Unsupported cross section: {self.cross_section}")

        # Calculate volume and surface area
        volume = self._calculate_volume()
        surface_area = self._calculate_surface_area()

        return ElementGeometry(
            vertices=corners,
            faces=faces,
            volume=volume,
            surface_area=surface_area,
            bounding_box=self._calculate_bounding_box(corners)
        )

    def _calculate_volume(self) -> float:
        """Calculate column volume"""
        if self.cross_section == 'rectangular':
            return self.width * self.depth * self.height
        elif self.cross_section == 'circular':
            return math.pi * (self.diameter / 2) ** 2 * self.height
        return 0.0

    def _calculate_surface_area(self) -> float:
        """Calculate column surface area"""
        if self.cross_section == 'rectangular':
            return 2 * (self.width * self.depth + self.width * self.height + self.depth * self.height)
        elif self.cross_section == 'circular':
            radius = self.diameter / 2
            lateral_area = 2 * math.pi * radius * self.height
            base_area = 2 * math.pi * radius ** 2
            return lateral_area + base_area
        return 0.0

    def validate_structural(self) -> List[str]:
        """Validate structural integrity"""
        issues = []

        # Check material strength vs loads
        total_load = sum(load.magnitude for load in self.loads)
        max_compressive_strength = self.material.compressive_strength * self._calculate_cross_section_area()

        if total_load > max_compressive_strength:
            issues.append(f"Column overload: {total_load:.1f} kN > {max_compressive_strength:.1f} kN capacity")

        # Check slenderness ratio
        slenderness = self.height / min(self._calculate_min_dimension(), self._calculate_radius_of_gyration())
        if slenderness > 120:  # Typical limit for RC columns
            issues.append(f"High slenderness ratio: {slenderness:.1f} > 120")

        return issues

    def _calculate_cross_section_area(self) -> float:
        """Calculate cross section area"""
        if self.cross_section == 'rectangular':
            return self.width * self.depth
        elif self.cross_section == 'circular':
            return math.pi * (self.diameter / 2) ** 2
        return 0.0

    def _calculate_min_dimension(self) -> float:
        """Calculate minimum dimension for slenderness"""
        if self.cross_section == 'rectangular':
            return min(self.width, self.depth)
        elif self.cross_section == 'circular':
            return self.diameter
        return 1.0

    def _calculate_radius_of_gyration(self) -> float:
        """Calculate radius of gyration"""
        area = self._calculate_cross_section_area()
        if self.cross_section == 'rectangular':
            # For rectangular section, I = width * depth³ / 12
            I = self.width * self.depth ** 3 / 12
        elif self.cross_section == 'circular':
            # For circular section, I = π * r⁴ / 4
            r = self.diameter / 2
            I = math.pi * r ** 4 / 4
        else:
            I = area * 0.01  # Approximation

        return math.sqrt(I / area)


class ParametricBeam(ParametricElement):
    """Parametric structural beam"""

    # Structural parameters
    length: float = Field(..., gt=0, description="Beam length in meters")
    cross_section: str = Field(..., description="Cross section type: rectangular, I-beam, T-beam")
    width: float = Field(..., gt=0, description="Beam width")
    height: float = Field(..., gt=0, description="Beam height")
    material: StructuralMaterial

    # Loading
    loads: List[StructuralLoad] = Field(default_factory=list)

    def compute_geometry(self) -> ElementGeometry:
        """Compute beam geometry"""
        start_point = self.position
        direction = Vector(1, 0, 0)  # Assume along X-axis, can be rotated
        end_point = Point(
            start_point.x + self.length,
            start_point.y,
            start_point.z
        )

        # Create rectangular beam geometry
        half_width = self.width / 2
        half_height = self.height / 2

        corners = [
            Point(start_point.x, start_point.y - half_width, start_point.z - half_height),
            Point(start_point.x, start_point.y + half_width, start_point.z - half_height),
            Point(start_point.x, start_point.y + half_width, start_point.z + half_height),
            Point(start_point.x, start_point.y - half_width, start_point.z + half_height),
            Point(end_point.x, end_point.y - half_width, end_point.z - half_height),
            Point(end_point.x, end_point.y + half_width, end_point.z - half_height),
            Point(end_point.x, end_point.y + half_width, end_point.z + half_height),
            Point(end_point.x, end_point.y - half_width, end_point.z + half_height)
        ]

        faces = [
            [corners[0], corners[1], corners[2], corners[3]],  # start face
            [corners[4], corners[5], corners[6], corners[7]],  # end face
            [corners[0], corners[1], corners[5], corners[4]],  # bottom
            [corners[1], corners[2], corners[6], corners[5]],  # right
            [corners[2], corners[3], corners[7], corners[6]],  # top
            [corners[3], corners[0], corners[4], corners[7]]   # left
        ]

        volume = self.width * self.height * self.length
        surface_area = 2 * (self.width * self.length + self.height * self.length + self.width * self.height)

        return ElementGeometry(
            vertices=corners,
            faces=faces,
            volume=volume,
            surface_area=surface_area,
            bounding_box=self._calculate_bounding_box(corners)
        )

    def validate_structural(self) -> List[str]:
        """Validate beam structural integrity"""
        issues = []

        # Check deflection limits
        max_deflection = self.length / 360  # Typical limit for beams
        # Simplified deflection calculation (would need full analysis)
        estimated_deflection = sum(load.magnitude for load in self.loads) * self.length ** 3 / (48 * self.material.modulus_elasticity * self._calculate_moment_of_inertia())

        if estimated_deflection > max_deflection:
            issues.append(f"Excessive deflection: {estimated_deflection:.3f} m > {max_deflection:.3f} m limit")

        return issues

    def _calculate_moment_of_inertia(self) -> float:
        """Calculate moment of inertia for rectangular section"""
        return self.width * self.height ** 3 / 12


class ParametricSlab(ParametricElement):
    """Parametric structural slab"""

    # Structural parameters
    length: float = Field(..., gt=0, description="Slab length")
    width: float = Field(..., gt=0, description="Slab width")
    thickness: float = Field(..., gt=0, description="Slab thickness")
    material: StructuralMaterial

    # Loading
    loads: List[StructuralLoad] = Field(default_factory=list)

    def compute_geometry(self) -> ElementGeometry:
        """Compute slab geometry"""
        base_point = self.position

        corners = [
            base_point,
            Point(base_point.x + self.length, base_point.y, base_point.z),
            Point(base_point.x + self.length, base_point.y + self.width, base_point.z),
            Point(base_point.x, base_point.y + self.width, base_point.z),
            Point(base_point.x, base_point.y, base_point.z + self.thickness),
            Point(base_point.x + self.length, base_point.y, base_point.z + self.thickness),
            Point(base_point.x + self.length, base_point.y + self.width, base_point.z + self.thickness),
            Point(base_point.x, base_point.y + self.width, base_point.z + self.thickness)
        ]

        faces = [
            [corners[0], corners[1], corners[2], corners[3]],  # bottom
            [corners[4], corners[5], corners[6], corners[7]],  # top
            [corners[0], corners[1], corners[5], corners[4]],  # front
            [corners[1], corners[2], corners[6], corners[5]],  # right
            [corners[2], corners[3], corners[7], corners[6]],  # back
            [corners[3], corners[0], corners[4], corners[7]]   # left
        ]

        volume = self.length * self.width * self.thickness
        surface_area = 2 * (self.length * self.width + self.length * self.thickness + self.width * self.thickness)

        return ElementGeometry(
            vertices=corners,
            faces=faces,
            volume=volume,
            surface_area=surface_area,
            bounding_box=self._calculate_bounding_box(corners)
        )

    def validate_structural(self) -> List[str]:
        """Validate slab structural integrity"""
        issues = []

        # Check punching shear at columns (simplified)
        load_per_area = sum(load.magnitude for load in self.loads) / (self.length * self.width)
        max_load = self.material.compressive_strength * self.thickness

        if load_per_area > max_load:
            issues.append(f"Slab overload: {load_per_area:.1f} kN/m² > {max_load:.1f} kN/m² capacity")

        return issues


class ParametricFoundation(ParametricElement):
    """Parametric foundation element"""

    # Foundation parameters
    type: str = Field(..., description="Foundation type: isolated, strip, raft, pile")
    length: float = Field(..., gt=0, description="Foundation length")
    width: float = Field(..., gt=0, description="Foundation width")
    depth: float = Field(..., gt=0, description="Foundation depth below ground")
    material: StructuralMaterial

    # Geotechnical
    soil_bearing_capacity: float = Field(..., gt=0, description="Soil bearing capacity in kN/m²")

    def compute_geometry(self) -> ElementGeometry:
        """Compute foundation geometry"""
        base_point = self.position

        corners = [
            Point(base_point.x, base_point.y, base_point.z - self.depth),
            Point(base_point.x + self.length, base_point.y, base_point.z - self.depth),
            Point(base_point.x + self.length, base_point.y + self.width, base_point.z - self.depth),
            Point(base_point.x, base_point.y + self.width, base_point.z - self.depth),
            Point(base_point.x, base_point.y, base_point.z),
            Point(base_point.x + self.length, base_point.y, base_point.z),
            Point(base_point.x + self.length, base_point.y + self.width, base_point.z),
            Point(base_point.x, base_point.y + self.width, base_point.z)
        ]

        faces = [
            [corners[0], corners[1], corners[2], corners[3]],  # bottom
            [corners[4], corners[5], corners[6], corners[7]],  # top
            [corners[0], corners[1], corners[5], corners[4]],  # front
            [corners[1], corners[2], corners[6], corners[5]],  # right
            [corners[2], corners[3], corners[7], corners[6]],  # back
            [corners[3], corners[0], corners[4], corners[7]]   # left
        ]

        volume = self.length * self.width * self.depth
        surface_area = 2 * (self.length * self.width + self.length * self.depth + self.width * self.depth)

        return ElementGeometry(
            vertices=corners,
            faces=faces,
            volume=volume,
            surface_area=surface_area,
            bounding_box=self._calculate_bounding_box(corners)
        )

    def validate_structural(self) -> List[str]:
        """Validate foundation structural integrity"""
        issues = []

        # Check soil bearing capacity
        foundation_area = self.length * self.width
        required_capacity = sum(
            load.magnitude for load in getattr(self, 'loads', [])
        ) / foundation_area

        if required_capacity > self.soil_bearing_capacity:
            issues.append(f"Soil bearing capacity exceeded: {required_capacity:.1f} kN/m² > {self.soil_bearing_capacity:.1f} kN/m²")

        return issues


class JupiterEngine(DisciplineEngine):
    """Jupiter Structural Engineering Discipline Engine"""

    def __init__(self, project_id: str):
        super().__init__(project_id, "jupiter", "Structural Engineering")
        self.quantity_engine = QuantityEngine()

        # Initialize structural materials database
        self.materials = self._load_materials()

    def _load_materials(self) -> Dict[str, StructuralMaterial]:
        """Load structural materials database"""
        return {
            "C25": StructuralMaterial(
                name="Concrete C25",
                type="concrete",
                grade="C25",
                density=2400,
                compressive_strength=25,
                tensile_strength=2.5,
                modulus_elasticity=30000,
                thermal_expansion=1e-5
            ),
            "C30": StructuralMaterial(
                name="Concrete C30",
                type="concrete",
                grade="C30",
                density=2400,
                compressive_strength=30,
                tensile_strength=3.0,
                modulus_elasticity=32000,
                thermal_expansion=1e-5
            ),
            "Steel_S235": StructuralMaterial(
                name="Steel S235",
                type="steel",
                grade="S235",
                density=7850,
                compressive_strength=235,
                tensile_strength=235,
                modulus_elasticity=210000,
                thermal_expansion=1.2e-5
            ),
            "Steel_S355": StructuralMaterial(
                name="Steel S355",
                type="steel",
                grade="S355",
                density=7850,
                compressive_strength=355,
                tensile_strength=355,
                modulus_elasticity=210000,
                thermal_expansion=1.2e-5
            )
        }

    def create_parametric_element(self, element_type: str, parameters: Dict[str, Any]) -> Optional[ParametricElement]:
        """Create parametric structural element"""
        try:
            if element_type == "column":
                return ParametricColumn(
                    id=f"column_{len(self.elements) + 1}",
                    name=parameters.get("name", f"Column {len(self.elements) + 1}"),
                    position=parameters["position"],
                    rotation=parameters.get("rotation", Vector(0, 0, 0)),
                    height=parameters["height"],
                    cross_section=parameters["cross_section"],
                    width=parameters.get("width"),
                    depth=parameters.get("depth"),
                    diameter=parameters.get("diameter"),
                    material=self.materials[parameters["material"]],
                    loads=parameters.get("loads", [])
                )

            elif element_type == "beam":
                return ParametricBeam(
                    id=f"beam_{len(self.elements) + 1}",
                    name=parameters.get("name", f"Beam {len(self.elements) + 1}"),
                    position=parameters["position"],
                    rotation=parameters.get("rotation", Vector(0, 0, 0)),
                    length=parameters["length"],
                    cross_section=parameters["cross_section"],
                    width=parameters["width"],
                    height=parameters["height"],
                    material=self.materials[parameters["material"]],
                    loads=parameters.get("loads", [])
                )

            elif element_type == "slab":
                return ParametricSlab(
                    id=f"slab_{len(self.elements) + 1}",
                    name=parameters.get("name", f"Slab {len(self.elements) + 1}"),
                    position=parameters["position"],
                    rotation=parameters.get("rotation", Vector(0, 0, 0)),
                    length=parameters["length"],
                    width=parameters["width"],
                    thickness=parameters["thickness"],
                    material=self.materials[parameters["material"]],
                    loads=parameters.get("loads", [])
                )

            elif element_type == "foundation":
                return ParametricFoundation(
                    id=f"foundation_{len(self.elements) + 1}",
                    name=parameters.get("name", f"Foundation {len(self.elements) + 1}"),
                    position=parameters["position"],
                    rotation=parameters.get("rotation", Vector(0, 0, 0)),
                    type=parameters["type"],
                    length=parameters["length"],
                    width=parameters["width"],
                    depth=parameters["depth"],
                    material=self.materials[parameters["material"]],
                    soil_bearing_capacity=parameters["soil_bearing_capacity"]
                )

        except KeyError as e:
            self.logger.error(f"Missing required parameter: {e}")
        except Exception as e:
            self.logger.error(f"Error creating {element_type}: {e}")

        return None

    def validate_discipline_rules(self, element: ParametricElement) -> List[str]:
        """Validate structural engineering rules"""
        issues = []

        if isinstance(element, ParametricColumn):
            issues.extend(element.validate_structural())
        elif isinstance(element, ParametricBeam):
            issues.extend(element.validate_structural())
        elif isinstance(element, ParametricSlab):
            issues.extend(element.validate_structural())
        elif isinstance(element, ParametricFoundation):
            issues.extend(element.validate_structural())

        return issues

    def compute_quantities(self) -> Dict[str, Any]:
        """Compute structural quantities"""
        quantities = {
            "columns": {"count": 0, "volume": 0.0, "surface_area": 0.0},
            "beams": {"count": 0, "volume": 0.0, "surface_area": 0.0},
            "slabs": {"count": 0, "volume": 0.0, "surface_area": 0.0},
            "foundations": {"count": 0, "volume": 0.0, "surface_area": 0.0}
        }

        for element in self.elements:
            geom = element.compute_geometry()

            if isinstance(element, ParametricColumn):
                quantities["columns"]["count"] += 1
                quantities["columns"]["volume"] += geom.volume
                quantities["columns"]["surface_area"] += geom.surface_area
            elif isinstance(element, ParametricBeam):
                quantities["beams"]["count"] += 1
                quantities["beams"]["volume"] += geom.volume
                quantities["beams"]["surface_area"] += geom.surface_area
            elif isinstance(element, ParametricSlab):
                quantities["slabs"]["count"] += 1
                quantities["slabs"]["volume"] += geom.volume
                quantities["slabs"]["surface_area"] += geom.surface_area
            elif isinstance(element, ParametricFoundation):
                quantities["foundations"]["count"] += 1
                quantities["foundations"]["volume"] += geom.volume
                quantities["foundations"]["surface_area"] += geom.surface_area

        return quantities

    def perform_structural_analysis(self) -> Dict[str, Any]:
        """Perform basic structural analysis"""
        analysis_results = {
            "total_loads": 0.0,
            "critical_elements": [],
            "stability_check": "pending",
            "deflection_check": "pending"
        }

        total_load = 0.0
        critical_elements = []

        for element in self.elements:
            if hasattr(element, 'loads'):
                element_load = sum(load.magnitude for load in element.loads)
                total_load += element_load

                # Check for overloaded elements
                if hasattr(element, 'validate_structural'):
                    issues = element.validate_structural()
                    if issues:
                        critical_elements.append({
                            "element_id": element.id,
                            "issues": issues
                        })

        analysis_results["total_loads"] = total_load
        analysis_results["critical_elements"] = critical_elements

        # Simplified stability check
        analysis_results["stability_check"] = "stable" if len(critical_elements) == 0 else "warning"

        return analysis_results

    def export_ifc_structural(self, filepath: str) -> bool:
        """Export structural elements to IFC format"""
        try:
            # This would implement IFC export for structural elements
            # For now, just log the operation
            self.logger.info(f"Exporting {len(self.elements)} structural elements to IFC: {filepath}")
            return True
        except Exception as e:
            self.logger.error(f"IFC export failed: {e}")
            return False
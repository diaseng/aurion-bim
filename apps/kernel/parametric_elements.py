"""
Aurion BIM Parametric Element Kernel

Core parametric element classes and operations for BIM modeling.
Provides the foundation for parametric BIM elements with constraints and geometry.
"""

import os
import json
import uuid
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime, timezone

from pydantic import BaseModel, Field, field_validator


class ElementParams(BaseModel):
    """Base parameters for parametric elements."""
    pass


class WallParams(ElementParams):
    """Parameters for parametric walls."""
    start: List[float] = Field(..., description="Start point [x, y, z]")
    end: List[float] = Field(..., description="End point [x, y, z]")
    height: float = Field(..., description="Wall height")
    thickness: float = Field(default=0.15, description="Wall thickness")
    material: str = Field(default="concrete", description="Wall material")
    sinapi_code: str = Field(default="", description="SINAPI code for cost calculation")

    @field_validator('start', 'end')
    @classmethod
    def validate_coordinates(cls, v):
        if len(v) != 3:
            raise ValueError('Coordinates must have exactly 3 values [x, y, z]')
        return v


class DoorParams(ElementParams):
    """Parameters for parametric doors."""
    wall_id: str = Field(..., description="Parent wall ID")
    position: List[float] = Field(..., description="Door position [x, y, z]")
    width: float = Field(default=0.9, description="Door width")
    height: float = Field(default=2.1, description="Door height")
    thickness: float = Field(default=0.04, description="Door thickness")
    material: str = Field(default="wood", description="Door material")
    sinapi_code: str = Field(default="", description="SINAPI code")


class WindowParams(ElementParams):
    """Parameters for parametric windows."""
    wall_id: str = Field(..., description="Parent wall ID")
    position: List[float] = Field(..., description="Window position [x, y, z]")
    width: float = Field(default=1.2, description="Window width")
    height: float = Field(default=1.5, description="Window height")
    sill_height: float = Field(default=0.9, description="Sill height from floor")
    thickness: float = Field(default=0.06, description="Window thickness")
    material: str = Field(default="glass", description="Window material")
    sinapi_code: str = Field(default="", description="SINAPI code")


class SlabParams(ElementParams):
    """Parameters for parametric slabs."""
    vertices: List[List[float]] = Field(..., description="Slab vertices [[x,y,z], ...]")
    thickness: float = Field(default=0.12, description="Slab thickness")
    material: str = Field(default="concrete", description="Slab material")
    level: str = Field(default="FLOOR", description="Level identifier")
    sinapi_code: str = Field(default="", description="SINAPI code")


@dataclass
class Constraint:
    """Geometric constraint definition."""
    constraint_type: str  # 'parallel', 'perpendicular', 'distance', etc.
    element_ids: List[str]
    parameters: Dict[str, Any] = field(default_factory=dict)
    priority: int = 1  # Higher priority constraints are solved first


@dataclass
class ElementGeometry:
    """Computed geometry for an element."""
    bounding_box: Tuple[Tuple[float, ...], Tuple[float, ...]]  # ((min_x, min_y, min_z), (max_x, max_y, max_z))
    vertices: List[Tuple[float, ...]] = field(default_factory=list)
    edges: List[Tuple[Tuple[float, ...], Tuple[float, ...]]] = field(default_factory=list)
    faces: List[List[Tuple[float, ...]]] = field(default_factory=list)
    area: float = 0.0
    volume: float = 0.0


class ElementBase(ABC):
    """Base class for all parametric BIM elements."""

    def __init__(self, element_id: str, discipline: str, params: ElementParams):
        self.id = element_id
        self.discipline = discipline
        self.params = params
        self.constraints: List[Constraint] = []
        self.geometry: Optional[ElementGeometry] = None
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.updated_at = self.created_at
        self.ifc_class = self._get_ifc_class()

    @abstractmethod
    def _get_ifc_class(self) -> str:
        """Return the IFC class for this element type."""
        pass

    @abstractmethod
    def compute_geometry(self) -> ElementGeometry:
        """Compute the geometric representation of this element."""
        pass

    def update_params(self, new_params: Dict[str, Any]):
        """Update element parameters."""
        for key, value in new_params.items():
            if hasattr(self.params, key):
                setattr(self.params, key, value)
        self.updated_at = datetime.now(timezone.utc).isoformat()
        self.geometry = self.compute_geometry()

    def add_constraint(self, constraint: Constraint):
        """Add a geometric constraint to this element."""
        self.constraints.append(constraint)

    def serialize(self) -> Dict[str, Any]:
        """Serialize element to dictionary."""
        return {
            "id": self.id,
            "discipline": self.discipline,
            "type": self.__class__.__name__.replace("Parametric", "").lower(),
            "ifc_class": self.ifc_class,
            "params": self.params.model_dump(),
            "constraints": [
                {
                    "constraint_type": c.constraint_type,
                    "element_ids": c.element_ids,
                    "parameters": c.parameters,
                    "priority": c.priority
                } for c in self.constraints
            ],
            "geometry": {
                "bounding_box": self.geometry.bounding_box if self.geometry else None,
                "vertices": self.geometry.vertices if self.geometry else [],
                "edges": self.geometry.edges if self.geometry else [],
                "faces": self.geometry.faces if self.geometry else [],
                "area": self.geometry.area if self.geometry else 0.0,
                "volume": self.geometry.volume if self.geometry else 0.0,
            } if self.geometry else None,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }


class ParametricWall(ElementBase):
    """Parametric wall element."""

    def __init__(self, element_id: str, params: WallParams):
        super().__init__(element_id, "vesta", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcWall"

    def compute_geometry(self) -> ElementGeometry:
        """Compute wall geometry from parameters."""
        params = self.params
        start = params.start
        end = params.end
        height = params.height
        thickness = params.thickness

        # Compute wall direction and length
        dx = end[0] - start[0]
        dy = end[1] - start[1]
        length = (dx**2 + dy**2)**0.5

        if length == 0:
            raise ValueError("Wall start and end points cannot be the same")

        # Normalize direction
        nx = dx / length
        ny = dy / length

        # Perpendicular vector for thickness
        px = -ny * thickness / 2
        py = nx * thickness / 2

        # Wall vertices (bottom face)
        vertices = [
            (start[0] + px, start[1] + py, start[2]),
            (start[0] - px, start[1] - py, start[2]),
            (end[0] - px, end[1] - py, start[2]),
            (end[0] + px, end[1] + py, start[2]),
            # Top face
            (start[0] + px, start[1] + py, start[2] + height),
            (start[0] - px, start[1] - py, start[2] + height),
            (end[0] - px, end[1] - py, start[2] + height),
            (end[0] + px, end[1] + py, start[2] + height),
        ]

        # Wall faces
        faces = [
            # Bottom
            [vertices[0], vertices[1], vertices[2], vertices[3]],
            # Top
            [vertices[4], vertices[5], vertices[6], vertices[7]],
            # Front
            [vertices[0], vertices[3], vertices[7], vertices[4]],
            # Back
            [vertices[1], vertices[5], vertices[6], vertices[2]],
            # Left
            [vertices[0], vertices[4], vertices[5], vertices[1]],
            # Right
            [vertices[3], vertices[2], vertices[6], vertices[7]],
        ]

        # Compute bounding box
        xs = [v[0] for v in vertices]
        ys = [v[1] for v in vertices]
        zs = [v[2] for v in vertices]
        bounding_box = (
            (min(xs), min(ys), min(zs)),
            (max(xs), max(ys), max(zs))
        )

        # Compute area and volume
        wall_area = 2 * (length * height + length * thickness + height * thickness)
        wall_volume = length * height * thickness

        return ElementGeometry(
            bounding_box=bounding_box,
            vertices=vertices,
            faces=faces,
            area=wall_area,
            volume=wall_volume
        )


class ParametricDoor(ElementBase):
    """Parametric door element."""

    def __init__(self, element_id: str, params: DoorParams):
        super().__init__(element_id, "vesta", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcDoor"

    def compute_geometry(self) -> ElementGeometry:
        """Compute door geometry from parameters."""
        params = self.params
        pos = params.position
        width = params.width
        height = params.height
        thickness = params.thickness

        # Simple door geometry (rectangular opening)
        vertices = [
            (pos[0], pos[1], pos[2]),
            (pos[0] + width, pos[1], pos[2]),
            (pos[0] + width, pos[1], pos[2] + height),
            (pos[0], pos[1], pos[2] + height),
            # Back face
            (pos[0], pos[1] + thickness, pos[2]),
            (pos[0] + width, pos[1] + thickness, pos[2]),
            (pos[0] + width, pos[1] + thickness, pos[2] + height),
            (pos[0], pos[1] + thickness, pos[2] + height),
        ]

        faces = [
            # Front
            [vertices[0], vertices[1], vertices[2], vertices[3]],
            # Back
            [vertices[4], vertices[5], vertices[6], vertices[7]],
            # Sides
            [vertices[0], vertices[3], vertices[7], vertices[4]],
            [vertices[1], vertices[5], vertices[6], vertices[2]],
            # Top/Bottom
            [vertices[3], vertices[2], vertices[6], vertices[7]],
            [vertices[0], vertices[4], vertices[5], vertices[1]],
        ]

        # Bounding box
        xs = [v[0] for v in vertices]
        ys = [v[1] for v in vertices]
        zs = [v[2] for v in vertices]
        bounding_box = ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))

        # Area and volume
        door_area = 2 * (width * height + width * thickness + height * thickness)
        door_volume = width * height * thickness

        return ElementGeometry(
            bounding_box=bounding_box,
            vertices=vertices,
            faces=faces,
            area=door_area,
            volume=door_volume
        )


class ParametricWindow(ElementBase):
    """Parametric window element."""

    def __init__(self, element_id: str, params: WindowParams):
        super().__init__(element_id, "vesta", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcWindow"

    def compute_geometry(self) -> ElementGeometry:
        """Compute window geometry from parameters."""
        params = self.params
        pos = params.position
        width = params.width
        height = params.height
        thickness = params.thickness

        # Window geometry similar to door
        vertices = [
            (pos[0], pos[1], pos[2]),
            (pos[0] + width, pos[1], pos[2]),
            (pos[0] + width, pos[1], pos[2] + height),
            (pos[0], pos[1], pos[2] + height),
            # Back face
            (pos[0], pos[1] + thickness, pos[2]),
            (pos[0] + width, pos[1] + thickness, pos[2]),
            (pos[0] + width, pos[1] + thickness, pos[2] + height),
            (pos[0], pos[1] + thickness, pos[2] + height),
        ]

        faces = [
            [vertices[0], vertices[1], vertices[2], vertices[3]],  # Front
            [vertices[4], vertices[5], vertices[6], vertices[7]],  # Back
            [vertices[0], vertices[3], vertices[7], vertices[4]],  # Left
            [vertices[1], vertices[5], vertices[6], vertices[2]],  # Right
            [vertices[3], vertices[2], vertices[6], vertices[7]],  # Top
            [vertices[0], vertices[4], vertices[5], vertices[1]],  # Bottom
        ]

        # Bounding box
        xs = [v[0] for v in vertices]
        ys = [v[1] for v in vertices]
        zs = [v[2] for v in vertices]
        bounding_box = ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))

        # Area and volume
        window_area = 2 * (width * height + width * thickness + height * thickness)
        window_volume = width * height * thickness

        return ElementGeometry(
            bounding_box=bounding_box,
            vertices=vertices,
            faces=faces,
            area=window_area,
            volume=window_volume
        )


class ParametricSlab(ElementBase):
    """Parametric slab element."""

    def __init__(self, element_id: str, params: SlabParams):
        super().__init__(element_id, "vesta", params)
        self.geometry = self.compute_geometry()

    def _get_ifc_class(self) -> str:
        return "IfcSlab"

    def compute_geometry(self) -> ElementGeometry:
        """Compute slab geometry from parameters."""
        params = self.params
        vertices_2d = params.vertices
        thickness = params.thickness

        if len(vertices_2d) < 3:
            raise ValueError("Slab must have at least 3 vertices")

        # Create 3D vertices (top and bottom faces)
        bottom_vertices = [(x, y, z) for x, y, z in vertices_2d]
        top_vertices = [(x, y, z + thickness) for x, y, z in vertices_2d]

        vertices = bottom_vertices + top_vertices

        # Create faces
        n = len(vertices_2d)
        faces = [
            bottom_vertices,  # Bottom face
            top_vertices,     # Top face
        ]

        # Side faces
        for i in range(n):
            next_i = (i + 1) % n
            faces.append([
                bottom_vertices[i],
                bottom_vertices[next_i],
                top_vertices[next_i],
                top_vertices[i]
            ])

        # Bounding box
        xs = [v[0] for v in vertices]
        ys = [v[1] for v in vertices]
        zs = [v[2] for v in vertices]
        bounding_box = ((min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs)))

        # Compute area (top surface) and volume
        # Using shoelace formula for polygon area
        area = 0.0
        for i in range(len(vertices_2d)):
            j = (i + 1) % len(vertices_2d)
            area += vertices_2d[i][0] * vertices_2d[j][1]
            area -= vertices_2d[j][0] * vertices_2d[i][1]
        area = abs(area) / 2.0

        volume = area * thickness

        return ElementGeometry(
            bounding_box=bounding_box,
            vertices=vertices,
            faces=faces,
            area=area,
            volume=volume
        )


# Factory functions

def create_element(element_type: str, element_id: str, params: Dict[str, Any]) -> ElementBase:
    """Create a parametric element from type and parameters."""
    if element_type == "wall":
        wall_params = WallParams(**params)
        return ParametricWall(element_id, wall_params)
    elif element_type == "door":
        door_params = DoorParams(**params)
        return ParametricDoor(element_id, door_params)
    elif element_type == "window":
        window_params = WindowParams(**params)
        return ParametricWindow(element_id, window_params)
    elif element_type == "slab":
        slab_params = SlabParams(**params)
        return ParametricSlab(element_id, slab_params)
    else:
        raise ValueError(f"Unknown element type: {element_type}")


def update_element(element: ElementBase, new_params: Dict[str, Any]) -> ElementBase:
    """Update an existing element's parameters."""
    element.update_params(new_params)
    return element


def delete_element(element_id: str, elements: List[ElementBase]) -> List[ElementBase]:
    """Remove an element from a list."""
    return [e for e in elements if e.id != element_id]


def serialize_element(element: ElementBase) -> Dict[str, Any]:
    """Serialize an element to dictionary."""
    return element.serialize()

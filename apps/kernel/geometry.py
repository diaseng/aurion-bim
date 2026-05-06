"""
Aurion BIM Geometry Engine

Geometric utilities and operations for parametric BIM elements.
Provides snapping, intersection, and geometric computation functions.
"""

import math
from typing import List, Tuple, Optional, Union
from dataclasses import dataclass


@dataclass
class Point:
    """3D point representation."""
    x: float
    y: float
    z: float

    def distance_to(self, other: 'Point') -> float:
        """Calculate distance to another point."""
        return math.sqrt(
            (self.x - other.x)**2 +
            (self.y - other.y)**2 +
            (self.z - other.z)**2
        )

    def __iter__(self):
        return iter([self.x, self.y, self.z])

    @classmethod
    def from_tuple(cls, t: Tuple[float, float, float]) -> 'Point':
        return cls(t[0], t[1], t[2])


@dataclass
class Vector:
    """3D vector representation."""
    x: float
    y: float
    z: float

    def magnitude(self) -> float:
        """Calculate vector magnitude."""
        return math.sqrt(self.x**2 + self.y**2 + self.z**2)

    def normalize(self) -> 'Vector':
        """Return normalized vector."""
        mag = self.magnitude()
        if mag == 0:
            return Vector(0, 0, 0)
        return Vector(self.x/mag, self.y/mag, self.z/mag)

    def dot(self, other: 'Vector') -> float:
        """Dot product with another vector."""
        return self.x*other.x + self.y*other.y + self.z*other.z

    def cross(self, other: 'Vector') -> 'Vector':
        """Cross product with another vector."""
        return Vector(
            self.y*other.z - self.z*other.y,
            self.z*other.x - self.x*other.z,
            self.x*other.y - self.y*other.x
        )

    @classmethod
    def from_points(cls, p1: Point, p2: Point) -> 'Vector':
        """Create vector from two points."""
        return cls(p2.x - p1.x, p2.y - p1.y, p2.z - p1.z)


@dataclass
class Line:
    """3D line segment."""
    start: Point
    end: Point

    def length(self) -> float:
        """Calculate line length."""
        return self.start.distance_to(self.end)

    def direction(self) -> Vector:
        """Get line direction vector."""
        return Vector.from_points(self.start, self.end)

    def midpoint(self) -> Point:
        """Get line midpoint."""
        return Point(
            (self.start.x + self.end.x) / 2,
            (self.start.y + self.end.y) / 2,
            (self.start.z + self.end.z) / 2
        )


def snap_to_grid(point: Point, grid: float = 0.1) -> Point:
    """
    Snap a point to the nearest grid intersection.

    Args:
        point: Point to snap
        grid: Grid spacing

    Returns:
        Snapped point
    """
    return Point(
        round(point.x / grid) * grid,
        round(point.y / grid) * grid,
        round(point.z / grid) * grid
    )


def snap_to_vertex(point: Point, vertices: List[Point], tolerance: float = 0.1) -> Optional[Point]:
    """
    Snap point to nearest vertex if within tolerance.

    Args:
        point: Point to snap
        vertices: List of vertices to snap to
        tolerance: Maximum distance for snapping

    Returns:
        Snapped point or None if no vertex within tolerance
    """
    nearest_vertex = None
    min_distance = float('inf')

    for vertex in vertices:
        distance = point.distance_to(vertex)
        if distance < min_distance and distance <= tolerance:
            min_distance = distance
            nearest_vertex = vertex

    return nearest_vertex


def snap_to_edge(point: Point, edges: List[Line], tolerance: float = 0.1) -> Optional[Point]:
    """
    Snap point to nearest point on edge if within tolerance.

    Args:
        point: Point to snap
        edges: List of edges to snap to
        tolerance: Maximum distance for snapping

    Returns:
        Snapped point on edge or None if no edge within tolerance
    """
    nearest_point = None
    min_distance = float('inf')

    for edge in edges:
        # Project point onto infinite line
        line_vec = edge.direction()
        point_vec = Vector.from_points(edge.start, point)

        line_length = line_vec.magnitude()
        if line_length == 0:
            continue

        # Parameter along line
        t = point_vec.dot(line_vec) / (line_length ** 2)

        # Clamp to line segment
        t = max(0, min(1, t))

        # Point on line segment
        projected = Point(
            edge.start.x + t * line_vec.x,
            edge.start.y + t * line_vec.y,
            edge.start.z + t * line_vec.z
        )

        distance = point.distance_to(projected)
        if distance < min_distance and distance <= tolerance:
            min_distance = distance
            nearest_point = projected

    return nearest_point


def point_to_line_distance(point: Point, line: Line) -> float:
    """
    Calculate perpendicular distance from point to line segment.

    Args:
        point: Point to measure from
        line: Line segment

    Returns:
        Distance to line segment
    """
    line_vec = line.direction()
    point_vec = Vector.from_points(line.start, point)

    line_length = line_vec.magnitude()
    if line_length == 0:
        return point.distance_to(line.start)

    # Parameter along line
    t = point_vec.dot(line_vec) / (line_length ** 2)

    # Clamp to line segment
    t = max(0, min(1, t))

    # Closest point on line segment
    closest = Point(
        line.start.x + t * line_vec.x,
        line.start.y + t * line_vec.y,
        line.start.z + t * line_vec.z
    )

    return point.distance_to(closest)


def lines_intersect_2d(line1: Line, line2: Line) -> Optional[Point]:
    """
    Find intersection point of two 2D line segments (ignoring Z).

    Args:
        line1: First line segment
        line2: Second line segment

    Returns:
        Intersection point or None if no intersection
    """
    # Extract 2D coordinates
    x1, y1 = line1.start.x, line1.start.y
    x2, y2 = line1.end.x, line1.end.y
    x3, y3 = line2.start.x, line2.start.y
    x4, y4 = line2.end.x, line2.end.y

    # Calculate denominator
    denom = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)

    if abs(denom) < 1e-10:  # Lines are parallel
        return None

    # Calculate intersection parameters
    t = ((x1 - x3) * (y3 - y4) - (y1 - y3) * (x3 - x4)) / denom
    u = -((x1 - x2) * (y1 - y3) - (y1 - y2) * (x1 - x3)) / denom

    # Check if intersection is within both line segments
    if 0 <= t <= 1 and 0 <= u <= 1:
        # Calculate intersection point
        ix = x1 + t * (x2 - x1)
        iy = y1 + t * (y2 - y1)
        # Use average Z for intersection
        iz = (line1.start.z + line1.end.z + line2.start.z + line2.end.z) / 4
        return Point(ix, iy, iz)

    return None


def angle_between_vectors(v1: Vector, v2: Vector) -> float:
    """
    Calculate angle between two vectors in radians.

    Args:
        v1: First vector
        v2: Second vector

    Returns:
        Angle in radians (0 to pi)
    """
    dot = v1.dot(v2)
    mag1 = v1.magnitude()
    mag2 = v2.magnitude()

    if mag1 == 0 or mag2 == 0:
        return 0

    cos_angle = dot / (mag1 * mag2)
    # Clamp to avoid numerical errors
    cos_angle = max(-1, min(1, cos_angle))

    return math.acos(cos_angle)


def are_parallel(v1: Vector, v2: Vector, tolerance: float = 0.01) -> bool:
    """
    Check if two vectors are parallel.

    Args:
        v1: First vector
        v2: Second vector
        tolerance: Angle tolerance in radians

    Returns:
        True if vectors are parallel
    """
    angle = angle_between_vectors(v1, v2)
    return angle < tolerance or abs(angle - math.pi) < tolerance


def are_perpendicular(v1: Vector, v2: Vector, tolerance: float = 0.01) -> bool:
    """
    Check if two vectors are perpendicular.

    Args:
        v1: First vector
        v2: Second vector
        tolerance: Angle tolerance in radians

    Returns:
        True if vectors are perpendicular
    """
    angle = angle_between_vectors(v1, v2)
    return abs(angle - math.pi/2) < tolerance


def bounding_box_contains_point(bbox: Tuple[Tuple[float, ...], Tuple[float, ...]], point: Point) -> bool:
    """
    Check if bounding box contains a point.

    Args:
        bbox: Bounding box ((min_x, min_y, min_z), (max_x, max_y, max_z))
        point: Point to check

    Returns:
        True if point is inside bounding box
    """
    (min_x, min_y, min_z), (max_x, max_y, max_z) = bbox
    return (min_x <= point.x <= max_x and
            min_y <= point.y <= max_y and
            min_z <= point.z <= max_z)


def bounding_boxes_intersect(bbox1: Tuple[Tuple[float, ...], Tuple[float, ...]],
                           bbox2: Tuple[Tuple[float, ...], Tuple[float, ...]]) -> bool:
    """
    Check if two bounding boxes intersect.

    Args:
        bbox1: First bounding box
        bbox2: Second bounding box

    Returns:
        True if bounding boxes intersect
    """
    (min1_x, min1_y, min1_z), (max1_x, max1_y, max1_z) = bbox1
    (min2_x, min2_y, min2_z), (max2_x, max2_y, max2_z) = bbox2

    return not (max1_x < min2_x or max2_x < min1_x or
                max1_y < min2_y or max2_y < min1_y or
                max1_z < min2_z or max2_z < min1_z)
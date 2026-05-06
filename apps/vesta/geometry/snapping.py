"""Geometric snapping utilities for parametric BIM editor.

Provides:
  - snap_to_grid: Snap points to grid
  - snap_to_vertex: Snap to existing vertices
  - snap_to_edge: Snap to existing edges
"""

from typing import List, Tuple, Optional
import math


def snap_to_grid(point: Tuple[float, float], grid: float = 0.1) -> Tuple[float, float]:
    """Snap a 2D point to grid.
    
    Args:
        point: (x, y) coordinate
        grid: Grid size (default 0.1m)
    
    Returns:
        Snapped (x, y)
    """
    if grid <= 0:
        return point
    x, y = point
    snapped_x = round(x / grid) * grid
    snapped_y = round(y / grid) * grid
    return (snapped_x, snapped_y)


def snap_to_vertex(
    point: Tuple[float, float],
    vertices: List[Tuple[float, float]],
    tolerance: float = 0.05
) -> Tuple[float, float]:
    """Snap point to nearest vertex if within tolerance.
    
    Args:
        point: (x, y) to snap
        vertices: List of (x, y) vertex positions
        tolerance: Snapping distance (default 0.05m)
    
    Returns:
        Original or snapped (x, y)
    """
    if not vertices:
        return point
    
    min_dist = float('inf')
    closest_vertex = point
    
    for vertex in vertices:
        dist = _distance(point, vertex)
        if dist < min_dist and dist <= tolerance:
            min_dist = dist
            closest_vertex = vertex
    
    return closest_vertex


def snap_to_edge(
    point: Tuple[float, float],
    edges: List[Tuple[Tuple[float, float], Tuple[float, float]]],
    tolerance: float = 0.05
) -> Tuple[float, float]:
    """Snap point to nearest edge if within tolerance.
    
    Args:
        point: (x, y) to snap
        edges: List of ((x1, y1), (x2, y2)) edge segments
        tolerance: Snapping distance (default 0.05m)
    
    Returns:
        Original or snapped (x, y) - projected onto edge
    """
    if not edges:
        return point
    
    min_dist = float('inf')
    snapped_point = point
    
    for edge_start, edge_end in edges:
        proj = _project_point_to_segment(point, edge_start, edge_end)
        dist = _distance(point, proj)
        
        if dist < min_dist and dist <= tolerance:
            min_dist = dist
            snapped_point = proj
    
    return snapped_point


def _distance(p1: Tuple[float, float], p2: Tuple[float, float]) -> float:
    """Euclidean distance between two 2D points."""
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    return math.sqrt(dx * dx + dy * dy)


def _project_point_to_segment(
    point: Tuple[float, float],
    seg_start: Tuple[float, float],
    seg_end: Tuple[float, float]
) -> Tuple[float, float]:
    """Project point onto line segment.
    
    Returns the closest point on segment [seg_start, seg_end] to point.
    """
    x, y = point
    x1, y1 = seg_start
    x2, y2 = seg_end
    
    # Vector from start to end
    dx = x2 - x1
    dy = y2 - y1
    
    # Length squared
    len_sq = dx * dx + dy * dy
    if len_sq == 0:
        return seg_start
    
    # Parameter t: projection position on segment [0, 1]
    t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / len_sq))
    
    # Projected point
    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    
    return (proj_x, proj_y)


def compute_all_vertices(walls: List[dict]) -> List[Tuple[float, float]]:
    """Extract all vertices from wall endpoints.
    
    Args:
        walls: List of wall dicts with x1, y1, x2, y2
    
    Returns:
        List of unique vertices
    """
    vertices = set()
    for wall in walls:
        x1 = float(wall.get("x1", 0))
        y1 = float(wall.get("y1", 0))
        x2 = float(wall.get("x2", 0))
        y2 = float(wall.get("y2", 0))
        vertices.add((x1, y1))
        vertices.add((x2, y2))
    
    return list(vertices)


def compute_all_edges(walls: List[dict]) -> List[Tuple[Tuple[float, float], Tuple[float, float]]]:
    """Extract all edges from walls.
    
    Args:
        walls: List of wall dicts with x1, y1, x2, y2
    
    Returns:
        List of ((x1, y1), (x2, y2)) edges
    """
    edges = []
    for wall in walls:
        x1 = float(wall.get("x1", 0))
        y1 = float(wall.get("y1", 0))
        x2 = float(wall.get("x2", 0))
        y2 = float(wall.get("y2", 0))
        edges.append(((x1, y1), (x2, y2)))
    
    return edges

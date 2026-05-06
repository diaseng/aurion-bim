"""Tests for geometric snapping utilities."""
import pytest
from apps.vesta.geometry.snapping import (
    snap_to_grid, snap_to_vertex, snap_to_edge,
    compute_all_vertices, compute_all_edges
)


def test_snap_to_grid():
    """Test grid snapping."""
    # Basic grid snapping
    point = (1.23, 4.56)
    snapped = snap_to_grid(point, grid=0.1)
    assert abs(snapped[0] - 1.2) < 1e-6
    assert abs(snapped[1] - 4.6) < 1e-6

    # No snapping when grid is 0
    snapped = snap_to_grid(point, grid=0.0)
    assert snapped == point

    # Exact grid point
    point = (1.0, 2.0)
    snapped = snap_to_grid(point, grid=0.5)
    assert snapped == (1.0, 2.0)


def test_snap_to_vertex():
    """Test vertex snapping."""
    point = (1.02, 2.01)
    vertices = [(1.0, 2.0), (3.0, 4.0), (5.0, 6.0)]

    # Should snap to first vertex
    snapped = snap_to_vertex(point, vertices, tolerance=0.05)
    assert snapped == (1.0, 2.0)

    # Too far, no snapping
    point = (1.1, 2.1)
    snapped = snap_to_vertex(point, vertices, tolerance=0.05)
    assert snapped == point

    # Empty vertices
    snapped = snap_to_vertex(point, [], tolerance=0.05)
    assert snapped == point


def test_snap_to_edge():
    """Test edge snapping."""
    point = (2.0, 1.0)
    edges = [
        ((0.0, 0.0), (4.0, 0.0)),  # Horizontal edge at y=0
        ((0.0, 0.0), (0.0, 4.0)),  # Vertical edge at x=0
    ]

    # Should snap to horizontal edge
    snapped = snap_to_edge(point, edges, tolerance=1.0)
    assert abs(snapped[1] - 0.0) < 1e-6  # Should be on y=0 line
    assert snapped[0] == 2.0  # x should remain 2.0

    # Too far, no snapping
    point = (10.0, 10.0)
    snapped = snap_to_edge(point, edges, tolerance=1.0)
    assert snapped == point

    # Empty edges
    snapped = snap_to_edge(point, [], tolerance=1.0)
    assert snapped == point


def test_compute_all_vertices():
    """Test vertex computation from walls."""
    walls = [
        {"id": "W1", "x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0},
        {"id": "W2", "x1": 5.0, "y1": 0.0, "x2": 5.0, "y2": 5.0},
    ]

    vertices = compute_all_vertices(walls)
    expected = [(0.0, 0.0), (5.0, 0.0), (5.0, 5.0)]

    assert len(vertices) == len(expected)
    for v in expected:
        assert v in vertices


def test_compute_all_edges():
    """Test edge computation from walls."""
    walls = [
        {"id": "W1", "x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0},
        {"id": "W2", "x1": 5.0, "y1": 0.0, "x2": 5.0, "y2": 5.0},
    ]

    edges = compute_all_edges(walls)
    expected = [
        ((0.0, 0.0), (5.0, 0.0)),
        ((5.0, 0.0), (5.0, 5.0)),
    ]

    assert len(edges) == len(expected)
    for e in expected:
        assert e in edges
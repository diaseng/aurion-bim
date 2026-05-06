"""Tests for constraint solver."""
import pytest
from apps.vesta.constraints.solver import (
    ParallelConstraint, PerpendicularConstraint, EqualLengthConstraint,
    ConstraintSolver
)


def test_parallel_constraint():
    """Test parallel constraint."""
    constraint = ParallelConstraint("W1", "W2")

    # Test walls that are parallel
    walls = {
        "W1": {"id": "W1", "x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0},
        "W2": {"id": "W2", "x1": 1.0, "y1": 1.0, "x2": 6.0, "y2": 1.0},  # Parallel to W1
    }

    assert constraint.is_satisfied(walls)

    # Test walls that are not parallel
    walls["W2"] = {"id": "W2", "x1": 1.0, "y1": 1.0, "x2": 2.0, "y2": 3.0}  # Not parallel
    assert not constraint.is_satisfied(walls)

    # Test apply constraint
    walls["W2"] = {"id": "W2", "x1": 1.0, "y1": 1.0, "x2": 2.0, "y2": 3.0}
    result = constraint.apply(walls)
    assert constraint.is_satisfied(result)


def test_perpendicular_constraint():
    """Test perpendicular constraint."""
    constraint = PerpendicularConstraint("W1", "W2")

    # Test walls that are perpendicular
    walls = {
        "W1": {"id": "W1", "x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0},  # Horizontal
        "W2": {"id": "W2", "x1": 3.0, "y1": 0.0, "x2": 3.0, "y2": 4.0},  # Vertical
    }

    assert constraint.is_satisfied(walls)

    # Test walls that are not perpendicular
    walls["W2"] = {"id": "W2", "x1": 3.0, "y1": 0.0, "x2": 5.0, "y2": 2.0}  # 45 degrees
    assert not constraint.is_satisfied(walls)

    # Test apply constraint
    walls["W2"] = {"id": "W2", "x1": 3.0, "y1": 0.0, "x2": 5.0, "y2": 2.0}
    result = constraint.apply(walls)
    assert constraint.is_satisfied(result)


def test_equal_length_constraint():
    """Test equal length constraint."""
    constraint = EqualLengthConstraint("W1", "W2")

    # Test walls with equal length
    walls = {
        "W1": {"id": "W1", "x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0},  # Length 5
        "W2": {"id": "W2", "x1": 1.0, "y1": 1.0, "x2": 6.0, "y2": 1.0},  # Length 5
    }

    assert constraint.is_satisfied(walls)

    # Test walls with different lengths
    walls["W2"] = {"id": "W2", "x1": 1.0, "y1": 1.0, "x2": 3.0, "y2": 1.0}  # Length 2
    assert not constraint.is_satisfied(walls)

    # Test apply constraint
    walls["W2"] = {"id": "W2", "x1": 1.0, "y1": 1.0, "x2": 3.0, "y2": 1.0}
    result = constraint.apply(walls)
    assert constraint.is_satisfied(result)


def test_constraint_solver():
    """Test constraint solver."""
    solver = ConstraintSolver()

    # Add constraints
    solver.add_constraint(ParallelConstraint("W1", "W2"))
    solver.add_constraint(EqualLengthConstraint("W1", "W2"))

    walls = {
        "W1": {"id": "W1", "x1": 0.0, "y1": 0.0, "x2": 5.0, "y2": 0.0},
        "W2": {"id": "W2", "x1": 1.0, "y1": 1.0, "x2": 3.0, "y2": 3.0},  # Not parallel, different length
    }

    # Check initial satisfaction
    satisfaction = solver.check_satisfaction(walls)
    assert not satisfaction[0]  # Not parallel
    assert not satisfaction[1]  # Not equal length

    # Solve constraints
    result = solver.solve(walls)

    # Check final satisfaction
    satisfaction = solver.check_satisfaction(result)
    assert satisfaction[0]  # Should be parallel now
    assert satisfaction[1]  # Should have equal length now
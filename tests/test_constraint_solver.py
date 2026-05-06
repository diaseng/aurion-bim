"""Tests for advanced parametric constraint solver."""

import pytest
from apps.vesta.constraints.graph_solver import (
    ConstraintSolver, create_constraint, ConstraintError,
    ParallelConstraint, PerpendicularConstraint, ColinearConstraint,
    EqualLengthConstraint, FixedLengthConstraint, HorizontalConstraint, VerticalConstraint,
    OffsetConstraint, LockConstraint
)


class TestConstraintSolver:
    """Test the advanced constraint solver."""

    def test_parallel_walls(self):
        """Test parallel constraint between two walls."""
        solver = ConstraintSolver()

        # Add walls
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 4, "y2": 0})
        solver.add_node("W2", "wall", {"x1": 0, "y1": 2, "x2": 3, "y2": 2})  # Not parallel

        # Add parallel constraint
        constraint = ParallelConstraint("W1", "W2")
        solver.add_constraint(constraint)

        # Solve
        result = solver.solve()

        # Check W2 is now parallel to W1
        w2_params = result["W2"]
        assert abs(w2_params["y1"] - w2_params["y2"]) < 0.01  # Should be horizontal

    def test_rectangle_locked(self):
        """Test creating a locked rectangle with multiple constraints."""
        solver = ConstraintSolver()

        # Add four walls forming a rectangle
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 4, "y2": 0})    # Bottom
        solver.add_node("W2", "wall", {"x1": 4, "y1": 0, "x2": 4, "y2": 3})    # Right
        solver.add_node("W3", "wall", {"x1": 4, "y1": 3, "x2": 0, "y2": 3})    # Top
        solver.add_node("W4", "wall", {"x1": 0, "y1": 3, "x2": 0, "y2": 0})    # Left

        # Add constraints to lock as rectangle
        solver.add_constraint(HorizontalConstraint("W1"))  # Bottom horizontal
        solver.add_constraint(HorizontalConstraint("W3"))  # Top horizontal
        solver.add_constraint(VerticalConstraint("W2"))    # Right vertical
        solver.add_constraint(VerticalConstraint("W4"))    # Left vertical

        solver.add_constraint(EqualLengthConstraint("W1", "W3"))  # Bottom = Top
        solver.add_constraint(EqualLengthConstraint("W2", "W4"))  # Right = Left

        solver.add_constraint(PerpendicularConstraint("W1", "W2"))  # Bottom ⊥ Right
        solver.add_constraint(PerpendicularConstraint("W2", "W3"))  # Right ⊥ Top
        solver.add_constraint(PerpendicularConstraint("W3", "W4"))  # Top ⊥ Left
        solver.add_constraint(PerpendicularConstraint("W4", "W1"))  # Left ⊥ Bottom

        # Solve
        result = solver.solve()

        # Verify rectangle properties
        w1 = result["W1"]
        w2 = result["W2"]
        w3 = result["W3"]
        w4 = result["W4"]

        # Check horizontals
        assert abs(w1["y1"] - w1["y2"]) < 0.01
        assert abs(w3["y1"] - w3["y2"]) < 0.01

        # Check verticals
        assert abs(w2["x1"] - w2["x2"]) < 0.01
        assert abs(w4["x1"] - w4["x2"]) < 0.01

        # Check equal lengths
        len1 = ((w1["x2"] - w1["x1"])**2 + (w1["y2"] - w1["y1"])**2)**0.5
        len3 = ((w3["x2"] - w3["x1"])**2 + (w3["y2"] - w3["y1"])**2)**0.5
        assert abs(len1 - len3) < 0.01

        len2 = ((w2["x2"] - w2["x1"])**2 + (w2["y2"] - w2["y1"])**2)**0.5
        len4 = ((w4["x2"] - w4["x1"])**2 + (w4["y2"] - w4["y1"])**2)**0.5
        assert abs(len2 - len4) < 0.01

    def test_perpendicular_corners(self):
        """Test perpendicular constraints at corners."""
        solver = ConstraintSolver()

        # Add two walls meeting at corner
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 3, "y2": 1})  # Not horizontal
        solver.add_node("W2", "wall", {"x1": 3, "y1": 1, "x2": 2, "y2": 3})  # Not vertical

        # Make them meet at corner and be perpendicular
        solver.add_constraint(PerpendicularConstraint("W1", "W2"))

        # Solve
        result = solver.solve()

        w1 = result["W1"]
        w2 = result["W2"]

        # Check they meet at endpoint
        assert abs(w1["x2"] - w2["x1"]) < 0.01
        assert abs(w1["y2"] - w2["y1"]) < 0.01

        # Check perpendicular
        dx1 = w1["x2"] - w1["x1"]
        dy1 = w1["y2"] - w1["y1"]
        dx2 = w2["x2"] - w2["x1"]
        dy2 = w2["y2"] - w2["y1"]

        dot_product = dx1 * dx2 + dy1 * dy2
        assert abs(dot_product) < 0.01

    def test_colinear_walls(self):
        """Test colinear constraint."""
        solver = ConstraintSolver()

        # Add two walls that should be colinear
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 4, "y2": 0})
        solver.add_node("W2", "wall", {"x1": 2, "y1": 1, "x2": 5, "y2": 1})  # Parallel but offset

        # Make them colinear
        solver.add_constraint(ColinearConstraint("W1", "W2"))

        # Solve
        result = solver.solve()

        w1 = result["W1"]
        w2 = result["W2"]

        # Check all four points are colinear (same y for horizontal case)
        assert abs(w1["y1"] - w1["y2"]) < 0.01
        assert abs(w2["y1"] - w2["y2"]) < 0.01
        assert abs(w1["y1"] - w2["y1"]) < 0.01

    def test_fixed_length(self):
        """Test fixed length constraint."""
        solver = ConstraintSolver()

        # Add wall
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 2, "y2": 0})  # Length 2

        # Fix length to 5
        solver.add_constraint(FixedLengthConstraint("W1", 5.0))

        # Solve
        result = solver.solve()

        w1 = result["W1"]
        length = ((w1["x2"] - w1["x1"])**2 + (w1["y2"] - w1["y1"])**2)**0.5
        assert abs(length - 5.0) < 0.01

    def test_equal_length(self):
        """Test equal length constraint."""
        solver = ConstraintSolver()

        # Add two walls of different lengths
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 4, "y2": 0})  # Length 4
        solver.add_node("W2", "wall", {"x1": 0, "y1": 2, "x2": 2, "y2": 2})  # Length 2

        # Make them equal length
        solver.add_constraint(EqualLengthConstraint("W1", "W2"))

        # Solve
        result = solver.solve()

        w1 = result["W1"]
        w2 = result["W2"]

        len1 = ((w1["x2"] - w1["x1"])**2 + (w1["y2"] - w1["y1"])**2)**0.5
        len2 = ((w2["x2"] - w2["x1"])**2 + (w2["y2"] - w2["y1"])**2)**0.5

        assert abs(len1 - len2) < 0.01

    def test_horizontal_constraint(self):
        """Test horizontal constraint."""
        solver = ConstraintSolver()

        # Add diagonal wall
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 3, "y2": 2})

        # Make it horizontal
        solver.add_constraint(HorizontalConstraint("W1"))

        # Solve
        result = solver.solve()

        w1 = result["W1"]
        assert abs(w1["y1"] - w1["y2"]) < 0.01

    def test_vertical_constraint(self):
        """Test vertical constraint."""
        solver = ConstraintSolver()

        # Add diagonal wall
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 2, "y2": 3})

        # Make it vertical
        solver.add_constraint(VerticalConstraint("W1"))

        # Solve
        result = solver.solve()

        w1 = result["W1"]
        assert abs(w1["x1"] - w1["x2"]) < 0.01

    def test_offset_and_lock_constraints(self):
        """Test Revit-like offset and lock constraints."""
        solver = ConstraintSolver()
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 4, "y2": 0})
        solver.add_node("W2", "wall", {"x1": 0, "y1": 2, "x2": 3, "y2": 2.5})

        solver.add_constraint(OffsetConstraint("W1", "W2", distance=1.2, side="left"))
        result = solver.solve()
        assert result["W2"]["y1"] == pytest.approx(1.2, abs=0.01)
        assert result["W2"]["y2"] == pytest.approx(1.2, abs=0.01)

        locked_solver = ConstraintSolver()
        locked_solver.add_node("W1", "wall", {"x1": 1, "y1": 1, "x2": 5, "y2": 1})
        locked_solver.add_constraint(LockConstraint("W1", x1=0, y1=0, x2=4, y2=0))
        locked = locked_solver.solve()
        assert locked["W1"] == {"x1": 0, "y1": 0, "x2": 4, "y2": 0}

    def test_over_constrained_error(self):
        """Test detection of over-constrained systems."""
        solver = ConstraintSolver()

        # Add wall
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 4, "y2": 0})

        # Add conflicting constraints
        solver.add_constraint(HorizontalConstraint("W1"))
        solver.add_constraint(VerticalConstraint("W1"))  # Conflicts with horizontal

        # Should raise error
        with pytest.raises(ConstraintError, match="Conflicting constraints"):
            solver.solve()

    def test_constraint_loop_error(self):
        """Test that constraint loops are handled gracefully with iterative solving."""
        solver = ConstraintSolver()

        # Add three walls
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 4, "y2": 0})
        solver.add_node("W2", "wall", {"x1": 4, "y1": 0, "x2": 4, "y2": 3})
        solver.add_node("W3", "wall", {"x1": 4, "y1": 3, "x2": 0, "y2": 3})

        # Create a loop: W1 drives W2, W2 drives W3, W3 drives W1
        solver.add_constraint(ParallelConstraint("W1", "W2"))
        solver.add_constraint(ParallelConstraint("W2", "W3"))
        solver.add_constraint(ParallelConstraint("W3", "W1"))

        # Should solve without error (iterative approach handles cycles)
        result = solver.solve()

        # Verify all walls are parallel (all horizontal in this case)
        w1 = result["W1"]
        w2 = result["W2"]
        w3 = result["W3"]

        assert abs(w1["y1"] - w1["y2"]) < 0.01  # W1 horizontal
        assert abs(w2["y1"] - w2["y2"]) < 0.01  # W2 horizontal
        assert abs(w3["y1"] - w3["y2"]) < 0.01  # W3 horizontal

    def test_missing_element_error(self):
        """Test error when constraint references missing element."""
        solver = ConstraintSolver()

        # Add only one wall
        solver.add_node("W1", "wall", {"x1": 0, "y1": 0, "x2": 4, "y2": 0})

        # Try to add constraint referencing missing wall
        constraint = ParallelConstraint("W1", "W2")  # W2 doesn't exist
        solver.add_constraint(constraint)

        # Should raise error
        with pytest.raises(ConstraintError, match="missing elements"):
            solver.solve()

    def test_create_constraint_factory(self):
        """Test constraint factory function."""
        # Test all constraint types
        parallel = create_constraint("parallel", wall_id_1="W1", wall_id_2="W2")
        assert isinstance(parallel, ParallelConstraint)

        perpendicular = create_constraint("perpendicular", wall_id_1="W1", wall_id_2="W2")
        assert isinstance(perpendicular, PerpendicularConstraint)

        colinear = create_constraint("colinear", wall_id_1="W1", wall_id_2="W2")
        assert isinstance(colinear, ColinearConstraint)

        equal_length = create_constraint("equal_length", wall_id_1="W1", wall_id_2="W2")
        assert isinstance(equal_length, EqualLengthConstraint)

        fixed_length = create_constraint("fixed_length", wall_id="W1", length=5.0)
        assert isinstance(fixed_length, FixedLengthConstraint)

        horizontal = create_constraint("horizontal", wall_id="W1")
        assert isinstance(horizontal, HorizontalConstraint)

        vertical = create_constraint("vertical", wall_id="W1")
        assert isinstance(vertical, VerticalConstraint)

        offset = create_constraint("offset", wall_id_1="W1", wall_id_2="W2", distance=0.5)
        assert isinstance(offset, OffsetConstraint)

        lock = create_constraint("lock", wall_id="W1", x1=0, y1=0, x2=4, y2=0)
        assert isinstance(lock, LockConstraint)

        # Test invalid type
        with pytest.raises(ValueError):
            create_constraint("invalid_type")

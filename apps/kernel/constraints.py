"""
Aurion BIM Constraint Solver

Geometric constraint system for parametric BIM elements.
Supports parallel, perpendicular, distance, and other constraints.
"""

import math
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from apps.kernel.geometry import Point, Vector, Line, angle_between_vectors, are_parallel, are_perpendicular
from apps.kernel.parametric_elements import ElementBase, Constraint


@dataclass
class ConstraintViolation:
    """Represents a constraint violation."""
    constraint: Constraint
    element_id: str
    description: str
    severity: float  # 0.0 to 1.0, where 1.0 is most severe


class ConstraintSolver:
    """Solver for geometric constraints between parametric elements."""

    def __init__(self):
        self.elements: Dict[str, ElementBase] = {}
        self.max_iterations = 50
        self.tolerance = 0.001

    def add_element(self, element: ElementBase):
        """Add an element to the solver."""
        self.elements[element.id] = element

    def remove_element(self, element_id: str):
        """Remove an element from the solver."""
        if element_id in self.elements:
            del self.elements[element_id]

    def solve_constraints(self, iterations: Optional[int] = None) -> List[ConstraintViolation]:
        """
        Solve all constraints iteratively.

        Args:
            iterations: Number of iterations to run (default: max_iterations)

        Returns:
            List of constraint violations that couldn't be resolved
        """
        if iterations is None:
            iterations = self.max_iterations

        violations = []

        for _ in range(iterations):
            has_changes = False

            # Sort constraints by priority (highest first)
            all_constraints = []
            for element in self.elements.values():
                all_constraints.extend(element.constraints)

            all_constraints.sort(key=lambda c: c.priority, reverse=True)

            # Apply each constraint
            for constraint in all_constraints:
                if self._apply_constraint(constraint):
                    has_changes = True

            # If no changes were made, we're done
            if not has_changes:
                break

        # Check for remaining violations
        for element in self.elements.values():
            for constraint in element.constraints:
                violation = self._check_constraint_violation(constraint)
                if violation:
                    violations.append(violation)

        return violations

    def _apply_constraint(self, constraint: Constraint) -> bool:
        """
        Apply a single constraint.

        Args:
            constraint: Constraint to apply

        Returns:
            True if the constraint caused changes
        """
        constraint_type = constraint.constraint_type

        if constraint_type == "parallel":
            return self._apply_parallel_constraint(constraint)
        elif constraint_type == "perpendicular":
            return self._apply_perpendicular_constraint(constraint)
        elif constraint_type == "horizontal":
            return self._apply_horizontal_constraint(constraint)
        elif constraint_type == "vertical":
            return self._apply_vertical_constraint(constraint)
        elif constraint_type == "distance":
            return self._apply_distance_constraint(constraint)
        elif constraint_type == "equal_length":
            return self._apply_equal_length_constraint(constraint)
        else:
            return False

    def _apply_parallel_constraint(self, constraint: Constraint) -> bool:
        """Make two walls parallel."""
        if len(constraint.element_ids) != 2:
            return False

        elem1 = self.elements.get(constraint.element_ids[0])
        elem2 = self.elements.get(constraint.element_ids[1])

        if not elem1 or not elem2:
            return False

        # Only works for walls currently
        if not (hasattr(elem1, 'params') and hasattr(elem1.params, 'start') and
                hasattr(elem2, 'params') and hasattr(elem2.params, 'start')):
            return False

        # Get wall directions
        dir1 = Vector.from_points(
            Point(*elem1.params.start),
            Point(*elem1.params.end)
        )
        dir2 = Vector.from_points(
            Point(*elem2.params.start),
            Point(*elem2.params.end)
        )

        if are_parallel(dir1, dir2):
            return False  # Already parallel

        # Adjust second wall to be parallel to first
        # This is a simplified implementation - in practice, you'd need more sophisticated solving
        angle_diff = angle_between_vectors(dir1, dir2)

        # For now, just rotate the second wall's end point
        # In a real implementation, you'd use optimization techniques
        if abs(angle_diff) > self.tolerance:
            # Rotate end point around start point to match direction
            start2 = Point(*elem2.params.start)
            end2 = Point(*elem2.params.end)

            # Vector from start to end
            vec = Vector.from_points(start2, end2)
            length = vec.magnitude()

            if length > 0:
                # Normalize and scale to match dir1 direction
                target_dir = dir1.normalize()
                new_vec = Vector(
                    target_dir.x * length,
                    target_dir.y * length,
                    target_dir.z * length
                )

                new_end = Point(
                    start2.x + new_vec.x,
                    start2.y + new_vec.y,
                    start2.z + new_vec.z
                )

                elem2.params.end = [new_end.x, new_end.y, new_end.z]
                elem2.geometry = elem2.compute_geometry()
                return True

        return False

    def _apply_perpendicular_constraint(self, constraint: Constraint) -> bool:
        """Make two walls perpendicular."""
        if len(constraint.element_ids) != 2:
            return False

        elem1 = self.elements.get(constraint.element_ids[0])
        elem2 = self.elements.get(constraint.element_ids[1])

        if not elem1 or not elem2:
            return False

        # Only works for walls currently
        if not (hasattr(elem1, 'params') and hasattr(elem1.params, 'start') and
                hasattr(elem2, 'params') and hasattr(elem2.params, 'start')):
            return False

        # Get wall directions
        dir1 = Vector.from_points(
            Point(*elem1.params.start),
            Point(*elem1.params.end)
        )
        dir2 = Vector.from_points(
            Point(*elem2.params.start),
            Point(*elem2.params.end)
        )

        if are_perpendicular(dir1, dir2):
            return False  # Already perpendicular

        # Adjust second wall to be perpendicular to first
        # Simplified implementation
        angle_diff = angle_between_vectors(dir1, dir2) - math.pi/2

        if abs(angle_diff) > self.tolerance:
            start2 = Point(*elem2.params.start)
            end2 = Point(*elem2.params.end)
            vec = Vector.from_points(start2, end2)
            length = vec.magnitude()

            if length > 0:
                # Create perpendicular vector
                perp_dir = Vector(-dir1.y, dir1.x, dir1.z).normalize()
                new_vec = Vector(
                    perp_dir.x * length,
                    perp_dir.y * length,
                    perp_dir.z * length
                )

                new_end = Point(
                    start2.x + new_vec.x,
                    start2.y + new_vec.y,
                    start2.z + new_vec.z
                )

                elem2.params.end = [new_end.x, new_end.y, new_end.z]
                elem2.geometry = elem2.compute_geometry()
                return True

        return False

    def _apply_horizontal_constraint(self, constraint: Constraint) -> bool:
        """Make a wall horizontal."""
        if len(constraint.element_ids) != 1:
            return False

        elem = self.elements.get(constraint.element_ids[0])
        if not elem or not hasattr(elem, 'params'):
            return False

        start = Point(*elem.params.start)
        end = Point(*elem.params.end)

        # Check if already horizontal (same Y)
        if abs(start.y - end.y) < self.tolerance:
            return False

        # Make horizontal by setting end Y to start Y
        elem.params.end[1] = elem.params.start[1]
        elem.geometry = elem.compute_geometry()
        return True

    def _apply_vertical_constraint(self, constraint: Constraint) -> bool:
        """Make a wall vertical (in Y direction)."""
        if len(constraint.element_ids) != 1:
            return False

        elem = self.elements.get(constraint.element_ids[0])
        if not elem or not hasattr(elem, 'params'):
            return False

        start = Point(*elem.params.start)
        end = Point(*elem.params.end)

        # Check if already vertical (same X)
        if abs(start.x - end.x) < self.tolerance:
            return False

        # Make vertical by setting end X to start X
        elem.params.end[0] = elem.params.start[0]
        elem.geometry = elem.compute_geometry()
        return True

    def _apply_distance_constraint(self, constraint: Constraint) -> bool:
        """Maintain specific distance between elements."""
        if len(constraint.element_ids) != 2:
            return False

        distance = constraint.parameters.get('distance', 0.0)
        if distance <= 0:
            return False

        elem1 = self.elements.get(constraint.element_ids[0])
        elem2 = self.elements.get(constraint.element_ids[1])

        if not elem1 or not elem2:
            return False

        # For walls, maintain distance between parallel walls
        if (hasattr(elem1, 'params') and hasattr(elem1.params, 'start') and
            hasattr(elem2, 'params') and hasattr(elem2.params, 'start')):

            # Calculate current distance between walls
            # This is a simplified implementation
            start1 = Point(*elem1.params.start)
            start2 = Point(*elem2.params.start)

            current_distance = start1.distance_to(start2)

            if abs(current_distance - distance) < self.tolerance:
                return False

            # Move second wall to maintain distance
            # This would need more sophisticated logic in practice
            direction = Vector.from_points(start1, start2).normalize()

            target_point = Point(
                start1.x + direction.x * distance,
                start1.y + direction.y * distance,
                start1.z + direction.z * distance
            )

            # Update wall position
            offset_x = target_point.x - start2.x
            offset_y = target_point.y - start2.y
            offset_z = target_point.z - start2.z

            elem2.params.start[0] += offset_x
            elem2.params.start[1] += offset_y
            elem2.params.start[2] += offset_z
            elem2.params.end[0] += offset_x
            elem2.params.end[1] += offset_y
            elem2.params.end[2] += offset_z

            elem2.geometry = elem2.compute_geometry()
            return True

        return False

    def _apply_equal_length_constraint(self, constraint: Constraint) -> bool:
        """Make walls have equal length."""
        if len(constraint.element_ids) != 2:
            return False

        elem1 = self.elements.get(constraint.element_ids[0])
        elem2 = self.elements.get(constraint.element_ids[1])

        if not elem1 or not elem2:
            return False

        if not (hasattr(elem1, 'params') and hasattr(elem1.params, 'start') and
                hasattr(elem2, 'params') and hasattr(elem2.params, 'start')):
            return False

        # Calculate lengths
        start1 = Point(*elem1.params.start)
        end1 = Point(*elem1.params.end)
        length1 = start1.distance_to(end1)

        start2 = Point(*elem2.params.start)
        end2 = Point(*elem2.params.end)
        length2 = start2.distance_to(end2)

        if abs(length1 - length2) < self.tolerance:
            return False

        # Adjust second wall to match first wall's length
        target_length = length1
        current_length = length2

        if current_length > 0:
            scale = target_length / current_length

            # Scale the direction vector
            direction = Vector.from_points(start2, end2)
            scaled_direction = Vector(
                direction.x * scale,
                direction.y * scale,
                direction.z * scale
            )

            new_end = Point(
                start2.x + scaled_direction.x,
                start2.y + scaled_direction.y,
                start2.z + scaled_direction.z
            )

            elem2.params.end = [new_end.x, new_end.y, new_end.z]
            elem2.geometry = elem2.compute_geometry()
            return True

        return False

    def _check_constraint_violation(self, constraint: Constraint) -> Optional[ConstraintViolation]:
        """
        Check if a constraint is violated.

        Args:
            constraint: Constraint to check

        Returns:
            ConstraintViolation if violated, None otherwise
        """
        constraint_type = constraint.constraint_type

        if constraint_type == "parallel":
            return self._check_parallel_violation(constraint)
        elif constraint_type == "perpendicular":
            return self._check_perpendicular_violation(constraint)
        elif constraint_type == "horizontal":
            return self._check_horizontal_violation(constraint)
        elif constraint_type == "vertical":
            return self._check_vertical_violation(constraint)
        elif constraint_type == "distance":
            return self._check_distance_violation(constraint)
        elif constraint_type == "equal_length":
            return self._check_equal_length_violation(constraint)

        return None

    def _check_parallel_violation(self, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if parallel constraint is violated."""
        if len(constraint.element_ids) != 2:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Parallel constraint requires exactly 2 elements", 1.0)

        elem1 = self.elements.get(constraint.element_ids[0])
        elem2 = self.elements.get(constraint.element_ids[1])

        if not elem1 or not elem2:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Element not found", 1.0)

        if not (hasattr(elem1, 'params') and hasattr(elem1.params, 'start') and
                hasattr(elem2, 'params') and hasattr(elem2.params, 'start')):
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Elements must be walls for parallel constraint", 1.0)

        dir1 = Vector.from_points(Point(*elem1.params.start), Point(*elem1.params.end))
        dir2 = Vector.from_points(Point(*elem2.params.start), Point(*elem2.params.end))

        if not are_parallel(dir1, dir2, self.tolerance):
            angle = angle_between_vectors(dir1, dir2)
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    f"Walls not parallel (angle: {math.degrees(angle):.1f}°)", 0.8)

        return None

    def _check_perpendicular_violation(self, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if perpendicular constraint is violated."""
        if len(constraint.element_ids) != 2:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Perpendicular constraint requires exactly 2 elements", 1.0)

        elem1 = self.elements.get(constraint.element_ids[0])
        elem2 = self.elements.get(constraint.element_ids[1])

        if not elem1 or not elem2:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Element not found", 1.0)

        if not (hasattr(elem1, 'params') and hasattr(elem1.params, 'start') and
                hasattr(elem2, 'params') and hasattr(elem2.params, 'start')):
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Elements must be walls for perpendicular constraint", 1.0)

        dir1 = Vector.from_points(Point(*elem1.params.start), Point(*elem1.params.end))
        dir2 = Vector.from_points(Point(*elem2.params.start), Point(*elem2.params.end))

        if not are_perpendicular(dir1, dir2, self.tolerance):
            angle = angle_between_vectors(dir1, dir2)
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    f"Walls not perpendicular (angle: {math.degrees(angle):.1f}°)", 0.8)

        return None

    def _check_horizontal_violation(self, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if horizontal constraint is violated."""
        if len(constraint.element_ids) != 1:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Horizontal constraint requires exactly 1 element", 1.0)

        elem = self.elements.get(constraint.element_ids[0])
        if not elem or not hasattr(elem, 'params'):
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Element not found", 1.0)

        start_y = elem.params.start[1]
        end_y = elem.params.end[1]

        if abs(start_y - end_y) > self.tolerance:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    f"Wall not horizontal (ΔY: {abs(start_y - end_y):.3f})", 0.6)

        return None

    def _check_vertical_violation(self, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if vertical constraint is violated."""
        if len(constraint.element_ids) != 1:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Vertical constraint requires exactly 1 element", 1.0)

        elem = self.elements.get(constraint.element_ids[0])
        if not elem or not hasattr(elem, 'params'):
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Element not found", 1.0)

        start_x = elem.params.start[0]
        end_x = elem.params.end[0]

        if abs(start_x - end_x) > self.tolerance:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    f"Wall not vertical (ΔX: {abs(start_x - end_x):.3f})", 0.6)

        return None

    def _check_distance_violation(self, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if distance constraint is violated."""
        if len(constraint.element_ids) != 2:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Distance constraint requires exactly 2 elements", 1.0)

        expected_distance = constraint.parameters.get('distance', 0.0)
        elem1 = self.elements.get(constraint.element_ids[0])
        elem2 = self.elements.get(constraint.element_ids[1])

        if not elem1 or not elem2:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Element not found", 1.0)

        # Simplified distance check between wall start points
        start1 = Point(*elem1.params.start)
        start2 = Point(*elem2.params.start)
        actual_distance = start1.distance_to(start2)

        if abs(actual_distance - expected_distance) > self.tolerance:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    f"Distance violation: expected {expected_distance:.3f}, got {actual_distance:.3f}", 0.7)

        return None

    def _check_equal_length_violation(self, constraint: Constraint) -> Optional[ConstraintViolation]:
        """Check if equal length constraint is violated."""
        if len(constraint.element_ids) != 2:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Equal length constraint requires exactly 2 elements", 1.0)

        elem1 = self.elements.get(constraint.element_ids[0])
        elem2 = self.elements.get(constraint.element_ids[1])

        if not elem1 or not elem2:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    "Element not found", 1.0)

        start1 = Point(*elem1.params.start)
        end1 = Point(*elem1.params.end)
        length1 = start1.distance_to(end1)

        start2 = Point(*elem2.params.start)
        end2 = Point(*elem2.params.end)
        length2 = start2.distance_to(end2)

        if abs(length1 - length2) > self.tolerance:
            return ConstraintViolation(constraint, constraint.element_ids[0],
                                    f"Length mismatch: {length1:.3f} vs {length2:.3f}", 0.5)

        return None
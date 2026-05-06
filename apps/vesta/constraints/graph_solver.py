"""Advanced parametric constraint solver with graph-based solving.

Supports complex constraint networks with:
  - parallel: Two edges are parallel
  - perpendicular: Two edges are perpendicular
  - colinear: Two edges lie on the same line
  - equal_length: Two edges have equal length
  - fixed_length: Edge has fixed length
  - offset: Two edges stay parallel at a target distance
  - lock: Edge keeps captured coordinates
  - horizontal: Edge is horizontal
  - vertical: Edge is vertical

Features:
  - Constraint graph with topological sorting
  - Iterative solving for under-constrained systems
  - Detection of over-constrained and conflicting constraints
  - Clear error messages for constraint violations
"""

from typing import List, Dict, Any, Tuple, Optional, Set, Union
import math
import copy


class ConstraintError(Exception):
    """Exception for constraint solving errors."""
    pass


class ConstraintNode:
    """Node in constraint graph representing a geometric element."""

    def __init__(self, element_id: str, element_type: str, params: Dict[str, Any]):
        """Initialize constraint node.

        Args:
            element_id: ID of the geometric element (wall_id, etc)
            element_type: Type of element ('wall', 'slab', etc)
            params: Current parameters of the element
        """
        self.element_id = element_id
        self.element_type = element_type
        self.params = params.copy()
        self.constraints: List['Constraint'] = []
        self.dependencies: Set[str] = set()  # Elements this node depends on
        self.dependents: Set[str] = set()    # Elements that depend on this node

    def add_constraint(self, constraint: 'Constraint') -> None:
        """Add constraint to this node."""
        self.constraints.append(constraint)

    def get_wall_params(self) -> Tuple[float, float, float, float]:
        """Get wall parameters (x1, y1, x2, y2)."""
        if self.element_type != 'wall':
            raise ValueError(f"Element {self.element_id} is not a wall")
        return (
            float(self.params.get("x1", 0)),
            float(self.params.get("y1", 0)),
            float(self.params.get("x2", 0)),
            float(self.params.get("y2", 0))
        )

    def set_wall_params(self, x1: float, y1: float, x2: float, y2: float) -> None:
        """Set wall parameters."""
        self.params["x1"] = round(x1, 6)
        self.params["y1"] = round(y1, 6)
        self.params["x2"] = round(x2, 6)
        self.params["y2"] = round(y2, 6)


class Constraint:
    """Base constraint class for advanced solver."""

    def __init__(self, constraint_type: str, params: Dict[str, Any]):
        """Initialize constraint.

        Args:
            constraint_type: Type of constraint
            params: Constraint-specific parameters
        """
        self.type = constraint_type
        self.params = params
        self.id = f"{constraint_type}_{'_'.join(str(v) for v in params.values())}"

    def get_affected_elements(self) -> List[str]:
        """Return list of element IDs affected by this constraint."""
        raise NotImplementedError

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        """Check if constraint is currently satisfied."""
        raise NotImplementedError

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        """Apply constraint to modify nodes. Returns updated nodes dict."""
        raise NotImplementedError

    def validate(self, nodes: Dict[str, ConstraintNode]) -> None:
        """Validate constraint can be applied. Raises ConstraintError if invalid."""
        pass


class ParallelConstraint(Constraint):
    """Two walls are parallel."""

    def __init__(self, wall_id_1: str, wall_id_2: str):
        super().__init__("parallel", {"wall_id_1": wall_id_1, "wall_id_2": wall_id_2})

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id_1"], self.params["wall_id_2"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        if w1_id not in nodes or w2_id not in nodes:
            return False

        w1 = nodes[w1_id]
        w2 = nodes[w2_id]

        x1_1, y1_1, x2_1, y2_1 = w1.get_wall_params()
        x1_2, y1_2, x2_2, y2_2 = w2.get_wall_params()

        # Direction vectors
        dx1, dy1 = x2_1 - x1_1, y2_1 - y1_1
        dx2, dy2 = x2_2 - x1_2, y2_2 - y1_2

        # Normalize
        len1 = math.sqrt(dx1**2 + dy1**2)
        len2 = math.sqrt(dx2**2 + dy2**2)

        if len1 < 1e-6 or len2 < 1e-6:
            return False

        # Cross product should be ~0 for parallel
        cross = abs(dx1 * dy2 - dy1 * dx2) / (len1 * len2)
        return cross < tol

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                 for k, v in nodes.items()}

        w1 = result[w1_id]
        w2 = result[w2_id]

        # Get direction of wall 1
        x1_1, y1_1, x2_1, y2_1 = w1.get_wall_params()
        dx1, dy1 = x2_1 - x1_1, y2_1 - y1_1

        # Get length of wall 2
        x1_2, y1_2, x2_2, y2_2 = w2.get_wall_params()
        dx2, dy2 = x2_2 - x1_2, y2_2 - y1_2
        len2 = math.sqrt(dx2**2 + dy2**2)

        # Normalize direction 1
        len1 = math.sqrt(dx1**2 + dy1**2)
        if len1 > 1e-6:
            dx1_norm = dx1 / len1
            dy1_norm = dy1 / len1

            # Apply direction to wall 2
            x2_end = x1_2 + dx1_norm * len2
            y2_end = y1_2 + dy1_norm * len2

            result[w2_id].set_wall_params(x1_2, y1_2, x2_end, y2_end)

        return result


class PerpendicularConstraint(Constraint):
    """Two walls are perpendicular."""

    def __init__(self, wall_id_1: str, wall_id_2: str):
        super().__init__("perpendicular", {"wall_id_1": wall_id_1, "wall_id_2": wall_id_2})

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id_1"], self.params["wall_id_2"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        if w1_id not in nodes or w2_id not in nodes:
            return False

        w1 = nodes[w1_id]
        w2 = nodes[w2_id]

        x1_1, y1_1, x2_1, y2_1 = w1.get_wall_params()
        x1_2, y1_2, x2_2, y2_2 = w2.get_wall_params()

        # Direction vectors
        dx1, dy1 = x2_1 - x1_1, y2_1 - y1_1
        dx2, dy2 = x2_2 - x1_2, y2_2 - y1_2

        # Normalize
        len1 = math.sqrt(dx1**2 + dy1**2)
        len2 = math.sqrt(dx2**2 + dy2**2)

        if len1 < 1e-6 or len2 < 1e-6:
            return False

        # Dot product should be ~0 for perpendicular
        dot = abs(dx1 * dx2 + dy1 * dy2) / (len1 * len2)
        return dot < tol

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                 for k, v in nodes.items()}

        w1 = result[w1_id]
        w2 = result[w2_id]

        # Get direction of wall 1
        x1_1, y1_1, x2_1, y2_1 = w1.get_wall_params()
        dx1, dy1 = x2_1 - x1_1, y2_1 - y1_1

        # Get length of wall 2
        x1_2, y1_2, x2_2, y2_2 = w2.get_wall_params()
        dx2, dy2 = x2_2 - x1_2, y2_2 - y1_2
        len2 = math.sqrt(dx2**2 + dy2**2)

        # Perpendicular direction (rotate 90 degrees)
        len1 = math.sqrt(dx1**2 + dy1**2)
        if len1 > 1e-6:
            # Rotate 90 degrees counter-clockwise: (dx, dy) -> (-dy, dx)
            dx_perp = -dy1 / len1
            dy_perp = dx1 / len1

            # Apply direction to wall 2
            x2_end = x1_2 + dx_perp * len2
            y2_end = y1_2 + dy_perp * len2

            result[w2_id].set_wall_params(x1_2, y1_2, x2_end, y2_end)

        return result


class ColinearConstraint(Constraint):
    """Two walls lie on the same line."""

    def __init__(self, wall_id_1: str, wall_id_2: str, constraint_type: str = "colinear"):
        super().__init__(constraint_type, {"wall_id_1": wall_id_1, "wall_id_2": wall_id_2})

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id_1"], self.params["wall_id_2"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        if w1_id not in nodes or w2_id not in nodes:
            return False

        w1 = nodes[w1_id]
        w2 = nodes[w2_id]

        x1_1, y1_1, x2_1, y2_1 = w1.get_wall_params()
        x1_2, y1_2, x2_2, y2_2 = w2.get_wall_params()

        # Check if all four points are colinear
        # Use area of triangle formed by three points = 0
        def triangle_area(x1, y1, x2, y2, x3, y3):
            return abs((x1*(y2 - y3) + x2*(y3 - y1) + x3*(y1 - y2)) / 2)

        # Check all combinations
        areas = [
            triangle_area(x1_1, y1_1, x2_1, y2_1, x1_2, y1_2),
            triangle_area(x1_1, y1_1, x2_1, y2_1, x2_2, y2_2),
            triangle_area(x1_1, y1_1, x1_2, y1_2, x2_2, y2_2),
            triangle_area(x2_1, y2_1, x1_2, y1_2, x2_2, y2_2)
        ]

        return all(area < tol for area in areas)

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        # For colinear constraint, move wall_2 to be colinear with wall_1
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                 for k, v in nodes.items()}

        w1 = result[w1_id]
        w2 = result[w2_id]

        x1_1, y1_1, x2_1, y2_1 = w1.get_wall_params()
        x1_2, y1_2, x2_2, y2_2 = w2.get_wall_params()

        # Direction vector of wall 1
        dx1 = x2_1 - x1_1
        dy1 = y2_1 - y1_1
        len1 = math.sqrt(dx1**2 + dy1**2)

        if len1 < 1e-6:
            return result

        # Unit vector along wall 1
        ux = dx1 / len1
        uy = dy1 / len1

        # Length of wall 2
        dx2 = x2_2 - x1_2
        dy2 = y2_2 - y1_2
        len2 = math.sqrt(dx2**2 + dy2**2)

        if len2 < 1e-6:
            return result

        # Project wall 2 start point onto wall 1 line
        # Vector from wall1 start to wall2 start
        vx = x1_2 - x1_1
        vy = y1_2 - y1_1

        # Projection scalar
        proj = vx * ux + vy * uy

        # New start point on wall 1 line
        new_x1 = x1_1 + proj * ux
        new_y1 = y1_1 + proj * uy

        # New end point
        new_x2 = new_x1 + ux * len2
        new_y2 = new_y1 + uy * len2

        result[w2_id].set_wall_params(new_x1, new_y1, new_x2, new_y2)

        return result


class EqualLengthConstraint(Constraint):
    """Two walls have equal length."""

    def __init__(self, wall_id_1: str, wall_id_2: str):
        super().__init__("equal_length", {"wall_id_1": wall_id_1, "wall_id_2": wall_id_2})

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id_1"], self.params["wall_id_2"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        if w1_id not in nodes or w2_id not in nodes:
            return False

        w1 = nodes[w1_id]
        w2 = nodes[w2_id]

        x1_1, y1_1, x2_1, y2_1 = w1.get_wall_params()
        x1_2, y1_2, x2_2, y2_2 = w2.get_wall_params()

        len1 = math.sqrt((x2_1 - x1_1)**2 + (y2_1 - y1_1)**2)
        len2 = math.sqrt((x2_2 - x1_2)**2 + (y2_2 - y1_2)**2)

        return abs(len1 - len2) < tol

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                 for k, v in nodes.items()}

        w1 = result[w1_id]
        w2 = result[w2_id]

        x1_1, y1_1, x2_1, y2_1 = w1.get_wall_params()
        x1_2, y1_2, x2_2, y2_2 = w2.get_wall_params()

        len1 = math.sqrt((x2_1 - x1_1)**2 + (y2_1 - y1_1)**2)
        len2 = math.sqrt((x2_2 - x1_2)**2 + (y2_2 - y1_2)**2)

        if len2 > 1e-6:
            # Scale wall 2 to match length of wall 1
            dx2 = x2_2 - x1_2
            dy2 = y2_2 - y1_2

            scale = len1 / len2
            new_x2 = x1_2 + dx2 * scale
            new_y2 = y1_2 + dy2 * scale

            result[w2_id].set_wall_params(x1_2, y1_2, new_x2, new_y2)

        return result


class FixedLengthConstraint(Constraint):
    """Wall has fixed length."""

    def __init__(self, wall_id: str, length: float):
        super().__init__("fixed_length", {"wall_id": wall_id, "length": length})

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        wall_id = self.params["wall_id"]
        target_length = self.params["length"]

        if wall_id not in nodes:
            return False

        wall = nodes[wall_id]
        x1, y1, x2, y2 = wall.get_wall_params()

        current_length = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
        return abs(current_length - target_length) < tol

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        wall_id = self.params["wall_id"]
        target_length = self.params["length"]

        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                 for k, v in nodes.items()}

        wall = result[wall_id]
        x1, y1, x2, y2 = wall.get_wall_params()

        dx = x2 - x1
        dy = y2 - y1
        current_length = math.sqrt(dx**2 + dy**2)

        if current_length > 1e-6:
            # Scale to target length
            scale = target_length / current_length
            new_x2 = x1 + dx * scale
            new_y2 = y1 + dy * scale

            result[wall_id].set_wall_params(x1, y1, new_x2, new_y2)

        return result


class HorizontalConstraint(Constraint):
    """Wall is horizontal."""

    def __init__(self, wall_id: str):
        super().__init__("horizontal", {"wall_id": wall_id})

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        wall_id = self.params["wall_id"]
        if wall_id not in nodes:
            return False

        wall = nodes[wall_id]
        x1, y1, x2, y2 = wall.get_wall_params()

        return abs(y2 - y1) < tol

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        wall_id = self.params["wall_id"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                 for k, v in nodes.items()}

        wall = result[wall_id]
        x1, y1, x2, y2 = wall.get_wall_params()

        # Keep y1, set y2 = y1
        result[wall_id].set_wall_params(x1, y1, x2, y1)

        return result


class VerticalConstraint(Constraint):
    """Wall is vertical."""

    def __init__(self, wall_id: str):
        super().__init__("vertical", {"wall_id": wall_id})

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        wall_id = self.params["wall_id"]
        if wall_id not in nodes:
            return False

        wall = nodes[wall_id]
        x1, y1, x2, y2 = wall.get_wall_params()

        return abs(x2 - x1) < tol

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        wall_id = self.params["wall_id"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                 for k, v in nodes.items()}

        wall = result[wall_id]
        x1, y1, x2, y2 = wall.get_wall_params()

        # Keep x1, set x2 = x1
        result[wall_id].set_wall_params(x1, y1, x1, y2)

        return result


class AlignConstraint(ColinearConstraint):
    """Two walls are aligned on the same support line."""

    def __init__(self, wall_id_1: str, wall_id_2: str):
        super().__init__(wall_id_1, wall_id_2, constraint_type="align")


class CoincidentConstraint(Constraint):
    """Wall 2 start point is coincident with wall 1 end point."""

    def __init__(self, wall_id_1: str, wall_id_2: str):
        super().__init__("coincident", {"wall_id_1": wall_id_1, "wall_id_2": wall_id_2})

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id_1"], self.params["wall_id_2"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        if w1_id not in nodes or w2_id not in nodes:
            return False

        x1_1, y1_1, x2_1, y2_1 = nodes[w1_id].get_wall_params()
        x1_2, y1_2, _, _ = nodes[w2_id].get_wall_params()
        return math.hypot(x2_1 - x1_2, y2_1 - y1_2) < tol

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy()) for k, v in nodes.items()}

        source = result[w1_id]
        target = result[w2_id]
        _, _, source_x2, source_y2 = source.get_wall_params()
        target_x1, target_y1, target_x2, target_y2 = target.get_wall_params()

        dx = source_x2 - target_x1
        dy = source_y2 - target_y1
        result[w2_id].set_wall_params(target_x1 + dx, target_y1 + dy, target_x2 + dx, target_y2 + dy)
        return result


class OffsetConstraint(Constraint):
    """Wall 2 stays parallel to wall 1 at a fixed offset distance."""

    def __init__(self, wall_id_1: str, wall_id_2: str, distance: float = 0.3, side: str = "left"):
        super().__init__(
            "offset",
            {
                "wall_id_1": wall_id_1,
                "wall_id_2": wall_id_2,
                "distance": float(distance),
                "side": side,
            },
        )

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id_1"], self.params["wall_id_2"]]

    def _project_distance(self, source: ConstraintNode, target: ConstraintNode) -> Tuple[float, float, float, float]:
        x1, y1, x2, y2 = source.get_wall_params()
        tx1, ty1, _, _ = target.get_wall_params()
        dx = x2 - x1
        dy = y2 - y1
        length = math.sqrt(dx**2 + dy**2) or 1.0
        ux = dx / length
        uy = dy / length
        normal_x = -uy
        normal_y = ux
        signed_distance = (tx1 - x1) * normal_x + (ty1 - y1) * normal_y
        projected = (tx1 - x1) * ux + (ty1 - y1) * uy
        return ux, uy, signed_distance, projected

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        if w1_id not in nodes or w2_id not in nodes:
            return False

        source = nodes[w1_id]
        target = nodes[w2_id]
        ux, uy, signed_distance, _ = self._project_distance(source, target)
        _, _, tx2, ty2 = target.get_wall_params()
        tx1, ty1, _, _ = target.get_wall_params()
        target_length = math.sqrt((tx2 - tx1) ** 2 + (ty2 - ty1) ** 2) or 1.0
        target_ux = (tx2 - tx1) / target_length
        target_uy = (ty2 - ty1) / target_length
        parallel = abs(ux * target_uy - uy * target_ux) < tol
        side_multiplier = -1.0 if str(self.params.get("side")) == "right" else 1.0
        desired = float(self.params.get("distance", 0.3)) * side_multiplier
        return parallel and abs(signed_distance - desired) < tol

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        w1_id, w2_id = self.params["wall_id_1"], self.params["wall_id_2"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy()) for k, v in nodes.items()}

        source = result[w1_id]
        target = result[w2_id]
        x1, y1, _, _ = source.get_wall_params()
        tx1, ty1, tx2, ty2 = target.get_wall_params()
        ux, uy, _, projected = self._project_distance(source, target)
        target_length = math.sqrt((tx2 - tx1) ** 2 + (ty2 - ty1) ** 2) or 1.0
        side_multiplier = -1.0 if str(self.params.get("side")) == "right" else 1.0
        distance = float(self.params.get("distance", 0.3)) * side_multiplier
        normal_x = -uy
        normal_y = ux
        new_x1 = x1 + (ux * projected) + (normal_x * distance)
        new_y1 = y1 + (uy * projected) + (normal_y * distance)
        new_x2 = new_x1 + ux * target_length
        new_y2 = new_y1 + uy * target_length
        result[w2_id].set_wall_params(new_x1, new_y1, new_x2, new_y2)
        return result


class LockConstraint(Constraint):
    """Wall keeps a captured set of coordinates."""

    def __init__(self, wall_id: str, x1: float, y1: float, x2: float, y2: float):
        super().__init__(
            "lock",
            {
                "wall_id": wall_id,
                "x1": float(x1),
                "y1": float(y1),
                "x2": float(x2),
                "y2": float(y2),
            },
        )

    def get_affected_elements(self) -> List[str]:
        return [self.params["wall_id"]]

    def is_satisfied(self, nodes: Dict[str, ConstraintNode], tol: float = 0.01) -> bool:
        wall_id = self.params["wall_id"]
        if wall_id not in nodes:
            return False
        x1, y1, x2, y2 = nodes[wall_id].get_wall_params()
        return (
            abs(x1 - float(self.params["x1"])) < tol
            and abs(y1 - float(self.params["y1"])) < tol
            and abs(x2 - float(self.params["x2"])) < tol
            and abs(y2 - float(self.params["y2"])) < tol
        )

    def apply(self, nodes: Dict[str, ConstraintNode]) -> Dict[str, ConstraintNode]:
        wall_id = self.params["wall_id"]
        result = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy()) for k, v in nodes.items()}
        result[wall_id].set_wall_params(
            float(self.params["x1"]),
            float(self.params["y1"]),
            float(self.params["x2"]),
            float(self.params["y2"]),
        )
        return result


class ConstraintGraph:
    """Graph representation of constraints for topological solving."""

    def __init__(self):
        self.nodes: Dict[str, ConstraintNode] = {}
        self.constraints: List[Constraint] = []
        self.constraint_map: Dict[str, Constraint] = {}

    def add_node(self, node: ConstraintNode) -> None:
        """Add node to graph."""
        self.nodes[node.element_id] = node

    def add_constraint(self, constraint: Constraint) -> None:
        """Add constraint to graph."""
        self.constraints.append(constraint)
        self.constraint_map[constraint.id] = constraint

        # Update node dependencies
        affected = constraint.get_affected_elements()
        for element_id in affected:
            if element_id in self.nodes:
                self.nodes[element_id].add_constraint(constraint)

        # Build dependency relationships
        self._build_dependencies()

    def remove_constraint(self, constraint_id: str) -> bool:
        """Remove constraint from graph. Returns True if removed."""
        if constraint_id not in self.constraint_map:
            return False

        constraint = self.constraint_map[constraint_id]

        # Remove from constraints list
        self.constraints = [c for c in self.constraints if c.id != constraint_id]

        # Remove from constraint map
        del self.constraint_map[constraint_id]

        # Remove from nodes
        affected = constraint.get_affected_elements()
        for element_id in affected:
            if element_id in self.nodes:
                self.nodes[element_id].constraints = [
                    c for c in self.nodes[element_id].constraints if c.id != constraint_id
                ]

        # Rebuild dependencies
        self._build_dependencies()
        return True

    def _build_dependencies(self) -> None:
        """Build dependency relationships between nodes."""
        # Reset dependencies
        for node in self.nodes.values():
            node.dependencies.clear()
            node.dependents.clear()

        # For each constraint, determine dependencies
        for constraint in self.constraints:
            affected = constraint.get_affected_elements()

            # Simple heuristic: first element drives others
            if len(affected) > 1:
                driver = affected[0]
                driven = affected[1:]

                for element_id in driven:
                    if driver in self.nodes and element_id in self.nodes:
                        self.nodes[element_id].dependencies.add(driver)
                        self.nodes[driver].dependents.add(element_id)

    def topological_sort(self) -> List[str]:
        """Return topological order of nodes for constraint solving."""
        # Kahn's algorithm
        result = []
        queue = []
        in_degree = {node_id: 0 for node_id in self.nodes}

        # Calculate in-degrees
        for node in self.nodes.values():
            for dep in node.dependencies:
                if dep in in_degree:
                    in_degree[dep] += 1

        # Start with nodes that have no dependencies
        for node_id, degree in in_degree.items():
            if degree == 0:
                queue.append(node_id)

        while queue:
            current = queue.pop(0)
            result.append(current)

            # Reduce in-degree of dependents
            if current in self.nodes:
                for dependent in self.nodes[current].dependents:
                    if dependent in in_degree:
                        in_degree[dependent] -= 1
                        if in_degree[dependent] == 0:
                            queue.append(dependent)

        # Check for cycles
        if len(result) != len(self.nodes):
            raise ConstraintError("Constraint graph contains cycles (loops)")

        return result

    def detect_over_constraints(self) -> List[str]:
        """Detect potentially over-constrained elements."""
        over_constrained = []

        for node_id, node in self.nodes.items():
            # Count constraints per element
            constraint_count = len(node.constraints)

            # Heuristic: more than 4 constraints per element may be over-constrained
            # (increased from 2 to allow for complex shapes like rectangles)
            if constraint_count > 4:
                over_constrained.append(node_id)

        return over_constrained

    def validate_constraints(self) -> None:
        """Validate all constraints. Raises ConstraintError if invalid."""
        # Check for missing elements
        for constraint in self.constraints:
            affected = constraint.get_affected_elements()
            missing = [eid for eid in affected if eid not in self.nodes]
            if missing:
                raise ConstraintError(f"Constraint {constraint.id} references missing elements: {missing}")

        # Check for conflicting constraints
        for node_id, node in self.nodes.items():
            constraint_types = [c.type for c in node.constraints]

            # Conflicting constraints
            conflicts = [
                (["horizontal", "vertical"], "Wall cannot be both horizontal and vertical"),
                (["parallel", "perpendicular"], "Wall cannot be both parallel and perpendicular to same reference"),
            ]

            for conflict_types, message in conflicts:
                if all(ct in constraint_types for ct in conflict_types):
                    raise ConstraintError(f"Conflicting constraints on {node_id}: {message}")


class ConstraintSolver:
    """Advanced constraint solver with graph-based solving."""

    def __init__(self):
        self.graph = ConstraintGraph()
        self.max_iterations = 10
        self.tolerance = 0.01

    def add_node(self, element_id: str, element_type: str, params: Dict[str, Any]) -> None:
        """Add geometric element to solver."""
        node = ConstraintNode(element_id, element_type, params)
        self.graph.add_node(node)

    def add_constraint(self, constraint: Constraint) -> None:
        """Add constraint to solver."""
        self.graph.add_constraint(constraint)

    def remove_constraint(self, constraint_id: str) -> bool:
        """Remove constraint. Returns True if removed."""
        return self.graph.remove_constraint(constraint_id)

    def solve(self) -> Dict[str, Dict[str, Any]]:
        """Solve all constraints. Returns updated element parameters."""
        try:
            # Validate constraints
            self.graph.validate_constraints()

            # Detect over-constraints
            over_constrained = self.graph.detect_over_constraints()
            if over_constrained:
                raise ConstraintError(f"Over-constrained elements detected: {over_constrained}")

            # Iterative solving approach (more robust than topological for mutual constraints)
            current_nodes = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                           for k, v in self.graph.nodes.items()}

            max_iterations = 20  # Increased for complex constraint networks
            tolerance = 0.001

            for iteration in range(max_iterations):
                all_satisfied = True
                changed = False

                # Apply each constraint in sequence
                for constraint in self.graph.constraints:
                    if not constraint.is_satisfied(current_nodes, tolerance):
                        all_satisfied = False
                        new_nodes = constraint.apply(current_nodes)
                        if new_nodes != current_nodes:
                            changed = True
                            current_nodes = new_nodes

                # Check for convergence
                if all_satisfied or not changed:
                    break

            # Final check - ensure all constraints are satisfied
            unsatisfied = []
            for constraint in self.graph.constraints:
                if not constraint.is_satisfied(current_nodes, tolerance):
                    unsatisfied.append(constraint.id)

            if unsatisfied:
                raise ConstraintError(f"Could not satisfy constraints after {max_iterations} iterations: {unsatisfied}")

            # Return updated parameters
            return {node_id: node.params for node_id, node in current_nodes.items()}

        except ConstraintError:
            raise
        except Exception as e:
            raise ConstraintError(f"Constraint solving failed: {str(e)}")

    def check_satisfaction(self) -> Dict[str, bool]:
        """Check which constraints are satisfied."""
        current_nodes = {k: ConstraintNode(v.element_id, v.element_type, v.params.copy())
                       for k, v in self.graph.nodes.items()}

        return {
            constraint.id: constraint.is_satisfied(current_nodes, self.tolerance)
            for constraint in self.graph.constraints
        }

    def get_constraint_info(self) -> Dict[str, Any]:
        """Get information about current constraints."""
        return {
            "constraints": [
                {
                    "id": c.id,
                    "type": c.type,
                    "params": c.params,
                    "affected_elements": c.get_affected_elements()
                }
                for c in self.graph.constraints
            ],
            "nodes": [
                {
                    "element_id": n.element_id,
                    "element_type": n.element_type,
                    "constraints": [c.id for c in n.constraints]
                }
                for n in self.graph.nodes.values()
            ],
            "over_constrained": self.graph.detect_over_constraints()
        }


def create_constraint(constraint_type: str, **params) -> Constraint:
    """Factory function to create constraints."""
    normalized = str(constraint_type or "").strip().lower()
    if normalized == "parallel":
        return ParallelConstraint(**params)
    elif normalized == "perpendicular":
        return PerpendicularConstraint(**params)
    elif normalized in {"align", "aligned", "alignment"}:
        return AlignConstraint(**params)
    elif normalized == "colinear":
        return ColinearConstraint(**params)
    elif normalized in {"coincident", "join"}:
        return CoincidentConstraint(**params)
    elif normalized == "offset":
        return OffsetConstraint(**params)
    elif normalized in {"lock", "locked"}:
        return LockConstraint(**params)
    elif normalized in {"equal_length", "equal"}:
        return EqualLengthConstraint(**params)
    elif normalized in {"fixed_length", "fixed"}:
        return FixedLengthConstraint(**params)
    elif normalized == "horizontal":
        return HorizontalConstraint(**params)
    elif normalized == "vertical":
        return VerticalConstraint(**params)
    else:
        raise ValueError(f"Unknown constraint type: {constraint_type}")

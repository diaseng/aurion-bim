"""Constraint solver for parametric geometry.

Supports basic constraints:
  - parallel: Two edges are parallel
  - perpendicular: Two edges are perpendicular
  - equal_length: Two edges have equal length
"""

from typing import List, Dict, Any, Tuple, Optional
import math


class Constraint:
    """Base constraint class."""
    
    def __init__(self, constraint_type: str, params: Dict[str, Any]):
        """Initialize constraint.
        
        Args:
            constraint_type: 'parallel', 'perpendicular', 'equal_length'
            params: Type-specific parameters (wall_id_1, wall_id_2, etc)
        """
        self.type = constraint_type
        self.params = params
    
    def is_satisfied(self, walls: Dict[str, dict]) -> bool:
        """Check if constraint is currently satisfied."""
        raise NotImplementedError
    
    def apply(self, walls: Dict[str, dict]) -> Dict[str, dict]:
        """Apply constraint (modify walls to satisfy it).
        
        Returns modified walls dict.
        """
        raise NotImplementedError


class ParallelConstraint(Constraint):
    """Two walls are parallel."""
    
    def __init__(self, wall_id_1: str, wall_id_2: str):
        """Args: wall_id_1, wall_id_2 - IDs of walls that should be parallel."""
        super().__init__("parallel", {"wall_id_1": wall_id_1, "wall_id_2": wall_id_2})
    
    def is_satisfied(self, walls: Dict[str, dict], tol: float = 0.01) -> bool:
        """Check if walls are parallel (within tolerance)."""
        w1_id = self.params["wall_id_1"]
        w2_id = self.params["wall_id_2"]
        
        if w1_id not in walls or w2_id not in walls:
            return False
        
        w1 = walls[w1_id]
        w2 = walls[w2_id]
        
        # Get direction vectors
        dx1 = float(w1.get("x2", 0)) - float(w1.get("x1", 0))
        dy1 = float(w1.get("y2", 0)) - float(w1.get("y1", 0))
        dx2 = float(w2.get("x2", 0)) - float(w2.get("x1", 0))
        dy2 = float(w2.get("y2", 0)) - float(w2.get("y1", 0))
        
        # Normalize
        len1 = math.sqrt(dx1**2 + dy1**2)
        len2 = math.sqrt(dx2**2 + dy2**2)
        
        if len1 < 1e-6 or len2 < 1e-6:
            return False
        
        # Cross product should be ~0 for parallel lines
        cross = abs(dx1 * dy2 - dy1 * dx2) / (len1 * len2)
        return cross < tol
    
    def apply(self, walls: Dict[str, dict]) -> Dict[str, dict]:
        """Make wall_2 parallel to wall_1 (rotate wall_2)."""
        w1_id = self.params["wall_id_1"]
        w2_id = self.params["wall_id_2"]
        
        if w1_id not in walls or w2_id not in walls:
            return walls
        
        result = {k: dict(v) for k, v in walls.items()}  # Deep copy
        
        w1 = result[w1_id]
        w2 = result[w2_id]
        
        # Get direction of wall 1
        dx1 = float(w1.get("x2", 0)) - float(w1.get("x1", 0))
        dy1 = float(w1.get("y2", 0)) - float(w1.get("y1", 0))
        
        # Get length of wall 2
        dx2 = float(w2.get("x2", 0)) - float(w2.get("x1", 0))
        dy2 = float(w2.get("y2", 0)) - float(w2.get("y1", 0))
        len2 = math.sqrt(dx2**2 + dy2**2)
        
        # Normalize direction 1
        len1 = math.sqrt(dx1**2 + dy1**2)
        if len1 > 1e-6:
            dx1_norm = dx1 / len1
            dy1_norm = dy1 / len1
            
            # Apply direction to wall 2
            x2_start = float(w2.get("x1", 0))
            y2_start = float(w2.get("y1", 0))
            x2_end = x2_start + dx1_norm * len2
            y2_end = y2_start + dy1_norm * len2
            
            result[w2_id]["x2"] = round(x2_end, 6)
            result[w2_id]["y2"] = round(y2_end, 6)
        
        return result


class PerpendicularConstraint(Constraint):
    """Two walls are perpendicular."""
    
    def __init__(self, wall_id_1: str, wall_id_2: str):
        """Args: wall_id_1, wall_id_2 - IDs of walls that should be perpendicular."""
        super().__init__("perpendicular", {"wall_id_1": wall_id_1, "wall_id_2": wall_id_2})
    
    def is_satisfied(self, walls: Dict[str, dict], tol: float = 0.01) -> bool:
        """Check if walls are perpendicular (within tolerance)."""
        w1_id = self.params["wall_id_1"]
        w2_id = self.params["wall_id_2"]
        
        if w1_id not in walls or w2_id not in walls:
            return False
        
        w1 = walls[w1_id]
        w2 = walls[w2_id]
        
        # Get direction vectors
        dx1 = float(w1.get("x2", 0)) - float(w1.get("x1", 0))
        dy1 = float(w1.get("y2", 0)) - float(w1.get("y1", 0))
        dx2 = float(w2.get("x2", 0)) - float(w2.get("x1", 0))
        dy2 = float(w2.get("y2", 0)) - float(w2.get("y1", 0))
        
        # Normalize
        len1 = math.sqrt(dx1**2 + dy1**2)
        len2 = math.sqrt(dx2**2 + dy2**2)
        
        if len1 < 1e-6 or len2 < 1e-6:
            return False
        
        # Dot product should be ~0 for perpendicular lines
        dot = abs(dx1 * dx2 + dy1 * dy2) / (len1 * len2)
        return dot < tol
    
    def apply(self, walls: Dict[str, dict]) -> Dict[str, dict]:
        """Make wall_2 perpendicular to wall_1 (rotate wall_2)."""
        w1_id = self.params["wall_id_1"]
        w2_id = self.params["wall_id_2"]
        
        if w1_id not in walls or w2_id not in walls:
            return walls
        
        result = {k: dict(v) for k, v in walls.items()}  # Deep copy
        
        w1 = result[w1_id]
        w2 = result[w2_id]
        
        # Get direction of wall 1
        dx1 = float(w1.get("x2", 0)) - float(w1.get("x1", 0))
        dy1 = float(w1.get("y2", 0)) - float(w1.get("y1", 0))
        
        # Get length of wall 2
        dx2 = float(w2.get("x2", 0)) - float(w2.get("x1", 0))
        dy2 = float(w2.get("y2", 0)) - float(w2.get("y1", 0))
        len2 = math.sqrt(dx2**2 + dy2**2)
        
        # Perpendicular direction (rotate 90 degrees)
        len1 = math.sqrt(dx1**2 + dy1**2)
        if len1 > 1e-6:
            # Rotate 90 degrees counter-clockwise: (dx, dy) -> (-dy, dx)
            dx_perp = -dy1 / len1
            dy_perp = dx1 / len1
            
            # Apply direction to wall 2
            x2_start = float(w2.get("x1", 0))
            y2_start = float(w2.get("y1", 0))
            x2_end = x2_start + dx_perp * len2
            y2_end = y2_start + dy_perp * len2
            
            result[w2_id]["x2"] = round(x2_end, 6)
            result[w2_id]["y2"] = round(y2_end, 6)
        
        return result


class EqualLengthConstraint(Constraint):
    """Two walls have equal length."""
    
    def __init__(self, wall_id_1: str, wall_id_2: str):
        """Args: wall_id_1, wall_id_2 - IDs of walls that should have equal length."""
        super().__init__("equal_length", {"wall_id_1": wall_id_1, "wall_id_2": wall_id_2})
    
    def is_satisfied(self, walls: Dict[str, dict], tol: float = 0.01) -> bool:
        """Check if walls have equal length (within tolerance)."""
        w1_id = self.params["wall_id_1"]
        w2_id = self.params["wall_id_2"]
        
        if w1_id not in walls or w2_id not in walls:
            return False
        
        w1 = walls[w1_id]
        w2 = walls[w2_id]
        
        len1 = _wall_length(w1)
        len2 = _wall_length(w2)
        
        return abs(len1 - len2) < tol
    
    def apply(self, walls: Dict[str, dict]) -> Dict[str, dict]:
        """Make wall_2 same length as wall_1."""
        w1_id = self.params["wall_id_1"]
        w2_id = self.params["wall_id_2"]
        
        if w1_id not in walls or w2_id not in walls:
            return walls
        
        result = {k: dict(v) for k, v in walls.items()}  # Deep copy
        
        w1 = result[w1_id]
        w2 = result[w2_id]
        
        len1 = _wall_length(w1)
        len2 = _wall_length(w2)
        
        if len2 > 1e-6:
            # Scale wall 2 to match length of wall 1
            dx2 = float(w2.get("x2", 0)) - float(w2.get("x1", 0))
            dy2 = float(w2.get("y2", 0)) - float(w2.get("y1", 0))
            
            scale = len1 / len2
            x2_start = float(w2.get("x1", 0))
            y2_start = float(w2.get("y1", 0))
            
            result[w2_id]["x2"] = round(x2_start + dx2 * scale, 6)
            result[w2_id]["y2"] = round(y2_start + dy2 * scale, 6)
        
        return result


class ConstraintSolver:
    """Simple constraint solver."""
    
    def __init__(self, constraints: List[Constraint] = None):
        """Initialize solver.
        
        Args:
            constraints: List of Constraint objects
        """
        self.constraints = constraints or []
    
    def add_constraint(self, constraint: Constraint) -> None:
        """Add a constraint to the solver."""
        self.constraints.append(constraint)
    
    def solve(self, walls: Dict[str, dict], max_iterations: int = 10) -> Dict[str, dict]:
        """Iteratively apply constraints until satisfied or max iterations reached.
        
        Args:
            walls: Dict of {wall_id: wall_dict}
            max_iterations: Max solver iterations (default 10)
        
        Returns:
            Modified walls dict
        """
        result = {k: dict(v) for k, v in walls.items()}
        
        for iteration in range(max_iterations):
            all_satisfied = True
            
            for constraint in self.constraints:
                if not constraint.is_satisfied(result):
                    all_satisfied = False
                    result = constraint.apply(result)
            
            if all_satisfied:
                break
        
        return result
    
    def check_satisfaction(self, walls: Dict[str, dict]) -> Dict[str, bool]:
        """Check which constraints are satisfied.
        
        Returns:
            Dict mapping constraint index to satisfaction status
        """
        return {
            i: constraint.is_satisfied(walls)
            for i, constraint in enumerate(self.constraints)
        }


def _wall_length(wall: dict) -> float:
    """Compute wall length from coordinates."""
    x1 = float(wall.get("x1", 0))
    y1 = float(wall.get("y1", 0))
    x2 = float(wall.get("x2", 0))
    y2 = float(wall.get("y2", 0))
    
    dx = x2 - x1
    dy = y2 - y1
    return math.sqrt(dx * dx + dy * dy)

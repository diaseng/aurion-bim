from typing import Dict, Any

class Gizmo:
    def __init__(self, element_id: str, gizmo_type: str):
        self.element_id = element_id
        self.gizmo_type = gizmo_type


def create_gizmo(element: Dict[str, Any], gizmo_type: str) -> Gizmo:
    return Gizmo(element["id"], gizmo_type)


def apply_translation(element: Dict[str, Any], vector: Dict[str, float]) -> None:
    if "position" in element:
        element["position"]["x"] += vector.get("x", 0)
        element["position"]["y"] += vector.get("y", 0)
        element["position"]["z"] += vector.get("z", 0)
    else:
        element["position"] = vector.copy()
    # apply constraints, recompute geometry, sync delta (stub)


def apply_rotation(element: Dict[str, Any], angle: float) -> None:
    element["rotation"] = element.get("rotation", 0) + angle
    # apply constraints, recompute geometry, sync delta (stub)


def apply_scale(element: Dict[str, Any], factor: float) -> None:
    element["scale"] = element.get("scale", 1) * factor
    # apply constraints, recompute geometry, sync delta (stub)

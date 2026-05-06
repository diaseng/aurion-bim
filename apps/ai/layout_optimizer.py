from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, List, Tuple

from apps.core.project_model import get_project


def _as_object(value: Any, field_name: str) -> Dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    raise ValueError(f"{field_name} must be an object")


def _as_rooms(value: Any) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return list(value)
    raise ValueError("layout.rooms must be a list")


def _normalize_room(room: Any, index: int, constraints: Dict[str, Any]) -> Dict[str, Any]:
    if isinstance(room, dict):
        room_type = str(room.get("type") or room.get("name") or f"room_{index + 1}").strip()
        room_type = room_type or f"room_{index + 1}"
        area_value = room.get("area")
        if area_value is None:
            area_value = constraints.get(f"min_{room_type}", 12.0)
        try:
            area = float(area_value)
        except (TypeError, ValueError):
            area = 12.0

        normalized = dict(room)
        normalized["type"] = room_type
        normalized["area"] = round(max(area, 1.0), 2)
        normalized["optimized_index"] = index
        return normalized

    room_type = str(room).strip() or f"room_{index + 1}"
    area_value = constraints.get(f"min_{room_type}", 12.0)
    try:
        area = float(area_value)
    except (TypeError, ValueError):
        area = 12.0

    return {
        "type": room_type,
        "area": round(max(area, 1.0), 2),
        "optimized_index": index,
    }


def _normalize_request(raw_payload: Dict[str, Any]) -> Dict[str, Any]:
    payload = dict(raw_payload)

    if "layout" in payload:
        layout = deepcopy(payload["layout"])
        if not isinstance(layout, dict):
            raise ValueError("layout must be an object")
    else:
        # Legacy style: payload itself is a layout object.
        layout = deepcopy(payload)

    constraints = _as_object(payload.get("constraints") or payload.get("rules"), "constraints")
    goals = _as_object(payload.get("goals") or payload.get("objectives"), "goals")
    project_id = str(payload.get("project_id") or layout.get("project_id") or "").strip() or "UNKNOWN"

    rooms = _as_rooms(layout.get("rooms"))
    normalized_rooms = [
        _normalize_room(room, index, constraints)
        for index, room in enumerate(rooms)
    ]

    normalized_layout = dict(layout)
    normalized_layout["rooms"] = normalized_rooms
    normalized_layout["project_id"] = project_id

    return {
        "project_id": project_id,
        "layout": normalized_layout,
        "constraints": constraints,
        "goals": goals,
    }


def score_layout(
    layout: Dict[str, Any],
    constraints: Dict[str, Any] | None = None,
    goals: Dict[str, Any] | None = None,
) -> float:
    constraints = constraints or {}
    goals = goals or {}
    rooms = layout.get("rooms") if isinstance(layout, dict) else []
    if not isinstance(rooms, list):
        return 0.0

    room_count = len(rooms)
    score = 0.5
    score += min(0.2, room_count * 0.03)

    satisfied = 0
    expected = 0
    for key, value in constraints.items():
        if not str(key).startswith("min_"):
            continue
        expected += 1
        room_type = str(key)[4:]
        try:
            threshold = float(value)
        except (TypeError, ValueError):
            continue
        found = any(
            str(room.get("type", "")).strip() == room_type and float(room.get("area", 0.0)) >= threshold
            for room in rooms
            if isinstance(room, dict)
        )
        if found:
            satisfied += 1

    if expected > 0:
        score += min(0.2, (satisfied / expected) * 0.2)

    score += min(0.1, len(goals) * 0.02)
    return round(max(0.0, min(1.0, score)), 3)


def optimize_floorplan(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Canonical contract:
      input  -> {project_id, layout, constraints, goals}
      output -> {status, layout, score, warnings}

    Legacy support:
    - accepts raw layout payload without wrapper
    - mirrors layout fields on top-level result for old consumers
    """

    if not isinstance(payload, dict):
        raise ValueError("layout optimizer payload must be an object")

    normalized = _normalize_request(payload)
    project_id = normalized["project_id"]
    layout = normalized["layout"]
    constraints = normalized["constraints"]
    goals = normalized["goals"]

    warnings: List[str] = []
    rooms = layout.get("rooms", [])
    if not rooms:
        warnings.append("No rooms provided in layout. Nothing to optimize.")
    if project_id != "UNKNOWN":
        try:
            if get_project(project_id) is None:
                warnings.append(f"Project '{project_id}' not found in project model.")
        except Exception:
            warnings.append("Project lookup unavailable while optimizing layout.")

    # Deterministic and minimal "optimization": keep order, stamp room optimization index.
    optimized_rooms = []
    for index, room in enumerate(rooms):
        optimized_room = dict(room)
        optimized_room["optimized_index"] = index
        optimized_rooms.append(optimized_room)

    optimized_layout = dict(layout)
    optimized_layout["rooms"] = optimized_rooms

    score = score_layout(optimized_layout, constraints=constraints, goals=goals)
    result: Dict[str, Any] = {
        "status": "optimized",
        "project_id": project_id,
        "layout": optimized_layout,
        "score": score,
        "warnings": warnings,
    }

    # Legacy view: expose layout keys at top-level too.
    for key, value in optimized_layout.items():
        if key not in result:
            result[key] = value

    return result


def optimize_layout(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Alias for canonical optimizer contract."""
    return optimize_floorplan(payload)

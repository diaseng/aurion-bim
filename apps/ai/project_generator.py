from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional

from apps.core.project_model import get_project


class ProjectRequest:
    """
    Legacy-compatible request object used by historical tests/callers.

    Existing positional signature is preserved:
      ProjectRequest(site_area, floors, rooms)
    """

    def __init__(
        self,
        site_area: float,
        floors: int,
        rooms: List[str],
        project_type: str = "generic",
        constraints: Optional[Dict[str, Any]] = None,
        requirements: Optional[Dict[str, Any]] = None,
        project_id: Optional[str] = None,
    ):
        self.site_area = site_area
        self.floors = floors
        self.rooms = rooms
        self.project_type = project_type
        self.constraints = constraints or {}
        self.requirements = requirements or {}
        self.project_id = project_id


def _as_object(value: Any, field_name: str) -> Dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    raise ValueError(f"{field_name} must be an object")


def _normalize_rooms(value: Any) -> List[str]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError("requirements.rooms must be a list")

    normalized: List[str] = []
    for item in value:
        text = str(item).strip()
        if text:
            normalized.append(text)
    return normalized


def _to_positive_float(value: Any, field_name: str, default: float) -> float:
    if value in (None, ""):
        return default
    try:
        parsed = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be numeric") from exc
    if parsed <= 0:
        return default
    return round(parsed, 2)


def _to_positive_int(value: Any, field_name: str, default: int) -> int:
    if value in (None, ""):
        return default
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be an integer") from exc
    if parsed <= 0:
        return default
    return parsed


def _normalize_request(raw_request: Any) -> Dict[str, Any]:
    if isinstance(raw_request, ProjectRequest):
        project_type = str(raw_request.project_type or "generic").strip() or "generic"
        constraints = _as_object(raw_request.constraints, "constraints")
        requirements = _as_object(raw_request.requirements, "requirements")
        requirements.setdefault("site_area", raw_request.site_area)
        requirements.setdefault("floors", raw_request.floors)
        requirements.setdefault("rooms", raw_request.rooms)
        project_id = str(raw_request.project_id or "").strip() or None
    elif isinstance(raw_request, dict):
        payload = dict(raw_request)
        project_type = str(
            payload.get("project_type")
            or payload.get("type")
            or payload.get("project_kind")
            or "generic"
        ).strip() or "generic"
        constraints = _as_object(
            payload.get("constraints") or payload.get("rules"),
            "constraints",
        )
        requirements = _as_object(
            payload.get("requirements") or payload.get("reqs"),
            "requirements",
        )

        # Accept legacy top-level aliases without breaking old callers.
        if "site_area" in payload and "site_area" not in requirements:
            requirements["site_area"] = payload["site_area"]
        if "floors" in payload and "floors" not in requirements:
            requirements["floors"] = payload["floors"]
        if "rooms" in payload and "rooms" not in requirements:
            requirements["rooms"] = payload["rooms"]

        project_id = str(
            payload.get("project_id")
            or payload.get("id")
            or requirements.get("project_id")
            or ""
        ).strip() or None
    else:
        raise ValueError("project generator payload must be ProjectRequest or object")

    rooms = _normalize_rooms(requirements.get("rooms"))
    if not rooms:
        rooms = ["multiuse"]

    floors = _to_positive_int(requirements.get("floors"), "requirements.floors", 1)
    default_area = float(max(60.0, len(rooms) * 20.0))
    site_area = _to_positive_float(
        requirements.get("site_area"),
        "requirements.site_area",
        default_area,
    )

    return {
        "project_type": project_type,
        "constraints": constraints,
        "requirements": {
            "site_area": site_area,
            "floors": floors,
            "rooms": rooms,
        },
        "project_id": project_id,
    }


def _estimate_elements(rooms: List[str], floors: int) -> int:
    # Keep previous estimate logic compatible and deterministic.
    return len(rooms) * floors * 6


def _build_room_targets(
    rooms: List[str],
    constraints: Dict[str, Any],
    area_per_room: float,
) -> List[Dict[str, Any]]:
    targets: List[Dict[str, Any]] = []
    for index, room_type in enumerate(rooms):
        min_key = f"min_{room_type}"
        min_area = _to_positive_float(constraints.get(min_key), min_key, area_per_room)
        targets.append(
            {
                "index": index,
                "type": room_type,
                "target_area": min_area,
            }
        )
    return targets


def _project_exists(project_id: Optional[str]) -> bool:
    if not project_id:
        return False
    try:
        return get_project(project_id) is not None
    except Exception:
        return False


def _build_seed(normalized: Dict[str, Any]) -> str:
    fingerprint = json.dumps(normalized, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(fingerprint.encode("utf-8")).hexdigest()[:12]


def generate_project(request: Any) -> Dict[str, Any]:
    """
    Canonical contract:
    input  -> {project_type, constraints, requirements}
    output -> {status, proposal, warnings}

    Compatibility fields are preserved:
    - project_id
    - elements_created
    """

    normalized = _normalize_request(request)
    project_type = normalized["project_type"]
    constraints = normalized["constraints"]
    requirements = normalized["requirements"]
    requested_project_id = normalized["project_id"]

    rooms = requirements["rooms"]
    floors = requirements["floors"]
    site_area = requirements["site_area"]

    warnings: List[str] = []
    if rooms == ["multiuse"]:
        warnings.append("No rooms provided. Using default single multiuse room.")
    if not requested_project_id:
        warnings.append("project_id not provided. Using deterministic fallback AUTO001.")

    seed = _build_seed(normalized)
    gross_area = round(site_area * floors, 2)
    area_per_room = round(max(site_area / max(len(rooms), 1), 1.0), 2)
    elements_estimate = _estimate_elements(rooms, floors)
    project_id = requested_project_id or "AUTO001"

    proposal: Dict[str, Any] = {
        "project_id": project_id,
        "project_type": project_type,
        "site_area": site_area,
        "floors": floors,
        "rooms": rooms,
        "estimated_gross_area": gross_area,
        "elements_estimate": elements_estimate,
        "layout_seed": seed,
        "room_targets": _build_room_targets(rooms, constraints, area_per_room),
        "project_exists": _project_exists(project_id),
    }

    return {
        "status": "generated",
        "proposal": proposal,
        "warnings": warnings,
        # Legacy compatibility:
        "project_id": project_id,
        "elements_created": elements_estimate,
    }

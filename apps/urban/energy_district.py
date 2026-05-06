from __future__ import annotations

from typing import Any, Dict, List

from apps.core.project_model import project_exists


def _to_positive_float(value: Any, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    if parsed <= 0:
        return default
    return round(parsed, 3)


def _usage_intensity(usage: Any) -> float:
    usage_name = str(usage or "").strip().lower()
    if usage_name in {"residential", "housing"}:
        return 90.0
    if usage_name in {"commercial", "office"}:
        return 130.0
    if usage_name in {"mixed", "mixed_use"}:
        return 110.0
    return 100.0


def simulate_energy_district(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Canonical contract:
      input  -> {project_id, buildings}
      output -> {energy_demand, peak_load, warnings}
    """

    if not isinstance(payload, dict):
        raise ValueError("energy district payload must be an object")

    project_id = str(payload.get("project_id") or "").strip()
    if not project_id:
        raise ValueError("project_id is required")

    buildings = payload.get("buildings")
    if buildings is None:
        buildings = []
    if not isinstance(buildings, list):
        raise ValueError("buildings must be a list")

    warnings: List[str] = []
    if not buildings:
        warnings.append("No buildings provided. Returning zero-demand fallback.")

    project_known = False
    try:
        project_known = project_exists(project_id)
    except Exception:
        warnings.append("project lookup unavailable while computing district energy.")

    if not project_known:
        warnings.append(f"Project '{project_id}' not found in project model.")

    total_demand = 0.0
    for index, building in enumerate(buildings):
        if isinstance(building, dict):
            floor_area = _to_positive_float(
                building.get("floor_area", building.get("area")),
                100.0,
            )
            intensity = _to_positive_float(
                building.get("energy_intensity"),
                _usage_intensity(building.get("usage")),
            )
        else:
            floor_area = 100.0
            intensity = 100.0
            warnings.append(f"Building at index {index} is not an object. Using safe defaults.")

        total_demand += floor_area * intensity

    energy_demand = round(total_demand, 3)
    peak_load = round(energy_demand * 0.2, 3)

    return {
        "energy_demand": energy_demand,
        "peak_load": peak_load,
        "warnings": warnings,
    }


def district_energy_balance(block: Dict[str, Any]) -> float:
    # Legacy deterministic compatibility behavior.
    buildings = []
    if isinstance(block, dict) and isinstance(block.get("buildings"), list):
        buildings = block["buildings"]
    return float(sum(100 for _ in buildings))


def district_cooling_load(block: Dict[str, Any]) -> float:
    # Legacy deterministic compatibility behavior.
    buildings = []
    if isinstance(block, dict) and isinstance(block.get("buildings"), list):
        buildings = block["buildings"]
    return float(len(buildings) * 5000)

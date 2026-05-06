from __future__ import annotations

from typing import Any, Dict, List


def _as_object(value: Any, field_name: str) -> Dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    raise ValueError(f"{field_name} must be an object")


def _extract_plots(city_model: Dict[str, Any]) -> List[Any]:
    plots = city_model.get("plots")
    if isinstance(plots, list):
        return list(plots)
    geometry = city_model.get("geometry")
    if isinstance(geometry, dict) and isinstance(geometry.get("plots"), list):
        return list(geometry["plots"])
    return []


def _extract_buildings(city_model: Dict[str, Any]) -> List[Any]:
    buildings = city_model.get("buildings")
    if isinstance(buildings, list):
        return list(buildings)
    geometry = city_model.get("geometry")
    if isinstance(geometry, dict) and isinstance(geometry.get("buildings"), list):
        return list(geometry["buildings"])
    return []


def _to_positive_float(value: Any, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    if parsed <= 0:
        return default
    return float(parsed)


def _estimate_site_area(city_model: Dict[str, Any], plots: List[Any]) -> float:
    geometry = city_model.get("geometry")
    if isinstance(geometry, dict):
        site_area = geometry.get("site_area")
        if site_area not in (None, ""):
            return _to_positive_float(site_area, max(100.0, len(plots) * 100.0))

    total_plot_area = 0.0
    for plot in plots:
        if isinstance(plot, dict):
            total_plot_area += _to_positive_float(plot.get("area"), 100.0)
        else:
            total_plot_area += 100.0

    return max(100.0, total_plot_area)


def _estimate_floor_area(buildings: List[Any]) -> float:
    total_floor_area = 0.0
    for building in buildings:
        if isinstance(building, dict):
            area = building.get("floor_area", building.get("area"))
            total_floor_area += _to_positive_float(area, 120.0)
        else:
            total_floor_area += 120.0
    return total_floor_area


def compute_urban_metrics(payload: Dict[str, Any]) -> Dict[str, float]:
    """
    Canonical contract:
      input  -> {project_id, city_model}
      output -> {density, floor_area_ratio, open_space_ratio}
    """

    if not isinstance(payload, dict):
        raise ValueError("urban metrics payload must be an object")

    project_id = str(payload.get("project_id") or "").strip()
    if not project_id:
        raise ValueError("project_id is required")

    city_model = _as_object(payload.get("city_model"), "city_model")
    plots = _extract_plots(city_model)
    buildings = _extract_buildings(city_model)

    plot_count = len(plots)
    building_count = len(buildings)
    site_area = _estimate_site_area(city_model, plots)
    floor_area = _estimate_floor_area(buildings)
    footprint_area = floor_area * 0.4

    density = round(building_count / max(plot_count, 1), 3)
    floor_area_ratio = round(floor_area / max(site_area, 1.0), 3)
    open_space_ratio = round(max(0.0, min(1.0, (site_area - footprint_area) / max(site_area, 1.0))), 3)

    return {
        "density": density,
        "floor_area_ratio": floor_area_ratio,
        "open_space_ratio": open_space_ratio,
    }


def compute_density(block: Dict[str, Any]) -> float:
    # Legacy contract used by existing plugin stubs/tests.
    if not isinstance(block, dict):
        raise ValueError("block must be an object")

    buildings = _extract_buildings(block)
    plots = _extract_plots(block)
    return len(buildings) / max(1, len(plots))


def compute_solar_access(block: Dict[str, Any]) -> float:
    # Legacy deterministic placeholder kept for backward compatibility.
    return 0.8


def compute_walkability(block: Dict[str, Any]) -> float:
    # Legacy deterministic placeholder kept for backward compatibility.
    return 0.7

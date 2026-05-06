from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List

from apps.core.project_model import project_exists


@dataclass
class CityBlock:
    plots: List[Any]
    buildings: List[Any]


def _as_object(value: Any, field_name: str) -> Dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return dict(value)
    raise ValueError(f"{field_name} must be an object")


def _as_list(value: Any, field_name: str) -> List[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return list(value)
    raise ValueError(f"{field_name} must be a list")


def _to_positive_float(value: Any, default: float) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    if parsed <= 0:
        return default
    return round(parsed, 3)


def _normalize_plot(plot: Any, index: int) -> Dict[str, Any]:
    if isinstance(plot, dict):
        normalized = dict(plot)
        normalized.setdefault("id", f"P{index + 1}")
        normalized["area"] = _to_positive_float(normalized.get("area"), 100.0)
        return normalized
    return {"id": str(plot).strip() or f"P{index + 1}", "area": 100.0}


def _normalize_building(building: Any, index: int) -> Dict[str, Any]:
    if isinstance(building, dict):
        normalized = dict(building)
        normalized.setdefault("id", f"B{index + 1}")
        area = normalized.get("floor_area", normalized.get("area"))
        normalized["floor_area"] = _to_positive_float(area, 120.0)
        return normalized
    return {"id": str(building).strip() or f"B{index + 1}", "floor_area": 120.0}


def _extract_geometry_lists(geometry: Dict[str, Any], payload: Dict[str, Any]) -> tuple[List[Any], List[Any]]:
    plots_raw = geometry.get("plots")
    if plots_raw is None:
        plots_raw = payload.get("plots")
    buildings_raw = geometry.get("buildings")
    if buildings_raw is None:
        buildings_raw = payload.get("buildings")
    return _as_list(plots_raw, "geometry.plots"), _as_list(buildings_raw, "geometry.buildings")


def generate_city_model(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Canonical contract:
      input  -> {project_id, geometry, metadata}
      output -> {status, city_model, warnings}
    """

    if not isinstance(payload, dict):
        raise ValueError("city model payload must be an object")

    project_id = str(payload.get("project_id") or payload.get("id") or "").strip()
    if not project_id:
        raise ValueError("project_id is required")

    geometry = _as_object(payload.get("geometry"), "geometry")
    metadata = _as_object(payload.get("metadata"), "metadata")

    warnings: List[str] = []
    if not geometry:
        warnings.append("geometry is empty. Using safe defaults.")

    plots_raw, buildings_raw = _extract_geometry_lists(geometry, payload)
    if not plots_raw:
        warnings.append("No plots provided. Generated a safe default plot.")
        plots_raw = [{"id": "P1", "area": 400.0}]
    if not buildings_raw:
        warnings.append("No buildings provided. Generated a safe default building.")
        buildings_raw = [{"id": "B1", "floor_area": 240.0, "usage": "mixed"}]
    normalized_plots = [_normalize_plot(plot, index) for index, plot in enumerate(plots_raw)]
    normalized_buildings = [
        _normalize_building(building, index)
        for index, building in enumerate(buildings_raw)
    ]

    default_site_area = float(max(len(normalized_plots), 1) * 100.0)
    site_area = _to_positive_float(
        geometry.get("site_area", metadata.get("site_area")),
        default_site_area,
    )

    project_known = False
    try:
        project_known = project_exists(project_id)
    except Exception:
        warnings.append("project lookup unavailable while generating city model.")

    if not project_known:
        warnings.append(f"Project '{project_id}' not found in project model.")

    city_model_metadata = dict(metadata)
    city_model_metadata["project_exists"] = project_known
    city_model_metadata["plot_count"] = len(normalized_plots)
    city_model_metadata["building_count"] = len(normalized_buildings)

    city_model = {
        "project_id": project_id,
        "geometry": {
            "plots": normalized_plots,
            "buildings": normalized_buildings,
            "site_area": site_area,
        },
        "metadata": city_model_metadata,
        # Legacy-friendly mirrors
        "plots": normalized_plots,
        "buildings": normalized_buildings,
    }

    return {
        "status": "generated",
        "city_model": city_model,
        "warnings": warnings,
    }


def generate_city_block(data: Dict[str, Any]) -> CityBlock:
    """
    Legacy compatibility wrapper used by existing plugin stubs/tests.
    """

    if not isinstance(data, dict):
        raise ValueError("city block payload must be an object")

    geometry = data.get("geometry")
    if isinstance(geometry, dict):
        plots = geometry.get("plots", data.get("plots", [1, 2, 3]))
        buildings = geometry.get("buildings", data.get("buildings", ["A", "B"]))
    else:
        plots = data.get("plots", [1, 2, 3])
        buildings = data.get("buildings", ["A", "B"])

    if not isinstance(plots, list):
        plots = [1, 2, 3]
    if not isinstance(buildings, list):
        buildings = ["A", "B"]

    return CityBlock(plots, buildings)

from __future__ import annotations

from typing import Any, Dict

from apps.core.project_model import get_project
from apps.urban.city_model import generate_city_model
from apps.urban.energy_district import simulate_energy_district
from apps.urban.urban_metrics import compute_urban_metrics


def _build_city_model_payload(project_id: str) -> Dict[str, Any]:
    normalized_project_id = str(project_id or "").strip()
    metadata: Dict[str, Any] = {}

    try:
        project = get_project(normalized_project_id)
    except Exception:
        project = None

    if project is not None:
        metadata["project_name"] = project.name
        metadata["project_status"] = project.status
        if isinstance(project.metadata, dict):
            for key in ("site_area", "scenario"):
                if key in project.metadata:
                    metadata[key] = project.metadata[key]

    return {
        "project_id": normalized_project_id,
        "geometry": {},
        "metadata": metadata,
    }


def city_model_contract(project_id: str) -> Dict[str, Any]:
    return generate_city_model(_build_city_model_payload(project_id))


def urban_metrics_contract(payload: Dict[str, Any]) -> Dict[str, float]:
    return compute_urban_metrics(payload)


def energy_district_contract(payload: Dict[str, Any]) -> Dict[str, Any]:
    return simulate_energy_district(payload)

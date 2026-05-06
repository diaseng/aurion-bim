from typing import Dict

def compute_daylight_factor(project_data: Dict) -> float:
    # Placeholder: simple daylight factor
    area = project_data.get("area", 100)
    return min(1.0, area / 100)

def compute_solar_exposure(project_data: Dict) -> float:
    # Placeholder: simple solar exposure
    return project_data.get("orientation", 0) * 0.1

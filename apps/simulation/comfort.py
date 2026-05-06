from typing import Dict

def thermal_comfort_index(project_data: Dict) -> float:
    # Placeholder: simple comfort index
    temp = project_data.get("temperature", 22)
    return 1.0 - abs(temp - 22) / 10

def occupancy_density(project_data: Dict) -> float:
    # Placeholder: simple density
    occupants = project_data.get("occupants", 4)
    area = project_data.get("area", 100)
    return occupants / area

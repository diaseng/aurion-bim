from typing import Dict

def simulate_energy_load(project_data: Dict) -> Dict:
    # Placeholder: simple calculation
    area = project_data.get("area", 100)
    cooling_load = area * 100
    heating_load = area * 25
    return {"cooling_load": cooling_load, "heating_load": heating_load}

def estimate_energy_consumption(project_data: Dict) -> float:
    # Placeholder: estimate based on area
    area = project_data.get("area", 100)
    return area * 10

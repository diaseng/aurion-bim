from typing import Dict, Any

def generate_dashboard(metrics: Dict[str, Any], cost: Dict[str, Any], clashes: int) -> Dict[str, Any]:
    return {
        "area_total": metrics.get("area_total", 0),
        "volume_total": metrics.get("volume_total", 0),
        "cost_total": cost.get("cost_total", 0),
        "clashes": clashes
    }

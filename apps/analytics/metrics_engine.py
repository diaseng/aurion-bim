from typing import List, Dict, Any

def compute_project_metrics(elements: List[Dict[str, Any]], clashes: List[Dict[str, Any]]) -> Dict[str, Any]:
    area = sum(e.get("area", 0) for e in elements)
    volume = sum(e.get("volume", 0) for e in elements)
    walls = sum(1 for e in elements if e.get("type") == "wall")
    doors = sum(1 for e in elements if e.get("type") == "door")
    wall_density = walls / (area or 1)
    door_ratio = doors / (walls or 1)
    clash_count = len(clashes)
    return {
        "area_total": area,
        "volume_total": volume,
        "walls": walls,
        "doors": doors,
        "wall_density": wall_density,
        "door_ratio": door_ratio,
        "clash_count": clash_count
    }

def compute_revision_metrics(elements: List[Dict[str, Any]]) -> Dict[str, Any]:
    area = sum(e.get("area", 0) for e in elements)
    volume = sum(e.get("volume", 0) for e in elements)
    return {
        "area_total": area,
        "volume_total": volume
    }

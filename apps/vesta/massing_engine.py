from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional


def _make_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _ensure_polygon(coords: Any) -> List[List[float]]:
    default = [[0.0, 0.0], [12.0, 0.0], [12.0, 8.0], [0.0, 8.0]]
    if not isinstance(coords, list) or not coords:
        return default
    raw = coords[0] if isinstance(coords[0], list) and coords[0] and isinstance(coords[0][0], list) else coords
    polygon = [
        [float(point[0]), float(point[1])]
        for point in raw
        if isinstance(point, (list, tuple)) and len(point) >= 2
    ]
    return polygon if len(polygon) >= 3 else default


def _bbox(polygon: List[List[float]]) -> Dict[str, float]:
    xs = [point[0] for point in polygon]
    ys = [point[1] for point in polygon]
    return {
        "min_x": min(xs),
        "max_x": max(xs),
        "min_y": min(ys),
        "max_y": max(ys),
    }


def _area(polygon: List[List[float]]) -> float:
    area = 0.0
    for index, point in enumerate(polygon):
        next_point = polygon[(index + 1) % len(polygon)]
        area += point[0] * next_point[1]
        area -= next_point[0] * point[1]
    return abs(area) * 0.5


def _centroid(polygon: List[List[float]]) -> List[float]:
    bounds = _bbox(polygon)
    return [(bounds["min_x"] + bounds["max_x"]) / 2.0, (bounds["min_y"] + bounds["max_y"]) / 2.0]


def _grids(bounds: Dict[str, float]) -> List[Dict[str, Any]]:
    lines: List[Dict[str, Any]] = []
    width = max(6.0, bounds["max_x"] - bounds["min_x"])
    depth = max(6.0, bounds["max_y"] - bounds["min_y"])
    x_step = max(4.0, round(width / 3.0, 2))
    y_step = max(4.0, round(depth / 3.0, 2))

    current_x = bounds["min_x"]
    for index in range(4):
        lines.append(
            {
                "id": chr(ord("A") + index),
                "axis": "X",
                "x1": round(current_x, 3),
                "y1": round(bounds["min_y"] - 2.0, 3),
                "x2": round(current_x, 3),
                "y2": round(bounds["max_y"] + 2.0, 3),
                "label": chr(ord("A") + index),
            }
        )
        current_x += x_step

    current_y = bounds["min_y"]
    for index in range(4):
        lines.append(
            {
                "id": str(index + 1),
                "axis": "Y",
                "x1": round(bounds["min_x"] - 2.0, 3),
                "y1": round(current_y, 3),
                "x2": round(bounds["max_x"] + 2.0, 3),
                "y2": round(current_y, 3),
                "label": str(index + 1),
            }
        )
        current_y += y_step

    return lines


def generate_building(
    geometry_ref: Dict[str, Any],
    floors: int = 1,
    use_type: str = "residential",
    system_hints: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    geom = geometry_ref.get("geometry") or {}
    footprint = _ensure_polygon(geom.get("coordinates"))
    bounds = _bbox(footprint)
    centroid = _centroid(footprint)
    floor_area = round(_area(footprint), 3)
    floors = max(1, int(floors))
    floor_height = 3.1

    levels: List[Dict[str, Any]] = []
    walls: List[Dict[str, Any]] = []
    slabs: List[Dict[str, Any]] = []
    zones: List[Dict[str, Any]] = []

    for floor_index in range(floors):
        level_id = f"L{floor_index + 1}"
        elevation = round(floor_index * floor_height, 3)
        levels.append({"id": level_id, "name": f"Nivel {floor_index + 1:02d}", "elevation_m": elevation})
        slabs.append(
            {
                "id": _make_id("slab"),
                "floor": floor_index + 1,
                "level_id": level_id,
                "polygon": footprint,
                "thickness_m": 0.14,
                "height_m": floor_height,
                "material": "Concrete",
                "area_m2": floor_area,
                "use_type": use_type,
            }
        )
        zones.append(
            {
                "id": _make_id("zone"),
                "floor": floor_index + 1,
                "level_id": level_id,
                "name": f"{use_type.title()} Floor {floor_index + 1}",
                "polygon": footprint,
                "height_m": floor_height - 0.2,
                "area_m2": floor_area,
            }
        )
        for edge_index in range(len(footprint)):
            start = footprint[edge_index]
            end = footprint[(edge_index + 1) % len(footprint)]
            walls.append(
                {
                    "id": _make_id("wall"),
                    "floor": floor_index + 1,
                    "level_id": level_id,
                    "start": start,
                    "end": end,
                    "x1": float(start[0]),
                    "y1": float(start[1]),
                    "x2": float(end[0]),
                    "y2": float(end[1]),
                    "height_m": floor_height,
                    "thickness_m": 0.2,
                    "material": "Concrete Block",
                    "use_type": use_type,
                }
            )

    total_height = round(floors * floor_height, 3)
    hints = system_hints or {}
    circulation_core = {
        "id": _make_id("core"),
        "type": "stair",
        "position": centroid,
        "location_xy": [round(centroid[0] - 0.8, 3), round(centroid[1], 3)],
        "width_m": 1.6,
        "riser_m": 0.175,
        "tread_m": 0.28,
        "steps": max(16, floors * 16),
        "rotation_deg": 0.0,
        "floors": floors,
        "base_level_id": "L1",
        "top_level_id": f"L{floors}",
        "height_m": total_height,
    }

    return {
        "building_id": _make_id("building"),
        "use_type": use_type,
        "floors": floors,
        "total_height_m": total_height,
        "gross_floor_area_m2": round(floor_area * floors, 3),
        "footprint": footprint,
        "levels": levels,
        "grids": _grids(bounds),
        "walls": walls,
        "slabs": slabs,
        "circulation_core": circulation_core,
        "zones": zones,
        "system_hints": {
            "structural_grid": bool(hints.get("structural_grid", True)),
            "electrical": bool(hints.get("electrical", False)),
            "hydraulic": bool(hints.get("hydraulic", False)),
            "saturno": bool(hints.get("saturno", True)),
        },
        "next_actions": [
            "Persistir niveis, paredes, lajes e zonas no Vesta",
            "Publicar revisao para analise e federacao",
            "Gerar orcamento Saturno e documentacao MVP",
        ],
    }

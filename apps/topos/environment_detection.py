from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from apps.topos.osm_provider import query_osm_context
from apps.topos.tile_provider import fetch_tile


class SatelliteTile(BaseModel):
    provider: str
    z: int
    x: int
    y: int


class BBox(BaseModel):
    min_lat: float
    min_lon: float
    max_lat: float
    max_lon: float


class EnvironmentDetectIn(BaseModel):
    satellite_tile: Optional[SatelliteTile] = None
    bbox: Optional[BBox] = None


class TreeFeature(BaseModel):
    id: str
    position: List[float]
    species: Optional[str] = None


class WaterBodyFeature(BaseModel):
    id: str
    polygon: List[List[float]]


class BuiltMassFeature(BaseModel):
    id: str
    centroid: List[float]
    label: Optional[str] = None


class EnvironmentDetectOut(BaseModel):
    trees: List[TreeFeature]
    water_bodies: List[WaterBodyFeature]
    built_masses: List[BuiltMassFeature] = []
    note: Optional[str] = Field(
        None,
        description="Notes about detection method (e.g., heuristic stub)",
    )
    status: str = "ok"
    reason: Optional[str] = None
    context_summary: Optional[Dict[str, Any]] = None
    orientation_hint: Optional[Dict[str, Any]] = None
    site_guidance: Optional[Dict[str, Any]] = None
    module_handoffs: Optional[List[Dict[str, Any]]] = None


def _bbox_center_and_radius(bbox: BBox) -> Tuple[float, float, float]:
    center_lat = (bbox.min_lat + bbox.max_lat) / 2.0
    center_lon = (bbox.min_lon + bbox.max_lon) / 2.0
    lat_delta = abs(bbox.max_lat - bbox.min_lat) / 2.0
    lon_delta = abs(bbox.max_lon - bbox.min_lon) / 2.0
    meters_per_deg_lat = 111_111.0
    meters_per_deg_lon = 111_111.0 * max(math.cos(math.radians(center_lat)), 1e-6)
    radius = math.hypot(lat_delta * meters_per_deg_lat, lon_delta * meters_per_deg_lon)
    return center_lat, center_lon, radius


def _representative_point(coords: Any) -> Optional[List[float]]:
    if isinstance(coords, list) and coords:
        first = coords[0]
        if isinstance(first, list) and len(first) >= 2 and isinstance(first[0], (int, float)):
            return [float(first[0]), float(first[1])]
        if isinstance(first, list) and first and isinstance(first[0], list):
            return _representative_point(first)
        if len(coords) >= 2 and isinstance(coords[0], (int, float)) and isinstance(coords[1], (int, float)):
            return [float(coords[0]), float(coords[1])]
    return None


def _extract_features_from_osm(osm_payload: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    trees: List[Dict[str, Any]] = []
    water: List[Dict[str, Any]] = []
    built: List[Dict[str, Any]] = []

    layers = osm_payload.get("layers", {}) or {}
    layer_names = [
        "vegetation_layer",
        "buildings_layer",
        "parcels_layer",
        "roads_layer",
        "water_layer",
    ]

    for layer_name in layer_names:
        for item in layers.get(layer_name, []):
            tags = item.get("tags") or {}
            geom = item.get("geometry") or {}
            coords = geom.get("coordinates")
            if not coords:
                continue

            is_tree = tags.get("natural") in ("tree", "wood") or tags.get("landuse") == "forest"
            if layer_name == "vegetation_layer" or is_tree:
                point = _representative_point(coords)
                if point:
                    trees.append(
                        {
                            "id": str(item.get("id") or len(trees)),
                            "position": point,
                            "species": tags.get("species") or tags.get("name"),
                        }
                    )

            is_water = (
                layer_name == "water_layer"
                or tags.get("natural") in ("water", "bay", "strait")
                or bool(tags.get("waterway"))
            )
            if is_water and geom.get("type") == "Polygon" and isinstance(coords, list) and coords:
                polygon = coords[0] if isinstance(coords[0], list) else coords
                water.append(
                    {
                        "id": str(item.get("id") or len(water)),
                        "polygon": polygon,
                    }
                )

            if layer_name == "buildings_layer":
                point = _representative_point(coords)
                if point:
                    built.append(
                        {
                            "id": str(item.get("id") or len(built)),
                            "centroid": point,
                            "label": tags.get("name") or "built_mass",
                        }
                    )

    return {"trees": trees, "water": water, "built": built}


def _bbox_dimensions_m(bbox: Optional[BBox]) -> Dict[str, float]:
    if not bbox:
        return {}
    center_lat = (bbox.min_lat + bbox.max_lat) / 2.0
    meters_per_deg_lat = 111_111.0
    meters_per_deg_lon = 111_111.0 * max(math.cos(math.radians(center_lat)), 1e-6)
    width_m = abs(bbox.max_lon - bbox.min_lon) * meters_per_deg_lon
    depth_m = abs(bbox.max_lat - bbox.min_lat) * meters_per_deg_lat
    return {
        "width_m": round(width_m, 2),
        "depth_m": round(depth_m, 2),
        "area_m2": round(width_m * depth_m, 2),
    }


def _urban_condition(built_count: int, area_m2: float) -> str:
    if area_m2 <= 0:
        return "undetermined"
    density_per_ha = built_count / max(area_m2 / 10_000.0, 0.1)
    if density_per_ha >= 12:
        return "dense_urban"
    if density_per_ha >= 4:
        return "mixed_edge"
    if built_count > 0:
        return "open_context"
    return "greenfield"


def _module_handoffs(
    *,
    preferred_facade_exposure: str,
    tree_count: int,
    water_count: int,
    built_count: int,
    urban_condition: str,
) -> List[Dict[str, Any]]:
    return [
        {
            "module": "flora",
            "recommended": tree_count > 0 or urban_condition in {"greenfield", "open_context"},
            "reason": "Vegetation detected or landscape opportunity available for site qualification.",
        },
        {
            "module": "naiade",
            "recommended": water_count > 0,
            "reason": "Water bodies detected and should feed drainage/water-feature review.",
        },
        {
            "module": "vesta",
            "recommended": True,
            "reason": f"Use {preferred_facade_exposure} exposure as the primary architectural frontage and massing driver.",
        },
        {
            "module": "saturno",
            "recommended": built_count > 0 or water_count > 0,
            "reason": "Context complexity may affect retaining walls, drainage and site preparation cost.",
        },
    ]


def detect_environment(input_payload: EnvironmentDetectIn) -> EnvironmentDetectOut:
    note_parts: List[str] = []
    reason_parts: List[str] = []
    status = "ok"
    trees: List[TreeFeature] = []
    water_bodies: List[WaterBodyFeature] = []
    built_masses: List[BuiltMassFeature] = []

    if input_payload.bbox:
        lat, lon, radius = _bbox_center_and_radius(input_payload.bbox)
        osm_payload = query_osm_context(lat, lon, radius)
        features = _extract_features_from_osm(osm_payload)
        trees = [TreeFeature(**item) for item in features.get("trees", [])]
        water_bodies = [WaterBodyFeature(**item) for item in features.get("water", [])]
        built_masses = [BuiltMassFeature(**item) for item in features.get("built", [])]
        if osm_payload.get("status") == "fallback":
            status = "fallback"
            reason_parts.append(str(osm_payload.get("reason") or "OSM fallback active"))
            note_parts.append("OSM em fallback; usando contexto minimo + heuristicas do bounding box")
        else:
            note_parts.append("heuristic: extracted from OSM tags")

    if input_payload.satellite_tile:
        _, _, tile_meta = fetch_tile(
            input_payload.satellite_tile.provider,
            input_payload.satellite_tile.z,
            input_payload.satellite_tile.x,
            input_payload.satellite_tile.y,
        )
        if tile_meta.get("status") == "fallback":
            status = "fallback" if status == "ok" else status
            reason_parts.append(str(tile_meta.get("reason") or "Tile fallback active"))
            note_parts.append("satellite fallback placeholder ativo")
        else:
            note_parts.append("satellite tile available; analysis remains heuristic")

    if not note_parts:
        status = "fallback"
        reason_parts.append("No bbox or satellite tile provided")
        note_parts.append("no bbox or satellite_tile provided; returning empty results")

    reason = "; ".join(dict.fromkeys(reason_parts)) or None
    bbox_metrics = _bbox_dimensions_m(input_payload.bbox)
    area_m2 = float(bbox_metrics.get("area_m2") or 0.0)
    urban_condition = _urban_condition(len(built_masses), area_m2)
    preferred_facade_exposure = "north" if (input_payload.bbox and _bbox_center_and_radius(input_payload.bbox)[0] < 0) else "south"
    service_core_exposure = "south" if preferred_facade_exposure == "north" else "north"
    hydrology_condition = "water_watch" if water_bodies else "stable"
    vegetation_condition = "preserve_existing" if len(trees) >= 8 else ("light_landscape" if trees else "open_ground")
    context_summary = {
        "tree_count": len(trees),
        "water_body_count": len(water_bodies),
        "built_mass_count": len(built_masses),
        "bbox": bbox_metrics,
        "urban_condition": urban_condition,
        "vegetation_condition": vegetation_condition,
        "hydrology_condition": hydrology_condition,
        "source_reliability": "osm" if status == "ok" else "fallback",
    }
    orientation_hint = {
        "preferred_facade_exposure": preferred_facade_exposure,
        "service_core_exposure": service_core_exposure,
        "solar_note": "Prioritize balanced daylight and shade protection on the main facade.",
        "context_note": "Dense built masses may require setbacks and shadow review." if built_masses else "Open context favors simpler massing studies.",
        "facade_strategy": f"Place the main frontage on the {preferred_facade_exposure} edge and reserve {service_core_exposure} for service/support uses.",
        "hydrology_note": "Detected water bodies deserve drainage and setback review." if water_bodies else "No water body detected inside the current analysis window.",
    }
    site_guidance = {
        "implantation_strategy": (
            f"Use {preferred_facade_exposure} exposure for the principal facade, keep service/support on the {service_core_exposure} side, "
            f"and review volumetry against {urban_condition.replace('_', ' ')} surroundings."
        ),
        "setback_watchpoints": [
            "Review shadow impact against surrounding masses." if built_masses else "Keep flexible setbacks while the context remains open.",
            "Preserve buffer and drainage control near mapped water bodies." if water_bodies else "Keep permeable areas available for future drainage studies.",
            "Preserve detected vegetation clusters before final implantation." if trees else "Landscape can be authored from scratch with Flora.",
        ],
        "landscape_priority": "preserve_existing" if trees else "author_new",
        "water_management_priority": "high" if water_bodies else "normal",
        "urban_condition": urban_condition,
    }
    module_handoffs = _module_handoffs(
        preferred_facade_exposure=preferred_facade_exposure,
        tree_count=len(trees),
        water_count=len(water_bodies),
        built_count=len(built_masses),
        urban_condition=urban_condition,
    )
    return EnvironmentDetectOut(
        trees=trees,
        water_bodies=water_bodies,
        built_masses=built_masses,
        note="; ".join(dict.fromkeys(note_parts)),
        status=status,
        reason=reason,
        context_summary=context_summary,
        orientation_hint=orientation_hint,
        site_guidance=site_guidance,
        module_handoffs=module_handoffs,
    )

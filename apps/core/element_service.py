from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from apps.ai.materials.service import recommend_material_preset
from apps.engines.common import distance3, point3, safe_number, safe_text
from apps.engines.common import distance_point_to_segment, project_point_to_segment
from apps.engines.electrical.service import (
    get_electrical_snapshot,
    upsert_electrical_circuit,
    upsert_electrical_conduit,
    upsert_electrical_point,
)
from apps.engines.hydraulic.service import get_hydraulic_snapshot, upsert_hydraulic_network
from apps.engines.interior.service import get_interior_snapshot, upsert_interior_layout
from apps.engines.structural.service import get_structural_snapshot, upsert_structural_analysis


SUPPORTED_DISCIPLINES = ("electrical", "hydraulic", "structural", "interior")


def _normalized_direction(start: Iterable[Any], end: Iterable[Any]) -> List[float]:
    a = point3(start)
    b = point3(end)
    length = distance3(a, b)
    if length <= 1e-6:
        return [1.0, 0.0, 0.0]
    return [
        (b[0] - a[0]) / length,
        (b[1] - a[1]) / length,
        (b[2] - a[2]) / length,
    ]


def _segment_center(start: Iterable[Any], end: Iterable[Any]) -> List[float]:
    a = point3(start)
    b = point3(end)
    return [
        (a[0] + b[0]) * 0.5,
        (a[1] + b[1]) * 0.5,
        (a[2] + b[2]) * 0.5,
    ]


def _segment_update(
    item: Dict[str, Any],
    *,
    start_key: str,
    end_key: str,
    position: Optional[List[float]],
    dimensions: Optional[List[float]],
    explicit_start: Optional[List[float]],
    explicit_end: Optional[List[float]],
) -> Dict[str, Any]:
    next_item = dict(item)
    if explicit_start is not None:
        next_item[start_key] = point3(explicit_start, item.get(start_key))
    if explicit_end is not None:
        next_item[end_key] = point3(explicit_end, item.get(end_key))
    if explicit_start is not None or explicit_end is not None:
        return next_item

    current_start = point3(item.get(start_key))
    current_end = point3(item.get(end_key))
    current_center = _segment_center(current_start, current_end)
    direction = _normalized_direction(current_start, current_end)
    length = distance3(current_start, current_end)
    requested_center = point3(position, current_center) if position is not None else current_center
    requested_length = max(0.05, safe_number((dimensions or [length])[0], length))
    if position is None and dimensions is None:
        return next_item

    half = requested_length * 0.5
    next_item[start_key] = [
        requested_center[0] - direction[0] * half,
        requested_center[1] - direction[1] * half,
        requested_center[2] - direction[2] * half,
    ]
    next_item[end_key] = [
        requested_center[0] + direction[0] * half,
        requested_center[1] + direction[1] * half,
        requested_center[2] + direction[2] * half,
    ]
    return next_item


def _merge_parameters(item: Dict[str, Any], parameters: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    next_item = dict(item)
    for key, value in (parameters or {}).items():
        if value is None:
            continue
        next_item[str(key)] = value
    return next_item


def _wall_segment(item: Dict[str, Any]) -> tuple[List[float], List[float]] | None:
    category = safe_text(item.get("category"), safe_text(item.get("type"))).lower()
    if category != "wall" and safe_text(item.get("type")).lower() != "wall":
        return None

    start_value = item.get("start")
    end_value = item.get("end")
    if isinstance(start_value, list) and isinstance(end_value, list):
        return point3(start_value), point3(end_value)

    position = point3(item.get("position"))
    dimensions = item.get("dimensions") if isinstance(item.get("dimensions"), list) else []
    length = max(0.3, safe_number(dimensions[0] if len(dimensions) > 0 else item.get("length_m"), 3.0))
    half = length * 0.5
    return (
        [position[0] - half, position[1], position[2]],
        [position[0] + half, position[1], position[2]],
    )


def _default_wall_layers(material_preset: str | None = None) -> List[Dict[str, Any]]:
    finish = material_preset or "wall_paint_offwhite"
    return [
        {"name": "reboco_interno", "material_preset": "plaster_smooth_white", "thickness_m": 0.02},
        {"name": "bloco_ceramico", "material_preset": "masonry_ceramic_block", "thickness_m": 0.10},
        {"name": "reboco_externo", "material_preset": finish, "thickness_m": 0.02},
    ]


def _normalize_wall_layers(value: Any, fallback_material: str | None = None) -> List[Dict[str, Any]]:
    if not isinstance(value, list):
        return _default_wall_layers(fallback_material)
    normalized: List[Dict[str, Any]] = []
    for item in value:
        if not isinstance(item, dict):
            continue
        normalized.append(
            {
                "name": safe_text(item.get("name"), "layer"),
                "material_preset": safe_text(item.get("material_preset"), fallback_material or "wall_paint_offwhite"),
                "thickness_m": round(max(0.005, safe_number(item.get("thickness_m"), 0.02)), 4),
            }
        )
    return normalized or _default_wall_layers(fallback_material)


def _nearest_wall_host(layout: Dict[str, Any], position: List[float], skip_id: str) -> tuple[Dict[str, Any], List[float], float] | None:
    best_match: tuple[Dict[str, Any], List[float], float] | None = None
    best_distance = float("inf")
    for candidate in layout.get("furniture", []):
        if not isinstance(candidate, dict):
            continue
        if safe_text(candidate.get("id")) == skip_id:
            continue
        segment = _wall_segment(candidate)
        if segment is None:
            continue
        projected = project_point_to_segment(position, segment[0], segment[1])
        distance = distance3(position, projected)
        if distance < best_distance:
            best_distance = distance
            best_match = (candidate, projected, distance)
    return best_match


def _host_orientation(start: List[float], end: List[float]) -> float:
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    if abs(dx) <= 1e-6 and abs(dy) <= 1e-6:
        return 0.0
    import math

    return round(math.atan2(dy, dx), 6)


def _apply_interior_parametric_behaviour(
    layout: Dict[str, Any],
    collection_key: str,
    item: Dict[str, Any],
) -> Dict[str, Any]:
    next_item = dict(item)
    furniture_type = safe_text(next_item.get("type"), safe_text(next_item.get("category"))).lower()
    category = safe_text(next_item.get("category"), furniture_type).lower()

    material_hint = recommend_material_preset(
        "interior",
        category,
        tags=[category, furniture_type, safe_text(next_item.get("material")), safe_text(next_item.get("host_type"))],
    )
    if material_hint and not safe_text(next_item.get("material_preset")):
        next_item["material_preset"] = material_hint["material_id"]
        next_item["material"] = safe_text(next_item.get("material"), material_hint["label"])

    if collection_key != "furniture":
        return next_item

    if furniture_type == "wall":
        layers = _normalize_wall_layers(next_item.get("wall_layers"), safe_text(next_item.get("material_preset")))
        thickness = round(sum(safe_number(layer.get("thickness_m"), 0.0) for layer in layers), 4)
        dimensions = next_item.get("dimensions") if isinstance(next_item.get("dimensions"), list) else [4.0, thickness, 2.8]
        next_item["wall_layers"] = layers
        next_item["dimensions"] = [
            max(0.3, safe_number(dimensions[0], 4.0)),
            max(0.05, safe_number(dimensions[1] if len(dimensions) > 1 else thickness, thickness)),
            max(0.5, safe_number(dimensions[2] if len(dimensions) > 2 else 2.8, 2.8)),
        ]
        if not isinstance(next_item.get("openings"), list):
            next_item["openings"] = []
        return next_item

    if furniture_type == "roof":
        slope_ratio = max(0.02, safe_number(next_item.get("roof_slope_ratio"), 0.08))
        next_item["roof_slope_ratio"] = round(slope_ratio, 6)
        next_item["roof_pitch_deg"] = round(slope_ratio * 57.2958, 3)
        return next_item

    if furniture_type not in {"door", "window"}:
        return next_item

    position = point3(next_item.get("position"))
    host_match = _nearest_wall_host(layout, position, safe_text(next_item.get("id")))
    if host_match is None:
        return next_item

    host, projected, host_distance = host_match
    if host_distance > 1.0:
        return next_item

    start, end = _wall_segment(host) or ([projected[0] - 1.0, projected[1], projected[2]], [projected[0] + 1.0, projected[1], projected[2]])
    next_item["position"] = [projected[0], projected[1], position[2]]
    next_item["host_id"] = safe_text(host.get("id"))
    next_item["host_type"] = "wall"
    next_item["wall_cut"] = True
    next_item["host_offset_m"] = round(distance_point_to_segment(position, start, end), 6)
    next_item["rotation_z"] = _host_orientation(start, end)

    openings = [safe_text(item) for item in host.get("openings", []) if safe_text(item)]
    element_id = safe_text(next_item.get("id"))
    if element_id and element_id not in openings:
        openings.append(element_id)
    host["openings"] = openings
    return next_item


def _discipline_contains_element(snapshot: Dict[str, Any], discipline: str, element_id: str) -> bool:
    element_index = snapshot.get("element_index", [])
    if isinstance(element_index, list):
        for item in element_index:
            if isinstance(item, dict) and safe_text(item.get("id")) == element_id:
                return True

    if discipline == "electrical":
        collections = ("points", "circuits", "conduits")
    elif discipline == "hydraulic":
        collections = ("networks",)
    elif discipline == "structural":
        collections = ("analyses",)
    else:
        collections = ("layouts",)

    for key in collections:
        for item in snapshot.get(key, []):
            if not isinstance(item, dict):
                continue
            if safe_text(item.get("id")) == element_id:
                return True
            for nested_key in ("segments", "reservoirs", "pumps", "fixtures", "columns", "beams", "foundations", "furniture", "zones"):
                for nested in item.get(nested_key, []):
                    if isinstance(nested, dict) and safe_text(nested.get("id")) == element_id:
                        return True
    return False


def _resolve_discipline(project_id: str, revision_id: str, element_id: str, preferred: Optional[str]) -> str:
    normalized_preferred = safe_text(preferred).lower()
    if normalized_preferred in SUPPORTED_DISCIPLINES:
        return normalized_preferred

    snapshots = {
        "electrical": get_electrical_snapshot(project_id, revision_id),
        "hydraulic": get_hydraulic_snapshot(project_id, revision_id),
        "structural": get_structural_snapshot(project_id, revision_id),
        "interior": get_interior_snapshot(project_id, revision_id),
    }
    for discipline, snapshot in snapshots.items():
        if _discipline_contains_element(snapshot, discipline, element_id):
            return discipline

    raise ValueError(f"Unable to resolve discipline for element {element_id}")


def _update_electrical(
    project_id: str,
    revision_id: str,
    element_id: str,
    *,
    position: Optional[List[float]],
    dimensions: Optional[List[float]],
    start: Optional[List[float]],
    end: Optional[List[float]],
    parameters: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    snapshot = get_electrical_snapshot(project_id, revision_id)
    for key, updater in (
        ("points", upsert_electrical_point),
        ("circuits", upsert_electrical_circuit),
        ("conduits", upsert_electrical_conduit),
    ):
        for item in snapshot.get(key, []):
            if safe_text(item.get("id")) != element_id:
                continue
            next_item = _merge_parameters(item, parameters)
            if key == "points":
                if position is not None:
                    next_item["position"] = point3(position, item.get("position"))
            elif key == "circuits":
                next_item = _segment_update(
                    next_item,
                    start_key="path_start",
                    end_key="path_end",
                    position=position,
                    dimensions=dimensions,
                    explicit_start=start,
                    explicit_end=end,
                )
            else:
                next_item = _segment_update(
                    next_item,
                    start_key="start",
                    end_key="end",
                    position=position,
                    dimensions=dimensions,
                    explicit_start=start,
                    explicit_end=end,
                )
                if dimensions is not None:
                    next_item["diameter_mm"] = max(
                        16.0,
                        safe_number(
                            (dimensions[1] if len(dimensions) > 1 else dimensions[0]) * 1000,
                            next_item.get("diameter_mm"),
                        ),
                    )

            updated_snapshot = updater(project_id, revision_id, next_item)
            return {
                "project_id": project_id,
                "revision_id": revision_id,
                "discipline": "electrical",
                "element": next_item,
                "snapshot": updated_snapshot,
            }
    raise ValueError(f"Element {element_id} not found in electrical snapshot")


def _update_hydraulic(
    project_id: str,
    revision_id: str,
    element_id: str,
    *,
    position: Optional[List[float]],
    dimensions: Optional[List[float]],
    start: Optional[List[float]],
    end: Optional[List[float]],
    parameters: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    snapshot = get_hydraulic_snapshot(project_id, revision_id)
    for network in snapshot.get("networks", []):
        if not isinstance(network, dict):
            continue
        next_network = dict(network)
        for collection_key in ("segments", "reservoirs", "pumps", "fixtures"):
            collection = [dict(item) for item in next_network.get(collection_key, []) if isinstance(item, dict)]
            for index, item in enumerate(collection):
                if safe_text(item.get("id")) != element_id:
                    continue
                next_item = _merge_parameters(item, parameters)
                if collection_key == "segments":
                    next_item = _segment_update(
                        next_item,
                        start_key="start",
                        end_key="end",
                        position=position,
                        dimensions=dimensions,
                        explicit_start=start,
                        explicit_end=end,
                    )
                    if dimensions is not None:
                        next_item["diameter_mm"] = max(
                            20.0,
                            safe_number(
                                (dimensions[1] if len(dimensions) > 1 else dimensions[0]) * 1000,
                                next_item.get("diameter_mm"),
                            ),
                        )
                else:
                    if position is not None:
                        next_item["position"] = point3(position, item.get("position"))
                collection[index] = next_item
                next_network[collection_key] = collection
                updated_snapshot = upsert_hydraulic_network(project_id, revision_id, next_network)
                return {
                    "project_id": project_id,
                    "revision_id": revision_id,
                    "discipline": "hydraulic",
                    "element": next_item,
                    "parent_id": safe_text(next_network.get("id")),
                    "snapshot": updated_snapshot,
                }
    raise ValueError(f"Element {element_id} not found in hydraulic snapshot")


def _update_structural(
    project_id: str,
    revision_id: str,
    element_id: str,
    *,
    position: Optional[List[float]],
    dimensions: Optional[List[float]],
    start: Optional[List[float]],
    end: Optional[List[float]],
    parameters: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    snapshot = get_structural_snapshot(project_id, revision_id)
    for analysis in snapshot.get("analyses", []):
        if not isinstance(analysis, dict):
            continue
        next_analysis = dict(analysis)
        for collection_key in ("columns", "beams", "foundations"):
            collection = [dict(item) for item in next_analysis.get(collection_key, []) if isinstance(item, dict)]
            for index, item in enumerate(collection):
                if safe_text(item.get("id")) != element_id:
                    continue
                next_item = _merge_parameters(item, parameters)
                if collection_key == "columns":
                    if position is not None:
                        next_item["position"] = point3(position, item.get("position"))
                    if dimensions is not None:
                        next_item["width_m"] = max(0.12, safe_number(dimensions[0], item.get("width_m")))
                        next_item["depth_m"] = max(
                            0.12,
                            safe_number(
                                dimensions[1] if len(dimensions) > 1 else dimensions[0],
                                item.get("depth_m"),
                            ),
                        )
                        next_item["height_m"] = max(
                            0.5,
                            safe_number(
                                dimensions[2] if len(dimensions) > 2 else dimensions[0],
                                item.get("height_m"),
                            ),
                        )
                elif collection_key == "beams":
                    next_item = _segment_update(
                        next_item,
                        start_key="start",
                        end_key="end",
                        position=position,
                        dimensions=dimensions,
                        explicit_start=start,
                        explicit_end=end,
                    )
                    if dimensions is not None:
                        next_item["width_m"] = max(
                            0.12,
                            safe_number(
                                dimensions[1] if len(dimensions) > 1 else dimensions[0],
                                item.get("width_m"),
                            ),
                        )
                        next_item["height_m"] = max(
                            0.2,
                            safe_number(
                                dimensions[2] if len(dimensions) > 2 else dimensions[1] if len(dimensions) > 1 else dimensions[0],
                                item.get("height_m"),
                            ),
                        )
                else:
                    if position is not None:
                        next_item["position"] = point3(position, item.get("position"))
                    if dimensions is not None:
                        next_item["width_m"] = max(0.3, safe_number(dimensions[0], item.get("width_m")))
                        next_item["depth_m"] = max(
                            0.3,
                            safe_number(
                                dimensions[1] if len(dimensions) > 1 else dimensions[0],
                                item.get("depth_m"),
                            ),
                        )
                        next_item["height_m"] = max(
                            0.2,
                            safe_number(
                                dimensions[2] if len(dimensions) > 2 else dimensions[0],
                                item.get("height_m"),
                            ),
                        )

                collection[index] = next_item
                next_analysis[collection_key] = collection
                updated_snapshot = upsert_structural_analysis(project_id, revision_id, next_analysis)
                return {
                    "project_id": project_id,
                    "revision_id": revision_id,
                    "discipline": "structural",
                    "element": next_item,
                    "parent_id": safe_text(next_analysis.get("id")),
                    "snapshot": updated_snapshot,
                }
    raise ValueError(f"Element {element_id} not found in structural snapshot")


def _update_interior(
    project_id: str,
    revision_id: str,
    element_id: str,
    *,
    position: Optional[List[float]],
    dimensions: Optional[List[float]],
    parameters: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    snapshot = get_interior_snapshot(project_id, revision_id)
    for layout in snapshot.get("layouts", []):
        if not isinstance(layout, dict):
            continue
        next_layout = dict(layout)
        for collection_key in ("furniture", "zones"):
            collection = [dict(item) for item in next_layout.get(collection_key, []) if isinstance(item, dict)]
            for index, item in enumerate(collection):
                if safe_text(item.get("id")) != element_id:
                    continue
                next_item = _merge_parameters(item, parameters)
                if collection_key == "furniture":
                    if position is not None:
                        next_item["position"] = point3(position, item.get("position"))
                    if dimensions is not None:
                        current_dimensions = item.get("dimensions", [1.2, 0.6, 0.9])
                        next_item["dimensions"] = [
                            max(0.3, safe_number(dimensions[0], current_dimensions[0])),
                            max(
                                0.3,
                                safe_number(
                                    dimensions[1] if len(dimensions) > 1 else dimensions[0],
                                    current_dimensions[1],
                                ),
                            ),
                            max(
                                0.3,
                                safe_number(
                                    dimensions[2] if len(dimensions) > 2 else dimensions[0],
                                    current_dimensions[2],
                                ),
                            ),
                        ]
                    next_item = _apply_interior_parametric_behaviour(next_layout, collection_key, next_item)
                    host_id = safe_text(next_item.get("host_id"))
                    if host_id:
                        for sibling in collection:
                            if safe_text(sibling.get("id")) != host_id:
                                continue
                            openings = [safe_text(value) for value in sibling.get("openings", []) if safe_text(value)]
                            element_id = safe_text(next_item.get("id"))
                            if element_id and element_id not in openings:
                                openings.append(element_id)
                            sibling["openings"] = openings
                else:
                    if position is not None:
                        next_item["origin"] = point3(position, item.get("origin"))
                    if dimensions is not None:
                        next_item["width_m"] = max(2.0, safe_number(dimensions[0], item.get("width_m")))
                        next_item["depth_m"] = max(
                            2.0,
                            safe_number(
                                dimensions[1] if len(dimensions) > 1 else dimensions[0],
                                item.get("depth_m"),
                            ),
                        )

                collection[index] = next_item
                next_layout[collection_key] = collection
                updated_snapshot = upsert_interior_layout(project_id, revision_id, next_layout)
                return {
                    "project_id": project_id,
                    "revision_id": revision_id,
                    "discipline": "interior",
                    "element": next_item,
                    "parent_id": safe_text(next_layout.get("id")),
                    "snapshot": updated_snapshot,
                }
    raise ValueError(f"Element {element_id} not found in interior snapshot")


def update_revision_element(
    project_id: str,
    revision_id: str,
    *,
    element_id: str,
    discipline: Optional[str] = None,
    position: Optional[List[float]] = None,
    dimensions: Optional[List[float]] = None,
    start: Optional[List[float]] = None,
    end: Optional[List[float]] = None,
    parameters: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    normalized_discipline = _resolve_discipline(project_id, revision_id, element_id, discipline)

    if normalized_discipline == "electrical":
        return _update_electrical(
            project_id,
            revision_id,
            element_id,
            position=position,
            dimensions=dimensions,
            start=start,
            end=end,
            parameters=parameters,
        )
    if normalized_discipline == "hydraulic":
        return _update_hydraulic(
            project_id,
            revision_id,
            element_id,
            position=position,
            dimensions=dimensions,
            start=start,
            end=end,
            parameters=parameters,
        )
    if normalized_discipline == "structural":
        return _update_structural(
            project_id,
            revision_id,
            element_id,
            position=position,
            dimensions=dimensions,
            start=start,
            end=end,
            parameters=parameters,
        )
    if normalized_discipline == "interior":
        return _update_interior(
            project_id,
            revision_id,
            element_id,
            position=position,
            dimensions=dimensions,
            parameters=parameters,
        )

    raise ValueError(f"Discipline {normalized_discipline} is not supported for element updates")

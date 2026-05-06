from __future__ import annotations

from typing import Any, Dict, List

from apps.ai.materials.service import recommend_material_preset
from apps.catalog.contracts_unified import apply_unified_element_contract
from apps.core.project_model import utc_now_iso
from apps.core.revision_discipline_storage import load_discipline_store, save_discipline_store
from apps.engines.common import (
    catalog_reference,
    element_index_entry,
    ifc_reference,
    make_id,
    point3,
    safe_number,
    safe_text,
    upsert_item,
)
from apps.saturno.mapping_engine import bind_unified_cost_fields


LAYOUT_PRESET_MAP = {
    "kitchen": "cozinha brasileira compacta",
    "bathroom": "banheiro social brasileiro",
    "bedroom": "quarto casal base",
    "office": "escritorio compacto",
}

CABINETRY_TOKENS = (
    "cabinet",
    "cabinetry",
    "closet",
    "counter",
    "joinery",
    "shelf",
    "tower",
    "wardrobe",
)

DEFAULT_FINISH_BY_CATEGORY = {
    "wall": "matte",
    "cabinet": "satin",
    "cabinetry": "satin",
    "counter": "semi_gloss",
    "shelf": "satin",
    "table": "satin",
    "bathroom": "gloss",
    "kitchen": "semi_gloss",
}

DEFAULT_CLEARANCE_BY_CATEGORY = {
    "cabinet": 0.9,
    "cabinetry": 0.9,
    "counter": 1.0,
    "table": 0.9,
    "bed": 0.8,
    "sofa": 0.8,
}


def _detect_layout_preset(layout_type: str, space_id: str) -> str:
    normalized = f"{layout_type} {space_id}".lower()
    for token, label in LAYOUT_PRESET_MAP.items():
        if token in normalized:
            return label
    return "layout livre"


def _token_label(value: str | None, fallback: str) -> str:
    text = safe_text(value)
    if not text:
        return fallback
    return text.replace("_", " ").replace("-", " ").strip().title()


def _is_cabinetry_item(category: str | None, furniture_type: str | None) -> bool:
    normalized = f"{safe_text(category)} {safe_text(furniture_type)}".lower()
    return any(token in normalized for token in CABINETRY_TOKENS)


def _default_finish_preset(category: str | None, furniture_type: str | None) -> str:
    normalized_category = safe_text(category).lower()
    normalized_type = safe_text(furniture_type).lower()
    if normalized_category in DEFAULT_FINISH_BY_CATEGORY:
        return DEFAULT_FINISH_BY_CATEGORY[normalized_category]
    if normalized_type in DEFAULT_FINISH_BY_CATEGORY:
        return DEFAULT_FINISH_BY_CATEGORY[normalized_type]
    if _is_cabinetry_item(normalized_category, normalized_type):
        return "satin"
    return "matte"


def _clearance_target_m(category: str | None, furniture_type: str | None) -> float:
    normalized_category = safe_text(category).lower()
    normalized_type = safe_text(furniture_type).lower()
    if normalized_category in DEFAULT_CLEARANCE_BY_CATEGORY:
        return float(DEFAULT_CLEARANCE_BY_CATEGORY[normalized_category])
    if normalized_type in DEFAULT_CLEARANCE_BY_CATEGORY:
        return float(DEFAULT_CLEARANCE_BY_CATEGORY[normalized_type])
    if _is_cabinetry_item(normalized_category, normalized_type):
        return 0.9
    return 0.8


def _default_wall_layers(material_preset: str | None = None) -> List[Dict[str, Any]]:
    wall_material = material_preset or "wall_paint_offwhite"
    return [
        {"name": "reboco_interno", "material_preset": "plaster_smooth_white", "thickness_m": 0.02},
        {"name": "bloco_ceramico", "material_preset": "masonry_ceramic_block", "thickness_m": 0.10},
        {"name": "reboco_externo", "material_preset": wall_material, "thickness_m": 0.02},
    ]


def _normalize_wall_layers(payload: Dict[str, Any], fallback_material: str | None) -> List[Dict[str, Any]]:
    source = payload.get("wall_layers") if isinstance(payload.get("wall_layers"), list) else []
    normalized: List[Dict[str, Any]] = []
    for layer in source:
        if not isinstance(layer, dict):
            continue
        normalized.append(
            {
                "name": safe_text(layer.get("name"), "layer"),
                "material_preset": safe_text(layer.get("material_preset"), fallback_material or "wall_paint_offwhite"),
                "thickness_m": round(max(0.005, safe_number(layer.get("thickness_m"), 0.02)), 4),
            }
        )
    return normalized or _default_wall_layers(fallback_material)


def _default_store(project_id: str, revision_id: str) -> Dict[str, Any]:
    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "discipline": "interior",
        "updated_at": utc_now_iso(),
        "layouts": [],
        "summary": {},
        "element_index": [],
    }


def _load(project_id: str, revision_id: str) -> Dict[str, Any]:
    return load_discipline_store(project_id, revision_id, "interior", _default_store(project_id, revision_id))


def _zone_center(zone: Dict[str, Any]) -> List[float]:
    origin = point3(zone.get("origin"), (0.0, 0.0, 0.0))
    width = max(0.1, safe_number(zone.get("width_m"), 1.0))
    depth = max(0.1, safe_number(zone.get("depth_m"), 1.0))
    return [
        round(origin[0] + width * 0.5, 6),
        round(origin[1] + depth * 0.5, 6),
        round(origin[2], 6),
    ]


def _zone_contains(zone: Dict[str, Any], position: List[float]) -> bool:
    origin = point3(zone.get("origin"), (0.0, 0.0, 0.0))
    width = max(0.1, safe_number(zone.get("width_m"), 1.0))
    depth = max(0.1, safe_number(zone.get("depth_m"), 1.0))
    x = safe_number(position[0] if len(position) > 0 else 0.0, 0.0)
    y = safe_number(position[1] if len(position) > 1 else 0.0, 0.0)
    return origin[0] <= x <= origin[0] + width and origin[1] <= y <= origin[1] + depth


def _resolve_zone_context(position: List[float], zones: List[Dict[str, Any]]) -> Dict[str, Any] | None:
    if not zones:
        return None
    for zone in zones:
        if _zone_contains(zone, position):
            return zone

    nearest: Dict[str, Any] | None = None
    nearest_distance = float("inf")
    for zone in zones:
        distance = distance3(position, _zone_center(zone))
        if distance < nearest_distance:
            nearest_distance = distance
            nearest = zone
    return nearest


def _module_bounds_2d(item: Dict[str, Any]) -> Dict[str, float]:
    position = point3(item.get("position"), (0.0, 0.0, 0.0))
    dimensions = item.get("dimensions") if isinstance(item.get("dimensions"), list) else []
    width = max(0.01, safe_number(dimensions[0] if len(dimensions) > 0 else item.get("length_m"), 1.0))
    depth = max(0.01, safe_number(dimensions[1] if len(dimensions) > 1 else item.get("depth_m"), 0.6))
    return {
        "min_x": position[0] - width * 0.5,
        "max_x": position[0] + width * 0.5,
        "min_y": position[1] - depth * 0.5,
        "max_y": position[1] + depth * 0.5,
    }


def _boxes_overlap_2d(a: Dict[str, Any], b: Dict[str, Any]) -> bool:
    return not (
        a["max_x"] <= b["min_x"]
        or a["min_x"] >= b["max_x"]
        or a["max_y"] <= b["min_y"]
        or a["min_y"] >= b["max_y"]
    )


def _normalize_furniture(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    dimensions = payload.get("dimensions") if isinstance(payload.get("dimensions"), list) else []
    furniture_type = safe_text(payload.get("type"), safe_text(payload.get("furniture_type"), "cabinet"))
    category = safe_text(payload.get("category"), furniture_type)
    material_hint = recommend_material_preset(
        "interior",
        category,
        tags=[category, furniture_type, safe_text(payload.get("material"))],
    )
    material_preset = safe_text(
        payload.get("material_preset"),
        safe_text(material_hint.get("material_id") if isinstance(material_hint, dict) else "", ""),
    )
    material_label = safe_text(
        payload.get("material_label"),
        safe_text(material_hint.get("label") if isinstance(material_hint, dict) else "", safe_text(payload.get("material"), "mdf")),
    )
    finish_preset = safe_text(
        payload.get("finish_preset"),
        safe_text(material_hint.get("finish") if isinstance(material_hint, dict) else "", _default_finish_preset(category, furniture_type)),
    )
    finish_label = safe_text(payload.get("finish_label"), _token_label(finish_preset, "Acabamento"))
    wall_layers = _normalize_wall_layers(payload, material_preset) if furniture_type == "wall" else []
    layer_thickness = sum(safe_number(item.get("thickness_m"), 0.0) for item in wall_layers)
    width = max(0.3, safe_number(dimensions[0] if len(dimensions) > 0 else payload.get("length_m"), 1.2))
    depth_default = layer_thickness if furniture_type == "wall" and layer_thickness > 0 else 0.6
    depth = max(0.02 if furniture_type == "wall" else 0.3, safe_number(dimensions[1] if len(dimensions) > 1 else payload.get("depth_m"), depth_default))
    height = max(0.1, safe_number(dimensions[2] if len(dimensions) > 2 else payload.get("height_m"), 0.9))
    position = point3(payload.get("position"), (index * 1.8, 0.0, 0.0))
    start_default = [position[0] - (width * 0.5), position[1], position[2]]
    end_default = [position[0] + (width * 0.5), position[1], position[2]]
    normalized = {
        "id": safe_text(payload.get("id"), f"FURN_{index + 1:03d}"),
        "type": furniture_type,
        "category": category,
        "position": position,
        "dimensions": [width, depth, height],
        "material": safe_text(payload.get("material"), "mdf"),
        "material_label": material_label,
        "material_preset": material_preset or None,
        "finish_preset": finish_preset,
        "finish_label": finish_label,
        "module_group": "cabinetry" if _is_cabinetry_item(category, furniture_type) else "furniture",
        "layout_role": safe_text(payload.get("layout_role"), "room_module"),
        "rotation_z": round(safe_number(payload.get("rotation_z"), 0.0), 6),
        "start": point3(payload.get("start"), start_default) if furniture_type in {"wall", "roof"} else None,
        "end": point3(payload.get("end"), end_default) if furniture_type in {"wall", "roof"} else None,
        "host_id": safe_text(payload.get("host_id")) or None,
        "host_type": safe_text(payload.get("host_type")) or None,
        "wall_cut": bool(payload.get("wall_cut", False)),
        "host_offset_m": round(safe_number(payload.get("host_offset_m"), 0.0), 6),
        "clearance_target_m": round(_clearance_target_m(category, furniture_type), 3),
        "wall_layers": wall_layers,
        "roof_slope_ratio": round(safe_number(payload.get("roof_slope_ratio"), 0.08), 6) if furniture_type == "roof" else None,
        "roof_pitch_deg": round(safe_number(payload.get("roof_pitch_deg"), 4.57), 6) if furniture_type == "roof" else None,
        "openings": [safe_text(item) for item in payload.get("openings", []) if safe_text(item)],
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields(normalized),
        element_id=normalized["id"],
        discipline="interior",
    )


def _normalize_zone(payload: Dict[str, Any], index: int) -> Dict[str, Any]:
    origin = point3(payload.get("origin") or payload.get("position"), (index * 6.0, 0.0, 0.0))
    width = max(2.0, safe_number(payload.get("width_m"), 4.0))
    depth = max(2.0, safe_number(payload.get("depth_m"), 3.0))
    normalized = {
        "id": safe_text(payload.get("id"), f"ZONE_{index + 1:03d}"),
        "name": safe_text(payload.get("name"), "Ambiente"),
        "origin": origin,
        "width_m": width,
        "depth_m": depth,
        "area_m2": round(width * depth, 3),
        "catalog": catalog_reference(payload),
        "ifc": ifc_reference(payload),
    }
    return apply_unified_element_contract(
        bind_unified_cost_fields({**normalized, "category": "zone", "type": "interior-layout"}),
        element_id=normalized["id"],
        discipline="interior",
    )


def _attach_room_context(furniture: List[Dict[str, Any]], zones: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    enriched: List[Dict[str, Any]] = []
    for item in furniture:
        payload = dict(item)
        position = point3(item.get("position"), (0.0, 0.0, 0.0))
        zone = _resolve_zone_context(position, zones)
        if zone:
            zone_id = safe_text(zone.get("id"))
            zone_name = safe_text(zone.get("name"), zone_id or "Ambiente")
            payload["space_id"] = safe_text(item.get("space_id"), zone_name)
            payload["room_context_id"] = zone_id
            payload["room_context_name"] = zone_name
            payload["placement_mode"] = "room_anchored"
            payload["placement_origin"] = zone.get("origin")
        else:
            payload["space_id"] = safe_text(item.get("space_id"), "INT_SPACE")
            payload["room_context_id"] = None
            payload["room_context_name"] = None
            payload["placement_mode"] = "free_layout"
            payload["placement_origin"] = None
        payload["clearance_status"] = "ready"
        enriched.append(payload)
    return enriched


def _room_contexts(furniture: List[Dict[str, Any]], zones: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    contexts: List[Dict[str, Any]] = []
    for zone in zones:
        zone_id = safe_text(zone.get("id"))
        zone_name = safe_text(zone.get("name"), zone_id or "Ambiente")
        zone_furniture = [
            item
            for item in furniture
            if safe_text(item.get("room_context_id")) == zone_id or safe_text(item.get("space_id")) == zone_name
        ]
        occupied_area = sum(
            safe_number(item.get("dimensions", [0, 0, 0])[0] if len(item.get("dimensions", [])) > 0 else 0.0, 0.0)
            * safe_number(item.get("dimensions", [0, 0, 0])[1] if len(item.get("dimensions", [])) > 1 else 0.0, 0.0)
            for item in zone_furniture
        )
        available_area = safe_number(zone.get("area_m2"), 0.0)
        circulation_clearance = max(0.6, (available_area - occupied_area) / max(len(zone_furniture), 1))
        cabinetry_items = [item for item in zone_furniture if safe_text(item.get("module_group")) == "cabinetry"]
        contexts.append(
            {
                "zone_id": zone_id,
                "zone_name": zone_name,
                "origin": zone.get("origin"),
                "width_m": safe_number(zone.get("width_m"), 0.0),
                "depth_m": safe_number(zone.get("depth_m"), 0.0),
                "area_m2": round(available_area, 3),
                "occupied_area_m2": round(occupied_area, 3),
                "circulation_clearance_m": round(circulation_clearance, 3),
                "furniture_count": len(zone_furniture),
                "cabinetry_count": len(cabinetry_items),
                "cabinetry_linear_m": round(
                    sum(
                        safe_number(item.get("dimensions", [0])[0] if len(item.get("dimensions", [])) > 0 else 0.0, 0.0)
                        for item in cabinetry_items
                    ),
                    3,
                ),
                "materials": sorted({safe_text(item.get("material_label"), safe_text(item.get("material"))) for item in zone_furniture if safe_text(item.get("material_label"), safe_text(item.get("material")))}),
                "finishes": sorted({safe_text(item.get("finish_label")) for item in zone_furniture if safe_text(item.get("finish_label"))}),
                "status": "ready" if circulation_clearance >= 0.9 else "warning",
            }
        )
    return contexts


def _collision_risk_count(furniture: List[Dict[str, Any]]) -> int:
    count = 0
    for index, left in enumerate(furniture):
        left_bounds = _module_bounds_2d(left)
        for right in furniture[index + 1:]:
            if _boxes_overlap_2d(left_bounds, _module_bounds_2d(right)):
                count += 1
    return count


def _analyze_layout(layout: Dict[str, Any]) -> Dict[str, Any]:
    furniture = layout.get("furniture", [])
    zones = layout.get("zones", [])
    occupied_area = sum(
        safe_number(item.get("dimensions", [0, 0, 0])[0], 0.0) * safe_number(item.get("dimensions", [0, 0, 0])[1], 0.0)
        for item in furniture
    )
    available_area = sum(safe_number(item.get("area_m2"), 0.0) for item in zones)
    circulation_clearance = max(0.6, (available_area - occupied_area) / max(len(furniture), 1))
    preset_story = _detect_layout_preset(safe_text(layout.get("layout_type")), safe_text(layout.get("space_id")))
    cabinetry_items = [item for item in furniture if safe_text(item.get("module_group")) == "cabinetry"]
    room_contexts = _room_contexts(furniture, zones)
    collision_risk_count = _collision_risk_count(furniture)
    ergonomic_notes: List[str] = []
    if circulation_clearance < 0.9:
        ergonomic_notes.append("Circulacao principal abaixo do alvo de conforto e acessibilidade.")
    if any(safe_text(item.get("category")).lower() == "furniture" for item in furniture) and occupied_area > available_area * 0.55:
        ergonomic_notes.append("Mobiliario denso: revisar afastamentos frente a portas e zonas de uso.")
    if collision_risk_count > 0:
        ergonomic_notes.append("Ha sobreposicao em planta entre modulos interiores; revisar posicionamento antes do publish.")
    if not ergonomic_notes:
        ergonomic_notes.append("Layout com leitura ergonomica coerente para demonstracao SAFE MODE.")
    return {
        "occupied_area_m2": round(occupied_area, 3),
        "available_area_m2": round(available_area, 3),
        "circulation_clearance_m": round(circulation_clearance, 3),
        "furniture_count": len(furniture),
        "zone_count": len(zones),
        "room_count": len(zones),
        "cabinetry_count": len(cabinetry_items),
        "cabinetry_linear_m": round(
            sum(
                safe_number(item.get("dimensions", [0])[0] if len(item.get("dimensions", [])) > 0 else 0.0, 0.0)
                for item in cabinetry_items
            ),
            3,
        ),
        "collision_risk_count": collision_risk_count,
        "material_palette": sorted({safe_text(item.get("material_label"), safe_text(item.get("material"))) for item in furniture if safe_text(item.get("material_label"), safe_text(item.get("material")))}),
        "finish_palette": sorted({safe_text(item.get("finish_label")) for item in furniture if safe_text(item.get("finish_label"))}),
        "room_contexts": room_contexts,
        "layout_ok": circulation_clearance >= 0.9,
        "preset_story": preset_story,
        "ergonomic_notes": ergonomic_notes,
    }


def _normalize_layout(payload: Dict[str, Any]) -> Dict[str, Any]:
    furniture = [_normalize_furniture(item, index) for index, item in enumerate(payload.get("furniture") or []) if isinstance(item, dict)]
    zones = [_normalize_zone(item, index) for index, item in enumerate(payload.get("zones") or []) if isinstance(item, dict)]
    furniture = _attach_room_context(furniture, zones)
    recommendations = [safe_text(item) for item in payload.get("recommendations", []) if safe_text(item)]
    layout_type = safe_text(payload.get("layout_type"), "furniture_layout")
    space_id = safe_text(payload.get("space_id"), "INT_SPACE")
    analysis = _analyze_layout(
        {
            "furniture": furniture,
            "zones": zones,
            "layout_type": layout_type,
            "space_id": space_id,
        }
    )
    return {
        "id": safe_text(payload.get("id"), make_id("INT")),
        "project_id": safe_text(payload.get("project_id")),
        "revision_id": safe_text(payload.get("revision_id")),
        "discipline": "interior",
        "space_id": space_id,
        "layout_type": layout_type,
        "furniture": [
            {
                **item,
                "clearance_status": (
                    "ready"
                    if safe_number(item.get("clearance_target_m"), 0.8) <= safe_number(analysis.get("circulation_clearance_m"), 0.0)
                    else "warning"
                ),
            }
            for item in furniture
        ],
        "zones": zones,
        "analysis": analysis,
        "recommendations": recommendations,
        "updated_at": utc_now_iso(),
    }


def _summary(store: Dict[str, Any]) -> Dict[str, Any]:
    layouts = store.get("layouts", [])
    latest = layouts[-1] if layouts else {}
    analysis = latest.get("analysis", {}) if isinstance(latest, dict) else {}
    return {
        "count": len(layouts),
        "latest_layout_id": latest.get("id"),
        "occupied_area_m2": analysis.get("occupied_area_m2", 0.0),
        "available_area_m2": analysis.get("available_area_m2", 0.0),
        "circulation_clearance_m": analysis.get("circulation_clearance_m", 0.0),
        "room_count": analysis.get("room_count", 0),
        "furniture_count": analysis.get("furniture_count", 0),
        "cabinetry_count": analysis.get("cabinetry_count", 0),
        "cabinetry_linear_m": analysis.get("cabinetry_linear_m", 0.0),
        "collision_risk_count": analysis.get("collision_risk_count", 0),
        "material_palette": analysis.get("material_palette", []),
        "finish_palette": analysis.get("finish_palette", []),
        "room_contexts": analysis.get("room_contexts", []),
        "preset_story": analysis.get("preset_story"),
        "ergonomic_notes": analysis.get("ergonomic_notes") or [],
    }


def _element_index(store: Dict[str, Any]) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    for layout in store.get("layouts", []):
        layout_id = safe_text(layout.get("id"))
        for item in layout.get("furniture", []):
            entries.append(
                element_index_entry(
                    safe_text(item.get("id")),
                    "furniture",
                    layout_id=layout_id,
                    discipline="interior",
                    catalog_item_id=item.get("catalog_item_id"),
                    family_id=item.get("family_id"),
                    sinapi_code=item.get("sinapi_code"),
                )
            )
        for zone in layout.get("zones", []):
            entries.append(
                element_index_entry(
                    safe_text(zone.get("id")),
                    "interior-layout",
                    layout_id=layout_id,
                    discipline="interior",
                    catalog_item_id=zone.get("catalog_item_id"),
                    family_id=zone.get("family_id"),
                    sinapi_code=zone.get("sinapi_code"),
                )
            )
    return entries


def _snapshot(project_id: str, revision_id: str, store: Dict[str, Any]) -> Dict[str, Any]:
    next_store = dict(store)
    next_store["summary"] = _summary(next_store)
    next_store["element_index"] = _element_index(next_store)
    latest_layout = next_store.get("layouts", [])[-1] if next_store.get("layouts") else {}
    latest_analysis = latest_layout.get("analysis", {}) if isinstance(latest_layout, dict) else {}
    next_store["materials"] = {
        "material_palette": latest_analysis.get("material_palette", []),
        "finish_palette": latest_analysis.get("finish_palette", []),
    }
    next_store["room_contexts"] = latest_analysis.get("room_contexts", [])
    next_store["updated_at"] = utc_now_iso()
    save_discipline_store(project_id, revision_id, "interior", next_store)
    return next_store


def get_interior_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    return _snapshot(project_id, revision_id, _load(project_id, revision_id))


def upsert_interior_layout(project_id: str, revision_id: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    store = _load(project_id, revision_id)
    layout = _normalize_layout(payload)
    layout["project_id"] = project_id
    layout["revision_id"] = revision_id
    store["layouts"] = upsert_item(store.get("layouts", []), layout)
    return _snapshot(project_id, revision_id, store)


def delete_interior_layout(project_id: str, revision_id: str, layout_id: str) -> Dict[str, Any]:
    store = _load(project_id, revision_id)
    layouts = [item for item in store.get("layouts", []) if isinstance(item, dict)]
    next_layouts = [item for item in layouts if safe_text(item.get("id")) != safe_text(layout_id)]
    if len(next_layouts) == len(layouts):
        raise ValueError(f"Layout {layout_id} not found")
    store["layouts"] = next_layouts
    return _snapshot(project_id, revision_id, store)

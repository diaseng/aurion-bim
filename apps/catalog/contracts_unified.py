from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, Mapping


IFC_CLASS_BY_CATEGORY = {
    "wall": "IfcWall",
    "door": "IfcDoor",
    "window": "IfcWindow",
    "slab": "IfcSlab",
    "roof": "IfcRoof",
    "stair": "IfcStair",
    "beam": "IfcBeam",
    "column": "IfcColumn",
    "foundation": "IfcFooting",
    "outlet": "IfcOutlet",
    "panel": "IfcElectricDistributionBoard",
    "light": "IfcLightFixture",
    "conduit": "IfcCableCarrierSegment",
    "pipe": "IfcPipeSegment",
    "fitting": "IfcPipeFitting",
    "pump": "IfcPump",
    "sanitary": "IfcSanitaryTerminal",
    "furniture": "IfcFurniture",
    "vegetation": "IfcGeographicElement",
    "pool": "IfcBuildingElementProxy",
}

UNIT_BY_CATEGORY = {
    "wall": "m2",
    "slab": "m2",
    "roof": "m2",
    "stair": "un",
    "door": "un",
    "window": "un",
    "beam": "m",
    "column": "m",
    "foundation": "m3",
    "outlet": "un",
    "panel": "un",
    "light": "un",
    "conduit": "m",
    "pipe": "m",
    "fitting": "un",
    "pump": "un",
    "sanitary": "un",
    "furniture": "un",
    "vegetation": "un",
    "pool": "m2",
}

QUANTITY_METHOD_BY_CATEGORY = {
    "wall": "area",
    "slab": "area",
    "roof": "area",
    "stair": "count",
    "door": "count",
    "window": "count",
    "beam": "length",
    "column": "height",
    "foundation": "volume",
    "outlet": "count",
    "panel": "count",
    "light": "count",
    "conduit": "length",
    "pipe": "length",
    "fitting": "count",
    "pump": "count",
    "sanitary": "count",
    "furniture": "count",
    "vegetation": "count",
    "pool": "area",
}


def _safe_text(value: Any, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def _safe_number(value: Any, fallback: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _safe_mapping(value: Any) -> Dict[str, Any]:
    return deepcopy(dict(value)) if isinstance(value, Mapping) else {}


def _safe_list3(value: Any, fallback: list[float] | None = None) -> list[float]:
    source = value if isinstance(value, (list, tuple)) else (fallback or [0.0, 0.0, 0.0])
    return [
        _safe_number(source[0] if len(source) > 0 else 0.0, 0.0),
        _safe_number(source[1] if len(source) > 1 else 0.0, 0.0),
        _safe_number(source[2] if len(source) > 2 else 0.0, 0.0),
    ]


def _default_ifc_class(payload: Mapping[str, Any]) -> str | None:
    explicit = _safe_text(payload.get("ifc_class"))
    if explicit:
        return explicit

    ifc_payload = _safe_mapping(payload.get("ifc"))
    if ifc_payload:
        return _safe_text(ifc_payload.get("entity_type")) or None

    category = _safe_text(payload.get("category")).lower()
    return IFC_CLASS_BY_CATEGORY.get(category)


def normalize_material_profile(payload: Mapping[str, Any]) -> Dict[str, Any]:
    profile = _safe_mapping(payload.get("material_profile"))
    if profile:
        return profile

    generation_metadata = _safe_mapping(payload.get("generation_metadata"))
    generation_material = _safe_mapping(generation_metadata.get("material_preset"))
    default_parameters = _safe_mapping(payload.get("default_parameters"))
    return {
        "material_preset": _safe_text(
            payload.get("material_preset")
            or default_parameters.get("material_preset")
            or generation_material.get("material_id")
        )
        or None,
        "material_label": _safe_text(
            payload.get("material")
            or default_parameters.get("material")
            or generation_material.get("label")
        )
        or None,
        "finish": _safe_text(generation_material.get("finish")) or None,
        "base_color": _safe_text(generation_material.get("base_color")) or None,
    }


def normalize_cost_composition(payload: Mapping[str, Any]) -> Dict[str, Any]:
    composition = _safe_mapping(payload.get("cost_composition"))
    sinapi_code = _safe_text(payload.get("sinapi_code") or composition.get("code"))
    category = _safe_text(payload.get("category")).lower()
    family_id = _safe_text(payload.get("family_id") or payload.get("family_type"))
    return {
        "code": sinapi_code or None,
        "unit": _safe_text(composition.get("unit"), UNIT_BY_CATEGORY.get(category, "un")),
        "quantity_method": _safe_text(
            composition.get("quantity_method"),
            QUANTITY_METHOD_BY_CATEGORY.get(category, "count"),
        ),
        "family_binding": _safe_text(composition.get("family_binding"), family_id) or None,
        "source": _safe_text(composition.get("source"), "catalog_mapping"),
    }


def normalize_ifc_properties(payload: Mapping[str, Any], ifc_class: str | None) -> Dict[str, Any]:
    properties = _safe_mapping(payload.get("ifc_properties"))
    if properties:
        if ifc_class and not properties.get("entity_type"):
            properties["entity_type"] = ifc_class
        return properties

    ifc_payload = _safe_mapping(payload.get("ifc"))
    if ifc_payload:
        if ifc_class and not ifc_payload.get("entity_type"):
            ifc_payload["entity_type"] = ifc_class
        return ifc_payload

    if not ifc_class:
        return {}
    return {"entity_type": ifc_class}


def normalize_geometry_ref(payload: Mapping[str, Any]) -> Dict[str, Any]:
    explicit = _safe_mapping(payload.get("geometry_ref"))
    if explicit:
        return explicit

    asset_representations = _safe_mapping(payload.get("asset_representations"))
    geometry_ref: Dict[str, Any] = {
        "type": _safe_text(payload.get("type") or payload.get("category") or payload.get("proxy_type"), "generic"),
        "proxy_type": _safe_text(payload.get("proxy_type")),
    }
    if asset_representations:
        geometry_ref["asset_representations"] = asset_representations
    if "position" in payload:
        geometry_ref["position"] = _safe_list3(payload.get("position"))
    if "start" in payload:
        geometry_ref["start"] = _safe_list3(payload.get("start"))
    if "end" in payload:
        geometry_ref["end"] = _safe_list3(payload.get("end"))
    if isinstance(payload.get("dimensions"), (list, tuple)):
        geometry_ref["dimensions"] = [_safe_number(item, 0.0) for item in payload.get("dimensions", [])[:3]]
    if isinstance(payload.get("dimensions_m"), Mapping):
        geometry_ref["dimensions_m"] = deepcopy(dict(payload.get("dimensions_m")))
    rotation_z = payload.get("rotation_z")
    if rotation_z is not None:
        geometry_ref["rotation_z"] = _safe_number(rotation_z, 0.0)
    return geometry_ref


def build_unified_catalog_contract(payload: Mapping[str, Any]) -> Dict[str, Any]:
    catalog_item_id = _safe_text(payload.get("catalog_item_id") or payload.get("item_id") or payload.get("id"))
    family_id = _safe_text(payload.get("family_id") or payload.get("family_type") or catalog_item_id)
    ifc_class = _default_ifc_class(payload)
    cost_composition = normalize_cost_composition(payload)
    sinapi_code = _safe_text(payload.get("sinapi_code") or cost_composition.get("code")) or None
    return {
        "family_id": family_id or None,
        "catalog_item_id": catalog_item_id or None,
        "ifc_class": ifc_class,
        "ifc_properties": normalize_ifc_properties(payload, ifc_class),
        "sinapi_code": sinapi_code,
        "cost_composition": cost_composition,
        "material_profile": normalize_material_profile(payload),
        "geometry_ref": normalize_geometry_ref(payload),
        "discipline": _safe_text(payload.get("discipline")) or None,
    }


def apply_unified_element_contract(
    payload: Mapping[str, Any],
    *,
    element_id: Any = None,
    discipline: str | None = None,
    geometry_ref: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    merged = deepcopy(dict(payload))
    if geometry_ref is not None:
        merged["geometry_ref"] = deepcopy(dict(geometry_ref))
    if discipline:
        merged["discipline"] = discipline
    unified = build_unified_catalog_contract(merged)
    merged.update(unified)
    merged["element_id"] = _safe_text(element_id or merged.get("element_id") or merged.get("id")) or None
    merged["discipline"] = _safe_text(merged.get("discipline"), discipline or "") or None
    return merged


def marketplace_ready(payload: Mapping[str, Any]) -> bool:
    preview = _safe_text(payload.get("thumbnail") or payload.get("preview_asset"))
    description = _safe_text(payload.get("description"))
    tags = payload.get("tags") if isinstance(payload.get("tags"), list) else []
    material_profile = _safe_mapping(payload.get("material_profile"))
    ifc_class = _safe_text(payload.get("ifc_class"))
    asset_representations = _safe_mapping(payload.get("asset_representations"))
    return bool(
        _safe_text(payload.get("name"))
        and _safe_text(payload.get("category"))
        and _safe_text(payload.get("discipline"))
        and preview
        and description
        and tags
        and material_profile
        and ifc_class
        and (
            _safe_text(asset_representations.get("hero_glb"))
            or _safe_text(asset_representations.get("full_glb"))
            or _safe_text(asset_representations.get("proxy_glb"))
        )
    )

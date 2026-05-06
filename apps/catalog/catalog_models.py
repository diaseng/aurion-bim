from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, Iterable, List, Mapping

from .contracts_unified import build_unified_catalog_contract, marketplace_ready
from apps.saturno.mapping_engine import bind_unified_cost_fields


SOURCE_TYPES = (
    "native",
    "blender_generated",
    "ifc_imported",
    "flora_real",
    "landscape_catalog_pilot",
    "external_reference",
)
ASSET_REPRESENTATION_KEYS = ("proxy_glb", "full_glb", "hero_glb", "metadata_json")


DISCIPLINE_ALIASES = {
    "interior": "interior",
    "lares": "interior",
    "vesta": "vesta",
    "electrical": "electrical",
    "jupiter": "electrical",
    "hydraulic": "hydraulic",
    "netuno": "hydraulic",
    "naiade": "naiade",
    "structural": "structural",
    "vulcano": "structural",
    "flora": "flora",
    "stadium": "stadium",
    "topos": "topos",
    "hermes": "hermes",
    "saturno": "saturno",
    "mercurio": "mercurio",
    "apolo": "apolo",
    "minerva": "minerva",
}


CATEGORY_ALIASES = {
    "door": "door",
    "doors": "door",
    "window": "window",
    "windows": "window",
    "wall": "wall",
    "walls": "wall",
    "roof": "roof",
    "roofs": "roof",
    "slab": "slab",
    "slabs": "slab",
    "stair": "stair",
    "stairs": "stair",
    "furniture": "furniture",
    "sanitary": "sanitary",
    "light": "light",
    "lights": "light",
    "outlet": "outlet",
    "outlets": "outlet",
    "beam": "beam",
    "beams": "beam",
    "column": "column",
    "columns": "column",
    "pipe": "pipe",
    "pipes": "pipe",
    "pump": "pump",
    "pumps": "pump",
    "pool": "pool",
    "pools": "pool",
    "foundation": "foundation",
    "foundations": "foundation",
    "panel": "panel",
    "panels": "panel",
    "conduit": "conduit",
    "conduits": "conduit",
    "fitting": "fitting",
    "fittings": "fitting",
    "vegetation": "vegetation",
    "tree": "vegetation",
    "trees": "vegetation",
    "shrub": "vegetation",
    "shrubs": "vegetation",
    "grass": "vegetation",
    "deck": "deck",
    "pergola": "pergola",
    "playground": "playground",
    "planter": "planter",
    "bench": "bench",
    "street_furniture": "street_furniture",
    "urban_furniture": "street_furniture",
    "landscape_element": "landscape_element",
    "hardscape": "hardscape",
    "water_feature": "water_feature",
    "aquatic_element": "water_feature",
    "water_mirror": "water_feature",
    "fountain": "water_feature",
    "pool_edge": "pool_edge",
    "sidewalk": "sidewalk",
    "terrain_stair": "terrain_stair",
    "fence": "fence",
    "kiosk": "kiosk",
    "footbridge": "footbridge",
    "bleacher": "bleacher",
    "drainage": "drainage",
    "drainage_channel": "drainage",
    "signage": "signage",
    "sign": "signage",
    "streetlight": "streetlight",
    "court": "court",
    "sports_equipment": "sports_equipment",
    "outdoor_asset": "outdoor_asset",
}


LEGACY_CODE_BACKED_ITEMS = [
    {
        "id": "furniture-sofa-basic",
        "name": "Sofa Basico",
        "discipline": "interior",
        "proxy_type": "furniture",
        "default_parameters": {
            "space_id": "LIVING_01",
            "layout_type": "furniture_layout",
            "furniture_type": "sofa",
            "dimensions": [1.8, 0.9, 0.85],
            "material": "fabric",
            "position": [0.0, 0.0, 0.0],
            "zone_width_m": 5.0,
            "zone_depth_m": 4.0,
        },
    },
    {
        "id": "door-single-basic",
        "name": "Porta Simples",
        "discipline": "interior",
        "proxy_type": "door",
        "default_parameters": {
            "space_id": "ACCESS_01",
            "layout_type": "door_layout",
            "furniture_type": "door",
            "dimensions": [0.9, 0.15, 2.1],
            "material": "wood",
            "position": [0.0, 0.0, 0.0],
            "zone_width_m": 3.0,
            "zone_depth_m": 2.0,
        },
    },
    {
        "id": "window-sliding-basic",
        "name": "Janela Basica",
        "discipline": "interior",
        "proxy_type": "window",
        "default_parameters": {
            "space_id": "FACADE_01",
            "layout_type": "window_layout",
            "furniture_type": "window",
            "dimensions": [1.2, 0.18, 1.0],
            "material": "aluminum",
            "position": [0.0, 0.0, 1.2],
            "zone_width_m": 3.0,
            "zone_depth_m": 2.0,
        },
    },
    {
        "id": "electrical-fixture-outlet",
        "name": "Tomada 127V",
        "discipline": "electrical",
        "proxy_type": "electrical-fixture",
        "default_parameters": {
            "point_type": "outlet",
            "power_w": 100.0,
            "voltage_v": 127.0,
            "circuit_id": "CIR_MAIN",
            "position": [0.0, 0.0, 0.3],
        },
    },
    {
        "id": "hydraulic-fixture-tap",
        "name": "Ponto Hidraulico",
        "discipline": "hydraulic",
        "proxy_type": "hydraulic-fixture",
        "default_parameters": {
            "network_type": "cold_water",
            "fixture_type": "tap",
            "flow_lpm": 6.0,
            "diameter_mm": 32.0,
            "position": [0.0, 0.0, 0.0],
        },
    },
]


def _safe_text(value: Any, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def _safe_bool(value: Any, fallback: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    normalized = _safe_text(value).lower()
    if normalized in {"1", "true", "yes", "y", "sim"}:
        return True
    if normalized in {"0", "false", "no", "n", "nao"}:
        return False
    return fallback


def _safe_number(value: Any, fallback: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return fallback


def _safe_list(value: Any) -> List[Any]:
    if isinstance(value, list):
        return deepcopy(value)
    if isinstance(value, tuple):
        return list(value)
    return []


def _normalized_path(value: Any) -> str | None:
    text = _safe_text(value)
    if not text:
        return None
    return text.replace("\\", "/")


def canonical_discipline(value: Any, fallback: str = "interior") -> str:
    normalized = _safe_text(value).lower()
    return DISCIPLINE_ALIASES.get(normalized, normalized or fallback)


def canonical_category(value: Any, *, proxy_type: Any = None, item_id: Any = None) -> str:
    normalized = _safe_text(value).lower()
    if normalized in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[normalized]

    proxy_normalized = _safe_text(proxy_type).lower()
    if proxy_normalized in CATEGORY_ALIASES:
        return CATEGORY_ALIASES[proxy_normalized]

    if proxy_normalized == "electrical-fixture":
        return "outlet"
    if proxy_normalized == "hydraulic-fixture":
        return "sanitary"

    item_hint = _safe_text(item_id).lower()
    for key, mapped in CATEGORY_ALIASES.items():
        if key and key in item_hint:
            return mapped
    return "furniture"


def canonical_proxy_type(category: str, discipline: str, raw_proxy_type: Any = None) -> str:
    explicit = _safe_text(raw_proxy_type).lower()
    if explicit:
        return explicit
    if discipline == "electrical":
        return "electrical-fixture"
    if discipline == "hydraulic" and category not in {"pump", "pool"}:
        return "hydraulic-fixture"
    return category or "furniture"


def infer_family_type(item_id: Any, category: str, raw_family_type: Any = None) -> str:
    explicit = _safe_text(raw_family_type)
    if explicit:
        return explicit

    tokens = [
        token
        for token in _safe_text(item_id).lower().replace("-", "_").split("_")
        if token and not token.isdigit()
    ]
    blacklist = {"basic", "default", category}
    for token in tokens:
        if token not in blacklist:
            return token
    return "basic"


def normalize_asset_representations(payload: Mapping[str, Any] | None) -> Dict[str, str | None]:
    source = payload or {}
    return {
        key: _normalized_path(source.get(key))
        for key in ASSET_REPRESENTATION_KEYS
    }


def _merge_default_parameters(
    defaults: Dict[str, Any],
    existing: Mapping[str, Any] | None,
) -> Dict[str, Any]:
    merged = dict(defaults)
    for key, value in (existing or {}).items():
        merged[str(key)] = deepcopy(value)
    return merged


def build_default_parameters(
    *,
    discipline: str,
    category: str,
    family_type: str,
    dimensions: Mapping[str, Any] | None = None,
    existing: Mapping[str, Any] | None = None,
) -> Dict[str, Any]:
    dims = dict(dimensions or {})
    if discipline == "electrical":
        point_type = "light" if category == "light" else "outlet"
        return _merge_default_parameters(
            {
                "point_type": point_type,
                "power_w": 36.0 if point_type == "light" else 100.0,
                "voltage_v": 127.0,
                "circuit_id": "CIR_MAIN",
                "position": [0.0, 0.0, 2.7 if point_type == "light" else 0.3],
            },
            existing,
        )

    if discipline == "hydraulic":
        if category == "pump":
            return _merge_default_parameters(
                {
                    "network_type": "cold_water",
                    "fixture_type": "pump",
                    "flow_lpm": 18.0,
                    "diameter_mm": 40.0,
                    "flow_rate_m3h": round(_safe_number(dims.get("flow_rate_m3h"), 2.0), 3),
                    "head_m": round(_safe_number(dims.get("head_m"), 12.0), 3),
                    "power_kw": round(_safe_number(dims.get("power_kw"), 0.75), 3),
                    "position": [0.0, 0.0, 0.0],
                },
                existing,
            )
        if category == "pool":
            return _merge_default_parameters(
                {
                    "network_type": "pool",
                    "fixture_type": "pool",
                    "flow_lpm": 25.0,
                    "diameter_mm": 75.0,
                    "position": [0.0, 0.0, 0.0],
                    "length_m": round(_safe_number(dims.get("length"), 6.0), 3),
                    "width_m": round(_safe_number(dims.get("width"), 3.0), 3),
                    "depth_m": round(_safe_number(dims.get("depth"), 1.5), 3),
                },
                existing,
            )
        if category == "pipe":
            length = round(_safe_number(dims.get("length"), 2.4), 3)
            diameter = round(_safe_number(dims.get("width"), 0.032) * 1000.0, 3)
            return _merge_default_parameters(
                {
                    "network_type": "cold_water",
                    "fixture_type": "pipe",
                    "flow_lpm": 12.0,
                    "diameter_mm": max(20.0, diameter),
                    "start": [-(length * 0.5), 0.0, 0.0],
                    "end": [length * 0.5, 0.0, 0.0],
                    "position": [0.0, 0.0, 0.0],
                },
                existing,
            )
        return _merge_default_parameters(
            {
                "network_type": "cold_water",
                "fixture_type": family_type if family_type != "basic" else "tap",
                "flow_lpm": 6.0,
                "diameter_mm": 32.0,
                "position": [0.0, 0.0, 0.0],
            },
            existing,
        )

    if discipline == "structural":
        if category == "beam":
            length = round(_safe_number(dims.get("length"), 6.0), 3)
            width = round(_safe_number(dims.get("width"), 0.24), 3)
            height = round(_safe_number(dims.get("depth"), 0.45), 3)
            return _merge_default_parameters(
                {
                    "position": [0.0, 0.0, 3.0],
                    "beam_length_m": length,
                    "start": [-(length * 0.5), 0.0, 3.0],
                    "end": [length * 0.5, 0.0, 3.0],
                    "width_m": width,
                    "height_m": height,
                },
                existing,
            )
        if category == "slab":
            return _merge_default_parameters(
                {
                    "position": [0.0, 0.0, -0.12],
                    "width_m": round(_safe_number(dims.get("length"), 4.0), 3),
                    "depth_m": round(_safe_number(dims.get("width"), 4.0), 3),
                    "height_m": round(_safe_number(dims.get("height"), 0.12), 3),
                    "kind": "ifc_slab_proxy",
                },
                existing,
            )
        return _merge_default_parameters(
            {
                "position": [0.0, 0.0, 0.0],
                "width_m": round(_safe_number(dims.get("width"), 0.3), 3),
                "depth_m": round(_safe_number(dims.get("depth"), 0.3), 3),
                "height_m": round(_safe_number(dims.get("height"), 3.2), 3),
                "foundation_width_m": 1.2,
                "foundation_depth_m": 1.2,
                "foundation_height_m": 0.6,
            },
            existing,
        )

    if discipline == "flora":
        if category == "vegetation":
            return _merge_default_parameters(
                {
                    "position": [0.0, 0.0, 0.0],
                    "species": family_type if family_type != "basic" else "especie_brasileira",
                    "height": round(_safe_number(dims.get("height"), 4.5), 3),
                    "canopy_radius": round(
                        max(_safe_number(dims.get("width"), 2.4), _safe_number(dims.get("depth"), 2.4)) * 0.5,
                        3,
                    ),
                    "zone_id": "PLANTING_01",
                    "species_group": "arborizacao_brasileira",
                    "biome": "mata_atlantica",
                    "maintenance_hint": "poda_semestral",
                    "shading_hint": "sombra_parcial",
                },
                existing,
            )
        if category in {"bench", "planter", "streetlight", "signage", "street_furniture"}:
            return _merge_default_parameters(
                {
                    "position": [0.0, 0.0, 0.0],
                    "rotation_deg": 0.0,
                    "zone_id": "FURNITURE_01",
                    "group_id": "OUTDOOR_SET_01",
                    "width_m": round(_safe_number(dims.get("width"), 1.2), 3),
                    "depth_m": round(_safe_number(dims.get("depth"), 0.8), 3),
                    "height_m": round(_safe_number(dims.get("height"), 1.0), 3),
                    "maintenance_hint": "inspecao_semestral",
                },
                existing,
            )
        return _merge_default_parameters(
            {
                "position": [0.0, 0.0, 0.0],
                "rotation_deg": 0.0,
                "zone_id": "HARDSCAPE_01",
                "group_id": "OUTDOOR_SET_01",
                "area": round(
                    max(1.0, _safe_number(dims.get("width"), 2.0) * _safe_number(dims.get("depth"), 2.0)),
                    3,
                ),
                "thickness": round(_safe_number(dims.get("thickness"), 0.12), 3),
                "preset": "outdoor_safe_mode",
                "permeability_class": "semi_permeavel",
                "maintenance_hint": "limpeza_mensal",
                "shading_hint": "sol_pleno",
                "drainage_role": "surface_runoff",
                "hardscape_family": family_type if family_type != "basic" else category,
                "width_m": round(_safe_number(dims.get("width"), 2.4), 3),
                "depth_m": round(_safe_number(dims.get("depth"), 2.4), 3),
                "height_m": round(_safe_number(dims.get("height"), _safe_number(dims.get("thickness"), 0.12)), 3),
                "align_to_terrain": True,
            },
            existing,
        )

    if discipline == "naiade":
        return _merge_default_parameters(
            {
                "position": [0.0, 0.0, 0.0],
                "rotation_deg": 0.0,
                "kind": "water_feature" if category == "water_feature" else category,
                "length_m": round(_safe_number(dims.get("width"), 4.0), 3),
                "width_m": round(_safe_number(dims.get("depth"), 2.8), 3),
                "depth_m": round(_safe_number(dims.get("height"), _safe_number(dims.get("depth"), 0.5)), 3),
                "deck_integration": "outdoor_edge",
                "waterproofing_hint": "manta_flexivel",
                "landscape_role": "ornamental_focus",
                "water_leisure_zone": "WATER_01",
            },
            existing,
        )

    if discipline == "stadium":
        if category == "court":
            return _merge_default_parameters(
                {
                    "position": [0.0, 0.0, 0.0],
                    "length_m": round(_safe_number(dims.get("width"), 28.0), 3),
                    "width_m": round(_safe_number(dims.get("depth"), 15.0), 3),
                    "surface_type": "synthetic",
                    "court_marking": "multi_sport",
                    "spectator_support": "bleacher_light",
                    "surrounding_zone": "outdoor_sports",
                },
                existing,
            )
        if category in {"bleacher", "outdoor_asset", "signage", "streetlight"}:
            return _merge_default_parameters(
                {
                    "position": [0.0, 0.0, 0.0],
                    "rotation_deg": 0.0,
                    "support_zone": "SUPPORT_01",
                    "lighting_hook_group": "field_main",
                    "drainage_hook_id": "DRN_MAIN",
                    "width_m": round(_safe_number(dims.get("width"), 2.4), 3),
                    "depth_m": round(_safe_number(dims.get("depth"), 1.2), 3),
                    "height_m": round(_safe_number(dims.get("height"), 1.2), 3),
                },
                existing,
            )
        return _merge_default_parameters(
            {
                "position": [0.0, 0.0, 0.0],
                "rotation_deg": 0.0,
                "support_zone": "SIDELINE",
                "width_m": round(_safe_number(dims.get("width"), 2.0), 3),
                "depth_m": round(_safe_number(dims.get("depth"), 0.8), 3),
                "height_m": round(_safe_number(dims.get("height"), 1.2), 3),
                "lighting_hook_id": "LGT_MAIN",
                "drainage_hook_id": "DRN_MAIN",
            },
            existing,
        )

    if category == "door":
        defaults = {
            "space_id": "ACCESS_01",
            "layout_type": "door_layout",
            "furniture_type": "door",
            "dimensions": [
                round(_safe_number(dims.get("width"), 0.9), 3),
                round(_safe_number(dims.get("thickness"), 0.15), 3),
                round(_safe_number(dims.get("height"), 2.1), 3),
            ],
            "material": "wood",
            "position": [0.0, 0.0, 0.0],
            "zone_width_m": 3.0,
            "zone_depth_m": 2.0,
        }
    elif category == "window":
        defaults = {
            "space_id": "FACADE_01",
            "layout_type": "window_layout",
            "furniture_type": "window",
            "dimensions": [
                round(_safe_number(dims.get("width"), 1.2), 3),
                round(_safe_number(dims.get("depth"), 0.18), 3),
                round(_safe_number(dims.get("height"), 1.0), 3),
            ],
            "material": "aluminum",
            "position": [0.0, 0.0, 1.2],
            "zone_width_m": 3.0,
            "zone_depth_m": 2.0,
        }
    elif category == "wall":
        defaults = {
            "space_id": "IFC_WALL_01",
            "layout_type": "ifc_wall_layout",
            "furniture_type": "wall",
            "dimensions": [
                round(_safe_number(dims.get("length"), 4.0), 3),
                round(_safe_number(dims.get("thickness"), _safe_number(dims.get("width"), 0.15)), 3),
                round(_safe_number(dims.get("height"), 2.8), 3),
            ],
            "material": "concrete",
            "position": [0.0, 0.0, 0.0],
            "zone_width_m": 6.0,
            "zone_depth_m": 6.0,
        }
    elif category == "roof":
        defaults = {
            "space_id": "ROOF_01",
            "layout_type": "roof_layout",
            "furniture_type": "roof",
            "dimensions": [
                round(_safe_number(dims.get("length"), 6.0), 3),
                round(_safe_number(dims.get("width"), 4.0), 3),
                round(_safe_number(dims.get("height"), 0.18), 3),
            ],
            "material": "tile",
            "material_preset": "ceramic_white_gloss",
            "position": [0.0, 0.0, 3.0],
            "roof_slope_ratio": round(_safe_number(dims.get("slope_ratio"), 0.08), 3),
            "zone_width_m": 8.0,
            "zone_depth_m": 6.0,
        }
    elif category == "stair":
        defaults = {
            "space_id": "CORE_01",
            "layout_type": "stair_layout",
            "furniture_type": "stair",
            "dimensions": [
                round(_safe_number(dims.get("run"), 3.6), 3),
                round(_safe_number(dims.get("width"), 1.1), 3),
                round(_safe_number(dims.get("rise"), 2.8), 3),
            ],
            "material": "concrete",
            "position": [0.0, 0.0, 0.0],
            "zone_width_m": 4.0,
            "zone_depth_m": 6.0,
        }
    else:
        defaults = {
            "space_id": "LIVING_01",
            "layout_type": "furniture_layout",
            "furniture_type": family_type if family_type != "basic" else "furniture",
            "dimensions": [
                round(_safe_number(dims.get("width"), 1.2), 3),
                round(_safe_number(dims.get("depth"), 0.8), 3),
                round(_safe_number(dims.get("height"), _safe_number(dims.get("seat_height"), 0.9)), 3),
            ],
            "material": "fabric",
            "position": [0.0, 0.0, 0.0],
            "zone_width_m": 5.0,
            "zone_depth_m": 4.0,
        }
    return _merge_default_parameters(defaults, existing)


def normalize_catalog_item(payload: Mapping[str, Any], *, fallback_source_ref: str | None = None) -> Dict[str, Any]:
    payload_with_cost = bind_unified_cost_fields(payload)
    item_id = _safe_text(payload.get("item_id") or payload.get("id") or payload.get("asset_id"))
    category = canonical_category(payload.get("category"), proxy_type=payload.get("proxy_type"), item_id=item_id)
    discipline = canonical_discipline(payload.get("discipline"))
    family_type = infer_family_type(item_id, category, payload.get("family_type"))
    source_type = _safe_text(payload.get("source_type"), "native").lower()
    if source_type not in SOURCE_TYPES:
        source_type = "external_reference"

    asset_representations = normalize_asset_representations(payload.get("asset_representations"))
    preview_asset = (
        _normalized_path(payload.get("preview_asset"))
        or asset_representations.get("hero_glb")
        or asset_representations.get("full_glb")
        or asset_representations.get("proxy_glb")
    )
    dimensions = payload.get("dimensions_m") if isinstance(payload.get("dimensions_m"), Mapping) else {}
    default_parameters = build_default_parameters(
        discipline=discipline,
        category=category,
        family_type=family_type,
        dimensions=dimensions,
        existing=payload.get("default_parameters") if isinstance(payload.get("default_parameters"), Mapping) else {},
    )

    tags = []
    for value in payload.get("tags") or []:
        normalized = _safe_text(value)
        if normalized and normalized not in tags:
            tags.append(normalized)

    generation_metadata = (
        deepcopy(dict(payload.get("generation_metadata")))
        if isinstance(payload.get("generation_metadata"), Mapping)
        else {}
    )
    if payload.get("generated_with"):
        generation_metadata.setdefault("generated_with", _safe_text(payload.get("generated_with")))
    if payload.get("source_hint"):
        generation_metadata.setdefault("source_hint", _safe_text(payload.get("source_hint")))
    if isinstance(dimensions, Mapping) and dimensions:
        generation_metadata.setdefault("dimensions_m", deepcopy(dict(dimensions)))

    technical_dimensions = (
        deepcopy(dict(payload.get("dimensions")))
        if isinstance(payload.get("dimensions"), Mapping)
        else {
            "width": dimensions.get("width") or dimensions.get("length"),
            "height": dimensions.get("height"),
            "depth": dimensions.get("depth"),
            "thickness": dimensions.get("thickness") or dimensions.get("depth"),
            "diameter": dimensions.get("diameter"),
        }
    )
    performance_fields = (
        deepcopy(dict(payload.get("performance_fields")))
        if isinstance(payload.get("performance_fields"), Mapping)
        else {}
    )
    maintenance_data = (
        deepcopy(dict(payload.get("maintenance_data")))
        if isinstance(payload.get("maintenance_data"), Mapping)
        else {"summary": _safe_text(payload.get("maintenance_hint"))}
        if _safe_text(payload.get("maintenance_hint"))
        else {}
    )
    product_line = _safe_text(payload.get("product_line")) or _safe_text(payload.get("family_id")) or family_type
    performance_class = (
        _safe_text(payload.get("performance_class"))
        or _safe_text(performance_fields.get("structural_class"))
        or _safe_text(performance_fields.get("pressure_class"))
        or _safe_text(performance_fields.get("fire_rating"))
        or None
    )
    rules_applicable = _safe_list(payload.get("rules_applicable"))
    abnt_norms_applicable = _safe_list(payload.get("abnt_norms_applicable"))

    normalized = {
        "id": item_id,
        "item_id": item_id,
        "name": _safe_text(payload.get("name") or payload.get("display_name") or item_id, item_id),
        "category": category,
        "discipline": discipline,
        "family_type": family_type,
        "version": _safe_text(payload.get("version"), "v1"),
        "proxy_type": canonical_proxy_type(category, discipline, payload.get("proxy_type")),
        "default_parameters": default_parameters,
        "asset_representations": asset_representations,
        "preview_asset": preview_asset,
        "tags": tags,
        "source_type": source_type,
        "source_ref": _safe_text(payload.get("source_ref"), fallback_source_ref or "") or None,
        "placeholder": _safe_bool(payload.get("placeholder"), False),
        "generation_metadata": generation_metadata,
        "lod": int(_safe_number(payload.get("lod"), 0.0)) or None,
        "manufacturer": _safe_text(payload.get("manufacturer")) or None,
        "product_line": product_line,
        "performance_class": performance_class,
        "maintenance_data": maintenance_data,
        "technical_name": _safe_text(payload.get("technical_name")) or None,
        "technical_spec_path": _normalized_path(payload.get("technical_spec_path")),
        "dimensions": technical_dimensions,
        "performance_fields": performance_fields,
        "rules_applicable": rules_applicable,
        "abnt_norms_applicable": abnt_norms_applicable,
    }
    normalized.update(
        build_unified_catalog_contract(
            {
                **normalized,
                "family_id": _safe_text(payload.get("family_id"), family_type),
                "sinapi_code": payload_with_cost.get("sinapi_code"),
                "cost_composition": payload_with_cost.get("cost_composition"),
                "material_profile": payload.get("material_profile"),
                "ifc_class": payload.get("ifc_class"),
                "ifc_properties": payload.get("ifc_properties"),
                "geometry_ref": payload.get("geometry_ref"),
            }
        )
    )
    normalized["description"] = _safe_text(
        payload.get("description"),
        f"{normalized['name']} | {discipline} | {category} | SAFE MODE.",
    )
    normalized["thumbnail"] = (
        _normalized_path(payload.get("thumbnail"))
        or normalized["preview_asset"]
        or normalized["asset_representations"].get("hero_glb")
        or normalized["asset_representations"].get("full_glb")
        or normalized["asset_representations"].get("proxy_glb")
    )
    normalized["ifc_compatible"] = bool(normalized.get("ifc_class"))
    normalized["marketplace_ready"] = marketplace_ready(normalized)
    return normalized


def catalog_placement_metadata(item: Mapping[str, Any] | None) -> Dict[str, Any]:
    payload = item or {}
    placement = {
        "item_id": _safe_text(payload.get("item_id") or payload.get("id")),
        "name": _safe_text(payload.get("name")),
        "category": _safe_text(payload.get("category")),
        "discipline": _safe_text(payload.get("discipline")),
        "family_type": _safe_text(payload.get("family_type")),
        "version": _safe_text(payload.get("version")),
        "source_type": _safe_text(payload.get("source_type")),
        "source_ref": _safe_text(payload.get("source_ref")) or None,
        "preview_asset": _normalized_path(payload.get("preview_asset")),
        "placeholder": _safe_bool(payload.get("placeholder"), False),
        "asset_representations": normalize_asset_representations(payload.get("asset_representations")),
        "description": _safe_text(payload.get("description")),
        "thumbnail": _normalized_path(payload.get("thumbnail")),
        "lod": int(_safe_number(payload.get("lod"), 0.0)) or None,
        "ifc_compatible": _safe_bool(payload.get("ifc_compatible"), False),
        "marketplace_ready": _safe_bool(payload.get("marketplace_ready"), False),
        "manufacturer": _safe_text(payload.get("manufacturer")) or None,
        "product_line": _safe_text(payload.get("product_line")) or None,
        "performance_class": _safe_text(payload.get("performance_class")) or None,
        "maintenance_data": deepcopy(dict(payload.get("maintenance_data"))) if isinstance(payload.get("maintenance_data"), Mapping) else {},
        "technical_name": _safe_text(payload.get("technical_name")) or None,
        "technical_spec_path": _normalized_path(payload.get("technical_spec_path")),
        "dimensions": deepcopy(dict(payload.get("dimensions"))) if isinstance(payload.get("dimensions"), Mapping) else {},
        "performance_fields": deepcopy(dict(payload.get("performance_fields"))) if isinstance(payload.get("performance_fields"), Mapping) else {},
        "rules_applicable": _safe_list(payload.get("rules_applicable")),
        "abnt_norms_applicable": _safe_list(payload.get("abnt_norms_applicable")),
    }
    placement.update(
        build_unified_catalog_contract(
            {
                **placement,
                "family_id": payload.get("family_id"),
                "sinapi_code": payload.get("sinapi_code"),
                "cost_composition": payload.get("cost_composition"),
                "material_profile": payload.get("material_profile"),
                "ifc_class": payload.get("ifc_class"),
                "ifc_properties": payload.get("ifc_properties"),
                "geometry_ref": payload.get("geometry_ref"),
            }
        )
    )
    return placement


def infer_search_tokens(item: Mapping[str, Any]) -> Iterable[str]:
    tags = item.get("tags") or []
    asset_representations = item.get("asset_representations") or {}
    yield _safe_text(item.get("id"))
    yield _safe_text(item.get("item_id"))
    yield _safe_text(item.get("name"))
    yield _safe_text(item.get("category"))
    yield _safe_text(item.get("discipline"))
    yield _safe_text(item.get("family_type"))
    yield _safe_text(item.get("proxy_type"))
    yield _safe_text(item.get("source_type"))
    yield _safe_text(item.get("version"))
    yield _safe_text(item.get("source_ref"))
    yield _safe_text(item.get("description"))
    yield _safe_text(item.get("thumbnail"))
    yield _safe_text(item.get("ifc_class"))
    yield _safe_text(item.get("sinapi_code"))
    yield _safe_text(item.get("manufacturer"))
    yield _safe_text(item.get("product_line"))
    yield _safe_text(item.get("performance_class"))
    yield _safe_text(item.get("technical_name"))
    yield _safe_text(item.get("technical_spec_path"))
    dimensions = item.get("dimensions") if isinstance(item.get("dimensions"), Mapping) else {}
    performance_fields = item.get("performance_fields") if isinstance(item.get("performance_fields"), Mapping) else {}
    for value in dimensions.values():
        yield _safe_text(value)
    for value in performance_fields.values():
        yield _safe_text(value)
    for value in (item.get("maintenance_data") or {}).values() if isinstance(item.get("maintenance_data"), Mapping) else []:
        yield _safe_text(value)
    for value in item.get("rules_applicable") or []:
        yield _safe_text(value)
    for value in item.get("abnt_norms_applicable") or []:
        yield _safe_text(value)
    for key in ASSET_REPRESENTATION_KEYS:
        yield _safe_text(asset_representations.get(key))
    for tag in tags:
        yield _safe_text(tag)

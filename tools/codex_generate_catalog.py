from __future__ import annotations

import argparse
import json
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping


ROOT = Path(__file__).resolve().parents[1]
CATALOG_ROOT = ROOT / "catalog"
LIBRARY_INDEX_PATH = ROOT / "aurion_data" / "bim_library" / "catalog.json"
CORE_LIBRARY_MANIFEST_PATH = ROOT / "aurion_data" / "bim_library" / "core_bim_infra_predial" / "catalog.json"
SINAPI_TABLE_PATH = ROOT / "apps" / "saturno" / "sinapi_table.json"


TARGET_SPECS: List[Dict[str, Any]] = [
    {"group": "architecture", "folder": "walls", "discipline": "vesta", "category": "wall", "count": 80},
    {"group": "architecture", "folder": "doors", "discipline": "vesta", "category": "door", "count": 120},
    {"group": "architecture", "folder": "windows", "discipline": "vesta", "category": "window", "count": 120},
    {"group": "architecture", "folder": "slabs", "discipline": "vesta", "category": "slab", "count": 60},
    {"group": "architecture", "folder": "roofs", "discipline": "vesta", "category": "roof", "count": 60},
    {"group": "architecture", "folder": "stairs", "discipline": "vesta", "category": "stair", "count": 20},
    {"group": "structure", "folder": "beams", "discipline": "structural", "category": "beam", "count": 80},
    {"group": "structure", "folder": "columns", "discipline": "structural", "category": "column", "count": 80},
    {"group": "structure", "folder": "foundations", "discipline": "structural", "category": "foundation", "count": 24},
    {"group": "structure", "folder": "slabs", "discipline": "structural", "category": "slab", "count": 24},
    {"group": "electrical", "folder": "outlets", "discipline": "electrical", "category": "outlet", "count": 60},
    {"group": "electrical", "folder": "panels", "discipline": "electrical", "category": "panel", "count": 20},
    {"group": "electrical", "folder": "conduits", "discipline": "electrical", "category": "conduit", "count": 40},
    {"group": "electrical", "folder": "lighting", "discipline": "electrical", "category": "light", "count": 60},
    {"group": "hydraulic", "folder": "pipes", "discipline": "hydraulic", "category": "pipe", "count": 40},
    {"group": "hydraulic", "folder": "fittings", "discipline": "hydraulic", "category": "fitting", "count": 40},
    {"group": "hydraulic", "folder": "fixtures", "discipline": "hydraulic", "category": "sanitary", "count": 60},
    {"group": "hydraulic", "folder": "pumps", "discipline": "hydraulic", "category": "pump", "count": 20},
    {"group": "interior", "folder": "furniture", "discipline": "interior", "category": "furniture", "count": 60},
    {"group": "interior", "folder": "kitchens", "discipline": "interior", "category": "furniture", "count": 30},
    {"group": "interior", "folder": "bathrooms", "discipline": "interior", "category": "furniture", "count": 30},
    {"group": "flora", "folder": "trees", "discipline": "flora", "category": "vegetation", "count": 60},
    {"group": "flora", "folder": "shrubs", "discipline": "flora", "category": "vegetation", "count": 40},
    {"group": "flora", "folder": "grass", "discipline": "flora", "category": "vegetation", "count": 20},
]


FAMILY_CYCLES: Dict[str, List[str]] = {
    "wall": ["wall_brick_14cm", "wall_block_19cm", "wall_brick_14cm", "wall_block_19cm"],
    "door": ["door_single_standard", "door_sliding_standard", "door_pivot_standard", "door_fire_standard"],
    "window": ["window_sliding_standard", "window_casement_standard", "window_fixed_standard", "window_maxim_air_standard"],
    "slab": ["slab_concrete_12cm", "slab_concrete_12cm", "slab_concrete_12cm", "slab_composite_light"],
    "roof": ["roof_fibercement_light", "roof_fibercement_light", "roof_ceramic_gable", "roof_metal_zip"],
    "stair": ["stair_concrete_basic", "stair_concrete_basic", "stair_steel_u", "stair_compact_u"],
    "beam": ["beam_rc_rect", "beam_rc_rect", "beam_rc_rect", "beam_steel_i"],
    "column": ["column_rc_rect", "column_rc_rect", "column_rc_rect", "column_steel_h"],
    "foundation": ["foundation_footing_rc", "foundation_footing_rc", "foundation_footing_rc", "foundation_strip_rc"],
    "outlet": ["electrical_outlet_standard", "electrical_outlet_standard", "electrical_outlet_standard", "electrical_outlet_floor"],
    "panel": ["electrical_panel_board_small", "electrical_panel_board_small", "electrical_panel_board_small", "electrical_panel_main"],
    "conduit": ["electrical_conduit_pvc_25mm", "electrical_conduit_pvc_25mm", "electrical_conduit_pvc_25mm", "electrical_conduit_pvc_32mm"],
    "light": ["electrical_light_led_panel", "electrical_light_led_panel", "electrical_light_led_panel", "electrical_light_linear"],
    "pipe": ["hydraulic_pipe_pvc_25mm", "hydraulic_pipe_pvc_25mm", "hydraulic_pipe_pvc_25mm", "hydraulic_pipe_ppr_32mm"],
    "fitting": ["hydraulic_fitting_elbow_90", "hydraulic_fitting_elbow_90", "hydraulic_fitting_elbow_90", "hydraulic_fitting_tee"],
    "sanitary": ["hydraulic_fixture_basin", "hydraulic_fixture_basin", "hydraulic_fixture_toilet", "hydraulic_fixture_sink"],
    "pump": ["hydraulic_pump_booster", "hydraulic_pump_booster", "hydraulic_pump_booster", "hydraulic_pump_recirculation"],
    "furniture": ["furniture_workstation", "furniture_compact_sofa", "furniture_modular_shelf", "furniture_meeting_table"],
    "vegetation": ["tree_native_medium", "shrub_ornamental_round", "grass_bermuda_roll", "tree_tropical_tall"],
}


CATEGORY_DIMENSIONS: Dict[str, Dict[str, float]] = {
    "wall": {"length": 3.6, "height": 2.8, "depth": 0.14},
    "door": {"width": 0.9, "height": 2.1, "depth": 0.05},
    "window": {"width": 1.2, "height": 1.2, "depth": 0.12},
    "slab": {"width": 4.0, "depth": 4.0, "height": 0.12},
    "roof": {"width": 4.2, "depth": 5.4, "height": 0.18},
    "stair": {"width": 1.2, "depth": 3.8, "height": 3.1},
    "beam": {"length": 6.0, "width": 0.22, "height": 0.45},
    "column": {"width": 0.25, "depth": 0.25, "height": 3.1},
    "foundation": {"width": 1.2, "depth": 1.2, "height": 0.4},
    "outlet": {"width": 0.11, "depth": 0.05, "height": 0.11},
    "panel": {"width": 0.35, "depth": 0.16, "height": 0.55},
    "conduit": {"length": 3.0, "width": 0.025, "height": 0.025},
    "light": {"width": 0.6, "depth": 0.6, "height": 0.09},
    "pipe": {"length": 3.0, "width": 0.025, "height": 0.025},
    "fitting": {"width": 0.08, "depth": 0.08, "height": 0.08},
    "sanitary": {"width": 0.55, "depth": 0.65, "height": 0.85},
    "pump": {"width": 0.42, "depth": 0.34, "height": 0.56},
    "furniture": {"width": 1.2, "depth": 0.6, "height": 0.78},
    "vegetation": {"width": 0.9, "depth": 0.9, "height": 2.8},
}


CATEGORY_TEMPLATE_FALLBACK = {
    "wall": "beam",
    "slab": "beam",
    "roof": "beam",
    "foundation": "column",
    "panel": "outlet",
    "conduit": "beam",
    "fitting": "beam",
    "vegetation": "furniture",
}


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
    "conduit": "IfcCableCarrierSegment",
    "light": "IfcLightFixture",
    "pipe": "IfcPipeSegment",
    "fitting": "IfcPipeFitting",
    "sanitary": "IfcSanitaryTerminal",
    "pump": "IfcPump",
    "furniture": "IfcFurniture",
    "vegetation": "IfcGeographicElement",
}


def _ts() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _safe_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return deepcopy(default)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return deepcopy(default)


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def _load_core_asset_profiles() -> Dict[str, Dict[str, str]]:
    payload = _load_json(CORE_LIBRARY_MANIFEST_PATH, default={})
    items = payload.get("items") if isinstance(payload, Mapping) else []
    profiles: Dict[str, Dict[str, str]] = {}
    if not isinstance(items, list):
        return profiles
    category_aliases = {
        "doors": "door",
        "windows": "window",
        "stairs": "stair",
        "furniture": "furniture",
        "sanitary": "sanitary",
        "lighting": "light",
        "lights": "light",
        "outlets": "outlet",
        "beams": "beam",
        "columns": "column",
        "pumps": "pump",
        "pools": "pool",
    }
    for item in items:
        if not isinstance(item, Mapping):
            continue
        raw_category = str(item.get("category") or "").strip().lower()
        category = category_aliases.get(raw_category, raw_category)
        current_profiles = item.get("profiles") if isinstance(item.get("profiles"), Mapping) else {}
        if category and all(current_profiles.get(profile) for profile in ("proxy", "full", "hero")) and category not in profiles:
            profiles[category] = {
                "proxy": str(current_profiles.get("proxy")),
                "full": str(current_profiles.get("full")),
                "hero": str(current_profiles.get("hero")),
            }
    for category, fallback in CATEGORY_TEMPLATE_FALLBACK.items():
        if category not in profiles and fallback in profiles:
            profiles[category] = dict(profiles[fallback])
    return profiles


def _load_sinapi_table() -> Dict[str, Dict[str, Any]]:
    payload = _load_json(SINAPI_TABLE_PATH, default={})
    if not isinstance(payload, Mapping):
        return {}
    return {
        str(key).strip().lower(): dict(value)
        for key, value in payload.items()
        if str(key).strip() and isinstance(value, Mapping)
    }


def _catalog_item_id(spec: Mapping[str, Any], family_id: str, index: int) -> str:
    return f"{spec['discipline']}_{spec['folder']}_{family_id}_{index + 1:03d}"


def _family_cycle(category: str) -> List[str]:
    return FAMILY_CYCLES.get(category, [f"{category}_basic"])


def _base_dimensions(category: str, family_id: str, index: int) -> Dict[str, float]:
    dims = dict(CATEGORY_DIMENSIONS.get(category, {"width": 1.0, "depth": 1.0, "height": 1.0}))
    modifier = 1.0 + ((index % 7) * 0.03)
    return {
        key: round(float(value) * modifier, 3)
        for key, value in dims.items()
    }


def _material_profile(spec: Mapping[str, Any], category: str, family_id: str, index: int) -> Dict[str, Any]:
    palette = {
        "vesta": ["#D9D2C3", "#8F8573", "#F4F1EB"],
        "structural": ["#B4B8BF", "#7C828C", "#E3E7ED"],
        "electrical": ["#F4D35E", "#243B53", "#F7F9FC"],
        "hydraulic": ["#4DA8DA", "#0F4C75", "#EAF6FF"],
        "interior": ["#C8B6A6", "#6D4C41", "#F7F2EE"],
        "flora": ["#7BC043", "#517C2D", "#DDF4C7"],
    }
    preset = f"{spec['discipline']}_{category}_{(index % 4) + 1}"
    return {
        "material_id": preset,
        "label": family_id.replace("_", " ").title(),
        "category": spec["discipline"],
        "palette": palette.get(str(spec["discipline"]), ["#D0D7E2", "#64748B", "#F8FAFC"]),
        "finish": "matte" if category in {"wall", "slab", "foundation", "conduit", "pipe"} else "satin",
    }


def _description(spec: Mapping[str, Any], family_id: str, index: int) -> str:
    return (
        f"{spec['group'].title()} | {spec['folder']} | family {family_id} | "
        f"variant {index + 1:03d} | SAFE MODE catalog generated for Sprint 45."
    )


def _lod(index: int) -> int:
    return [100, 200, 300][index % 3]


def _sinapi_payload(sinapi_table: Mapping[str, Dict[str, Any]], family_id: str, category: str) -> Dict[str, Any]:
    entry = dict(sinapi_table.get(family_id.lower(), {}))
    if entry:
        return {
            "sinapi_code": entry.get("sinapi_code"),
            "cost_composition": {
                "code": entry.get("sinapi_code"),
                "unit": entry.get("unit"),
                "quantity_method": entry.get("quantity_method") or (
                    "area" if category in {"wall", "slab", "roof"} else "length" if category in {"beam", "pipe", "conduit"} else "height" if category == "column" else "volume" if category == "foundation" else "count"
                ),
                "source": "sinapi_table",
                "composition": list(entry.get("composition") or []),
            },
        }
    fallback_binding = {
        "door": {"code": "SINAPI_003", "unit": "un", "quantity_method": "count"},
        "window": {"code": "SINAPI_004", "unit": "un", "quantity_method": "count"},
        "wall": {"code": "SINAPI_001", "unit": "m2", "quantity_method": "area"},
        "slab": {"code": "SINAPI_002", "unit": "m2", "quantity_method": "area"},
        "beam": {"code": "SINAPI_002", "unit": "m", "quantity_method": "length"},
        "column": {"code": "SINAPI_002", "unit": "m", "quantity_method": "height"},
        "roof": {"code": "CUSTOM_ARCH_ROOF_LIGHT", "unit": "m2", "quantity_method": "area"},
        "stair": {"code": "CUSTOM_ARCH_STAIR", "unit": "un", "quantity_method": "count"},
        "foundation": {"code": "CUSTOM_STRUCT_FOUNDATION", "unit": "m3", "quantity_method": "volume"},
        "outlet": {"code": "CUSTOM_ELEC_OUTLET", "unit": "un", "quantity_method": "count"},
        "light": {"code": "CUSTOM_ELEC_LIGHT", "unit": "un", "quantity_method": "count"},
        "panel": {"code": "CUSTOM_ELEC_PANEL", "unit": "un", "quantity_method": "count"},
        "conduit": {"code": "CUSTOM_ELEC_CONDUIT", "unit": "m", "quantity_method": "length"},
        "pipe": {"code": "CUSTOM_HYD_PIPE", "unit": "m", "quantity_method": "length"},
        "fitting": {"code": "CUSTOM_HYD_FITTING", "unit": "un", "quantity_method": "count"},
        "sanitary": {"code": "CUSTOM_HYD_FIXTURE", "unit": "un", "quantity_method": "count"},
        "pump": {"code": "CUSTOM_HYD_PUMP", "unit": "un", "quantity_method": "count"},
    }.get(category)
    if fallback_binding:
        return {
            "sinapi_code": fallback_binding["code"],
            "cost_composition": {
                "code": fallback_binding["code"],
                "unit": fallback_binding["unit"],
                "quantity_method": fallback_binding["quantity_method"],
                "source": "fallback_category",
            },
        }
    return {"sinapi_code": None, "cost_composition": None}


def _tags(spec: Mapping[str, Any], category: str, family_id: str, index: int) -> List[str]:
    return [
        str(spec["group"]),
        str(spec["folder"]),
        str(spec["discipline"]),
        category,
        family_id,
        f"lod-{_lod(index)}",
        "safe-mode",
        "catalog-generated",
    ]


def _asset_profiles(asset_map: Mapping[str, Dict[str, str]], category: str) -> Dict[str, str]:
    profiles = asset_map.get(category) or asset_map.get(CATEGORY_TEMPLATE_FALLBACK.get(category, "")) or {}
    return {
        "proxy": str(profiles.get("proxy") or ""),
        "full": str(profiles.get("full") or ""),
        "hero": str(profiles.get("hero") or ""),
    }


def _build_item(
    spec: Mapping[str, Any],
    *,
    index: int,
    family_id: str,
    asset_map: Mapping[str, Dict[str, str]],
    sinapi_table: Mapping[str, Dict[str, Any]],
) -> Dict[str, Any]:
    category = str(spec["category"])
    catalog_item_id = _catalog_item_id(spec, family_id, index)
    dimensions_m = _base_dimensions(category, family_id, index)
    profiles = _asset_profiles(asset_map, category)
    sinapi_payload = _sinapi_payload(sinapi_table, family_id, category)
    asset_representations = {
        "proxy_glb": profiles.get("proxy") or None,
        "full_glb": profiles.get("full") or None,
        "hero_glb": profiles.get("hero") or None,
    }
    return {
        "catalog_item_id": catalog_item_id,
        "asset_id": catalog_item_id,
        "display_name": catalog_item_id.replace("_", " ").title(),
        "description": _description(spec, family_id, index),
        "discipline": spec["discipline"],
        "category": category,
        "family_id": family_id,
        "family_type": family_id,
        "placeholder": True,
        "source_hint": "tools/codex_generate_catalog.py",
        "generated_with": "Codex catalog generator (shared fallback assets)",
        "dimensions_m": dimensions_m,
        "profiles": profiles,
        "tags": _tags(spec, category, family_id, index),
        "lod": _lod(index),
        "ifc_class": IFC_CLASS_BY_CATEGORY.get(category, "IfcBuildingElementProxy"),
        "sinapi_code": sinapi_payload["sinapi_code"],
        "cost_composition": sinapi_payload["cost_composition"],
        "material_profile": _material_profile(spec, category, family_id, index),
        "geometry_ref": {
            "type": category,
            "proxy_type": category,
            "dimensions_m": dimensions_m,
            "asset_representations": asset_representations,
            "orientation": "aurion_canonical",
            "pivot": "center_bottom",
            "units": "meters",
        },
    }


def _build_recipe(item: Mapping[str, Any]) -> Dict[str, Any]:
    geometry_ref = item.get("geometry_ref") if isinstance(item.get("geometry_ref"), Mapping) else {}
    dimensions_m = geometry_ref.get("dimensions_m") if isinstance(geometry_ref.get("dimensions_m"), Mapping) else {}
    return {
        "catalog_item_id": item.get("catalog_item_id"),
        "family_id": item.get("family_id"),
        "discipline": item.get("discipline"),
        "category": item.get("category"),
        "lod": item.get("lod"),
        "dimensions_m": dimensions_m,
        "material_profile": item.get("material_profile"),
        "output_profiles": ["proxy_glb", "full_glb", "hero_glb"],
        "safe_mode_asset_strategy": "shared_fallback_assets",
        "orientation": "aurion_canonical",
        "pivot": "center_bottom",
        "units": "meters",
    }


def _group_items(items: Iterable[Mapping[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for item in items:
        group = str(item.get("discipline"))
        folder = str(item.get("category"))
        key = f"{group}/{folder}"
        grouped.setdefault(key, []).append(dict(item))
    return grouped


def _folder_path(spec: Mapping[str, Any], output_root: Path) -> Path:
    return output_root / str(spec["group"]) / str(spec["folder"])


def _update_library_index(*, catalog_manifest_path: Path, generated_count: int) -> Dict[str, Any]:
    current = _load_json(
        LIBRARY_INDEX_PATH,
        default={
            "catalog_id": "aurion_bim_library_index_v1",
            "generated_at": _ts(),
            "safe_mode": True,
            "catalogs": [],
            "notes": [],
        },
    )
    catalogs = current.get("catalogs") if isinstance(current.get("catalogs"), list) else []
    normalized_path = _display_path(catalog_manifest_path)
    next_catalogs = [
        catalog
        for catalog in catalogs
        if str(catalog.get("path") or "").replace("\\", "/") != normalized_path
    ]
    next_catalogs.append(
        {
            "catalog_id": "codex_catalog_sprint45_v1",
            "path": normalized_path,
            "library_root": _display_path(catalog_manifest_path.parent),
            "item_count": generated_count,
        }
    )
    current["generated_at"] = _ts()
    current["safe_mode"] = True
    current["catalogs"] = next_catalogs
    current["notes"] = [
        "Umbrella BIM library manifest maintained in SAFE MODE.",
        "Sprint 45 adds a mass catalog bundle under catalog/ with shared fallback assets and auditable family bindings.",
    ]
    _safe_write_json(LIBRARY_INDEX_PATH, current)
    return current


def generate_catalog_bundle(output_root: Path = CATALOG_ROOT) -> Dict[str, Any]:
    output_root.mkdir(parents=True, exist_ok=True)
    asset_map = _load_core_asset_profiles()
    sinapi_table = _load_sinapi_table()

    items: List[Dict[str, Any]] = []
    recipes_by_folder: Dict[str, List[Dict[str, Any]]] = {}
    folder_payloads: Dict[Path, List[Dict[str, Any]]] = {}

    for spec in TARGET_SPECS:
        cycle = _family_cycle(str(spec["category"]))
        folder_items: List[Dict[str, Any]] = []
        folder_recipes: List[Dict[str, Any]] = []
        for index in range(int(spec["count"])):
            family_id = cycle[index % len(cycle)]
            item = _build_item(
                spec,
                index=index,
                family_id=family_id,
                asset_map=asset_map,
                sinapi_table=sinapi_table,
            )
            items.append(item)
            folder_items.append(item)
            folder_recipes.append(_build_recipe(item))
        folder_path = _folder_path(spec, output_root)
        folder_payloads[folder_path] = folder_items
        recipes_by_folder[f"{spec['group']}_{spec['folder']}"] = folder_recipes

    for folder_path, folder_items in folder_payloads.items():
        _safe_write_json(
            folder_path / "items.json",
            {
                "generated_at": _ts(),
                "count": len(folder_items),
                "items": folder_items,
            },
        )

    blender_jobs_dir = output_root / "blender_jobs"
    for name, recipes in recipes_by_folder.items():
        _safe_write_json(
            blender_jobs_dir / f"{name}.json",
            {
                "generated_at": _ts(),
                "count": len(recipes),
                "items": recipes,
            },
        )

    asset_index = {
        "generated_at": _ts(),
        "strategy": "shared_fallback_assets",
        "profiles_by_category": asset_map,
    }
    _safe_write_json(output_root / "assets" / "shared_asset_index.json", asset_index)

    catalog_manifest = {
        "catalog_id": "codex_catalog_sprint45_v1",
        "generated_at": _ts(),
        "safe_mode": True,
        "library_root": _display_path(output_root),
        "notes": [
            "Mass catalog generated by tools/codex_generate_catalog.py.",
            "Items reuse shared fallback assets from the existing BIM library to avoid breaking viewer contracts.",
            "Family bindings are compatible with apps/saturno/sinapi_table.json.",
        ],
        "items": items,
        "item_count": len(items),
    }
    _safe_write_json(output_root / "catalog.json", catalog_manifest)

    counts_by_discipline = Counter(str(item.get("discipline")) for item in items)
    counts_by_category = Counter(str(item.get("category")) for item in items)
    sinapi_bound = sum(1 for item in items if item.get("sinapi_code"))

    report = {
        "generated_at": _ts(),
        "catalog_manifest": _display_path(output_root / "catalog.json"),
        "item_count": len(items),
        "sinapi_bound_count": sinapi_bound,
        "sinapi_bound_ratio": round(float(sinapi_bound) / max(1, len(items)), 4),
        "counts_by_discipline": dict(counts_by_discipline),
        "counts_by_category": dict(counts_by_category),
        "shared_asset_categories": sorted(asset_map.keys()),
        "placeholder_items": len(items),
    }
    _safe_write_json(output_root / "logs" / "catalog_generation_report.json", report)
    _update_library_index(catalog_manifest_path=output_root / "catalog.json", generated_count=len(items))
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a SAFE MODE mass catalog bundle for Aurion BIM.")
    parser.add_argument(
        "--output-root",
        default=str(CATALOG_ROOT),
        help="Output root directory for the generated catalog bundle.",
    )
    return parser


def main(argv: Iterable[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    output_root = Path(args.output_root)
    report = generate_catalog_bundle(output_root)
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

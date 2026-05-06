from __future__ import annotations

import json
import os
import re
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from apps.core.project_model import utc_now_iso
from apps.ai.materials.service import enrich_catalog_item_materials
from apps.knowledge.service import build_knowledge_catalog_items

from .catalog_models import (
    LEGACY_CODE_BACKED_ITEMS,
    catalog_placement_metadata,
    canonical_category,
    canonical_discipline,
    infer_search_tokens,
    normalize_catalog_item,
)


ROOT = Path(__file__).resolve().parents[2]
FAST_GENERATED_CATALOG_PATH = ROOT / "catalog" / "catalog.json"
LANDSCAPE_PILOT_REGISTRY_PATH = ROOT / "catalog" / "assets" / "landscape_pilot_registry.json"
LANDSCAPE_PILOT_MANIFEST_PATH = ROOT / "catalog" / "flora" / "landscape_pilot_manifest.json"
DEFAULT_LIBRARY_INDEX_PATH = ROOT / "aurion_data" / "bim_library" / "catalog.json"
DEFAULT_LIBRARY_CATALOG_PATH = ROOT / "aurion_data" / "bim_library" / "core_bim_infra_predial" / "catalog.json"
DEFAULT_UNIFIED_REGISTRY_PATH = ROOT / "aurion_data" / "bim_library" / "unified_catalog_registry.json"


def _path_from_env(env_name: str, fallback: Path) -> Path:
    raw = os.environ.get(env_name, "").strip()
    return Path(raw).resolve() if raw else fallback


def get_library_index_path() -> Path:
    return _path_from_env("AURION_BIM_LIBRARY_INDEX", DEFAULT_LIBRARY_INDEX_PATH)


def get_unified_registry_path() -> Path:
    return _path_from_env("AURION_UNIFIED_CATALOG_REGISTRY", DEFAULT_UNIFIED_REGISTRY_PATH)


def _load_json(path: Path, default: Mapping[str, Any] | None = None) -> Any:
    if not path.exists():
        return deepcopy(default) if default is not None else {}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return deepcopy(default) if default is not None else {}
    if payload is None:
        return deepcopy(default) if default is not None else {}
    return payload


def _path_signature(path: Path) -> tuple[str, int, int]:
    try:
        stat = path.stat()
        return (str(path.resolve()), int(stat.st_mtime_ns), int(stat.st_size))
    except Exception:
        return (str(path.resolve()), 0, 0)


def _write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _relative_to_root(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT)).replace("\\", "/")
    except Exception:
        return str(path).replace("\\", "/")


def _version_from_catalog_id(catalog_id: Any) -> str:
    text = str(catalog_id or "").strip()
    match = re.search(r"(v\d+(?:\.\d+)*)$", text, flags=re.IGNORECASE)
    if match:
        return match.group(1).lower()
    return "v1"


def _infer_library_family_type(asset_id: str, category: str) -> str:
    normalized = asset_id.lower().replace("-", "_")
    prefix = category.lower()
    normalized = normalized.replace(f"{prefix}_", "", 1)
    for token in normalized.split("_"):
        if token and not token.isdigit() and token not in {"basic", "default"}:
            return token
    return "basic"


def _build_manifest_item(
    item: Mapping[str, Any],
    *,
    manifest_path: Path,
    catalog_id: str,
) -> Dict[str, Any]:
    asset_id = str(item.get("asset_id") or item.get("id") or "").strip()
    profiles = item.get("profiles") if isinstance(item.get("profiles"), Mapping) else {}
    preview_asset = str(profiles.get("hero") or profiles.get("full") or profiles.get("proxy") or "").strip()
    source_type = "blender_generated" if str(item.get("generated_with") or "").strip().lower().startswith("blender") else "native"
    raw_category = str(item.get("category") or "").strip()
    category = canonical_category(raw_category, item_id=asset_id)
    discipline = canonical_discipline(item.get("discipline"))
    family_type = _infer_library_family_type(asset_id, raw_category or category)
    tags = [category, family_type, discipline, str(item.get("discipline") or "").strip().lower(), asset_id]
    normalized_tags: List[str] = []
    for value in tags:
        text = str(value or "").strip()
        if text and text not in normalized_tags:
            normalized_tags.append(text)

    geometry_ref = item.get("geometry_ref") if isinstance(item.get("geometry_ref"), Mapping) else {}
    if not geometry_ref:
        geometry_ref = {
            "type": category,
            "asset_representations": {
                key: value
                for key, value in {
                    "proxy_glb": profiles.get("proxy"),
                    "full_glb": profiles.get("full"),
                    "hero_glb": profiles.get("hero"),
                    "metadata_json": _relative_to_root(manifest_path),
                }.items()
                if value
            },
        }
        if isinstance(item.get("dimensions_m"), Mapping):
            geometry_ref["dimensions_m"] = dict(item.get("dimensions_m") or {})

    material_profile = item.get("material_profile") if isinstance(item.get("material_profile"), Mapping) else {}
    cost_composition = item.get("cost_composition") if isinstance(item.get("cost_composition"), Mapping) else {}

    return normalize_catalog_item(
        {
            "id": asset_id,
            "item_id": asset_id,
            "catalog_item_id": item.get("catalog_item_id") or asset_id,
            "name": item.get("display_name") or asset_id,
            "description": item.get("description") or f"{category} family generated from catalog manifest.",
            "category": category,
            "discipline": discipline,
            "family_type": item.get("family_type") or family_type,
            "family_id": item.get("family_id") or item.get("family_type") or family_type,
            "version": _version_from_catalog_id(catalog_id),
            "default_parameters": {},
            "asset_representations": {
                "proxy_glb": profiles.get("proxy"),
                "full_glb": profiles.get("full"),
                "hero_glb": profiles.get("hero"),
                "metadata_json": _relative_to_root(manifest_path),
            },
            "preview_asset": preview_asset,
            "tags": list(dict.fromkeys([*(item.get("tags") or []), *normalized_tags])),
            "source_type": source_type,
            "source_ref": str(item.get("source_hint") or _relative_to_root(manifest_path)),
            "placeholder": bool(item.get("placeholder", False)),
            "dimensions_m": item.get("dimensions_m") if isinstance(item.get("dimensions_m"), Mapping) else {},
            "ifc_class": item.get("ifc_class"),
            "ifc_properties": item.get("ifc_properties") if isinstance(item.get("ifc_properties"), Mapping) else {},
            "sinapi_code": item.get("sinapi_code"),
            "cost_composition": cost_composition,
            "material_profile": material_profile,
            "geometry_ref": geometry_ref,
            "lod": item.get("lod"),
            "manufacturer": item.get("manufacturer"),
            "product_line": item.get("product_line") or item.get("family_id") or family_type,
            "performance_class": item.get("performance_class") or (material_profile.get("category") if isinstance(material_profile, Mapping) else None),
            "maintenance_data": item.get("maintenance_data") if isinstance(item.get("maintenance_data"), Mapping) else {"summary": item.get("maintenance_hint")} if item.get("maintenance_hint") else {},
            "technical_name": item.get("technical_name"),
            "technical_spec_path": item.get("technical_spec_path"),
            "dimensions": item.get("dimensions") if isinstance(item.get("dimensions"), Mapping) else {},
            "performance_fields": item.get("performance_fields") if isinstance(item.get("performance_fields"), Mapping) else {},
            "rules_applicable": list(item.get("rules_applicable") or []),
            "abnt_norms_applicable": list(item.get("abnt_norms_applicable") or []),
            "generated_with": item.get("generated_with"),
            "generation_metadata": {
                "catalog_id": catalog_id,
                "manifest_path": _relative_to_root(manifest_path),
                "library_discipline": str(item.get("discipline") or "").strip().lower(),
                "source_hint": str(item.get("source_hint") or "").strip() or None,
                "profile_stats": deepcopy(item.get("profile_stats") or {}),
            },
        },
        fallback_source_ref=_relative_to_root(manifest_path),
    )


def _build_generated_catalog_item(
    item: Mapping[str, Any],
    *,
    manifest_path: Path,
    catalog_id: str,
) -> Dict[str, Any]:
    asset_id = str(item.get("asset_id") or item.get("catalog_item_id") or item.get("display_name") or "").strip()
    profiles = item.get("profiles") if isinstance(item.get("profiles"), Mapping) else {}
    geometry_ref = item.get("geometry_ref") if isinstance(item.get("geometry_ref"), Mapping) else {}
    asset_representations = {
        "proxy_glb": profiles.get("proxy") or (geometry_ref.get("asset_representations") or {}).get("proxy_glb"),
        "full_glb": profiles.get("full") or (geometry_ref.get("asset_representations") or {}).get("full_glb"),
        "hero_glb": profiles.get("hero") or (geometry_ref.get("asset_representations") or {}).get("hero_glb"),
        "metadata_json": _relative_to_root(manifest_path),
    }
    generation_metadata = dict(item.get("generation_metadata") or {})
    generation_metadata.setdefault("catalog_id", catalog_id)
    generation_metadata.setdefault("manifest_path", _relative_to_root(manifest_path))

    generated_with = str(item.get("generated_with") or generation_metadata.get("generation_mode") or "").strip()
    source_type = generated_with or "native"
    category = canonical_category(item.get("category"), item_id=asset_id)
    discipline = canonical_discipline(item.get("discipline"))
    return {
        "id": asset_id,
        "item_id": asset_id,
        "catalog_item_id": item.get("catalog_item_id") or asset_id,
        "name": item.get("display_name") or asset_id,
        "description": item.get("description") or f"{category} family generated from unified manifest.",
        "category": category,
        "discipline": discipline,
        "family_type": item.get("family_type") or item.get("family_id") or "basic",
        "family_id": item.get("family_id") or item.get("family_type") or "basic",
        "version": _version_from_catalog_id(catalog_id),
        "proxy_type": category,
        "default_parameters": dict(item.get("default_parameters") or {}),
        "asset_representations": asset_representations,
        "preview_asset": item.get("preview_asset"),
        "tags": list(item.get("tags") or []),
        "source_type": source_type,
        "source_ref": str(item.get("source_hint") or _relative_to_root(manifest_path)),
        "placeholder": bool(item.get("placeholder", False)),
        "dimensions_m": item.get("dimensions_m") if isinstance(item.get("dimensions_m"), Mapping) else {},
        "ifc_class": item.get("ifc_class"),
        "ifc_properties": item.get("ifc_properties") if isinstance(item.get("ifc_properties"), Mapping) else {},
        "ifc_compatible": bool(item.get("ifc_class")),
        "sinapi_code": item.get("sinapi_code"),
        "cost_composition": item.get("cost_composition") if isinstance(item.get("cost_composition"), Mapping) else {},
        "material_profile": item.get("material_profile") if isinstance(item.get("material_profile"), Mapping) else {},
        "geometry_ref": geometry_ref,
        "lod": item.get("lod"),
        "manufacturer": item.get("manufacturer"),
        "product_line": item.get("product_line") or item.get("family_id") or item.get("family_type") or "basic",
        "performance_class": item.get("performance_class") or ((item.get("performance_fields") or {}).get("structural_class") if isinstance(item.get("performance_fields"), Mapping) else None),
        "maintenance_data": item.get("maintenance_data") if isinstance(item.get("maintenance_data"), Mapping) else {"summary": item.get("maintenance_hint")} if item.get("maintenance_hint") else {},
        "technical_name": item.get("technical_name"),
        "technical_spec_path": item.get("technical_spec_path"),
        "dimensions": item.get("dimensions") if isinstance(item.get("dimensions"), Mapping) else {},
        "performance_fields": item.get("performance_fields") if isinstance(item.get("performance_fields"), Mapping) else {},
        "rules_applicable": list(item.get("rules_applicable") or []),
        "abnt_norms_applicable": list(item.get("abnt_norms_applicable") or []),
        "generated_with": generated_with,
        "generation_metadata": generation_metadata,
        "marketplace_ready": not bool(item.get("placeholder", False)),
    }


def _landscape_pilot_category(asset_type: str, raw_category: str) -> str:
    normalized_asset_type = str(asset_type or "").strip().lower()
    normalized_category = str(raw_category or "").strip().lower()
    explicit_map = {
        "tree": "vegetation",
        "shrub": "vegetation",
        "grass": "vegetation",
        "deck": "deck",
        "pergola": "pergola",
        "bench": "bench",
        "planter": "planter",
        "bollard_light": "streetlight",
        "streetlight": "streetlight",
        "playground": "playground",
        "water_mirror": "water_feature",
        "fountain": "water_feature",
        "pool_edge": "pool_edge",
        "terrain_stair": "terrain_stair",
        "sidewalk": "sidewalk",
        "fence": "fence",
        "kiosk": "kiosk",
        "footbridge": "footbridge",
        "bleacher": "bleacher",
        "drainage_channel": "drainage",
        "sign": "signage",
        "court": "court",
        "sports_equipment": "sports_equipment",
    }
    if normalized_asset_type in explicit_map:
        return explicit_map[normalized_asset_type]
    if normalized_category in {"vegetation", "landscape_element", "urban_furniture", "aquatic_element"}:
        return canonical_category(normalized_asset_type or normalized_category, item_id=normalized_asset_type)
    return canonical_category(normalized_category or normalized_asset_type, item_id=normalized_asset_type)


def _landscape_pilot_discipline(asset_type: str, category: str) -> str:
    normalized_asset_type = str(asset_type or "").strip().lower()
    normalized_category = str(category or "").strip().lower()
    if normalized_asset_type in {"water_mirror", "fountain", "pool_edge"} or normalized_category in {"water_feature", "pool_edge"}:
        return "naiade"
    if normalized_asset_type in {"court", "bleacher", "sports_equipment"} or normalized_category in {"court", "bleacher", "sports_equipment"}:
        return "stadium"
    return "flora"


def _landscape_dimensions(item: Mapping[str, Any]) -> Dict[str, Any]:
    dimensions = item.get("dimensions") if isinstance(item.get("dimensions"), Mapping) else {}
    width = dimensions.get("width") or dimensions.get("diameter") or 1.0
    depth = dimensions.get("depth") or dimensions.get("width") or dimensions.get("diameter") or 1.0
    height = dimensions.get("height") or dimensions.get("thickness") or 1.0
    return {
        "width": width,
        "depth": depth,
        "height": height,
        "thickness": dimensions.get("thickness"),
        "diameter": dimensions.get("diameter"),
    }


def _landscape_manifest_item(asset_id: str) -> Dict[str, Any]:
    payload = _load_json(LANDSCAPE_PILOT_MANIFEST_PATH, default={})
    items = payload.get("items") if isinstance(payload.get("items"), list) else []
    for current in items:
        if isinstance(current, Mapping) and str(current.get("asset_id") or "").strip() == asset_id:
            return dict(current)
    return {}


def _landscape_default_parameters(
    *,
    asset_type: str,
    category: str,
    discipline: str,
    dimensions: Mapping[str, Any],
    commercial_metadata: Mapping[str, Any],
) -> Dict[str, Any]:
    width = float(dimensions.get("width") or 1.0)
    depth = float(dimensions.get("depth") or width)
    height = float(dimensions.get("height") or dimensions.get("thickness") or 1.0)
    maintenance_hint = str(commercial_metadata.get("maintenance_hint") or "").strip() or None

    if discipline == "flora" and category == "vegetation":
        return {
            "position": [0.0, 0.0, 0.0],
            "species": asset_type or "vegetation",
            "height": round(height, 3),
            "canopy_radius": round(max(width, depth) * 0.5, 3),
            "zone_id": "PLANTING_01",
            "species_group": "paisagismo_brasileiro",
            "biome": commercial_metadata.get("biome"),
            "maintenance_hint": maintenance_hint,
            "shading_hint": "sombra_parcial",
        }

    if discipline == "flora" and category in {"bench", "planter", "streetlight", "signage", "street_furniture"}:
        return {
            "position": [0.0, 0.0, 0.0],
            "rotation_deg": 0.0,
            "zone_id": "FURNITURE_01",
            "group_id": "OUTDOOR_SET_01",
            "width_m": round(width, 3),
            "depth_m": round(depth, 3),
            "height_m": round(height, 3),
            "maintenance_hint": maintenance_hint,
        }

    if discipline == "flora":
        return {
            "position": [0.0, 0.0, 0.0],
            "rotation_deg": 0.0,
            "zone_id": "HARDSCAPE_01",
            "group_id": "OUTDOOR_SET_01",
            "width_m": round(width, 3),
            "depth_m": round(depth, 3),
            "height_m": round(height, 3),
            "area": round(max(1.0, width * depth), 3),
            "thickness": round(float(dimensions.get("thickness") or min(height, 0.2) or 0.12), 3),
            "preset": "outdoor_catalog",
            "permeability_class": "semi_permeavel",
            "maintenance_hint": maintenance_hint,
            "shading_hint": "sol_pleno",
            "drainage_role": "surface_runoff",
            "hardscape_family": asset_type or category,
            "align_to_terrain": True,
        }

    if discipline == "naiade":
        return {
            "position": [0.0, 0.0, 0.0],
            "rotation_deg": 0.0,
            "kind": "water_feature" if category == "water_feature" else category,
            "length_m": round(width, 3),
            "width_m": round(depth, 3),
            "depth_m": round(max(0.08, min(height, 2.5)), 3),
            "deck_integration": "integrated_outdoor",
            "waterproofing_hint": "manta_flexivel",
            "landscape_role": "ornamental_focus",
            "maintenance_hint": maintenance_hint,
            "water_leisure_zone": "WATER_01",
        }

    if category == "court":
        return {
            "position": [0.0, 0.0, 0.0],
            "length_m": round(width, 3),
            "width_m": round(depth, 3),
            "surface_type": "synthetic",
            "court_marking": "multi_sport",
            "spectator_support": "bleacher_light",
            "surrounding_zone": "outdoor_sports",
        }

    return {
        "position": [0.0, 0.0, 0.0],
        "rotation_deg": 0.0,
        "support_zone": "SUPPORT_01",
        "lighting_hook_group": "field_main",
        "drainage_hook_id": "DRN_MAIN",
        "width_m": round(width, 3),
        "depth_m": round(depth, 3),
        "height_m": round(height, 3),
    }


def _build_landscape_pilot_item(
    item: Mapping[str, Any],
    *,
    registry_payload: Mapping[str, Any],
) -> Dict[str, Any]:
    asset_id = str(item.get("asset_id") or item.get("id") or "").strip()
    asset_type = str(item.get("asset_type") or "").strip().lower()
    category = _landscape_pilot_category(asset_type, str(item.get("category") or ""))
    discipline = _landscape_pilot_discipline(asset_type, category)
    commercial_metadata = item.get("metadata_comercial") if isinstance(item.get("metadata_comercial"), Mapping) else {}
    manifest_item = _landscape_manifest_item(asset_id)
    dimensions = _landscape_dimensions(manifest_item or item)
    tags: List[str] = []
    for candidate in [
        category,
        asset_type,
        discipline,
        "landscape-pilot",
        *(commercial_metadata.get("outdoor_tags") or []),
        commercial_metadata.get("biome"),
        commercial_metadata.get("porte"),
    ]:
        text = str(candidate or "").strip()
        if text and text not in tags:
            tags.append(text)
    preview_asset = str(item.get("preview") or "").strip() or None
    asset_representations = {
        "proxy_glb": str(item.get("proxy_glb") or "").strip() or None,
        "full_glb": str(item.get("full_glb") or "").strip() or None,
        "hero_glb": str(item.get("hero_glb") or "").strip() or None,
        "metadata_json": str(item.get("metadata_json") or "").strip() or None,
    }
    default_parameters = _landscape_default_parameters(
        asset_type=asset_type,
        category=category,
        discipline=discipline,
        dimensions=dimensions,
        commercial_metadata=commercial_metadata,
    )
    normalized = normalize_catalog_item(
        {
            "id": asset_id,
            "item_id": asset_id,
            "catalog_item_id": asset_id,
            "name": item.get("label") or asset_id,
            "description": f"{discipline} | {category} | piloto paisagistico integrado ao catalogo principal.",
            "category": category,
            "discipline": discipline,
            "family_type": asset_type or category,
            "family_id": asset_type or category,
            "version": "v1",
            "default_parameters": default_parameters,
            "asset_representations": asset_representations,
            "preview_asset": preview_asset,
            "tags": tags,
            "source_type": str(registry_payload.get("source_type") or "landscape_catalog_pilot"),
            "source_ref": _relative_to_root(LANDSCAPE_PILOT_REGISTRY_PATH),
            "placeholder": False,
            "dimensions_m": {key: value for key, value in dimensions.items() if value is not None},
            "material_profile": {
                "material_id": f"{asset_id}_material",
                "label": str(item.get("label") or asset_id),
                "category": discipline,
                "finish": "outdoor",
                "abnt_hints": [],
            },
            "geometry_ref": {
                "type": category,
                "proxy_type": category,
                "dimensions_m": {key: value for key, value in dimensions.items() if value is not None},
                "asset_representations": {key: value for key, value in asset_representations.items() if value},
                "orientation": "aurion_outdoor_catalog",
                "pivot": "center_bottom",
                "units": "meters",
            },
            "manufacturer": "Aurion Outdoor Lab",
            "technical_name": item.get("label") or asset_id,
            "performance_fields": {
                "maintenance_hint": commercial_metadata.get("maintenance_hint"),
                "biome": commercial_metadata.get("biome"),
                "porte": commercial_metadata.get("porte"),
            },
            "rules_applicable": ["viewer-ready", "outdoor-authoring-ready"],
            "abnt_norms_applicable": [],
            "generated_with": registry_payload.get("generation_mode"),
            "generation_metadata": {
                "generation_mode": registry_payload.get("generation_mode"),
                "catalog_id": "landscape_catalog_pilot",
                "manifest_path": _relative_to_root(LANDSCAPE_PILOT_REGISTRY_PATH),
                "asset_type": asset_type,
                "module_hint": discipline,
                "commercial_metadata": deepcopy(commercial_metadata),
            },
        },
        fallback_source_ref=_relative_to_root(LANDSCAPE_PILOT_REGISTRY_PATH),
    )
    return normalized


def _load_landscape_pilot_registry() -> Dict[str, Any]:
    payload = _load_json(LANDSCAPE_PILOT_REGISTRY_PATH, default={})
    raw_items = payload.get("items") if isinstance(payload.get("items"), list) else []
    items = [
        enrich_catalog_item_materials(_build_landscape_pilot_item(item, registry_payload=payload))
        for item in raw_items
        if isinstance(item, Mapping)
    ]
    return {
        "registry_id": "landscape_catalog_pilot",
        "generated_at": str(payload.get("generated_at") or ""),
        "items": items,
        "count": len(items),
    }


def _load_fast_generated_catalog() -> Dict[str, Any] | None:
    if not FAST_GENERATED_CATALOG_PATH.exists():
        return None
    payload = _load_json(FAST_GENERATED_CATALOG_PATH, default={})
    raw_items = payload.get("items") if isinstance(payload.get("items"), list) else []
    if not raw_items:
        return None
    catalog_id = str(payload.get("catalog_id") or FAST_GENERATED_CATALOG_PATH.stem).strip() or FAST_GENERATED_CATALOG_PATH.stem
    items = [
        _build_generated_catalog_item(
            item,
            manifest_path=FAST_GENERATED_CATALOG_PATH,
            catalog_id=catalog_id,
        )
        for item in raw_items
        if isinstance(item, Mapping)
    ]
    return {
        "registry_id": catalog_id,
        "generated_at": str(payload.get("generated_at") or utc_now_iso()),
        "items": sorted(
            items,
            key=lambda current: (
                bool(current.get("placeholder")),
                str(current.get("discipline") or ""),
                str(current.get("category") or ""),
                str(current.get("name") or ""),
            ),
        ),
        "count": len(items),
    }


def _build_legacy_item(item: Mapping[str, Any]) -> Dict[str, Any]:
    proxy_type = str(item.get("proxy_type") or "").strip()
    category = canonical_category(proxy_type or item.get("category"), proxy_type=proxy_type, item_id=item.get("id"))
    discipline = canonical_discipline(item.get("discipline"))
    return normalize_catalog_item(
        {
            "id": item.get("id"),
            "item_id": item.get("id"),
            "name": item.get("name"),
            "category": category,
            "discipline": discipline,
            "family_type": "basic",
            "version": "v1",
            "proxy_type": proxy_type,
            "default_parameters": item.get("default_parameters") if isinstance(item.get("default_parameters"), Mapping) else {},
            "asset_representations": {
                "proxy_glb": None,
                "full_glb": None,
                "hero_glb": None,
                "metadata_json": None,
            },
            "preview_asset": None,
            "tags": [category, proxy_type, discipline, "code-backed", "safe-mode"],
            "source_type": "native",
            "source_ref": "apps/catalog/catalog_models.py",
            "placeholder": True,
            "generation_metadata": {
                "legacy_code_backed": True,
                "safe_mode": True,
            },
        },
        fallback_source_ref="apps/catalog/catalog_models.py",
    )


def _manifest_paths() -> List[Path]:
    paths: List[Path] = []
    index_payload = _load_json(get_library_index_path(), default={})
    if not isinstance(index_payload, Mapping):
        index_payload = {}
    catalogs = index_payload.get("catalogs") if isinstance(index_payload.get("catalogs"), list) else []
    for entry in catalogs:
        if not isinstance(entry, Mapping):
            continue
        relative_path = str(entry.get("path") or "").strip()
        if relative_path:
            paths.append((ROOT / relative_path).resolve())

    fallback = DEFAULT_LIBRARY_CATALOG_PATH.resolve()
    if fallback not in paths:
        paths.append(fallback)
    return [path for path in paths if path.exists()]


def _catalog_registry_signature() -> tuple[tuple[str, int, int], ...]:
    paths: List[Path] = [
        FAST_GENERATED_CATALOG_PATH,
        LANDSCAPE_PILOT_REGISTRY_PATH,
        LANDSCAPE_PILOT_MANIFEST_PATH,
        get_library_index_path(),
        get_unified_registry_path(),
    ]
    paths.extend(_manifest_paths())
    return tuple(_path_signature(path) for path in paths)


def _load_manifest_items() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    for path in _manifest_paths():
        payload = _load_json(path, default={})
        catalog_id = str(payload.get("catalog_id") or path.stem).strip()
        manifest_items = payload.get("items") if isinstance(payload.get("items"), list) else []
        for item in manifest_items:
            if isinstance(item, Mapping):
                items.append(_build_manifest_item(item, manifest_path=path, catalog_id=catalog_id))
    return items


def _load_overlay_registry() -> Dict[str, Any]:
    payload = _load_json(get_unified_registry_path(), default={})
    raw_items = payload.get("items") if isinstance(payload.get("items"), list) else []
    items = [
        normalize_catalog_item(item, fallback_source_ref=_relative_to_root(get_unified_registry_path()))
        for item in raw_items
        if isinstance(item, Mapping)
    ]
    return {
        "registry_id": str(payload.get("registry_id") or "aurion_unified_catalog_registry_v1"),
        "generated_at": str(payload.get("generated_at") or ""),
        "items": items,
    }


@lru_cache(maxsize=4)
def _load_catalog_registry_cached(_: tuple[tuple[str, int, int], ...]) -> Dict[str, Any]:
    fast_registry = _load_fast_generated_catalog()
    if fast_registry is not None:
        overlay = _load_overlay_registry()
        landscape = _load_landscape_pilot_registry()
        merged: Dict[str, Dict[str, Any]] = {}
        for item in (_build_legacy_item(raw) for raw in LEGACY_CODE_BACKED_ITEMS):
            merged[str(item["item_id"])] = enrich_catalog_item_materials(item)
        for item in fast_registry["items"]:
            merged[str(item["item_id"])] = item
        for item in landscape["items"]:
            merged[str(item["item_id"])] = enrich_catalog_item_materials(item)
        for item in build_knowledge_catalog_items(merged.values()):
            normalized = normalize_catalog_item(item, fallback_source_ref="apps/knowledge/knowledge_presets/default.json")
            merged[str(normalized["item_id"])] = enrich_catalog_item_materials(normalized)
        for item in overlay["items"]:
            merged[str(item["item_id"])] = enrich_catalog_item_materials(item)
        items = sorted(
            merged.values(),
            key=lambda current: (
                bool(current.get("placeholder")),
                str(current.get("discipline") or ""),
                str(current.get("category") or ""),
                str(current.get("name") or ""),
            ),
        )
        return {
            "registry_id": overlay["registry_id"] or fast_registry["registry_id"],
            "generated_at": overlay["generated_at"] or fast_registry["generated_at"],
            "items": items,
            "count": len(items),
        }

    merged: Dict[str, Dict[str, Any]] = {}
    overlay = _load_overlay_registry()
    landscape = _load_landscape_pilot_registry()
    for item in (_build_legacy_item(raw) for raw in LEGACY_CODE_BACKED_ITEMS):
        merged[str(item["item_id"])] = enrich_catalog_item_materials(item)
    for item in _load_manifest_items():
        merged[str(item["item_id"])] = enrich_catalog_item_materials(item)
    for item in landscape["items"]:
        merged[str(item["item_id"])] = enrich_catalog_item_materials(item)
    for item in build_knowledge_catalog_items(merged.values()):
        normalized = normalize_catalog_item(item, fallback_source_ref="apps/knowledge/knowledge_presets/default.json")
        merged[str(normalized["item_id"])] = enrich_catalog_item_materials(normalized)
    for item in overlay["items"]:
        merged[str(item["item_id"])] = enrich_catalog_item_materials(item)

    items = sorted(
        merged.values(),
        key=lambda current: (
            bool(current.get("placeholder")),
            str(current.get("discipline") or ""),
            str(current.get("category") or ""),
            str(current.get("name") or ""),
        ),
    )
    return {
        "registry_id": overlay["registry_id"],
        "generated_at": overlay["generated_at"] or utc_now_iso(),
        "items": items,
        "count": len(items),
    }


def load_catalog_registry() -> Dict[str, Any]:
    return deepcopy(_load_catalog_registry_cached(_catalog_registry_signature()))


def _matches_query(item: Mapping[str, Any], query: str) -> bool:
    normalized = query.strip().lower()
    if not normalized:
        return True
    search_blob = " ".join(token for token in infer_search_tokens(item) if token).lower()
    return normalized in search_blob


def _matches_filter(candidate: Any, expected: Optional[str]) -> bool:
    normalized_expected = str(expected or "").strip().lower()
    if not normalized_expected:
        return True
    return str(candidate or "").strip().lower() == normalized_expected


def _matches_placeholder(item: Mapping[str, Any], placeholder: Optional[bool]) -> bool:
    if placeholder is None:
        return True
    return bool(item.get("placeholder")) is bool(placeholder)


def _matches_lod(item: Mapping[str, Any], lod: Optional[int]) -> bool:
    if lod is None:
        return True
    try:
        return int(item.get("lod") or 0) == int(lod)
    except (TypeError, ValueError):
        return False


def _matches_sinapi_bound(item: Mapping[str, Any], sinapi_bound: Optional[bool]) -> bool:
    if sinapi_bound is None:
        return True
    return bool(item.get("sinapi_code")) is bool(sinapi_bound)


def list_registry_items(
    *,
    discipline: Optional[str] = None,
    query: Optional[str] = None,
    category: Optional[str] = None,
    source_type: Optional[str] = None,
    family_type: Optional[str] = None,
    placeholder: Optional[bool] = None,
    lod: Optional[int] = None,
    sinapi_bound: Optional[bool] = None,
) -> Dict[str, Any]:
    registry = load_catalog_registry()
    items = [
        deepcopy(item)
        for item in registry["items"]
        if _matches_filter(item.get("discipline"), discipline)
        and _matches_filter(item.get("category"), category)
        and _matches_filter(item.get("source_type"), source_type)
        and _matches_filter(item.get("family_type"), family_type)
        and _matches_placeholder(item, placeholder)
        and _matches_lod(item, lod)
        and _matches_sinapi_bound(item, sinapi_bound)
        and _matches_query(item, str(query or ""))
    ]
    return {
        "registry_id": registry["registry_id"],
        "generated_at": registry["generated_at"],
        "items": items,
        "count": len(items),
        "disciplines": sorted({str(item.get("discipline") or "") for item in registry["items"] if item.get("discipline")}),
        "categories": sorted({str(item.get("category") or "") for item in registry["items"] if item.get("category")}),
        "source_types": sorted({str(item.get("source_type") or "") for item in registry["items"] if item.get("source_type")}),
        "lod_values": sorted({int(item.get("lod")) for item in registry["items"] if item.get("lod") is not None}),
    }


def get_registry_item(item_id: str) -> Dict[str, Any]:
    normalized = str(item_id or "").strip().lower()
    registry = load_catalog_registry()
    for item in registry["items"]:
        if str(item.get("item_id") or "").strip().lower() == normalized:
            return {
                "registry_id": registry["registry_id"],
                "generated_at": registry["generated_at"],
                "item": deepcopy(item),
            }
    raise ValueError(f"Catalog item {item_id} not found")


def register_catalog_item(payload: Mapping[str, Any]) -> Dict[str, Any]:
    normalized = normalize_catalog_item(
        payload,
        fallback_source_ref=_relative_to_root(get_unified_registry_path()),
    )
    registry_path = get_unified_registry_path()
    current = _load_overlay_registry()
    next_items = [item for item in current["items"] if str(item.get("item_id")) != str(normalized.get("item_id"))]
    next_items.append(normalized)
    next_items.sort(key=lambda item: str(item.get("item_id") or ""))
    _write_json(
        registry_path,
        {
            "registry_id": current["registry_id"],
            "generated_at": utc_now_iso(),
            "items": next_items,
        },
    )
    return deepcopy(normalized)


def build_catalog_snapshot_reference(item: Mapping[str, Any] | None) -> Dict[str, Any]:
    return catalog_placement_metadata(item)

from __future__ import annotations

from copy import deepcopy
from typing import Any, Dict, Iterable, Mapping

from apps.ai.materials.service import recommend_material_preset

from .catalog_registry import get_registry_item
from .contracts_unified import normalize_material_profile


def build_blender_recipe(item: Mapping[str, Any]) -> Dict[str, Any]:
    category = str(item.get("category") or "").strip().lower()
    discipline = str(item.get("discipline") or "").strip().lower()
    family_type = str(item.get("family_type") or "").strip().lower() or "basic"
    material_hint = recommend_material_preset(
        discipline or None,
        category or None,
        tags=item.get("tags") if isinstance(item.get("tags"), list) else [],
    )
    material_profile = normalize_material_profile(
        {
            **dict(item),
            "material_profile": dict(item.get("material_profile") or {}),
            "material_preset": (material_hint or {}).get("material_id"),
            "material": (material_hint or {}).get("label"),
        }
    )
    geometry_ref = item.get("geometry_ref") if isinstance(item.get("geometry_ref"), Mapping) else {}
    dimensions = dict(geometry_ref.get("dimensions_m") or {}) if isinstance(geometry_ref.get("dimensions_m"), Mapping) else {}
    return {
        "item_id": str(item.get("item_id") or item.get("id") or "").strip(),
        "discipline": discipline,
        "category": category,
        "family_type": family_type,
        "version": str(item.get("version") or "v1").strip() or "v1",
        "dimensions_m": dimensions,
        "material_profile": material_profile,
        "default_parameters": deepcopy(dict(item.get("default_parameters") or {})),
        "generation_metadata": {
            **deepcopy(dict(item.get("generation_metadata") or {})),
            "recipe_source": "apps/catalog/blender_pipeline.py",
        },
    }


def generate_catalog_blender_assets(
    item_or_id: Mapping[str, Any] | str,
    *,
    allow_blender: bool = True,
) -> Dict[str, Any]:
    from tools.blender.catalog_asset_job import run_catalog_asset_job

    item = (
        deepcopy(get_registry_item(str(item_or_id))["item"])
        if isinstance(item_or_id, str)
        else deepcopy(dict(item_or_id))
    )
    recipe = build_blender_recipe(item)
    return run_catalog_asset_job(
        {
            "item_id": recipe["item_id"],
            "name": str(item.get("name") or recipe["item_id"]),
            "category": recipe["category"],
            "discipline": recipe["discipline"],
            "family_type": recipe["family_type"],
            "version": recipe["version"],
            "default_parameters": recipe["default_parameters"],
            "dimensions_m": recipe["dimensions_m"],
            "source_type": "blender_generated",
            "source_ref": "apps/catalog/blender_pipeline.py",
            "placeholder": bool(item.get("placeholder", False)),
            "tags": list(item.get("tags") or []),
            "generation_metadata": {
                **recipe["generation_metadata"],
                "material_profile": recipe["material_profile"],
                "pipeline": "catalog_blender_pipeline",
            },
        },
        allow_blender=allow_blender,
    )


def generate_catalog_blender_batch(
    items: Iterable[Mapping[str, Any] | str],
    *,
    allow_blender: bool = True,
) -> Dict[str, Any]:
    results = [generate_catalog_blender_assets(item, allow_blender=allow_blender) for item in items]
    return {
        "count": len(results),
        "items": results,
    }

from __future__ import annotations

import json
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping


MATERIAL_PRESETS: List[Dict[str, Any]] = [
    {
        "material_id": "wall_paint_offwhite",
        "label": "Parede Pintura Off-white",
        "disciplines": ["interior"],
        "categories": ["wall"],
        "base_color": "#d9d4c9",
        "finish": "matte",
    },
    {
        "material_id": "plaster_smooth_white",
        "label": "Reboco Liso Branco",
        "disciplines": ["interior"],
        "categories": ["wall"],
        "base_color": "#f2efe8",
        "finish": "matte",
    },
    {
        "material_id": "masonry_ceramic_block",
        "label": "Bloco Ceramico",
        "disciplines": ["interior", "structural"],
        "categories": ["wall"],
        "base_color": "#c98d5e",
        "finish": "rough",
    },
    {
        "material_id": "wood_joinery_oak",
        "label": "Madeira Joinery Oak",
        "disciplines": ["interior"],
        "categories": ["door", "furniture"],
        "base_color": "#b8834f",
        "finish": "satin",
    },
    {
        "material_id": "aluminum_glass_clear",
        "label": "Aluminio com Vidro Claro",
        "disciplines": ["interior"],
        "categories": ["window"],
        "base_color": "#8fb2c8",
        "finish": "semi_gloss",
    },
    {
        "material_id": "ceramic_white_gloss",
        "label": "Ceramica Branca",
        "disciplines": ["interior", "hydraulic"],
        "categories": ["sanitary", "slab"],
        "base_color": "#f4f5f0",
        "finish": "gloss",
    },
    {
        "material_id": "wood_mdf_natural",
        "label": "MDF Natural",
        "disciplines": ["interior"],
        "categories": ["furniture"],
        "base_color": "#b59773",
        "finish": "satin",
    },
    {
        "material_id": "concrete_structural_gray",
        "label": "Concreto Estrutural",
        "disciplines": ["structural"],
        "categories": ["beam", "column", "slab"],
        "base_color": "#9fa4a9",
        "finish": "rough",
    },
    {
        "material_id": "polymer_white_matte",
        "label": "Polimero Branco",
        "disciplines": ["electrical", "hydraulic"],
        "categories": ["outlet", "light", "sanitary", "pipe"],
        "base_color": "#ece8df",
        "finish": "matte",
    }
]

ROOT = Path(__file__).resolve().parents[3]
MATERIAL_PROFILE_DIR = ROOT / "catalog" / "material_profiles"


@lru_cache(maxsize=1)
def _load_generated_profiles_cached() -> tuple[Dict[str, Any], ...]:
    profiles: List[Dict[str, Any]] = []
    if not MATERIAL_PROFILE_DIR.exists():
        return tuple()
    for path in sorted(MATERIAL_PROFILE_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if isinstance(payload, dict) and payload.get("material_id"):
            profiles.append(payload)
    return tuple(deepcopy(profile) for profile in profiles)


def _load_generated_profiles() -> List[Dict[str, Any]]:
    return [deepcopy(profile) for profile in _load_generated_profiles_cached()]


def _profile_to_preset(profile: Mapping[str, Any]) -> Dict[str, Any]:
    return {
        "material_id": str(profile.get("material_id") or "").strip(),
        "label": str(profile.get("label") or profile.get("material_id") or "").strip(),
        "disciplines": list(profile.get("discipline_applicability") or []),
        "categories": list(profile.get("categories") or []),
        "base_color": str(profile.get("base_color") or "").strip() or None,
        "finish": str(profile.get("finish") or "").strip() or None,
        "texture_set": deepcopy(dict(profile.get("texture_set") or {})),
        "abnt_hints": list(profile.get("abnt_hints") or []),
    }


@lru_cache(maxsize=1)
def _all_material_presets_cached() -> tuple[Dict[str, Any], ...]:
    merged: Dict[str, Dict[str, Any]] = {
        str(item["material_id"]): deepcopy(item)
        for item in MATERIAL_PRESETS
    }
    for profile in _load_generated_profiles():
        preset = _profile_to_preset(profile)
        if preset["material_id"]:
            merged[preset["material_id"]] = preset
    return tuple(deepcopy(item) for item in merged.values())


def _all_material_presets() -> List[Dict[str, Any]]:
    return [deepcopy(item) for item in _all_material_presets_cached()]


def clear_material_profile_cache() -> None:
    _load_generated_profiles_cached.cache_clear()
    _all_material_presets_cached.cache_clear()


def list_material_presets(*, discipline: str | None = None, category: str | None = None) -> List[Dict[str, Any]]:
    normalized_discipline = str(discipline or "").strip().lower()
    normalized_category = str(category or "").strip().lower()
    presets: List[Dict[str, Any]] = []
    for item in _all_material_presets():
        if normalized_discipline and normalized_discipline not in item.get("disciplines", []):
            continue
        if normalized_category and normalized_category not in item.get("categories", []):
            continue
        presets.append(deepcopy(item))
    return presets


def recommend_material_preset(
    discipline: str | None,
    category: str | None,
    *,
    tags: Iterable[str] | None = None,
) -> Dict[str, Any] | None:
    normalized_discipline = str(discipline or "").strip().lower()
    normalized_category = str(category or "").strip().lower()
    tag_text = " ".join(str(item).strip().lower() for item in (tags or []) if str(item).strip())
    candidates = list_material_presets(discipline=normalized_discipline or None, category=normalized_category or None)
    if candidates:
        return candidates[0]
    if "sanitary" in tag_text or "banheiro" in tag_text:
        return deepcopy(next(item for item in _all_material_presets() if item["material_id"] == "ceramic_white_gloss"))
    if "wood" in tag_text or "furniture" in tag_text:
        return deepcopy(next(item for item in _all_material_presets() if item["material_id"] == "wood_mdf_natural"))
    return None


def enrich_catalog_item_materials(item: Mapping[str, Any]) -> Dict[str, Any]:
    enriched = deepcopy(dict(item))
    default_parameters = dict(enriched.get("default_parameters") or {})
    suggested = recommend_material_preset(
        enriched.get("discipline"),
        enriched.get("category"),
        tags=enriched.get("tags") if isinstance(enriched.get("tags"), list) else [],
    )
    generation_metadata = dict(enriched.get("generation_metadata") or {})
    material_profile = dict(enriched.get("material_profile") or {})
    if suggested:
        default_parameters.setdefault("material_preset", suggested["material_id"])
        default_parameters.setdefault("material", suggested["label"])
        generation_metadata["material_preset"] = suggested
        material_profile.setdefault("material_id", suggested["material_id"])
        material_profile.setdefault("label", suggested["label"])
        material_profile.setdefault("finish", suggested.get("finish"))
        material_profile.setdefault("base_color", suggested.get("base_color"))
        if suggested.get("texture_set"):
            material_profile.setdefault("texture_set", deepcopy(dict(suggested.get("texture_set") or {})))
        if suggested.get("abnt_hints"):
            material_profile.setdefault("abnt_hints", list(suggested.get("abnt_hints") or []))
    enriched["default_parameters"] = default_parameters
    enriched["generation_metadata"] = generation_metadata
    if material_profile:
        enriched["material_profile"] = material_profile
    return enriched

from __future__ import annotations

from typing import Any, Dict, Optional

from .catalog_registry import get_registry_item, list_registry_items as load_registry_items


def _normalize_optional_bool(value: Optional[bool | str]) -> Optional[bool]:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    normalized = str(value).strip().lower()
    if normalized in {"1", "true", "yes", "sim"}:
        return True
    if normalized in {"0", "false", "no", "nao"}:
        return False
    return None


def _normalize_optional_int(value: Optional[int | str]) -> Optional[int]:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def list_catalog_items(
    *,
    discipline: Optional[str] = None,
    query: Optional[str] = None,
    category: Optional[str] = None,
    source_type: Optional[str] = None,
    family_type: Optional[str] = None,
    placeholder: Optional[bool | str] = None,
    lod: Optional[int | str] = None,
    sinapi_bound: Optional[bool | str] = None,
) -> Dict[str, Any]:
    registry = load_registry_items(
        discipline=discipline,
        query=query,
        category=category,
        source_type=source_type,
        family_type=family_type,
        placeholder=_normalize_optional_bool(placeholder),
        lod=_normalize_optional_int(lod),
        sinapi_bound=_normalize_optional_bool(sinapi_bound),
    )
    items = registry["items"]
    return {
        "registry_id": registry["registry_id"],
        "generated_at": registry["generated_at"],
        "items": items,
        "count": len(items),
        "discipline": str(discipline or "").strip().lower() or None,
        "query": str(query or "").strip() or None,
        "category": str(category or "").strip().lower() or None,
        "source_type": str(source_type or "").strip().lower() or None,
        "family_type": str(family_type or "").strip().lower() or None,
        "placeholder": _normalize_optional_bool(placeholder),
        "lod": _normalize_optional_int(lod),
        "sinapi_bound": _normalize_optional_bool(sinapi_bound),
        "disciplines": registry["disciplines"],
        "categories": registry["categories"],
        "source_types": registry["source_types"],
        "lod_values": registry.get("lod_values", []),
    }


def list_marketplace_items(
    *,
    discipline: Optional[str] = None,
    query: Optional[str] = None,
    category: Optional[str] = None,
    source_type: Optional[str] = None,
    family_type: Optional[str] = None,
    placeholder: Optional[bool | str] = None,
    lod: Optional[int | str] = None,
    sinapi_bound: Optional[bool | str] = None,
) -> Dict[str, Any]:
    payload = list_catalog_items(
        discipline=discipline,
        query=query,
        category=category,
        source_type=source_type,
        family_type=family_type,
        placeholder=placeholder,
        lod=lod,
        sinapi_bound=sinapi_bound,
    )
    items = [item for item in payload["items"] if bool(item.get("marketplace_ready"))]
    return {
        **payload,
        "items": items,
        "count": len(items),
        "marketplace": True,
    }


def get_catalog_item(item_id: str) -> Dict[str, Any]:
    payload = get_registry_item(item_id)
    return {
        "registry_id": payload["registry_id"],
        "generated_at": payload["generated_at"],
        "item": payload["item"],
    }


def build_catalog_qa_report() -> Dict[str, Any]:
    registry = load_registry_items()
    items = registry["items"]
    invalid_items: list[Dict[str, Any]] = []
    counts = {
        "missing_cost": 0,
        "missing_ifc_class": 0,
        "missing_abnt_mapping": 0,
        "missing_preview": 0,
    }

    for item in items:
        issues: list[str] = []
        cost_composition = item.get("cost_composition") if isinstance(item.get("cost_composition"), dict) else {}
        asset_representations = item.get("asset_representations") if isinstance(item.get("asset_representations"), dict) else {}
        has_cost = bool(item.get("sinapi_code")) or bool(cost_composition.get("code")) or bool(cost_composition.get("composition_code"))
        has_ifc_class = bool(str(item.get("ifc_class") or "").strip())
        has_abnt_mapping = bool(item.get("abnt_norms_applicable"))
        has_preview = bool(item.get("preview_asset")) or any(
            asset_representations.get(key) for key in ("hero_glb", "full_glb", "proxy_glb")
        )

        if not has_cost:
            counts["missing_cost"] += 1
            issues.append("missing_cost")
        if not has_ifc_class:
            counts["missing_ifc_class"] += 1
            issues.append("missing_ifc_class")
        if not has_abnt_mapping:
            counts["missing_abnt_mapping"] += 1
            issues.append("missing_abnt_mapping")
        if not has_preview:
            counts["missing_preview"] += 1
            issues.append("missing_preview")

        if issues:
            invalid_items.append(
                {
                    "item_id": item.get("catalog_item_id") or item.get("item_id") or item.get("id"),
                    "name": item.get("name") or item.get("display_name"),
                    "discipline": item.get("discipline"),
                    "category": item.get("category"),
                    "issues": issues,
                }
            )

    valid_item_count = max(0, len(items) - len(invalid_items))
    coverage = {
        "cost": round(((len(items) - counts["missing_cost"]) / len(items)) * 100.0, 2) if items else 100.0,
        "ifc_class": round(((len(items) - counts["missing_ifc_class"]) / len(items)) * 100.0, 2) if items else 100.0,
        "abnt_mapping": round(((len(items) - counts["missing_abnt_mapping"]) / len(items)) * 100.0, 2) if items else 100.0,
        "preview": round(((len(items) - counts["missing_preview"]) / len(items)) * 100.0, 2) if items else 100.0,
    }
    return {
        "registry_id": registry["registry_id"],
        "generated_at": registry["generated_at"],
        "count": len(items),
        "valid_item_count": valid_item_count,
        "invalid_item_count": len(invalid_items),
        "coverage": coverage,
        "missing_data": counts,
        "invalid_items": invalid_items[:200],
    }

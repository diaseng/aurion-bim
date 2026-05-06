from __future__ import annotations

import math
import uuid
from typing import Any, Dict, Iterable, List, Sequence

from apps.catalog.contracts_unified import build_unified_catalog_contract
from apps.core.project_model import utc_now_iso


def safe_number(value: Any, fallback: float = 0.0) -> float:
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return fallback
    if math.isfinite(numeric):
        return numeric
    return fallback


def safe_int(value: Any, fallback: int = 0) -> int:
    return int(round(safe_number(value, fallback)))


def safe_text(value: Any, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text or fallback


def point3(value: Any, fallback: Sequence[float] = (0.0, 0.0, 0.0)) -> List[float]:
    source = value if isinstance(value, (list, tuple)) else list(fallback)
    return [
        safe_number(source[0] if len(source) > 0 else fallback[0], fallback[0]),
        safe_number(source[1] if len(source) > 1 else fallback[1], fallback[1]),
        safe_number(source[2] if len(source) > 2 else fallback[2], fallback[2]),
    ]


def make_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8].upper()}"


def upsert_item(items: List[Dict[str, Any]], item: Dict[str, Any]) -> List[Dict[str, Any]]:
    item_id = safe_text(item.get("id"))
    next_items = [existing for existing in items if safe_text(existing.get("id")) != item_id]
    next_items.append(item)
    next_items.sort(key=lambda current: safe_text(current.get("id")))
    return next_items


def distance3(start: Any, end: Any) -> float:
    a = point3(start)
    b = point3(end)
    return math.sqrt(
        ((b[0] - a[0]) ** 2)
        + ((b[1] - a[1]) ** 2)
        + ((b[2] - a[2]) ** 2)
    )


def clamp(value: float, minimum: float, maximum: float) -> float:
    return min(maximum, max(minimum, value))


def project_point_to_segment(point: Any, start: Any, end: Any) -> List[float]:
    p = point3(point)
    a = point3(start)
    b = point3(end)
    ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]]
    ab_length_sq = (ab[0] ** 2) + (ab[1] ** 2) + (ab[2] ** 2)
    if ab_length_sq <= 1e-9:
        return a
    ap = [p[0] - a[0], p[1] - a[1], p[2] - a[2]]
    t = ((ap[0] * ab[0]) + (ap[1] * ab[1]) + (ap[2] * ab[2])) / ab_length_sq
    t = clamp(t, 0.0, 1.0)
    return [
        round(a[0] + (ab[0] * t), 6),
        round(a[1] + (ab[1] * t), 6),
        round(a[2] + (ab[2] * t), 6),
    ]


def distance_point_to_segment(point: Any, start: Any, end: Any) -> float:
    projected = project_point_to_segment(point, start, end)
    return distance3(point, projected)


def next_nominal_size(current_value: float, sizes: Iterable[float], factor: float = 1.0) -> float:
    target = safe_number(current_value) * factor
    size_list = [float(item) for item in sizes]
    for size in size_list:
        if target <= size:
            return size
    return size_list[-1] if size_list else target


def average_position(points: Iterable[Any]) -> List[float]:
    normalized = [point3(point) for point in points]
    if not normalized:
        return [0.0, 0.0, 0.0]
    return [
        sum(item[0] for item in normalized) / len(normalized),
        sum(item[1] for item in normalized) / len(normalized),
        sum(item[2] for item in normalized) / len(normalized),
    ]


def element_index_entry(element_id: str, element_type: str, **extra: Any) -> Dict[str, Any]:
    payload = {
        "id": safe_text(element_id),
        "type": safe_text(element_type, "generic"),
        "updated_at": utc_now_iso(),
    }
    payload.update({key: value for key, value in extra.items() if value is not None})
    return payload


def catalog_reference(payload: Dict[str, Any]) -> Dict[str, Any] | None:
    source = payload.get("catalog") if isinstance(payload.get("catalog"), dict) else {}
    item_id = safe_text(source.get("item_id") or payload.get("catalog_item_id"))
    if not item_id:
        return None

    asset_representations = source.get("asset_representations") if isinstance(source.get("asset_representations"), dict) else {}
    reference = {
        "item_id": item_id,
        "name": safe_text(source.get("name")),
        "category": safe_text(source.get("category")),
        "discipline": safe_text(source.get("discipline")),
        "family_type": safe_text(source.get("family_type")),
        "version": safe_text(source.get("version")),
        "source_type": safe_text(source.get("source_type")),
        "source_ref": safe_text(source.get("source_ref")) or None,
        "preview_asset": safe_text(source.get("preview_asset")) or None,
        "placeholder": bool(source.get("placeholder", False)),
        "asset_representations": {
            "proxy_glb": safe_text(asset_representations.get("proxy_glb")) or None,
            "full_glb": safe_text(asset_representations.get("full_glb")) or None,
            "hero_glb": safe_text(asset_representations.get("hero_glb")) or None,
            "metadata_json": safe_text(asset_representations.get("metadata_json")) or None,
        },
    }
    reference.update(
        build_unified_catalog_contract(
            {
                **reference,
                "family_id": source.get("family_id"),
                "sinapi_code": source.get("sinapi_code"),
                "cost_composition": source.get("cost_composition"),
                "material_profile": source.get("material_profile"),
                "ifc_class": source.get("ifc_class"),
                "ifc_properties": source.get("ifc_properties"),
                "geometry_ref": source.get("geometry_ref"),
            }
        )
    )
    return reference


def ifc_reference(payload: Dict[str, Any]) -> Dict[str, Any] | None:
    source = payload.get("ifc") if isinstance(payload.get("ifc"), dict) else {}
    entity_type = safe_text(source.get("entity_type") or payload.get("ifc_entity_type"))
    if not entity_type:
        return None

    return {
        "entity_type": entity_type,
        "tag": safe_text(source.get("tag") or payload.get("ifc_tag")) or None,
        "global_id": safe_text(source.get("global_id") or payload.get("ifc_global_id")) or None,
        "name": safe_text(source.get("name") or payload.get("ifc_name")) or None,
        "source_path": safe_text(source.get("source_path") or payload.get("ifc_source_path")) or None,
        "import_id": safe_text(source.get("import_id") or payload.get("ifc_import_id")) or None,
        "mapped_category": safe_text(source.get("mapped_category") or payload.get("ifc_mapped_category")) or None,
        "mapped_discipline": safe_text(source.get("mapped_discipline") or payload.get("ifc_mapped_discipline")) or None,
    }

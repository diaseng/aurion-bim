from __future__ import annotations

from typing import Any, Dict, List, Optional

from .catalog_registry import get_registry_item, list_registry_items


def list_catalog_items(
    *,
    discipline: Optional[str] = None,
    query: Optional[str] = None,
    category: Optional[str] = None,
    source_type: Optional[str] = None,
    family_type: Optional[str] = None,
    placeholder: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    payload = list_registry_items(
        discipline=discipline,
        query=query,
        category=category,
        source_type=source_type,
        family_type=family_type,
        placeholder=placeholder,
    )
    return payload["items"]


def get_catalog_item(item_id: str) -> Dict[str, Any]:
    return get_registry_item(item_id)["item"]

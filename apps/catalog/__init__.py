from __future__ import annotations

from typing import Any


def build_catalog_snapshot_reference(*args: Any, **kwargs: Any):
    from .catalog_registry import build_catalog_snapshot_reference as _impl

    return _impl(*args, **kwargs)


def register_catalog_item(*args: Any, **kwargs: Any):
    from .catalog_registry import register_catalog_item as _impl

    return _impl(*args, **kwargs)


def get_catalog_item(*args: Any, **kwargs: Any):
    from .catalog_service import get_catalog_item as _impl

    return _impl(*args, **kwargs)


def list_catalog_items(*args: Any, **kwargs: Any):
    from .catalog_service import list_catalog_items as _impl

    return _impl(*args, **kwargs)

__all__ = [
    "build_catalog_snapshot_reference",
    "get_catalog_item",
    "list_catalog_items",
    "register_catalog_item",
]

from typing import Dict, Any

_geometry_cache: Dict[str, Any] = {}

def cache_geometry(element_id: str, geometry: Any) -> None:
    _geometry_cache[element_id] = geometry

def invalidate_cache(element_id: str) -> None:
    if element_id in _geometry_cache:
        del _geometry_cache[element_id]

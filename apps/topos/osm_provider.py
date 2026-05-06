from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from aurion_core import engine_root, ensure_dirs


OVERPASS_API_URL = "https://overpass-api.de/api/interpreter"
_REQUEST_TIMEOUT_S = 20
_MAX_ATTEMPTS = 2

CACHE_DIR = engine_root("topos") / "cache"
ensure_dirs(CACHE_DIR)


def _bbox_from_latlon(lat: float, lon: float, radius_m: float) -> Tuple[float, float, float, float]:
    lat_delta = radius_m / 111_111.0
    lon_delta = radius_m / (111_111.0 * max(math.cos(math.radians(lat)), 1e-6))
    return (lat - lat_delta, lon - lon_delta, lat + lat_delta, lon + lon_delta)


def _cache_key(lat: float, lon: float, radius: float) -> str:
    payload = f"{lat:.6f},{lon:.6f},{radius:.1f}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _cache_path(lat: float, lon: float, radius: float) -> Path:
    return CACHE_DIR / f"osm_{_cache_key(lat, lon, radius)}.json"


def _default_layers() -> Dict[str, List[Dict[str, Any]]]:
    return {
        "roads_layer": [],
        "buildings_layer": [],
        "parcels_layer": [],
        "water_layer": [],
        "vegetation_layer": [],
    }


def _to_geometry_ref(element: Dict[str, Any], geometry_type: str, coords: Any) -> Dict[str, Any]:
    return {
        "type": "osm",
        "proxy_type": geometry_type,
        "osm_type": element.get("type"),
        "osm_id": element.get("id"),
        "tags": element.get("tags", {}),
        "geometry": {
            "type": geometry_type,
            "coordinates": coords,
        },
    }


def _classify_element(element: Dict[str, Any]) -> Optional[str]:
    tags = element.get("tags") or {}
    if not isinstance(tags, dict):
        return None

    if tags.get("highway"):
        return "roads"
    if tags.get("building"):
        return "buildings"
    if tags.get("natural") in {"water", "bay", "strait"} or tags.get("waterway"):
        return "water"
    if tags.get("natural") in {"tree", "wood"} or tags.get("landuse") == "forest":
        return "vegetation"
    if tags.get("landuse") or tags.get("parcel") or tags.get("addr:postcode"):
        return "parcels"
    return None


def _element_geometry(element: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if element.get("type") == "node":
        lat = element.get("lat")
        lon = element.get("lon")
        if lat is not None and lon is not None:
            return {"type": "Point", "coordinates": [lon, lat]}

    geom = element.get("geometry")
    if not geom or not isinstance(geom, list):
        return None

    coords = [
        [pt.get("lon"), pt.get("lat")]
        for pt in geom
        if pt.get("lat") is not None and pt.get("lon") is not None
    ]
    if not coords:
        return None

    if len(coords) >= 4 and coords[0] == coords[-1]:
        return {"type": "Polygon", "coordinates": [coords]}
    return {"type": "LineString", "coordinates": coords}


def _flatten_layers(layers: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
    out: List[Dict[str, Any]] = []
    for items in layers.values():
        out.extend(items)
    return out


def _base_payload(lat: float, lon: float, radius: float) -> Dict[str, Any]:
    return {
        "lat": lat,
        "lon": lon,
        "radius": radius,
        "status": "ok",
        "reason": None,
        "data": [],
        "layers": _default_layers(),
        "cached": False,
        "fetched_at": int(time.time()),
    }


def _query_text(bbox: str) -> str:
    return f"""
[out:json][timeout:25];
(
  node[natural=tree]({bbox});
  way[highway]({bbox});
  way[building]({bbox});
  way[landuse]({bbox});
  way[landuse=forest]({bbox});
  way[natural=water]({bbox});
  way[natural=wood]({bbox});
  relation[landuse]({bbox});
  relation[landuse=forest]({bbox});
  relation[natural=water]({bbox});
  relation[natural=wood]({bbox});
);
out body geom;
""".strip()


def _post_overpass(query: str) -> Dict[str, Any]:
    last_error: Optional[Exception] = None
    for attempt in range(_MAX_ATTEMPTS):
        try:
            response = requests.post(
                OVERPASS_API_URL,
                data=query,
                timeout=_REQUEST_TIMEOUT_S,
                headers={"User-Agent": "AurionBIM/1.0 (topos-osm-provider)"},
            )
            response.raise_for_status()
            return response.json()
        except Exception as exc:
            last_error = exc
            if attempt + 1 >= _MAX_ATTEMPTS:
                break
    raise RuntimeError(str(last_error or "OSM request failed"))


def _payload_from_elements(lat: float, lon: float, radius: float, elements: List[Dict[str, Any]]) -> Dict[str, Any]:
    layers = _default_layers()
    for element in elements:
        category = _classify_element(element)
        if not category:
            continue
        geometry = _element_geometry(element)
        if not geometry:
            continue
        feature = {
            "id": f"{element.get('type')}|{element.get('id')}",
            "category": category,
            "tags": element.get("tags", {}),
            "geometry_ref": _to_geometry_ref(element, geometry.get("type"), geometry.get("coordinates")),
            "geometry": geometry,
        }
        if category == "roads":
            layers["roads_layer"].append(feature)
        elif category == "buildings":
            layers["buildings_layer"].append(feature)
        elif category == "water":
            layers["water_layer"].append(feature)
        elif category == "vegetation":
            layers["vegetation_layer"].append(feature)
        else:
            layers["parcels_layer"].append(feature)

    payload = _base_payload(lat, lon, radius)
    payload["layers"] = layers
    payload["data"] = _flatten_layers(layers)
    return payload


def _read_cache(cache_file: Path) -> Optional[Dict[str, Any]]:
    if not cache_file.exists():
        return None
    try:
        payload = json.loads(cache_file.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    payload.setdefault("status", "ok")
    payload.setdefault("reason", None)
    payload.setdefault("data", _flatten_layers(payload.get("layers", {}) or {}))
    payload.setdefault("cached", True)
    return payload


def query_osm_context(lat: float, lon: float, radius: float, force_refresh: bool = False) -> Dict[str, Any]:
    cache_file = _cache_path(lat, lon, radius)
    cached_payload = _read_cache(cache_file)
    if cached_payload and not force_refresh:
        cached_payload["cached"] = True
        return cached_payload

    min_lat, min_lon, max_lat, max_lon = _bbox_from_latlon(lat, lon, radius)
    bbox = f"{min_lat},{min_lon},{max_lat},{max_lon}"

    try:
        raw_payload = _post_overpass(_query_text(bbox))
        out = _payload_from_elements(lat, lon, radius, raw_payload.get("elements", []))
        try:
            cache_file.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass
        return out
    except Exception as exc:
        if cached_payload:
            cached_payload["status"] = "fallback"
            cached_payload["reason"] = f"OSM unavailable; stale cache served: {exc}"
            cached_payload["cached"] = True
            cached_payload["data"] = _flatten_layers(cached_payload.get("layers", {}) or {})
            return cached_payload

        out = _base_payload(lat, lon, radius)
        out["status"] = "fallback"
        out["reason"] = f"OSM unavailable: {exc}"
        out["data"] = []
        return out

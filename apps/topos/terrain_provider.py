from __future__ import annotations

import gzip
import math
import struct
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

from aurion_core import engine_root, ensure_dirs


_CACHE_DIR = engine_root("topos") / "cache"
_TERRAIN_DIR = engine_root("topos") / "terrain"
_SRTM_CACHE_DIR = _TERRAIN_DIR / "srtm"
_REQUEST_TIMEOUT_S = 20
_MAX_ATTEMPTS = 2
ensure_dirs(_CACHE_DIR, _TERRAIN_DIR, _SRTM_CACHE_DIR)


def _make_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _hgt_tile_name(lat: float, lon: float) -> str:
    lat_i = int(math.floor(lat))
    lon_i = int(math.floor(lon))
    lat_prefix = "N" if lat_i >= 0 else "S"
    lon_prefix = "E" if lon_i >= 0 else "W"
    return f"{lat_prefix}{abs(lat_i):02d}{lon_prefix}{abs(lon_i):03d}.hgt"


def _download_srtm_tile(tile_name: str) -> Optional[Path]:
    dest_path = _SRTM_CACHE_DIR / tile_name
    if dest_path.exists():
        return dest_path

    base_urls = [
        "https://s3.amazonaws.com/elevation-tiles-prod/skadi",
        "https://tile4.openstreetmap.fr/hgt",
    ]
    tile_base = tile_name.replace(".hgt", "")
    candidates = []
    for base in base_urls:
        candidates.append((f"{base}/{tile_base}.hgt", dest_path))
        candidates.append((f"{base}/{tile_base}.hgt.gz", dest_path.with_suffix(".hgt.gz")))

    headers = {"User-Agent": "AurionBIM/1.0 (terrain-provider)"}
    for url, local_path in candidates:
        for attempt in range(_MAX_ATTEMPTS):
            try:
                response = requests.get(url, timeout=_REQUEST_TIMEOUT_S, headers=headers)
                if response.status_code != 200:
                    continue
                local_path.write_bytes(response.content)
                if local_path.suffix == ".gz":
                    with gzip.open(local_path, "rb") as gz:
                        content = gz.read()
                    target = local_path.with_suffix("")
                    target.write_bytes(content)
                    local_path.unlink(missing_ok=True)
                    return target
                return local_path
            except Exception:
                if attempt + 1 >= _MAX_ATTEMPTS:
                    break

    return None


def _parse_hgt(path: Path) -> Optional[Tuple[int, int, List[int]]]:
    try:
        raw = path.read_bytes()
    except Exception:
        return None

    if len(raw) % 2 != 0:
        return None

    count = len(raw) // 2
    side = int(math.sqrt(count))
    if side * side != count:
        return None

    values = struct.unpack(f">{count}h", raw)
    return side, side, list(values)


def _bounds_from_tile(lat: float, lon: float) -> Dict[str, float]:
    lat_i = int(math.floor(lat))
    lon_i = int(math.floor(lon))
    return {
        "min_lat": float(lat_i),
        "max_lat": float(lat_i + 1),
        "min_lon": float(lon_i),
        "max_lon": float(lon_i + 1),
    }


def _downsample_grid(values: List[int], side: int, max_points: int = 64) -> Tuple[List[int], int]:
    if side <= max_points:
        return values, side
    step = max(1, side // max_points)
    new_side = (side - 1) // step + 1
    downsampled: List[int] = []
    for row in range(0, side, step):
        start = row * side
        row_vals = values[start : start + side]
        downsampled.extend(row_vals[0:side:step])
    return downsampled, new_side


def _build_mesh_from_hgt(lat: float, lon: float, values: List[int], side: int) -> Dict[str, Any]:
    bounds = _bounds_from_tile(lat, lon)
    min_lat = bounds["min_lat"]
    max_lat = bounds["max_lat"]
    min_lon = bounds["min_lon"]
    max_lon = bounds["max_lon"]

    lat_step = (max_lat - min_lat) / (side - 1) if side > 1 else 0
    lon_step = (max_lon - min_lon) / (side - 1) if side > 1 else 0

    points: List[Dict[str, Any]] = []
    for row in range(side):
        for col in range(side):
            idx = row * side + col
            elev = float(values[idx]) if values[idx] != -32768 else 0.0
            lat_pt = max_lat - (row * lat_step)
            lon_pt = min_lon + (col * lon_step)
            points.append(
                {
                    "id": f"P_{row}_{col}",
                    "position": [lon_pt, lat_pt, elev],
                    "elevation": elev,
                }
            )

    triangles: List[List[int]] = []
    for row in range(side - 1):
        for col in range(side - 1):
            i0 = row * side + col
            i1 = i0 + 1
            i2 = i0 + side
            i3 = i2 + 1
            triangles.append([i0, i1, i3])
            triangles.append([i0, i3, i2])

    area_m2 = (111_111 * (max_lat - min_lat)) * (111_111 * (max_lon - min_lon))
    return {
        "id": _make_id("terrain"),
        "points": points,
        "triangles": triangles,
        "area_m2": area_m2,
    }


def _stub_mesh(lat: float, lon: float, resolution_m: float) -> Dict[str, Any]:
    points: List[Dict[str, Any]] = []
    coords = [(-1, -1), (-1, 1), (1, 1), (1, -1)]
    for index, (dx, dy) in enumerate(coords):
        p_lat = lat + (dy * (resolution_m / 111_111.0))
        p_lon = lon + (dx * (resolution_m / (111_111.0 * max(math.cos(math.radians(lat)), 1e-6))))
        elev = float((math.sin(math.radians(p_lat)) + math.cos(math.radians(p_lon))) * 10.0)
        points.append(
            {
                "id": f"P{index}",
                "position": [p_lon, p_lat, elev],
                "elevation": elev,
            }
        )

    return {
        "id": _make_id("terrain"),
        "points": points,
        "triangles": [[0, 1, 2], [0, 2, 3]],
        "area_m2": resolution_m * resolution_m,
    }


def generate_terrain_mesh(lat: float, lon: float, resolution_m: float = 10.0) -> Dict[str, Any]:
    tile_name = _hgt_tile_name(lat, lon)
    hgt_path = _SRTM_CACHE_DIR / tile_name
    if not hgt_path.exists():
        hgt_path = _download_srtm_tile(tile_name) or hgt_path

    source_metadata: Dict[str, Any] = {
        "source": "stub",
        "tile": tile_name,
        "cached": hgt_path.exists(),
    }

    if hgt_path.exists():
        parsed = _parse_hgt(hgt_path)
        if parsed is not None:
            side, _, values = parsed
            values_down, side_down = _downsample_grid(values, side, max_points=64)
            mesh = _build_mesh_from_hgt(lat, lon, values_down, side_down)
            bounds = _bounds_from_tile(lat, lon)
            source_metadata.update({"source": "srtm", "path": str(hgt_path)})
            return {
                "status": "ok",
                "reason": None,
                "data": [],
                "terrain_mesh": mesh,
                "elevation_data": {
                    "tile": tile_name,
                    "resolution_points": side_down,
                    "source": "srtm",
                },
                "bounds": bounds,
                "source_metadata": source_metadata,
            }

    mesh = _stub_mesh(lat, lon, resolution_m)
    bounds = _bounds_from_tile(lat, lon)
    return {
        "status": "fallback",
        "reason": f"SRTM unavailable for tile {tile_name}; using procedural terrain stub.",
        "data": [],
        "terrain_mesh": mesh,
        "elevation_data": {
            "lat": lat,
            "lon": lon,
            "resolution_m": resolution_m,
            "average_elevation": sum(p["elevation"] for p in mesh["points"]) / len(mesh["points"]),
            "source": "stub",
        },
        "bounds": bounds,
        "source_metadata": source_metadata,
    }

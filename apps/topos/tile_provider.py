from __future__ import annotations

import base64
import enum
from typing import Any, Dict, Tuple

import requests


class TileProvider(str, enum.Enum):
    bing = "bing"
    google = "google"


_MAX_ATTEMPTS = 2
_PLACEHOLDER_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIW2NkYGD4DwABBAEAAP4nGQAAAABJRU5ErkJggg=="
)


def _quadkey(z: int, x: int, y: int) -> str:
    quadkey = []
    for i in range(z, 0, -1):
        digit = 0
        mask = 1 << (i - 1)
        if (x & mask) != 0:
            digit += 1
        if (y & mask) != 0:
            digit += 2
        quadkey.append(str(digit))
    return "".join(quadkey)


def _google_tile_url(z: int, x: int, y: int) -> str:
    return f"https://mt0.google.com/vt/lyrs=s&x={x}&y={y}&z={z}"


def _bing_tile_url(z: int, x: int, y: int) -> str:
    quad = _quadkey(z, x, y)
    return f"https://t0.tiles.virtualearth.net/tiles/a{quad}.jpeg?g=1"


def _placeholder(reason: str, provider: str, z: int, x: int, y: int) -> Tuple[bytes, str, Dict[str, Any]]:
    return (
        _PLACEHOLDER_PNG,
        "image/png",
        {
            "status": "fallback",
            "reason": reason,
            "provider": provider,
            "z": z,
            "x": x,
            "y": y,
        },
    )


def fetch_tile(provider: str, z: int, x: int, y: int, timeout: float = 12.0) -> Tuple[bytes, str, Dict[str, Any]]:
    provider_normalized = str(provider or "").lower()
    if provider_normalized not in TileProvider.__members__:
        return _placeholder(f"Unsupported provider: {provider}", provider_normalized or "unknown", z, x, y)

    if provider_normalized == TileProvider.google.value:
        url = _google_tile_url(z, x, y)
    else:
        url = _bing_tile_url(z, x, y)

    headers = {"User-Agent": "AurionBIM/1.0 (tile-provider)"}
    last_error: Exception | None = None

    for attempt in range(_MAX_ATTEMPTS):
        try:
            response = requests.get(url, headers=headers, timeout=timeout)
            response.raise_for_status()
            content_type = response.headers.get("Content-Type", "image/png")
            return (
                response.content,
                content_type,
                {
                    "status": "ok",
                    "reason": None,
                    "provider": provider_normalized,
                    "z": z,
                    "x": x,
                    "y": y,
                },
            )
        except Exception as exc:
            last_error = exc
            if attempt + 1 >= _MAX_ATTEMPTS:
                break

    return _placeholder(
        f"Tile provider unavailable: {last_error or 'unknown error'}",
        provider_normalized,
        z,
        x,
        y,
    )

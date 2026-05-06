from __future__ import annotations

from pathlib import Path

SEGMENT_DIR_MARKERS = {
    "unit": "unit",
    "integration": "integration",
    "e2e": "e2e",
}

SLOW_KEYWORDS = (
    "benchmark",
    "full_product_flow",
    "ingest",
    "live",
    "load",
    "multidiscipline",
    "performance",
    "runtime",
    "sinapi",
    "workflow",
)

FRONTEND_COUPLED_KEYWORDS = (
    "browser",
    "dashboard",
    "frontend",
    "panel",
    "picker",
    "surface",
    "ui",
    "viewer",
)


def normalize_test_path(path: str | Path) -> tuple[tuple[str, ...], str]:
    normalized = Path(path)
    return tuple(part.lower() for part in normalized.parts), normalized.stem.lower()


def infer_segment_markers(path: str | Path) -> set[str]:
    parts, stem = normalize_test_path(path)
    markers: set[str] = set()

    assigned_segment = False
    for directory, marker_name in SEGMENT_DIR_MARKERS.items():
        if directory in parts:
            markers.add(marker_name)
            assigned_segment = True
            break

    if not assigned_segment:
        markers.add("platform")

    if "e2e" in parts or any(keyword in stem for keyword in SLOW_KEYWORDS):
        markers.add("slow")

    if any(keyword in stem for keyword in FRONTEND_COUPLED_KEYWORDS):
        markers.add("frontend_coupled")

    return markers

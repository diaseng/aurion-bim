from __future__ import annotations

import json
import re
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Tuple

from apps.catalog.catalog_registry import (
    build_catalog_snapshot_reference,
    get_registry_item,
    list_registry_items,
    register_catalog_item,
)
from apps.core.clash_detection import load_coordination_state, run_coordination, save_coordination_state
from apps.core.project_model import utc_now_iso
from apps.core.revision_discipline_storage import resolve_revision_context
from apps.core.revisions import get_latest_revision
from apps.engines.common import point3, safe_number, safe_text
from apps.engines.electrical import upsert_electrical_circuit, upsert_electrical_point
from apps.engines.hydraulic import upsert_hydraulic_network
from apps.engines.interior import upsert_interior_layout
from apps.engines.structural import upsert_structural_analysis

from .models import (
    IFCClashReport,
    IFCClashReviewEntry,
    IFCFederationImportItem,
    IFCImportManifest,
    IFCImportedElement,
    IFCImportRequest,
    IFCLinkedModelSummary,
)


ENTITY_PATTERN = re.compile(r"^(#\d+)\s*=\s*(IFC[A-Z0-9_]+)\((.*)\)\s*;\s*$", flags=re.IGNORECASE)

SUPPORTED_ARCHITECTURE = {"IFCWALL", "IFCDOOR", "IFCWINDOW", "IFCSLAB"}
SUPPORTED_STRUCTURAL = {"IFCBEAM", "IFCCOLUMN"}
SUPPORTED_ELECTRICAL = {"IFCLIGHTFIXTURE", "IFCOUTLET"}
SUPPORTED_HYDRAULIC = {"IFCFLOWTERMINAL", "IFCSANITARYTERMINAL", "IFCPIPESEGMENT", "IFCFLOWSEGMENT"}

GENERIC_PROXY_HINTS = {
    "light": ("electrical", "light", "light"),
    "luminaria": ("electrical", "light", "light"),
    "outlet": ("electrical", "outlet", "outlet"),
    "tomada": ("electrical", "outlet", "outlet"),
    "sanitary": ("hydraulic", "sanitary", "sanitary"),
    "toilet": ("hydraulic", "sanitary", "sanitary"),
    "sink": ("hydraulic", "sanitary", "sanitary"),
    "pipe": ("hydraulic", "pipe", "pipe"),
}


def _import_root(project_id: str, revision_id: str) -> Path:
    revision_dir = resolve_revision_context(project_id, revision_id)
    root = revision_dir / "ifc" / "imports"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _federation_root(project_id: str, revision_id: str) -> Path:
    revision_dir = resolve_revision_context(project_id, revision_id)
    root = revision_dir / "ifc" / "federation"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _linked_models_path(project_id: str, revision_id: str) -> Path:
    return _federation_root(project_id, revision_id) / "linked_models.json"


def _clash_report_path(project_id: str, revision_id: str) -> Path:
    return _federation_root(project_id, revision_id) / "clash_report.json"


def _normalize_ifc_text(content: str) -> str:
    text = safe_text(content)
    if "\\n" in text and "\n" not in text:
        text = text.replace("\\n", "\n")
    return text


def _split_args(payload: str) -> List[str]:
    args: List[str] = []
    current: List[str] = []
    depth = 0
    in_string = False
    index = 0
    while index < len(payload):
        char = payload[index]
        if char == "'":
            current.append(char)
            if in_string and index + 1 < len(payload) and payload[index + 1] == "'":
                current.append(payload[index + 1])
                index += 2
                continue
            in_string = not in_string
            index += 1
            continue
        if not in_string:
            if char == "(":
                depth += 1
            elif char == ")":
                depth = max(0, depth - 1)
            elif char == "," and depth == 0:
                args.append("".join(current).strip())
                current = []
                index += 1
                continue
        current.append(char)
        index += 1
    if current:
        args.append("".join(current).strip())
    return args


def _parse_entities(content: str) -> Dict[str, Dict[str, Any]]:
    lines = _normalize_ifc_text(content).splitlines()
    buffer: List[str] = []
    entities: Dict[str, Dict[str, Any]] = {}
    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("//"):
            continue
        buffer.append(line)
        if ";" not in line:
            continue
        statement = " ".join(buffer)
        buffer = []
        match = ENTITY_PATTERN.match(statement)
        if not match:
            continue
        tag, entity_type, args_payload = match.groups()
        quoted = re.findall(r"'([^']*)'", statement)
        entities[tag] = {
            "tag": tag,
            "entity_type": entity_type.upper(),
            "args": _split_args(args_payload),
            "quoted": quoted,
            "raw": statement,
        }
    return entities


def _quoted_name(entity: Mapping[str, Any]) -> str:
    quoted = entity.get("quoted") if isinstance(entity.get("quoted"), list) else []
    if len(quoted) >= 2:
        return safe_text(quoted[1], safe_text(quoted[0]))
    if quoted:
        return safe_text(quoted[0])
    return safe_text(entity.get("tag"))


def _args(entity: Mapping[str, Any]) -> List[str]:
    value = entity.get("args")
    return value if isinstance(value, list) else []


def _entity_arg(entity: Mapping[str, Any], index: int) -> str | None:
    args = _args(entity)
    if index < 0 or index >= len(args):
        return None
    token = safe_text(args[index])
    return token or None


def _ref_tag(token: str | None) -> str | None:
    text = safe_text(token)
    return text if text.startswith("#") else None


def _parse_point_literal(token: str | None) -> List[float] | None:
    text = safe_text(token)
    match = re.search(r"\(([^()]+)\)", text)
    if not match:
        return None
    parts = [part.strip() for part in match.group(1).split(",")]
    if not parts:
        return None
    values = [safe_number(part, 0.0) for part in parts[:3]]
    while len(values) < 3:
        values.append(0.0)
    return values


def _resolve_cartesian_point(tag: str | None, entities: Mapping[str, Dict[str, Any]]) -> List[float] | None:
    entity = entities.get(safe_text(tag))
    if not entity or safe_text(entity.get("entity_type")) != "IFCCARTESIANPOINT":
        return None
    for token in _args(entity):
        parsed = _parse_point_literal(token)
        if parsed is not None:
            return parsed
    return None


def _resolve_axis_position(tag: str | None, entities: Mapping[str, Dict[str, Any]]) -> List[float] | None:
    entity = entities.get(safe_text(tag))
    if not entity:
        return None
    if safe_text(entity.get("entity_type")) in {"IFCAXIS2PLACEMENT3D", "IFCAXIS2PLACEMENT2D"}:
        point = _resolve_cartesian_point(_ref_tag(_entity_arg(entity, 0)), entities)
        if point is not None:
            return point
    return None


def _resolve_local_placement(tag: str | None, entities: Mapping[str, Dict[str, Any]]) -> List[float]:
    entity = entities.get(safe_text(tag))
    if not entity or safe_text(entity.get("entity_type")) != "IFCLOCALPLACEMENT":
        return [0.0, 0.0, 0.0]
    absolute = _resolve_local_placement(_ref_tag(_entity_arg(entity, 0)), entities) if _ref_tag(_entity_arg(entity, 0)) else [0.0, 0.0, 0.0]
    relative = _resolve_axis_position(_ref_tag(_entity_arg(entity, 1)), entities) or [0.0, 0.0, 0.0]
    return [
        round(absolute[0] + relative[0], 3),
        round(absolute[1] + relative[1], 3),
        round(absolute[2] + relative[2], 3),
    ]


def _resolve_rect_profile(tag: str | None, entities: Mapping[str, Dict[str, Any]]) -> Tuple[float, float] | None:
    entity = entities.get(safe_text(tag))
    if not entity:
        return None
    args = _args(entity)
    if safe_text(entity.get("entity_type")) == "IFCRECTANGLEPROFILEDEF":
        width = safe_number(_entity_arg(entity, len(args) - 2), 1.0)
        depth = safe_number(_entity_arg(entity, len(args) - 1), 0.15)
        return max(width, 0.05), max(depth, 0.05)
    return None


def _resolve_extrusion(tag: str | None, entities: Mapping[str, Dict[str, Any]]) -> Dict[str, float] | None:
    entity = entities.get(safe_text(tag))
    if not entity or safe_text(entity.get("entity_type")) != "IFCEXTRUDEDAREASOLID":
        return None
    profile = _resolve_rect_profile(_ref_tag(_entity_arg(entity, 0)), entities)
    if profile is None:
        return None
    height = max(safe_number(_entity_arg(entity, len(_args(entity)) - 1), 1.0), 0.05)
    return {
        "length": round(profile[0], 3),
        "width": round(profile[1], 3),
        "height": round(height, 3),
        "depth": round(profile[1], 3),
        "thickness": round(profile[1], 3),
    }


def _resolve_shape_dimensions(tag: str | None, entities: Mapping[str, Dict[str, Any]]) -> Dict[str, float]:
    entity = entities.get(safe_text(tag))
    if not entity:
        return {}
    entity_type = safe_text(entity.get("entity_type"))
    if entity_type == "IFCPRODUCTDEFINITIONSHAPE":
        for token in _args(entity):
            for ref in re.findall(r"#\d+", token):
                resolved = _resolve_shape_dimensions(ref, entities)
                if resolved:
                    return resolved
    if entity_type == "IFCSHAPEREPRESENTATION":
        for token in _args(entity):
            for ref in re.findall(r"#\d+", token):
                extrusion = _resolve_extrusion(ref, entities)
                if extrusion:
                    return extrusion
    return {}


def _infer_proxy_mapping(entity_type: str, label: str) -> Tuple[str, str, str]:
    normalized_type = safe_text(entity_type).upper()
    normalized_label = safe_text(label).lower()

    if normalized_type in SUPPORTED_ARCHITECTURE:
        if normalized_type == "IFCWALL":
            return "interior", "wall", "wall"
        if normalized_type == "IFCDOOR":
            return "interior", "door", "door"
        if normalized_type == "IFCWINDOW":
            return "interior", "window", "window"
        return "structural", "slab", "slab"

    if normalized_type in SUPPORTED_STRUCTURAL:
        if normalized_type == "IFCCOLUMN":
            return "structural", "column", "column"
        return "structural", "beam", "beam"

    if normalized_type in SUPPORTED_ELECTRICAL:
        if normalized_type == "IFCLIGHTFIXTURE":
            return "electrical", "light", "light"
        return "electrical", "outlet", "outlet"

    if normalized_type in SUPPORTED_HYDRAULIC:
        if normalized_type in {"IFCPIPESEGMENT", "IFCFLOWSEGMENT"}:
            return "hydraulic", "pipe", "pipe"
        return "hydraulic", "sanitary", "hydraulic-fixture"

    for hint, mapping in GENERIC_PROXY_HINTS.items():
        if hint in normalized_label:
            return mapping

    return "interior", "furniture", "furniture"


def _entity_global_id(entity: Mapping[str, Any]) -> str | None:
    quoted = entity.get("quoted") if isinstance(entity.get("quoted"), list) else []
    if quoted:
        return safe_text(quoted[0]) or None
    return None


def _default_dimensions(category: str) -> Dict[str, float]:
    defaults = {
        "wall": {"length": 4.0, "width": 0.15, "height": 2.8},
        "door": {"width": 0.9, "depth": 0.12, "height": 2.1},
        "window": {"width": 1.2, "depth": 0.12, "height": 1.0},
        "slab": {"length": 4.0, "width": 4.0, "height": 0.12},
        "light": {"width": 0.35, "depth": 0.35, "height": 0.08},
        "outlet": {"width": 0.14, "depth": 0.1, "height": 0.14},
        "sanitary": {"width": 0.6, "depth": 0.75, "height": 0.8},
        "pipe": {"length": 2.4, "width": 0.032, "height": 0.032},
        "beam": {"length": 4.0, "width": 0.25, "height": 0.45},
        "column": {"width": 0.3, "depth": 0.3, "height": 3.0},
        "furniture": {"width": 1.2, "depth": 0.8, "height": 0.9},
    }
    return dict(defaults.get(category, defaults["furniture"]))


def _normalized_dimensions(category: str, dimensions: Mapping[str, Any] | None) -> Dict[str, float]:
    merged = _default_dimensions(category)
    for key, value in (dimensions or {}).items():
        numeric = safe_number(value, merged.get(str(key), 0.0))
        if numeric > 0:
            merged[str(key)] = round(numeric, 3)
    if "depth" not in merged and "width" in merged:
        merged["depth"] = merged["width"]
    if "thickness" not in merged and "depth" in merged:
        merged["thickness"] = merged["depth"]
    return merged


def _build_internal_elements(content: str, import_id: str, filename: str) -> List[Dict[str, Any]]:
    entities = _parse_entities(content)
    imported: List[Dict[str, Any]] = []
    counters: Counter[str] = Counter()

    for entity in entities.values():
        entity_type = safe_text(entity.get("entity_type")).upper()
        label = _quoted_name(entity)
        discipline, category, proxy_type = _infer_proxy_mapping(entity_type, label)
        if category == "furniture" and entity_type not in {"IFCBUILDINGELEMENTPROXY"}:
            continue

        counters[f"{discipline}:{category}"] += 1
        ordinal = counters[f"{discipline}:{category}"]
        position = _resolve_local_placement(_ref_tag(_entity_arg(entity, 5)), entities)
        dimensions = _normalized_dimensions(category, _resolve_shape_dimensions(_ref_tag(_entity_arg(entity, 6)), entities))

        imported.append(
            {
                "source_tag": safe_text(entity.get("tag")),
                "entity_type": entity_type,
                "global_id": _entity_global_id(entity),
                "label": label,
                "discipline": discipline,
                "category": category,
                "proxy_type": proxy_type,
                "position": position,
                "dimensions": dimensions,
                "element_id": f"IFC_{discipline[:3].upper()}_{category[:3].upper()}_{import_id[-4:].upper()}_{ordinal:03d}",
                "filename": filename,
                "ifc": {
                    "entity_type": entity_type,
                    "tag": safe_text(entity.get("tag")),
                    "global_id": _entity_global_id(entity),
                    "name": label,
                    "source_path": None,
                    "import_id": import_id,
                    "mapped_category": category,
                    "mapped_discipline": discipline,
                },
            }
        )

    return imported


def _catalog_seed_for_import(discipline: str, category: str) -> Dict[str, Any] | None:
    registry = list_registry_items(discipline=discipline, category=category)
    items = registry.get("items", []) if isinstance(registry, dict) else []
    for item in items:
        if isinstance(item, dict) and not bool(item.get("placeholder")):
            return dict(item)
    for item in items:
        if isinstance(item, dict):
            return dict(item)
    return None


def _ensure_catalog_item(
    *,
    discipline: str,
    category: str,
    proxy_type: str,
    entity_type: str,
    filename: str,
) -> Dict[str, Any]:
    item_id = f"ifc-imported-{discipline}-{category}"
    try:
        existing = get_registry_item(item_id)
        return existing["item"]
    except Exception:
        pass

    seed = _catalog_seed_for_import(discipline, category)
    return register_catalog_item(
        {
            "item_id": item_id,
            "name": f"{category.title()} IFC Importado",
            "category": category,
            "discipline": discipline,
            "family_type": "ifc_generic",
            "version": "v1",
            "proxy_type": proxy_type,
            "default_parameters": dict(seed.get("default_parameters") or {}) if seed else {},
            "asset_representations": dict(seed.get("asset_representations") or {}) if seed else {},
            "preview_asset": seed.get("preview_asset") if seed else None,
            "tags": [discipline, category, "ifc", "imported", safe_text(entity_type).lower()],
            "source_type": "ifc_imported",
            "source_ref": f"ifc:{filename}",
            "placeholder": bool(seed.get("placeholder", True)) if seed else True,
            "generation_metadata": {
                "pipeline": "ifc_ingestion_foundation",
                "entity_type": entity_type,
                "derived_from_catalog_item": seed.get("item_id") if seed else None,
            },
        }
    )


def _snapshot_catalog(
    item: Dict[str, Any],
    *,
    import_id: str,
    source_path: str,
    entity_type: str,
    mapped_discipline: str,
    mapped_category: str,
) -> Dict[str, Any]:
    payload = build_catalog_snapshot_reference(item)
    generation_metadata = item.get("generation_metadata") if isinstance(item.get("generation_metadata"), dict) else {}
    if generation_metadata:
        payload["generation_metadata"] = dict(generation_metadata)
    payload["source_type"] = "ifc_imported"
    payload["source_ref"] = source_path
    payload["ifc"] = {
        "import_id": import_id,
        "entity_type": entity_type,
        "mapped_discipline": mapped_discipline,
        "mapped_category": mapped_category,
    }
    return payload


def _interior_payload(import_id: str, filename: str, elements: Iterable[Dict[str, Any]]) -> Dict[str, Any] | None:
    furniture = []
    min_x = min_y = 0.0
    max_x = max_y = 0.0
    for element in elements:
        dimensions = element["dimensions"]
        position = point3(element["position"])
        min_x = min(min_x, position[0] - safe_number(dimensions.get("length") or dimensions.get("width"), 1.0) * 0.5)
        max_x = max(max_x, position[0] + safe_number(dimensions.get("length") or dimensions.get("width"), 1.0) * 0.5)
        min_y = min(min_y, position[1] - safe_number(dimensions.get("depth"), 0.5) * 0.5)
        max_y = max(max_y, position[1] + safe_number(dimensions.get("depth"), 0.5) * 0.5)
        furniture.append(
            {
                "id": element["element_id"],
                "type": element["category"],
                "position": position,
                "dimensions": [
                    safe_number(dimensions.get("length") or dimensions.get("width"), 1.0),
                    safe_number(dimensions.get("depth"), 0.5),
                    safe_number(dimensions.get("height"), 1.0),
                ],
                "material": "ifc_proxy",
                "catalog": element["catalog"],
                "ifc": element["ifc"],
            }
        )
    if not furniture:
        return None
    zone_width = max(4.0, round(max_x - min_x + 1.0, 3))
    zone_depth = max(4.0, round(max_y - min_y + 1.0, 3))
    return {
        "id": f"IFC_INT_{import_id[-8:].upper()}",
        "space_id": f"IFC_{import_id[-4:].upper()}",
        "layout_type": "ifc_import_layout",
        "furniture": furniture,
        "zones": [
            {
                "id": f"IFC_INT_ZONE_{import_id[-6:].upper()}",
                "name": filename,
                "origin": [round(min_x - 0.5, 3), round(min_y - 0.5, 3), 0.0],
                "width_m": zone_width,
                "depth_m": zone_depth,
                "ifc": {
                    "entity_type": "IFCGROUP",
                    "import_id": import_id,
                    "name": filename,
                    "mapped_discipline": "interior",
                    "mapped_category": "zone",
                },
            }
        ],
        "recommendations": [f"Layout SAFE MODE importado de {filename}."],
    }


def _structural_payload(import_id: str, elements: Iterable[Dict[str, Any]]) -> Dict[str, Any] | None:
    columns = []
    beams = []
    foundations = []
    for element in elements:
        dimensions = element["dimensions"]
        position = point3(element["position"])
        common = {
            "id": element["element_id"],
            "catalog": element["catalog"],
            "ifc": element["ifc"],
        }
        if element["category"] == "column":
            columns.append(
                {
                    **common,
                    "position": position,
                    "width_m": safe_number(dimensions.get("width"), 0.3),
                    "depth_m": safe_number(dimensions.get("depth"), 0.3),
                    "height_m": safe_number(dimensions.get("height"), 3.0),
                }
            )
        elif element["category"] == "beam":
            length = safe_number(dimensions.get("length"), 4.0)
            beams.append(
                {
                    **common,
                    "start": [round(position[0] - length * 0.5, 3), position[1], position[2]],
                    "end": [round(position[0] + length * 0.5, 3), position[1], position[2]],
                    "width_m": safe_number(dimensions.get("width"), 0.25),
                    "height_m": safe_number(dimensions.get("height"), 0.45),
                }
            )
        else:
            foundations.append(
                {
                    **common,
                    "position": position,
                    "width_m": safe_number(dimensions.get("length") or dimensions.get("width"), 4.0),
                    "depth_m": safe_number(dimensions.get("width"), 4.0),
                    "height_m": safe_number(dimensions.get("height"), 0.12),
                    "kind": "ifc_slab_proxy",
                }
            )

    if not columns and not beams and not foundations:
        return None
    return {
        "id": f"IFC_STR_{import_id[-8:].upper()}",
        "floor": "L1",
        "columns": columns,
        "beams": beams,
        "foundations": foundations,
        "tributary_area_m2": max(48.0, len(columns) * 16.0),
        "live_load_kn_m2": 2.0,
        "affected_element_ids": [safe_text(item["element_id"]) for item in elements if safe_text(item["element_id"])],
    }


def _electrical_payloads(import_id: str, elements: Iterable[Dict[str, Any]]) -> Tuple[Dict[str, Any] | None, List[Dict[str, Any]]]:
    points = []
    for element in elements:
        position = point3(element["position"])
        point_type = "light" if element["category"] == "light" else "outlet"
        points.append(
            {
                "id": element["element_id"],
                "point_type": point_type,
                "position": [
                    position[0],
                    position[1],
                    round(position[2] or (2.7 if point_type == "light" else 0.3), 3),
                ],
                "power_w": 36.0 if point_type == "light" else 100.0,
                "voltage_v": 127.0,
                "circuit_id": f"IFC_CIR_{import_id[-6:].upper()}",
                "catalog": element["catalog"],
                "ifc": element["ifc"],
                "load_name": element["label"],
            }
        )

    if not points:
        return None, []
    circuit = {
        "id": f"IFC_CIR_{import_id[-6:].upper()}",
        "floor": "L1",
        "path_start": [0.0, 0.0, 2.6],
        "path_end": [max(3.0, len(points) * 1.5), 0.0, 2.6],
        "point_ids": [safe_text(point["id"]) for point in points],
        "panel_id": "PANEL_IFC",
        "notes": "Circuito SAFE MODE gerado a partir de importacao IFC.",
        "ifc": {
            "entity_type": "IFCGROUP",
            "import_id": import_id,
            "name": "Electrical IFC grouping",
            "mapped_discipline": "electrical",
            "mapped_category": "circuit",
        },
    }
    return circuit, points


def _hydraulic_payload(import_id: str, elements: Iterable[Dict[str, Any]]) -> Dict[str, Any] | None:
    segments = []
    fixtures = []
    for element in elements:
        dimensions = element["dimensions"]
        position = point3(element["position"])
        if element["category"] == "pipe":
            length = safe_number(dimensions.get("length"), 2.4)
            diameter = max(20.0, safe_number(dimensions.get("width"), 0.032) * 1000.0)
            segments.append(
                {
                    "id": element["element_id"],
                    "start": [round(position[0] - length * 0.5, 3), position[1], position[2]],
                    "end": [round(position[0] + length * 0.5, 3), position[1], position[2]],
                    "diameter_mm": diameter,
                    "flow_lpm": 12.0,
                    "catalog": element["catalog"],
                    "ifc": element["ifc"],
                }
            )
        else:
            fixtures.append(
                {
                    "id": element["element_id"],
                    "fixture_type": "sanitary",
                    "position": position,
                    "flow_lpm": 6.0,
                    "catalog": element["catalog"],
                    "ifc": element["ifc"],
                }
            )

    if not segments and not fixtures:
        return None

    if fixtures and not segments:
        first = point3(fixtures[0].get("position"))
        last = point3(fixtures[-1].get("position"))
        segments.append(
            {
                "id": f"IFC_PIPE_{import_id[-6:].upper()}",
                "start": [round(first[0] - 0.6, 3), first[1], first[2]],
                "end": [round(last[0] + 0.6, 3), last[1], last[2]],
                "diameter_mm": 32.0,
                "flow_lpm": round(max(6.0, len(fixtures) * 6.0), 3),
                "ifc": {
                    "entity_type": "IFCGROUP",
                    "import_id": import_id,
                    "name": "Hydraulic IFC grouping",
                    "mapped_discipline": "hydraulic",
                    "mapped_category": "pipe",
                },
            }
        )

    return {
        "id": f"IFC_HYD_{import_id[-8:].upper()}",
        "floor": "L1",
        "network_type": "cold_water",
        "segments": segments,
        "reservoirs": [],
        "pumps": [],
        "fixtures": fixtures,
    }


def _persist_manifest(path: Path, manifest: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def _load_json_payload(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default
    return payload if payload is not None else default


def _resolve_revision_id(project_id: str, revision_id: str | None) -> str:
    if revision_id:
        return revision_id
    latest = get_latest_revision(project_id)
    if not latest:
        raise ValueError(f"No revisions found for project {project_id}")
    return latest.revision_id


def _dominant_discipline(discipline_counts: Mapping[str, Any]) -> str | None:
    normalized = {
        safe_text(key).lower(): int(safe_number(value, 0))
        for key, value in discipline_counts.items()
        if safe_text(key)
    }
    if not normalized:
        return None
    return sorted(normalized.items(), key=lambda item: (-item[1], item[0]))[0][0]


def _normalize_linked_model_summary(summary: Mapping[str, Any]) -> Dict[str, Any]:
    discipline_counts = summary.get("discipline_counts") if isinstance(summary.get("discipline_counts"), Mapping) else {}
    dominant = safe_text(summary.get("dominant_discipline")) or _dominant_discipline(discipline_counts)
    return IFCLinkedModelSummary(
        project_id=safe_text(summary.get("project_id")),
        revision_id=safe_text(summary.get("revision_id")),
        import_id=safe_text(summary.get("import_id")),
        filename=safe_text(summary.get("filename"), "import.ifc"),
        model_name=safe_text(summary.get("model_name")) or None,
        discipline_hint=safe_text(summary.get("discipline_hint")) or None,
        dominant_discipline=dominant or None,
        preserve_discipline_separation=bool(summary.get("preserve_discipline_separation", True)),
        coordinate_system=safe_text(summary.get("coordinate_system"), "shared_project_base"),
        entity_counts={str(key): int(safe_number(value, 0)) for key, value in dict(summary.get("entity_counts") or {}).items()},
        discipline_counts={str(key): int(safe_number(value, 0)) for key, value in dict(discipline_counts).items()},
        imported_at=safe_text(summary.get("imported_at"), utc_now_iso()),
        ifc_path=safe_text(summary.get("ifc_path")),
        manifest_path=safe_text(summary.get("manifest_path")),
    ).model_dump()


def _linked_model_from_manifest(
    manifest: Mapping[str, Any],
    *,
    project_id: str,
    revision_id: str,
    model_name: str | None = None,
    discipline_hint: str | None = None,
    coordinate_system: str = "shared_project_base",
) -> Dict[str, Any]:
    normalized_manifest = dict(manifest or {})
    return _normalize_linked_model_summary(
        {
            "project_id": project_id,
            "revision_id": revision_id,
            "import_id": normalized_manifest.get("import_id"),
            "filename": normalized_manifest.get("filename"),
            "model_name": model_name or normalized_manifest.get("import_name") or normalized_manifest.get("filename"),
            "discipline_hint": discipline_hint,
            "dominant_discipline": _dominant_discipline(normalized_manifest.get("discipline_counts") or {}),
            "preserve_discipline_separation": True,
            "coordinate_system": coordinate_system,
            "entity_counts": normalized_manifest.get("entity_counts") or {},
            "discipline_counts": normalized_manifest.get("discipline_counts") or {},
            "imported_at": normalized_manifest.get("imported_at") or utc_now_iso(),
            "ifc_path": normalized_manifest.get("ifc_path"),
            "manifest_path": normalized_manifest.get("manifest_path"),
        }
    )


def load_federation_linked_models(project_id: str, revision_id: str | None = None) -> List[Dict[str, Any]]:
    resolved_revision_id = _resolve_revision_id(project_id, revision_id)
    linked_models_path = _linked_models_path(project_id, resolved_revision_id)
    payload = _load_json_payload(linked_models_path, {"linked_models": []})
    items = payload.get("linked_models") if isinstance(payload, Mapping) else []
    if isinstance(items, list) and items:
        return [_normalize_linked_model_summary(item) for item in items if isinstance(item, Mapping)]

    # Fallback discovery from individual import manifests keeps prior data readable.
    discovered: List[Dict[str, Any]] = []
    for manifest_path in sorted(_import_root(project_id, resolved_revision_id).glob("*.json")):
        manifest_payload = _load_json_payload(manifest_path, {})
        if not isinstance(manifest_payload, Mapping) or not manifest_payload.get("import_id"):
            continue
        discovered.append(
            _linked_model_from_manifest(
                manifest_payload,
                project_id=project_id,
                revision_id=resolved_revision_id,
            )
        )
    return discovered


def save_federation_linked_models(project_id: str, revision_id: str, linked_models: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    normalized = [_normalize_linked_model_summary(item) for item in linked_models if isinstance(item, Mapping)]
    _persist_manifest(
        _linked_models_path(project_id, revision_id),
        {
            "project_id": project_id,
            "revision_id": revision_id,
            "updated_at": utc_now_iso(),
            "linked_models": normalized,
        },
    )
    return normalized


def import_ifc_federation(
    project_id: str,
    revision_id: str,
    imports: Iterable[IFCFederationImportItem | Mapping[str, Any]],
) -> Dict[str, Any]:
    existing_models = load_federation_linked_models(project_id, revision_id)
    linked_models = list(existing_models)
    imported_results: List[Dict[str, Any]] = []

    for raw_import in imports:
        item = raw_import if isinstance(raw_import, IFCFederationImportItem) else IFCFederationImportItem(**dict(raw_import))
        result = import_ifc_revision(
            project_id,
            revision_id,
            IFCImportRequest(
                filename=item.filename,
                ifc_content=item.ifc_content,
                source_path=item.source_path,
                import_name=item.import_name,
                merge_mode=item.merge_mode,
            ),
        )
        manifest = result.get("manifest") if isinstance(result.get("manifest"), Mapping) else {}
        linked_model = _linked_model_from_manifest(
            manifest,
            project_id=project_id,
            revision_id=revision_id,
            model_name=item.model_name or item.import_name or safe_text(manifest.get("filename")),
            discipline_hint=item.discipline_hint,
            coordinate_system=item.coordinate_system,
        )
        linked_models = [entry for entry in linked_models if safe_text(entry.get("import_id")) != linked_model["import_id"]]
        linked_models.append(linked_model)
        imported_results.append(
            {
                "import_id": linked_model["import_id"],
                "model_name": linked_model["model_name"],
                "discipline_hint": linked_model["discipline_hint"],
                "dominant_discipline": linked_model["dominant_discipline"],
                "manifest": manifest,
                "status": result.get("status", "imported"),
            }
        )

    linked_models.sort(key=lambda item: (safe_text(item.get("dominant_discipline")), safe_text(item.get("filename")), safe_text(item.get("import_id"))))
    normalized = save_federation_linked_models(project_id, revision_id, linked_models)
    return {
        "ok": True,
        "project_id": project_id,
        "revision_id": revision_id,
        "count": len(imported_results),
        "linked_models": normalized,
        "imports": imported_results,
        "ts": utc_now_iso(),
    }


def _clash_classification(item: Mapping[str, Any]) -> str:
    severity = safe_text(item.get("severity"), "low").lower()
    overlap_ratio = float(safe_number(item.get("overlap_ratio"), 0.0))
    overlap_volume = float(safe_number(item.get("overlap_volume"), 0.0))
    source_type = safe_text(item.get("source_element_type")).lower()
    target_type = safe_text(item.get("target_element_type")).lower()
    linear_types = {"pipe", "conduit", "circuit", "duct"}

    if severity == "high" or overlap_ratio >= 0.3 or overlap_volume >= 0.12:
        return "hard"
    if source_type in linear_types or target_type in linear_types or overlap_ratio >= 0.12 or overlap_volume >= 0.02:
        return "soft"
    return "clearance"


def review_federation_clashes(
    project_id: str,
    revision_id: str | None = None,
    *,
    requested_by: str | None = None,
    rerun_detection: bool = False,
) -> Dict[str, Any]:
    resolved_revision_id = _resolve_revision_id(project_id, revision_id)
    if rerun_detection:
        run_coordination(project_id, resolved_revision_id, requested_by=requested_by or "ifc_federation_clash_review")

    state = load_coordination_state(project_id, resolved_revision_id)
    summary = {"hard": 0, "soft": 0, "clearance": 0, "open": 0, "resolved": 0}
    clashes: List[Dict[str, Any]] = []

    for clash in state.clashes:
        classification = _clash_classification(clash.model_dump())
        clash.metadata = dict(clash.metadata or {})
        clash.metadata["classification"] = classification
        clash.metadata["reviewed_by"] = requested_by or clash.metadata.get("reviewed_by")
        summary[classification] = summary.get(classification, 0) + 1
        summary["resolved" if clash.status == "resolved" else "open"] += 1
        clashes.append(
            IFCClashReviewEntry(
                clash_id=clash.clash_id,
                source_discipline=clash.source_discipline,
                target_discipline=clash.target_discipline,
                source_element_id=clash.source_element_id,
                target_element_id=clash.target_element_id,
                severity=clash.severity,
                status=clash.status,
                classification=classification,
                overlap_volume=clash.overlap_volume,
                overlap_ratio=clash.overlap_ratio,
                message=clash.message,
            ).model_dump()
        )

    save_coordination_state(state)
    report = IFCClashReport(
        project_id=project_id,
        revision_id=resolved_revision_id,
        generated_at=utc_now_iso(),
        compared_pairs=list(state.compared_pairs or []),
        warnings=list(state.warnings or []),
        summary=summary,
        clashes=[IFCClashReviewEntry(**item) for item in clashes],
    ).model_dump()
    _persist_manifest(_clash_report_path(project_id, resolved_revision_id), report)
    return report


def load_federation_clash_report(project_id: str, revision_id: str | None = None) -> Dict[str, Any]:
    resolved_revision_id = _resolve_revision_id(project_id, revision_id)
    path = _clash_report_path(project_id, resolved_revision_id)
    payload = _load_json_payload(path, {})
    if isinstance(payload, Mapping) and payload.get("revision_id") == resolved_revision_id:
        return dict(payload)
    return review_federation_clashes(project_id, resolved_revision_id)


def sync_federation_roundtrip(
    project_id: str,
    revision_id: str | None = None,
    *,
    requested_by: str | None = None,
    target_disciplines: Iterable[str] | None = None,
) -> Dict[str, Any]:
    from apps.core.federation import build_federation_surface
    from apps.core.revision_discipline_contracts import build_project_propagation_summary

    surface = build_federation_surface(project_id, revision_id=revision_id)
    propagation = build_project_propagation_summary(project_id, surface.revision_id)
    central_elements = []
    if hasattr(surface.central_model, "elements"):
        central_elements = list(surface.central_model.elements or [])

    vesta_ids = {
        safe_text(getattr(element, "shared_element_id", None) or getattr(element, "id", None))
        for element in central_elements
        if safe_text(getattr(element, "discipline", "")).lower() == "vesta"
    }
    requested_disciplines = [safe_text(item).lower() for item in (target_disciplines or ["vesta", "structural", "electrical", "hydraulic"]) if safe_text(item)]
    roundtrip_disciplines: Dict[str, Dict[str, Any]] = {}
    reflected_relationships: List[Dict[str, Any]] = []

    for discipline in requested_disciplines:
        discipline_elements = [
            element
            for element in central_elements
            if safe_text(getattr(element, "discipline", "")).lower() == discipline
        ]
        linked_ids = [
            safe_text(getattr(element, "shared_element_id", None) or getattr(element, "id", None))
            for element in discipline_elements
            if safe_text(getattr(element, "shared_element_id", None) or getattr(element, "id", None))
        ]
        reflected_ids = [element_id for element_id in linked_ids if element_id in vesta_ids]
        roundtrip_disciplines[discipline] = {
            "element_count": len(discipline_elements),
            "linked_shared_elements": len(linked_ids),
            "reflected_to_vesta": len(reflected_ids),
            "status": "synced" if reflected_ids or discipline == "vesta" else "pending",
        }
        if discipline != "vesta":
            for element_id in reflected_ids:
                reflected_relationships.append(
                    {
                        "source_module": discipline,
                        "target_module": "vesta",
                        "shared_element_id": element_id,
                        "status": "reflected",
                    }
                )

    roundtrip_status = "synced" if all(
        item.get("status") == "synced"
        for key, item in roundtrip_disciplines.items()
        if key != "vesta"
    ) else "partial"
    return {
        "ok": True,
        "project_id": project_id,
        "revision_id": surface.revision_id,
        "requested_by": requested_by or "ifc_federation_sync",
        "target_disciplines": requested_disciplines,
        "roundtrip_status": roundtrip_status,
        "relationships": propagation.get("relationships", []),
        "reflected_relationships": reflected_relationships,
        "propagation_status": propagation.get("discipline_status", {}),
        "shared_coordinates": propagation.get("shared_coordinates", {}),
        "clash_detection": propagation.get("clash_detection", {}),
        "compliance_by_module": propagation.get("compliance_by_module", {}),
        "roundtrip_disciplines": roundtrip_disciplines,
        "ts": utc_now_iso(),
    }


def _load_ifc_content(request: IFCImportRequest) -> Tuple[str, str]:
    filename = safe_text(request.filename, "import.ifc")
    if request.ifc_content:
        return filename, _normalize_ifc_text(request.ifc_content)
    if request.source_path:
        path = Path(request.source_path).expanduser().resolve()
        if not path.exists():
            raise ValueError(f"IFC source path not found: {path}")
        return path.name, _normalize_ifc_text(path.read_text(encoding="utf-8", errors="ignore"))
    raise ValueError("Either ifc_content or source_path must be provided")


def import_ifc_revision(project_id: str, revision_id: str, request: IFCImportRequest | Mapping[str, Any]) -> Dict[str, Any]:
    req = request if isinstance(request, IFCImportRequest) else IFCImportRequest(**dict(request))
    filename, content = _load_ifc_content(req)
    import_id = f"ifc_{uuid.uuid4().hex[:10]}"
    import_root = _import_root(project_id, revision_id)
    ifc_path = import_root / f"{import_id}.ifc"
    manifest_path = import_root / f"{import_id}.json"
    ifc_path.write_text(content, encoding="utf-8")

    raw_elements = _build_internal_elements(content, import_id, filename)
    if not raw_elements:
        raise ValueError("Imported IFC has no supported entities for SAFE MODE ingestion")

    catalog_cache: Dict[Tuple[str, str], Dict[str, Any]] = {}
    imported_elements: List[Dict[str, Any]] = []
    for element in raw_elements:
        cache_key = (element["discipline"], element["category"])
        if cache_key not in catalog_cache:
            catalog_cache[cache_key] = _ensure_catalog_item(
                discipline=element["discipline"],
                category=element["category"],
                proxy_type=element["proxy_type"],
                entity_type=element["entity_type"],
                filename=filename,
            )
        catalog_item = catalog_cache[cache_key]
        snapshot_catalog = _snapshot_catalog(
            catalog_item,
            import_id=import_id,
            source_path=str(ifc_path).replace("\\", "/"),
            entity_type=element["entity_type"],
            mapped_discipline=element["discipline"],
            mapped_category=element["category"],
        )
        next_element = dict(element)
        next_element["catalog"] = snapshot_catalog
        next_element["catalog_item_id"] = safe_text(snapshot_catalog.get("item_id"))
        next_element["ifc"] = {
            **dict(element["ifc"]),
            "source_path": str(ifc_path).replace("\\", "/"),
        }
        imported_elements.append(next_element)

    by_discipline: Dict[str, List[Dict[str, Any]]] = {
        "interior": [item for item in imported_elements if item["discipline"] == "interior"],
        "structural": [item for item in imported_elements if item["discipline"] == "structural"],
        "electrical": [item for item in imported_elements if item["discipline"] == "electrical"],
        "hydraulic": [item for item in imported_elements if item["discipline"] == "hydraulic"],
    }

    snapshot_ids: Dict[str, str] = {}
    if by_discipline["interior"]:
        layout_payload = _interior_payload(import_id, filename, by_discipline["interior"])
        if layout_payload:
            snapshot_ids["interior"] = safe_text(layout_payload.get("id"))
            upsert_interior_layout(project_id, revision_id, layout_payload)

    if by_discipline["structural"]:
        structural_payload = _structural_payload(import_id, by_discipline["structural"])
        if structural_payload:
            snapshot_ids["structural"] = safe_text(structural_payload.get("id"))
            upsert_structural_analysis(project_id, revision_id, structural_payload)

    electrical_circuit, electrical_points = _electrical_payloads(import_id, by_discipline["electrical"])
    if electrical_circuit:
        snapshot_ids["electrical"] = safe_text(electrical_circuit.get("id"))
        upsert_electrical_circuit(project_id, revision_id, electrical_circuit)
    for point_payload in electrical_points:
        upsert_electrical_point(project_id, revision_id, point_payload)

    hydraulic_payload = _hydraulic_payload(import_id, by_discipline["hydraulic"])
    if hydraulic_payload:
        snapshot_ids["hydraulic"] = safe_text(hydraulic_payload.get("id"))
        upsert_hydraulic_network(project_id, revision_id, hydraulic_payload)

    entity_counts = Counter(item["entity_type"] for item in imported_elements)
    discipline_counts = Counter(item["discipline"] for item in imported_elements)
    manifest = IFCImportManifest(
        import_id=import_id,
        project_id=project_id,
        revision_id=revision_id,
        filename=filename,
        import_name=req.import_name,
        ifc_path=str(ifc_path).replace("\\", "/"),
        manifest_path=str(manifest_path).replace("\\", "/"),
        imported_at=utc_now_iso(),
        entity_counts=dict(entity_counts),
        discipline_counts=dict(discipline_counts),
        source_types=["ifc_imported"],
        catalog_item_ids=sorted({item["catalog_item_id"] for item in imported_elements if item.get("catalog_item_id")}),
        snapshot_ids=snapshot_ids,
        imported_elements=[
            IFCImportedElement(
                element_id=item["element_id"],
                entity_type=item["entity_type"],
                discipline=item["discipline"],
                category=item["category"],
                label=item["label"],
                position=list(point3(item["position"])),
                dimensions={key: safe_number(value, 0.0) for key, value in item["dimensions"].items()},
                catalog_item_id=item.get("catalog_item_id"),
            )
            for item in imported_elements
        ],
    )
    _persist_manifest(manifest_path, manifest.model_dump())

    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "import_id": import_id,
        "manifest": manifest.model_dump(),
        "entity_count": len(imported_elements),
        "entity_counts": dict(entity_counts),
        "discipline_counts": dict(discipline_counts),
        "snapshot_ids": snapshot_ids,
        "catalog_item_ids": manifest.catalog_item_ids,
        "status": "imported",
        "round_trip_ready": True,
        "safe_mode": True,
    }

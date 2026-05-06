from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from apps.core.compliance_registry import build_compliance_summary
from apps.core.federation import build_federation_surface
from apps.core.project_model import utc_now_iso
from apps.core.revision_discipline_storage import load_discipline_store, save_discipline_store
from apps.core.revisions import get_revision_dir
from apps.engines.electrical import (
    get_electrical_materials,
    get_electrical_snapshot,
    run_electrical_dimensioning,
    upsert_electrical_circuit,
    upsert_electrical_conduit,
    upsert_electrical_point,
)
from apps.engines.hydraulic import get_hydraulic_snapshot, upsert_hydraulic_network
from apps.engines.interior import delete_interior_layout, get_interior_snapshot, upsert_interior_layout
from apps.engines.structural import get_structural_snapshot, upsert_structural_analysis
from apps.engines.common import distance3, make_id, point3, safe_number, safe_text, upsert_item
from apps.vesta.sheet_engine import build_sheet_package


router = APIRouter(tags=["revision-disciplines"])


def _runtime_aurion_data_dir() -> Path:
    return Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))


def _runtime_vesta_state_dir() -> Path:
    return _runtime_aurion_data_dir() / "vesta"


class ElectricalCircuitRequest(BaseModel):
    id: Optional[str] = None
    floor: Optional[str] = None
    panel_id: Optional[str] = None
    voltage_v: float = 127.0
    power_factor: float = 0.92
    demand_factor: float = 0.85
    point_ids: List[str] = Field(default_factory=list)
    path_start: List[float] = Field(default_factory=list)
    path_end: List[float] = Field(default_factory=list)
    architecture_element_id: Optional[str] = None
    notes: Optional[str] = None


class ElectricalPointRequest(BaseModel):
    id: Optional[str] = None
    floor: Optional[str] = None
    point_type: str = "outlet"
    position: List[float] = Field(default_factory=list)
    power_w: float = 100.0
    voltage_v: float = 127.0
    circuit_id: Optional[str] = None
    panel_id: Optional[str] = None
    load_name: Optional[str] = None
    architecture_element_id: Optional[str] = None


class ElectricalConduitRequest(BaseModel):
    id: Optional[str] = None
    floor: Optional[str] = None
    start: List[float] = Field(default_factory=list)
    end: List[float] = Field(default_factory=list)
    diameter_mm: float = 25.0
    circuit_id: Optional[str] = None
    route_type: str = "embedded"
    architecture_element_id: Optional[str] = None


class ElectricalDimensioningRequest(BaseModel):
    circuits: List[Dict[str, Any]] = Field(default_factory=list)


class HydraulicNetworkRequest(BaseModel):
    id: Optional[str] = None
    floor: Optional[str] = None
    network_type: str = "cold_water"
    segments: List[Dict[str, Any]] = Field(default_factory=list)
    reservoirs: List[Dict[str, Any]] = Field(default_factory=list)
    pumps: List[Dict[str, Any]] = Field(default_factory=list)
    fixtures: List[Dict[str, Any]] = Field(default_factory=list)


class StructuralAnalysisRequest(BaseModel):
    id: Optional[str] = None
    floor: Optional[str] = None
    columns: List[Dict[str, Any]] = Field(default_factory=list)
    beams: List[Dict[str, Any]] = Field(default_factory=list)
    foundations: List[Dict[str, Any]] = Field(default_factory=list)
    live_load_kn_m2: float = 2.0
    tributary_area_m2: float = 48.0
    affected_element_ids: List[str] = Field(default_factory=list)


class InteriorLayoutRequest(BaseModel):
    id: Optional[str] = None
    space_id: str = "INT_SPACE"
    layout_type: str = "furniture_layout"
    furniture: List[Dict[str, Any]] = Field(default_factory=list)
    zones: List[Dict[str, Any]] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class RevisionScopeRequest(BaseModel):
    project_id: str
    revision_id: str


class StructuralProjectFromReferenceRequest(RevisionScopeRequest):
    level_id: str = "L1"
    grid_spacing_m: float = 4.0
    structural_system: str = "cast_in_place_concrete"


class StructuralGridCreateRequest(RevisionScopeRequest):
    level_id: str = "L1"
    boundary: List[List[float]] = Field(default_factory=list)
    spacing_x_m: float = 4.0
    spacing_y_m: float = 4.0


class StructuralColumnPlaceRequest(RevisionScopeRequest):
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    width_m: float = 0.3
    depth_m: float = 0.3
    height_m: float = 3.0


class StructuralBeamPlaceRequest(RevisionScopeRequest):
    level_id: str = "L1"
    start: List[float] = Field(default_factory=lambda: [0.0, 0.0, 3.0])
    end: List[float] = Field(default_factory=lambda: [4.0, 0.0, 3.0])
    width_m: float = 0.25
    height_m: float = 0.45


class StructuralSlabPlaceRequest(RevisionScopeRequest):
    level_id: str = "L1"
    polygon: List[List[float]] = Field(default_factory=list)
    thickness_m: float = 0.12


class StructuralFoundationPlaceRequest(RevisionScopeRequest):
    level_id: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, -0.6])
    width_m: float = 1.2
    depth_m: float = 1.2
    height_m: float = 0.6
    kind: str = "isolated_footing"


class StructuralCopyLevelsRequest(RevisionScopeRequest):
    source_level_id: str = "L1"
    target_level_ids: List[str] = Field(default_factory=list)
    include_types: List[str] = Field(default_factory=lambda: ["columns", "beams", "slabs", "foundations"])


class StructuralPrecheckRequest(RevisionScopeRequest):
    notes: str = ""


class ElectricalProjectCreateRequest(RevisionScopeRequest):
    level_id: str = "L1"
    reference_mode: str = "architectural_reference"


class ElectricalPanelPlaceRequest(RevisionScopeRequest):
    panel_id: str = "PANEL_MAIN"
    floor: str = "L1"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 1.6])
    voltage_v: float = 127.0
    demand_factor: float = 0.85


class ElectricalAssignRequest(RevisionScopeRequest):
    circuit_id: Optional[str] = None
    panel_id: str = "PANEL_MAIN"
    point_ids: List[str] = Field(default_factory=list)
    floor: str = "L1"


class HydraulicProjectCreateRequest(RevisionScopeRequest):
    level_id: str = "L1"
    reference_mode: str = "architectural_reference"


class HydraulicColumnPlaceRequest(RevisionScopeRequest):
    floor: str = "L1"
    network_type: str = "cold_water"
    start: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    end: List[float] = Field(default_factory=lambda: [0.0, 0.0, 3.0])
    diameter_mm: float = 40.0


class HydraulicPipeRouteRequest(RevisionScopeRequest):
    network_id: Optional[str] = None
    floor: str = "L1"
    network_type: str = "cold_water"
    start: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    end: List[float] = Field(default_factory=lambda: [4.0, 0.0, 0.0])
    diameter_mm: float = 32.0
    slope_pct: float = 0.0
    flow_lpm: float = 6.0


class HydraulicFixturePlaceRequest(RevisionScopeRequest):
    network_id: Optional[str] = None
    floor: str = "L1"
    network_type: str = "cold_water"
    fixture_type: str = "tap"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    flow_lpm: float = 6.0


class HydraulicAssignRequest(RevisionScopeRequest):
    network_id: Optional[str] = None
    floor: str = "L1"
    network_type: str = "cold_water"


class InteriorRoomsFromVestaRequest(RevisionScopeRequest):
    layout_type: str = "room_layout"


class InteriorModulePlaceRequest(RevisionScopeRequest):
    layout_id: Optional[str] = None
    space_id: str = "INT_SPACE"
    module_type: str = "cabinet"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    dimensions: List[float] = Field(default_factory=lambda: [1.2, 0.6, 0.9])
    material: str = "mdf"
    finish_preset: Optional[str] = None
    finish_label: Optional[str] = None
    layout_role: str = "room_module"
    anchor_zone_id: Optional[str] = None


class InteriorModuleReplaceRequest(RevisionScopeRequest):
    layout_id: str
    module_id: str
    replacement_type: str = "cabinet"


class InteriorModuleDuplicateRequest(RevisionScopeRequest):
    layout_id: str
    module_id: str
    dx: float = 1.0
    dy: float = 0.0


class InteriorCabinetryCreateRequest(RevisionScopeRequest):
    layout_id: Optional[str] = None
    space_id: str = "INT_SPACE"
    position: List[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0])
    width_m: float = 1.8
    depth_m: float = 0.6
    height_m: float = 2.2
    module_type: str = "base_overhead_tower"
    material: str = "mdf"
    finish_preset: str = "satin"
    finish_label: str = "Satin"


class InteriorCabinetryUpdateRequest(RevisionScopeRequest):
    layout_id: str
    cabinetry_id: str
    width_m: Optional[float] = None
    depth_m: Optional[float] = None
    height_m: Optional[float] = None
    module_type: Optional[str] = None
    material: Optional[str] = None
    finish_preset: Optional[str] = None
    finish_label: Optional[str] = None


class InteriorCollisionCheckRequest(RevisionScopeRequest):
    layout_id: Optional[str] = None


class DocsGenerateRequest(RevisionScopeRequest):
    requested_outputs: List[str] = Field(default_factory=lambda: ["floor_plan", "section", "elevation", "sheet"])


for _model in (
    ElectricalCircuitRequest,
    ElectricalPointRequest,
    ElectricalConduitRequest,
    ElectricalDimensioningRequest,
    HydraulicNetworkRequest,
    StructuralAnalysisRequest,
    InteriorLayoutRequest,
    RevisionScopeRequest,
    StructuralProjectFromReferenceRequest,
    StructuralGridCreateRequest,
    StructuralColumnPlaceRequest,
    StructuralBeamPlaceRequest,
    StructuralSlabPlaceRequest,
    StructuralFoundationPlaceRequest,
    StructuralCopyLevelsRequest,
    StructuralPrecheckRequest,
    ElectricalProjectCreateRequest,
    ElectricalPanelPlaceRequest,
    ElectricalAssignRequest,
    HydraulicProjectCreateRequest,
    HydraulicColumnPlaceRequest,
    HydraulicPipeRouteRequest,
    HydraulicFixturePlaceRequest,
    HydraulicAssignRequest,
    InteriorRoomsFromVestaRequest,
    InteriorModulePlaceRequest,
    InteriorModuleReplaceRequest,
    InteriorModuleDuplicateRequest,
    InteriorCabinetryCreateRequest,
    InteriorCabinetryUpdateRequest,
    InteriorCollisionCheckRequest,
    DocsGenerateRequest,
):
    _model.model_rebuild()


def _handle(action):
    try:
        return action()
    except ValueError as exc:
        detail = str(exc)
        raise HTTPException(status_code=404 if "not found" in detail.lower() else 400, detail=detail) from exc


def _revision_store_default(project_id: str, revision_id: str, discipline: str) -> Dict[str, Any]:
    defaults = {
        "project_id": project_id,
        "revision_id": revision_id,
        "discipline": discipline,
        "updated_at": "",
    }
    if discipline == "structural":
        defaults.update(
            {
                "analyses": [],
                "summary": {},
                "element_index": [],
                "projects": [],
                "grids": [],
                "columns": [],
                "beams": [],
                "slabs": [],
                "foundations": [],
                "prechecks": [],
            }
        )
    elif discipline == "electrical":
        defaults.update(
            {
                "circuits": [],
                "points": [],
                "conduits": [],
                "dimensioning_runs": [],
                "last_dimensioning": None,
                "materials": {},
                "summary": {},
                "element_index": [],
                "projects": [],
                "panels": [],
            }
        )
    elif discipline == "hydraulic":
        defaults.update(
            {
                "networks": [],
                "summary": {},
                "element_index": [],
                "projects": [],
                "columns": [],
                "last_dimensioning": None,
            }
        )
    elif discipline == "interior":
        defaults.update(
            {
                "layouts": [],
                "summary": {},
                "element_index": [],
                "projects": [],
                "cabinetry": [],
                "collisions": [],
            }
        )
    return defaults


def _load_revision_store(project_id: str, revision_id: str, discipline: str) -> Dict[str, Any]:
    return load_discipline_store(project_id, revision_id, discipline, _revision_store_default(project_id, revision_id, discipline))


def _save_revision_store(project_id: str, revision_id: str, discipline: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    return save_discipline_store(project_id, revision_id, discipline, payload)


def _vesta_items(filename: str) -> List[Dict[str, Any]]:
    path = _runtime_vesta_state_dir() / filename
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    if isinstance(payload, dict) and isinstance(payload.get("items"), list):
        return [item for item in payload.get("items", []) if isinstance(item, dict)]
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    return []


def _infer_reference_boundary() -> List[List[float]]:
    points: List[List[float]] = []
    for wall in _vesta_items("walls.json"):
        points.append([float(wall.get("x1", 0.0)), float(wall.get("y1", 0.0))])
        points.append([float(wall.get("x2", 0.0)), float(wall.get("y2", 0.0))])
    for line in [*_vesta_items("reference_lines.json"), *_vesta_items("guides.json")]:
        start = line.get("start")
        end = line.get("end")
        if isinstance(start, list) and len(start) >= 2:
            points.append([float(start[0]), float(start[1])])
        if isinstance(end, list) and len(end) >= 2:
            points.append([float(end[0]), float(end[1])])
    for mass in _vesta_items("masses.json"):
        for point in mass.get("profile") or []:
            if isinstance(point, list) and len(point) >= 2:
                points.append([float(point[0]), float(point[1])])
    if not points:
        return [[0.0, 0.0], [12.0, 0.0], [12.0, 8.0], [0.0, 8.0]]
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    if abs(max_x - min_x) < 0.1:
        max_x = min_x + 12.0
    if abs(max_y - min_y) < 0.1:
        max_y = min_y + 8.0
    return [
        [round(min_x, 6), round(min_y, 6)],
        [round(max_x, 6), round(min_y, 6)],
        [round(max_x, 6), round(max_y, 6)],
        [round(min_x, 6), round(max_y, 6)],
    ]


def _polygon_area(points: List[List[float]]) -> float:
    if len(points) < 3:
        return 0.0
    area = 0.0
    ring = points + [points[0]]
    for index in range(len(points)):
        area += float(ring[index][0]) * float(ring[index + 1][1]) - float(ring[index + 1][0]) * float(ring[index][1])
    return round(abs(area) * 0.5, 6)


def _structural_grid_payload(boundary: List[List[float]], level_id: str, spacing_x_m: float, spacing_y_m: float) -> List[Dict[str, Any]]:
    min_x = min(point[0] for point in boundary)
    max_x = max(point[0] for point in boundary)
    min_y = min(point[1] for point in boundary)
    max_y = max(point[1] for point in boundary)
    spacing_x = max(1.0, float(spacing_x_m))
    spacing_y = max(1.0, float(spacing_y_m))
    items: List[Dict[str, Any]] = []
    x = min_x
    index = 0
    while x <= max_x + 1e-6:
        items.append(
            {
                "id": f"STR_GRID_X_{index + 1:02d}",
                "axis": "X",
                "level_id": level_id,
                "x1": round(x, 6),
                "y1": round(min_y, 6),
                "x2": round(x, 6),
                "y2": round(max_y, 6),
                "label": f"X{index + 1}",
            }
        )
        index += 1
        x += spacing_x
    y = min_y
    index = 0
    while y <= max_y + 1e-6:
        items.append(
            {
                "id": f"STR_GRID_Y_{index + 1:02d}",
                "axis": "Y",
                "level_id": level_id,
                "x1": round(min_x, 6),
                "y1": round(y, 6),
                "x2": round(max_x, 6),
                "y2": round(y, 6),
                "label": f"Y{index + 1}",
            }
        )
        index += 1
        y += spacing_y
    return items


def _layout_zone_payload(layout_id: str, room: Dict[str, Any], index: int) -> Dict[str, Any]:
    polygon = room.get("polygon") if isinstance(room.get("polygon"), list) else []
    xs = [float(point[0]) for point in polygon if isinstance(point, list) and len(point) >= 2] or [index * 6.0, index * 6.0 + 4.0]
    ys = [float(point[1]) for point in polygon if isinstance(point, list) and len(point) >= 2] or [0.0, 3.0]
    origin = [min(xs), min(ys), 0.0]
    return {
        "id": f"{layout_id}_ZONE_{index + 1:02d}",
        "name": safe_text(room.get("name"), f"ROOM_{index + 1:02d}"),
        "origin": origin,
        "width_m": round(max(xs) - min(xs), 6),
        "depth_m": round(max(ys) - min(ys), 6),
    }


def _collision_pairs(layouts: List[Dict[str, Any]], layout_id: Optional[str] = None) -> List[Dict[str, Any]]:
    pairs: List[Dict[str, Any]] = []
    for layout in layouts:
        if layout_id and safe_text(layout.get("id")) != safe_text(layout_id):
            continue
        furniture = [item for item in layout.get("furniture", []) if isinstance(item, dict)]
        for index, left in enumerate(furniture):
            left_pos = point3(left.get("position"), (0.0, 0.0, 0.0))
            left_dim = left.get("dimensions") if isinstance(left.get("dimensions"), list) else [1.0, 0.6, 0.9]
            for right in furniture[index + 1:]:
                right_pos = point3(right.get("position"), (0.0, 0.0, 0.0))
                right_dim = right.get("dimensions") if isinstance(right.get("dimensions"), list) else [1.0, 0.6, 0.9]
                overlap_x = abs(float(left_pos[0]) - float(right_pos[0])) < ((float(left_dim[0]) + float(right_dim[0])) * 0.5)
                overlap_y = abs(float(left_pos[1]) - float(right_pos[1])) < ((float(left_dim[1]) + float(right_dim[1])) * 0.5)
                if overlap_x and overlap_y:
                    pairs.append(
                        {
                            "layout_id": layout.get("id"),
                            "left_id": left.get("id"),
                            "right_id": right.get("id"),
                            "message": "Modulos interiores com sobreposicao em planta.",
                        }
                    )
    return pairs


def _discipline_views_payload(project_id: str, revision_id: str) -> Dict[str, Any]:
    structural = get_structural_snapshot(project_id, revision_id)
    electrical = get_electrical_snapshot(project_id, revision_id)
    hydraulic = get_hydraulic_snapshot(project_id, revision_id)
    interior = get_interior_snapshot(project_id, revision_id)
    return {
        "structural": {
            "grids": len(structural.get("grids", [])),
            "columns": len(structural.get("columns", [])),
            "beams": len(structural.get("beams", [])),
            "slabs": len(structural.get("slabs", [])),
            "foundations": len(structural.get("foundations", [])),
        },
        "electrical": {
            "panels": len(electrical.get("panels", [])),
            "circuits": len(electrical.get("circuits", [])),
            "points": len(electrical.get("points", [])),
            "conduits": len(electrical.get("conduits", [])),
        },
        "hydraulic": {
            "columns": len(hydraulic.get("columns", [])),
            "networks": len(hydraulic.get("networks", [])),
        },
        "interior": {
            "layouts": len(interior.get("layouts", [])),
            "cabinetry": len(interior.get("cabinetry", [])),
        },
    }


def _sync_structural_snapshot(project_id: str, revision_id: str, store: Dict[str, Any], floor: str = "L1") -> Dict[str, Any]:
    _save_revision_store(project_id, revision_id, "structural", store)
    tributary_area = sum(_polygon_area(item.get("polygon") or []) for item in store.get("slabs", []) if isinstance(item, dict)) or 48.0
    return upsert_structural_analysis(
        project_id,
        revision_id,
        {
            "id": make_id("STR"),
            "floor": floor,
            "columns": store.get("columns", []),
            "beams": store.get("beams", []),
            "foundations": store.get("foundations", []),
            "live_load_kn_m2": 2.0,
            "tributary_area_m2": tributary_area,
        },
    )


def _distance2d(left: List[float], right: List[float]) -> float:
    return ((float(left[0]) - float(right[0])) ** 2 + (float(left[1]) - float(right[1])) ** 2) ** 0.5


def _beam_supported_by_columns(beam: Dict[str, Any], columns: List[Dict[str, Any]], tolerance_m: float = 0.75) -> bool:
    start = point3(beam.get("start"))
    end = point3(beam.get("end"))
    start_supported = any(_distance2d(start, point3(item.get("position"))) <= tolerance_m for item in columns)
    end_supported = any(_distance2d(end, point3(item.get("position"))) <= tolerance_m for item in columns)
    return start_supported and end_supported


def _column_supported_by_foundations(column: Dict[str, Any], foundations: List[Dict[str, Any]], tolerance_m: float = 0.75) -> bool:
    position = point3(column.get("position"))
    for foundation in foundations:
        foundation_position = point3(foundation.get("position"))
        width = max(safe_number(foundation.get("width_m"), 1.0) * 0.5, tolerance_m)
        depth = max(safe_number(foundation.get("depth_m"), 1.0) * 0.5, tolerance_m)
        if abs(position[0] - foundation_position[0]) <= width and abs(position[1] - foundation_position[1]) <= depth:
            return True
    return False


def _grid_axis_coordinate(item: Dict[str, Any]) -> Optional[float]:
    axis = safe_text(item.get("axis")).upper()
    if axis == "X":
        return safe_number(item.get("x1"), 0.0)
    if axis == "Y":
        return safe_number(item.get("y1"), 0.0)
    return None


def _grid_irregularity(coords: List[float]) -> int:
    if len(coords) < 3:
        return 0
    ordered = sorted(coords)
    spacings = [round(ordered[index + 1] - ordered[index], 6) for index in range(len(ordered) - 1)]
    if not spacings:
        return 0
    reference = sum(spacings) / len(spacings)
    return sum(1 for spacing in spacings if abs(spacing - reference) > 0.35)


def _grid_spacing_delta(coords: List[float]) -> float:
    if len(coords) < 3:
        return 0.0
    ordered = sorted(coords)
    spacings = [round(ordered[index + 1] - ordered[index], 6) for index in range(len(ordered) - 1)]
    if not spacings:
        return 0.0
    reference = sum(spacings) / len(spacings)
    return max((abs(spacing - reference) for spacing in spacings), default=0.0)


def _structural_grid_coherence_summary(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    grids = [item for item in snapshot.get("grids", []) if isinstance(item, dict)]
    columns = [item for item in snapshot.get("columns", []) if isinstance(item, dict)]
    beams = [item for item in snapshot.get("beams", []) if isinstance(item, dict)]
    x_grids = [item for item in grids if safe_text(item.get("axis")).upper() == "X"]
    y_grids = [item for item in grids if safe_text(item.get("axis")).upper() == "Y"]
    x_coords = [value for value in (_grid_axis_coordinate(item) for item in x_grids) if value is not None]
    y_coords = [value for value in (_grid_axis_coordinate(item) for item in y_grids) if value is not None]

    aligned_columns = 0
    for column in columns:
        position = point3(column.get("position"))
        x_ok = bool(x_coords) and min(abs(position[0] - value) for value in x_coords) <= 0.35
        y_ok = bool(y_coords) and min(abs(position[1] - value) for value in y_coords) <= 0.35
        if x_ok and y_ok:
            aligned_columns += 1

    aligned_beam_endpoints = 0
    beam_endpoint_count = 0
    for beam in beams:
        for endpoint in (point3(beam.get("start")), point3(beam.get("end"))):
            beam_endpoint_count += 1
            x_ok = bool(x_coords) and min(abs(endpoint[0] - value) for value in x_coords) <= 0.35
            y_ok = bool(y_coords) and min(abs(endpoint[1] - value) for value in y_coords) <= 0.35
            if x_ok or y_ok:
                aligned_beam_endpoints += 1

    irregular_count = _grid_irregularity(x_coords) + _grid_irregularity(y_coords)
    max_spacing_delta_m = max(_grid_spacing_delta(x_coords), _grid_spacing_delta(y_coords))
    if not grids:
        status = "missing"
        message = "Nao ha grids persistidos para orientar pilares e vigas."
    elif irregular_count > 1:
        status = "guarded"
        message = "Grid estrutural presente, mas com espacamentos irregulares pedindo revisao."
    else:
        status = "stable"
        message = "Grid estrutural coerente para apoiar pilares, vigas e leitura espacial."

    return {
        "status": status,
        "message": message,
        "grid_count": len(grids),
        "axis_counts": {"x": len(x_grids), "y": len(y_grids)},
        "irregular_spacing_count": irregular_count,
        "max_spacing_delta_m": round(max_spacing_delta_m, 6),
        "aligned_column_count": aligned_columns,
        "column_count": len(columns),
        "aligned_beam_endpoint_count": aligned_beam_endpoints,
        "beam_endpoint_count": beam_endpoint_count,
    }


def _structural_connection_feedback(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    columns = [item for item in snapshot.get("columns", []) if isinstance(item, dict)]
    beams = [item for item in snapshot.get("beams", []) if isinstance(item, dict)]
    foundations = [item for item in snapshot.get("foundations", []) if isinstance(item, dict)]
    supported_beam_ids = [safe_text(item.get("id")) for item in beams if _beam_supported_by_columns(item, columns)]
    unsupported_beam_ids = [safe_text(item.get("id")) for item in beams if safe_text(item.get("id")) and safe_text(item.get("id")) not in supported_beam_ids]
    supported_column_ids = [safe_text(item.get("id")) for item in columns if _column_supported_by_foundations(item, foundations)]
    unsupported_column_ids = [safe_text(item.get("id")) for item in columns if safe_text(item.get("id")) and safe_text(item.get("id")) not in supported_column_ids]

    if beams and not unsupported_beam_ids and columns and not unsupported_column_ids:
        status = "stable"
        message = "Vigas apoiadas em pilares e pilares conectados a fundacoes."
    elif beams or columns:
        status = "guarded"
        message = "Ha elementos estruturais sem continuidade completa no snapshot."
    else:
        status = "pending"
        message = "Lance pilares, vigas e fundacoes para obter feedback de continuidade."

    return {
        "status": status,
        "message": message,
        "supported_beam_count": len(supported_beam_ids),
        "beam_count": len(beams),
        "unsupported_beam_ids": unsupported_beam_ids[:6],
        "supported_column_count": len(supported_column_ids),
        "column_count": len(columns),
        "unsupported_column_ids": unsupported_column_ids[:6],
        "foundation_count": len(foundations),
    }


def _electrical_connection_feedback(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    circuits = [item for item in snapshot.get("circuits", []) if isinstance(item, dict)]
    points = [item for item in snapshot.get("points", []) if isinstance(item, dict)]
    conduits = [item for item in snapshot.get("conduits", []) if isinstance(item, dict)]
    dimensioning_runs = [item for item in snapshot.get("dimensioning_runs", []) if isinstance(item, dict)]

    assigned_points = [item for item in points if safe_text(item.get("circuit_id"))]
    unassigned_point_ids = [safe_text(item.get("id")) for item in points if safe_text(item.get("id")) and not safe_text(item.get("circuit_id"))]
    conduit_by_circuit: Dict[str, int] = {}
    for conduit in conduits:
        circuit_id = safe_text(conduit.get("circuit_id"))
        conduit_by_circuit[circuit_id] = conduit_by_circuit.get(circuit_id, 0) + 1

    panel_loads = []
    for panel in snapshot.get("materials", {}).get("panel_material_list", []):
        if not isinstance(panel, dict):
            continue
        panel_loads.append(
            {
                "panel_id": safe_text(panel.get("panel_id"), "PANEL_MAIN"),
                "installed_power_w": round(safe_number(panel.get("installed_power_w"), 0.0), 3),
                "point_count": int(safe_number(panel.get("point_count"), 0.0)),
                "circuit_count": int(safe_number(panel.get("circuit_count"), 0.0)),
            }
        )

    routed_circuits = sum(1 for circuit in circuits if conduit_by_circuit.get(safe_text(circuit.get("id")), 0) > 0)
    if circuits and len(assigned_points) == len(points) and routed_circuits == len(circuits):
        status = "stable"
        message = "Pontos, circuitos e condutos estao conectados em cadeia legivel."
    elif circuits or points or conduits:
        status = "guarded"
        message = "Ha elementos eletricos sem associacao completa entre ponto, circuito e rota."
    else:
        status = "pending"
        message = "Crie base eletrica para receber feedback de conexao."

    return {
        "status": status,
        "message": message,
        "circuit_count": len(circuits),
        "point_count": len(points),
        "connected_point_count": len(assigned_points),
        "unassigned_point_ids": unassigned_point_ids[:8],
        "routed_circuit_count": routed_circuits,
        "dimensioned_circuit_count": len(dimensioning_runs),
        "panel_loads": panel_loads[:4],
    }


def _hydraulic_vertical_logic_summary(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    networks = [item for item in snapshot.get("networks", []) if isinstance(item, dict)]
    columns = [item for item in snapshot.get("columns", []) if isinstance(item, dict)]
    vertical_segments = 0
    positive_slope_segments = 0
    connected_fixture_count = 0
    fixture_count = 0
    longest_riser_m = 0.0

    for column in columns:
        longest_riser_m = max(longest_riser_m, distance3(column.get("start"), column.get("end")))

    for network in networks:
        segments = [item for item in network.get("segments", []) if isinstance(item, dict)]
        fixtures = [item for item in network.get("fixtures", []) if isinstance(item, dict)]
        fixture_count += len(fixtures)
        endpoints = []
        for segment in segments:
            start = point3(segment.get("start"))
            end = point3(segment.get("end"))
            endpoints.extend([start, end])
            horizontal_run = _distance2d(start, end)
            vertical_delta = abs(float(end[2]) - float(start[2]))
            if vertical_delta >= 0.5 and horizontal_run <= 0.5:
                vertical_segments += 1
                longest_riser_m = max(longest_riser_m, distance3(start, end))
            if safe_number(segment.get("slope_pct"), 0.0) > 0.0:
                positive_slope_segments += 1
        for fixture in fixtures:
            fixture_position = point3(fixture.get("position"))
            if any(distance3(fixture_position, endpoint) <= 1.0 for endpoint in endpoints):
                connected_fixture_count += 1

    if networks and connected_fixture_count == fixture_count:
        status = "stable"
        message = "Rede com logica vertical e fixtures conectados de forma legivel."
    elif networks:
        status = "guarded"
        message = "A rede existe, mas ainda ha fixtures ou trechos pedindo revisao de continuidade."
    else:
        status = "pending"
        message = "Crie rede ou colunas para obter leitura vertical."

    return {
        "status": status,
        "message": message,
        "network_count": len(networks),
        "column_count": len(columns),
        "vertical_segment_count": vertical_segments,
        "positive_slope_segment_count": positive_slope_segments,
        "fixture_count": fixture_count,
        "connected_fixture_count": connected_fixture_count,
        "longest_riser_m": round(longest_riser_m, 3),
    }


def _electrical_panel_schedule_payload(snapshot: Dict[str, Any]) -> List[Dict[str, Any]]:
    grouped: Dict[str, Dict[str, Any]] = {}
    for panel in snapshot.get("panels", []) if isinstance(snapshot.get("panels"), list) else []:
        panel_id = safe_text(panel.get("panel_id"), "PANEL_MAIN")
        grouped[panel_id] = {
            "panel_id": panel_id,
            "floor": panel.get("floor"),
            "voltage_v": safe_number(panel.get("voltage_v"), 127.0),
            "circuits": [],
            "installed_power_w": 0.0,
        }
    for run in snapshot.get("dimensioning_runs", []) if isinstance(snapshot.get("dimensioning_runs"), list) else []:
        panel_id = safe_text(run.get("panel_id"), "PANEL_MAIN")
        schedule = grouped.setdefault(
            panel_id,
            {"panel_id": panel_id, "floor": "L1", "voltage_v": 127.0, "circuits": [], "installed_power_w": 0.0},
        )
        schedule["circuits"].append(
            {
                "circuit_id": run.get("circuit_id"),
                "breaker_a": run.get("breaker_a"),
                "conductor_section_mm2": run.get("conductor_section_mm2"),
                "installed_power_w": run.get("installed_power_w"),
                "voltage_drop_pct": run.get("voltage_drop_pct"),
            }
        )
        schedule["installed_power_w"] += safe_number(run.get("installed_power_w"), 0.0)
    return list(grouped.values())


def _ensure_hydraulic_network(store: Dict[str, Any], network_id: str, floor: str, network_type: str) -> Dict[str, Any]:
    existing = next((item for item in store.get("networks", []) if safe_text(item.get("id")) == safe_text(network_id)), None)
    if existing:
        return dict(existing)
    return {
        "id": network_id,
        "floor": floor,
        "network_type": network_type,
        "segments": [],
        "reservoirs": [],
        "pumps": [],
        "fixtures": [],
    }


def _material_list_from_hydraulic(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    networks = snapshot.get("networks", []) if isinstance(snapshot.get("networks"), list) else []
    total_pipe_length = 0.0
    segment_count = 0
    fixture_count = 0
    reservoir_count = 0
    pump_count = 0
    for network in networks:
        for segment in network.get("segments", []):
            segment_count += 1
            total_pipe_length += distance3(segment.get("start"), segment.get("end"))
        fixture_count += len(network.get("fixtures", []))
        reservoir_count += len(network.get("reservoirs", []))
        pump_count += len(network.get("pumps", []))
    return {
        "pipe_segments": segment_count,
        "pipe_length_m": round(total_pipe_length, 3),
        "fixtures": fixture_count,
        "reservoirs": reservoir_count,
        "pumps": pump_count,
    }


def _upsert_layout_payload(project_id: str, revision_id: str, layout_payload: Dict[str, Any]) -> Dict[str, Any]:
    return upsert_interior_layout(project_id, revision_id, layout_payload)


def _level_index(level_id: str) -> int:
    digits = "".join(character for character in safe_text(level_id, "L1") if character.isdigit())
    return int(digits) if digits else 1


def _translate_point_z(point: Any, dz: float) -> List[float]:
    normalized = point3(point, (0.0, 0.0, 0.0))
    return [normalized[0], normalized[1], round(normalized[2] + dz, 6)]


def _federation_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    try:
        surface = build_federation_surface(project_id, revision_id=revision_id)
    except Exception:
        return {
            "elements": [],
            "revision_id": revision_id,
            "shared_coordinates": {"status": "pending", "coordinate_mode": "shared_project_base", "origin": [0.0, 0.0, 0.0]},
            "clash_detection": {"total_clashes": 0, "open_clashes": 0},
        }

    elements: List[Dict[str, Any]] = []
    for element in surface.central_model.elements:
        if hasattr(element, "model_dump"):
            elements.append(element.model_dump())
        elif isinstance(element, dict):
            elements.append(dict(element))
    shared_coordinates = (
        surface.shared_coordinates.model_dump()
        if hasattr(surface.shared_coordinates, "model_dump")
        else dict(surface.shared_coordinates or {})
    )
    clash_detection = (
        surface.clash_detection.model_dump()
        if hasattr(surface.clash_detection, "model_dump")
        else dict(surface.clash_detection or {})
    )
    return {
        "elements": elements,
        "revision_id": surface.revision_id,
        "shared_coordinates": shared_coordinates,
        "clash_detection": clash_detection,
    }


def _shared_architecture_elements(project_id: str, revision_id: str, level_id: Optional[str] = None) -> List[Dict[str, Any]]:
    snapshot = _federation_snapshot(project_id, revision_id)
    references: List[Dict[str, Any]] = []
    for item in snapshot["elements"]:
        if safe_text(item.get("discipline")).lower() != "vesta":
            continue
        item_level = safe_text(item.get("level_id") or (item.get("params") or {}).get("level_id"), "L1")
        if level_id and item_level != safe_text(level_id, "L1"):
            continue
        references.append(
            {
                "shared_element_id": safe_text(item.get("shared_element_id") or item.get("id")),
                "source_element_id": safe_text(item.get("source_element_id") or item.get("id")),
                "element_type": safe_text(item.get("element_type"), "generic"),
                "ifc_class": safe_text(item.get("ifc_class"), "IfcBuildingElement"),
                "level_id": item_level,
                "related_element_ids": [safe_text(value) for value in (item.get("related_element_ids") or []) if safe_text(value)],
                "bbox": dict(item.get("bbox") or {}),
            }
        )
    return references


def _discipline_propagation_summary(project_id: str, revision_id: str, discipline: str, level_id: Optional[str] = None) -> Dict[str, Any]:
    snapshot = _federation_snapshot(project_id, revision_id)
    references = _shared_architecture_elements(project_id, revision_id, level_id=level_id)
    reference_counts: Dict[str, int] = {}
    for item in references:
        reference_type = safe_text(item.get("element_type"), "generic")
        reference_counts[reference_type] = reference_counts.get(reference_type, 0) + 1

    hints_by_discipline = {
        "structural": [
            "Revit-like federation: walls, slabs and levels seed structural grids and support hints.",
            "AltoQi-like precheck: openings and circulation remain visible before structural pre-sizing.",
        ],
        "electrical": [
            "AltoQi Lumine-like routing: walls and rooms stay available for point, circuit and panel decisions.",
            "Door and circulation references remain visible for safety and wiring context.",
        ],
        "hydraulic": [
            "AltoQi Hydros-like routing: walls, rooms and openings stay available for fixture and shaft coordination.",
            "Vertical continuity can reuse shared references instead of isolated per-module geometry.",
        ],
        "interior": [
            "Promob-like detailing: rooms and hosted openings remain stable for layout and cabinetry presets.",
        ],
    }
    linked_ids = [safe_text(item.get("shared_element_id")) for item in references if safe_text(item.get("shared_element_id"))]
    return {
        "shared_model_status": "linked" if references else "pending",
        "linked_shared_elements": len(linked_ids),
        "linked_element_ids": linked_ids,
        "reference_counts": reference_counts,
        "shared_coordinates": snapshot.get("shared_coordinates", {}),
        "clash_detection": snapshot.get("clash_detection", {}),
        "automatic_propagation": hints_by_discipline.get(safe_text(discipline).lower(), []),
        "shared_reference_preview": references[:12],
    }


def build_project_propagation_summary(project_id: str, revision_id: str) -> Dict[str, Any]:
    relationships: List[Dict[str, Any]] = []
    discipline_status: Dict[str, Dict[str, Any]] = {}
    for discipline in ("structural", "electrical", "hydraulic", "interior"):
        summary = _discipline_propagation_summary(project_id, revision_id, discipline)
        discipline_status[discipline] = {
            "shared_model_status": summary.get("shared_model_status"),
            "linked_shared_elements": summary.get("linked_shared_elements", 0),
            "reference_counts": summary.get("reference_counts", {}),
            "automatic_propagation": summary.get("automatic_propagation", []),
            "shared_coordinates": summary.get("shared_coordinates", {}),
            "clash_detection": summary.get("clash_detection", {}),
        }
        for linked_element_id in summary.get("linked_element_ids", []):
            relationships.append(
                {
                    "source_module": "vesta",
                    "target_module": discipline,
                    "shared_element_id": linked_element_id,
                    "status": summary.get("shared_model_status", "pending"),
                }
            )

    federation = build_federation_surface(project_id, revision_id=revision_id)
    return {
        "project_id": project_id,
        "revision_id": revision_id,
        "relationship_count": len(relationships),
        "relationships": relationships,
        "discipline_status": discipline_status,
        "shared_coordinates": federation.shared_coordinates.model_dump(),
        "clash_detection": federation.clash_detection.model_dump(),
        "compliance_by_module": {
            key: value.model_dump() if hasattr(value, "model_dump") else dict(value)
            for key, value in dict(federation.compliance_by_module or {}).items()
        },
    }


def _structural_summary_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    store = _load_revision_store(project_id, revision_id, "structural")
    snapshot = get_structural_snapshot(project_id, revision_id)
    compliance = build_compliance_summary("structural")
    propagation = _discipline_propagation_summary(project_id, revision_id, "structural")
    snapshot["projects"] = store.get("projects", [])
    snapshot["grids"] = store.get("grids", [])
    snapshot["columns"] = store.get("columns", [])
    snapshot["beams"] = store.get("beams", [])
    snapshot["slabs"] = store.get("slabs", [])
    snapshot["foundations"] = store.get("foundations", [])
    snapshot["prechecks"] = store.get("prechecks", [])
    grid_coherence = _structural_grid_coherence_summary(snapshot)
    connection_feedback = _structural_connection_feedback(snapshot)
    summary = dict(snapshot.get("summary") or {})
    summary.update(
        {
            "project_count": len(snapshot.get("projects", [])),
            "grid_count": len(snapshot.get("grids", [])),
            "column_count": len(snapshot.get("columns", [])),
            "beam_count": len(snapshot.get("beams", [])),
            "slab_count": len(snapshot.get("slabs", [])),
            "foundation_count": len(snapshot.get("foundations", [])),
            "precheck_count": len(snapshot.get("prechecks", [])),
            "latest_precheck": (snapshot.get("prechecks") or [{}])[-1] if snapshot.get("prechecks") else None,
            "shared_model_status": propagation.get("shared_model_status"),
            "linked_shared_elements": propagation.get("linked_shared_elements", 0),
            "reference_counts": propagation.get("reference_counts", {}),
            "compliance_status": compliance["compliance_status"],
            "abnt_rules_applied": compliance["abnt_rules_applied"],
            "iso_rules_applied": compliance["iso_rules_applied"],
            "grid_coherence": grid_coherence,
            "connection_feedback": connection_feedback,
        }
    )
    latest_precheck = summary.get("latest_precheck") if isinstance(summary.get("latest_precheck"), dict) else {}
    latest_warnings = latest_precheck.get("warnings") if isinstance(latest_precheck.get("warnings"), list) else []
    summary["precheck_status"] = (
        "pass"
        if latest_warnings and all("coerente" in str(item).lower() for item in latest_warnings)
        else "warning"
        if latest_warnings
        else "pending"
    )
    summary["precheck_message"] = (
        str(latest_warnings[0])
        if latest_warnings
        else "Execute o precheck estrutural para validar pilares, vigas, fundacoes e load path."
    )
    snapshot["summary"] = summary
    snapshot["shared_model"] = propagation
    snapshot["compliance"] = compliance
    return snapshot


def _electrical_summary_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    store = _load_revision_store(project_id, revision_id, "electrical")
    snapshot = get_electrical_snapshot(project_id, revision_id)
    compliance = build_compliance_summary("electrical")
    propagation = _discipline_propagation_summary(project_id, revision_id, "electrical")
    snapshot["projects"] = store.get("projects", [])
    snapshot["panels"] = store.get("panels", [])
    snapshot["last_dimensioning"] = store.get("last_dimensioning")
    connection_feedback = _electrical_connection_feedback(snapshot)
    summary = dict(snapshot.get("summary") or {})
    architecture_reference_count = int(summary.get("architecture_reference_count") or 0)
    architecture_available_count = int(summary.get("architecture_available_count") or 0)
    dimensioning_runs = int(summary.get("dimensioning_runs") or 0)
    panel_count = len(snapshot.get("panels", []))
    summary.update(
        {
            "project_count": len(snapshot.get("projects", [])),
            "panel_count": panel_count,
            "panel_schedule_count": len(_electrical_panel_schedule_payload(snapshot)),
            "shared_model_status": propagation.get("shared_model_status"),
            "linked_shared_elements": propagation.get("linked_shared_elements", 0),
            "reference_counts": propagation.get("reference_counts", {}),
            "compliance_status": compliance["compliance_status"],
            "abnt_rules_applied": compliance["abnt_rules_applied"],
            "iso_rules_applied": compliance["iso_rules_applied"],
            "connection_feedback": connection_feedback,
        }
    )
    summary["circuit_consistency_status"] = (
        "pass"
        if panel_count > 0 and dimensioning_runs > 0 and (architecture_available_count == 0 or architecture_reference_count > 0)
        else "warning"
    )
    summary["circuit_consistency_message"] = (
        "Circuitos dimensionados com quadro e referencia arquitetonica coerentes."
        if summary["circuit_consistency_status"] == "pass"
        else "Crie base eletrica, dimensione circuitos e confira referencias arquitetonicas antes da proxima prancha."
    )
    snapshot["summary"] = summary
    snapshot["shared_model"] = propagation
    snapshot["compliance"] = compliance
    return snapshot


def _hydraulic_schemes_payload(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    networks = snapshot.get("networks", []) if isinstance(snapshot.get("networks"), list) else []
    columns = snapshot.get("columns", []) if isinstance(snapshot.get("columns"), list) else []
    vertical_logic = _hydraulic_vertical_logic_summary(snapshot)
    return {
        "vertical_columns": [
            {
                "id": column.get("id"),
                "network_type": column.get("network_type"),
                "floor": column.get("floor"),
                "diameter_mm": column.get("diameter_mm"),
                "height_m": round(distance3(column.get("start"), column.get("end")), 3),
            }
            for column in columns
        ],
        "network_schemes": [
            {
                "network_id": network.get("id"),
                "network_type": network.get("network_type"),
                "segments": len(network.get("segments", [])),
                "fixtures": len(network.get("fixtures", [])),
                "reservoirs": len(network.get("reservoirs", [])),
                "pumps": len(network.get("pumps", [])),
            }
            for network in networks
        ],
        "vertical_logic": vertical_logic,
    }


def _hydraulic_summary_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    store = _load_revision_store(project_id, revision_id, "hydraulic")
    snapshot = get_hydraulic_snapshot(project_id, revision_id)
    compliance = build_compliance_summary("hydraulic")
    propagation = _discipline_propagation_summary(project_id, revision_id, "hydraulic")
    snapshot["projects"] = store.get("projects", [])
    snapshot["columns"] = store.get("columns", [])
    snapshot["last_dimensioning"] = store.get("last_dimensioning")
    snapshot["schemes"] = _hydraulic_schemes_payload({**snapshot, "columns": snapshot.get("columns", [])})
    vertical_logic = _hydraulic_vertical_logic_summary({**snapshot, "columns": snapshot.get("columns", [])})
    summary = dict(snapshot.get("summary") or {})
    summary.update(
        {
            "project_count": len(snapshot.get("projects", [])),
            "column_count": len(snapshot.get("columns", [])),
            "scheme_count": len((snapshot.get("schemes") or {}).get("network_schemes", [])),
            "shared_model_status": propagation.get("shared_model_status"),
            "linked_shared_elements": propagation.get("linked_shared_elements", 0),
            "reference_counts": propagation.get("reference_counts", {}),
            "compliance_status": compliance["compliance_status"],
            "abnt_rules_applied": compliance["abnt_rules_applied"],
            "iso_rules_applied": compliance["iso_rules_applied"],
            "vertical_logic": vertical_logic,
        }
    )
    available_pressure = float(summary.get("available_pressure_m") or 0.0)
    required_pressure = float(summary.get("required_pressure_m") or 0.0)
    summary["dimensioning_status"] = (
        "pass"
        if snapshot.get("last_dimensioning") and available_pressure >= required_pressure
        else "warning"
    )
    summary["dimensioning_message"] = (
        "Pressao e diametros estao coerentes para o MVP SAFE MODE."
        if summary["dimensioning_status"] == "pass"
        else "Recalcule a rede hidraulica e confira pressao disponivel versus requerida."
    )
    snapshot["summary"] = summary
    snapshot["shared_model"] = propagation
    snapshot["compliance"] = compliance
    return snapshot


def _interior_summary_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    store = _load_revision_store(project_id, revision_id, "interior")
    snapshot = get_interior_snapshot(project_id, revision_id)
    compliance = build_compliance_summary("interior")
    propagation = _discipline_propagation_summary(project_id, revision_id, "interior")
    snapshot["projects"] = store.get("projects", [])
    snapshot["cabinetry"] = store.get("cabinetry", [])
    snapshot["collisions"] = store.get("collisions", [])
    summary = dict(snapshot.get("summary") or {})
    summary.update(
        {
            "project_count": len(snapshot.get("projects", [])),
            "cabinetry_count": len(snapshot.get("cabinetry", [])),
            "collision_count": len(snapshot.get("collisions", [])),
            "material_count": len(((snapshot.get("materials") or {}).get("material_palette") or [])),
            "finish_count": len(((snapshot.get("materials") or {}).get("finish_palette") or [])),
            "shared_model_status": propagation.get("shared_model_status"),
            "linked_shared_elements": propagation.get("linked_shared_elements", 0),
            "reference_counts": propagation.get("reference_counts", {}),
            "compliance_status": compliance["compliance_status"],
            "abnt_rules_applied": compliance["abnt_rules_applied"],
            "iso_rules_applied": compliance["iso_rules_applied"],
        }
    )
    snapshot["summary"] = summary
    snapshot["shared_model"] = propagation
    snapshot["compliance"] = compliance
    return snapshot


def _interior_layout_context_snapshot(project_id: str, revision_id: str) -> Dict[str, Any]:
    snapshot = _interior_summary_snapshot(project_id, revision_id)
    layouts = snapshot.get("layouts", []) if isinstance(snapshot.get("layouts"), list) else []
    rooms: List[Dict[str, Any]] = []
    for layout in layouts:
        if not isinstance(layout, dict):
            continue
        for zone in layout.get("zones", []) if isinstance(layout.get("zones"), list) else []:
            if not isinstance(zone, dict):
                continue
            rooms.append(
                {
                    "layout_id": safe_text(layout.get("id")),
                    "space_id": safe_text(layout.get("space_id")),
                    "zone_id": safe_text(zone.get("id")),
                    "zone_name": safe_text(zone.get("name"), safe_text(layout.get("space_id"), "Ambiente")),
                    "origin": zone.get("origin"),
                    "width_m": safe_number(zone.get("width_m"), 0.0),
                    "depth_m": safe_number(zone.get("depth_m"), 0.0),
                    "area_m2": safe_number(zone.get("area_m2"), 0.0),
                }
            )
    materials_payload = snapshot.get("materials") if isinstance(snapshot.get("materials"), dict) else {}
    summary = snapshot.get("summary") if isinstance(snapshot.get("summary"), dict) else {}
    return {
        **snapshot,
        "rooms": rooms,
        "room_contexts": snapshot.get("room_contexts", []) or summary.get("room_contexts", []),
        "materials": {
            "material_palette": materials_payload.get("material_palette", []),
            "finish_palette": materials_payload.get("finish_palette", []),
            "material_count": summary.get("material_count", 0),
            "finish_count": summary.get("finish_count", 0),
        },
        "layout_routes": {
            "layout_endpoint": f"/projects/{project_id}/revisions/{revision_id}/interior/layout",
            "summary_endpoint": f"/interior/project/{project_id}/summary?revision_id={revision_id}",
            "layout_context_endpoint": f"/interior/project/{project_id}/layout-context?revision_id={revision_id}",
            "cabinetry_create_endpoint": "/interior/cabinetry/create",
            "cabinetry_update_endpoint": "/interior/cabinetry/update",
            "collision_check_endpoint": "/interior/collision/check",
        },
    }


def _ensure_layout_record(store: Dict[str, Any], layout_id: Optional[str], space_id: str, layout_type: str = "furniture_layout") -> Dict[str, Any]:
    layouts = store.get("layouts", []) if isinstance(store.get("layouts"), list) else []
    if layout_id:
        existing = next((item for item in layouts if safe_text(item.get("id")) == safe_text(layout_id)), None)
        if existing:
            return dict(existing)
    if space_id:
        existing_space = next((item for item in layouts if safe_text(item.get("space_id")) == safe_text(space_id)), None)
        if existing_space:
            return dict(existing_space)
    if layouts:
        return dict(layouts[0])
    return {
        "id": safe_text(layout_id, make_id("INT")),
        "space_id": safe_text(space_id, "INT_SPACE"),
        "layout_type": safe_text(layout_type, "furniture_layout"),
        "furniture": [],
        "zones": [],
        "recommendations": [],
    }


def _documentation_snapshot_payload(project_id: str, revision_id: str) -> Dict[str, Any]:
    levels = _vesta_items("levels.json")
    rooms = _vesta_items("rooms.json")
    slabs = _vesta_items("slabs.json")
    if not levels:
        levels = [{"id": "L1", "name": "Nivel 01", "elevation_m": 0.0}]
    if not rooms and slabs:
        rooms = [
            {
                "id": f"ROOM_{index + 1:02d}",
                "name": f"Ambiente {index + 1:02d}",
                "polygon": slab.get("polygon", []),
                "area_m2": round(_polygon_area(slab.get("polygon") or []), 3),
            }
            for index, slab in enumerate(slabs)
            if isinstance(slab, dict)
        ]
    structural = _structural_summary_snapshot(project_id, revision_id)
    electrical = _electrical_summary_snapshot(project_id, revision_id)
    hydraulic = _hydraulic_summary_snapshot(project_id, revision_id)
    interior = _interior_summary_snapshot(project_id, revision_id)
    return {
        "levels": levels,
        "grids": structural.get("grids", []),
        "rooms": rooms,
        "discipline_views": _discipline_views_payload(project_id, revision_id),
        "discipline_summaries": {
            "structural": structural.get("summary", {}),
            "electrical": electrical.get("summary", {}),
            "hydraulic": hydraulic.get("summary", {}),
            "interior": interior.get("summary", {}),
        },
    }


def _documentation_schedule_payload(project_id: str, revision_id: str) -> Dict[str, Any]:
    structural = _structural_summary_snapshot(project_id, revision_id)
    electrical = _electrical_summary_snapshot(project_id, revision_id)
    hydraulic = _hydraulic_summary_snapshot(project_id, revision_id)
    interior = _interior_summary_snapshot(project_id, revision_id)
    return {
        "structural": {
            "columns": structural.get("columns", []),
            "beams": structural.get("beams", []),
            "slabs": structural.get("slabs", []),
            "foundations": structural.get("foundations", []),
        },
        "electrical": {
            "panel_schedule": _electrical_panel_schedule_payload(electrical),
            "dimensioning_runs": electrical.get("dimensioning_runs", []),
        },
        "hydraulic": {
            "material_list": _material_list_from_hydraulic(hydraulic),
            "schemes": hydraulic.get("schemes", {}),
        },
        "interior": {
            "layouts": interior.get("layouts", []),
            "cabinetry": interior.get("cabinetry", []),
        },
    }


def _documentation_materials_payload(project_id: str, revision_id: str) -> Dict[str, Any]:
    structural = _structural_summary_snapshot(project_id, revision_id)
    electrical = _electrical_summary_snapshot(project_id, revision_id)
    hydraulic = _hydraulic_summary_snapshot(project_id, revision_id)
    interior = _interior_summary_snapshot(project_id, revision_id)
    return {
        "structural": {
            "column_count": len(structural.get("columns", [])),
            "beam_count": len(structural.get("beams", [])),
            "slab_count": len(structural.get("slabs", [])),
            "foundation_count": len(structural.get("foundations", [])),
        },
        "electrical": electrical.get("materials", {}),
        "hydraulic": _material_list_from_hydraulic(hydraulic),
        "interior": {
            "cabinetry": len(interior.get("cabinetry", [])),
            "furniture": sum(len(layout.get("furniture", [])) for layout in interior.get("layouts", [])),
        },
    }


def _documentation_package_payload(project_id: str, revision_id: str, requested_outputs: Optional[List[str]] = None) -> Dict[str, Any]:
    package = build_sheet_package(
        project_id,
        revision_id,
        project_snapshot=_documentation_snapshot_payload(project_id, revision_id),
        project_meta={
            "true_north_deg": 0.0,
            "facade_axis_deg": 0.0,
            "source": "core_docs_package",
        },
    )
    package["views"] = _discipline_views_payload(project_id, revision_id)
    package["schedules"] = _documentation_schedule_payload(project_id, revision_id)
    package["materials"] = _documentation_materials_payload(project_id, revision_id)
    if requested_outputs:
        package["requested_outputs"] = requested_outputs
    return package


def _documentation_readability_report(project_id: str, revision_id: str) -> Dict[str, Any]:
    package = _documentation_package_payload(project_id, revision_id)
    readability = dict(((package.get("metadata") or {}).get("readability_summary") or {}))
    documentation = package.get("documentation") if isinstance(package.get("documentation"), dict) else {}
    sheets = documentation.get("sheets") if isinstance(documentation.get("sheets"), list) else []
    first_sheet = sheets[0] if sheets else {}
    title_block = first_sheet.get("title_block") if isinstance(first_sheet.get("title_block"), dict) else {}
    technical_stamp = readability.get("technical_stamp") if isinstance(readability.get("technical_stamp"), dict) else {}
    room_name_count = int(readability.get("room_name_count") or 0)
    unnamed_room_count = int(readability.get("unnamed_room_count") or 0)
    view_order = readability.get("sheet_reading_order") if isinstance(readability.get("sheet_reading_order"), list) else []
    legend_mode = str(readability.get("legend_mode") or "").strip()
    visible_scale = str(readability.get("visible_scale") or "").strip()
    north_arrow_visible = any("north_arrow" in str(item).lower() for item in view_order) or bool(title_block.get("north_arrow"))
    missing_elements: List[str] = []
    clarity_score = 100

    if not visible_scale:
        clarity_score -= 15
        missing_elements.append("visible_scale")
    if unnamed_room_count > 0:
        clarity_score -= min(20, unnamed_room_count * 4)
        missing_elements.append("named_rooms")
    if not legend_mode:
        clarity_score -= 10
        missing_elements.append("automatic_legend")
    if not north_arrow_visible:
        clarity_score -= 10
        missing_elements.append("north_arrow")
    if not technical_stamp:
        clarity_score -= 15
        missing_elements.append("technical_stamp")
    if len(view_order) < 3:
        clarity_score -= 10
        missing_elements.append("view_hierarchy")

    return {
        "ok": True,
        "project_id": project_id,
        "revision_id": revision_id,
        "clarity_score": max(0, clarity_score),
        "missing_elements": missing_elements,
        "readability_summary": readability,
        "room_name_count": room_name_count,
        "unnamed_room_count": unnamed_room_count,
        "north_arrow_visible": north_arrow_visible,
        "visible_scale": visible_scale or None,
        "technical_stamp": technical_stamp,
        "sheet_name": package.get("sheet_name"),
        "sheet_count": package.get("sheet_count"),
    }


@router.get("/projects/{project_id}/revisions/{revision_id}/electrical/circuits")
def electrical_circuits_get(project_id: str, revision_id: str):
    return _handle(lambda: get_electrical_snapshot(project_id, revision_id))


@router.post("/projects/{project_id}/revisions/{revision_id}/electrical/circuits")
def electrical_circuits_post(project_id: str, revision_id: str, req: ElectricalCircuitRequest):
    return _handle(lambda: upsert_electrical_circuit(project_id, revision_id, req.model_dump()))


@router.post("/projects/{project_id}/revisions/{revision_id}/electrical/points")
def electrical_points_post(project_id: str, revision_id: str, req: ElectricalPointRequest):
    return _handle(lambda: upsert_electrical_point(project_id, revision_id, req.model_dump()))


@router.post("/projects/{project_id}/revisions/{revision_id}/electrical/condutos")
def electrical_condutos_post(project_id: str, revision_id: str, req: ElectricalConduitRequest):
    return _handle(lambda: upsert_electrical_conduit(project_id, revision_id, req.model_dump()))


@router.post("/projects/{project_id}/revisions/{revision_id}/electrical/dimensioning")
def electrical_dimensioning_post(project_id: str, revision_id: str, req: ElectricalDimensioningRequest):
    return _handle(lambda: run_electrical_dimensioning(project_id, revision_id, req.model_dump()))


@router.get("/projects/{project_id}/revisions/{revision_id}/electrical/materials")
def electrical_materials_get(project_id: str, revision_id: str):
    return _handle(lambda: get_electrical_materials(project_id, revision_id))


@router.get("/projects/{project_id}/revisions/{revision_id}/hydraulic/network")
def hydraulic_network_get(project_id: str, revision_id: str):
    return _handle(lambda: get_hydraulic_snapshot(project_id, revision_id))


@router.post("/projects/{project_id}/revisions/{revision_id}/hydraulic/network")
def hydraulic_network_post(project_id: str, revision_id: str, req: HydraulicNetworkRequest):
    return _handle(lambda: upsert_hydraulic_network(project_id, revision_id, req.model_dump()))


@router.get("/projects/{project_id}/revisions/{revision_id}/structural/analysis")
def structural_analysis_get(project_id: str, revision_id: str):
    return _handle(lambda: get_structural_snapshot(project_id, revision_id))


@router.post("/projects/{project_id}/revisions/{revision_id}/structural/analysis")
def structural_analysis_post(project_id: str, revision_id: str, req: StructuralAnalysisRequest):
    return _handle(lambda: upsert_structural_analysis(project_id, revision_id, req.model_dump()))


@router.get("/projects/{project_id}/revisions/{revision_id}/interior/layout")
def interior_layout_get(project_id: str, revision_id: str):
    return _handle(lambda: get_interior_snapshot(project_id, revision_id))


@router.post("/projects/{project_id}/revisions/{revision_id}/interior/layout")
def interior_layout_post(project_id: str, revision_id: str, req: InteriorLayoutRequest):
    return _handle(lambda: upsert_interior_layout(project_id, revision_id, req.model_dump()))


@router.delete("/projects/{project_id}/revisions/{revision_id}/interior/layout/{layout_id}")
def interior_layout_delete(project_id: str, revision_id: str, layout_id: str):
    return _handle(lambda: delete_interior_layout(project_id, revision_id, layout_id))


@router.post("/structural/project/from_reference")
def structural_project_from_reference(req: StructuralProjectFromReferenceRequest):
    def action():
        boundary = _infer_reference_boundary()
        propagation = _discipline_propagation_summary(req.project_id, req.revision_id, "structural", level_id=req.level_id)
        project_payload = {
            "id": f"STR_PROJECT_{safe_text(req.level_id, 'L1')}",
            "level_id": req.level_id,
            "structural_system": req.structural_system,
            "grid_spacing_m": max(1.0, safe_number(req.grid_spacing_m, 4.0)),
            "reference_boundary": boundary,
            "reference_mode": "vesta_reference",
            "shared_model_status": propagation.get("shared_model_status"),
            "shared_reference_ids": propagation.get("linked_element_ids", []),
            "reference_counts": propagation.get("reference_counts", {}),
            "shared_coordinates": propagation.get("shared_coordinates", {}),
            "automatic_propagation": propagation.get("automatic_propagation", []),
        }
        store = _load_revision_store(req.project_id, req.revision_id, "structural")
        store["projects"] = upsert_item(store.get("projects", []), project_payload)
        store["grids"] = _structural_grid_payload(
            boundary,
            req.level_id,
            max(1.0, safe_number(req.grid_spacing_m, 4.0)),
            max(1.0, safe_number(req.grid_spacing_m, 4.0)),
        )
        _save_revision_store(req.project_id, req.revision_id, "structural", store)
        return {"ok": True, "project": project_payload, "snapshot": _structural_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/structural/grids/create")
def structural_grids_create(req: StructuralGridCreateRequest):
    def action():
        boundary = req.boundary or _infer_reference_boundary()
        store = _load_revision_store(req.project_id, req.revision_id, "structural")
        store["grids"] = _structural_grid_payload(boundary, req.level_id, req.spacing_x_m, req.spacing_y_m)
        _save_revision_store(req.project_id, req.revision_id, "structural", store)
        snapshot = _structural_summary_snapshot(req.project_id, req.revision_id)
        return {"ok": True, "grids": snapshot.get("grids", []), "snapshot": snapshot}

    return _handle(action)


@router.post("/structural/columns/place")
def structural_columns_place(req: StructuralColumnPlaceRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "structural")
        payload = {
            "id": make_id("COL"),
            "level_id": req.level_id,
            "floor": req.level_id,
            "position": point3(req.position, (0.0, 0.0, 0.0)),
            "width_m": req.width_m,
            "depth_m": req.depth_m,
            "height_m": req.height_m,
            "section_preset": f"Pilar {int(round(req.width_m * 100.0))}x{int(round(req.depth_m * 100.0))} cm",
        }
        store["columns"] = upsert_item(store.get("columns", []), payload)
        _sync_structural_snapshot(req.project_id, req.revision_id, store, req.level_id)
        return {"ok": True, "item": payload, "snapshot": _structural_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/structural/beams/place")
def structural_beams_place(req: StructuralBeamPlaceRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "structural")
        payload = {
            "id": make_id("BEAM"),
            "level_id": req.level_id,
            "floor": req.level_id,
            "start": point3(req.start, (0.0, 0.0, 3.0)),
            "end": point3(req.end, (4.0, 0.0, 3.0)),
            "width_m": req.width_m,
            "height_m": req.height_m,
            "section_preset": f"Viga {int(round(req.width_m * 100.0))}x{int(round(req.height_m * 100.0))} cm",
        }
        store["beams"] = upsert_item(store.get("beams", []), payload)
        _sync_structural_snapshot(req.project_id, req.revision_id, store, req.level_id)
        return {"ok": True, "item": payload, "snapshot": _structural_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/structural/slabs/place")
def structural_slabs_place(req: StructuralSlabPlaceRequest):
    def action():
        polygon = req.polygon or _infer_reference_boundary()
        store = _load_revision_store(req.project_id, req.revision_id, "structural")
        payload = {
            "id": make_id("SLAB"),
            "level_id": req.level_id,
            "floor": req.level_id,
            "polygon": polygon,
            "thickness_m": max(0.08, safe_number(req.thickness_m, 0.12)),
            "area_m2": round(_polygon_area(polygon), 3),
        }
        store["slabs"] = upsert_item(store.get("slabs", []), payload)
        _sync_structural_snapshot(req.project_id, req.revision_id, store, req.level_id)
        return {"ok": True, "item": payload, "snapshot": _structural_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/structural/foundations/place")
def structural_foundations_place(req: StructuralFoundationPlaceRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "structural")
        payload = {
            "id": make_id("FND"),
            "level_id": req.level_id,
            "floor": req.level_id,
            "position": point3(req.position, (0.0, 0.0, -0.6)),
            "width_m": req.width_m,
            "depth_m": req.depth_m,
            "height_m": req.height_m,
            "kind": req.kind,
        }
        store["foundations"] = upsert_item(store.get("foundations", []), payload)
        _sync_structural_snapshot(req.project_id, req.revision_id, store, req.level_id)
        return {"ok": True, "item": payload, "snapshot": _structural_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/structural/elements/copy-to-levels")
def structural_elements_copy_to_levels(req: StructuralCopyLevelsRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "structural")
        copied: Dict[str, int] = {}
        source_level_index = _level_index(req.source_level_id)
        for key in req.include_types:
            normalized_key = safe_text(key).lower()
            if normalized_key not in {"columns", "beams", "slabs", "foundations"}:
                continue
            source_items = [
                item
                for item in store.get(normalized_key, [])
                if safe_text(item.get("level_id") or item.get("floor"), req.source_level_id) == req.source_level_id
            ]
            for target_level in req.target_level_ids:
                delta_z = (_level_index(target_level) - source_level_index) * 3.0
                for item in source_items:
                    duplicate = dict(item)
                    duplicate["id"] = f"{safe_text(item.get('id'))}_{target_level}"
                    duplicate["level_id"] = target_level
                    duplicate["floor"] = target_level
                    if normalized_key in {"columns", "foundations"}:
                        duplicate["position"] = _translate_point_z(item.get("position"), delta_z)
                    if normalized_key == "beams":
                        duplicate["start"] = _translate_point_z(item.get("start"), delta_z)
                        duplicate["end"] = _translate_point_z(item.get("end"), delta_z)
                    store[normalized_key] = upsert_item(store.get(normalized_key, []), duplicate)
                    copied[normalized_key] = copied.get(normalized_key, 0) + 1
        _sync_structural_snapshot(req.project_id, req.revision_id, store, req.source_level_id)
        return {"ok": True, "copied": copied, "snapshot": _structural_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/structural/precheck/run")
def structural_precheck_run(req: StructuralPrecheckRequest):
    def action():
        snapshot = _structural_summary_snapshot(req.project_id, req.revision_id)
        warnings: List[str] = []
        if not snapshot.get("columns"):
            warnings.append("Nao ha pilares lancados no pavimento base.")
        if not snapshot.get("beams"):
            warnings.append("Nao ha vigas lancadas para fechar o caminho de cargas.")
        if not snapshot.get("foundations"):
            warnings.append("Nao ha fundacoes cadastradas para os apoios estruturais.")
        if not snapshot.get("grids"):
            warnings.append("Nao ha grids estruturais persistidos para o pavimento.")
        longest_beam = max(
            (distance3(item.get("start"), item.get("end")) for item in snapshot.get("beams", []) if isinstance(item, dict)),
            default=0.0,
        )
        if longest_beam > 7.5:
            warnings.append("Ha vao estrutural acima de 7.5 m no MVP, revisar pre-dimensionamento.")
        if not warnings:
            warnings.append("Precheck estrutural coerente para demonstracao SAFE MODE.")
        precheck = {
            "id": make_id("STRCHK"),
            "project_id": req.project_id,
            "revision_id": req.revision_id,
            "warnings": warnings,
            "notes": safe_text(req.notes),
            "load_path_summary": snapshot.get("summary", {}).get("load_path_summary"),
        }
        store = _load_revision_store(req.project_id, req.revision_id, "structural")
        store["prechecks"] = upsert_item(store.get("prechecks", []), precheck)
        _save_revision_store(req.project_id, req.revision_id, "structural", store)
        refreshed_snapshot = _structural_summary_snapshot(req.project_id, req.revision_id)
        return {
            "ok": True,
            "precheck": precheck,
            "snapshot": refreshed_snapshot,
            "grid_coherence": refreshed_snapshot.get("summary", {}).get("grid_coherence", {}),
            "connection_feedback": refreshed_snapshot.get("summary", {}).get("connection_feedback", {}),
        }

    return _handle(action)


@router.get("/structural/project/{project_id}/summary")
def structural_project_summary(project_id: str, revision_id: str):
    return _handle(lambda: _structural_summary_snapshot(project_id, revision_id))


@router.post("/electrical/project/create")
def electrical_project_create(req: ElectricalProjectCreateRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "electrical")
        propagation = _discipline_propagation_summary(req.project_id, req.revision_id, "electrical", level_id=req.level_id)
        project_payload = {
            "id": f"ELEC_PROJECT_{safe_text(req.level_id, 'L1')}",
            "level_id": req.level_id,
            "reference_mode": req.reference_mode,
            "reference_boundary": _infer_reference_boundary(),
            "shared_model_status": propagation.get("shared_model_status"),
            "shared_reference_ids": propagation.get("linked_element_ids", []),
            "reference_counts": propagation.get("reference_counts", {}),
            "shared_coordinates": propagation.get("shared_coordinates", {}),
            "automatic_propagation": propagation.get("automatic_propagation", []),
        }
        panel_payload = {
            "id": make_id("PNL"),
            "panel_id": "PANEL_MAIN",
            "floor": req.level_id,
            "position": [0.0, 0.0, 1.6],
            "voltage_v": 127.0,
            "demand_factor": 0.85,
        }
        store["projects"] = upsert_item(store.get("projects", []), project_payload)
        if not any(safe_text(item.get("panel_id")) == "PANEL_MAIN" for item in store.get("panels", [])):
            store["panels"] = upsert_item(store.get("panels", []), panel_payload)
        _save_revision_store(req.project_id, req.revision_id, "electrical", store)
        return {"ok": True, "project": project_payload, "snapshot": _electrical_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/electrical/points/place")
def electrical_points_place(req: ElectricalPointRequest, project_id: str, revision_id: str):
    return _handle(lambda: upsert_electrical_point(project_id, revision_id, req.model_dump()))


@router.post("/electrical/switches/place")
def electrical_switches_place(req: ElectricalPointRequest, project_id: str, revision_id: str):
    payload = req.model_dump()
    payload["point_type"] = "switch"
    return _handle(lambda: upsert_electrical_point(project_id, revision_id, payload))


@router.post("/electrical/outlets/place")
def electrical_outlets_place(req: ElectricalPointRequest, project_id: str, revision_id: str):
    payload = req.model_dump()
    payload["point_type"] = "outlet"
    return _handle(lambda: upsert_electrical_point(project_id, revision_id, payload))


@router.post("/electrical/panels/place")
def electrical_panels_place(req: ElectricalPanelPlaceRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "electrical")
        payload = {
            "id": req.panel_id,
            "panel_id": req.panel_id,
            "floor": req.floor,
            "position": point3(req.position, (0.0, 0.0, 1.6)),
            "voltage_v": req.voltage_v,
            "demand_factor": req.demand_factor,
        }
        store["panels"] = upsert_item(store.get("panels", []), payload)
        _save_revision_store(req.project_id, req.revision_id, "electrical", store)
        return {"ok": True, "panel": payload, "snapshot": _electrical_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/electrical/conduits/route")
def electrical_conduits_route(req: ElectricalConduitRequest, project_id: str, revision_id: str):
    return _handle(lambda: upsert_electrical_conduit(project_id, revision_id, req.model_dump()))


@router.post("/electrical/circuits/assign")
def electrical_circuits_assign(req: ElectricalAssignRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "electrical")
        selected_ids = {safe_text(point_id) for point_id in req.point_ids}
        selected_points = [item for item in store.get("points", []) if safe_text(item.get("id")) in selected_ids]
        first_position = selected_points[0].get("position") if selected_points else [0.0, 0.0, 2.6]
        circuit_payload = {
            "id": safe_text(req.circuit_id, make_id("CIR")),
            "floor": req.floor,
            "panel_id": req.panel_id,
            "point_ids": req.point_ids,
            "path_start": [0.0, 0.0, 2.6],
            "path_end": point3(first_position, (0.0, 0.0, 2.6)),
        }
        upsert_electrical_circuit(req.project_id, req.revision_id, circuit_payload)
        store = _load_revision_store(req.project_id, req.revision_id, "electrical")
        updated_points = []
        for point in store.get("points", []):
            payload = dict(point)
            if safe_text(point.get("id")) in selected_ids:
                payload["circuit_id"] = circuit_payload["id"]
                payload["panel_id"] = req.panel_id
            updated_points.append(payload)
        store["points"] = updated_points
        _save_revision_store(req.project_id, req.revision_id, "electrical", store)
        snapshot = _electrical_summary_snapshot(req.project_id, req.revision_id)
        return {
            "ok": True,
            "circuit": circuit_payload,
            "assigned_point_ids": sorted(selected_ids),
            "snapshot": snapshot,
            "connection_feedback": snapshot.get("summary", {}).get("connection_feedback", {}),
        }

    return _handle(action)


@router.post("/electrical/circuits/dimension")
def electrical_circuits_dimension(req: ElectricalAssignRequest):
    def action():
        run_electrical_dimensioning(req.project_id, req.revision_id)
        snapshot = _electrical_summary_snapshot(req.project_id, req.revision_id)
        return {
            "ok": True,
            "snapshot": snapshot,
            "panel_schedule": _electrical_panel_schedule_payload(snapshot),
            "connection_feedback": snapshot.get("summary", {}).get("connection_feedback", {}),
        }

    return _handle(action)


@router.get("/electrical/project/{project_id}/summary")
def electrical_project_summary(project_id: str, revision_id: str):
    return _handle(lambda: _electrical_summary_snapshot(project_id, revision_id))


@router.get("/electrical/project/{project_id}/panel-schedule")
def electrical_panel_schedule(project_id: str, revision_id: str):
    return _handle(
        lambda: {
            "ok": True,
            "project_id": project_id,
            "revision_id": revision_id,
            "items": _electrical_panel_schedule_payload(_electrical_summary_snapshot(project_id, revision_id)),
        }
    )


@router.post("/hydraulic/project/create")
def hydraulic_project_create(req: HydraulicProjectCreateRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "hydraulic")
        propagation = _discipline_propagation_summary(req.project_id, req.revision_id, "hydraulic", level_id=req.level_id)
        project_payload = {
            "id": f"HYD_PROJECT_{safe_text(req.level_id, 'L1')}",
            "level_id": req.level_id,
            "reference_mode": req.reference_mode,
            "reference_boundary": _infer_reference_boundary(),
            "shared_model_status": propagation.get("shared_model_status"),
            "shared_reference_ids": propagation.get("linked_element_ids", []),
            "reference_counts": propagation.get("reference_counts", {}),
            "shared_coordinates": propagation.get("shared_coordinates", {}),
            "automatic_propagation": propagation.get("automatic_propagation", []),
        }
        store["projects"] = upsert_item(store.get("projects", []), project_payload)
        _save_revision_store(req.project_id, req.revision_id, "hydraulic", store)
        return {"ok": True, "project": project_payload, "snapshot": _hydraulic_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/hydraulic/columns/place")
def hydraulic_columns_place(req: HydraulicColumnPlaceRequest):
    def action():
        network_id = f"HYD_{safe_text(req.network_type).upper()}_{safe_text(req.floor)}"
        store = _load_revision_store(req.project_id, req.revision_id, "hydraulic")
        column_payload = {
            "id": make_id("HYDCOL"),
            "floor": req.floor,
            "network_type": req.network_type,
            "start": point3(req.start, (0.0, 0.0, 0.0)),
            "end": point3(req.end, (0.0, 0.0, 3.0)),
            "diameter_mm": req.diameter_mm,
        }
        store["columns"] = upsert_item(store.get("columns", []), column_payload)
        _save_revision_store(req.project_id, req.revision_id, "hydraulic", store)
        network = _ensure_hydraulic_network(store, network_id, req.floor, req.network_type)
        segment_payload = {
            "id": make_id("PIPE"),
            "start": column_payload["start"],
            "end": column_payload["end"],
            "diameter_mm": req.diameter_mm,
            "flow_lpm": 6.0,
            "system": req.network_type,
        }
        network["segments"] = upsert_item(network.get("segments", []), segment_payload)
        upsert_hydraulic_network(req.project_id, req.revision_id, network)
        return {"ok": True, "column": column_payload, "snapshot": _hydraulic_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/hydraulic/pipes/route")
def hydraulic_pipes_route(req: HydraulicPipeRouteRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "hydraulic")
        network_id = safe_text(req.network_id, f"HYD_{safe_text(req.network_type).upper()}_{safe_text(req.floor)}")
        network = _ensure_hydraulic_network(store, network_id, req.floor, req.network_type)
        segment_payload = {
            "id": make_id("PIPE"),
            "start": point3(req.start, (0.0, 0.0, 0.0)),
            "end": point3(req.end, (4.0, 0.0, 0.0)),
            "diameter_mm": req.diameter_mm,
            "flow_lpm": req.flow_lpm,
            "slope_pct": req.slope_pct,
            "system": req.network_type,
        }
        network["segments"] = upsert_item(network.get("segments", []), segment_payload)
        upsert_hydraulic_network(req.project_id, req.revision_id, network)
        snapshot = _hydraulic_summary_snapshot(req.project_id, req.revision_id)
        return {
            "ok": True,
            "segment": segment_payload,
            "snapshot": snapshot,
            "vertical_logic": snapshot.get("summary", {}).get("vertical_logic", {}),
        }

    return _handle(action)


@router.post("/hydraulic/fixtures/place")
def hydraulic_fixtures_place(req: HydraulicFixturePlaceRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "hydraulic")
        network_id = safe_text(req.network_id, f"HYD_{safe_text(req.network_type).upper()}_{safe_text(req.floor)}")
        network = _ensure_hydraulic_network(store, network_id, req.floor, req.network_type)
        fixture_payload = {
            "id": make_id("FXT"),
            "fixture_type": req.fixture_type,
            "position": point3(req.position, (0.0, 0.0, 0.0)),
            "flow_lpm": req.flow_lpm,
        }
        network["fixtures"] = upsert_item(network.get("fixtures", []), fixture_payload)
        upsert_hydraulic_network(req.project_id, req.revision_id, network)
        return {"ok": True, "fixture": fixture_payload, "snapshot": _hydraulic_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/hydraulic/network/assign")
def hydraulic_network_assign(req: HydraulicAssignRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "hydraulic")
        network_id = safe_text(req.network_id, f"HYD_{safe_text(req.network_type).upper()}_{safe_text(req.floor)}")
        network = _ensure_hydraulic_network(store, network_id, req.floor, req.network_type)
        upsert_hydraulic_network(req.project_id, req.revision_id, network)
        snapshot = _hydraulic_summary_snapshot(req.project_id, req.revision_id)
        return {
            "ok": True,
            "network": network,
            "snapshot": snapshot,
            "vertical_logic": snapshot.get("summary", {}).get("vertical_logic", {}),
        }

    return _handle(action)


@router.post("/hydraulic/network/dimension")
def hydraulic_network_dimension(req: HydraulicAssignRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "hydraulic")
        store["last_dimensioning"] = {
            "computed_at": utc_now_iso(),
            "network_count": len(store.get("networks", [])),
            "scope": safe_text(req.network_type, "all"),
        }
        _save_revision_store(req.project_id, req.revision_id, "hydraulic", store)
        snapshot = _hydraulic_summary_snapshot(req.project_id, req.revision_id)
        return {
            "ok": True,
            "snapshot": snapshot,
            "schemes": snapshot.get("schemes", {}),
            "vertical_logic": snapshot.get("summary", {}).get("vertical_logic", {}),
        }

    return _handle(action)


@router.get("/hydraulic/project/{project_id}/summary")
def hydraulic_project_summary(project_id: str, revision_id: str):
    return _handle(lambda: _hydraulic_summary_snapshot(project_id, revision_id))


@router.get("/hydraulic/project/{project_id}/material-list")
def hydraulic_project_material_list(project_id: str, revision_id: str):
    return _handle(
        lambda: {
            "ok": True,
            "project_id": project_id,
            "revision_id": revision_id,
            "materials": _material_list_from_hydraulic(_hydraulic_summary_snapshot(project_id, revision_id)),
        }
    )


@router.get("/hydraulic/project/{project_id}/schemes")
def hydraulic_project_schemes(project_id: str, revision_id: str):
    return _handle(
        lambda: {
            "ok": True,
            "project_id": project_id,
            "revision_id": revision_id,
            "schemes": _hydraulic_summary_snapshot(project_id, revision_id).get("schemes", {}),
        }
    )


@router.post("/interior/rooms/from_vesta")
def interior_rooms_from_vesta(req: InteriorRoomsFromVestaRequest):
    def action():
        rooms = _vesta_items("rooms.json")
        if not rooms:
            rooms = [{"id": "ROOM_01", "name": "Ambiente 01", "polygon": _infer_reference_boundary()}]
        layout_id = make_id("INT")
        layout_payload = {
            "id": layout_id,
            "space_id": "VESTA_REFERENCE",
            "layout_type": req.layout_type,
            "furniture": [],
            "zones": [_layout_zone_payload(layout_id, room, index) for index, room in enumerate(rooms)],
            "recommendations": ["Ambientes importados do Vesta para detalhamento interior."],
        }
        _upsert_layout_payload(req.project_id, req.revision_id, layout_payload)
        store = _load_revision_store(req.project_id, req.revision_id, "interior")
        store["projects"] = upsert_item(
            store.get("projects", []),
            {"id": f"INT_PROJECT_{layout_id}", "source": "vesta_rooms", "layout_id": layout_id},
        )
        _save_revision_store(req.project_id, req.revision_id, "interior", store)
        return {"ok": True, "layout": layout_payload, "snapshot": _interior_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/interior/modules/place")
def interior_modules_place(req: InteriorModulePlaceRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "interior")
        layout = _ensure_layout_record(store, req.layout_id, req.space_id)
        module_payload = {
            "id": make_id("FURN"),
            "type": req.module_type,
            "category": req.module_type,
            "position": point3(req.position, (0.0, 0.0, 0.0)),
            "dimensions": [
                max(0.3, safe_number(req.dimensions[0] if len(req.dimensions) > 0 else 1.2, 1.2)),
                max(0.3, safe_number(req.dimensions[1] if len(req.dimensions) > 1 else 0.6, 0.6)),
                max(0.3, safe_number(req.dimensions[2] if len(req.dimensions) > 2 else 0.9, 0.9)),
            ],
            "material": req.material,
            "finish_preset": safe_text(req.finish_preset),
            "finish_label": safe_text(req.finish_label),
            "layout_role": req.layout_role,
            "room_context_id": safe_text(req.anchor_zone_id) or None,
            "space_id": req.space_id,
        }
        layout["furniture"] = upsert_item(layout.get("furniture", []), module_payload)
        snapshot = _upsert_layout_payload(req.project_id, req.revision_id, layout)
        return {"ok": True, "item": module_payload, "snapshot": snapshot}

    return _handle(action)


@router.post("/interior/modules/replace")
def interior_modules_replace(req: InteriorModuleReplaceRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "interior")
        layout = _ensure_layout_record(store, req.layout_id, "INT_SPACE")
        updated_furniture = []
        replaced = None
        for item in layout.get("furniture", []):
            payload = dict(item)
            if safe_text(item.get("id")) == safe_text(req.module_id):
                payload["type"] = req.replacement_type
                payload["category"] = req.replacement_type
                replaced = payload
            updated_furniture.append(payload)
        if replaced is None:
            raise ValueError(f"Module {req.module_id} not found")
        layout["furniture"] = updated_furniture
        return {"ok": True, "item": replaced, "snapshot": _upsert_layout_payload(req.project_id, req.revision_id, layout)}

    return _handle(action)


@router.post("/interior/modules/duplicate")
def interior_modules_duplicate(req: InteriorModuleDuplicateRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "interior")
        layout = _ensure_layout_record(store, req.layout_id, "INT_SPACE")
        source = next((item for item in layout.get("furniture", []) if safe_text(item.get("id")) == safe_text(req.module_id)), None)
        if not source:
            raise ValueError(f"Module {req.module_id} not found")
        duplicate = dict(source)
        duplicate["id"] = make_id("FURN")
        position = point3(source.get("position"), (0.0, 0.0, 0.0))
        duplicate["position"] = [round(position[0] + req.dx, 6), round(position[1] + req.dy, 6), position[2]]
        layout["furniture"] = upsert_item(layout.get("furniture", []), duplicate)
        return {"ok": True, "item": duplicate, "snapshot": _upsert_layout_payload(req.project_id, req.revision_id, layout)}

    return _handle(action)


@router.post("/interior/cabinetry/create")
def interior_cabinetry_create(req: InteriorCabinetryCreateRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "interior")
        layout = _ensure_layout_record(store, req.layout_id, req.space_id)
        cabinetry_payload = {
            "id": make_id("CAB"),
            "space_id": req.space_id,
            "module_type": req.module_type,
            "position": point3(req.position, (0.0, 0.0, 0.0)),
            "width_m": req.width_m,
            "depth_m": req.depth_m,
            "height_m": req.height_m,
            "material": req.material,
            "finish_preset": req.finish_preset,
            "finish_label": req.finish_label,
        }
        store["cabinetry"] = upsert_item(store.get("cabinetry", []), cabinetry_payload)
        _save_revision_store(req.project_id, req.revision_id, "interior", store)
        furniture_payload = {
            "id": cabinetry_payload["id"],
            "type": "cabinet",
            "category": req.module_type,
            "position": cabinetry_payload["position"],
            "dimensions": [req.width_m, req.depth_m, req.height_m],
            "material": req.material,
            "finish_preset": req.finish_preset,
            "finish_label": req.finish_label,
            "layout_role": "cabinetry",
            "space_id": req.space_id,
        }
        layout["furniture"] = upsert_item(layout.get("furniture", []), furniture_payload)
        _upsert_layout_payload(req.project_id, req.revision_id, layout)
        return {"ok": True, "item": cabinetry_payload, "snapshot": _interior_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/interior/cabinetry/update")
def interior_cabinetry_update(req: InteriorCabinetryUpdateRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "interior")
        cabinetry = None
        updated_cabinetry = []
        for item in store.get("cabinetry", []):
            payload = dict(item)
            if safe_text(item.get("id")) == safe_text(req.cabinetry_id):
                if req.width_m is not None:
                    payload["width_m"] = req.width_m
                if req.depth_m is not None:
                    payload["depth_m"] = req.depth_m
                if req.height_m is not None:
                    payload["height_m"] = req.height_m
                if req.module_type is not None:
                    payload["module_type"] = req.module_type
                if req.material is not None:
                    payload["material"] = req.material
                if req.finish_preset is not None:
                    payload["finish_preset"] = req.finish_preset
                if req.finish_label is not None:
                    payload["finish_label"] = req.finish_label
                cabinetry = payload
            updated_cabinetry.append(payload)
        if cabinetry is None:
            raise ValueError(f"Cabinetry {req.cabinetry_id} not found")
        store["cabinetry"] = updated_cabinetry
        _save_revision_store(req.project_id, req.revision_id, "interior", store)
        layout = _ensure_layout_record(store, req.layout_id, "INT_SPACE")
        refreshed_furniture = []
        for item in layout.get("furniture", []):
            payload = dict(item)
            if safe_text(item.get("id")) == safe_text(req.cabinetry_id):
                dimensions = payload.get("dimensions") if isinstance(payload.get("dimensions"), list) else [1.2, 0.6, 2.2]
                payload["category"] = cabinetry.get("module_type")
                if req.material is not None:
                    payload["material"] = req.material
                if req.finish_preset is not None:
                    payload["finish_preset"] = req.finish_preset
                if req.finish_label is not None:
                    payload["finish_label"] = req.finish_label
                payload["dimensions"] = [
                    cabinetry.get("width_m", dimensions[0] if len(dimensions) > 0 else 1.2),
                    cabinetry.get("depth_m", dimensions[1] if len(dimensions) > 1 else 0.6),
                    cabinetry.get("height_m", dimensions[2] if len(dimensions) > 2 else 2.2),
                ]
            refreshed_furniture.append(payload)
        layout["furniture"] = refreshed_furniture
        _upsert_layout_payload(req.project_id, req.revision_id, layout)
        return {"ok": True, "item": cabinetry, "snapshot": _interior_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.post("/interior/collision/check")
def interior_collision_check(req: InteriorCollisionCheckRequest):
    def action():
        store = _load_revision_store(req.project_id, req.revision_id, "interior")
        collisions = _collision_pairs(store.get("layouts", []), req.layout_id)
        store["collisions"] = collisions
        _save_revision_store(req.project_id, req.revision_id, "interior", store)
        return {"ok": True, "items": collisions, "snapshot": _interior_summary_snapshot(req.project_id, req.revision_id)}

    return _handle(action)


@router.get("/interior/project/{project_id}/summary")
def interior_project_summary(project_id: str, revision_id: str):
    return _handle(lambda: _interior_summary_snapshot(project_id, revision_id))


@router.get("/interior/project/{project_id}/layout-context")
def interior_project_layout_context(project_id: str, revision_id: str):
    return _handle(lambda: _interior_layout_context_snapshot(project_id, revision_id))


@router.post("/docs/views/generate")
def docs_views_generate(req: DocsGenerateRequest):
    return _handle(
        lambda: {
            "ok": True,
            "project_id": req.project_id,
            "revision_id": req.revision_id,
            "views": _discipline_views_payload(req.project_id, req.revision_id),
        }
    )


@router.post("/docs/schedules/generate")
def docs_schedules_generate(req: DocsGenerateRequest):
    return _handle(
        lambda: {
            "ok": True,
            "project_id": req.project_id,
            "revision_id": req.revision_id,
            "schedules": _documentation_schedule_payload(req.project_id, req.revision_id),
        }
    )


@router.post("/docs/materials/generate")
def docs_materials_generate(req: DocsGenerateRequest):
    return _handle(
        lambda: {
            "ok": True,
            "project_id": req.project_id,
            "revision_id": req.revision_id,
            "materials": _documentation_materials_payload(req.project_id, req.revision_id),
        }
    )


@router.post("/docs/sheets/generate")
def docs_sheets_generate(req: DocsGenerateRequest):
    return _handle(lambda: _documentation_package_payload(req.project_id, req.revision_id, req.requested_outputs))


@router.get("/docs/project/{project_id}/package")
def docs_project_package(project_id: str, revision_id: str):
    return _handle(lambda: _documentation_package_payload(project_id, revision_id))


@router.get("/docs/readability/report")
def docs_readability_report(project_id: str, revision_id: str):
    return _handle(lambda: _documentation_readability_report(project_id, revision_id))

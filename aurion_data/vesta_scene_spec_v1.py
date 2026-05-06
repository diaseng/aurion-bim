#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Aurion BIM / Vesta — SceneSpec v1 generator (local)
===================================================

What it does
- Reads current Vesta JSON storage from AURION_DATA_DIR (same layout used by engine_vesta)
- Builds a canonical "scene_spec" (JSON) including:
  * project + units
  * phases
  * grids (auto)
  * levels
  * rooms/spaces (auto from slab polygon, fallback heuristic)
  * elements: walls/doors/windows/slabs/roofs (and placeholders for stairs)
- Writes:
  out/scene_spec_v1.json
  out/scene_spec_v1.pretty.json

Why
- This becomes the stable contract between:
  UI ↔ Orchestrator ↔ Engines ↔ Blender headless builder
- Once SceneSpec is stable, every module can adopt it (Vulcano/Netuno/Júpiter/Saturno etc.)

Usage (Windows PowerShell / CMD)
  set AURION_DATA_DIR=C:\path\to\aurion_data
  python tools\vesta_scene_spec_v1.py

Optional env:
  VESTA_MODULE_DIR_NAME=vesta   (default "vesta")
  VESTA_OUT_DIR=out             (default "./out")
"""

from __future__ import annotations

import json
import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple

from pydantic import BaseModel, Field, ValidationError, model_validator


# -------------------------------
# Helpers
# -------------------------------

def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

def read_json_list(path: Path) -> List[Dict[str, Any]]:
    if not path.exists():
        return []
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(obj, list):
            return obj
        # some stores may keep {"items":[...]}
        if isinstance(obj, dict) and isinstance(obj.get("items"), list):
            return obj["items"]
        return []
    except Exception:
        return []

def bbox_from_points(pts: List[Tuple[float, float]]) -> Tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))

def round3(x: float) -> float:
    return float(f"{x:.3f}")

def poly_area_xy(poly: List[Tuple[float, float]]) -> float:
    # Shoelace formula
    if len(poly) < 3:
        return 0.0
    s = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5

def poly_centroid_xy(poly: List[Tuple[float, float]]) -> Tuple[float, float]:
    # centroid of polygon (non-self-intersecting); fallback to bbox center
    if len(poly) < 3:
        x0, y0, x1, y1 = bbox_from_points(poly) if poly else (0, 0, 0, 0)
        return ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    a = 0.0
    cx = 0.0
    cy = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % len(poly)]
        cross = x1 * y2 - x2 * y1
        a += cross
        cx += (x1 + x2) * cross
        cy += (y1 + y2) * cross
    if abs(a) < 1e-9:
        x0, y0, x1, y1 = bbox_from_points(poly)
        return ((x0 + x1) / 2.0, (y0 + y1) / 2.0)
    a *= 0.5
    cx /= (6.0 * a)
    cy /= (6.0 * a)
    return (cx, cy)


# -------------------------------
# SceneSpec v1 (canonical)
# -------------------------------

class UnitsSpec(BaseModel):
    length: Literal["m", "mm"] = "m"
    area: Literal["m2"] = "m2"
    volume: Literal["m3"] = "m3"
    angle: Literal["deg", "rad"] = "deg"

class PhaseSpec(BaseModel):
    id: str
    name: str
    order: int = 0

class GridLineSpec(BaseModel):
    id: str
    axis: Literal["X", "Y"]
    coord_m: float = Field(..., description="Grid coordinate in meters (X or Y)")
    label: str

class LevelSpec(BaseModel):
    id: str
    name: str
    elevation_m: float

class RoomSpec(BaseModel):
    id: str
    level_id: str
    name: str
    # 2D boundary polygon on level plane (XY)
    boundary: List[Tuple[float, float]]
    height_m: float = 2.7
    # simple tags (for future)
    phase_id: str = "P_NEW"
    tags: List[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_boundary(self):
        if len(self.boundary) < 3:
            raise ValueError("Room boundary must have at least 3 points")
        return self

class MaterialSpec(BaseModel):
    id: str
    name: str
    category: str = "Generic"
    sinapi_code: str = ""
    # optional: texture URIs (future: Cloudinary)
    uri_diffuse: str = ""
    uri_normal: str = ""
    scale_m: float = 1.0

class FamilyTypeSpec(BaseModel):
    id: str
    family_id: str
    name: str
    params: Dict[str, Any] = Field(default_factory=dict)
    # optional asset URIs
    uri_glb: str = ""
    uri_ifc: str = ""
    uri_meta_json: str = ""

class FamilySpec(BaseModel):
    id: str
    category: Literal["WallType", "DoorType", "WindowType", "SlabType", "RoofType", "StairType", "Generic"]
    name: str
    types: List[FamilyTypeSpec] = Field(default_factory=list)

# ---- Elements (minimal) ----

class WallSpec(BaseModel):
    id: str
    level_id: str
    x1: float
    y1: float
    x2: float
    y2: float
    height_m: float
    thickness_m: float
    material_id: str = "MAT_GENERIC"
    type_id: str = "WT_GENERIC"
    phase_id: str = "P_NEW"

class DoorSpec(BaseModel):
    id: str
    wall_id: str
    level_id: str
    offset_m: float
    width_m: float
    height_m: float
    thickness_m: float = 0.04
    frame_m: float = 0.06
    material_id: str = "MAT_GENERIC"
    type_id: str = "DT_GENERIC"
    phase_id: str = "P_NEW"
    # door orientation (future: swing)
    hand: Literal["L", "R"] = "L"
    swing: Literal["IN", "OUT"] = "IN"

class WindowSpec(BaseModel):
    id: str
    wall_id: str
    level_id: str
    offset_m: float
    sill_m: float
    width_m: float
    height_m: float
    thickness_m: float = 0.04
    frame_m: float = 0.06
    material_id: str = "MAT_GENERIC"
    type_id: str = "WINT_GENERIC"
    phase_id: str = "P_NEW"

class SlabSpec(BaseModel):
    id: str
    level_id: str
    polygon: List[Tuple[float, float]]
    thickness_m: float
    material_id: str = "MAT_CONCRETE"
    type_id: str = "SLT_GENERIC"
    phase_id: str = "P_NEW"

    @model_validator(mode="after")
    def _check_polygon(self):
        if len(self.polygon) < 3:
            raise ValueError("Slab polygon must have at least 3 points")
        return self

class RoofSpec(BaseModel):
    id: str
    level_id: str
    polygon: List[Tuple[float, float]]
    thickness_m: float = 0.1
    slope_deg: float = 15.0
    material_id: str = "MAT_GENERIC"
    type_id: str = "RFT_GENERIC"
    phase_id: str = "P_NEW"

class StairSpec(BaseModel):
    id: str
    base_level_id: str
    top_level_id: str
    # very minimal; future: run geometry
    width_m: float = 1.0
    riser_m: float = 0.18
    tread_m: float = 0.28
    location_xy: Tuple[float, float] = (0.0, 0.0)
    rotation_deg: float = 0.0
    material_id: str = "MAT_GENERIC"
    type_id: str = "STT_GENERIC"
    phase_id: str = "P_NEW"

class SceneSpecV1(BaseModel):
    schema: Literal["aurion.scene_spec.v1"] = "aurion.scene_spec.v1"
    id: str = Field(default_factory=lambda: uuid.uuid4().hex)
    created_at: str = Field(default_factory=utc_now_iso)

    # project metadata (keep stable!)
    project: Dict[str, Any] = Field(default_factory=lambda: {"name": "Aurion Project", "project_id": "P_LOCAL"})
    units: UnitsSpec = Field(default_factory=UnitsSpec)
    phases: List[PhaseSpec] = Field(default_factory=list)
    grids: List[GridLineSpec] = Field(default_factory=list)
    materials: List[MaterialSpec] = Field(default_factory=list)
    families: List[FamilySpec] = Field(default_factory=list)

    levels: List[LevelSpec] = Field(default_factory=list)
    rooms: List[RoomSpec] = Field(default_factory=list)

    walls: List[WallSpec] = Field(default_factory=list)
    doors: List[DoorSpec] = Field(default_factory=list)
    windows: List[WindowSpec] = Field(default_factory=list)
    slabs: List[SlabSpec] = Field(default_factory=list)
    roofs: List[RoofSpec] = Field(default_factory=list)
    stairs: List[StairSpec] = Field(default_factory=list)

    # extensible free-form (don’t break schema)
    extras: Dict[str, Any] = Field(default_factory=dict)


# -------------------------------
# Generator from Vesta storage
# -------------------------------

@dataclass
class VestaPaths:
    root: Path
    families: Path
    levels: Path
    walls: Path
    doors: Path
    windows: Path
    slabs: Path
    roofs: Path

def vesta_paths_from_env() -> VestaPaths:
    data_dir = Path(os.getenv("AURION_DATA_DIR", str(Path.cwd() / "aurion_data")))
    module_dir_name = os.getenv("VESTA_MODULE_DIR_NAME", "vesta")
    vesta = data_dir / module_dir_name
    return VestaPaths(
        root=vesta,
        families=vesta / "families.json",
        levels=vesta / "levels.json",
        walls=vesta / "walls.json",
        doors=vesta / "doors.json",
        windows=vesta / "windows.json",
        slabs=vesta / "slabs.json",
        roofs=vesta / "roofs.json",
    )

def infer_grids_from_walls(walls: List[Dict[str, Any]]) -> List[GridLineSpec]:
    if not walls:
        return []
    pts: List[Tuple[float, float]] = []
    for w in walls:
        pts.append((float(w.get("x1", 0.0)), float(w.get("y1", 0.0))))
        pts.append((float(w.get("x2", 0.0)), float(w.get("y2", 0.0))))
    x0, y0, x1, y1 = bbox_from_points(pts)
    # heuristic: 1.0m grid spacing, but clamp to max 30 lines
    spacing = 1.0
    max_lines = 30
    grids: List[GridLineSpec] = []

    def frange(a: float, b: float, step: float):
        k = 0
        x = a
        while x <= b + 1e-9:
            yield k, x
            k += 1
            x = a + k * step

    # X grids
    for idx, x in frange(round(x0), round(x1), spacing):
        if idx >= max_lines:
            break
        label = chr(ord("A") + (idx % 26)) + (str(idx // 26 + 1) if idx >= 26 else "")
        grids.append(GridLineSpec(id=f"GX{idx+1}", axis="X", coord_m=round3(x), label=label))
    # Y grids
    for idx, y in frange(round(y0), round(y1), spacing):
        if idx >= max_lines:
            break
        grids.append(GridLineSpec(id=f"GY{idx+1}", axis="Y", coord_m=round3(y), label=str(idx + 1)))
    return grids

def default_materials() -> List[MaterialSpec]:
    return [
        MaterialSpec(id="MAT_GENERIC", name="Generic", category="Generic", sinapi_code=""),
        MaterialSpec(id="MAT_CONCRETE", name="Concrete", category="Concrete", sinapi_code=""),
        MaterialSpec(id="MAT_MASONRY", name="Masonry", category="Wall", sinapi_code=""),
        MaterialSpec(id="MAT_GLASS", name="Glass", category="Window", sinapi_code=""),
        MaterialSpec(id="MAT_WOOD", name="Wood", category="Door", sinapi_code=""),
    ]

def default_phases() -> List[PhaseSpec]:
    return [
        PhaseSpec(id="P_EXISTING", name="Existing", order=0),
        PhaseSpec(id="P_NEW", name="New Construction", order=1),
    ]

def default_families() -> List[FamilySpec]:
    # minimal "Revit-like": categories + types.
    # Later: types come from Saturno catalogs (SINAPI) and/or Cloudinary assets.
    return [
        FamilySpec(
            id="F_WALL",
            category="WallType",
            name="Walls",
            types=[FamilyTypeSpec(id="WT_GENERIC", family_id="F_WALL", name="Wall - Generic", params={"composition": "Generic", "thickness_m": 0.15})],
        ),
        FamilySpec(
            id="F_DOOR",
            category="DoorType",
            name="Doors",
            types=[FamilyTypeSpec(id="DT_GENERIC", family_id="F_DOOR", name="Door - Generic", params={"width_m": 0.9, "height_m": 2.1})],
        ),
        FamilySpec(
            id="F_WINDOW",
            category="WindowType",
            name="Windows",
            types=[FamilyTypeSpec(id="WINT_GENERIC", family_id="F_WINDOW", name="Window - Generic", params={"width_m": 1.2, "height_m": 1.0, "sill_m": 1.0})],
        ),
        FamilySpec(
            id="F_SLAB",
            category="SlabType",
            name="Slabs",
            types=[FamilyTypeSpec(id="SLT_GENERIC", family_id="F_SLAB", name="Slab - Generic", params={"thickness_m": 0.12})],
        ),
        FamilySpec(
            id="F_ROOF",
            category="RoofType",
            name="Roofs",
            types=[FamilyTypeSpec(id="RFT_GENERIC", family_id="F_ROOF", name="Roof - Generic", params={"slope_deg": 15.0, "thickness_m": 0.10})],
        ),
        FamilySpec(
            id="F_STAIR",
            category="StairType",
            name="Stairs",
            types=[FamilyTypeSpec(id="STT_GENERIC", family_id="F_STAIR", name="Stair - Generic", params={"width_m": 1.0, "riser_m": 0.18, "tread_m": 0.28})],
        ),
    ]

def infer_rooms(levels: List[Dict[str, Any]], slabs: List[Dict[str, Any]], walls: List[Dict[str, Any]]) -> List[RoomSpec]:
    rooms: List[RoomSpec] = []

    # primary: each slab polygon becomes 1 room (early stage)
    for s in slabs:
        level_id = str(s.get("level_id", "L1"))
        poly = [(float(x), float(y)) for (x, y) in (s.get("polygon") or [])]
        if len(poly) >= 3:
            rooms.append(RoomSpec(
                id=f"R_{s.get('id','S')}",
                level_id=level_id,
                name=f"Room ({level_id})",
                boundary=[(round3(x), round3(y)) for x, y in poly],
                height_m=2.7,
                phase_id="P_NEW",
                tags=["auto_from_slab"],
            ))

    if rooms:
        return rooms

    # fallback heuristic: if walls on a level form a rectangle, create a room from bbox
    by_level: Dict[str, List[Dict[str, Any]]] = {}
    for w in walls:
        by_level.setdefault(str(w.get("level_id","L1")), []).append(w)

    for lvl in levels:
        lid = str(lvl.get("id","L1"))
        ws = by_level.get(lid, [])
        if not ws:
            continue
        pts: List[Tuple[float, float]] = []
        for w in ws:
            pts.append((float(w.get("x1", 0.0)), float(w.get("y1", 0.0))))
            pts.append((float(w.get("x2", 0.0)), float(w.get("y2", 0.0))))
        x0, y0, x1, y1 = bbox_from_points(pts)
        poly = [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
        rooms.append(RoomSpec(
            id=f"R_{lid}_AUTO",
            level_id=lid,
            name=f"Room ({lid})",
            boundary=[(round3(x), round3(y)) for x, y in poly],
            height_m=2.7,
            phase_id="P_NEW",
            tags=["auto_from_walls_bbox"],
        ))

    return rooms

def build_scene_spec_from_storage(vp: VestaPaths) -> SceneSpecV1:
    levels = read_json_list(vp.levels)
    walls = read_json_list(vp.walls)
    doors = read_json_list(vp.doors)
    windows = read_json_list(vp.windows)
    slabs = read_json_list(vp.slabs)
    roofs = read_json_list(vp.roofs)

    scene = SceneSpecV1(
        project={"name": "Aurion Local Project", "project_id": "P_LOCAL", "source": "vesta_storage"},
        phases=default_phases(),
        materials=default_materials(),
        families=default_families(),
    )

    # levels
    for lv in levels:
        scene.levels.append(LevelSpec(
            id=str(lv.get("id")),
            name=str(lv.get("name", lv.get("id"))),
            elevation_m=float(lv.get("elevation_m", 0.0)),
        ))

    # elements
    for w in walls:
        scene.walls.append(WallSpec(
            id=str(w.get("id")),
            level_id=str(w.get("level_id")),
            x1=float(w.get("x1", 0.0)),
            y1=float(w.get("y1", 0.0)),
            x2=float(w.get("x2", 0.0)),
            y2=float(w.get("y2", 0.0)),
            height_m=float(w.get("height_m", 2.8)),
            thickness_m=float(w.get("thickness_m", 0.15)),
            material_id="MAT_MASONRY" if str(w.get("material","")).lower() in ("masonry","alvenaria") else "MAT_GENERIC",
            type_id=str(w.get("type_id", "WT_GENERIC")),
            phase_id=str(w.get("phase_id", "P_NEW")),
        ))

    # Vesta stores door/window with computed level_id; accept either
    for d in doors:
        scene.doors.append(DoorSpec(
            id=str(d.get("id")),
            wall_id=str(d.get("wall_id")),
            level_id=str(d.get("level_id", "")) or _infer_level_from_wall(scene.walls, str(d.get("wall_id"))),
            offset_m=float(d.get("offset_m", 0.0)),
            width_m=float(d.get("width_m", 0.9)),
            height_m=float(d.get("height_m", 2.1)),
            thickness_m=float(d.get("thickness_m", 0.04)),
            frame_m=float(d.get("frame_m", 0.06)),
            material_id=str(d.get("material_id", "MAT_GENERIC")),
            type_id=str(d.get("type_id", "DT_GENERIC")),
            phase_id=str(d.get("phase_id", "P_NEW")),
            hand=str(d.get("hand","L")),
            swing=str(d.get("swing","IN")),
        ))

    for win in windows:
        scene.windows.append(WindowSpec(
            id=str(win.get("id")),
            wall_id=str(win.get("wall_id")),
            level_id=str(win.get("level_id", "")) or _infer_level_from_wall(scene.walls, str(win.get("wall_id"))),
            offset_m=float(win.get("offset_m", 0.0)),
            sill_m=float(win.get("sill_m", 1.0)),
            width_m=float(win.get("width_m", 1.2)),
            height_m=float(win.get("height_m", 1.0)),
            thickness_m=float(win.get("thickness_m", 0.04)),
            frame_m=float(win.get("frame_m", 0.06)),
            material_id=str(win.get("material_id", "MAT_GLASS")),
            type_id=str(win.get("type_id", "WINT_GENERIC")),
            phase_id=str(win.get("phase_id", "P_NEW")),
        ))

    for s in slabs:
        poly = [(float(x), float(y)) for (x, y) in (s.get("polygon") or [])]
        if len(poly) < 3:
            continue
        scene.slabs.append(SlabSpec(
            id=str(s.get("id")),
            level_id=str(s.get("level_id")),
            polygon=[(round3(x), round3(y)) for x, y in poly],
            thickness_m=float(s.get("thickness_m", 0.12)),
            material_id="MAT_CONCRETE",
            type_id=str(s.get("type_id","SLT_GENERIC")),
            phase_id=str(s.get("phase_id","P_NEW")),
        ))

    for r in roofs:
        poly = [(float(x), float(y)) for (x, y) in (r.get("polygon") or [])]
        if len(poly) < 3:
            continue
        scene.roofs.append(RoofSpec(
            id=str(r.get("id")),
            level_id=str(r.get("level_id")),
            polygon=[(round3(x), round3(y)) for x, y in poly],
            thickness_m=float(r.get("thickness_m", 0.10)),
            slope_deg=float(r.get("slope_deg", 15.0)),
            material_id=str(r.get("material_id","MAT_GENERIC")),
            type_id=str(r.get("type_id","RFT_GENERIC")),
            phase_id=str(r.get("phase_id","P_NEW")),
        ))

    # grids
    scene.grids = infer_grids_from_walls(walls)

    # rooms (spaces)
    scene.rooms = infer_rooms(levels, slabs, walls)

    # extras: computed metrics (quick)
    scene.extras["computed"] = _compute_scene_metrics(scene)

    return scene

def _infer_level_from_wall(walls: List[WallSpec], wall_id: str) -> str:
    for w in walls:
        if w.id == wall_id:
            return w.level_id
    return "L1"

def _compute_scene_metrics(scene: SceneSpecV1) -> Dict[str, Any]:
    # early summary so Saturno can start consuming even without GLB/IFC
    wall_area = 0.0
    wall_vol = 0.0
    for w in scene.walls:
        # approximate: length * height
        length = ((w.x2 - w.x1) ** 2 + (w.y2 - w.y1) ** 2) ** 0.5
        wall_area += length * w.height_m
        wall_vol += length * w.height_m * w.thickness_m

    slab_area = 0.0
    slab_vol = 0.0
    for s in scene.slabs:
        a = poly_area_xy(s.polygon)
        slab_area += a
        slab_vol += a * s.thickness_m

    room_area = 0.0
    for r in scene.rooms:
        room_area += poly_area_xy(r.boundary)

    return {
        "counts": {
            "levels": len(scene.levels),
            "walls": len(scene.walls),
            "doors": len(scene.doors),
            "windows": len(scene.windows),
            "slabs": len(scene.slabs),
            "roofs": len(scene.roofs),
            "rooms": len(scene.rooms),
            "grids": len(scene.grids),
            "phases": len(scene.phases),
        },
        "quantities": {
            "wall_area_m2": round3(wall_area),
            "wall_volume_m3": round3(wall_vol),
            "slab_area_m2": round3(slab_area),
            "slab_volume_m3": round3(slab_vol),
            "room_area_m2": round3(room_area),
        },
        "notes": [
            "Quantities are early approximations suitable for Saturno bootstrap.",
            "Rooms are inferred from slabs (preferred) or wall bbox (fallback).",
            "Grids are inferred from extents with 1m spacing (heuristic).",
        ],
    }

def main() -> int:
    vp = vesta_paths_from_env()
    out_dir = Path(os.getenv("VESTA_OUT_DIR", "out"))
    out_dir.mkdir(parents=True, exist_ok=True)

    if not vp.root.exists():
        print(f"[ERR] Vesta root not found: {vp.root}")
        print("      Set AURION_DATA_DIR correctly (it must contain /vesta/*.json).")
        return 2

    scene = build_scene_spec_from_storage(vp)

    # validate strongly (already validated by Pydantic), but keep explicit
    try:
        SceneSpecV1.model_validate(scene.model_dump())
    except ValidationError as e:
        print("[ERR] SceneSpec validation failed:")
        print(e)
        return 3

    compact = out_dir / "scene_spec_v1.json"
    pretty = out_dir / "scene_spec_v1.pretty.json"
    compact.write_text(json.dumps(scene.model_dump(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    pretty.write_text(json.dumps(scene.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")

    print("[OK] SceneSpec v1 written:")
    print(f"  - {compact.resolve()}")
    print(f"  - {pretty.resolve()}")
    print("[INFO] Metrics:", json.dumps(scene.extras.get("computed", {}), ensure_ascii=False))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

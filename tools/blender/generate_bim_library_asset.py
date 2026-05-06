from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy


def _argv_after_double_dash() -> list[str]:
    if "--" not in sys.argv:
        return []
    index = sys.argv.index("--")
    return sys.argv[index + 1 :]


def _load_spec() -> tuple[dict, Path]:
    args = _argv_after_double_dash()
    if len(args) != 2:
        raise SystemExit("Usage: blender -b -P generate_bim_library_asset.py -- <spec.json> <out.glb>")
    spec_path = Path(args[0]).resolve()
    out_path = Path(args[1]).resolve()
    if not spec_path.exists():
        raise SystemExit(f"Spec file not found: {spec_path}")
    return json.loads(spec_path.read_text(encoding="utf-8")), out_path


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    for engine_name in ("BLENDER_EEVEE_NEXT", "BLENDER_WORKBENCH", "CYCLES"):
        try:
            scene.render.engine = engine_name
            break
        except TypeError:
            continue


def ensure_material(
    name: str,
    color: tuple[float, float, float, float],
    *,
    metallic: float = 0.0,
    roughness: float = 0.55,
    transmission: float = 0.0,
    alpha: float = 1.0,
    emission_strength: float = 0.0,
) -> bpy.types.Material:
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name=name)
        material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    if bsdf is None:
        return material
    bsdf.inputs["Base Color"].default_value = color
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    elif "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    material.blend_method = "BLEND" if alpha < 1.0 or transmission > 0.0 else "OPAQUE"
    return material


def assign_material(obj: bpy.types.Object, material: bpy.types.Material) -> None:
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)


def smooth(obj: bpy.types.Object) -> None:
    if obj.type != "MESH":
        return
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.shade_smooth()
    obj.select_set(False)


def add_bevel(obj: bpy.types.Object, width: float, segments: int) -> None:
    modifier = obj.modifiers.new(name="Bevel", type="BEVEL")
    modifier.width = width
    modifier.segments = segments
    modifier.limit_method = "ANGLE"


def add_cube(
    name: str,
    location: tuple[float, float, float],
    size_xyz: tuple[float, float, float],
    material: bpy.types.Material,
    *,
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0,
    segments: int = 2,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size_xyz[0] / 2.0, size_xyz[1] / 2.0, size_xyz[2] / 2.0)
    obj.rotation_euler = rotation
    assign_material(obj, material)
    if bevel > 0.0:
        add_bevel(obj, bevel, segments)
    return obj


def add_cylinder(
    name: str,
    location: tuple[float, float, float],
    radius: float,
    depth: float,
    material: bpy.types.Material,
    *,
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
    vertices: int = 24,
    bevel: float = 0.0,
    segments: int = 2,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices,
        radius=radius,
        depth=depth,
        location=location,
        rotation=rotation,
    )
    obj = bpy.context.active_object
    obj.name = name
    assign_material(obj, material)
    if bevel > 0.0:
        add_bevel(obj, bevel, segments)
    smooth(obj)
    return obj


def add_uv_sphere(
    name: str,
    location: tuple[float, float, float],
    radius: float,
    material: bpy.types.Material,
    *,
    segments: int = 24,
    rings: int = 12,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=segments,
        ring_count=rings,
        radius=radius,
        location=location,
    )
    obj = bpy.context.active_object
    obj.name = name
    assign_material(obj, material)
    smooth(obj)
    return obj


def add_plane(
    name: str,
    location: tuple[float, float, float],
    size_xy: tuple[float, float],
    material: bpy.types.Material,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=location)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size_xy[0] / 2.0, size_xy[1] / 2.0, 1.0)
    assign_material(obj, material)
    return obj


def profile_detail(profile: str) -> int:
    return {"proxy": 0, "full": 1, "hero": 2}.get(str(profile).strip().lower(), 1)


def create_door(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 0.9))
    height = float(dimensions.get("height", 2.1))
    thickness = float(dimensions.get("thickness", 0.05))
    frame = float(dimensions.get("frame", 0.1))

    add_cube("door_leaf", (0.0, 0.0, height / 2.0), (width, thickness, height), materials["wood"], bevel=0.003 if detail else 0.0)
    add_cube("door_frame_left", (-(width / 2.0 + frame / 2.0), 0.0, height / 2.0), (frame, 0.08, height + frame * 0.3), materials["metal"])
    add_cube("door_frame_right", ((width / 2.0 + frame / 2.0), 0.0, height / 2.0), (frame, 0.08, height + frame * 0.3), materials["metal"])
    add_cube("door_frame_top", (0.0, 0.0, height + frame / 2.0), (width + frame * 2.0, 0.08, frame), materials["metal"])
    if detail >= 1:
        panel_height = 0.62
        panel_width = width * 0.32
        offset_x = width * 0.2
        add_cube("door_panel_top", (-offset_x, thickness / 2.0 + 0.008, 1.45), (panel_width, 0.012, panel_height), materials["panel"], bevel=0.0015)
        add_cube("door_panel_bottom", (-offset_x, thickness / 2.0 + 0.008, 0.62), (panel_width, 0.012, panel_height), materials["panel"], bevel=0.0015)
        add_cylinder("door_handle", (width * 0.33, thickness / 2.0 + 0.04, 1.02), 0.012, 0.12, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=20)
    if detail >= 2:
        add_cube("door_glass_lite", (-width * 0.05, thickness / 2.0 + 0.005, 1.75), (width * 0.28, 0.01, 0.38), materials["glass"])
        for z_pos in (0.28, 1.02, 1.76):
            add_cylinder(f"door_hinge_{int(z_pos * 100)}", (-(width / 2.0 + frame * 0.18), -0.038, z_pos), 0.008, 0.09, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=14)


def create_window(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.2))
    height = float(dimensions.get("height", 1.2))
    depth = float(dimensions.get("depth", 0.12))
    frame = float(dimensions.get("frame", 0.08))

    add_cube("window_frame_left", (-(width / 2.0 - frame / 2.0), 0.0, height / 2.0), (frame, depth, height), materials["metal"])
    add_cube("window_frame_right", ((width / 2.0 - frame / 2.0), 0.0, height / 2.0), (frame, depth, height), materials["metal"])
    add_cube("window_frame_bottom", (0.0, 0.0, frame / 2.0), (width, depth, frame), materials["metal"])
    add_cube("window_frame_top", (0.0, 0.0, height - frame / 2.0), (width, depth, frame), materials["metal"])

    sash_w = (width - frame * 1.5) / 2.0
    sash_h = height - frame * 1.8
    y_offsets = (-depth * 0.15, depth * 0.15)
    x_offsets = (-(sash_w / 2.0 + frame * 0.12), sash_w / 2.0 + frame * 0.12)
    for idx, (x_pos, y_pos) in enumerate(zip(x_offsets, y_offsets), start=1):
        add_cube(f"window_sash_{idx}", (x_pos, y_pos, height / 2.0), (sash_w, frame * 0.65, sash_h), materials["metal"], bevel=0.001 if detail else 0.0)
        add_cube(f"window_glass_{idx}", (x_pos, y_pos, height / 2.0), (sash_w - frame * 0.24, 0.008, sash_h - frame * 0.24), materials["glass"])
    if detail >= 1:
        add_cube("window_sill", (0.0, depth * 0.42, -0.02), (width + 0.08, 0.18, 0.04), materials["concrete"], bevel=0.0015)
    if detail >= 2:
        add_cube("window_mullion", (0.0, 0.0, height / 2.0), (0.04, depth * 0.75, sash_h), materials["metal"])
        add_cylinder("window_handle", (x_offsets[1], depth * 0.28, height / 2.0), 0.007, 0.08, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=16)


def create_stair(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.1))
    rise = float(dimensions.get("rise", 2.8))
    run = float(dimensions.get("run", 3.6))
    steps = int(dimensions.get("steps", 14))
    tread = run / steps
    riser = rise / steps

    if detail == 0:
        add_cube("stair_proxy", (run / 2.0 - tread / 2.0, 0.0, rise / 2.0), (run, width, rise), materials["concrete"])
        return

    for index in range(steps):
        x_pos = index * tread + tread / 2.0
        z_pos = index * riser + riser / 2.0
        add_cube(f"stair_step_{index:02d}", (x_pos, 0.0, z_pos), (tread, width, riser), materials["concrete"], bevel=0.002 if detail >= 2 else 0.0)
    add_cube("stair_stringer_left", (run / 2.0 - tread / 2.0, -(width / 2.0 - 0.04), rise / 2.0), (run, 0.08, rise), materials["metal"])
    add_cube("stair_stringer_right", (run / 2.0 - tread / 2.0, width / 2.0 - 0.04, rise / 2.0), (run, 0.08, rise), materials["metal"])
    if detail >= 2:
        post_spacing = max(1, steps // 4)
        for index in range(0, steps + 1, post_spacing):
            x_pos = min(run - tread / 2.0, index * tread)
            z_pos = min(rise, index * riser) + 0.45
            for side, y_pos in (("left", -width / 2.0 + 0.04), ("right", width / 2.0 - 0.04)):
                add_cylinder(f"stair_post_{side}_{index:02d}", (x_pos, y_pos, z_pos / 2.0), 0.018, z_pos, materials["metal"], vertices=14)
        rail_length = math.sqrt(run * run + rise * rise)
        rail_angle = math.atan2(rise, run)
        for side, y_pos in (("left", -width / 2.0 + 0.04), ("right", width / 2.0 - 0.04)):
            add_cylinder(f"stair_handrail_{side}", (run / 2.0 - tread / 2.0, y_pos, rise + 0.9), 0.024, rail_length, materials["metal"], rotation=(0.0, math.radians(90) - rail_angle, 0.0), vertices=20)


def create_beam(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 6.0))
    width = float(dimensions.get("width", 0.24))
    depth = float(dimensions.get("depth", 0.45))
    if detail == 0:
        add_cube("beam_proxy", (0.0, 0.0, 0.0), (length, width, depth), materials["steel"])
        return
    flange = depth * 0.18
    web = width * 0.28
    add_cube("beam_top_flange", (0.0, 0.0, depth / 2.0 - flange / 2.0), (length, width, flange), materials["steel"], bevel=0.002 if detail >= 2 else 0.0)
    add_cube("beam_bottom_flange", (0.0, 0.0, -depth / 2.0 + flange / 2.0), (length, width, flange), materials["steel"], bevel=0.002 if detail >= 2 else 0.0)
    add_cube("beam_web", (0.0, 0.0, 0.0), (length, web, depth - flange * 2.0), materials["steel"])
    if detail >= 2:
        plate_w = width * 0.82
        for x_pos in (-length / 2.0 + 0.03, length / 2.0 - 0.03):
            add_cube(f"beam_end_plate_{'a' if x_pos < 0 else 'b'}", (x_pos, 0.0, 0.0), (0.018, plate_w, depth * 0.9), materials["steel"])


def create_column(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 0.35))
    depth = float(dimensions.get("depth", 0.35))
    height = float(dimensions.get("height", 3.2))
    if detail == 0:
        add_cube("column_proxy", (0.0, 0.0, height / 2.0), (width, depth, height), materials["concrete"])
        return
    flange = width * 0.28
    web = depth * 0.24
    add_cube("column_flange_left", (-(width / 2.0 - flange / 2.0), 0.0, height / 2.0), (flange, depth, height), materials["steel"], bevel=0.002 if detail >= 2 else 0.0)
    add_cube("column_flange_right", ((width / 2.0 - flange / 2.0), 0.0, height / 2.0), (flange, depth, height), materials["steel"], bevel=0.002 if detail >= 2 else 0.0)
    add_cube("column_web", (0.0, 0.0, height / 2.0), (web, depth * 0.42, height), materials["steel"])
    if detail >= 2:
        add_cube("column_base_plate", (0.0, 0.0, 0.02), (width * 1.3, depth * 1.3, 0.04), materials["steel"])
        for x_pos in (-width * 0.36, width * 0.36):
            for y_pos in (-depth * 0.36, depth * 0.36):
                add_cylinder(f"column_anchor_{int((x_pos + 1) * 100)}_{int((y_pos + 1) * 100)}", (x_pos, y_pos, 0.08), 0.012, 0.12, materials["steel"], vertices=12)


def create_pump(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 1.1))
    width = float(dimensions.get("width", 0.45))
    add_cube("pump_base", (0.0, 0.0, 0.05), (length, width, 0.1), materials["steel"])
    add_cylinder("pump_motor", (0.18, 0.0, 0.32), 0.14, 0.52, materials["pump"], rotation=(0.0, math.radians(90), 0.0), vertices=24 if detail >= 1 else 14)
    add_cylinder("pump_body", (-0.18, 0.0, 0.25), 0.17, 0.18, materials["pump"], vertices=22 if detail >= 1 else 12)
    add_cylinder("pump_pipe_out", (-0.05, 0.0, 0.47), 0.045, 0.25, materials["steel"], rotation=(math.radians(90), 0.0, 0.0), vertices=18)
    if detail >= 1:
        add_cube("pump_foot_front", (-0.24, 0.0, 0.12), (0.16, 0.22, 0.06), materials["steel"])
        add_cube("pump_foot_back", (0.22, 0.0, 0.12), (0.18, 0.22, 0.06), materials["steel"])
    if detail >= 2:
        add_cylinder("pump_flange", (-0.05, 0.0, 0.47), 0.07, 0.03, materials["steel"], rotation=(math.radians(90), 0.0, 0.0), vertices=20)
        for index, x_pos in enumerate((0.04, 0.12, 0.20, 0.28)):
            add_cube(f"pump_fin_{index}", (x_pos, 0.0, 0.32), (0.02, 0.26, 0.16), materials["steel"])


def create_light(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 1.4))
    width = float(dimensions.get("width", 0.14))
    height = float(dimensions.get("height", 0.08))
    add_cube("light_housing", (0.0, 0.0, 0.0), (length, width, height), materials["metal"], bevel=0.002 if detail >= 1 else 0.0)
    add_cube("light_diffuser", (0.0, 0.0, -height * 0.1), (length * 0.92, width * 0.7, height * 0.45), materials["glass"])
    if detail >= 1:
        add_cube("light_mount", (0.0, 0.0, height * 0.45), (length * 0.28, width * 0.32, height * 0.18), materials["metal"])
    if detail >= 2:
        for x_pos in (-length * 0.28, length * 0.28):
            add_cylinder(f"light_hanger_{'a' if x_pos < 0 else 'b'}", (x_pos, 0.0, 0.32), 0.008, 0.5, materials["metal"], vertices=12)
        add_cube("light_canopy", (0.0, 0.0, 0.58), (0.22, 0.12, 0.03), materials["metal"])


def create_outlet(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 0.12))
    height = float(dimensions.get("height", 0.08))
    depth = float(dimensions.get("depth", 0.018))
    add_cube("outlet_plate", (0.0, 0.0, height / 2.0), (width, depth, height), materials["ceramic"], bevel=0.0015 if detail >= 1 else 0.0)
    for x_pos in (-0.025, 0.025):
        add_cylinder(f"outlet_socket_{'a' if x_pos < 0 else 'b'}", (x_pos, depth / 2.0 + 0.004, height / 2.0), 0.007, 0.012, materials["dark"], rotation=(math.radians(90), 0.0, 0.0), vertices=18)
    if detail >= 1:
        add_cylinder("outlet_ground", (0.0, depth / 2.0 + 0.004, height * 0.32), 0.006, 0.012, materials["dark"], rotation=(math.radians(90), 0.0, 0.0), vertices=18)
    if detail >= 2:
        for x_pos in (-0.042, 0.042):
            add_cylinder(f"outlet_screw_{'a' if x_pos < 0 else 'b'}", (x_pos, depth / 2.0 + 0.002, height / 2.0), 0.004, 0.008, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=14)


def create_panel(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 0.6))
    depth = float(dimensions.get("depth", 0.16))
    height = float(dimensions.get("height", 0.9))
    add_cube("panel_body", (0.0, 0.0, height / 2.0), (width, depth, height), materials["metal"], bevel=0.002 if detail >= 1 else 0.0)
    add_cube("panel_door", (0.0, depth / 2.0 + 0.008, height / 2.0), (width * 0.96, 0.012, height * 0.96), materials["metal"], bevel=0.0015 if detail >= 1 else 0.0)
    if detail >= 1:
        for index in range(5):
            z_pos = height * 0.18 + index * height * 0.13
            add_cube(f"panel_breaker_{index}", (0.0, depth * 0.25, z_pos), (width * 0.56, 0.05, 0.05), materials["dark"])
        add_cube("panel_display", (0.0, depth * 0.27, height * 0.83), (width * 0.24, 0.03, 0.08), materials["glass"])
    if detail >= 2:
        add_cylinder("panel_handle", (width * 0.34, depth / 2.0 + 0.02, height * 0.52), 0.01, 0.14, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=16)
        add_cube("panel_nameplate", (0.0, depth / 2.0 + 0.013, height * 0.93), (width * 0.32, 0.01, 0.04), materials["ceramic"])


def create_pipe(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 2.4))
    diameter = float(dimensions.get("diameter", max(float(dimensions.get("width", 0.032)), 0.032)))
    add_cylinder("pipe_run", (0.0, 0.0, 0.0), diameter / 2.0, length, materials["water"], rotation=(0.0, math.radians(90), 0.0), vertices=28 if detail >= 1 else 18)
    if detail >= 1:
        for x_pos in (-length * 0.28, length * 0.28):
            add_cylinder(f"pipe_collar_{'a' if x_pos < 0 else 'b'}", (x_pos, 0.0, 0.0), diameter * 0.62, diameter * 0.25, materials["metal"], rotation=(0.0, math.radians(90), 0.0), vertices=22)
    if detail >= 2:
        add_cylinder("pipe_socket_mid", (0.0, 0.0, 0.0), diameter * 0.62, diameter * 0.42, materials["steel"], rotation=(0.0, math.radians(90), 0.0), vertices=22)


def create_conduit(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 2.4))
    diameter = float(dimensions.get("diameter", max(float(dimensions.get("width", 0.025)), 0.025)))
    add_cylinder("conduit_run", (0.0, 0.0, 0.0), diameter / 2.0, length, materials["ceramic"], rotation=(0.0, math.radians(90), 0.0), vertices=24 if detail >= 1 else 16)
    if detail >= 1:
        for x_pos in (-length * 0.22, 0.0, length * 0.22):
            add_cube(f"conduit_clip_{int((x_pos + 2.0) * 100)}", (x_pos, 0.0, -diameter * 0.6), (0.03, diameter * 1.5, 0.02), materials["metal"])


def create_fitting(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    diameter = float(dimensions.get("diameter", max(float(dimensions.get("width", 0.04)), 0.04)))
    leg = float(dimensions.get("length", 0.24))
    add_cylinder("fitting_leg_x", (leg * 0.25, 0.0, 0.0), diameter / 2.0, leg, materials["water"], rotation=(0.0, math.radians(90), 0.0), vertices=24 if detail >= 1 else 16)
    add_cylinder("fitting_leg_z", (0.0, 0.0, leg * 0.25), diameter / 2.0, leg, materials["water"], vertices=24 if detail >= 1 else 16)
    add_uv_sphere("fitting_joint", (0.0, 0.0, 0.0), diameter * 0.62, materials["steel"], segments=20 if detail >= 1 else 14, rings=12 if detail >= 1 else 8)
    if detail >= 2:
        add_cylinder("fitting_ring_x", (leg * 0.42, 0.0, 0.0), diameter * 0.62, diameter * 0.25, materials["metal"], rotation=(0.0, math.radians(90), 0.0), vertices=18)
        add_cylinder("fitting_ring_z", (0.0, 0.0, leg * 0.42), diameter * 0.62, diameter * 0.25, materials["metal"], vertices=18)


def create_wall(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 4.0))
    thickness = float(dimensions.get("thickness", 0.14))
    height = float(dimensions.get("height", 2.8))
    add_cube("wall_core", (0.0, 0.0, height / 2.0), (length, thickness, height), materials["concrete"], bevel=0.0015 if detail >= 1 else 0.0)
    if detail >= 1:
        finish = max(0.008, thickness * 0.08)
        add_cube("wall_finish_front", (0.0, thickness / 2.0 + finish / 2.0, height / 2.0), (length * 0.98, finish, height * 0.98), materials["ceramic"])
        add_cube("wall_finish_back", (0.0, -(thickness / 2.0 + finish / 2.0), height / 2.0), (length * 0.98, finish, height * 0.98), materials["ceramic"])
    if detail >= 2:
        add_cube("wall_baseboard", (0.0, thickness / 2.0 + 0.012, 0.06), (length * 0.95, 0.012, 0.12), materials["wood"])
        add_cube("wall_coping", (0.0, 0.0, height + 0.02), (length * 0.98, thickness * 0.82, 0.04), materials["concrete"])


def create_slab(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 4.0))
    width = float(dimensions.get("width", 4.0))
    thickness = float(dimensions.get("thickness", 0.12))
    add_cube("slab_body", (0.0, 0.0, thickness / 2.0), (length, width, thickness), materials["concrete"], bevel=0.0015 if detail >= 1 else 0.0)
    if detail >= 1:
        add_cube("slab_finish", (0.0, 0.0, thickness + 0.01), (length * 0.96, width * 0.96, 0.02), materials["ceramic"])
    if detail >= 2:
        add_cube("slab_drop_panel", (0.0, 0.0, thickness * 0.65), (length * 0.32, width * 0.32, thickness * 0.3), materials["steel"])


def create_roof(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 6.0))
    width = float(dimensions.get("width", 4.5))
    thickness = float(dimensions.get("thickness", 0.08))
    ridge = float(dimensions.get("height", 0.8))
    add_cube("roof_leaf_left", (0.0, -width * 0.16, ridge + thickness * 0.5), (length, width * 0.5, thickness), materials["wood"], bevel=0.001 if detail >= 1 else 0.0)
    add_cube("roof_leaf_right", (0.0, width * 0.16, ridge + thickness * 0.5), (length, width * 0.5, thickness), materials["wood"], bevel=0.001 if detail >= 1 else 0.0)
    add_cube("roof_ridge", (0.0, 0.0, ridge + thickness), (length * 0.92, 0.12, 0.06), materials["metal"])
    if detail >= 1:
        add_cube("roof_eave_front", (0.0, -(width / 2.0 + 0.05), ridge * 0.55), (length * 1.02, 0.08, 0.08), materials["metal"])
        add_cube("roof_eave_back", (0.0, width / 2.0 + 0.05, ridge * 0.55), (length * 1.02, 0.08, 0.08), materials["metal"])
    if detail >= 2:
        for x_pos in (-length * 0.28, 0.0, length * 0.28):
            add_cube(f"roof_purlin_{int((x_pos + 5.0) * 100)}", (x_pos, 0.0, ridge * 0.5), (0.08, width * 0.74, 0.05), materials["steel"])


def create_foundation(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.2))
    depth = float(dimensions.get("depth", 1.2))
    height = float(dimensions.get("height", 0.55))
    add_cube("foundation_footing", (0.0, 0.0, height / 2.0), (width, depth, height), materials["concrete"], bevel=0.0015 if detail >= 1 else 0.0)
    if detail >= 1:
        add_cube("foundation_pedestal", (0.0, 0.0, height + 0.18), (width * 0.42, depth * 0.42, 0.36), materials["concrete"])
    if detail >= 2:
        for x_pos in (-width * 0.18, width * 0.18):
            for y_pos in (-depth * 0.18, depth * 0.18):
                add_cylinder(f"foundation_dowel_{int((x_pos + 1) * 100)}_{int((y_pos + 1) * 100)}", (x_pos, y_pos, height + 0.18), 0.012, 0.28, materials["steel"], vertices=12)


def create_pool(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    length = float(dimensions.get("length", 6.0))
    width = float(dimensions.get("width", 3.0))
    depth = float(dimensions.get("depth", 1.5))
    wall = float(dimensions.get("wall", 0.18))
    add_cube("pool_floor", (0.0, 0.0, wall / 2.0), (length, width, wall), materials["concrete"])
    add_cube("pool_wall_left", (-(length / 2.0 - wall / 2.0), 0.0, depth / 2.0), (wall, width, depth), materials["concrete"])
    add_cube("pool_wall_right", ((length / 2.0 - wall / 2.0), 0.0, depth / 2.0), (wall, width, depth), materials["concrete"])
    add_cube("pool_wall_front", (0.0, -(width / 2.0 - wall / 2.0), depth / 2.0), (length, wall, depth), materials["concrete"])
    add_cube("pool_wall_back", (0.0, width / 2.0 - wall / 2.0, depth / 2.0), (length, wall, depth), materials["concrete"])
    if detail >= 1:
        add_plane("pool_water", (0.0, 0.0, depth - 0.18), (length - wall * 1.5, width - wall * 1.5), materials["water"])
    if detail >= 2:
        for side, y_pos in (("left", -width * 0.18), ("right", width * 0.18)):
            add_cylinder(f"pool_ladder_{side}_rail", (length / 2.0 - 0.25, y_pos, depth + 0.28), 0.022, 1.1, materials["metal"], vertices=18)
        for z_pos in (0.9, 1.15, 1.4):
            add_cylinder(f"pool_ladder_rung_{int(z_pos * 100)}", (length / 2.0 - 0.25, 0.0, z_pos), 0.016, 0.42, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=14)


def create_chair(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 0.52))
    depth = float(dimensions.get("depth", 0.56))
    seat_h = float(dimensions.get("seat_height", 0.46))
    add_cube("chair_seat", (0.0, 0.0, seat_h), (width, depth * 0.88, 0.06), materials["fabric"], bevel=0.003 if detail >= 1 else 0.0)
    add_cube("chair_back", (0.0, -depth * 0.34, 0.9), (width * 0.9, 0.06, 0.7), materials["fabric"], bevel=0.003 if detail >= 1 else 0.0)
    for x_pos in (-width * 0.38, width * 0.38):
        for y_pos in (-depth * 0.28, depth * 0.28):
            add_cube(f"chair_leg_{int((x_pos + 1) * 100)}_{int((y_pos + 1) * 100)}", (x_pos, y_pos, seat_h / 2.0), (0.05, 0.05, seat_h), materials["wood"])
    if detail >= 1:
        add_cube("chair_support", (0.0, 0.0, seat_h - 0.08), (width * 0.46, depth * 0.46, 0.06), materials["metal"])
    if detail >= 2:
        for side, x_pos in (("left", -width / 2.0), ("right", width / 2.0)):
            add_cube(f"chair_arm_{side}", (x_pos, 0.0, 0.7), (0.05, depth * 0.76, 0.04), materials["metal"])


def create_toilet(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 0.38))
    depth = float(dimensions.get("depth", 0.68))
    height = float(dimensions.get("height", 0.78))
    add_cube("toilet_pedestal", (0.0, 0.04, 0.2), (width * 0.55, depth * 0.42, 0.4), materials["ceramic"], bevel=0.004 if detail >= 1 else 0.0)
    add_uv_sphere("toilet_bowl", (0.0, -0.08, 0.42), width * 0.42, materials["ceramic"], segments=24 if detail >= 2 else 18, rings=14 if detail >= 2 else 10)
    add_cube("toilet_tank", (0.0, depth * 0.18, height - 0.18), (width, depth * 0.24, 0.36), materials["ceramic"], bevel=0.004 if detail >= 1 else 0.0)
    if detail >= 1:
        add_cube("toilet_seat", (0.0, -0.08, 0.5), (width * 0.72, depth * 0.52, 0.03), materials["ceramic"])
    if detail >= 2:
        add_cylinder("toilet_flush", (0.0, depth * 0.31, height - 0.12), 0.018, 0.04, materials["metal"], vertices=18)
        add_cylinder("toilet_pipe", (0.0, depth * 0.05, height - 0.02), 0.012, 0.18, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=14)


def create_basin(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 0.44))
    depth = float(dimensions.get("depth", 0.4))
    height = float(dimensions.get("height", 0.9))
    add_cube("basin_pedestal", (0.0, 0.0, height * 0.42), (width * 0.22, depth * 0.22, height * 0.84), materials["ceramic"], bevel=0.003 if detail >= 1 else 0.0)
    add_uv_sphere("basin_bowl", (0.0, 0.0, height), width * 0.36, materials["ceramic"], segments=22 if detail >= 2 else 16, rings=12 if detail >= 2 else 10)
    if detail >= 1:
        add_cylinder("basin_tap", (0.0, depth * 0.12, height + 0.08), 0.014, 0.18, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=18)


def create_sink(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 0.6))
    depth = float(dimensions.get("depth", 0.5))
    height = float(dimensions.get("height", 0.16))
    add_cube("sink_counter", (0.0, 0.0, height / 2.0), (width, depth, height), materials["concrete"], bevel=0.002 if detail >= 1 else 0.0)
    add_uv_sphere("sink_bowl", (0.0, 0.0, height * 0.5), min(width, depth) * 0.28, materials["ceramic"], segments=22 if detail >= 2 else 16, rings=12 if detail >= 2 else 8)
    if detail >= 1:
        add_cylinder("sink_faucet", (0.0, depth * 0.18, height + 0.12), 0.014, 0.22, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=18)


def create_table(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.6))
    depth = float(dimensions.get("depth", 0.8))
    height = float(dimensions.get("height", 0.75))
    add_cube("table_top", (0.0, 0.0, height), (width, depth, 0.06), materials["wood"], bevel=0.002 if detail >= 1 else 0.0)
    for x_pos in (-width * 0.42, width * 0.42):
        for y_pos in (-depth * 0.32, depth * 0.32):
            add_cube(f"table_leg_{int((x_pos + 2) * 100)}_{int((y_pos + 2) * 100)}", (x_pos, y_pos, height / 2.0), (0.05, 0.05, height), materials["metal"])
    if detail >= 2:
        add_cube("table_cable_box", (0.0, 0.0, height - 0.08), (width * 0.18, depth * 0.16, 0.08), materials["dark"])


def create_shelf(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.2))
    depth = float(dimensions.get("depth", 0.36))
    height = float(dimensions.get("height", 2.1))
    add_cube("shelf_side_left", (-(width / 2.0 - 0.03), 0.0, height / 2.0), (0.06, depth, height), materials["wood"])
    add_cube("shelf_side_right", ((width / 2.0 - 0.03), 0.0, height / 2.0), (0.06, depth, height), materials["wood"])
    for index in range(4):
        z_pos = 0.18 + index * (height - 0.24) / 3.0
        add_cube(f"shelf_board_{index}", (0.0, 0.0, z_pos), (width - 0.08, depth, 0.04), materials["wood"], bevel=0.001 if detail >= 1 else 0.0)
    if detail >= 2:
        add_cube("shelf_back", (0.0, -depth / 2.0 + 0.01, height / 2.0), (width - 0.06, 0.02, height - 0.06), materials["panel"])


def create_sofa(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.9))
    depth = float(dimensions.get("depth", 0.88))
    height = float(dimensions.get("height", 0.86))
    seat_h = height * 0.44
    add_cube("sofa_base", (0.0, 0.0, seat_h), (width, depth, seat_h * 0.9), materials["fabric"], bevel=0.004 if detail >= 1 else 0.0)
    add_cube("sofa_back", (0.0, -depth * 0.34, height * 0.74), (width, 0.12, height * 0.52), materials["fabric"], bevel=0.004 if detail >= 1 else 0.0)
    add_cube("sofa_arm_left", (-(width / 2.0 - 0.08), 0.0, height * 0.56), (0.16, depth * 0.84, height * 0.58), materials["fabric"])
    add_cube("sofa_arm_right", ((width / 2.0 - 0.08), 0.0, height * 0.56), (0.16, depth * 0.84, height * 0.58), materials["fabric"])
    if detail >= 2:
        for x_pos in (-width * 0.22, 0.0, width * 0.22):
            add_cube(f"sofa_cushion_{int((x_pos + 2) * 100)}", (x_pos, 0.06, seat_h * 1.18), (width * 0.28, depth * 0.42, 0.14), materials["panel"], bevel=0.004)


def create_cabinet(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.2))
    depth = float(dimensions.get("depth", 0.6))
    height = float(dimensions.get("height", 0.9))
    add_cube("cabinet_body", (0.0, 0.0, height / 2.0), (width, depth, height), materials["wood"], bevel=0.002 if detail >= 1 else 0.0)
    add_cube("cabinet_door_left", (-(width * 0.25), depth / 2.0 + 0.006, height / 2.0), (width * 0.46, 0.012, height * 0.92), materials["panel"])
    add_cube("cabinet_door_right", (width * 0.25, depth / 2.0 + 0.006, height / 2.0), (width * 0.46, 0.012, height * 0.92), materials["panel"])
    if detail >= 1:
        add_cube("cabinet_top", (0.0, 0.0, height + 0.02), (width * 1.02, depth * 1.02, 0.04), materials["concrete"])
    if detail >= 2:
        add_cylinder("cabinet_handle_left", (-(width * 0.12), depth / 2.0 + 0.02, height * 0.52), 0.008, 0.12, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=16)
        add_cylinder("cabinet_handle_right", (width * 0.12, depth / 2.0 + 0.02, height * 0.52), 0.008, 0.12, materials["metal"], rotation=(math.radians(90), 0.0, 0.0), vertices=16)


def create_workstation(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    create_table(materials, detail, dimensions)
    width = float(dimensions.get("width", 1.6))
    depth = float(dimensions.get("depth", 0.8))
    add_cube("workstation_monitor", (0.0, -depth * 0.12, 1.08), (width * 0.28, 0.04, 0.42), materials["dark"])
    add_cube("workstation_stand", (0.0, -depth * 0.12, 0.9), (0.05, 0.05, 0.26), materials["metal"])
    if detail >= 1:
        add_cube("workstation_drawer", (width * 0.28, 0.0, 0.42), (0.34, depth * 0.52, 0.68), materials["panel"], bevel=0.002 if detail >= 2 else 0.0)


def create_tree(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 2.2))
    height = float(dimensions.get("height", 4.8))
    add_cylinder("tree_trunk", (0.0, 0.0, height * 0.22), max(width * 0.07, 0.08), height * 0.44, materials["wood"], vertices=18 if detail >= 1 else 12)
    add_uv_sphere("tree_canopy_main", (0.0, 0.0, height * 0.72), width * 0.42, materials["leaf"], segments=22 if detail >= 2 else 16, rings=12 if detail >= 2 else 8)
    if detail >= 1:
        add_uv_sphere("tree_canopy_side_a", (-width * 0.16, 0.0, height * 0.6), width * 0.24, materials["leaf"], segments=18, rings=10)
        add_uv_sphere("tree_canopy_side_b", (width * 0.18, 0.0, height * 0.62), width * 0.22, materials["leaf"], segments=18, rings=10)


def create_shrub(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.2))
    height = float(dimensions.get("height", 0.9))
    add_uv_sphere("shrub_core", (0.0, 0.0, height * 0.48), width * 0.42, materials["leaf"], segments=18 if detail >= 1 else 14, rings=10 if detail >= 1 else 8)
    if detail >= 1:
        add_uv_sphere("shrub_side_a", (-width * 0.18, 0.0, height * 0.34), width * 0.22, materials["leaf"], segments=16, rings=8)
        add_uv_sphere("shrub_side_b", (width * 0.2, 0.0, height * 0.36), width * 0.22, materials["leaf"], segments=16, rings=8)


def create_grass(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.0))
    depth = float(dimensions.get("depth", 1.0))
    add_plane("grass_patch", (0.0, 0.0, 0.0), (width, depth), materials["leaf"])
    if detail >= 1:
        for x_pos, y_pos in ((-0.2, -0.16), (0.16, -0.08), (-0.08, 0.14), (0.22, 0.18)):
            add_cube(f"grass_blade_{int((x_pos + 1) * 100)}_{int((y_pos + 1) * 100)}", (x_pos * width, y_pos * depth, 0.08), (0.02, 0.02, 0.16), materials["leaf"])


def create_deck(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 2.4))
    depth = float(dimensions.get("depth", 2.4))
    thickness = float(dimensions.get("thickness", 0.12))
    add_cube("deck_platform", (0.0, 0.0, thickness * 0.5), (width, depth, thickness), materials["wood"], bevel=0.002 if detail >= 1 else 0.0)
    for x_pos in (-width * 0.34, width * 0.34):
        add_cube(f"deck_joist_{int((x_pos + 2) * 100)}", (x_pos, 0.0, thickness * 0.22), (0.08, depth, thickness * 0.44), materials["dark"])
    if detail >= 1:
        for board_index in range(5):
            y_pos = -depth * 0.4 + board_index * depth * 0.2
            add_cube(f"deck_board_{board_index}", (0.0, y_pos, thickness * 0.62), (width * 0.96, depth * 0.12, thickness * 0.22), materials["wood"])


def create_pergola(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 3.0))
    depth = float(dimensions.get("depth", 2.4))
    height = float(dimensions.get("height", 2.8))
    post_size = max(min(width, depth) * 0.08, 0.1)
    for x_pos in (-width * 0.44, width * 0.44):
        for y_pos in (-depth * 0.44, depth * 0.44):
            add_cube(f"pergola_post_{int((x_pos + 4) * 100)}_{int((y_pos + 4) * 100)}", (x_pos, y_pos, height * 0.5), (post_size, post_size, height), materials["wood"])
    add_cube("pergola_beam_front", (0.0, depth * 0.45, height - 0.08), (width, 0.1, 0.16), materials["wood"])
    add_cube("pergola_beam_back", (0.0, -depth * 0.45, height - 0.08), (width, 0.1, 0.16), materials["wood"])
    if detail >= 1:
        for index in range(6):
            x_pos = -width * 0.42 + index * width * 0.168
            add_cube(f"pergola_slat_{index}", (x_pos, 0.0, height), (0.08, depth * 0.96, 0.08), materials["panel"])


def create_bench(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.6))
    depth = float(dimensions.get("depth", 0.56))
    height = float(dimensions.get("height", 0.82))
    seat_h = height * 0.52
    add_cube("bench_seat", (0.0, 0.0, seat_h), (width, depth * 0.46, 0.08), materials["wood"], bevel=0.002 if detail >= 1 else 0.0)
    add_cube("bench_back", (0.0, -depth * 0.18, height * 0.84), (width, 0.08, height * 0.42), materials["wood"])
    for x_pos in (-width * 0.36, width * 0.36):
        add_cube(f"bench_leg_{int((x_pos + 3) * 100)}", (x_pos, 0.0, seat_h * 0.48), (0.08, depth * 0.4, seat_h * 0.96), materials["metal"])


def create_planter(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.0))
    depth = float(dimensions.get("depth", 1.0))
    height = float(dimensions.get("height", 0.72))
    wall = max(min(width, depth) * 0.08, 0.05)
    add_cube("planter_shell", (0.0, 0.0, height * 0.5), (width, depth, height), materials["concrete"], bevel=0.002 if detail >= 1 else 0.0)
    add_cube("planter_void", (0.0, 0.0, height * 0.58), (width - wall * 2.0, depth - wall * 2.0, height * 0.72), materials["dark"])
    add_uv_sphere("planter_shrub", (0.0, 0.0, height + width * 0.22), width * 0.28, materials["leaf"], segments=18 if detail >= 1 else 14, rings=10 if detail >= 1 else 8)


def create_bollard_light(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    diameter = float(dimensions.get("diameter", 0.18))
    height = float(dimensions.get("height", 1.0))
    add_cylinder("bollard_body", (0.0, 0.0, height * 0.5), diameter * 0.5, height, materials["steel"], vertices=20 if detail >= 1 else 14)
    add_cylinder("bollard_cap", (0.0, 0.0, height + 0.06), diameter * 0.58, 0.12, materials["light"], vertices=20 if detail >= 1 else 14)


def create_playground(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 2.4))
    depth = float(dimensions.get("depth", 1.8))
    height = float(dimensions.get("height", 2.2))
    add_cube("play_tower", (0.0, 0.0, height * 0.5), (width * 0.42, depth * 0.42, height), materials["panel"], bevel=0.003 if detail >= 1 else 0.0)
    add_cube("play_slide_top", (width * 0.18, 0.0, height * 0.72), (width * 0.34, depth * 0.18, 0.08), materials["metal"])
    add_cube("play_slide_ramp", (width * 0.42, 0.0, height * 0.34), (width * 0.78, depth * 0.16, 0.08), materials["metal"], rotation=(0.0, math.radians(-28), 0.0))
    for x_pos in (-width * 0.14, width * 0.14):
        for y_pos in (-depth * 0.14, depth * 0.14):
            add_cube(f"play_post_{int((x_pos + 3) * 100)}_{int((y_pos + 3) * 100)}", (x_pos, y_pos, height * 0.5), (0.08, 0.08, height), materials["wood"])


def create_water_mirror(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 3.2))
    depth = float(dimensions.get("depth", 2.4))
    height = float(dimensions.get("height", 0.28))
    add_cube("water_mirror_shell", (0.0, 0.0, height * 0.5), (width, depth, height), materials["concrete"])
    add_plane("water_mirror_plane", (0.0, 0.0, height - 0.02), (width * 0.92, depth * 0.92), materials["water"])


def create_fountain(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 2.4))
    depth = float(dimensions.get("depth", 2.4))
    height = float(dimensions.get("height", 1.4))
    add_cube("fountain_basin", (0.0, 0.0, 0.16), (width, depth, 0.32), materials["concrete"])
    add_cylinder("fountain_column", (0.0, 0.0, height * 0.45), max(width, depth) * 0.08, height * 0.9, materials["stone"] if "stone" in materials else materials["concrete"], vertices=18 if detail >= 1 else 12)
    add_plane("fountain_water", (0.0, 0.0, 0.24), (width * 0.88, depth * 0.88), materials["water"])
    if detail >= 1:
        add_cylinder("fountain_jet", (0.0, 0.0, height + 0.18), 0.03, 0.36, materials["water"], vertices=12)


def create_pool_edge(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 3.4))
    depth = float(dimensions.get("depth", 1.4))
    thickness = float(dimensions.get("thickness", 0.08))
    add_cube("pool_edge_band", (0.0, 0.0, thickness * 0.5), (width, depth, thickness), materials["ceramic"], bevel=0.001 if detail >= 1 else 0.0)
    add_cube("pool_edge_shadow", (0.0, 0.0, thickness * 0.16), (width * 0.86, depth * 0.72, thickness * 0.22), materials["dark"])


def create_sidewalk(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 4.0))
    depth = float(dimensions.get("depth", 2.0))
    thickness = float(dimensions.get("thickness", 0.12))
    add_cube("sidewalk_base", (0.0, 0.0, thickness * 0.5), (width, depth, thickness), materials["concrete"])
    if detail >= 1:
        for index in range(5):
            x_pos = -width * 0.4 + index * width * 0.2
            add_cube(f"sidewalk_joint_{index}", (x_pos, 0.0, thickness * 0.58), (0.02, depth * 0.92, 0.01), materials["dark"])


def create_terrain_stair(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.8))
    depth = float(dimensions.get("depth", 3.6))
    height = float(dimensions.get("height", 1.2))
    steps = max(3, int(dimensions.get("steps", 6)))
    tread = depth / steps
    riser = height / steps
    for index in range(steps):
        y_pos = -depth * 0.5 + tread * index + tread * 0.5
        z_pos = riser * index + riser * 0.5
        add_cube(f"terrain_stair_step_{index}", (0.0, y_pos, z_pos), (width, tread, riser), materials["concrete"], bevel=0.001 if detail >= 1 else 0.0)
    if detail >= 1:
        add_cube("terrain_stair_wall_left", (-(width * 0.5 + 0.08), 0.0, height * 0.5), (0.12, depth, height), materials["stone"])
        add_cube("terrain_stair_wall_right", ((width * 0.5 + 0.08), 0.0, height * 0.5), (0.12, depth, height), materials["stone"])


def create_fence(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 3.2))
    height = float(dimensions.get("height", 1.8))
    post_size = 0.08
    for x_pos in (-width * 0.46, width * 0.46):
        add_cube(f"fence_post_{int((x_pos + 4) * 100)}", (x_pos, 0.0, height * 0.5), (post_size, post_size, height), materials["metal"])
    for z_pos in (height * 0.3, height * 0.62):
        add_cube(f"fence_rail_{int(z_pos * 100)}", (0.0, 0.0, z_pos), (width, 0.05, 0.05), materials["metal"])
    if detail >= 1:
        for index in range(6):
            x_pos = -width * 0.38 + index * width * 0.152
            add_cube(f"fence_pick_{index}", (x_pos, 0.0, height * 0.46), (0.04, 0.03, height * 0.86), materials["steel"])


def create_kiosk(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 3.0))
    depth = float(dimensions.get("depth", 2.4))
    height = float(dimensions.get("height", 2.8))
    add_cube("kiosk_floor", (0.0, 0.0, 0.06), (width, depth, 0.12), materials["wood"])
    for x_pos in (-width * 0.42, width * 0.42):
        for y_pos in (-depth * 0.42, depth * 0.42):
            add_cube(f"kiosk_post_{int((x_pos + 4) * 100)}_{int((y_pos + 4) * 100)}", (x_pos, y_pos, height * 0.5), (0.1, 0.1, height), materials["wood"])
    add_cube("kiosk_counter", (0.0, depth * 0.28, 1.05), (width * 0.88, 0.34, 0.9), materials["panel"])
    add_cube("kiosk_roof", (0.0, 0.0, height + 0.12), (width * 1.14, depth * 1.14, 0.14), materials["metal"])
    if detail >= 1:
        add_cube("kiosk_back_panel", (0.0, -depth * 0.42, height * 0.58), (width * 0.82, 0.04, height * 0.8), materials["panel"])


def create_footbridge(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 4.2))
    depth = float(dimensions.get("depth", 1.6))
    height = float(dimensions.get("height", 0.26))
    add_cube("footbridge_deck", (0.0, 0.0, height * 0.5), (width, depth, height), materials["wood"], bevel=0.002 if detail >= 1 else 0.0)
    for y_pos in (-depth * 0.42, depth * 0.42):
        add_cube(f"footbridge_rail_{int((y_pos + 3) * 100)}", (0.0, y_pos, 1.0), (width, 0.05, 0.08), materials["metal"])
        for x_pos in (-width * 0.42, -width * 0.16, width * 0.16, width * 0.42):
            add_cube(f"footbridge_post_{int((x_pos + 5) * 100)}_{int((y_pos + 3) * 100)}", (x_pos, y_pos, 0.55), (0.04, 0.04, 1.1), materials["metal"])


def create_bleacher(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 3.6))
    depth = float(dimensions.get("depth", 2.6))
    height = float(dimensions.get("height", 1.5))
    steps = max(3, int(dimensions.get("steps", 4)))
    tread = depth / steps
    riser = height / steps
    for index in range(steps):
        y_pos = -depth * 0.5 + tread * index + tread * 0.5
        z_pos = riser * index + riser * 0.5
        add_cube(f"bleacher_step_{index}", (0.0, y_pos, z_pos), (width, tread, riser), materials["concrete"])
    if detail >= 1:
        add_cube("bleacher_guard", (0.0, depth * 0.5, height + 0.08), (width, 0.05, 0.16), materials["metal"])


def create_drainage_channel(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 3.6))
    depth = float(dimensions.get("depth", 0.4))
    height = float(dimensions.get("height", 0.22))
    add_cube("drainage_shell", (0.0, 0.0, height * 0.5), (width, depth, height), materials["concrete"])
    add_cube("drainage_void", (0.0, 0.0, height * 0.58), (width * 0.94, depth * 0.42, height * 0.52), materials["dark"])
    if detail >= 1:
        for index in range(7):
            x_pos = -width * 0.42 + index * width * 0.14
            add_cube(f"drainage_grate_{index}", (x_pos, 0.0, height + 0.01), (0.03, depth * 0.88, 0.02), materials["steel"])


def create_sign(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    width = float(dimensions.get("width", 1.1))
    depth = float(dimensions.get("depth", 0.08))
    height = float(dimensions.get("height", 2.2))
    add_cube("sign_post", (0.0, 0.0, height * 0.42), (0.08, 0.08, height * 0.84), materials["metal"])
    add_cube("sign_board", (0.0, depth * 0.5, height * 0.8), (width, depth, height * 0.28), materials["panel"], bevel=0.002 if detail >= 1 else 0.0)
    if detail >= 1:
        add_cube("sign_frame", (0.0, depth * 0.56, height * 0.8), (width * 1.04, 0.02, height * 0.32), materials["metal"])


def create_streetlight(materials: dict[str, bpy.types.Material], detail: int, dimensions: dict) -> None:
    height = float(dimensions.get("height", 4.8))
    add_cylinder("streetlight_pole", (0.0, 0.0, height * 0.5), 0.08, height, materials["steel"], vertices=18 if detail >= 1 else 12)
    add_cube("streetlight_arm", (0.28, 0.0, height - 0.22), (0.56, 0.06, 0.06), materials["metal"])
    add_cube("streetlight_head", (0.58, 0.0, height - 0.28), (0.24, 0.14, 0.08), materials["light"])
    if detail >= 1:
        add_cube("streetlight_base", (0.0, 0.0, 0.06), (0.24, 0.24, 0.12), materials["concrete"])


GENERATORS = {
    "door": create_door,
    "window": create_window,
    "stair": create_stair,
    "wall": create_wall,
    "slab": create_slab,
    "roof": create_roof,
    "foundation": create_foundation,
    "beam": create_beam,
    "column": create_column,
    "pump": create_pump,
    "pipe": create_pipe,
    "conduit": create_conduit,
    "fitting": create_fitting,
    "light": create_light,
    "outlet": create_outlet,
    "panel": create_panel,
    "pool": create_pool,
    "chair": create_chair,
    "table": create_table,
    "shelf": create_shelf,
    "sofa": create_sofa,
    "cabinet": create_cabinet,
    "workstation": create_workstation,
    "toilet": create_toilet,
    "basin": create_basin,
    "sink": create_sink,
    "tree": create_tree,
    "shrub": create_shrub,
    "grass": create_grass,
    "deck": create_deck,
    "pergola": create_pergola,
    "bench": create_bench,
    "planter": create_planter,
    "bollard_light": create_bollard_light,
    "playground": create_playground,
    "water_mirror": create_water_mirror,
    "fountain": create_fountain,
    "pool_edge": create_pool_edge,
    "sidewalk": create_sidewalk,
    "terrain_stair": create_terrain_stair,
    "fence": create_fence,
    "kiosk": create_kiosk,
    "footbridge": create_footbridge,
    "bleacher": create_bleacher,
    "drainage_channel": create_drainage_channel,
    "sign": create_sign,
    "streetlight": create_streetlight,
}


def build_materials(profile: str) -> dict[str, bpy.types.Material]:
    is_hero = profile == "hero"
    is_full = profile in {"full", "hero"}
    return {
        "wood": ensure_material("AurionWood", (0.44, 0.24, 0.12, 1.0), roughness=0.58),
        "panel": ensure_material("AurionPanel", (0.78, 0.64, 0.46, 1.0), roughness=0.52),
        "metal": ensure_material("AurionMetal", (0.58, 0.60, 0.64, 1.0), metallic=0.85, roughness=0.28 if is_hero else 0.35),
        "steel": ensure_material("AurionSteel", (0.34, 0.38, 0.42, 1.0), metallic=0.92, roughness=0.24 if is_full else 0.3),
        "glass": ensure_material("AurionGlass", (0.72, 0.88, 0.96, 1.0), roughness=0.08, transmission=0.86, alpha=0.35),
        "concrete": ensure_material("AurionConcrete", (0.70, 0.70, 0.68, 1.0), roughness=0.88),
        "water": ensure_material("AurionWater", (0.18, 0.48, 0.72, 1.0), roughness=0.06, transmission=0.65, alpha=0.5),
        "pump": ensure_material("AurionPump", (0.14, 0.34, 0.66, 1.0), metallic=0.25, roughness=0.45),
        "fabric": ensure_material("AurionFabric", (0.18, 0.28, 0.44, 1.0), roughness=0.72),
        "leaf": ensure_material("AurionLeaf", (0.19, 0.46, 0.24, 1.0), roughness=0.82),
        "ceramic": ensure_material("AurionCeramic", (0.94, 0.95, 0.97, 1.0), roughness=0.22),
        "dark": ensure_material("AurionDark", (0.08, 0.08, 0.09, 1.0), roughness=0.5),
        "stone": ensure_material("AurionStone", (0.62, 0.62, 0.58, 1.0), roughness=0.88),
        "light": ensure_material("AurionLight", (0.98, 0.92, 0.68, 1.0), roughness=0.18, emission_strength=2.8 if is_full else 1.8),
    }


def main() -> None:
    spec, out_path = _load_spec()
    reset_scene()
    profile = str(spec.get("profile") or "full").strip().lower()
    asset_type = str(spec.get("asset_type") or "").strip().lower()
    dimensions = spec.get("dimensions") or {}
    generator = GENERATORS.get(asset_type)
    if generator is None:
        raise SystemExit(f"Unsupported asset type: {asset_type}")
    generator(build_materials(profile), profile_detail(profile), dimensions)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_apply=True,
    )
    print(f"Exported {spec.get('asset_id')} [{profile}] -> {out_path}")


if __name__ == "__main__":
    main()

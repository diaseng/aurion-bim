import bpy
import os
import json
from pathlib import Path

OUT_GLB = os.environ.get("AURION_OUT_GLB", "")
SPEC_PATH = os.environ.get("AURION_SPEC_PATH", "")

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def create_param_door(params):
    # mm -> m
    w = float(params.get("width_mm", 800)) / 1000.0
    h = float(params.get("height_mm", 2100)) / 1000.0
    leaf_t = float(params.get("leaf_thickness_mm", 35)) / 1000.0
    frame_t = float(params.get("frame_thickness_mm", 90)) / 1000.0

    # Door leaf (a simple box)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, h/2))
    leaf = bpy.context.active_object
    leaf.name = "DoorLeaf"
    leaf.scale = (w/2, leaf_t/2, h/2)

    # Frame (simple U frame with 3 boxes)
    side_w = frame_t
    side_t = frame_t
    # left
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-(w/2 - side_w/2), 0, h/2))
    left = bpy.context.active_object
    left.name = "FrameLeft"
    left.scale = (side_w/2, side_t/2, h/2)
    # right
    bpy.ops.mesh.primitive_cube_add(size=1, location=((w/2 - side_w/2), 0, h/2))
    right = bpy.context.active_object
    right.name = "FrameRight"
    right.scale = (side_w/2, side_t/2, h/2)
    # top
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, h - side_w/2))
    top = bpy.context.active_object
    top.name = "FrameTop"
    top.scale = (w/2, side_t/2, side_w/2)

def export_glb(out_path: str):
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=out_path, export_format='GLB')

def main():
    if not OUT_GLB:
        raise SystemExit("Missing env AURION_OUT_GLB")

    reset_scene()

    spec = {}
    if SPEC_PATH and Path(SPEC_PATH).exists():
        try:
            spec = json.loads(Path(SPEC_PATH).read_text(encoding="utf-8"))
        except Exception:
            spec = {}

    params = spec.get("params", {}) if isinstance(spec.get("params"), dict) else {}
    create_param_door(params)

    export_glb(OUT_GLB)
    print("Exported:", OUT_GLB)

main()

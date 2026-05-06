
import bpy, json, os, math
from pathlib import Path

spec = os.environ.get("AURION_SPEC_PATH", "")
out_glb = os.environ.get("AURION_OUT_GLB", "")
params = {}
if spec and Path(spec).exists():
    params = json.loads(Path(spec).read_text(encoding="utf-8")).get("params", {{}})

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def create_door():
    w = params.get("width_mm", 900)/1000
    h = params.get("height_mm", 2100)/1000
    leaf_t = params.get("leaf_thickness_mm", 35)/1000
    frame_t = params.get("frame_thickness_mm", 90)/1000
    # door leaf
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,h/2))
    leaf = bpy.context.active_object
    leaf.scale = (w/2, leaf_t/2, h/2)
    # frame
    sw = frame_t; st = frame_t
    # left
    bpy.ops.mesh.primitive_cube_add(size=1, location=(-(w/2 - sw/2), 0, h/2))
    left = bpy.context.active_object; left.scale = (sw/2, st/2, h/2)
    # right
    bpy.ops.mesh.primitive_cube_add(size=1, location=((w/2 - sw/2), 0, h/2))
    right = bpy.context.active_object; right.scale = (sw/2, st/2, h/2)
    # top
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, h - sw/2))
    top = bpy.context.active_object; top.scale = (w/2, st/2, sw/2)

def create_window():
    w = params.get("width_mm", 1200)/1000
    h = params.get("height_mm", 1300)/1000
    t = params.get("thickness_mm", 100)/1000
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,h/2))
    win = bpy.context.active_object
    win.scale = (w/2, t/2, h/2)

def create_wall():
    l = params.get("length_mm", 4000)/1000
    h = params.get("height_mm", 2800)/1000
    t = params.get("thickness_mm", 150)/1000
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0,0,h/2))
    wall = bpy.context.active_object
    wall.scale = (l/2, t/2, h/2)

reset()
# detectar tipo pela presença de campos
if "leaf_thickness_mm" in params:
    create_door()
elif "thickness_mm" in params and "height_mm" in params and "length_mm" in params:
    create_wall()
else:
    create_window()

# exportar
Path(out_glb).parent.mkdir(parents=True, exist_ok=True)
bpy.ops.export_scene.gltf(filepath=out_glb, export_format='GLB')
print("Exportado:", out_glb)

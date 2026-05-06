from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any, Dict, Tuple

def _blender_exe() -> str:
    exe = os.getenv("BLENDER_EXE", "").strip()
    if exe and Path(exe).exists():
        return exe
    # fallback: procurar no PATH
    from shutil import which
    w = which("blender")
    if w:
        return w
    raise RuntimeError("Nao encontrei blender.exe. Defina BLENDER_EXE ou instale Blender e coloque no PATH.")

def _worker_script_path(out_dir: Path) -> Path:
    # script temporário para rodar dentro do Blender
    return out_dir / "_abim_vesta_worker.py"

def _write_worker_script(path: Path) -> None:
    path.write_text(r"""
import bpy
import json
import sys
from math import radians

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def add_basic_material(name, rgba):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = 0.55
    return mat

def ensure_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col

def make_box(name, size_xyz, loc_xyz, mat=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_xyz)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = (size_xyz[0]/2, size_xyz[1]/2, size_xyz[2]/2)
    if mat:
        if obj.data.materials:
            obj.data.materials[0] = mat
        else:
            obj.data.materials.append(mat)
    return obj

def build_door(params):
    # Unidade: metros
    w = float(params.get("width", 0.90))
    h = float(params.get("height", 2.10))
    t = float(params.get("thickness", 0.04))
    frame = float(params.get("frame", 0.05))
    col = ensure_collection("Vesta")

    mat_panel = add_basic_material("DoorPanel", (0.35,0.28,0.22,1))
    mat_frame = add_basic_material("DoorFrame", (0.20,0.20,0.20,1))

    # painel
    panel = make_box("DoorPanel", (w, t, h), (0, 0, h/2), mat_panel)
    col.objects.link(panel); bpy.context.scene.collection.objects.unlink(panel)

    # marco (simples): 2 montantes + travessa superior
    side_l = make_box("FrameLeft", (frame, t, h), (-w/2+frame/2, 0, h/2), mat_frame)
    side_r = make_box("FrameRight", (frame, t, h), (w/2-frame/2, 0, h/2), mat_frame)
    top = make_box("FrameTop", (w, t, frame), (0, 0, h-frame/2), mat_frame)
    for o in (side_l, side_r, top):
        col.objects.link(o); bpy.context.scene.collection.objects.unlink(o)

def build_window(params):
    w = float(params.get("width", 1.20))
    h = float(params.get("height", 1.20))
    t = float(params.get("thickness", 0.10))
    frame = float(params.get("frame", 0.06))
    col = ensure_collection("Vesta")

    mat_glass = add_basic_material("Glass", (0.6,0.8,1.0,0.25))
    mat_frame = add_basic_material("WinFrame", (0.18,0.18,0.18,1))

    # vidro
    glass = make_box("GlassPane", (w-frame*2, t/3, h-frame*2), (0, 0, h/2), mat_glass)
    col.objects.link(glass); bpy.context.scene.collection.objects.unlink(glass)

    # moldura: 4 barras
    left = make_box("FrameLeft", (frame, t, h), (-w/2+frame/2, 0, h/2), mat_frame)
    right = make_box("FrameRight", (frame, t, h), (w/2-frame/2, 0, h/2), mat_frame)
    bottom = make_box("FrameBottom", (w, t, frame), (0, 0, frame/2), mat_frame)
    top = make_box("FrameTop", (w, t, frame), (0, 0, h-frame/2), mat_frame)
    for o in (left, right, bottom, top):
        col.objects.link(o); bpy.context.scene.collection.objects.unlink(o)

def build_wall(params):
    length = float(params.get("length", 3.0))
    height = float(params.get("height", 2.7))
    thickness = float(params.get("thickness", 0.15))
    col = ensure_collection("Vesta")
    mat = add_basic_material("Wall", (0.55,0.55,0.55,1))
    wall = make_box("Wall", (length, thickness, height), (0, 0, height/2), mat)
    col.objects.link(wall); bpy.context.scene.collection.objects.unlink(wall)

def export_glb(out_glb):
    bpy.ops.export_scene.gltf(
        filepath=out_glb,
        export_format='GLB',
        export_apply=True,
        export_yup=True
    )

def main():
    argv = sys.argv
    if "--" not in argv:
        print("Missing args -- {json_path} {out_glb}")
        return 2
    idx = argv.index("--")
    json_path = argv[idx+1]
    out_glb = argv[idx+2]

    with open(json_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    family = payload.get("family", "Family")
    params = payload.get("params", {})

    clear_scene()

    ft = (payload.get("family_type") or "").lower()
    if "door" in ft:
        build_door(params)
    elif "window" in ft:
        build_window(params)
    elif "wall" in ft:
        build_wall(params)
    else:
        # fallback: cubo
        build_wall({"length": 1.0, "height": 1.0, "thickness": 1.0})

    export_glb(out_glb)
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
""".lstrip(), encoding="utf-8", newline="\n")

def run_blender_job(payload: Dict[str, Any], out_dir: Path) -> Tuple[Path, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "_job.json"
    glb_path = out_dir / "preview.glb"
    log_path = out_dir / "job.log"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")

    script_path = _worker_script_path(out_dir)
    _write_worker_script(script_path)

    cmd = [
        _blender_exe(),
        "-b",
        "--factory-startup",
        "--python",
        str(script_path),
        "--",
        str(json_path),
        str(glb_path)
    ]

    cp = subprocess.run(cmd, capture_output=True, text=True)
    out = (cp.stdout or "") + (cp.stderr or "")
    log_path.write_text(out, encoding="utf-8", newline="\n")

    if cp.returncode != 0 or not glb_path.exists():
        raise RuntimeError(f"Blender job failed (code={cp.returncode}). See log: {log_path}")

    return glb_path, out

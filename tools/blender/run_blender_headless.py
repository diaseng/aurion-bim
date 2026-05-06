# -*- coding: utf-8 -*-
r"""
run_blender_headless.py
Roda Blender em modo headless (-b) para gerar um preview GLB (template).
"""
from __future__ import annotations
import argparse, os, subprocess, shutil
from pathlib import Path

def find_blender() -> str:
    env = os.environ.get("BLENDER_EXE", "").strip()
    if env and Path(env).exists(): return env
    w = shutil.which("blender") or shutil.which("blender.exe")
    if w: return w
    common = [
        r"C:\Program Files\Blender Foundation\Blender\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.0\blender.exe",
        r"C:\Program Files\Blender Foundation\Blender 4.1\blender.exe",
    ]
    for p in common:
        if Path(p).exists(): return p
    raise SystemExit("Nao encontrei blender.exe. Defina BLENDER_EXE ou instale Blender e coloque no PATH.")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", default="out/blender")
    ap.add_argument("--script", default="tools/blender/blender_export_glb_template.py")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    out_dir = (root / args.out).resolve(); out_dir.mkdir(parents=True, exist_ok=True)

    blender = find_blender()
    script = (root / args.script).resolve()
    env = os.environ.copy(); env["AURION_BLENDER_OUT"] = str(out_dir)
    cmd = [blender, "-b", "-P", str(script)]
    subprocess.check_call(cmd, cwd=str(root), env=env)
    print("OK, out:", out_dir)

if __name__ == "__main__":
    main()

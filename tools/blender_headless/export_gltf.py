from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy


def _argv() -> list[str]:
    if "--" not in sys.argv:
        return []
    return sys.argv[sys.argv.index("--") + 1 :]


def _clear_scene() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def _ensure_sample_scene() -> None:
    if bpy.context.scene.objects:
        return
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, 0.0, 1.0))
    bpy.context.object.name = "AurionSampleMass"
    bpy.ops.object.light_add(type="SUN", location=(3.0, -4.0, 6.0))
    bpy.context.object.name = "AurionSampleSun"


def export_glb(output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    _ensure_sample_scene()
    bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB")


def main() -> None:
    parser = argparse.ArgumentParser(description="Export the current Blender scene as GLB.")
    parser.add_argument("--output", default="artifacts/colab/blender_headless/scene.glb")
    parser.add_argument("--clear-sample", action="store_true", help="Clear the scene before adding the sample mass.")
    args = parser.parse_args(_argv())

    if args.clear_sample:
        _clear_scene()
    export_glb(Path(args.output).resolve())


if __name__ == "__main__":
    main()

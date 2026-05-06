from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy


def _argv() -> list[str]:
    if "--" not in sys.argv:
        return []
    return sys.argv[sys.argv.index("--") + 1 :]


def _ensure_camera() -> None:
    if not bpy.context.scene.objects:
        bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0.0, 0.0, 1.0))
        bpy.context.object.name = "AurionThumbnailMass"
    bpy.ops.object.light_add(type="AREA", location=(2.0, -3.0, 5.0))
    bpy.context.object.name = "thumbnail_key_light"
    bpy.context.object.data.energy = 500
    bpy.ops.object.camera_add(location=(4.0, -5.0, 3.2), rotation=(1.1, 0.0, 0.68))
    bpy.context.scene.camera = bpy.context.object


def render_thumbnail(output: Path, width: int, height: int) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    _ensure_camera()
    bpy.context.scene.render.resolution_x = width
    bpy.context.scene.render.resolution_y = height
    bpy.context.scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a thumbnail for the current Blender scene.")
    parser.add_argument("--output", default="artifacts/colab/blender_headless/thumbnail.png")
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    args = parser.parse_args(_argv())
    render_thumbnail(Path(args.output).resolve(), args.width, args.height)


if __name__ == "__main__":
    main()

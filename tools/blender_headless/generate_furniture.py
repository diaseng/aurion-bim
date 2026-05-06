from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy


def _argv() -> list[str]:
    if "--" not in sys.argv:
        return []
    return sys.argv[sys.argv.index("--") + 1 :]


def _mat(name: str, color: tuple[float, float, float, float]):
    material = bpy.data.materials.new(name)
    material.diffuse_color = color
    return material


def _box(name: str, scale: tuple[float, float, float], location: tuple[float, float, float], material) -> None:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)


def create_chair() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()

    wood = _mat("warm_wood", (0.55, 0.36, 0.18, 1.0))
    fabric = _mat("dark_fabric", (0.08, 0.10, 0.13, 1.0))
    metal = _mat("brushed_metal", (0.62, 0.66, 0.70, 1.0))

    _box("seat", (1.2, 1.0, 0.18), (0.0, 0.0, 0.85), fabric)
    _box("back", (1.2, 0.16, 1.1), (0.0, 0.46, 1.35), fabric)
    _box("left_arm", (0.12, 0.98, 0.16), (-0.66, 0.0, 1.05), wood)
    _box("right_arm", (0.12, 0.98, 0.16), (0.66, 0.0, 1.05), wood)

    for x in (-0.48, 0.48):
        for y in (-0.34, 0.34):
            _box(f"leg_{x}_{y}", (0.10, 0.10, 0.82), (x, y, 0.41), metal)

    bpy.ops.object.light_add(type="AREA", location=(1.5, -2.5, 4.0))
    bpy.context.object.name = "preview_key_light"
    bpy.context.object.data.energy = 400


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a simple Aurion furniture GLB.")
    parser.add_argument("--output", default="artifacts/colab/blender_headless/furniture.glb")
    args = parser.parse_args(_argv())

    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    create_chair()
    bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB")


if __name__ == "__main__":
    main()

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


def create_pool() -> None:
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()

    concrete = _mat("light_concrete", (0.66, 0.68, 0.70, 1.0))
    water = _mat("pool_water", (0.05, 0.42, 0.75, 0.70))
    deck = _mat("stone_deck", (0.56, 0.52, 0.46, 1.0))

    _box("outer_shell", (7.0, 3.8, 0.35), (0.0, 0.0, 0.18), concrete)
    _box("water_surface", (6.35, 3.15, 0.05), (0.0, 0.0, 0.40), water)
    _box("deck_north", (7.8, 0.55, 0.12), (0.0, 2.15, 0.08), deck)
    _box("deck_south", (7.8, 0.55, 0.12), (0.0, -2.15, 0.08), deck)
    _box("deck_east", (0.55, 3.8, 0.12), (4.15, 0.0, 0.08), deck)
    _box("deck_west", (0.55, 3.8, 0.12), (-4.15, 0.0, 0.08), deck)

    bpy.ops.object.light_add(type="SUN", location=(2.0, -3.0, 5.0))
    bpy.context.object.name = "pool_sun"
    bpy.context.object.data.energy = 2.0


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a simple Aurion pool GLB.")
    parser.add_argument("--output", default="artifacts/colab/blender_headless/pool.glb")
    args = parser.parse_args(_argv())

    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    create_pool()
    bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB")


if __name__ == "__main__":
    main()

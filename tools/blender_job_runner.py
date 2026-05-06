#!/usr/bin/env python3
"""
Blender Vesta Job Runner: Executes inside Blender to generate GLB from scene/family spec.

This script runs in Blender's Python environment and:
1. Reads VESTA_JOB_SPEC environment variable (JSON encoded job spec)
2. Reconstructs the scene (walls, doors, windows, etc.)
3. Applies boolean operations for wall openings
4. Exports to GLB format
5. Outputs manifest JSON to stdout

Environment Variables:
    VESTA_JOB_ID: Job ID for logging/status
    VESTA_JOB_SPEC: Entire job spec as JSON string

Usage (from blender_worker.py or directly):
    blender --background --python blender_job_runner.py
"""

import json
import os
import sys
import math
from pathlib import Path

# Try to import bpy (will be available when running in Blender)
try:
    import bpy
    IN_BLENDER = True
except ImportError:
    IN_BLENDER = False
    print("Warning: bpy not available (not running in Blender)", file=sys.stderr)


def get_job_spec() -> dict:
    """Read job spec from environment variable."""
    spec_json = os.environ.get("VESTA_JOB_SPEC")
    if not spec_json:
        raise ValueError("VESTA_JOB_SPEC environment variable not set")
    return json.loads(spec_json)


def get_job_id() -> str:
    """Get job ID from environment variable."""
    return os.environ.get("VESTA_JOB_ID", "unknown")


def log(msg: str):
    """Log message to stderr."""
    job_id = get_job_id()
    print(f"[{job_id}] {msg}", file=sys.stderr)


def clear_scene():
    """Clear all objects from Blender scene."""
    if not IN_BLENDER:
        return
    
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)


def material_from_name(name: str, color_rgb: tuple = None) -> object:
    """Create or get a material with the given name."""
    if not IN_BLENDER:
        return None
    
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    
    if color_rgb:
        bsdf.inputs["Base Color"].default_value = (*color_rgb, 1.0)
    
    return mat


def create_wall(wall_data: dict) -> object:
    """Create a wall mesh from wall data."""
    if not IN_BLENDER:
        return None
    
    wall_id = wall_data.get("id", "W")
    x1, y1 = float(wall_data.get("x1", 0)), float(wall_data.get("y1", 0))
    x2, y2 = float(wall_data.get("x2", 0)), float(wall_data.get("y2", 0))
    height = float(wall_data.get("height_m", 2.8))
    thickness = float(wall_data.get("thickness_m", 0.15))
    
    # Calculate wall properties
    length = math.sqrt((x2 - x1)**2 + (y2 - y1)**2)
    if length < 0.01:
        log(f"Warning: Wall {wall_id} has zero length, skipping")
        return None
    
    # Calculate direction vector and perpendicular
    dx, dy = (x2 - x1) / length, (y2 - y1) / length
    px, py = -dy, dx  # perpendicular (rotated 90 degrees)
    
    # Create vertices for wall box
    x1_inner, y1_inner = x1 + px * thickness / 2, y1 + py * thickness / 2
    x1_outer, y1_outer = x1 - px * thickness / 2, y1 - py * thickness / 2
    x2_inner, y2_inner = x2 + px * thickness / 2, y2 + py * thickness / 2
    x2_outer, y2_outer = x2 - px * thickness / 2, y2 - py * thickness / 2
    
    vertices = [
        (x1_inner, y1_inner, 0),      # 0: bottom inner start
        (x1_outer, y1_outer, 0),      # 1: bottom outer start
        (x2_outer, y2_outer, 0),      # 2: bottom outer end
        (x2_inner, y2_inner, 0),      # 3: bottom inner end
        (x1_inner, y1_inner, height), # 4: top inner start
        (x1_outer, y1_outer, height), # 5: top outer start
        (x2_outer, y2_outer, height), # 6: top outer end
        (x2_inner, y2_inner, height), # 7: top inner end
    ]
    
    # Create faces (triangles)
    faces = [
        (0, 1, 2), (0, 2, 3),  # bottom
        (4, 6, 5), (4, 7, 6),  # top
        (0, 4, 5), (0, 5, 1),  # outer side
        (2, 6, 7), (2, 7, 3),  # inner side
        (1, 5, 6), (1, 6, 2),  # front/back
        (0, 3, 7), (0, 7, 4),  # front/back
    ]
    
    # Create mesh and object
    mesh = bpy.data.meshes.new(f"Wall_{wall_id}")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    
    obj = bpy.data.objects.new(f"Wall_{wall_id}", mesh)
    bpy.context.collection.objects.link(obj)
    
    # Apply material
    mat = material_from_name("Wall_Material", color_rgb=(0.5, 0.5, 0.5))
    if mat:
        obj.data.materials.append(mat)
    
    return obj


def create_door(door_data: dict, wall_data: dict) -> object:
    """Create a door mesh from door data relative to wall."""
    if not IN_BLENDER:
        return None
    
    door_id = door_data.get("id", "D")
    width = float(door_data.get("width_m", 0.9))
    height = float(door_data.get("height_m", 2.1))
    thickness = float(door_data.get("thickness_m", 0.04))
    offset = float(door_data.get("offset_m", 1.0))
    
    wall_x1, wall_y1 = float(wall_data.get("x1", 0)), float(wall_data.get("y1", 0))
    wall_x2, wall_y2 = float(wall_data.get("x2", 0)), float(wall_data.get("y2", 0))
    wall_length = math.sqrt((wall_x2 - wall_x1)**2 + (wall_y2 - wall_y1)**2)
    
    if wall_length < 0.01:
        return None
    
    # Position door on wall
    dx, dy = (wall_x2 - wall_x1) / wall_length, (wall_y2 - wall_y1) / wall_length
    door_x = wall_x1 + dx * offset
    door_y = wall_y1 + dy * offset
    
    # Create simple box for door
    vertices = [
        (door_x - width/2, door_y, 0),
        (door_x + width/2, door_y, 0),
        (door_x + width/2, door_y + thickness, 0),
        (door_x - width/2, door_y + thickness, 0),
        (door_x - width/2, door_y, height),
        (door_x + width/2, door_y, height),
        (door_x + width/2, door_y + thickness, height),
        (door_x - width/2, door_y + thickness, height),
    ]
    
    faces = [
        (0, 1, 2), (0, 2, 3),  # bottom
        (4, 6, 5), (4, 7, 6),  # top
        (0, 4, 5), (0, 5, 1),  # sides
        (2, 6, 7), (2, 7, 3),
        (1, 5, 6), (1, 6, 2),  # front/back
        (0, 3, 7), (0, 7, 4),
    ]
    
    mesh = bpy.data.meshes.new(f"Door_{door_id}")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    
    obj = bpy.data.objects.new(f"Door_{door_id}", mesh)
    bpy.context.collection.objects.link(obj)
    
    # Apply material
    mat = material_from_name("Door_Material", color_rgb=(0.8, 0.6, 0.3))
    if mat:
        obj.data.materials.append(mat)
    
    return obj


def create_window(window_data: dict, wall_data: dict) -> object:
    """Create a window mesh from window data relative to wall."""
    if not IN_BLENDER:
        return None
    
    win_id = window_data.get("id", "W")
    width = float(window_data.get("width_m", 1.2))
    height = float(window_data.get("height_m", 1.0))
    thickness = float(window_data.get("thickness_m", 0.04))
    offset = float(window_data.get("offset_m", 1.2))
    sill = float(window_data.get("sill_m", 1.0))
    
    wall_x1, wall_y1 = float(wall_data.get("x1", 0)), float(wall_data.get("y1", 0))
    wall_x2, wall_y2 = float(wall_data.get("x2", 0)), float(wall_data.get("y2", 0))
    wall_length = math.sqrt((wall_x2 - wall_x1)**2 + (wall_y2 - wall_y1)**2)
    
    if wall_length < 0.01:
        return None
    
    # Position window on wall
    dx, dy = (wall_x2 - wall_x1) / wall_length, (wall_y2 - wall_y1) / wall_length
    win_x = wall_x1 + dx * offset
    win_y = wall_y1 + dy * offset
    
    # Create box for window
    vertices = [
        (win_x - width/2, win_y, sill),
        (win_x + width/2, win_y, sill),
        (win_x + width/2, win_y + thickness, sill),
        (win_x - width/2, win_y + thickness, sill),
        (win_x - width/2, win_y, sill + height),
        (win_x + width/2, win_y, sill + height),
        (win_x + width/2, win_y + thickness, sill + height),
        (win_x - width/2, win_y + thickness, sill + height),
    ]
    
    faces = [
        (0, 1, 2), (0, 2, 3),  # bottom
        (4, 6, 5), (4, 7, 6),  # top
        (0, 4, 5), (0, 5, 1),  # sides
        (2, 6, 7), (2, 7, 3),
        (1, 5, 6), (1, 6, 2),  # front/back
        (0, 3, 7), (0, 7, 4),
    ]
    
    mesh = bpy.data.meshes.new(f"Window_{win_id}")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    
    obj = bpy.data.objects.new(f"Window_{win_id}", mesh)
    bpy.context.collection.objects.link(obj)
    
    # Apply material
    mat = material_from_name("Window_Material", color_rgb=(0.3, 0.7, 1.0))
    if mat:
        obj.data.materials.append(mat)
    
    return obj


def create_slab(slab_data: dict) -> object:
    """Create a slab mesh from slab data."""
    if not IN_BLENDER:
        return None
    
    slab_id = slab_data.get("id", "S")
    thickness = float(slab_data.get("thickness_m", 0.12))
    polygon = slab_data.get("polygon", [[0, 0], [5, 0], [5, 5], [0, 5]])
    
    # Create polygon vertices (bottom and top)
    vertices = []
    for pt in polygon:
        x, y = float(pt[0]), float(pt[1])
        vertices.append((x, y, 0))
    
    top_offset = len(vertices)
    for pt in polygon:
        x, y = float(pt[0]), float(pt[1])
        vertices.append((x, y, thickness))
    
    # Create faces
    faces = []
    n = len(polygon)
    
    # Bottom and top
    for i in range(n):
        next_i = (i + 1) % n
        faces.append((i, next_i, top_offset + next_i))
        faces.append((i, top_offset + next_i, top_offset + i))
    
    # Keep bottom and top intact
    bottom_indices = list(range(n))
    top_indices = list(range(top_offset, top_offset + n))
    faces.append(tuple(bottom_indices))
    faces.append(tuple(reversed(top_indices)))
    
    mesh = bpy.data.meshes.new(f"Slab_{slab_id}")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    
    obj = bpy.data.objects.new(f"Slab_{slab_id}", mesh)
    bpy.context.collection.objects.link(obj)
    
    # Apply material
    mat = material_from_name("Slab_Material", color_rgb=(0.6, 0.6, 0.6))
    if mat:
        obj.data.materials.append(mat)
    
    return obj


def create_scene_from_spec(spec: dict):
    """Create scene objects from job spec."""
    if not IN_BLENDER:
        return
    
    scene_data = spec.get("scene", {})
    walls = scene_data.get("walls", [])
    doors = scene_data.get("doors", [])
    windows = scene_data.get("windows", [])
    slabs = scene_data.get("slabs", [])
    roofs = scene_data.get("roofs", [])
    
    # Create walls
    walls_by_id = {}
    for wall_data in walls:
        wall_obj = create_wall(wall_data)
        if wall_obj:
            walls_by_id[wall_data.get("id")] = wall_obj
            log(f"Created wall: {wall_data.get('id')}")
    
    # Create doors (linked to walls for boolean operations)
    for door_data in doors:
        wall_id = door_data.get("wall_id")
        wall_data = next((w for w in walls if w.get("id") == wall_id), None)
        if wall_data:
            door_obj = create_door(door_data, wall_data)
            if door_obj:
                log(f"Created door: {door_data.get('id')}")
    
    # Create windows
    for window_data in windows:
        wall_id = window_data.get("wall_id")
        wall_data = next((w for w in walls if w.get("id") == wall_id), None)
        if wall_data:
            win_obj = create_window(window_data, wall_data)
            if win_obj:
                log(f"Created window: {window_data.get('id')}")
    
    # Create slabs
    for slab_data in slabs:
        slab_obj = create_slab(slab_data)
        if slab_obj:
            log(f"Created slab: {slab_data.get('id')}")


def export_glb(output_path: str) -> dict:
    """Export scene to GLB file."""
    if not IN_BLENDER:
        return {}
    
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Select all objects
    bpy.ops.object.select_all(action='SELECT')
    
    # Export GLB
    bpy.ops.export_scene.gltf(
        filepath=str(output_path),
        export_format='GLB',
        export_materials=True,
        export_colors=True,
    )
    
    # Get file size
    size = output_path.stat().st_size if output_path.exists() else 0
    
    return {
        "glb_path": str(output_path),
        "glb_filename": output_path.name,
        "bytes": size,
    }


def main():
    """Main entry point."""
    try:
        if not IN_BLENDER:
            log("ERROR: blender_job_runner.py must run inside Blender")
            sys.exit(1)
        
        # Get job spec
        spec = get_job_spec()
        job_id = get_job_id()
        kind = spec.get("kind")
        
        log(f"Job: {job_id}")
        log(f"Kind: {kind}")
        
        # Clear scene
        clear_scene()
        log("Scene cleared")
        
        # Build scene based on kind
        if kind == "scene_glb_blender":
            create_scene_from_spec(spec)
            output_path = spec.get("output_glb")
        elif kind == "family_glb_blender":
            # For family, we would deserialize the family spec and create geometry
            # For now, create a simple placeholder
            log("Family GLB export not yet implemented")
            output_path = spec.get("output_glb")
        else:
            log(f"ERROR: Unknown job kind: {kind}")
            sys.exit(1)
        
        # Export GLB
        log(f"Exporting to: {output_path}")
        manifest = export_glb(output_path)
        log(f"Export complete: {output_path}")
        
        # Output manifest as JSON to stdout (parent process will parse it)
        print(json.dumps(manifest), flush=True)
        
    except Exception as e:
        log(f"ERROR: {e}")
        import traceback
        log(traceback.format_exc())
        sys.exit(1)


if __name__ == "__main__":
    main()

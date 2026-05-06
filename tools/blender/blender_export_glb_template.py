import os, bpy
out_dir = os.environ.get("AURION_BLENDER_OUT", "")
if not out_dir: raise RuntimeError("AURION_BLENDER_OUT nao definido")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add(size=2, location=(0,0,1))
out_path = os.path.join(out_dir, "preview.glb")
bpy.ops.export_scene.gltf(filepath=out_path, export_format='GLB')
print("Exported:", out_path)

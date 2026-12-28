import bpy, math, os, sys, time, json
from mathutils import Vector

argv=sys.argv[sys.argv.index('--')+1:]
inp,outdir,label=argv[0],argv[1],argv[2]
os.makedirs(outdir,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
if inp.lower().endswith('.obj'):
    bpy.ops.wm.obj_import(filepath=inp)
else:
    bpy.ops.import_scene.gltf(filepath=inp)
objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not objs: raise RuntimeError('sem malha')
# bounds world
pts=[]
for o in objs:
    pts += [o.matrix_world @ Vector(c) for c in o.bound_box]
mn=Vector((min(p.x for p in pts),min(p.y for p in pts),min(p.z for p in pts)))
mx=Vector((max(p.x for p in pts),max(p.y for p in pts),max(p.z for p in pts)))
center=(mn+mx)/2; size=mx-mn; radius=max(size.length/2,0.001)
# ground + sun + world
bpy.ops.mesh.primitive_plane_add(size=radius*8,location=(center.x,center.y,mn.z-0.001))
ground=bpy.context.object
mat=bpy.data.materials.new('chao'); mat.use_nodes=True
mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.32,0.34,0.33,1)
mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.9
ground.data.materials.append(mat)
for o in objs:
    if not o.data.materials:
        m=bpy.data.materials.new('base-'+o.name); m.use_nodes=True
        m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.55,0.58,0.60,1)
        m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.55
        o.data.materials.append(m)
bpy.ops.object.light_add(type='SUN',location=center+Vector((radius,radius,radius*2)))
sun=bpy.context.object; sun.data.energy=4; sun.rotation_euler=(math.radians(50),0,math.radians(35))
world=bpy.data.worlds.new('World'); bpy.context.scene.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.62,0.72,0.82,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.7
# mesma câmera relativa nas três frentes
cam_data=bpy.data.cameras.new('Camera'); cam=bpy.data.objects.new('Camera',cam_data)
bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera=cam
cam.location=center+Vector((radius*1.7,-radius*1.7,radius*1.05))
direction=center-cam.location
cam.rotation_euler=direction.to_track_quat('-Z','Y').to_euler()
cam_data.lens=42; cam_data.clip_end=radius*30
scene=bpy.context.scene
scene.render.resolution_x=640; scene.render.resolution_y=480; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.eevee.taa_render_samples=1
scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'
results={}
def render(name,engine,samples=None):
    t=time.time(); scene.render.engine=engine
    if engine=='CYCLES':
        scene.cycles.samples=samples or 32
        scene.cycles.use_denoising=True
        try: scene.cycles.denoiser='OPENIMAGEDENOISE'
        except Exception: pass
        try:
            prefs=bpy.context.preferences.addons['cycles'].preferences
            prefs.compute_device_type='CUDA'; prefs.get_devices()
            for d in prefs.devices: d.use=True
            scene.cycles.device='GPU'
        except Exception:
            scene.cycles.device='CPU'
    scene.render.filepath=os.path.join(outdir,f'{label}-{name}.png')
    bpy.ops.render.render(write_still=True)
    results[name]={'segundos':round(time.time()-t,2),'motor':engine,'samples':samples}
render('antes-eevee','BLENDER_EEVEE_NEXT')
render("depois-cycles-oidn","CYCLES",16)
# clay: material override via view layer
clay=bpy.data.materials.new('clay'); clay.use_nodes=True
clay.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(0.82,0.82,0.82,1)
clay.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.85
ground.hide_render=True
orig=[list(o.data.materials) for o in objs]
for o in objs:
    o.data.materials.clear(); o.data.materials.append(clay)
render('clay','CYCLES',8)
for o,mats in zip(objs,orig):
    o.data.materials.clear()
    for m in mats: o.data.materials.append(m)
# depth pelo Z pass (sem chao)
scene.use_nodes=True
nt=scene.node_tree; nt.nodes.clear()
rl=nt.nodes.new('CompositorNodeRLayers')
norm=nt.nodes.new('CompositorNodeNormalize')
inv=nt.nodes.new('CompositorNodeInvert')
out=nt.nodes.new('CompositorNodeComposite')
bpy.context.view_layer.use_pass_z=True
nt.links.new(rl.outputs['Depth'],norm.inputs[0]); nt.links.new(norm.outputs[0],inv.inputs[1]); nt.links.new(inv.outputs[0],out.inputs[0])
render('depth','CYCLES',8)
meta={'label':label,'entrada':os.path.basename(inp),'objetos':len(objs),'bounds_min':list(mn),'bounds_max':list(mx),'camera':list(cam.location),'renders':results}
open(os.path.join(outdir,f'{label}-meta.json'),'w').write(json.dumps(meta,indent=2))
print('RESULT',json.dumps(meta))

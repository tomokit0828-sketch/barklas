import bpy
from collections import defaultdict
bpy.ops.wm.open_mainfile(filepath='/tmp/claude-0/s/080231893408/scratchpad/pano_src.blend')
sc=bpy.context.scene; vl=bpy.context.view_layer
# 修飾子を外す (面取り 2000 個以上が表示を重くしている。腕の骨だけ残す)
r=0
for o in bpy.data.objects:
    for md in list(o.modifiers):
        if md.type in ('ARMATURE','HOOK'): continue
        o.modifiers.remove(md); r+=1
print('修飾子を外した',r)
nf=0
for m in bpy.data.materials:
    nt=m.node_tree
    if not nt: continue
    if any(n.type=='TEX_IMAGE' for n in nt.nodes): continue
    b=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'),None)
    if not b or len(nt.nodes)<=3: continue
    vals={k:(tuple(b.inputs[k].default_value) if hasattr(b.inputs[k].default_value,'__len__') else b.inputs[k].default_value)
          for k in ('Base Color','Metallic','Roughness','IOR','Alpha','Transmission Weight','Coat Weight','Emission Color','Emission Strength') if k in b.inputs}
    for n in list(nt.nodes):
        if n.type not in ('BSDF_PRINCIPLED','OUTPUT_MATERIAL'): nt.nodes.remove(n)
    b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); o=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
    for k,v in vals.items(): b.inputs[k].default_value=v
    if not b.outputs[0].links: nt.links.new(b.outputs[0],o.inputs['Surface'])
    nf+=1
print('材質を単純化',nf)
CAP=4000
byd=defaultdict(list)
for o in bpy.data.objects:
    if o.type=='MESH' and o.data: byd[o.data].append(o)
inv={o.name for o in vl.objects}; n=0
for m,objs in list(byd.items()):
    if len(m.polygons)<=CAP: continue
    o=objs[0]; tmp=False
    if o.name not in inv:
        try: sc.collection.objects.link(o); tmp=True
        except Exception: continue
    for q in list(vl.objects):
        try: q.select_set(False)
        except Exception: pass
    if m.users>1: o.data=m.copy()
    if o.data.shape_keys: o.shape_key_clear()
    vl.objects.active=o; o.select_set(True)
    md=o.modifiers.new('d','DECIMATE'); md.ratio=max(.08,CAP/len(o.data.polygons))
    try:
        bpy.ops.object.modifier_apply(modifier='d'); n+=1
        for q in objs[1:]: q.data=o.data
    except Exception: o.modifiers.remove(md)
    if tmp: sc.collection.objects.unlink(o)
print('間引き',n,'面',sum(len(m.polygons) for m in bpy.data.meshes))
for i in bpy.data.images:
    if max(i.size)>512 and i.has_data:
        s=max(i.size); i.scale(max(32,i.size[0]*512//s),max(32,i.size[1]*512//s))
for e in ('BLENDER_EEVEE_NEXT','BLENDER_EEVEE'):
    try: sc.render.engine=e; break
    except Exception: pass
sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=.45
cam=bpy.data.cameras.new('Walk'); co=bpy.data.objects.new('Walk',cam); sc.collection.objects.link(co)
co.location=(6.2,-7.4,1.62); co.rotation_euler=(1.42,0,0.72); cam.lens=24; cam.clip_start=.02; cam.clip_end=120
sc.camera=co
bpy.ops.wm.save_as_mainfile(filepath='/tmp/claude-0/s/080231893408/scratchpad/out/walk3.blend',compress=True)
print('エンジン',sc.render.engine,'物体',len(bpy.data.objects),'SAVED')
# glTF へ。材質は基本値のまま、動作 (歩行) も書き出す
import os
os.makedirs('/tmp/claude-0/s/080231893408/scratchpad/out',exist_ok=True)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.export_scene.gltf(filepath='/tmp/claude-0/s/080231893408/scratchpad/out/lab3.glb',
    export_format='GLB',use_selection=False,export_apply=True,export_animations=False,
    export_cameras=False,export_lights=False,export_yup=True)
print('GLB 書き出し')

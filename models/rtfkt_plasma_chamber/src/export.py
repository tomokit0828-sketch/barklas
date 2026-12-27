import bpy,os
H=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=H+'/../rtfkt_plasma_chamber.blend')
for m in bpy.data.materials:      # glTFは手続きノード非対応 → 基本値に戻す
    for n in m.node_tree.nodes:
        if n.type=='BSDF_PRINCIPLED':
            for i in n.inputs:
                for l in list(i.links): m.node_tree.links.remove(l)
            n.inputs['Metallic'].default_value=m.metallic; n.inputs['Roughness'].default_value=m.roughness
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
    if o.type in('MESH','EMPTY') and o.name!='Floor': o.select_set(True)
bpy.ops.export_scene.gltf(filepath=H+'/../rtfkt_plasma_chamber.glb',use_selection=True,export_draco_mesh_compression_enable=True,export_animations=True,export_cameras=False,export_lights=False)

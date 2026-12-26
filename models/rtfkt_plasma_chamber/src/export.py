import bpy,os
H=os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.open_mainfile(filepath=H+'/../rtfkt_plasma_chamber.blend')
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects:
    if o.type in('MESH','EMPTY') and o.name!='Floor': o.select_set(True)
bpy.ops.export_scene.gltf(filepath=H+'/../rtfkt_plasma_chamber.glb',use_selection=True,export_draco_mesh_compression_enable=True,export_animations=True,export_cameras=False,export_lights=False)

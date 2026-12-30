import bpy,time,os; from mathutils import Vector as V
bpy.ops.wm.open_mainfile(filepath=os.environ['LAB'],use_scripts=False); bpy.context.view_layer.update()
K=set()
for o in bpy.data.objects:
    if o.hide_render or o.type not in('MESH','CURVE','LIGHT','FONT'): continue
    c=[o.matrix_world@V(k) for k in o.bound_box]; lo=[min(k[i] for k in c) for i in range(3)]; hi=[max(k[i] for k in c) for i in range(3)]
    if lo[0]>-3.4 and hi[0]<-1.05 and lo[1]>-1.95 and hi[1]<-.05 and lo[2]>.03: K.add(o)
for o in K: print('@',o.name,o.type,o.animation_data is not None,len(o.data.vertices) if o.type=='MESH' else o.data.energy if o.type=='LIGHT' else '',o.parent and o.parent.name)
wm={o:o.matrix_world.copy() for o in K}
for o in K:
    o.parent=None; o.matrix_world=wm[o]
bpy.data.libraries.write('pod.blend',K,compress=False)
print('@@',len(K))

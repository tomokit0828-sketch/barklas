"""追加した設備(St_/Ge_/Prop_)が、ほかの物にめり込んでいないかを全組み合わせで調べる。 overlap.py"""
import sys; sys.argv=['labview.py','x','1','1','1']
import labview,bpy,numpy as np
from mathutils.bvhtree import BVHTree
bpy.context.view_layer.update(); O=[]
for o in bpy.data.objects:
    if o.type!='MESH' or o.hide_render or not o.data.polygons: continue
    v=np.empty(len(o.data.vertices)*3,'f4'); o.data.vertices.foreach_get('co',v); M=np.array(o.matrix_world); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; O.append((o,v,v.min(0),v.max(0)))
new=lambda n:n.startswith(('St_','Ge_','Prop_','Lab_control','Lab_analysis')); T={}; tree=lambda i:T.setdefault(i,None) or T.__setitem__(i,BVHTree.FromPolygons(O[i][1].tolist(),[tuple(p.vertices) for p in O[i][0].data.polygons])) or T[i]
for i,a in enumerate(O):
    for j,b in enumerate(O):
        na,nb=new(a[0].name),new(b[0].name)
        if not na or (nb and j<=i) or (a[2]>b[3]).any() or (b[2]>a[3]).any(): continue
        h=tree(i).overlap(tree(j))
        if h: c=np.array([a[1][list(a[0].data.polygons[p].vertices)].mean(0) for p,_ in h[:4000]]); print(f'{a[0].name:24s} x {b[0].name:24s} {len(h):6d}  x{c[:,0].min():.2f}..{c[:,0].max():.2f} y{c[:,1].min():.2f}..{c[:,1].max():.2f} z{c[:,2].min():.2f}..{c[:,2].max():.2f}')
print('done')

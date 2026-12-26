"""usage: render.py CAMERA out.png [frame w h samples section]"""
import bpy,bmesh,sys,os,math
H=os.path.dirname(os.path.abspath(__file__)); a=sys.argv[1:]+['']*9
bpy.ops.wm.open_mainfile(filepath=os.path.join(H,'..','rtfkt_plasma_chamber.blend')); sc=bpy.context.scene
sc.camera=bpy.data.objects[a[0]]; sc.frame_set(int(a[2] or 1)); r=sc.render; r.resolution_x=int(a[3] or 1600); r.resolution_y=int(a[4] or 1600); sc.cycles.samples=int(a[5] or 128)
if a[6]:   # x=0 面で切断した断面モデル
    from mathutils import Vector
    m=bpy.data.materials.new('cutface'); b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value=(.75,.06,.04,1); b.inputs['Roughness'].default_value=.6
    for o in list(sc.objects):
        if o.type!='MESH' or o.name=='Floor': continue
        me=o.data.copy(); me.transform(o.matrix_world); o.parent=None; o.animation_data_clear(); o.matrix_world.identity(); o.data=me
        if o.name.startswith(('Core','ICP_glow','ICP_str')): continue
        me.materials.append(m); k=len(me.materials)-1; bm=bmesh.new(); bm.from_mesh(me)
        g=bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0.0013,0,0),plane_no=(1,0,0),clear_outer=True)
        cut={e for e in g['geom_cut'] if isinstance(e,bmesh.types.BMEdge)}; seen=set(); groups=[]
        for s in list(cut):      # 連結部品ごとに切断面を塞ぐ
            if s in seen: continue
            st=[s.verts[0]]; vs={s.verts[0]}; grp=set()
            while st:
                for e in st.pop().link_edges:
                    if e in cut: grp.add(e)
                    for w in e.verts:
                        if w not in vs: vs.add(w); st.append(w)
            seen|=grp; groups.append(list(grp))
        for ed in groups:
            q=bmesh.ops.triangle_fill(bm,use_beauty=True,use_dissolve=False,edges=ed,normal=(1,0,0))
            for f in q['geom']:
                if isinstance(f,bmesh.types.BMFace): f.material_index=k; f.smooth=False
        bm.to_mesh(me); bm.free()
r.filepath=os.path.abspath(a[1]); r.image_settings.file_format='PNG'; bpy.ops.render.render(write_still=True)

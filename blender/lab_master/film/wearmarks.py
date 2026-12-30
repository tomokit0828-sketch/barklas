# use: rubbed patches, fine scratches, finger grease and dust in the way every surface throws the light back
import bpy
CLOTH=('布','生地','コード','フォーム','Coat','coat','Cotton','Cloth','白衣','Thread','Stitch')
def apply(objs):
    seen=set(); n=0
    for o in objs:
        if o.type!='MESH': continue
        for s in o.material_slots:
            m=s.material
            if not m or m in seen or not m.node_tree: continue
            seen.add(m); t=m.node_tree; b=next((q for q in t.nodes if q.type=='BSDF_PRINCIPLED'),None)
            if not b or any(k in m.name or k in o.name for k in CLOTH) or o.name.startswith(('Mask_Cord','Cuff','Flap','Collar','Welt','Yoke','Topst','Window_B')): continue
            N=lambda k,**v:(lambda x:([setattr(x,a,c) for a,c in v.items()],x)[1])(t.nodes.new(k)); L=t.links.new; ty=lambda op,a,c=None,clamp=False:(lambda x:(L(a,x.inputs[0]) if hasattr(a,'node') else setattr(x.inputs[0],'default_value',a),(L(c,x.inputs[1]) if hasattr(c,'node') else setattr(x.inputs[1],'default_value',c)) if c is not None else 0,setattr(x,'use_clamp',clamp),x.outputs[0])[-1])(N('ShaderNodeMath',operation=op))
            tc=N('ShaderNodeTexCoord').outputs['Object']
            def noise(sc,stretch=(1,1,1),rot=(0,0,0),detail=3,dist=0): mp=N('ShaderNodeMapping'); L(tc,mp.inputs[0]); mp.inputs['Scale'].default_value=stretch; mp.inputs['Rotation'].default_value=rot; x=N('ShaderNodeTexNoise'); L(mp.outputs[0],x.inputs['Vector']); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=detail; x.inputs['Distortion'].default_value=dist; return x.outputs[0]
            smear=ty('MULTIPLY',ty('SUBTRACT',noise(26,detail=6,dist=.6),.47,True),1.5); s1=ty('MULTIPLY',ty('SUBTRACT',noise(90,(1,14,14),(.4,.7,.2),2),.66,True),5,True); s2=ty('MULTIPLY',ty('SUBTRACT',noise(70,(16,1,16),(1.1,.2,.8),2),.68,True),5,True)
            vo=N('ShaderNodeTexVoronoi'); L(tc,vo.inputs['Vector']); vo.inputs['Scale'].default_value=24; ring=ty('SINE',ty('MULTIPLY',ty('ADD',vo.outputs['Distance'],ty('MULTIPLY',noise(120),.03)),420)); pr=ty('MULTIPLY',ty('MULTIPLY',ty('LESS_THAN',vo.outputs['Distance'],.17),ty('GREATER_THAN',noise(9),.56)),ty('ADD',ty('MULTIPLY',ring,.05),.07))
            add=ty('ADD',ty('ADD',ty('SUBTRACT',smear,.02),pr),ty('MULTIPLY',ty('ADD',s1,s2),.16)); ro=b.inputs['Roughness']; src=ro.links[0].from_socket if ro.links else ro.default_value; k=.75 if 'ガラス' in m.name else 1.
            L(ty('MAXIMUM',ty('ADD',ty('MULTIPLY',add,k),src),.06,True),ro)
            h=N('ShaderNodeBump'); h.inputs['Strength'].default_value=.10; h.inputs['Distance'].default_value=.0004; L(ty('SUBTRACT',ty('MULTIPLY',noise(900,detail=2),.35),ty('ADD',s1,s2)),h.inputs['Height']); nm=b.inputs['Normal']
            if nm.links: L(nm.links[0].from_socket,h.inputs['Normal'])
            L(h.outputs[0],nm); n+=1
    return n

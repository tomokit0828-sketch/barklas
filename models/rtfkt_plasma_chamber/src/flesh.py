"""筋肉標本の質感: 線維の縞・腱・筋膜・標本液の濡れ。値は body.py が頂点に持たせた属性から"""
import bpy,numpy as np
def material():
    m=bpy.data.materials.get('flesh')
    if m: return m
    m=bpy.data.materials.new('flesh'); nt=m.node_tree; b=next(x for x in nt.nodes if x.type=='BSDF_PRINCIPLED'); N=nt.nodes.new; L=nt.links.new
    def at(n): a=N('ShaderNodeAttribute'); a.attribute_name=n; return a
    def ma(op,a,b_=0,c=None):
        x=N('ShaderNodeMath'); x.operation=op
        for i,v in enumerate((a,b_)+((c,) if c is not None else ())): x.inputs[i].default_value=v if isinstance(v,(int,float)) else 0; L(v,x.inputs[i]) if not isinstance(v,(int,float)) else 0
        return x.outputs[0]
    def mix(f,a,c):
        x=N('ShaderNodeMix'); x.data_type='RGBA'; L(f,x.inputs[0])
        for i,v in((6,a),(7,c)): L(v,x.inputs[i]) if not isinstance(v,tuple) else setattr(x.inputs[i],'default_value',v+(1,))
        return x.outputs[2]
    def noise(vec,sc,det=4,ro=.6): x=N('ShaderNodeTexNoise'); L(vec,x.inputs['Vector']); x.inputs['Scale'].default_value=sc; x.inputs['Detail'].default_value=det; x.inputs['Roughness'].default_value=ro; return x.outputs[0]
    def rng(v,a,c,p=0,q=1): x=N('ShaderNodeMapRange'); L(v,x.inputs[0]); [setattr(x.inputs[i+1],'default_value',z) for i,z in enumerate((a,c,p,q))]; return x.outputs[0]
    fib=at('fib').outputs['Vector']; ten=at('ten').outputs['Fac']; fas=at('fas').outputs['Fac']; mp=N('ShaderNodeMapping'); L(fib,mp.inputs['Vector']); mp.inputs['Scale'].default_value=(16,620,9); s1=noise(mp.outputs[0],1,3,.55); mq=N('ShaderNodeMapping'); L(fib,mq.inputs['Vector']); mq.inputs['Scale'].default_value=(9,170,9); s2=noise(mq.outputs[0],1,3,.6); tc=N('ShaderNodeTexCoord').outputs['Object']; big=noise(tc,7,5,.6); fat=noise(tc,38,6,.7)
    st=ma('ADD',ma('MULTIPLY',s1,.6),ma('MULTIPLY',s2,.4)); red=mix(rng(st,.36,.64),(.060,.008,.007),(.30,.052,.038)); red=mix(rng(big,.35,.7,0,.55),red,(.17,.045,.040))
    tn=mix(rng(st,.35,.65),(.34,.25,.18),(.62,.52,.41)); col=mix(ten,red,tn); fw=ma('MULTIPLY',rng(fas,.55,1.0),rng(fat,.38,.62,.25,.95)); col=mix(fw,col,(.42,.30,.21)); sc_=at('scar').outputs['Fac']; col=mix(ma('MULTIPLY',sc_,rng(fat,.35,.65,.35,.9)),col,(.035,.008,.010)); L(col,b.inputs['Base Color'])
    L(ma('ADD',rng(st,.3,.7,.24,.42),ma('MULTIPLY',ten,-.05)),b.inputs['Roughness']); b.inputs['Coat Weight'].default_value=.55; b.inputs['Coat Roughness'].default_value=.12; b.inputs['Specular IOR Level'].default_value=.45
    bu=N('ShaderNodeBump'); bu.inputs['Strength'].default_value=.75; bu.inputs['Distance'].default_value=.0011; L(ma('ADD',st,ma('MULTIPLY',fat,.25)),bu.inputs['Height']); L(bu.outputs[0],b.inputs['Normal']); return m
def mesh(name,d,key,coll):
    me=bpy.data.meshes.new(name); me.from_pydata(d[key].tolist(),[],d['f'].tolist()); me.shade_smooth()
    for k in('ten','fas','scar'): me.attributes.new(k,'FLOAT','POINT').data.foreach_set('value',d[k])
    me.attributes.new('fib','FLOAT_VECTOR','POINT').data.foreach_set('vector',d['fib'].ravel()); me.materials.append(material()); o=bpy.data.objects.new(name,me); coll.objects.link(o); return o

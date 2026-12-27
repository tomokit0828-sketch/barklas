"""モデリング補助(単位 mm、Blenderへは m で出力)。各プリミティブは閉じたソリッドで、体積→質量を積算する。"""
import bpy, bmesh, math, json, os
from mathutils import Matrix, Vector
from mathutils.geometry import delaunay_2d_cdt
from shapely.geometry import Polygon, Point
from shapely.prepared import prep
S=0.001
MATS={}; REG=[]          # REG: 質量台帳
RHO=dict(sus=7.93e-6,steel=7.85e-6,alu=2.70e-6,quartz=2.20e-6,copper=8.96e-6,rubber=1.3e-6,plastic=1.3e-6,none=0)

def srgb(h):
    h=h.lstrip('#'); c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)+(1,)
def mat(name,color,metal=0,rough=.4,rho='steel',emit=0,trans=0,coat=0,wear=0,alpha=1,ior=1.45):
    m=bpy.data.materials.new(name)
    if not m.node_tree: m.use_nodes=True
    nt=m.node_tree; b=next(n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'); c=srgb(color); I=b.inputs
    I['Base Color'].default_value=c; I['Metallic'].default_value=metal; I['Roughness'].default_value=rough
    I['Coat Weight'].default_value=coat; I['Transmission Weight'].default_value=trans; I['IOR'].default_value=ior; I['Alpha'].default_value=alpha
    if emit: I['Emission Color'].default_value=c; I['Emission Strength'].default_value=emit
    if wear:   # 使用感: 粗さムラ
        tc=nt.nodes.new('ShaderNodeTexCoord'); n=nt.nodes.new('ShaderNodeTexNoise'); r=nt.nodes.new('ShaderNodeMapRange')
        n.inputs['Scale'].default_value=9; n.inputs['Detail'].default_value=8; n.inputs['Roughness'].default_value=.7
        r.inputs['From Min'].default_value=.3; r.inputs['From Max'].default_value=.7
        r.inputs['To Min'].default_value=max(.03,rough-wear); r.inputs['To Max'].default_value=min(1,rough+wear)
        nt.links.new(tc.outputs['Object'],n.inputs['Vector']); nt.links.new(n.outputs[0],r.inputs['Value']); nt.links.new(r.outputs[0],I['Roughness'])
    m.diffuse_color=c; m.metallic=metal; m.roughness=rough
    MATS[name]=(m,RHO[rho]); return name

def frame(d,dist=0,o=Vector((0,0,0)),up=Vector((0,0,1))):
    """局所+Z=方向d, 局所+Y≒上"""
    z=Vector(d).normalized(); x=up.cross(z)
    x=Vector((1,0,0)) if x.length<1e-6 else x.normalized()
    y=z.cross(x); return Matrix.Translation(o+z*dist)@Matrix((x,y,z)).transposed().to_4x4()
def sph(az,lat):
    a,l=math.radians(az),math.radians(lat); return Vector((math.cos(l)*math.cos(a),math.cos(l)*math.sin(a),math.sin(l)))
T=lambda x,y,z:Matrix.Translation((x,y,z))
R=lambda deg,ax='Z':Matrix.Rotation(math.radians(deg),4,ax)

class Part:
    def __init__(s,name,coll,parent=None,mass=None,sharp=30):
        s.name,s.coll,s.parent,s.mass,s.sharp=name,coll,parent,mass,sharp
        s.v=[];s.f=[];s.m=[];s.mats=[];s.vol={}
    def add(s,vf,m,M=Matrix()):
        v,f=vf; v=[Vector(p) for p in v]; vol=0; c=Vector()
        for q in f:
            a=v[q[0]]
            for i in range(1,len(q)-1):
                t=a.dot(v[q[i]].cross(v[q[i+1]]))/6; vol+=t; c+=(a+v[q[i]]+v[q[i+1]])/4*t
        if vol<0: f=[tuple(reversed(q)) for q in f]
        if abs(vol)>1e-6:
            c=M@(c/vol); o=s.vol.setdefault(m,[0,Vector()]); o[0]+=abs(vol); o[1]+=c*abs(vol)
        if m not in s.mats: s.mats.append(m)
        k=len(s.v); s.v+=[M@p for p in v]; s.f+=[tuple(i+k for i in q) for q in f]; s.m+=[s.mats.index(m)]*len(f); return s
    def mesh(s):
        me=bpy.data.meshes.new(s.name); me.from_pydata([p*S for p in s.v],[],s.f); 
        for m in s.mats: me.materials.append(MATS[m][0])
        me.polygons.foreach_set('material_index',s.m); me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(s.sharp)); me.update(); return me
    def reg(s,M=Matrix()):
        kg=sum(o[0]*MATS[m][1] for m,o in s.vol.items()); cg=sum((o[1]*MATS[m][1] for m,o in s.vol.items()),Vector())/(kg or 1)
        REG.append([s.name,s.coll.name,s.mass if s.mass is not None else kg,list(M@cg)])
    def done(s,cut=None):
        me=s.mesh(); ob=bpy.data.objects.new(s.name,me); s.coll.objects.link(ob)
        if cut:
            cs=[]
            for c in cut:
                co=bpy.data.objects.new('cut',c.mesh()); s.coll.objects.link(co); cs.append(co)
                md=ob.modifiers.new('b','BOOLEAN'); md.object=co; md.operation='DIFFERENCE'; md.solver='EXACT'
            bpy.context.view_layer.update()
            n=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); ob.data=n; n.name=s.name
            for co in cs: d=co.data; bpy.data.objects.remove(co); bpy.data.meshes.remove(d)
            bm=bmesh.new(); bm.from_mesh(n); vol=bm.calc_volume()/S**3; bm.free()
            m=s.mats[0]; o=s.vol[m]; o[1]*=vol/o[0]; o[0]=vol
        if s.parent: ob.parent=s.parent; ob.matrix_parent_inverse=s.parent.matrix_world.inverted()
        s.reg(); return ob

# ---- プリミティブ ----
def cham(P,c):
    if not c: return P
    out=[];n=len(P)
    for i in range(n):
        a,b,d=Vector(P[i-1]),Vector(P[i]),Vector(P[(i+1)%n]); u=a-b; w=d-b
        if b.x<1e-6 or min(u.length,w.length)<2.2*c or abs(math.degrees(u.angle(w))-180)<40: out.append(tuple(b)); continue
        out+=[tuple(b+u.normalized()*c),tuple(b+w.normalized()*c)]
    return out
def rev(P,seg=64,c=1.2):
    """(r,z)閉断面の回転体"""
    P=cham(P,c); v=[];ix=[]
    for r,z in P:
        if r<1e-6: ix.append([len(v)]*seg); v.append((0,0,z))
        else: ix.append(list(range(len(v),len(v)+seg))); v+=[(r*math.cos(2*math.pi*k/seg),r*math.sin(2*math.pi*k/seg),z) for k in range(seg)]
    f=[]
    for i in range(len(P)):
        A,B=ix[i],ix[(i+1)%len(P)]
        for k in range(seg):
            q=[]
            for t in (A[k],A[(k+1)%seg],B[(k+1)%seg],B[k]):
                if t not in q: q.append(t)
            if len(q)>2: f.append(tuple(q))
    return v,f
def cyl(r,z0,z1,seg=48,c=1.2): return rev([(0,z0),(r,z0),(r,z1),(0,z1)],seg,c)
def ring(ri,ro,z0,z1,seg=64,c=1.2): return rev([(ri,z0),(ro,z0),(ro,z1),(ri,z1)],seg,c)
def torus(R0,r,z=0,seg=64,n=14): return rev([(R0+r*math.cos(2*math.pi*k/n),z+r*math.sin(2*math.pi*k/n)) for k in range(n)],seg,0)
def box(sx,sy,sz,c=2):
    bm=bmesh.new(); bmesh.ops.create_cube(bm,size=1); 
    for q in bm.verts: q.co=Vector((q.co.x*sx,q.co.y*sy,q.co.z*sz))
    if c: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=min(c,min(sx,sy,sz)*.3),segments=1,affect='EDGES',profile=.5)
    bm.verts.index_update(); r=([q.co.copy() for q in bm.verts],[tuple(q.index for q in f.verts) for f in bm.faces]); bm.free(); return r
def beam(a,b,w,h,c=2,up=Vector((0,0,1))):
    a,b=Vector(a),Vector(b); v,f=box(w,h,(b-a).length,c); M=frame(b-a,0,(a+b)/2,up); return [M@p for p in v],f
def bolt(d=8,seg=12):
    """六角穴付きボルト頭+座金 (z=0が座面)"""
    r=d*.75; h=d; s=d*.45; v,f=ring(0.01,d*1.05,0,d*.18,seg,0)
    v2,f2=rev([(0,d*.18),(r,d*.18),(r,h),(r*.93,h+d*.08),(s,h+d*.08),(s*.95,h*.45),(0,h*.45)],seg,0)
    k=len(v); return list(v)+list(v2),list(f)+[tuple(i+k for i in q) for q in f2]
def bolts(p,n,r,z,d,m='bolt',M=Matrix(),ph=0,flip=False):
    b=bolt(d)
    for i in range(n): p.add(b,m,M@R(ph+360*i/n)@T(r,0,z)@(R(180,'X') if flip else Matrix()))
def smooth(P,n=10,closed=False):
    P=[Vector(p) for p in P]; o=[]
    for i in range(len(P)-1):
        a=P[i-1] if i else P[0]*2-P[1]; b,c=P[i],P[i+1]; d=P[i+2] if i+2<len(P) else c*2-b
        for k in range(n):
            t=k/n; o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return o+[P[-1]]
def resample(P,step):
    L=[0]
    for a,b in zip(P,P[1:]): L.append(L[-1]+(b-a).length)
    n=max(2,int(L[-1]/step)); o=[];j=0
    for i in range(n+1):
        s=L[-1]*i/n
        while j<len(P)-2 and L[j+1]<s: j+=1
        o.append(P[j].lerp(P[j+1],(s-L[j])/max(1e-9,L[j+1]-L[j])))
    return o
def sweep(P,r,seg=10,rib=0):
    n=len(P); v=[];f=[]; t=(P[1]-P[0]).normalized(); x=t.orthogonal().normalized()
    for i,p in enumerate(P):
        t=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized(); x=(x-t*x.dot(t)).normalized(); y=t.cross(x); q=r-(rib if i%2 else 0)
        v+=[p+x*q*math.cos(2*math.pi*k/seg)+y*q*math.sin(2*math.pi*k/seg) for k in range(seg)]
    for i in range(n-1):
        for k in range(seg): a=i*seg+k; b=i*seg+(k+1)%seg; f.append((a,b,b+seg,a+seg))
    f+=[tuple(reversed(range(seg))),tuple(range((n-1)*seg,n*seg))]; return v,f
def helix(R0,r,z0,z1,turns,seg=10,n=28):
    N=int(turns*n); return sweep([Vector((R0*math.cos(2*math.pi*i/n),R0*math.sin(2*math.pi*i/n),z0+(z1-z0)*i/N)) for i in range(N+1)],r,seg)
def hose(p,P,r,m='hose',fit='steel_b',rib=1.1,step=4.5):
    """メッシュホース+両端の六角継手"""
    P=smooth(P,14); p.add(sweep(resample(P,step),r,12,rib),m)
    for a,b in ((P[0],P[1]),(P[-1],P[-2])):
        M=frame(b-a,0,a); p.add(cyl(r*1.7,-2,r*1.6,6,.8),fit,M); p.add(cyl(r*1.3,r*1.6,r*3.6,20,.8),fit,M)

def tri2d(poly,step,extra=True):
    """穴付き多角形の三角形分割(内部点あり)"""
    pts=[];ed=[]
    for ringc in [poly.exterior]+list(poly.interiors):
        c=list(ringc.coords)[:-1]; k=len(pts); pts+=c; ed+=[(k+i,k+(i+1)%len(c)) for i in range(len(c))]
    if step:
        x0,y0,x1,y1=poly.bounds; q=prep(poly.buffer(-step*.35)); j=0; y=y0
        while y<y1:
            x=x0+(step/2 if j%2 else 0)
            while x<x1:
                if q.contains(Point(x,y)): pts.append((x,y))
                x+=step
            y+=step*.866; j+=1
    V,_,F,*_=delaunay_2d_cdt([Vector(p) for p in pts],ed,[],0,1e-5); P=prep(poly.buffer(1e-4)); o=[]
    for t in F:
        a,b,c=(V[i] for i in t); ar=(b-a).cross(c-a)
        if abs(ar)<1e-9 or not P.contains(Point((a+b+c)/3)): continue
        o.append(tuple(t) if ar>0 else tuple(reversed(t)))
    return V,o
def plate(poly,mp,top,bot,c=0,step=25):
    """2D多角形→厚板。mp(u,v,h)で曲面へ写像, c=面取り"""
    V,F=tri2d(poly,step); cnt={}
    for t in F:
        for i in range(3): cnt[(t[i],t[(i+1)%3])]=1
    B=[e for e in cnt if (e[1],e[0]) not in cnt]; nxt={a:b for a,b in B}; prv={b:a for a,b in B}
    used=sorted({i for t in F for i in t}); id={i:k for k,i in enumerate(used)}; n=len(used); v=[];
    off={}
    for i in nxt:
        a,b,d=V[prv[i]],V[i],V[nxt[i]]; e1=(b-a).normalized(); e2=(d-b).normalized(); n1=Vector((-e1.y,e1.x)); n2=Vector((-e2.y,e2.x))
        w=n1+n2; off[i]=(w/max(.35,w.dot(n1)) if w.length>1e-6 else n1)*c
    for i in used: q=V[i]+(off.get(i,Vector((0,0)))); v.append(mp(q.x,q.y,top))
    f=[tuple(id[i] for i in t) for t in F]
    for i in used: v.append(mp(V[i].x,V[i].y,bot))
    f+=[tuple(id[i]+n for i in reversed(t)) for t in F]
    if c:
        rim={}
        for i in nxt: rim[i]=len(v); v.append(mp(V[i].x,V[i].y,top-c))
        for a,b in B: f+=[(id[b],id[a],rim[a],rim[b]),(rim[b],rim[a],id[a]+n,id[b]+n)]
    else:
        for a,b in B: f.append((id[b],id[a],id[a]+n,id[b]+n))
    return v,f
FONT=None; FONT_LOGO=None
def fontfile():
    """文字はすべて1書体(RTFKT'S DNA Black)。利用者提供のためリポジトリには含めず環境変数 FONT で渡す。無いときは Anybody"""
    return os.environ.get('FONT') or os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','Anybody-UltraExpandedBlack.ttf')
def font(): return bpy.data.fonts.load(fontfile(),check_existing=True)
def textpoly(s,h,font=None):
    """文字列→ポリゴン群(高さh, 中央揃え)"""
    cu=bpy.data.curves.new('t','FONT'); cu.body=s; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.size=h*1.35; cu.resolution_u=3
    cu.font=font or FONT or globals()['font']()
    ob=bpy.data.objects.new('t',cu); bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.update()
    me=ob.to_mesh(); r=([v.co.copy() for v in me.vertices],[tuple(p.vertices) for p in me.polygons]); ob.to_mesh_clear(); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu); return r
def text(p,s,h,m,M=None,mp=None):
    v,f=textpoly(s,h); x=[q.x for q in v]; k=min(1,.80*h*len(s)/(max(x)-min(x)+1e-6)); v=[q*k for q in v]      # 幅の広い書体なので、字数に応じた幅に収める
    v=[mp(q.x,q.y,.7) if mp else q+Vector((0,0,.4)) for q in v]; p.add((v,f),m,M or Matrix())
LOGO=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'logo.json')))
def logo(p,w,m,mp0,h0=-.6,h1=.8,sub='Industry'):
    """ロゴ+下段文字(ロゴと同幅・等倍)。全体の中心が原点に来る(高さ≒0.89w)"""
    dy=.09*w; mp=lambda u,v,h:mp0(u,v+dy,h)
    v,f=textpoly(sub,.125*w,FONT_LOGO); x0=min(q.x for q in v); x1=max(q.x for q in v); y1=max(q.y for q in v); k=w/(x1-x0)
    p.add(([mp((q.x-(x0+x1)/2)*k,(q.y-y1)*k-.400*w,h1) for q in v],f),m)
    for i,s in enumerate(LOGO['shapes']):
        g=Polygon([(x*w,y*w) for x,y in s['outer']],[[(x*w,y*w) for x,y in h] for h in s['holes']]).buffer(0)
        p.add(plate(g,mp,h1,h0,0,w*.05),m)

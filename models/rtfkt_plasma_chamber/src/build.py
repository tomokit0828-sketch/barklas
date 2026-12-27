"""RTFKT Spherical Multi-port Plasma Chamber - Blender 生成スクリプト (python build.py)"""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import bpy,random
from kit import *
import kit
OUT=os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
sc.unit_settings.system='METRIC'; sc.unit_settings.length_unit='MILLIMETERS'
fp='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
if os.path.exists(fp): kit.FONT=bpy.data.fonts.load(fp); kit.FONT.pack()
kit.FONT_LOGO=bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)),'fonts','Anybody-UltraExpandedBlack.ttf')); kit.FONT_LOGO.pack()

# ===== 設計パラメータ (mm) =====
ZC=1350; RI=500; TS=8; RP=540; TP=4        # 球心高さ / 容器内半径 / 板厚 / 外装パネル外半径 / 板厚
FL_T=30; FL_R=580; BC=557; NB=30           # 赤道フランジ 片側厚 / 外半径 / ボルト円 / 本数(M16)
NRI,NRO=100,106                             # 放射ポート管
MAST_Y=1350; LIFT=350; SWING=100            # 昇降マスト位置 / 揚程 / 旋回角
C=Vector((0,0,ZC))
UP=[-90+72*k for k in range(5)]; LO=[-54+72*k for k in range(5)]; PLAT=math.degrees(math.atan(.5))  # 正20面体頂点 26.565°

mat('white','#e9eaec',0,.27,'alu',coat=.5,wear=.10); mat('purple','#26282d',0,.34,'alu',coat=.4,wear=.08)
mat('frame','#6b6e75',.35,.38,'steel',coat=.3,wear=.12); mat('dark','#23262c',.9,.38,'steel',wear=.14); mat('jacket','#15171b',.6,.5,'alu',wear=.1)
mat('gun','#4b515b',1,.30,'alu',wear=.12); mat('sus','#b9bcc2',1,.24,'sus',wear=.12); mat('steel_b','#8d939d',1,.25,'steel',wear=.1)
mat('bolt','#a5a9b1',1,.28,'steel'); mat('gold','#b4b6bb',1,.40,'alu',wear=.12); mat('brass','#a9abb0',1,.26,'steel',wear=.1)
mat('copper','#8d8885',1,.26,'copper',wear=.08); mat('hose','#6b7079',.85,.42,'rubber'); mat('cable','#101113',0,.45,'rubber')
mat('cable_v','#34363b',0,.4,'rubber'); mat('red','#2b2d32',0,.32,'alu',coat=.4,wear=.08); mat('yellow','#d9dade',0,.4,'none'); mat('black','#0a0a0c',0,.35,'plastic')
mat('ink','#1b1d22',0,.5,'none'); mat('logo_w','#ffffff',0,.35,'none'); mat('logo_p',LOGO['color'],0,.35,'none')
mat('cyan','#b7a4ff',0,.3,'none',emit=1.6); mat('redglow','#b7a4ff',0,.3,'none',emit=1.6); mat('screen','#b7a4ff',0,.3,'none',emit=1.2)
mat('quartz','#eef4ff',0,.03,'quartz',trans=1,ior=1.46); mat('lens','#06070c',0,.04,'quartz',coat=1); mat('plasma','#8f86ff',0,.5,'none',emit=9); mat('glow','#5a3cff',0,.5,'none',emit=.9,alpha=.14)

mat('accent',LOGO['color'],0,.30,'alu',coat=.6,wear=.08); mat('estop','#b3141c',0,.35,'plastic')   # 色は紫(ロゴ)と非常停止のみ

def coll(n):
    c=bpy.data.collections.new(n); sc.collection.children.link(c); return c
cU=coll('01_UPPER_hemisphere (lifts)'); cL=coll('02_LOWER_hemisphere'); cS=coll('03_SUPPORT_pedestal'); cV=coll('04_VACUUM_pump'); cH=coll('05_HOIST_mast'); cX=coll('06_PLASMA_fx')
lift=bpy.data.objects.new('LIFT_ctrl',None); lift.empty_display_size=.3; lift.location=(0,MAST_Y*S,0); cH.objects.link(lift); bpy.context.view_layer.update()

# ===== 1. 真空容器・赤道フランジ・下地ジャケット =====
def arc(r,a0,a1,n=40): return [(r*math.cos(math.radians(a0+(a1-a0)*i/n)) if abs(a0+(a1-a0)*i/n)<89.999 else 0,r*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def cutter(d,r,a,b):
    p=Part('c',cS); p.add(cyl(r,a,b,64,0),'dark',frame(d,0,C)); return p
def hemi(sgn,cc,par,name):
    az=UP if sgn>0 else LO; F=T(0,0,ZC)@(Matrix() if sgn>0 else R(180,'X')); ports=[sph(a,sgn*PLAT) for a in az]+[Vector((0,0,sgn))]
    smalls=[sph(a+36,52.62) for a in UP] if sgn>0 else []
    p=Part(name+'_shell_304L',cc,par); p.add(rev(arc(RI,1.5,90)+arc(RI+TS,90,1.5),128,0),'sus',F)
    p.done([cutter(d,NRO+(26 if abs(d.z)>.99 else 0)-.2,300,700) for d in ports]+[cutter(d,20,300,700) for d in smalls])
    p=Part(name+'_cooling_jacket',cc,par); p.add(rev(arc(520,7,90)+arc(526,90,7),128,0),'jacket',F)
    p.done([cutter(d,NRO+(28 if abs(d.z)>.99 else 0)+2,300,700) for d in ports]+[cutter(d,24,300,700) for d in smalls])
    p=Part(name+'_equator_flange',cc,par)
    # 下側のみOリング溝
    prof=[(RI,0),(515,0),(515,5.2),(524,5.2),(524,0),(FL_R,0),(FL_R,FL_T),(RI+TS+6,FL_T),(RI+TS,FL_T+8),(RI,FL_T+8)] if sgn<0 else [(RI,0),(FL_R,0),(FL_R,FL_T),(RI+TS+6,FL_T),(RI+TS,FL_T+8),(RI,FL_T+8)]
    p.add(rev(prof,160,1.5),'brass',F)
    bolts(p,NB,BC,FL_T,16,'bolt',F,6)
    if sgn<0:
        p.add(torus(519.5,3.5,1.2,160,10),'cable',F)
    for k in range(5):   # 吊り座 / ガイドピン
        A=R(LO[k]+18)
        if sgn>0: p.add(box(26,34,34,3),'dark',F@A@T(FL_R+10,0,18)); p.add(torus(13,4.5,0,24,10),'red',F@A@T(FL_R+24,0,18)@R(90,'X'))
        else: p.add(box(26,34,30,3),'dark',F@A@T(FL_R+10,0,16))
        B=T(0,0,ZC)@R(LO[k]+26)@T(FL_R+16,0,0)      # ガイドピン(下)/ブッシュ(上)
        if sgn>0: p.add(ring(9,18,2,30,28,1),'steel_b',B)
        else: p.add(cyl(18,-30,-1,28),'steel_b',B); p.add(cyl(8.5,-1,70,24,4),'sus',B)
    p.done()
hemi(1,cU,lift,'Upper'); hemi(-1,cL,None,'Lower')

# ===== 2. 切頂20面体パネル (赤道で分割) =====
gm=(1+5**.5)/2
top=Vector((0,0,1)); ico=[top]+[sph(a,PLAT) for a in UP]+[sph(a,-PLAT) for a in LO]+[-top]
faces=[(i,j,k) for i in range(12) for j in range(i+1,12) for k in range(j+1,12) if min(ico[i].dot(ico[j]),ico[j].dot(ico[k]),ico[i].dot(ico[k]))>.4]
assert len(faces)==20
GAP=5.5; EQ=62
def panel(tri):
    a,b,c=(ico[i] for i in tri); n=(a+b+c).normalized(); M=frame(n).to_3x3(); lat=math.degrees(math.asin(n.z)); az=math.degrees(math.atan2(n.y,n.x))
    hx=[]
    for p,q in ((a,b),(b,a),(b,c),(c,b),(c,a),(a,c)):
        d=M.transposed()@(p*2+q).normalized(); hx.append((d.x/d.z*RP,d.y/d.z*RP))
    g=Polygon(hx).convex_hull.buffer(-GAP,join_style=2); g=g.buffer(-9).buffer(9,quad_segs=4)
    def mp(u,v,h): return C+(M@Vector((u,v,RP))).normalized()*h
    zz=lambda u,v:(M@Vector((u,v,RP))).normalized().z*RP
    def cutv(u,z):
        lo,hi=-900,900
        for _ in range(40):
            m=(lo+hi)/2
            if zz(u,m)<z: lo=m
            else: hi=m
        return lo
    us=[-400+20*i for i in range(41)]
    for sg,cc,par,nm in ((1,cU,lift,'U'),(-1,cL,None,'L')):
        h=g
        if abs(lat)<30: h=g.intersection(Polygon([(u,cutv(u,sg*EQ)) for u in us]+[(400,sg*700),(-400,sg*700)]))
        elif lat*sg<0: continue
        if h.is_empty or h.area<1500: continue
        if h.geom_type!='Polygon': h=max(h.geoms,key=lambda q:q.area)
        h=h.segmentize(22); main=abs(lat)>30 or lat*sg>0; p=Part(f'Panel_{nm}_{lat:+.0f}_{az:+.0f}',cc,par); m='white'
        holes=[]
        if lat>40:   # 上段: 六角パンチング吸気パネル
            inner=h.buffer(-17); pit=23; r=10
            for j in range(-14,15):
                for i in range(-14,15):
                    x=(i+(j%2)/2)*pit; y=j*pit*.866; cell=Polygon([(x+r*math.sin(k*math.pi/3),y+r*math.cos(k*math.pi/3)) for k in range(6)])
                    if inner.contains(cell) and math.hypot(x,y)>62: holes.append(cell)
            holes.append(Point(0,0).buffer(30,quad_segs=8))
        if lat<-40: holes.append(Point(0,0).buffer(72,quad_segs=10))
        if main and -30<lat<0: m='purple'
        for q in holes: h=h.difference(q)
        p.add(plate(h,mp,RP,RP-TP,1.4,26 if lat<40 else 30),m)
        if main and abs(lat)<30:
            vc=(cutv(0,sg*EQ)+(97 if lat>0 else -100))
            mpl=lambda u,v,e,vc=vc:mp(u,v+vc,RP+e)
            logo(p,192,'logo_p' if m=='white' else 'logo_w',mpl)
        # 皿ビス
        ex=(h.exterior if lat>40 else h.exterior); q=Polygon(ex).buffer(-10); L=q.exterior.length; nb=12 if main else 5
        for i in range(nb):
            s=q.exterior.interpolate(L*(i+.5)/nb); pt=mp(s.x,s.y,RP-2.2); p.add(rev([(0,0),(4.6,0),(4.6,2.8),(2,2.8),(2,1.2),(0,1.2)],12,0),'bolt',frame(pt-C,0,pt))
        if lat<-40: text(p,'SUPPORT PAD',9,'ink',mp=lambda u,v,e:mp(u,v-92,RP+e))
        p.done()
for t in faces: panel(t)

# ===== 3. 放射ポート共通 (DN200CF相当) =====
def nozzle(cc,par,name,d):
    p=Part(name+'_nozzle',cc,par); M=frame(d,0,C); s=math.sqrt(RI**2-NRO**2)
    p.add(rev([(NRI,s),(NRO,s),(NRO,616),(126.5,616),(126.5,640),(NRI,640)],72),'sus',M)
    p.add(torus(NRO-1,6,s+1,72,10),'sus',M)      # 内面溶接ビード
    a=math.sqrt(528**2-182**2)
    p.add(rev([(182,a),(188,a+8),(184,a+16),(150,a+34),(116,a+62),(108,a+62),(108,a+54),(144,a+26),(176,a+4)],72,0),'dark',M)   # 皿形カラー
    bolts(p,10,166,a+24,8,'bolt',M@Matrix(),18)
    p.add(ring(101,128.5,640,643,72,0),'cyan',M)                                # ガスケット/リーク表示リング
    bolts(p,20,115.5,616,8,'bolt',M,0,True); p.done()
def mate(p,m='dark',ri=60):
    p.add(rev([(ri,643),(126.5,643),(126.5,667),(ri,667)],72),m); bolts(p,20,115.5,667,8)
def conn(p,z,r,az,M=Matrix()):   # 側面ホース口
    N=M@R(az)@T(r-3,0,z)@R(90,'Y'); p.add(cyl(17,0,10,6,1),'steel_b',N); p.add(cyl(12,10,24,20,1),'steel_b',N)
SIDE=22   # ホース口角

# ---- 六角タイル球 (Goldberg 162面) ----
def hexball(p,z,r,m,lo=44,hi=140):
    bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1); bm.verts.ensure_lookup_table(); k=0
    for v in bm.verts:
        th=math.degrees(v.co.angle(Vector((0,0,1))))
        if not lo<th<hi: continue
        n=v.co.normalized(); x=n.orthogonal().normalized(); y=n.cross(x)
        cs=sorted((f.calc_center_median().normalized() for f in v.link_faces),key=lambda c:math.atan2(c.dot(y),c.dot(x)))
        cs=[c/c.dot(n) for c in cs]; A=[];q=len(cs)
        for sc_,h in ((.80,r+2.5),(.90,r),(.90,r-9)): A+=[(n+(c-n)*sc_)*h+Vector((0,0,z)) for c in cs]
        f=[tuple(range(q)),tuple(reversed(range(2*q,3*q)))]
        for l in (0,q): f+=[(l+i,l+q+i,l+q+(i+1)%q,l+(i+1)%q) for i in range(q)]
        p.add((A,f),m)
        if k%3==0: p.add(cyl(4.5,0,2,10,0),'bolt',frame(n,r+1.5,Vector((0,0,z))))
        k+=1
    bm.free()
BZ,BR=818,140
def ballbase(p,m):
    mate(p,'dark',80)
    p.add(rev([(80,667),(98,667),(98,690),(92,694),(92,712),(104,716),(104,730),(80,730)],64),'gun'); p.add(ring(90,105.5,716,719,64,0),'cyan')
    a=[(131*math.sin(math.radians(t)),BZ-131*math.cos(math.radians(t))) for t in range(38,143,4)]; b=[(125*math.sin(math.radians(t)),BZ-125*math.cos(math.radians(t))) for t in range(142,37,-4)]
    p.add(rev(a+b,64,0),'jacket'); hexball(p,BZ,BR,m)
    p.add(rev([(78,BZ+98),(97,BZ+98),(97,BZ+112),(92,BZ+122),(78,BZ+122)],64),'dark'); bolts(p,8,87,BZ+122,6)
    conn(p,690,95,SIDE); conn(p,690,95,180-SIDE)

def mod_ecr(cc,par,name):   # ECRプラズマ源: 永久磁石リング+アンテナ, 六角タイル=着脱放熱板
    p=Part(name,cc,par); ballbase(p,'gold'); z=BZ+122
    for i in range(12): p.add(box(22,30,46,2),'steel_b',R(30*i)@T(96,0,BZ))
    p.add(cyl(9,560,BZ+150,20),'copper'); p.add(ring(9.5,80,667,679,48),'quartz')
    p.add(cyl(77,BZ+100,BZ+108,48),'cyan'); p.add(ring(30,77,BZ+108,BZ+113,48),'dark')
    p.add(rev([(14,BZ+108),(34,BZ+108),(30,z+30),(30,z+58),(22,z+62),(14,z+62)],40),'gun')
    for i in range(4):
        q=[Vector((86,0,z-6)),Vector((90,0,z+18)),Vector((78,0,z+40)),Vector((52,0,z+52)),Vector((28,0,z+52))]
        M=R(45+90*i)
        for a,b in zip(q,q[1:]): p.add(beam(a,b+(b-a).normalized()*3,20,9,2,Vector((0,1,0))),'gun',M)
    p.add(torus(56,5,z+50,48,10),'gun'); return p
def mod_eye(cc,par,name):   # 正面: 観測ビューポート (高速度カメラ)
    p=Part(name,cc,par); ballbase(p,'gold'); z=BZ+122
    p.add(rev([(60,z),(94,z),(94,z+14),(86,z+24),(66,z+24),(60,z+14)],72),'dark')
    for i in range(3):
        g=Polygon([(r*math.cos(t),r*math.sin(t)) for r,rg in ((74,range(0,19)),(40,range(18,-1,-1))) for t in [math.radians(120*i+38+k*104/18) for k in rg]])
        p.add(plate(g,lambda u,v,h:Vector((u,v,h)),z+9,z+3,0,0),'cyan')
        p.add(box(46,22,14,2),'gun',R(120*i+30)@T(60,0,z+12)); p.add(bolt(8),'bolt',R(120*i+30)@T(74,0,z+24))
    p.add(ring(0.01,78,z-8,z+2,64),'black'); p.add(rev([(24,z),(44,z),(44,z+30),(38,z+36),(28,z+36),(24,z+28)],56),'dark')
    p.add(rev([(0,z+8)]+[(24*math.sin(math.radians(a)),z+4+20*math.cos(math.radians(a))) for a in range(90,-1,-10)],48,0),'lens'); return p
def mod_manip(cc,par,name):  # 手動直線導入機 (ハンドル1回転=5mm)
    p=Part(name,cc,par); mate(p,'dark',20)
    pr=[(48,667)]; n=9
    for i in range(n): z=670+i*9; pr+=[(62,z),(74,z+3),(74,z+5),(62,z+8)]
    p.add(rev(pr+[(48,667+n*9+3)],56,0),'sus')
    p.add(rev([(20,751),(96,751),(96,769),(82,772),(82,980),(88,983),(88,1000),(20,1000)],64),'dark'); bolts(p,12,89,751,7,'bolt',flip=True)
    for z in (790,900): p.add(ring(81,86,z,z+16),'gun')
    for i in range(3): p.add(cyl(7,667,755,16),'sus',R(60+120*i)@T(88,0,0))
    p.add(rev([(0,1000)]+[(80*math.cos(math.radians(a)),1000+72*math.sin(math.radians(a))) for a in range(0,76,6)]+[(20,1090),(20,1104),(0,1104)],56,0),'sus')
    p.add(cyl(9,1100,1156,20),'steel_b'); H=T(0,0,1124); p.add(torus(62,8,0,64,12),'dark',H)
    for i in range(36): p.add(torus(8.6,2.2,0,12,6),'gun',H@R(10*i)@T(62,0,0)@R(90,'X'))
    for i in range(5): p.add(beam((12,0,0),(58,0,0),9,7,1.5),'gun',H@R(72*i))
    p.add(cyl(18,-10,12,24),'red',H); p.add(cyl(7,0,40,12),'steel_b',H@T(45,0,6))
    for a in (90,210): # 側面点検フランジ
        N=R(a)@T(78,0,850)@R(90,'Y'); p.add(cyl(38,0,16,40),'gun',N); bolts(p,8,30,16,5,'bolt',N); p.add(cyl(20,16,18,24,0),'purple',N)
    p.add(cyl(8,160,1010,16),'sus'); p.add(cyl(14,120,175,20),'sus')
    conn(p,955,82,SIDE); conn(p,955,82,180-SIDE); return p
def wrap(p,r,z0,z1,n,m,M=Matrix()):   # 斜め警告縞
    for i in range(n):
        g=Polygon([(0,0),(.5,0),(1.3,1),(.8,1)]).segmentize(.12)
        p.add(plate(g,lambda u,v,h:Vector((h*math.cos((i+u)*2*math.pi/n),h*math.sin((i+u)*2*math.pi/n),z0+(z1-z0)*v)),r+.6,r-.5,0,.2),m,M)
def mod_det(cc,par,name):   # 放射光/X線モニタ (光電子増倍管)
    p=Part(name,cc,par,mass=14.0); mate(p,'dark',30)
    p.add(rev([(30,667),(86,667),(86,680),(60,722),(60,752),(30,752)],56),'sus'); p.add(rev([(30,752),(70,752),(70,770),(66,772),(66,985),(70,988),(70,1004),(30,1004)],56),'red')
    p.add(ring(66,67,776,800,56,0),'logo_w'); wrap(p,67,776,800,14,'red'); p.add(ring(66,67,956,980,56,0),'yellow'); wrap(p,67,956,980,14,'ink')
    p.add(rev([(0,1004),(54,1004),(48,1022),(30,1034),(26,1080),(16,1092),(0,1092)],40),'black'); p.add(ring(26,31,1046,1056,32),'yellow')
    for i in range(3):
        a=math.radians(200+i*14); w=lambda r,z,a=a:Vector((r*math.cos(a),r*math.sin(a),z))
        p.add(sweep(resample(smooth([w(66,745),w(75,775),w(75,990),w(60,1025),w(34,1052)],8),9),4.5,8),('cable','cable_v','red')[i])
    for a,s_ in ((150,1),(30,-1)):   # 両側面とも正立で読める向き
        logo(p,112,'logo_w',lambda u,v,h,a=a,s_=s_:Vector(((66+h)*math.cos(math.radians(a)-s_*v/66),(66+h)*math.sin(math.radians(a)-s_*v/66),878+s_*u)),-.6,.8)
    conn(p,735,60,SIDE); conn(p,735,60,180-SIDE); return p
def mod_service(cc,par,name):  # 背面: 安全弁・真空計
    p=Part(name,cc,par); mate(p,'dark',50); p.add(rev([(50,667),(80,667),(56,690),(56,760),(74,760),(74,776),(50,776)],48),'sus'); p.add(cyl(74,776,790,48),'sus'); bolts(p,8,64,790,7)
    N=T(0,0,725)@R(90,'X'); p.add(cyl(26,40,110,32),'sus',N); p.add(cyl(36,110,124,32),'gun',N); p.add(cyl(30,124,170,32),'red',N); p.add(cyl(48,0,26,40),'black',T(0,0,790)); p.add(cyl(41,26,27,40,0),'logo_w',T(0,0,790)); p.add(box(30,3,2,0),'red',T(8,8,818)@R(40))
    conn(p,700,56,SIDE); conn(p,700,56,180-SIDE); return p
def place(fn,cc,par,name,d,cache={}):
    """同型モジュールはメッシュ共有"""
    nozzle(cc,par,name,d); M=frame(d,0,C); k=fn.__name__
    if k not in cache: q=fn(cc,par,name); cache[k]=(q,q.mesh())
    q,me=cache[k]; ob=bpy.data.objects.new(name,me); cc.objects.link(ob); L=M.copy(); L.translation*=S
    if par: ob.parent=par; ob.matrix_parent_inverse=par.matrix_world.inverted()
    ob.matrix_basis=L; q.name=name; q.coll=cc; q.reg(M)
place(mod_eye,cU,lift,'U0_viewport_eye',sph(UP[0],PLAT))
for k in range(1,5): place(mod_ecr,cU,lift,f'U{k}_ECR_source',sph(UP[k],PLAT))
import process; process.materials()
def mod_draw(cc,par,name): return process.draw_port(cc,par,name,mate)
for k,fn,n in ((0,mod_manip,'manipulator'),(1,mod_draw,'fiber_draw_port'),(2,mod_service,'relief_gauge'),(3,mod_det,'detector'),(4,mod_manip,'manipulator')): place(fn,cL,None,f'L{k}_{n}',sph(LO[k],-PLAT))

# ---- 上段小ポート CF40: ラングミュアプローブ ----
for k in range(5):
    d=sph(UP[k]+36,52.62); p=Part(f'P{k}_langmuir_probe',cU,lift); M=frame(d,0,C)
    p.add(rev([(17,498),(20,498),(20,566),(35,566),(35,579),(17,579)],32),'sus',M); p.add(ring(18,36,579,581,32,0),'cyan',M); p.add(rev([(4,581),(35,581),(35,594),(24,600),(24,640),(4,640)],32),'dark',M); bolts(p,6,29,594,5,'bolt',M)
    p.add(ring(26,54,RP-3,RP+9,40),'dark',M); bolts(p,6,44,RP+9,5,'bolt',M)
    p.add(cyl(11,640,735,20),'gun',M); p.add(cyl(15,660,668,20),'steel_b',M); p.add(rev([(0,735),(9,735),(5,800),(0,806)],20,0),'red',M); p.add(cyl(3,330,640,10,0),'copper',M); p.done()

# ===== 4. 北極: マニホールド + ICP源 + 保護ケージ =====
p=Part('Top_manifold',cU,lift); M=T(0,0,ZC); s=math.sqrt(RI**2-132**2)
p.add(rev([(125,s),(132,s),(132,560),(190,560),(190,584),(125,584)],80),'sus',M)
a0=math.sqrt(530**2-205**2); p.add(rev([(205,a0),(210,a0+8),(196,a0+26),(150,a0+52),(140,a0+52),(140,a0+40),(190,a0+12)],80,0),'dark',M)
p.add(rev([(125,584),(186,584),(186,592),(178,594),(178,606),(196,610),(196,650),(186,662),(125,662)],96),'dark',M); p.add(ring(176,187,594.5,605.5,96,0),'redglow',M)
bolts(p,20,162,662,8,'bolt',M); p.add(ring(150,197.5,626,631,96,0),'cyan',M)
for k in range(5): conn(p,618,196,LO[k],M); conn(p,618,196,UP[k]+12,M)
p.add(rev([(104,662),(146,662),(146,682),(130,700),(130,716),(104,716)],72),'gun',M)
for i in range(8): p.add(box(30,40,38,5),'dark',M@R(45*i+22.5)@T(138,0,690))
p.done()
p=Part('ICP_quartz_tube',cU,lift); p.add(ring(92,99,700,955,96,1),'quartz',M); p.done()
p=Part('ICP_RF_coil',cU,lift); p.add(helix(114,6.5,752,900,4,12,48),'copper',M)
for a,z in ((0,752),(0,900)): p.add(sweep([Vector((114+t*22,0,z)) for t in range(5)],6.5,12),'copper',M)
p.add(box(46,90,210,5),'dark',M@T(212,0,826)); p.add(box(4,60,40,1),'screen',M@T(236,0,870)); p.done()
p=Part('ICP_head',cU,lift)
p.add(rev([(0,940),(130,940),(130,956),(146,974),(146,994),(128,1012),(96,1036),(60,1046),(0,1046)],72),'gun',M)
for i in range(8): p.add(box(30,40,38,5),'dark',M@R(45*i+22.5)@T(138,0,982)); p.add(box(8,16,60,2),'dark',M@R(45*i)@T(120,0,1012)@R(-40,'Y'))
for i in range(4): p.add(cyl(8,700,975,16),'sus',M@R(90*i+45)@T(138,0,0))
p.add(cyl(26,1046,1075,24),'steel_b',M); p.done()
RC=262
p=Part('Guard_cage_lift_frame',cU,lift)
p.add(ring(188,RC+18,636,652,96,2),'frame',M); p.add(ring(RC-16,RC+16,860,876,96,2),'frame',M); p.add(ring(RC-18,RC+18,1086,1110,96,2),'frame',M)
for k in range(5):
    A=M@R(LO[k]); p.add(beam((RC,0,650),(RC,0,1088),30,20,2,Vector((1,0,0))),'frame',A); p.add(bolt(12),'bolt',A@T(RC,0,1110)); p.add(beam((RC-6,0,1098),(40,0,1098),34,20,2),'frame',A)
    p.add(box(44,40,8,1.5),'frame',A@T(RC-4,0,656))
p.add(cyl(62,1082,1118,48),'frame',M); p.add(cyl(20,1118,1150,24),'steel_b',M); p.add(torus(30,9,0,40,12),'red',M@T(0,0,1180)@R(90,'X'))
def bandmp(r,z,az): return lambda u,v,h:C+Vector(((r+h)*math.cos(math.radians(az)+u/r),(r+h)*math.sin(math.radians(az)+u/r),z+v))
p.done()
p=Part('Cage_nameplates',cU,lift)
for az in (-90,30,150):   # ケージの銘板
    g=Polygon([(-150,-52),(150,-52),(150,52),(-150,52)]).buffer(6); q=bandmp(RC+12,983,az)
    if az==-90:
        p.add(plate(g.segmentize(10),q,3,0,1,16),'accent')
        logo(p,102,'logo_w',lambda u,v,h:q(u-84,v,h),2.6,3.8)
        text(p,'FIBER GROWTH',15,'logo_w',mp=lambda u,v,h:q(u+58,v+20,3+h)); text(p,'SPC-1000 / C2H2 CVD',10,'logo_w',mp=lambda u,v,h:q(u+58,v-4,3+h)); text(p,'WLL 750 kg',10,'yellow',mp=lambda u,v,h:q(u+58,v-26,3+h))
    p.add(ring(RC+8,RC+13,928,934,96,1),'frame',M) if az==-90 else None; p.add(ring(RC+8,RC+13,1032,1038,96,1),'frame',M) if az==-90 else None
p.done()

# ===== 5. Jボックスと上半球ホース =====
p=Part('Upper_hoses',cU,lift); jb=Part('Junction_boxes',cU,lift)
def P3(az,lat,r): return C+sph(az,lat)*r
for k in range(5):
    az=LO[k]; M=frame(sph(az,31.7),0,C)
    jb.add(box(104,96,46,6),'dark',M@T(0,0,560)); jb.add(box(92,84,8,2),'gun',M@T(0,0,585)); jb.add(cyl(15,589,594,28),'cyan',M@T(0,8,0)); jb.add(ring(15,20,588,597,28),'dark',M@T(0,8,0)); jb.add(box(40,16,3,.5),'red',M@T(0,-26,590))
    for i in range(6): g=[(-38+i*13,30,589.6),(-32+i*13,30,589.6),(-27+i*13,38,589.6),(-33+i*13,38,589.6)]; jb.add((g,[(0,1,2,3)]),'yellow',M)
    text(jb,'CAUTION',9,'ink',M@T(0,-42+1,589.2)); [jb.add(bolt(5),'bolt',M@T(x,y,589)) for x in (-40,40) for y in (-36,22)]
    for q in (T(0,48,566)@R(-90,'X'),T(52,0,566)@R(90,'Y'),T(-52,0,566)@R(-90,'Y')): jb.add(cyl(15,-2,8,6,1),'steel_b',M@q)
    tp=C+Vector((math.cos(math.radians(az))*217,math.sin(math.radians(az))*217,618)); e=M@Vector((0,58,566))
    hose(p,[tp,C+Vector((math.cos(math.radians(az+4))*290,math.sin(math.radians(az+4))*290,606)),P3(az+7,56,668),P3(az+5,46,632),e],9.5)
    for sg in (1,-1):   # 隣の上段ポッドへ冷却水
        n=(k+(1 if sg>0 else 0))%5; N=frame(sph(UP[n],PLAT),0,C)
        # ポッド局所: X=方位増加側
        end=N@Vector((-sg*math.cos(math.radians(SIDE))*113,math.sin(math.radians(SIDE))*113,690)); st=M@Vector((sg*60,0,566))
        m1=M@Vector((sg*105,-12,572)); m2=N@Vector((-sg*170,46,672)); hose(p,[st,m1,m2,end],8.5)
    # 電力ケーブル(紫)
    a=UP[k]+12; hose(p,[C+Vector((math.cos(math.radians(a))*217,math.sin(math.radians(a))*217,618)),P3(a+3,58,688),P3(a+3,46,660),frame(sph(UP[k],PLAT),0,C)@Vector((20,96,700))],7,'cable_v',rib=0,step=10)
jb.done(); p.done()

# ===== 6. 南極: ゲート弁→ベローズ→ターボ分子ポンプ =====
D=T(0,0,ZC)@R(180,'X')
p=Part('Pump_port',cL); p.add(rev([(125,s),(132,s),(132,560),(168,560),(168,584),(125,584)],72),'sus',D); bolts(p,16,152,560,8,'bolt',D,0,True); p.add(rev([(205,a0),(210,a0+8),(150,a0+50),(140,a0+50),(140,a0+40),(195,a0+4)],72,0),'dark',D); p.done()
p=Part('Gate_valve_turbo_pump',cV,mass=118.0)
p.add(box(360,300,64,6),'gun',D@T(20,0,616)); p.add(cyl(30,0,60,24),'steel_b',D@T(200,0,616)@R(90,'Y')); p.add(cyl(38,60,150,28),'purple',D@T(200,0,616)@R(90,'Y'))
pr=[(125,648)]
for i in range(6): z=650+i*10; pr+=[(130,z),(146,z+3),(146,z+6),(130,z+9)]
p.add(rev(pr+[(125,712)],72,0),'sus',D)
pr=[(100,712),(165,712),(165,734),(138,736)]
for i in range(8): z=742+i*22; pr+=[(138,z),(152,z+1),(152,z+10),(138,z+11)]
p.add(rev(pr+[(138,930),(120,960),(90,990),(90,1040),(60,1052),(0,1052),(0,940),(100,930)],72,0),'dark',D); bolts(p,16,155,734,8,'bolt',D); p.add(ring(137,141,924,929,72,0),'cyan',D)
p.add(cyl(24,85,190,24),'sus',D@T(0,0,1010)@R(-90,'Z')@R(90,'Y')); p.done()

# ===== 7. 支持: 5パッド→支持リング→トラス台座→ばね除振→ベース =====
Z1,Z2,Z3=690,300,96; R1,R2,R3=405,500,640
p=Part('Support_pads_ring',cS)
for k in range(5):
    az=UP[k]; d=sph(az,-52.62); M=frame(d,0,C); p.add(rev([(0,506),(62,509),(62,548),(0,548)],40),'sus',M); p.add(cyl(66,548,566,40),'dark',M); bolts(p,8,54,566,8,'bolt',M)
    a=C+d*556; b=Vector((R1*math.cos(math.radians(az)),R1*math.sin(math.radians(az)),Z1+14)); p.add(beam(a,b,78,52,5),'frame',Matrix())
p.add(ring(R1-38,R1+38,Z1-14,Z1+18,96,3),'frame'); p.add(ring(R2-40,R2+40,Z2-12,Z2+12,96,3),'frame')
for k in range(5):
    A=UP[k]; pt=lambda da,t,o=0:Vector(((R1+(R2-R1)*t+o)*math.cos(math.radians(A+da)),(R1+(R2-R1)*t+o)*math.sin(math.radians(A+da)),Z1-12+(Z2+12-Z1+12)*t))
    out=sph(A,0)
    for x in (-19,19): p.add(beam(pt(x,0),pt(x,1),40,34,4,out),'frame')
    for (a,b),w in {((-19,0),(0,.5)):24,((19,0),(0,.5)):24,((0,.5),(-19,1)):24,((0,.5),(19,1)):24}.items(): p.add(beam(pt(*a),pt(*b),w,20,3,out),'frame')
    M=frame(out,0,pt(0,.5)); p.add(cyl(38,-14,16,6,3),'frame',M); p.add(bolt(16),'bolt',M@T(0,0,16))
    for da in (-19,19): N=T(*(sph(A+da,0)*R1))@T(0,0,Z1+18); p.add(bolt(16),'bolt',N)
p.done()
p=Part('Spring_isolators',cS)
for k in range(5):
    q=sph(LO[k],0)*R2; N=T(q.x,q.y,0); p.add(cyl(60,Z3-6,Z3+8,40),'dark',N); p.add(cyl(60,Z2-26,Z2-12,40),'dark',N)
    p.add(helix(44,6,Z3+14,Z2-32,6,12,36),'sus',N); p.add(cyl(24,Z3+8,Z3+96,28),'gun',N); p.add(cyl(13,Z3+96,Z2-26,20),'sus',N); p.add(ring(24,28,Z3+86,Z3+96,28),'red',N); p.add(bolt(16),'bolt',N@T(0,0,Z2+12))
p.done()
p=Part('Base_ring',cS)
p.add(rev([(340,36),(760,36),(760,58),(742,64),(650,64),(600,Z3-6),(400,Z3-6),(372,64),(340,64)],128,2),'dark'); p.add(ring(756,764,42,52,128,0),'purple')
bolts(p,20,705,64,20,'bolt',Matrix(),9)
for k in range(10):
    A=R(36*k); p.add(box(110,14,30,3),'gun',A@T(680,0,78)); 
    if k%2: p.add(cyl(42,0,14,36),'cable',A@T(690,0,0)); p.add(cyl(16,10,40,20),'steel_b',A@T(690,0,0))
p.done()
# 正面銘板 (円弧プレート)
p=Part('Front_logo_plate',cS); az=-90; q=lambda u,v,h:Vector(((548+h)*math.cos(math.radians(az)+u/548),(548+h)*math.sin(math.radians(az)+u/548),412+v))
g=Polygon([(-190,-88),(190,-88),(190,88),(-190,88)]).buffer(10,quad_segs=5).segmentize(12); p.add(plate(g,q,4,-1,1.2,20),'accent'); logo(p,178,'logo_w',q,3.6,5)
for x in (-180,180):
    for y in (-78,78): c=q(x,y,4); p.add(bolt(7),'bolt',frame(Vector((c.x,c.y,0)),0,c))
    p.add(beam(q(x*.72,-70,-3),Vector((q(x*.72,0,-60).x,q(x*.72,0,-60).y,Z2+6)),30,8,1.5),'dark')
p.done()

# ===== 8. 下段配線 =====
p=Part('Lower_hoses',cL)
zz={0:(955,82),4:(955,82),1:(735,60),3:(735,60),2:(700,56)}
for k in range(5):
    N=frame(sph(LO[k],-PLAT),0,C); z,r=zz[k]
    for sg in (1,-1):
        st=N@Vector((sg*math.cos(math.radians(SIDE))*(r+18),math.sin(math.radians(SIDE))*(r+18),z)); o=N@Vector((sg*(r+75),-30,z-15)); az=LO[k]+sg*13; e=sph(az,0)*(R1+44); e.z=Z1+2
        mid=(o*.45+e*.55); mid.z=min(o.z,e.z+120)-90+30*sg*0; mid+=sph(LO[k]+sg*9,0)*60
        hose(p,[st,o,mid,e+sph(az,0)*70+Vector((0,0,-14)),e],8,'hose' if sg>0 else 'cable',rib=1 if sg>0 else 0)
p.done(); p=Part('Floor_trunk',cS)
for k,az in enumerate((60,66,72,108,114,120)):   # 床配線トランク
    a=sph(az,0); hose(p,[a*(R1+40)+Vector((0,0,Z1)),a*560+Vector((0,0,560)),a*600+Vector((0,0,250)),a*690+Vector((0,0,125)),Vector(((-1 if az>90 else 1)*(95+6*(k%3)*3),MAST_Y-120,140+k%3*8))],8,('cable','cable_v','cable')[k%3],rib=0,step=14)
p.done()

# ===== 9. 昇降マスト (上半球を 350mm 上げて旋回) =====
p=Part('Mast_static',cH)
for x in (-1,1): p.add(beam((x*150,690,50),(x*150,MAST_Y+230,50),80,60,4),'frame')
p.add(box(520,460,26,4),'dark',T(0,MAST_Y+20,92)); p.add(ring(74.15,84.15,104,1850,64),'frame',T(0,MAST_Y,0)); p.add(ring(84,130,105,129,48),'dark',T(0,MAST_Y,0))
for i in range(6): p.add(beam((86,0,240),(170,0,112),12,22,2),'frame',T(0,MAST_Y,0)@R(60*i+30))
bolts(p,8,205,105,20,'bolt',T(0,MAST_Y,0),22.5); p.add(ring(84,100,1790,1850,64,3),'dark',T(0,MAST_Y,0)); p.add(ring(84,86,1700,1760,64,0),'yellow',T(0,MAST_Y,0)); wrap(p,86,1700,1760,10,'ink',T(0,MAST_Y,0))
p.done()
p=Part('Control_cabinet',cH,mass=65.0); K=T(0,MAST_Y+190,0)
p.add(box(460,230,900,10),'purple',K@T(0,20,800)); p.add(box(430,8,870,4),'white',K@T(0,137,800)); p.add(box(200,6,130,3),'screen',K@T(-70,142,1110)); p.add(cyl(26,0,30,28),'estop',K@T(140,140,1130)@R(-90,'X')); p.add(cyl(36,0,8,28),'yellow',K@T(140,139,1130)@R(-90,'X'))
for sx in (-1,1): logo(p,190,'logo_w',lambda u,v,h,sx=sx:K@Vector((sx*(230+h),20+sx*u,860+v)),-.5,1)
logo(p,250,'logo_p',lambda u,v,h:K@Vector((-u,141+h,760+v)),-.5,1)
for z in range(6): p.add(box(300,6,8,1),'dark',K@T(0,142,470+z*18))
for x in (-150,150): p.add(box(60,200,230,4),'dark',K@T(x,10,240))
p.done()
p=Part('Arm_moving',cH,lift); A0=2640
p.add(ring(60,73,1300,A0+40,56),'sus',T(0,MAST_Y,0)); p.add(ring(73,108,A0-110,A0+60,56,4),'dark',T(0,MAST_Y,0)); p.add(cyl(108,A0+60,A0+76,56),'gun',T(0,MAST_Y,0))
for x in (-1,1): p.add(beam((x*52,MAST_Y-60,A0),(x*52,-110,A0),16,130,3),'frame')
p.add(beam((0,MAST_Y-90,A0+58),(0,-110,A0+58),116,14,3),'frame'); p.add(beam((0,MAST_Y-90,A0-58),(0,160,A0-58),116,14,3),'frame')
p.add(beam((0,MAST_Y-90,A0-300),(0,MAST_Y-430,A0-60),60,44,4),'frame'); p.add(ring(73.5,100,A0-350,A0-250,56,3),'dark',T(0,MAST_Y,0))
for sx in (-1,1): logo(p,132,'logo_w',lambda u,v,h,sx=sx:Vector((sx*(60+h),560+sx*u,A0+v)),-.5,1)
p.add(cyl(40,-46,46,40),'steel_b',T(0,0,A0+5)@R(90,'Y')); p.add(cyl(12,-70,70,20),'bolt',T(0,0,A0+5)@R(90,'Y')); p.add(cyl(16,A0-72,A0,24),'steel_b'); p.add(box(50,34,30,4),'yellow',T(0,0,A0-76))
hk=[Vector((0,0,A0-84))]+[Vector((26*math.sin(math.radians(a)),0,A0-107+22*math.cos(math.radians(a)))) for a in range(0,250,25)]; p.add(sweep(hk,7,12),'steel_b')
p.add(box(130,150,120,8),'purple',T(0,190,A0+122)); p.add(cyl(46,0,150,36),'dark',T(0,270,A0+126)@R(-90,'X'))
for i in range(6): p.add(ring(44,51,20+i*20,28+i*20,36,.5),'gun',T(0,270,A0+126)@R(-90,'X'))
for i,x in enumerate((-30,-8,14)):
    hose(p,[C+Vector((-150+18*i,120,665)),Vector((-215+10*i,330+10*i,ZC+800)),Vector((-150+10*i,390,ZC+1120)),Vector((x-60,470,A0+78)),Vector((x*.8,800,A0+76)),Vector((x*.8,MAST_Y-120,A0+76))],9,('cable','cable_v','hose')[i],rib=0 if i<2 else 1,step=9)
p.done()

# ===== 10. 内部: 試料ステージ =====
p=Part('Sample_stage',cL); p.add(cyl(80,-26,-14,64),'sus',T(0,0,ZC-40)); p.add(ring(60,84,-14,-8,64),'copper',T(0,0,ZC-40)); p.add(cyl(48,-14,-9,48),'alumina',T(0,0,ZC-40))
for i in range(3): A=T(0,0,ZC)@R(UP[0]+120*i); p.add(beam((60,0,-66),(112,0,-476),12,12,2),'sus',A)
p.add(ring(98,125,-492,-476,64),'sus',T(0,0,ZC)); p.done()

process.machine(cL,ZC)

# ===== 11. プラズマ演出 =====
random.seed(7)
def bolt_fx(p,a,b,r,j,lim,depth=0):
    P=[Vector(a),Vector(b)]
    for _ in range(5):
        Q=[P[0]]
        for u,v in zip(P,P[1:]):
            m=(u+v)/2+Vector([random.gauss(0,1) for _ in range(3)])*j*(v-u).length; h=math.hypot(m.x,m.y)
            if h>lim: m.x*=lim/h; m.y*=lim/h
            Q+=[m,v]
        P=Q
    p.add(sweep(P,r,6),'plasma',T(0,0,ZC))
    if depth<2 and r>.8:
        for _ in range(5-2*depth):
            i=random.randrange(4,len(P)-6); t=random.uniform(0,6.28); e=Vector((lim*math.cos(t),lim*math.sin(t),P[i].z+random.uniform(-70,70))); e.z=max(715,min(938,e.z)); bolt_fx(p,P[i],e,r*.55,j,lim,depth+1)
p=Part('ICP_glow',cX,lift); p.add(cyl(89,702,938,64,0),'glow',T(0,0,ZC)); p.done()
p=Part('Core_plasma',cX); p.add(rev([(max(0,46*math.cos(math.radians(a))),46*math.sin(math.radians(a))) for a in range(-90,91,10)],40,0),'plasma',T(0,0,ZC+30)); core=p.done()

# ===== アニメーション: 密閉→上昇→旋回 =====
sc.frame_start=1; sc.frame_end=150; sc.render.fps=25
for f,z,r in ((1,0,0),(30,0,0),(70,LIFT,0),(120,LIFT,SWING),(150,LIFT,SWING)): lift.location.z=z*S; lift.rotation_euler.z=-math.radians(r); lift.keyframe_insert('location',frame=f); lift.keyframe_insert('rotation_euler',frame=f)
for f,s_ in ((1,1),(22,1),(30,0.001)): core.scale=(s_,)*3; core.keyframe_insert('scale',frame=f)
for n in ('ICP_glow',):      # 開放時は放電OFF(インターロック)
    o=bpy.data.objects[n]
    for f,h in ((1,False),(26,True)): o.hide_render=o.hide_viewport=h; o.keyframe_insert('hide_render',frame=f); o.keyframe_insert('hide_viewport',frame=f)
core_c=core.data; 
for v in core_c.vertices: v.co.z-=(ZC+30)*S
core.location.z=(ZC+30)*S
sc.frame_set(1)

# ===== 台帳 → 工学検算 =====
json.dump([dict(name=a,coll=b,kg=round(k,2),cg=[round(x,1) for x in c]) for a,b,k,c in REG],open(os.path.join(OUT,'src','mass.json'),'w'),indent=0)
import scene; scene.setup(sc,ZC*S)
import real; real.machine()      # 使用感のある材質へ
nt=sum(len(o.data.loop_triangles) or sum(len(q.vertices)-2 for q in o.data.polygons) for o in sc.objects if o.type=='MESH')
print('objects',len(sc.objects),'tris',nt,'mass',sum(r[2] for r in REG))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'rtfkt_plasma_chamber.blend'),compress=True)

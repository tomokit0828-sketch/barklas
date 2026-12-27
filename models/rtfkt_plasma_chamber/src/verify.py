"""工学検算 + 開閉干渉チェック -> verify.json"""
import json,math,os,bpy
from mathutils.bvhtree import BVHTree
H=os.path.dirname(os.path.abspath(__file__)); m=json.load(open(H+'/mass.json')); pi=math.pi; g=9.81; o={}
W=lambda f:sum(r['kg'] for r in m if f(r)); CG=lambda rs:[sum(r['kg']*r['cg'][i] for r in rs)/sum(r['kg'] for r in rs) for i in range(3)]
up=[r for r in m if r['coll'][:2]=='01']; mv=[r for r in m if r['name'] in('Arm_moving','Hoist_crosshead')]; W1=sum(r['kg'] for r in up)
P=.101325; E=193000; t=8; Ro=508; Rm=504
o['総質量_kg']=W(lambda r:1); o['上半球吊り質量_kg']=W1; o['大気圧による分割面荷重_kN']=pi*515**2*P/1e3
o['膜応力_MPa']=P*Rm/(2*t); o['許容外圧_MPa(ASME VIII UG-28式 0.0625E/(Ro/t)^2)']=.0625*E/(Ro/t)**2; o['座屈余裕(対1atm)']=.0625*E/(Ro/t)**2/P
o['Oリング初期圧縮_kN(10N/mm)']=10*pi*1039/1e3; o['M16一本あたり_kN(30本)']=10*pi*1039/1e3/30
spr=[r for r in m if r['coll'][:2] in('01','02','04') or r['name'] in('Support_pads_ring','Front_logo_plate')]; Ws=sum(r['kg'] for r in spr)
def spring(W):
    F=W*g/5; d,Dm,n=12,88,6; k=79000*d**4/(8*Dm**3*n); C=Dm/d; K=(4*C-1)/(4*C-4)+.615/C; return F/k, math.sqrt(k*5*1e3/W)/(2*pi), 8*F*Dm*K/(pi*d**3)
o['除振支持質量_kg']=Ws; o['ばね沈み_mm'],o['固有振動数_Hz'],o['ばね応力_MPa']=spring(Ws); o['上半球撤去時の浮き上がり_mm']=spring(Ws)[0]-spring(Ws-W1)[0]
D,d=146,120; I=pi*(D**4-d**4)/64; M=(W1*1350+mv[0]['kg']*(1350-mv[0]['cg'][1]))*g; o['WLL750kgに対する余裕']=750/W1; o['マスト曲げ_kNm']=M/1e6; o['インナー管応力_MPa']=M*D/2/I
D2,d2=168.3,148.3; I2=pi*(D2**4-d2**4)/64; o['アウター管応力_MPa']=M*D2/2/I2
b,h=16,130; Ia=2*b*h**3/12; o['アーム応力_MPa(側板2枚のみ)']=W1*g*1240*h/2/Ia; L=1240; o['先端たわみ_mm(概算)']=W1*g*L**3/(3*205000*Ia)+W1*g*1350*(1400/I+1746/I2)/205000*1240
# 転倒: 旋回100°で全体重心がベース円(R760)/スキッド内か
a=math.radians(-100); rot=lambda c:[c[0]*math.cos(a)-(c[1]-1350)*math.sin(a),1350+c[0]*math.sin(a)+(c[1]-1350)*math.cos(a),c[2]+350]
al=[dict(r,cg=rot(r['cg'])) if r in up or r in mv else r for r in m]; c=CG(al); o['全体重心_閉_mm']=CG(m); o['全体重心_開_mm']=c
# 支持多角形 = ベース円 ∪ スキッド(x±190,y<=1580) の凸包
from shapely.geometry import Point,MultiPoint; hull=Point(0,0).buffer(760).union(MultiPoint([(-190,690),(190,690),(-560,1800),(560,1800)]).convex_hull).convex_hull
pt=Point(c[0],c[1]); o['開時 転倒余裕距離_mm(アンカー無し)']=(1 if hull.contains(pt) else -1)*hull.exterior.distance(pt)
bpy.ops.wm.open_mainfile(filepath=H+'/../rtfkt_plasma_chamber.blend'); sc=bpy.context.scene
def under(ob):
    while ob: 
        if ob.name in('LIFT_ctrl','SWIVEL'): return True
        ob=ob.parent
ms=[x for x in sc.objects if x.type=='MESH' and x.name!='Floor' and not x.name.startswith(('Core','ICP_s','ICP_g'))]
local={x.name:([v.co.copy() for v in x.data.vertices],[p.vertices[:] for p in x.data.polygons]) for x in ms}
def bvh(x): M=x.matrix_world; return BVHTree.FromPolygons([M@v for v in local[x.name][0]],local[x.name][1])
S={x.name:bvh(x) for x in ms if not under(x)}; hit={}
for f in [1,34,38,42,46,50,55,60,65,70,76,82,88,94,100,106,112,120]:
    sc.frame_set(f)
    for x in ms:
        if under(x):
            B=bvh(x)
            for n,s in S.items():
                k=len(B.overlap(s))
                if k: hit.setdefault(f'{x.name} x {n}',[]).append((f,k))
o['可動×固定の干渉']=hit
# 閉状態: 別モジュール間
sc.frame_set(1); mod=[x for x in ms if x.name[0] in 'ULP' and x.name[1].isdigit() and 'nozzle' not in x.name]+[x for x in ms if x.name in('Mast_static','Control_cabinet','Guard_cage_lift_frame','Junction_boxes','Upper_hoses','Lower_hoses','Support_pads_ring','Gate_valve_turbo_pump','Sample_stage','ICP_quartz_tube','ICP_RF_coil','Front_logo_plate','Spring_isolators','Base_ring','Transfer_arm','Hoist_base')]
B={x.name:bvh(x) for x in mod}; N=list(B); o['モジュール間接触']={f'{a} x {b}':len(B[a].overlap(B[b])) for i,a in enumerate(N) for b in N[i+1:] if B[a].overlap(B[b])}
rnd=lambda v:round(v,2) if isinstance(v,float) else [round(x) for x in v] if isinstance(v,list) and v and isinstance(v[0],float) else v
o={k:rnd(v) for k,v in o.items()}; json.dump(o,open(H+'/verify.json','w'),ensure_ascii=False,indent=1); print(json.dumps(o,ensure_ascii=False,indent=0))

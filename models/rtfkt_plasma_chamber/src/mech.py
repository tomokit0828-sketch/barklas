"""部品集 hydra.py を実際の可動部へ組み込む。寸法の根拠は load() -> mech.json"""
import json,os
from hydra import *
HERE=os.path.dirname(os.path.abspath(__file__)); YV=Vector((0,1,0)); XV=Vector((1,0,0))
STROKE=350; RAM=dict(r=40,bore=50,rod=26*2); SL=dict(z=1310,m=5,Zg=60,Zp=14,phi=40)      # 旋回歯車: モジュール5 / 60枚 / 小歯車14枚
def load(W1,Wa):
    """W1=蓋 Wa=アーム [kg] から圧力・座屈・旋回トルク・減衰を逆算"""
    g=9.81; F=(W1+Wa)*g; A=math.pi*RAM['bore']**2/4; I=math.pi*RAM['rod']**4/64; Pe=math.pi**2*205000*I/1170**2; o={}
    o['昇降質量_kg(蓋+アーム)']=W1+Wa; o['昇降ラム圧力_MPa(2本)']=F/2/A; o['昇降ラム圧力_MPa(1本故障時)']=F/A; o['ロッド座屈安全率(1本故障時)']=Pe/F
    J=(W1*1.35**2+Wa*.7**2); al=2*math.radians(100)/2/6**2*2; Tq=J*al+.12*F*.1; o['旋回トルク_Nm(12秒で100°)']=Tq; Ft=Tq/(SL['m']*SL['Zg']/2e3); o['歯車の接線力_N']=Ft; o['歯元応力_MPa(幅24)']=Ft/(24*SL['m']*.30); o['小歯車軸トルク_Nm']=Tq*SL['Zp']/SL['Zg']; o['モータ出力_W(効率0.8)']=Tq*al*6/.8
    M=1404; k=(2*math.pi*2.13)**2*M; o['減衰器_1本_Ns/m(減衰比0.15,5本)']=2*.15*math.sqrt(k*M)/5; o['ポンプ流量_L/min(350mmを40秒)']=2*A*STROKE/1e6*60/40; return {a:round(b,2) for a,b in o.items()}
def gear(p,M,n,m,ri,z0,z1,mt=G_):
    """平歯車(台形近似の歯)"""
    R0=m*n/2; o=[]
    for i in range(n):
        for a,h in((-.31,-1.2),(-.19,1.),(.19,1.),(.31,-1.2)): t=2*math.pi*(i+a)/n; o.append(((R0+m*h)*math.cos(t),(R0+m*h)*math.sin(t)))
    p.add(plate(Polygon(o).difference(Point(0,0).buffer(ri,32)),lambda u,v,h:Vector((u,v,h)),z1,z0,1,0),mt,M)
def ax(A,B,axis=XV):
    """A→B を+Z、耳のピン軸を axis に合わせる座標系"""
    D=Vector(B)-Vector(A); return frame(D,0,Vector(A),D.cross(axis))
def strut(p,A,B,r,rd,Lb,style='std',axis=XV,port=0,forked=False):
    D=(Vector(B)-Vector(A)).length; q=barrel(p,ax(A,B,axis),Lb,r,style,port=port); rod(p,ax(B,A,axis),D-r*2.9,r,rd,forked=forked); return q
def isolators(p,LO,R2,Z2,Z3):
    for a in LO:
        q=sph(a,0)*R2; N=T(q.x,q.y,Z3-6); coil(p,N,Z2-12-(Z3-6),44,12,6,25,ends=False); p.add(bolt(16),'bolt',T(q.x,q.y,Z2+12))
        t=Vector((-math.sin(math.radians(a)),math.cos(math.radians(a)),0)); u=sph(a,0); A=u*716+Vector((0,0,104)); B=u*592+Vector((0,0,286))
        strut(p,A,B,15,8,128,'slim',t); fork(p,ax(A,A-Vector((0,0,1)),t),14,16,7,24,30); fork(p,ax(B,B-u,t),14,16,7,24,30)
def hoist(cH,lift,MY,A0):
    mats(); sw=null('SWIVEL',cH,(0,MY,0)); c=sw.constraints.new('COPY_ROTATION'); c.target=lift; c.use_x=c.use_y=False; m=T(0,MY,0)
    # 固定側: 軸受・後部梁・旋回ラムの支柱・ジャッキ脚・油圧ユニット
    p=Part('Hoist_base',cH); [p.add(ring(84,99.5,z,z+46,64),S_,m) for z in(1286,1560)]; p.add(ring(84,130,1262,1277,64),K,m)
    yb=1800; p.add(body(-440,440,70,84,14,4),K,T(0,yb,62)@X); [p.add(beam((x*150,MY+200,50),(x*150,yb+60,50),80,60,4),'frame') for x in(-1,1)]
    rc=SL['m']*(SL['Zg']+SL['Zp'])/2; f=math.radians(SL['phi']); g=Vector((rc*math.cos(f),MY+rc*math.sin(f),0)); u=Vector((math.cos(f),math.sin(f),0)); MG=T(*g)
    q=rnd(unary_union([Point(0,MY).buffer(130),MultiPoint([(u.x*90,MY+u.y*90),(g.x+u.x*34,g.y+u.y*34)]).convex_hull.buffer(48)]),14).difference(Point(0,MY).buffer(84.3)); p.add(plate(q,lambda a,b,h:Vector((a,b,h)),1277,1258,2,0),K)
    gear(p,MG@R(SL['phi']+180/SL['Zp']),SL['Zp'],SL['m'],10,1297,1323); p.add(cyl(12,1277,1345,24),S_,MG); p.add(body(1276,1342,24,74,8,2),K,T(*(g+u*58))@R(SL['phi'])); p.add(rev([(0,1334),(52,1334),(52,1346),(0,1346)],48),K,MG); canister(p,MG@T(0,0,1345)@R(SL['phi']-90),215,48); cap_plain(p,MG@T(0,0,1560),40)
    for s in(-1,1):
        J=T(s*560,yb,0); foot(p,J@R(90),230,110,96); barrel(p,J@T(0,0,470)@R(180,'X')@R(90),270,36,'std'); rod(p,J@T(0,0,101)@R(90),300,36,21); clamp(p,J@T(0,0,300)@R(-s*90),37,64); p.add(beam((s*430,yb,66),(s*515,yb,300),60,44,4,YV),K); p.add(beam((s*300,yb,92),(s*512,yb,322),30,30,3,YV),G_)
    H=T(-250,yb+45,0); p.add(body(98,330,330,250,30,5),K,H); p.add(body(330,342,342,262,34,3),G_,H); canister(p,H@T(-70,0,340),250,72); block(p,H@T(85,0,340),120,120,90,2); cap_lock(p,H@T(85,-125,220)@R(90,'X'),58); cap_plain(p,H@T(-70,-125,220)@R(90,'X'),52); logo(p,120,'logo_w',lambda u,v,h:H@Vector((-u-0,125.5+h,215+v)),-.5,1)
    blk=Vector((-150,MY+60,1262)); 
    for i,x in enumerate((-22,22)): feed(p,[H@Vector((85+x,64,385)),H@Vector((85+x,150,420)),Vector((-290+x*.6,yb-60,760)),Vector((-292+x*.6,MY+200,1060)),Vector((-262+x*.6,MY+62,1180)),Vector((-150,MY+40+x*.8,1232))],8.5,'hy_hose' if i==0 else 'cable',3)
    p.add(body(-34,34,96,60,10,2),K,T(-104,MY+40,1232)@X@R(90)); p.done()
    # 旋回側: 筒・下部棚・レバー・回転継手からの配管
    p=Part('Hoist_swivel',cH); p.add(ring(100.5,113,1281,1846,72,2),K,m); [p.add(ring(113,119,z,z+22,72,1),G_,m) for z in(1330,1470,1800)]; p.add(ring(113,114.5,1640,1720,72,0),'yellow',m)
    for s in(-1,1):
        P0=m@T(s*190,0,1480); fork(p,P0,34,41,12,58,74,sgn=-1); p.add(beam((s*108,MY,1400),(s*236,MY,1400),92,38,4),K); q=rnd(Polygon([(s*108,1326),(s*108,1382),(s*225,1382)]),3); slab(p,m@R(90)@Matrix.Scale(1,4),Polygon([(-a,b) for a,b in q.exterior.coords]),-9,9,K,1.5)
    gear(p,m,SL['Zg'],SL['m'],101,1298,1322)
    block(p,m@T(0,122,1750)@R(90,'X')@R(180,'Y'),110,70,44,2)
    for s in(-1,1): feed(p,[m@Vector((s*28,160,1750)),m@Vector((s*62,196,1720)),m@Vector((s*140,150,1665)),m@Vector((s*190,66,1604))],7,'hy_hose',1); mesh_sleeve(p,m@T(s*190,0,1500),0.01,0.01,1,.01) if 0 else None
    p.done().parent=sw; o=bpy.data.objects['Hoist_swivel']; o.matrix_parent_inverse=sw.matrix_world.inverted()
    # 昇降側: 横梁と上の二又、水平出しタイ
    p=Part('Hoist_crosshead',cH,lift); p.add(body(-250,250,56,130,16,4),K,m@T(0,0,2390)@X@R(90)); p.add(ring(73.5,116,2352,2430,64,3),K,m)
    for s in(-1,1): fork(p,m@T(s*190,0,2300),34,41,12,58,74); [p.add(bolt(12),'bolt',m@T(s*190+x,y,2418)) for x in(-34,34) for y in(-42,42)]
    for x in(-34,34):
        A=Vector((x,MY-168,2376)); B=Vector((x,830,A0-106)); turnbuckle(p,ax(A,B),(B-A).length,26); fork(p,ax(A,A+YV),24,27,8,40,46); fork(p,T(*B),24,27,8,36,46)
    p.done()
    for s,n in((-1,'L'),(1,'R')): ram('Lift_ram_'+n,cH,(s*190,MY,1480),(s*190,MY,2300),RAM['r'],RAM['rod']/2,560,sw,lift,'shell',YV)
def transfer(cT,at=(-1150,-900),yaw=172):
    """搬送アーム: 開けた炉から靴型を取り出す。人は入らない"""
    mats(); p=Part('Transfer_arm',cT); B=T(at[0],at[1],0)@R(yaw); p.add(rev([(0,0),(230,0),(230,22),(212,34),(120,34),(0,34)],72,2),K,B); bolts(p,10,190,34,14,'bolt',B)
    p.add(rev([(0,30),(128,30),(118,120),(96,190),(96,470),(118,520),(118,560),(0,560)],72,2),K,B); cowl(p,B@R(180),98,205,460,200,win=((0,.5),)); hub(p,B@T(0,0,610)@R(-90,'Y'),142,110); 
    S0=B@T(0,0,800); fork(p,S0,84,96,30,125,170,sgn=-1); N1=S0@R(20,'X'); L1,L2=700,600; link(p,N1,L1,66,86); [blade(p,N1@T(s*43,0,0)@(Matrix() if s>0 else R(180)),110,L1-95,120,10) for s in(1,-1)]
    E_=N1@T(0,0,L1); N2=E_@R(-122,'X'); hub(p,E_,78,150); [slab(p,N2,rnd(Polygon([(-66,-30),(66,-30),(46,L2),(-46,L2)]),14).difference(rnd(Polygon([(-30,130),(32,130),(24,300)]),6)).difference(rnd(Polygon([(-26,330),(20,460),(-22,460)]),6)),*sorted((s*44,s*58)),K,3) for s in(1,-1)]
    canister(p,N2@T(0,0,96),300,40); p.add(cyl(24,390,L2-60,40),C_,N2)
    strut(p,(S0@Vector((0,-128,-60))),(N1@Vector((0,-40,470))),32,19,330,'blade',S0.to_3x3()@XV); fork(p,S0@T(0,-128,-60)@R(-90,'X')@R(180,'X'),30,32,12,40,60)
    strut(p,(N1@Vector((0,92,330))),(E_@R(-122,'X')@Vector((0,92,-10))),26,15,300,'std',S0.to_3x3()@XV)
    W=N2@T(0,0,L2); N3=knuckle(p,W,44,54,-48); G=N3@T(0,0,84); cap_bolt(p,G@T(0,0,-6),78,8); p.add(cyl(60,24,74,48),K,G); p.add(ring(60,63,44,50,48,.4),A_,G)
    for i in range(3):
        N=G@R(120*i)@T(0,58,74); fork(p,N,20,24,8,1,30,sgn=-1) if 0 else None
        for a,l,r in((-34,96,19),(40,84,17),(34,60,14)): N=N@R(a,'X'); link(p,N,l,r,24,win=False); N=N@T(0,0,l)
        p.add(loft([(0,rr(22,24,8)),(34,rr(20,20,7)),(54,rr(14,8,3))]),'cable',N@R(24,'X'))
    P=[B@Vector((70,-90,420)),B@Vector((95,-190,640)),S0@Vector((90,-120,120)),N1@Vector((86,-92,380)),N1@Vector((92,-96,640)),E_@Vector((88,-70,60)),N2@Vector((82,-60,180)),N2@Vector((74,-52,420))]; feed(p,P,10,'hy_hose',4); feed(p,[q+(B.to_3x3()@Vector((14,-16,0))) for q in P],8,'cable',4)
    p.done(); return p

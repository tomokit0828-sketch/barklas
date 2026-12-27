"""機構部品集: 油圧シリンダ・ダンパ・関節・リンク・キャップ (単位 mm、局所+Z=部品の軸、原点=ピン中心)
参考画像の部品構成(黒い外殻+研磨ロッド+二面幅の関節)を下敷きに、この装置の荷重・ストロークから寸法を決めた独自形状。"""
import bpy,math
from kit import *
import kit
from shapely.geometry import Polygon,Point,box as sbox,MultiPoint
from shapely.ops import unary_union
from shapely import affinity
K,G_,C_,S_,A_='hy_blk','hy_blk2','hy_rod','steel_b','accent'
def mats():
    if K in MATS: return
    mat(K,'#36373a',.25,.42,'steel',coat=.10,wear=.08); mat(G_,'#4a4c50',.45,.44,'steel',wear=.10); mat(C_,'#d5d6d8',1,.09,'steel'); mat('hy_hose',LOGO['color'],0,.42,'rubber')
# ---- 形づくり ----
def rr(w,d,r,n=12,ch=0):
    """角丸四角(点数固定 4n)。w=d=2r で真円"""
    r=min(r,w/2,d/2)-1e-4; o=[]
    for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        for k in range(n): a=math.radians(90*i+90*k/(n-1)); o.append((sx*(w/2-r)+r*math.cos(a),sy*(d/2-r)+r*math.sin(a)))
    return o
def loft(sec):
    """[(z,輪郭)] または [(z,輪郭,dx,dy)] を順に張った閉立体"""
    v=[];f=[];n=len(sec[0][1])
    for s in sec: dx,dy=(s[2:]+(0,0))[:2] if len(s)>2 else (0,0); v+=[Vector((x+dx,y+dy,s[0])) for x,y in s[1]]
    for i in range(len(sec)-1):
        for k in range(n): a=i*n+k; b=i*n+(k+1)%n; f.append((a,b,b+n,a+n))
    return v,f+[tuple(reversed(range(n))),tuple(range((len(sec)-1)*n,len(sec)*n))]
def body(z0,z1,w,d,r,c=3):
    """縁を丸めた柱"""
    return loft([(z0,rr(w-2*c,d-2*c,r-c)),(z0+c*.3,rr(w-c*.6,d-c*.6,r-c*.3)),(z0+c,rr(w,d,r)),(z1-c,rr(w,d,r)),(z1-c*.3,rr(w-c*.6,d-c*.6,r-c*.3)),(z1,rr(w-2*c,d-2*c,r-c))])
def rnd(P,r): return P.buffer(-r).buffer(2*r).buffer(-r)
def slab(p,M,poly,x0,x1,m,c=1.5,step=0):
    """(y,z)平面の輪郭を x方向へ押し出す"""
    for q in getattr(poly,'geoms',[poly]):
        q=q.simplify(.05); p.add(plate(q,lambda u,v,h:Vector((h,u,v)),x1,(x0+x1)/2,c,step),m,M); p.add(plate(q,lambda u,v,h:Vector((h,u,v)),x0,(x0+x1)/2,-c,step),m,M)
X=R(90,'Y')          # +Z → +X
def pin(p,M,r,w,m=S_):
    """ピン+抜け止めのボルト蓋 (軸は局所X)"""
    p.add(cyl(r,-w/2-2,w/2+2,32),m,M@X)
    for s in(1,-1):
        N=M@X@(R(180,'X') if s<0 else Matrix()); p.add(rev([(0,w/2),(r*1.55,w/2),(r*1.55,w/2+r*.28),(r*1.35,w/2+r*.46),(r*.85,w/2+r*.46),(r*.78,w/2+r*.30),(0,w/2+r*.30)],40,.6),K,N); p.add(cyl(r*.42,w/2+r*.3,w/2+r*.52,6,.4),S_,N)
def eye(p,M,Ro,w,h,base,m=K,bore=None):
    """単耳: 穴のまわりの丸みから台座 base=(幅) へ太る"""
    b=bore or Ro*.48; q=unary_union([Point(0,0).buffer(Ro,24),Polygon([(-Ro*.94,-Ro*.25),(Ro*.94,-Ro*.25),(base/2,h),(-base/2,h)])]).convex_hull.difference(Point(0,0).buffer(b*1.18,20)); slab(p,M,q,-w/2,w/2,m,min(2,w*.12)); p.add(ring(b,b*1.18,-w/2-1.5,w/2+1.5,36,.6),S_,M@X)
def fork(p,M,Ro,wi,t,h,base,m=K,bore=None,sgn=1):
    """二又: 内幅 wi、板厚 t、根元は h (sgn=-1 で下向き)"""
    b=bore or Ro*.48; F=M@(R(180,'X') if sgn<0 else Matrix())
    q=rnd(unary_union([Point(0,0).buffer(Ro,24),Polygon([(-Ro*.96,0),(Ro*.96,0),(base/2,h),(-base/2,h)])]),2).difference(Point(0,0).buffer(b,20)); 
    for s in(1,-1): slab(p,F,q,*sorted((s*wi/2,s*(wi/2+t))),m,min(2,t*.15)); p.add(ring(b*1.02,Ro*.78,wi/2+t-1,wi/2+t+2.5,36,.8),G_,F@X@(Matrix() if s>0 else R(180,'X')))
    p.add(body(h-2,h+Ro*.55,wi+2*t,base,Ro*.3,2.5),m,F); pin(p,F,b*.98,wi+2*t+4)
def boss(p,M,r,h=9): p.add(cyl(r*1.5,-3,h*.4,28,1),G_,M); p.add(cyl(r*1.25,h*.4,h,6,.8),S_,M); p.add(cyl(r*.8,h,h+4,20,.6),S_,M)
def lines(p,M,r,w,z0,z1,n,m=G_):
    """円筒の締め代の溝(細い帯)"""
    for i in range(n): z=z0+(z1-z0)*i/max(1,n-1); p.add(ring(r-.5,r+w,z-1.6,z+1.6,56,.5),m,M)
# ---- シリンダ ----
def barrel(p,M,L,r,style='std',w=None,port=0,hose_=True,own=True):
    """胴。原点=下ピン、z=L が口金の先。own=耳を付ける"""
    w=w or r*.95; Ro=r*.92; h=r*1.35
    if own: eye(p,M,Ro,w,h,r*1.7)
    z=h-2; p.add(loft([(z,rr(w,r*1.7,r*.25)),(z+r*.35,rr(r*1.75,r*1.85,r*.5)),(z+r*.85,rr(2.16*r,2.16*r,1.08*r)),(z+r*1.25,rr(2.16*r,2.16*r,1.08*r)),(z+r*1.4,rr(2*r,2*r,r))]),K,M); z+=r*1.4
    g=L-r*1.25; p.add(rev([(0,z-1),(r,z-1),(r,g),(r*1.0,g+1),(0,g+1)],64,0),K,M)
    p.add(rev([(r*.62,g),(r*1.12,g),(r*1.12,g+r*.42),(r*1.04,g+r*.47),(r*1.04,g+r*.60),(r*1.12,g+r*.65),(r*1.12,g+r*.98),(r*.92,g+r*1.12),(r*.92,L-2),(r*.78,L),(r*.62,L)],64,1),K,M); bolts(p,8,r*.99,g+r*.98,max(3,r*.13),'bolt',M)
    P=M@R(port); a=z+r*.35; b=g-r*.35       # +Y 側に油口と配管
    for q in(a,b): p.add(body(-r*.34,r*.34,r*.62,r*.46,r*.12,1.5),G_,P@T(0,r*1.02,q)); boss(p,P@T(0,r*1.22,q)@R(-90,'X'),r*.13,r*.2)
    if style=='std':
        lines(p,M,r,1.6,z+r*.9,g-r*.9,3); p.add(sweep(smooth([Vector((r*.45,r*1.08,a)),Vector((r*.45,r*1.16,a+r*.6)),Vector((r*.45,r*1.16,b-r*.6)),Vector((r*.45,r*1.08,b))],8),r*.075,10),S_,P)
        for q in(a*.7+b*.3,a*.3+b*.7): p.add(body(-r*.12,r*.12,r*.34,r*.36,r*.06,1),G_,P@T(r*.45,r*1.06,q))
    p.add(ring(r*.99,r*1.035,z+r*.12,z+r*.22,56,.4),A_ if style!='slim' else G_,M)
    if style=='slim':
        p.add(loft([(z,rr(2*r,2*r,r)),(z+r*.5,rr(2.3*r,2.3*r,1.15*r)),(g-r*1.2,rr(2.3*r,2.3*r,1.15*r)),(g-r*.4,rr(2*r,2*r,r))]),K,M)
        for i in range(6): p.add(box(r*.2,3,(g-z)*.42,1),G_,M@R(60*i)@T(0,r*1.15,(z+g)/2-r*.3))
    if style=='shell': cowl(p,P@R(180),r*1.10,z+r*.1,g+r*.2,215,m=K,win=((-.62,.55),(.62,.55)))
    if style=='blade': 
        for s in(1,-1): blade(p,P@R(90*s)@T(r*1.10,0,0),z+r*.1,L+r*.2,r*1.55,r*.16)
    return dict(a=P@Vector((0,r*1.22+r*.2+4,a)),b=P@Vector((0,r*1.22+r*.2+4,b)))
def rod(p,M,L,r,rr_,style='std',w=None,forked=False,own=True):
    """ロッド。原点=先端ピン、z=L まで胴へ入る。r=胴半径 rr_=ロッド半径"""
    w=w or r*.95; Ro=r*.88; h=r*1.25
    if own: (fork if forked else eye)(p,M,Ro,*((w,r*.3) if forked else (w,)),h,r*1.55)
    z=h+(Ro*.5 if forked else -2); p.add(loft([(z,rr(w,r*1.5,r*.25)),(z+r*.45,rr(1.5*r,1.5*r,.75*r)),(z+r*.75,rr(1.4*r,1.4*r,.7*r))]),K,M); z+=r*.75
    p.add(cyl(r*.80,z,z+r*.42,6,1.5),G_,M); p.add(cyl(rr_*1.12,z+r*.42,z+r*.62,40,1),S_,M); p.add(cyl(rr_,z,L,56,1),C_,M)
def cowl(p,M,r,z0,z1,deg,t=None,m=K,win=()):
    """筒を抱く外殻(角丸の窓つき、中心は+Y)"""
    t=t or r*.09; W=math.radians(deg)*r; H=z1-z0; c=min(W,H)*.10
    q=rnd(Polygon([(-W/2,z0),(W/2,z0),(W/2,z1-H*.16),(W*.30,z1),(-W*.30,z1),(-W/2,z1-H*.16)]),c)
    for x,s in win: q=q.difference(rnd(sbox(x*W/2-W*.055,z0+H*(.5-s/2),x*W/2+W*.055,z0+H*(.5+s/2)),W*.04))
    mp=lambda u,v,h:Vector(((r+h)*math.sin(u/r),(r+h)*math.cos(u/r),v)); p.add(plate(q.segmentize(r*.2),mp,t,0,t*.25,r*.22),m,M)
    for x in(-.40,.40):
        for v in(z0+H*.10,z1-H*.24): a=math.degrees(x*W/r); p.add(bolt(max(3,r*.12)),'bolt',M@R(-a)@T(0,r+t-.4,v)@R(-90,'X'))
def blade(p,M,z0,z1,w,t,m=K,win=True):
    """側板: 三角窓で肉抜きした骨組み (板の面は局所YZ)"""
    H=z1-z0; q=rnd(Polygon([(-w*.42,z0),(w*.42,z0),(w*.62,z0+H*.22),(w*.62,z0+H*.62),(w*.34,z1),(-w*.18,z1),(-w*.50,z0+H*.70),(-w*.50,z0+H*.16)]),w*.10)
    if win:
        for i,(a,b) in enumerate(((.20,.36),(.41,.57),(.62,.78))):
            u,v=z0+H*a,z0+H*b; tri=Polygon([(-w*.30,u),(w*.40,u),(w*.40,v)] if i%2 else [(-w*.30,u),(w*.40,v),(-w*.30,v)]); q=q.difference(rnd(tri,w*.05))
    slab(p,M,q,0,t,m,t*.2)
    for y,z in((0,z0+H*.10),(0,z1-H*.09)): p.add(bolt(max(4,w*.12)),'bolt',M@T(t,y,z)@X)
def spring(p,M,Rm,d,z0,z1,n,m=C_): p.add(helix(Rm,d/2,z0,z1,n,10,30),m,M)
def seat(p,M,r,z,s=1,m=K): p.add(rev([(0,z),(r,z),(r,z+s*r*.10),(r*.92,z+s*r*.16),(r*.62,z+s*r*.16),(r*.55,z+s*r*.30),(0,z+s*r*.30)],56,1),m,M)
def coil(p,M,L,Rm,d,n,rb,ends=True):
    """コイルオーバー: 外ばね+内ダンパ。z=0..L"""
    if ends: eye(p,M,rb*1.0,rb*1.0,rb*1.2,rb*1.7); eye(p,M@T(0,0,L)@R(180,'X'),rb*1.0,rb*1.0,rb*1.2,rb*1.7); a,b=rb*1.2,L-rb*1.2
    else: a,b=0,L
    R_=Rm+d*.75; seat(p,M,R_,a); seat(p,M@T(0,0,b)@R(180,'X'),R_,0); H=b-a; e=R_*.16
    p.add(rev([(0,a),(rb,a),(rb,a+H*.52),(rb*.85,a+H*.56),(0,a+H*.56)],48,1),K,M); lines(p,M,rb,2,a+H*.34,a+H*.48,4,S_); p.add(cyl(rb*.52,a+H*.5,b-e,40),C_,M); p.add(rev([(rb*.55,b-e-H*.10),(rb*.9,b-e-H*.10),(rb*.98,b-e),(rb*.55,b-e)],40,1),'cable',M); spring(p,M,Rm,d,a+e+d/2,b-e-d/2,n)
def turnbuckle(p,M,L,r):
    """両端に角形の締結塊をもつ長さ調整タイ (中央胴を回すと伸縮)"""
    for F in(M,M@T(0,0,L)@R(180,'X')):
        eye(p,F,r*.9,r*.95,r*1.2,r*1.6); z=r*1.15; p.add(loft([(z,rr(r*1.0,r*1.6,r*.2)),(z+r*.3,rr(r*1.8,r*1.8,r*.35)),(z+r*2.2,rr(r*1.8,r*1.8,r*.35)),(z+r*2.6,rr(r*1.2,r*1.2,r*.6))]),K,F)
        for i in range(4): p.add(body(z+r*.45,z+r*2.05,r*.95,r*.22,r*.08,1.5),G_,F@R(90*i)@T(0,r*.95,0)); [p.add(bolt(max(3,r*.16)),'bolt',F@R(90*i)@T(x,r*1.05,z+q)@R(-90,'X')) for x in(-r*.28,r*.28) for q in(r*.75,r*1.75)]
        p.add(cyl(r*.42,z+r*2.5,L/2,40),C_,F); p.add(cyl(r*.66,z+r*2.75,z+r*3.1,6,1),S_,F)
    a=r*4.7; p.add(rev([(0,a),(r*.62,a),(r*1.05,a+r*.7),(r*1.05,L-a-r*.7),(r*.62,L-a),(0,L-a)],64,2),K,M); lines(p,M,r*1.05,1.4,a+r*1.0,L-a-r*1.0,2); [p.add(cyl(r*.14,r*.9,r*1.09,16,.3),'hy_rod',M@T(0,0,L/2)@R(90*i)@X) for i in range(4)]
def tele(p,M,L,r):
    """三段の伸縮脚"""
    eye(p,M,r*.8,r*.9,r*1.2,r*1.5); z=r*1.1; cs=((1.0,.42),(.80,.68),(.62,.90)); 
    for i,(k,e) in enumerate(cs): p.add(rev([(0,z),(r*k,z),(r*k,L*e-r*.3),(r*k*1.10,L*e-r*.26),(r*k*1.10,L*e),(0,L*e)],56,1.2),K if i<2 else C_,M)
    eye(p,M@T(0,0,L)@R(180,'X'),r*.6,r*.7,L*.1,r*.9)
def canister(p,M,L,r):
    """ポンプ/モータの缶: 冷却溝と端子箱"""
    P=[(0,0),(r*.86,0),(r*.86,r*.12),(r,r*.2)]; n=5
    for i in range(n): z=L*.10+i*L*.06; P+=[(r,z),(r*.94,z+L*.008),(r*.94,z+L*.03),(r,z+L*.038)]
    p.add(rev(P+[(r,L*.72),(r*.9,L*.76),(r*.9,L*.80),(r*.96,L*.82),(r*.96,L*.95),(r*.86,L),(0,L)],64,1),K,M); p.add(body(L*.44,L*.70,r*1.1,r*.5,r*.12,2),G_,M@T(0,r*.86,0)); [p.add(bolt(r*.10),'bolt',M@T(x,r*1.10,z)@R(-90,'X')) for x in(-r*.42,r*.42) for z in(L*.475,L*.665)]; p.add(ring(r*.9,r*.95,L*.765,L*.785,64,.4),C_,M)
# ---- 関節・リンク ----
def link(p,M,L,r,w,m=K,dog=0,win=True):
    """二点リンク。dog=途中の折れ量"""
    c=(dog,L*.5); q=rnd(unary_union([MultiPoint([(0,0),c]).convex_hull.buffer(r*.86),MultiPoint([c,(0,L)]).convex_hull.buffer(r*.86),Point(0,0).buffer(r),Point(0,L).buffer(r)]),r*.3)
    q=q.difference(Point(0,0).buffer(r*.45)).difference(Point(0,L).buffer(r*.45)); slab(p,M,q,-w/2,w/2,m,min(2.2,w*.12))
    if win and L>4*r and not dog:
        for s in(1,-1): slab(p,M,rnd(sbox(-r*.42,L*.5-(L-3.2*r)/2,r*.42,L*.5+(L-3.2*r)/2),r*.2),*sorted((s*w/2,s*(w/2+2.5))),G_,.8)
    for z in(0,L): pin(p,M@T(0,0,z),r*.44,w+3)
def knuckle(p,M,r,w,a=0):
    """屈曲関節: 二又の中で単耳が角度 a だけ曲がる。戻り値=先端側の座標系"""
    fork(p,M,r,w,r*.32,r*1.3,r*1.6,sgn=-1); N=M@R(a,'X'); eye(p,N,r*.95,w-3,r*1.35,r*1.6); p.add(body(r*1.3,r*1.9,w*1.35,r*1.7,r*.3,2.5),K,N); return N
def yoke(p,M,W,r,t,h):
    """U字の掛け金具"""
    q=rnd(Polygon([(-W/2-t,0),(-W/2-t*.6,h),(-W/2+t*.5,h+t*.4),(W/2-t*.5,h+t*.4),(W/2+t*.6,h),(W/2+t,0),(W/2,0),(W/2-t*.4,h-t*.9),(-W/2+t*.4,h-t*.9),(-W/2,0)]),t*.18); slab(p,M@R(90),q,-r,r,K,2)
    for s in(1,-1): p.add(cyl(r*.9,-t*.75,t*.75,32),G_,M@T(-s*(W/2+t*.5),0,0)@X); p.add(cyl(r*.42,-t*.85,t*.85,20),S_,M@T(-s*(W/2+t*.5),0,0)@X)
def clamp(p,M,r,w,m=K):
    """割り締めバンド (管の外周、軸=Z)"""
    p.add(ring(r,r*1.18,-w/2,w/2,64,1.5),m,M)
    for s in(1,-1): p.add(body(-w/2,w/2,r*.16,r*.42,r*.05,1.5),m,M@T(s*r*.11,r*1.26,0)); 
    for z in(-w*.25,w*.25): p.add(cyl(r*.06,-r*.24,r*.24,12),'bolt',M@T(0,r*1.32,z)@X); p.add(cyl(r*.10,r*.19,r*.27,6,.4),'bolt',M@T(0,r*1.32,z)@X)
def block(p,M,w,d,h,n=2):
    """配管ブロック"""
    p.add(body(0,h,w,d,min(w,d)*.16,2.5),K,M); [boss(p,M@T((i-(n-1)/2)*w/n,d/2-1,h*.5)@R(-90,'X'),min(w/n,h)*.16,9) for i in range(n)]; [p.add(bolt(min(w,d)*.12),'bolt',M@T(x*w*.38,y*d*.34,h)) for x in(-1,1) for y in(-1,1)]
def hub(p,M,r,w):
    """減速機つき旋回軸"""
    p.add(rev([(0,-w/2),(r*.9,-w/2),(r,-w*.40),(r,-w*.08),(r*.955,-w*.05),(r*.955,w*.05),(r,w*.08),(r,w*.40),(r*.9,w/2),(r*.72,w/2),(r*.70,w*.44),(r*.50,w*.44),(r*.48,w*.5),(0,w*.5)],72,1.2),K,M@X); bolts(p,8,r*.60,w*.44,r*.09,'bolt',M@X); p.add(ring(r*.955,r*.985,-w*.03,w*.03,72,.3),A_,M@X)
def foot(p,M,L,w,h):
    """接地足: 斜面の足板+足首"""
    q=rnd(Polygon([(-L*.40,0),(L*.60,0),(L*.60,h*.18),(L*.12,h*.72),(-L*.16,h*.72),(-L*.40,h*.36)]),h*.06); slab(p,M,q,-w/2,w/2,K,3)
    for s in(1,-1): slab(p,M,rnd(Polygon([(-L*.28,h*.16),(L*.44,h*.16),(L*.08,h*.54),(-L*.14,h*.54)]),h*.05),*sorted((s*w/2,s*(w/2+3))),G_,1); [p.add(bolt(h*.09),'bolt',M@T(s*(w/2+3),y,h*.24)@R(90*s,'Y')) for y in(-L*.2,L*.3)]
    p.add(body(-3,2,w*.96,L*.96,6,1),'cable',M@T(0,L*.10,0)); fork(p,M@T(0,0,h*1.05),h*.20,w*.30,w*.12,h*.34,h*.42,sgn=-1)
# ---- キャップ ----
def cap_bolt(p,M,r,n=8):
    p.add(rev([(0,0),(r,0),(r,r*.22),(r*.93,r*.30),(r*.70,r*.34),(r*.66,r*.46),(r*.55,r*.50),(r*.50,r*.44),(0,r*.44)],72,1),K,M)
    for i in range(n): N=M@R(360*i/n)@T(r*.83,0,0); p.add(cyl(r*.115,r*.05,r*.36,24,1),G_,N); p.add(bolt(r*.12),'bolt',N@T(0,0,r*.35))
def cap_latch(p,M,r):
    """回し取っ手つきの点検蓋"""
    p.add(rev([(0,0),(r,0),(r,r*.10),(r*.92,r*.20),(r*.80,r*.20),(r*.76,r*.12),(r*.50,r*.12),(r*.46,r*.18),(r*.42,r*.18),(r*.40,r*.08),(0,r*.08)],72,.8),K,M); p.add(body(-r*.09,r*.09,r*.62,r*.17,r*.07,1.2),G_,M@T(0,0,r*.17)@R(90,'X')); p.add(ring(r*.80,r*.84,r*.195,r*.215,72,.2),S_,M); [p.add(bolt(r*.07),'bolt',M@R(120*i+30)@T(r*.63,0,r*.12)) for i in range(3)]
def cap_lock(p,M,r):
    """四つ爪の圧力蓋"""
    p.add(rev([(0,0),(r,0),(r,r*.10),(r*.94,r*.16),(r*.78,r*.16),(r*.75,r*.09),(0,r*.09)],72,1),K,M)
    for i in range(4): N=M@R(90*i+45); q=rnd(Polygon([(-r*.30,r*.70),(r*.30,r*.70),(r*.24,r*1.04),(-r*.24,r*1.04)]),r*.04); p.add(plate(q,lambda u,v,h:Vector((u,v,h)),r*.24,r*.02,1.5,0),K,N); p.add(bolt(r*.08),'bolt',N@T(0,r*.87,r*.24))
    q=rnd(unary_union([sbox(-r*.55,-r*.13,r*.55,r*.13),sbox(-r*.13,-r*.42,r*.13,r*.42),Point(0,0).buffer(r*.30)]),r*.05); p.add(plate(q,lambda u,v,h:Vector((u,v,h)),r*.17,r*.06,1.2,0),G_,M); p.add(cyl(r*.12,r*.1,r*.22,6,.8),S_,M)
def cap_plain(p,M,r): p.add(rev([(0,0),(r,0),(r,r*.10),(r*.95,r*.16),(r*.72,r*.18),(r*.70,r*.15),(r*.67,r*.15),(r*.65,r*.18),(0,r*.18)],72,1),K,M); [p.add(cyl(r*.045,r*.14,r*.17,16,.2),'bolt',M@R(180*i)@T(r*.84,0,0)) for i in(0,1)]
# ---- 被覆 ----
def mesh_sleeve(p,M,r,L,n=14,d=2.4,m=S_):
    """編み線の保護筒"""
    t=L/(2*math.pi*r)*1.0
    for i in range(n):
        for s in(1,-1): k=max(12,int(L/6)); p.add(sweep([Vector(((r+s*.6*d*math.cos(q*n*t))*math.cos(s*q*t+2*math.pi*i/n),(r+s*.6*d*math.cos(q*n*t))*math.sin(s*q*t+2*math.pi*i/n),L*j/k)) for j in range(k+1) for q in(2*math.pi*j/k*.5,)],d/2,6),m,M)
def feed(p,P,r,m='hy_hose',clips=2):
    """油圧ホース: 両端に補強ブーツ、途中に留め具"""
    Q=smooth(P,14); q=resample(Q,8); p.add(sweep(q,r,14),m); n=len(q); e=max(2,int(n*.14))
    for a in(q[:e],q[-e:]): p.add(sweep(a,r*1.45,14,.8),'cable')
    for i in range(clips): k=int(n*(i+1)/(clips+1)); k=min(max(1,k),n-2); p.add(ring(r*.98,r*1.5,-r*.9,r*.9,20,.6),K,frame(q[k+1]-q[k-1],0,q[k]))
    for a,b in((q[0],q[1]),(q[-1],q[-2])): p.add(cyl(r*1.7,-4,r*1.4,6,.8),S_,frame(b-a,0,a))
# ---- 動く組: 胴とロッドを別オブジェクトにし、互いに向き合わせる ----
def place(p,coll,Mw,parent=None,track=None):
    """局所座標で作った Part をワールド行列 Mw(mm)へ置く"""
    ob=bpy.data.objects.new(p.name,p.mesh()); coll.objects.link(ob); W=Mw.copy(); W.translation*=S; ob.matrix_world=W
    if parent: ob.parent=parent; ob.matrix_parent_inverse=parent.matrix_world.inverted()
    if track: c=ob.constraints.new('DAMPED_TRACK'); c.target=track; c.track_axis='TRACK_Z'
    p.reg(Mw); return ob
def null(name,coll,loc,parent=None):
    o=bpy.data.objects.new(name,None); o.empty_display_size=.03; coll.objects.link(o); o.location=Vector(loc)*S; bpy.context.view_layer.update()
    if parent: o.parent=parent; o.matrix_parent_inverse=parent.matrix_world.inverted()
    return o
def ram(name,coll,A,B,r,rd,Lb,pa=None,pb=None,style='std',up=Vector((0,0,1)),port=0,Lr=None,forked=False,w=None):
    """シリンダ1本。A=胴のピン B=ロッドのピン(閉じた位置) Lb=胴の長さ"""
    A,B=Vector(A),Vector(B); D=B-A; na=null(name+'_A',coll,A,pa); nb=null(name+'_B',coll,B,pb)
    a=Part(name+'_barrel',coll); barrel(a,Matrix(),Lb,r,style,w,port); b=Part(name+'_rod',coll); rod(b,Matrix(),Lr or D.length-r*2.9,r,rd,w=w,forked=forked)
    return place(a,coll,frame(D,0,A,up),pa,nb),place(b,coll,frame(-D,0,B,up),pb,na)

# ================= 部品表 =================
def catalog():
    """(品名, 大きさの目安, 生成関数)"""
    I=Matrix(); L=[]
    def ad(n,f): L.append((n,f))
    ad('LIFT RAM',lambda p:(barrel(p,I,390,54,'shell'),rod(p,T(0,0,620)@R(180,'X'),400,54,32)))
    ad('SLEW RAM',lambda p:(barrel(p,I,320,42,'std'),rod(p,T(0,0,530)@R(180,'X'),300,42,23,forked=True)))
    ad('SLIM RAM',lambda p:(barrel(p,I,350,33,'slim'),rod(p,T(0,0,540)@R(180,'X'),300,33,18)))
    ad('BLADE RAM',lambda p:(barrel(p,I,370,50,'blade'),rod(p,T(0,0,600)@R(180,'X'),330,50,30)))
    ad('TIE STRUT',lambda p:turnbuckle(p,I,620,48)); ad('COIL DAMPER',lambda p:coil(p,I,460,50,11,9,32)); ad('TELESCOPIC LEG',lambda p:tele(p,I,560,58))
    ad('MOTOR CAN',lambda p:canister(p,I,320,85)); ad('SLEW HUB',lambda p:hub(p,T(0,0,100),100,110)); ad('KNUCKLE',lambda p:knuckle(p,T(0,0,120),40,46,40)); ad('YOKE',lambda p:yoke(p,I,130,18,26,130)); ad('SPLIT CLAMP',lambda p:clamp(p,T(0,0,60),72,60))
    ad('STRAIGHT LINK',lambda p:link(p,I,300,30,34)); ad('BENT LINK',lambda p:link(p,I,280,30,30,dog=70)); ad('FORK END',lambda p:fork(p,I,38,40,14,62,70)); ad('EYE END',lambda p:(eye(p,I,38,42,62,72),p.add(cyl(26,58,120,40),K),p.add(cyl(17,118,170,40),C_)))
    ad('PORT BLOCK',lambda p:block(p,I,170,80,90,3)); ad('LEVEL FOOT',lambda p:foot(p,I,260,110,120)); ad('SIDE FRAME',lambda p:blade(p,I,0,420,150,18)); ad('ROD COWL',lambda p:cowl(p,I,56,0,340,210,win=((-.62,.5),(.62,.5))))
    ad('BOLTED CAP',lambda p:cap_bolt(p,T(0,0,0)@R(70,'X'),100)); ad('LATCH CAP',lambda p:cap_latch(p,R(70,'X'),100)); ad('LOCK CAP',lambda p:cap_lock(p,R(70,'X'),110)); ad('PLAIN CAP',lambda p:cap_plain(p,R(70,'X'),90))
    ad('BRAID SLEEVE',lambda p:mesh_sleeve(p,I,60,300)); ad('FEED HOSE',lambda p:feed(p,[Vector(q) for q in((0,0,0),(0,0,90),(60,0,210),(40,0,330),(0,0,420))],11))
    def finger(p):
        N=I
        for i,(a,r) in enumerate(((0,26),(28,23),(34,20))): N=N@R(a,'X'); link(p,N,120-i*18,r,30-i*3,win=False); N=N@T(0,0,120-i*18)
        p.add(loft([(0,rr(26,34,9)),(60,rr(20,26,8)),(84,rr(8,10,3))]),K,N@R(30,'X'))
    ad('GRIP FINGER',finger)
    ad('BALL JOINT',lambda p:(p.add(rev([(0,0),(44,0),(44,16),(30,30),(22,52),(0,52)],56),K),p.add(rev([(max(0,26*math.sin(math.radians(a))),74-26*math.cos(math.radians(a))) for a in range(0,181,10)],48,0),C_),p.add(rev([(27,62),(38,62),(38,92),(24,92)],56),K,T(0,0,0)),p.add(cyl(15,96,170,32),C_),p.add(cyl(26,168,190,6),G_)))
    ad('JACK LEG',lambda p:(foot(p,I,220,100,110),barrel(p,T(0,0,470)@R(180,'X'),260,38,'std'),rod(p,T(0,0,115),300,38,22)))
    ad('DRUM MOTOR',lambda p:(canister(p,I,230,64),p.add(cyl(20,-50,2,32),C_),cap_bolt(p,T(0,0,226),58,6)))
    return L
if __name__=='__main__':       # 部品表の画像: python hydra.py out.png [w] [samples] [first:last]
    import sys; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; kit.FONT=kit.FONT_LOGO=kit.font()
    for n,c,m,r in(('dark','#23262c',.9,.38),('gun','#4b515b',1,.3),('steel_b','#8d939d',1,.25),('bolt','#a5a9b1',1,.28)): mat(n,c,m,r)
    mat('cable','#101113',0,.45,'rubber'); mat('accent',LOGO['color'],0,.3,'alu'); mat('logo_w','#e4e4e6',0,.5,'none',emit=.8); mats()
    L=catalog(); c=bpy.data.collections.new('c'); sc.collection.children.link(c); COL=6; CW,CH=1.0,1.62; X0_=-COL*500; rows=math.ceil(len(L)/COL)
    for i,(n,f) in enumerate(L):
        p=Part(f'{i+1:02d}_{n}',c); f(p); zs=[v.z for v in p.v]; xs=[v.x for v in p.v]; ys=[v.y for v in p.v]; h=max(zs)-min(zs); k=min(1.32/(h*S),.86/((math.hypot(max(xs)-min(xs),max(ys)-min(ys)))*S),2.9); o=p.done(); x=(i%COL-(COL-1)/2)*CW; z=-(i//COL)*CH
        o.matrix_world=Matrix.Translation((x,0,z+.10))@Matrix.Scale(k,4)@Matrix.Rotation(math.radians(218 if 'CAP' not in n else 18),4,'Z')@Matrix.Translation(-Vector(((max(xs)+min(xs))/2,(max(ys)+min(ys))/2,(max(zs)+min(zs))/2))*S)
        q=Part('t',c); text(q,f'{i+1:02d} {n}',52,'logo_w',T(x*1000,-20,z*1000-655)@R(90,'X')); q.done()
    q=Part('t',c); logo(q,900,'logo_w',lambda u,v,h:Vector((X0_+650+u,-h,1330+v)),0,1); text(q,'SPC-1000 MECHANISM PARTS',150,'logo_w',T(-X0_-2050,0,1330)@R(90,'X')); q.done()
    w=bpy.data.worlds.new('w'); sc.world=w; b=w.node_tree.nodes['Background']; b.inputs[0].default_value=(.42,.42,.43,1)
    for loc,e,s in(((-5,-7,5),1700,4),((7,-6,-2),900,5),((0,-3,9),1200,6)):
        l=bpy.data.lights.new('a','AREA'); l.energy=e; l.size=s; a=bpy.data.objects.new('a',l); a.location=loc; a.rotation_euler=(Vector((0,0,-1))-a.location).to_track_quat('-Z','Y').to_euler(); c.objects.link(a)
    cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=COL*CW+.3; cam.sensor_fit='HORIZONTAL'; co=bpy.data.objects.new('c',cam); top=1.95; bot=-(rows-1)*CH-.80; co.location=(0,-20,(top+bot)/2); co.rotation_euler=(math.pi/2,0,0); c.objects.link(co); sc.camera=co
    W=int(sys.argv[2]) if len(sys.argv)>2 else 1600; r=sc.render; r.engine='CYCLES'; r.resolution_x=W; r.resolution_y=int(W*(top-bot)/(COL*CW+.3)); sc.cycles.samples=int(sys.argv[3]) if len(sys.argv)>3 else 12; sc.cycles.use_denoising=True; sc.view_settings.view_transform='Khronos PBR Neutral'; r.filepath=sys.argv[1]; bpy.ops.render.render(write_still=True); print('parts',len(L),'faces',sum(len(o.data.polygons) for o in c.objects if o.type=='MESH'))

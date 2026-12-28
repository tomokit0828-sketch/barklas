"""用途の定義と、それに基づく造形。
SPC-1000 = プラズマCVD 炭素繊維成長炉。
  C2H2(原料) + NH3/H2(調整) を頂部ICPと4基のECRでプラズマ化し、台に載せた靴型の表面へ炭素繊維を直接生やす(縫い目のないアッパー)。
  余長の繊維束は差動排気シールの付いた引出し口から大気側へ出し、巻取機でボビンに巻く。
machine(): 本体側 (build.py から)   lab(): 工程に沿った設備 (real.hall から)   counter(v): 成長長さ表示"""
import math,random,os,bpy
from mathutils import Vector,Matrix
import kit; from kit import *
HERE=os.path.dirname(os.path.abspath(__file__))
def materials():
    for q in bpy.data.materials: MATS.setdefault(q.name,(q,0))
    for a,k in ((('cf','#08080a',0,.42,'plastic'),{}),(('last','#dcd8cc',.05,.46,'steel'),{}),(('alumina','#e6e2d8',0,.4,'quartz'),{}),(('seg_off','#1a1b1d',0,.4,'none'),{}),(('board','#f1f1ee',0,.12,'none'),dict(coat=.6)),(('mk_k','#15161a',0,.6,'none'),{}),(('mk_p',LOGO['color'],0,.6,'none'),{}),(('mk_r','#a3161d',0,.6,'none'),{}),(('crt_on','#cfe9d8',0,.5,'none'),dict(emit=1.6)),(('sign','#e9e9e6',0,.45,'none'),{})):
        if a[0] not in MATS: mat(*a,**k)
# ---------- 靴型 ----------
def last(L=268,seg=26,n=34,grow=0,seed=0):
    """足形の回転しない押し出し(踵y=+, つま先y=-)。grow=成長した繊維層の厚み"""
    r=random.Random(seed); v=[]; f=[]
    pr=lambda t,K: next(a[1]+(b[1]-a[1])*(lambda x:x*x*(3-2*x))((t-a[0])/(b[0]-a[0])) for a,b in zip(K,K[1:]) if a[0]<=t<=b[0])
    for i in range(n+1):
        t=i/n; w=pr(t,((0,8),(.06,26),(.22,33),(.45,31),(.68,47),(.86,40),(.96,22),(1,5))); h=pr(t,((0,60),(.05,104),(.20,122),(.36,112),(.55,76),(.75,52),(.92,34),(1,14))); b=pr(t,((0,10),(.12,2),(.4,9),(.68,0),(.9,7),(1,16))); x0=pr(t,((0,0),(.4,3),(.7,-4),(1,7)))
        for k in range(seg):
            a=2*math.pi*k/seg; c,s=math.cos(a),math.sin(a); e=.72; X=math.copysign(abs(c)**e,c)*w*(1-.32*max(0,s)*(1-t)); Z=(h+b)/2+math.copysign(abs(s)**e,s)*(h-b)/2; g=grow*(1+.35*math.sin(7*t*3+3*a)+.25*r.random())
            v.append(Vector((x0+X+c*g,L/2-L*t,max(0,Z+s*g))))
    for i in range(n):
        for k in range(seg): f.append((i*seg+k,i*seg+(k+1)%seg,(i+1)*seg+(k+1)%seg,(i+1)*seg+k))
    f+=[tuple(range(seg)),tuple(reversed(range(n*seg,(n+1)*seg)))]; return v,f
def fuzz(p,M,n,l0,l1,seed,rad=.45,L=268):
    """表面から生えた繊維(重力でわずかに垂れる)"""
    v,f=last(L); r=random.Random(seed); F=[q for q in f if len(q)==4]
    for _ in range(n):
        q=r.choice(F); a,b,c=(v[q[0]],v[q[1]],v[q[3]]); nr=(b-a).cross(c-a); 
        if nr.length<1e-6: continue
        nr=-nr.normalized(); o=a+(b-a)*r.random()+(c-a)*r.random(); mid=(o-Vector((0,o.y,55))); nr=nr if nr.dot(mid)>0 else -nr
        if nr.z<-.4 and o.z<14: continue
        l=r.uniform(l0,l1); d=(nr+Vector([r.gauss(0,.35) for _ in range(3)])).normalized(); P=[o+d*l*s+Vector((0,0,-.55*l*s*s)) for s in(0,.35,.7,1)]
        for x in P: x.z=max(x.z,1.0)
        p.add(sweep([x for x in P],rad,4),'cf',M)
def spool(p,M,fill=.8,r=112,h=236,m='sus'):
    p.add(cyl(34,0,h,28),m,M); [p.add(cyl(r,z,z+9,44),m,M) for z in(0,h-9)]; q=34+(r-42)*fill
    if fill>0: k=26; p.add(rev([(20,9)]+[(q+(1.6 if i%2 else -.6),9+(h-18)*i/(2*k)) for i in range(2*k+1)]+[(20,h-9)],40,0),'cf',M)
# ---------- 本体 ----------
def draw_port(cc,par,name,mate):
    """繊維引出し口: 3段差動排気シール → アルミナのガイド → 開放形ローラ"""
    p=Part(name,cc,par); mate(p,'dark',12); z=667
    for i in range(3): p.add(rev([(10,z),(74-6*i,z),(74-6*i,z+52),(10,z+52)],56),'sus'); bolts(p,8,64-6*i,z+52,6); N=R(60+i*90)@T(68-6*i,0,z+26)@R(90,'Y'); p.add(cyl(13,0,46,20),'steel_b',N); p.add(cyl(19,46,54,20),'gun',N); z+=58
    p.add(rev([(6,z),(34,z),(22,z+34),(9,z+42),(6,z+40)],40),'alumina'); z0=z
    for s in(-1,1): p.add(box(10,120,210,3),'frame',T(s*52,0,z0+110)); p.add(box(10,30,70,2),'frame',T(s*52,0,z0+2))
    for y,zz in((21,60),(-21,112),(21,166)): p.add(cyl(18,-46,46,32),'steel_b',T(0,y,z0+zz)@R(90,'Y')); p.add(cyl(6,-60,60,16),'bolt',T(0,y,z0+zz)@R(90,'Y'))
    p.add(box(114,40,10,2),'frame',T(0,0,z0+216)); p.add(sweep(smooth([(0,0,560),(0,0,z0+20),(0,3,z0+60),(0,-3,z0+112),(0,3,z0+166),(0,0,z0+226)],6),5,10),'cf'); return p
TOW0=Vector((math.cos(math.radians(18))*math.cos(math.atan(.5)),math.sin(math.radians(18))*math.cos(math.atan(.5)),-math.sin(math.atan(.5))))*1069+Vector((0,0,1350)); WIND=Vector((2050,690,0)); TOW1=WIND+Vector((-262,-60,880))
def machine(cL,ZC):
    materials(); p=Part('Growth_stage_last',cL,mass=2.6); M=T(0,6,ZC-48); p.add(last(),'last',M); p.add(last(grow=3.2,seed=2),'cf',M); fuzz(p,M,900,10,34,3); p.done()
    p=Part('Gas_shower_ring',cL,mass=1.1); Z=ZC+176; p.add(torus(150,7,0,72,12),'sus',T(0,0,Z)); [p.add(rev([(1.6,-20),(4,-20),(6,-4),(1.6,-4)],14,.3),'alumina',T(0,0,Z)@R(15*i)@T(150,0,0)@R(28,'Y')) for i in range(24)]
    a=math.radians(54); e=Vector((math.cos(a),math.sin(a),0)); p.add(sweep(resample(smooth([Vector((0,0,Z))+e*150,Vector((0,0,Z))+e*230,Vector((0,0,ZC+60))+e*330,Vector((0,0,ZC-170))+e*400,Vector((0,0,ZC-300))+e*370],10),20),6,12),'sus'); p.done()      # 原料ガス管は下半球側から供給(開閉に干渉しない)
# ---------- 表示器 ----------
SEG={'0':'abcdef','1':'bc','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgedc','7':'abc','8':'abcdefg','9':'abcdfg',' ':''}
def digits(p,M,h,n):
    """成長長さの表示。書体を揃えた 0-9 を桁ごとに用意し、見せる数字だけ表示する"""
    if 'cnt' not in MATS: mat('cnt','#ffeccc',0,.4,'none',emit=2.6)
    for i in range(n):
        for d in '0123456789': q=Part(f'cnt_{i}_{d}',CP); text(q,d,h*.8,'cnt',M@T((i-(n-1)/2)*h*.98,0,0)); q.done().hide_render=(d!='0' or i<n-1)
CP=None
def counter(v,e=2.2,n=6):
    s=f'{int(v):>{n}d}'[-n:]
    for i,c in enumerate(s):
        for d in '0123456789':
            o=bpy.data.objects.get(f'cnt_{i}_{d}')
            if o: o.hide_render=d!=c
def dressing(cP,X0):
    """机・ブラウン管・箱・紙・ケーブルなど、使われている場所の痕跡"""
    import real,numpy as np; rng=np.random.default_rng(21)
    mat('p_card','#9a8263',0,.85); real.surf('p_card','#9c8566','#86704f',.75,.9,2.2,.05,90,.35); mat('p_tapeb','#b9a67f',0,.35); mat('p_paper','#d9d7cf',0,.8); mat('p_crt','#b7b2a4',0,.55); mat('p_glass','#0a0c0d',0,.08); mat('p_chair','#3c3f45',0,.7); mat('p_red','#8f1d18',0,.35); mat('p_bin','#4a4d50',0,.6); mat('p_plast','#c9cccd',0,.25)
    P_=Part('Set_dressing',cP); r_=random.Random(5)
    def carton(x,y,z,a,sx,sy,sz):
        M=T(x,y,z+sz/2)@R(a); P_.add(box(sx,sy,sz,5),'p_card',M); P_.add(box(sx+1.5,52,sz+1.5,1),'p_tapeb',M); P_.add(box(sx*.30,1.5,sz*.35,0),'p_paper',M@T(sx*.15,-sy/2-.6,sz*.05))
    for q in ((-1500,-8620,0,4,620,430,420),(-1490,-8600,420,-7,560,400,360),(-1450,-8630,780,12,420,330,250),(-2600,-8680,0,-14,520,420,380),(7750,-8450,0,8,640,480,460),(7770,-8430,460,-4,520,420,330)): carton(*q)
    M=T(1850,-8280,0)@R(183)                                               # 折り畳み机とブラウン管
    P_.add(box(1800,700,28,4),'h_wood',M@T(0,0,715)); [P_.add(cyl(14,0,702,12),'h_galv',M@T(x,y,0)) for x in(-820,820) for y in(-280,280)]; [P_.add(beam((x,-280,160),(x,280,160),18,18,2),'h_galv',M) for x in(-820,820)]
    Q=M@T(-420,40,729); import terminal; terminal.unit(P_,Q@T(0,-30,0)@R(6),'curve'); terminal.keyboard(P_,M@T(-430,-265,729)@R(2),0)
    P_.add(box(430,400,150,6),'p_crt',M@T(180,60,804)); [P_.add(box(210,297,3+q*4,0),'p_paper',M@T(170+q*12,60+q*9,882+q*4)@R(q*7-9)) for q in range(4)]; P_.add(rev([(0,0),(30,0),(40,92),(37,92),(28,5),(0,5)],24,0),'p_paper',M@T(250,-240,729))
    M=T(1500,-7350,0)@R(-32)                                             # 椅子
    P_.add(box(420,410,30,12),'p_chair',M@T(0,0,450)); P_.add(box(410,24,260,10),'p_chair',M@T(0,215,760)); [P_.add(beam((x,-190,0),(x,-170,440),22,22,3),'h_galv',M) for x in(-195,195)]; [P_.add(beam((x,200,0),(x,205,880),22,22,3),'h_galv',M) for x in(-195,195)]
    P_.add(rev([(0,0),(150,0),(190,600),(182,600),(145,8),(0,8)],32,0),'p_bin',T(2900,-8650,0))
    P_.done(); import props; props.desk(cP,T(1850,-8280,729)@R(183))      # 検査机の小物: 放射温度計・光学ノード
WEST=R(90)@R(90,'X'); SOUTH=R(180)@R(90,'X'); NORTH=R(90,'X')
def lab(cP,X0,X1,Y0,Y1,H0):
    global CP; CP=cP; materials(); kit.FONT=kit.FONT_LOGO=kit.font(); import vial as _VL; _VL.COLL=cP; dressing(cP,X0); import lab as L_; L_.equip(cP,X0,X1,Y0,Y1,H0); import stations; stations.install(cP,X0,X1,Y0,Y1,H0); import gear; gear.install(cP,X0,X1,Y0,Y1,H0); import vial; vial.install(cP,X0,X1,Y0,Y1,H0); import charge; charge.install(cP,X0,X1,Y0,Y1,H0); import dock; dock.install(cP,X0,X1,Y0,Y1,H0); import keeper; keeper.install(cP); import console; console.install(cP,X0,X1,Y0,Y1,H0); kit.FONT=kit.FONT_LOGO=pen=kit.font(); r=random.Random(9)
    def hand(p,s,h,m,M,x=0,y=0):      # 手書き: 行ごとに少し傾く。左揃え
        v,f=textpoly(s,h*.62,pen); x0=min(q.x for q in v); p.add(([q+Vector((-x0,0,0)) for q in v],f),m,M@T(x,y,.8)@R(r.uniform(-1.2,1.2)))
    # 巻取機
    p=Part('Fiber_winder',cP); M=T(*WIND)@R(18)
    p.add(box(620,760,60,5),'h_dark',M@T(0,0,90)); [p.add(cyl(28,0,60,16),'cable',M@T(x,y,0)) for x in(-260,260) for y in(-330,330)]
    p.add(box(260,700,620,8),'white',M@T(120,0,430)); p.add(box(200,560,20,3),'h_dark',M@T(120,0,750)); p.add(box(30,90,560,4),'frame',M@T(-120,300,1010)); p.add(box(30,90,560,4),'frame',M@T(-120,-300,1010)); [p.add(box(200,90,40,4),'frame',M@T(-20,y,745)) for y in(-300,300)]
    Q=M@T(-120,0,1010)@R(90,'X'); p.add(cyl(15,-340,340,20),'steel_b',Q); q=Part('Winder_spool',cP); spool(q,T(0,0,-150),1.0,150,300); q=q.done(); L_=Q.copy(); L_.translation*=S; q.matrix_world=L_
    p.add(box(150,170,190,8),'gun',M@T(-120,410,1010)); [p.add(box(154,4,176,0),'h_dark',M@T(-120,340+i*16,1010)) for i in range(9)]
    import hydra as hy, mech as me; hy.mats(); yw=M.to_3x3()@Vector((0,1,0))      # 張力を一定に保つ振り子腕(折れリンク+ばねダンパ)
    for y in(-300,300):
        A,B=M@Vector((-120,y,1010)),M@Vector((-262,y,880)); hy.link(p,me.ax(A,B,yw),(B-A).length,20,22,dog=-26); A,B=M@Vector((-256,y*.86,846)),M@Vector((-24,y*.86,640)); hy.coil(p,me.ax(A,B,yw),(B-A).length,27,6,8,16); hy.fork(p,me.ax(B,B+M.to_3x3()@Vector((1,0,0)),yw),17,18,7,24,34)
    p.add(cyl(9,-275,275,16),'steel_b',M@T(-256,0,846)@R(90,'X'))
    p.add(cyl(9,-310,310,16),'steel_b',M@T(-262,0,880)@R(90,'X')); p.add(cyl(26,-60,60,28),'alumina',M@T(-262,-60,880)@R(90,'X'))      # ガイドローラ
    B=M@T(-40,0,1400)@R(-56)@R(90,'X'); p.add(box(560,230,90,8),'h_dark',B@T(0,0,-46)); hy.link(p,M@T(40,0,1120)@R(90),190,26,30); hy.fork(p,M@T(40,0,1120)@R(90),27,34,10,40,60,sgn=-1); p.add(cyl(24,755,1076,28),'hy_blk',M@T(40,0,0)); hy.fork(p,M@T(40,0,1310)@R(90),27,34,10,34,60); p.add(box(520,120,3,0),'seg_off',B@T(0,18,.5)); digits(p,B@T(0,18,2.4),88,6); text(p,'GROWTH LENGTH   m',24,'logo_w',B@T(0,-78,0)); text(p,'SPC-1000 / DRAW',17,'logo_w',B@T(0,96,0))
    vial.port(p,M@T(120,-352,870),1,1,8,200,1)      # 共通のカートリッジ供給口
    logo(p,300,'logo_p',lambda u,v,h:M@Vector((120+u,-351-h,470+v)),-.5,1); logo(p,150,'logo_p',lambda u,v,h:M@Vector((-11-h,-u,470+v)),-.5,1); p.add(cyl(24,0,26,24),'estop',M@T(120,-352,690)@R(90,'X')); p.done()
    # 予備ボビンの架台
    p=Part('Spool_rack',cP); M=T(3350,1250,0)@R(8)
    for x in(-520,520): p.add(box(44,44,1500,2),'h_mid',M@T(x,160,750)); p.add(box(44,420,44,2),'h_mid',M@T(x,0,22))
    for i,z in enumerate((330,800,1270)):
        p.add(box(1084,40,40,2),'h_mid',M@T(0,160,z))
        for j in range(3): Q=M@T(-340+340*j,150,z)@R(90,'X'); p.add(cyl(14,-10,290,12),'steel_b',Q); spool(p,Q@T(0,0,30),(0,.9,1,.95)[r.randrange(4)])
    p.done()
    # 完成品の棚: 白=未処理の靴型 / 黒=成長済み (product.py が Dunk に置き換える)
    q=Part('Shelf_lasts',cP); p=Part('Last_shelf',cP); M=T(X0+330,-6990,0)@R(90)
    for x in(-900,0,900):
        for y in(-210,210): p.add(box(36,36,1960,2),'h_steel',M@T(x,y,980))
    for i,z in enumerate((160,580,1000,1420,1840)):
        p.add(box(1840,460,26,2),'h_steel',M@T(0,0,z)); p.add(box(1700,3,40,0),'sign',M@T(0,-232,z-2))
        for j in range(8):
            if i==4: continue
            x=-790+226*j; run=i*8+j; Q=M@T(x,-10+r.uniform(-20,20),z+13)@R(r.uniform(-7,7)); g=(i*8+j)%5!=2 and i<3; text(p,f'{40-i*8-j:03d}' if g else 'BLANK',18,'mk_k',M@T(x,-234,z-2)@R(90,'X'))
            if i==3 and j>4: continue
            q.add(last(),'last',Q)
            if g: gr=r.uniform(2,6)*(1+.25*(2-i)); q.add(last(grow=gr,seed=run),'cf',Q); fuzz(q,Q,90 if i else 170,8,28+22*(2-i),run,.8)
    [p.add(box(400,300,200,5),'p_card' if 'p_card' in MATS else 'h_wood',M@T(x,0,1953)) for x in(-560,120)]; p.done(); q.done()
    # 原料ガス設備: 既存のボンベ列に名札・流量盤
    p=Part('Gas_supply',cP)
    for x,s in zip((900,1190,1480,1770),('C2H2','H2','NH3','NH3')): p.add(cyl(116.8,1130,1190,40,0),{'C2H2':'mk_r','NH3':'logo_w','H2':'h_dark','Ar':'h_mid'}[s],T(x,Y1-300,0))      # 名札は lab.py の収納庫側
    M=T(250,Y1-130,1500); p.add(box(700,220,900,8),'white',M); p.add(box(620,6,420,2),'h_dark',M@T(0,-112,170)); text(p,'GAS / MFC',40,'mk_k',M@T(0,-111,-90)@NORTH)
    for i in range(4): Q=M@T(-220+146*i,-116,200); p.add(cyl(48,0,16,32),'sus',Q@R(90,'X')); p.add(cyl(42,16,17,32,0),'logo_w',Q@R(90,'X')); p.add(box(3,1.5,34,0),'mk_r',Q@T(0,-18,8)@R(r.uniform(-60,60),'Y')); p.add(cyl(16,0,40,20),'gun',Q@T(0,0,-120)@R(90,'X'))
    for i in range(4): p.add(sweep(resample(smooth([Vector((60+126*i,Y1-130,1060)),Vector((60+126*i,Y1-130,60+18*i)),Vector((60+126*i-60*i,Y1-900,30)),Vector((300-22*i,2300,24)),Vector((230-22*i,700,24)),Vector((215-22*i,430,60)),Vector((215-22*i,330,560))],10),45),7,8),'sus')
    p.done()
    # 排気処理塔(未反応ガスと飛散繊維を捕集)
    p=Part('Exhaust_scrubber',cP); M=T(X0+640,900,0); p.add(rev([(0,140),(250,140),(300,220),(300,1900),(180,2120),(150,2140),(150,2300),(0,2300)],56,4),'h_cyl',M); [p.add(beam((210*math.cos(a),210*math.sin(a),0),(210*math.cos(a),210*math.sin(a),240),50,50,2),'h_mid',M) for a in(.8,2.4,3.9,5.5)]
    p.add(sweep(resample(smooth([M@Vector((0,0,2280)),M@Vector((0,0,3300)),Vector((X0+560,900,3700)),Vector((X0+520,900,3900))],10),60),150,28,5),'h_galv'); [p.add(ring(300,312,z,z+36,56),'h_mid',M) for z in(520,1240,1780)]; p.add(cyl(95,0,16,32),'h_mid',M@T(296,0,900)@R(90,'Y')); p.add(cyl(70,16,18,32,0),'lens',M@T(296,0,900)@R(90,'Y'))
    text(p,'EXHAUST SCRUBBER',42,'logo_w',mp=lambda u,v,h:M@Vector(((301+h)*math.cos(u/301),(301+h)*math.sin(u/301),1510+v))); p.done()
    # 記録ボード: 原料を止めた後も伸び続けている
    p=Part('Run_log_board',cP); M=T(-700,Y0+24,1500)@SOUTH; p.add(box(2100,1180,18,3),'board',M); [p.add(box(2140,30,34,2),'h_galv',M@T(0,y,2)) for y in(-600,600)]; [p.add(box(30,1230,34,2),'h_galv',M@T(x,0,2)) for x in(-1060,1060)]; p.add(box(700,70,20,2),'h_galv',M@T(0,-625,40)); [p.add(cyl(9,-60,60,10),k,M@T(-200+q*150,-606,50)@R(90,'Y')) for q,k in enumerate(('mk_k','mk_p','mk_r'))]
    M=M@T(0,0,9); hand(p,'RUN 047   DUNK 27.0   CARBON FIBER',78,'mk_k',M,-980,480); p.add(box(1960,5,1,0),'mk_k',M@T(0,410,1))
    for i,(h,l,n) in enumerate((('12 h','118 m','ok'),('24 h','241 m','ok'),('36 h','365 m','GAS OFF'),('40 h','1,902 m','gas is OFF'),('44 h','9,870 m','??'))): m='mk_k' if i<3 else 'mk_r'; y=310-i*140; hand(p,h,74,'mk_k',M,-960,y); hand(p,l,74,m,M,-560,y); hand(p,n,74,m,M,60,y)
    p.add(sweep([Vector((-590+a*30+(0),-392+(5 if a%2 else -5),0)) for a in range(21)],4,6),'mk_r',M@T(0,0,2)); hand(p,'DO NOT OPEN',118,'mk_r',M,-420,-500); p.done()
    # 検査机のブラウン管: 成長曲線
    # 掲示と床表示
    p=Part('Process_signs',cP)
    for M,s,t in ((T(X0+4,-7600,1900)@WEST,'CARBON FIBER','RESPIRATOR REQUIRED'),(T(X0+4,-2900,1900)@WEST,'FIBER GROWTH','NO OPEN CHAMBER WHILE HOT'),(T(-2150,Y1-6,1900)@NORTH,'RAW GAS','C2H2 / NO FLAME')): p.add(box(760,420,6,4),'sign',M); p.add(box(760,110,7,2),'mk_k',M@T(0,155,0)); text(p,s,58,'logo_w',M@T(0,155,4)); text(p,t,38,'mk_k',M@T(0,-20,3.5)); logo(p,110,'logo_p',lambda u,v,h,M=M:M@Vector((u+290,v-130,3+h)),0,1)
    for x,y,s in ((-300,-2900,'1  LOAD'),(2350,-650,'3  DRAW'),(-2900,-4700,'4  INSPECT')): text(p,s,230,'h_tape',T(x,y,.8))
    p.done()
    import dogwalk as _DW                                  # 点検ロボット: 工程の順路を見回る
    _DW.install(cP,[(2.8,-2.4,0),(2.8,-.9,0),(.6,-2.0,0),(-.1,-2.15,0),(.95,-3.55,0),(.6,-4.3,0),(1.8,-3.0,0)])  # 計測ステーションを避ける
    import cam as _CM                                      # 天井の監視カメラ (利用者提供の素材)
    _CM.install(cP,[(.4,-3.1,-120),(4.3,-5.6,150),(-2.4,-1.3,-40),(6.4,-1.2,100),(2.4,2.4,-160),(-.8,-7.4,30),(7.2,-6.6,-70)])
    import display as _DS                                  # 展示物 (ドラゴン) と注射器
    _DS.dragon(cP)
    import cleanroom as _CR; _CR.install(cP)
    import worker as _WK; _WK.install(cP)              # 作業員 3 名
    _WN=[_WK.walk(cP,1,[(3.75,-1.60,0),(2.95,-1.15,0),(2.55,-1.75,0),(3.40,-1.25,0)],((0,120,'controls'),)),
         _WK.walk(cP,2,[(1.60,-2.05,0),(-.20,-2.20,0),(.10,-3.50,0),(1.45,-3.60,0)]),
         _WK.walk(cP,3,[(-1.00,-2.15,0),(.20,-2.35,0),(-.30,-1.45,0)],((0,150,'deploy'),))]
    print('作業員の歩行',[q for q in _WN if q])
    bpy.context.scene.frame_end=max([360]+[q['コマ数'] for q in _WN if q])        # 計測ステーションごと無菌室で囲う
    _DS.syringes(cP,[(4.52,-1.15,-28),(7.80,-2.05,12),(6.35,-8.52,-60),(2.05,-8.22,40),(1.30,-5.25,8),(5.05,-0.62,70)])
    import incubator as _IN                                # 孵卵器 EI-1 と、その中の卵
    _IN.install(cP,T(6750,-2200,0))
    _IN.egg(cP,(6.75,-2.20,1.14))
    import lamp as _LP                                     # 溶岩ランプ (利用者提供の素材。LAMP 未設定なら何もしない)
    _LP.install(cP,[(5.45,-.75,20),(6.85,-8.35,-35),(7.80,-1.40,15),(1.60,-8.30,70),(-3.60,3.00,-20)])
    import cockpit as _CK; _CK.place(cP)                  # 操作席 (利用者提供の素材。CHAIR 未設定なら何もしない)
    import gear as _GF; _GF.finish_all()      # 仕上げ: 全材質に細かい凹凸と粗さのムラ

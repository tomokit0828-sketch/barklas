"""巻取りの後の工程: 組紐機(繊維→人工腱) → 清浄ブース(移植) → 灌流装置(標本の維持) → 滅菌・保存。天井の配線・給気・散水も含む。
need(): 数量の逆算 (python stations.py → stations.json)。概念設計であり医療・消防・圧力容器の審査は別途必要。寸法 mm"""
import math,json,os,random
HERE=os.path.dirname(os.path.abspath(__file__))
def need():
    o={}
    # --- 1. 腱: 荷重は Komi 1990 (J Biomech) の生体内実測 9kN = 体重12.5倍 を上限にとる ---
    F=9000.; sf=2.                                                   # 最大荷重[N](走行時アキレス腱, Komi 1990)、安全率
    tex=.2*1e3; ss=2.1                                               # 繊維束の線密度 200tex(0.2g/m)、比強度 2.1N/tex (CNT繊維 直接紡糸, Mikhalchan 2021)
    f1=tex*ss; rho=1.8e6; a1=.2/rho                                  # 束1本の破断荷重[N]、密度1.8g/cm3、断面[m2]
    ang=18.; eff=.70*math.cos(math.radians(ang))**2                  # 組紐の強度伝達: 撚り・組みの損失70% (Vu 2015) × cos^2(組角) の繊維傾斜
    o['繊維束1本の破断荷重_N(200tex×2.1N/tex)']=f1; o['組紐の強度伝達率']=eff
    n=math.ceil(F*sf/(f1*eff)); nc=24; k=nc*math.ceil(n/nc)          # 必要本数 → キャリア24本に割り付け
    o['必要な繊維束']=n; o['組紐機のキャリア数']=nc; o['キャリア1本に合わせる束']=math.ceil(n/nc); o['実装本数']=k
    o['腱の断面_mm2']=k*a1*1e6; o['破断荷重_kN(実装)']=k*f1*eff/1e3
    d=2*math.sqrt(k*a1/.6/math.pi)*1e3; o['紐の直径_mm(充填率60%)']=d                 # 充填率60%
    p=math.pi*d/math.tan(math.radians(ang)); o['組みピッチ_mm(組角18度)']=p; o['組み速度_m/h(ホーンギア60rpm, 12個)']=p/1e3*(60*4/24)*60
    # 炭素繊維のまま埋めると断片化して所属リンパ節へ移る (Jenkins 1978 / Amis 1988): 吸収性の鞘で覆い、断片を数える
    o['鞘の厚み_mm(吸収性ポリマー, 被覆後の外径)']=.35; o['被覆後の外径_mm']=d+.7
    o['断片検査: 1mL中の20um超の粒子 上限']=25
    # --- 2. 移植ブース ---
    w,l,h=3.8,3.0,2.5; o['ブース風量_m3/h(ファン4台×0.6m2×0.45m/s)']=4*.6*.45*3600; o['ブース換気回数_回/h']=o['ブース風量_m3/h(ファン4台×0.6m2×0.45m/s)']/(w*l*h)
    # --- 3. 灌流: ヒト上肢の体外常温灌流 (Werner/Ozer 2017, Said 2022) を標本1体に外挿 ---
    m=32.; o['標本1体の質量_kg(仮定)']=m; o['うち骨格筋_kg(Janssen 2000: 男33kg)']=28.
    vo2=1.1*m; o['酸素消費_mL/min(1.1mL/kg/min)']=vo2                 # Werner 2017 の実測値
    q=.107*m; o['灌流量_L/min(前腕2.9kgで310mL/minを外挿)']=q; o['3体分のポンプ流量_L/min']=3*q
    o['灌流圧_mmHg(収縮期)']=93; o['血管抵抗_mmHg/(L/min)']=173; o['灌流温度_C']=31.5     # 30-33C の近常温
    hb=5.; ct=1.36*hb*10; o['ヘモグロビン_g/dL']=hb; o['灌流液の酸素含量_mL/L']=ct       # 1.36mL O2/g Hb
    o['酸素摂取率_%']=vo2/(q*ct)*100
    # 液に漬けるだけでは酸素は 150um しか届かない (Ehsan 2013 / Ahn 2023) ので、臍帯の口から血管系へ送る
    o['拡散だけで生きられる深さ_um']=150; o['供給経路']='臍帯ソケット→動脈/静脈カニューレ'
    o['回路容量_L']=2.5; o['停止してからの猶予_分(回路の酸素のみ)']=2.5*ct/vo2
    o['無停電電源で保つ負荷_kW(ポンプ3+加温3+酸素化+制御)']=1.6; o['必要な保持時間_分']=30
    o['灌流液の交換_mL/回']=500; o['交換の間隔_h']=3; o['乳酸の打ち切り_mmol/L']=20      # Said 2022
    o['収縮の確認_Hz/us(経皮電気刺激)']='3 / 250'
    o['保温損失_W/基(ガラス面3.3m2, 5W/m2K, 12K差)']=3.3*5*12
    return o
import numpy as np
from hydra import *
def smats():
    if 'st_w' in MATS: return
    mats(); mat('st_w','#cfcfca',0,.38,'none'); mat('st_g','#7d8084',0,.5,'none'); mat('st_d','#222427',0,.48,'none'); mat('st_al','#a7a9ab',.45,.40,'none'); mat('st_ss','#bdbfc1',.8,.26,'none'); mat('st_led','#f1f6f4',0,.4,'none',emit=9); mat('st_scr','#8f7bff',0,.3,'none',emit=.9); mat('st_blk','#0b0b0c',0,.2,'none'); mat('st_fib','#08080a',.2,.36,'none'); mat('st_wall','#b9bab6',0,.42,'none'); mat('st_med','#b98f86',0,.12,'none'); mat('st_gal','#8f9294',.45,.45,'none')
    mat('st_pvc','#ffffff',0,.1,'plastic'); nt=MATS['st_pvc'][0].node_tree; nt.nodes.clear(); N=nt.nodes.new; L=nt.links.new; o=N('ShaderNodeOutputMaterial'); m=N('ShaderNodeMixShader'); t=N('ShaderNodeBsdfTransparent'); g=N('ShaderNodeBsdfGlossy'); f=N('ShaderNodeLayerWeight'); r=N('ShaderNodeMapRange'); t.inputs[0].default_value=(.965,.975,.975,1); g.inputs['Roughness'].default_value=.10; f.inputs[0].default_value=.35; r.inputs[3].default_value=.05; r.inputs[4].default_value=.6; L(f.outputs['Facing'],r.inputs[0]); L(r.outputs[0],m.inputs[0]); L(t.outputs[0],m.inputs[1]); L(g.outputs[0],m.inputs[2]); L(m.outputs[0],o.inputs[0])
U=R(90,'X')                                                    # 正面 = -Y。文字を立てる
def lbl(p,s,h,M,m='pr_ink'): text(p,s,h,m,M@U)
def panel(p,M,w,h,m='st_w',t=3,b=2): p.add(box(w,t,h,b),m,M@T(0,-t/2,0))
def screws(p,M,w,h,r=4): [p.add(bolt(r),'bolt',M@T(x,0,z)@R(90,'X')) for x in(-w/2,w/2) for z in(-h/2,h/2)]
def caster(p,M,r=38): p.add(cyl(r,-14,14,28,3),'cable',M@T(0,0,r)@R(90,'Y')); p.add(cyl(r*.55,-15,15,20,1),'st_al',M@T(0,0,r)@R(90,'Y')); [p.add(box(4,r*1.3,r*1.5,1),'st_al',M@T(x,6,r*1.35)) for x in(-19,19)]; p.add(cyl(20,r*2.05,r*2.3,20,1),'st_al',M@T(0,8,0))
def foot(p,M,h=45): p.add(rev([(0,0),(28,0),(30,5),(24,12),(9,16),(9,h),(0,h)],24,0),'st_al',M)
def handle(p,M,l=180,m='st_al'): p.add(sweep(smooth([M@Vector(q) for q in((0,0,-l/2),(0,-38,-l/2),(0,-46,-l/2+12),(0,-46,l/2-12),(0,-38,l/2),(0,0,l/2))],5),7,12),m)
def hmi(p,M,w=210,h=140): p.add(box(w,30,h,6),'st_d',M@T(0,-15,0)); p.add(box(w*.86,2,h*.78,3),'st_blk',M@T(0,-31,3)); p.add(box(w*.80,1,h*.10,0),'st_scr',M@T(0,-32.4,h*.30)); [p.add(box(w*(.2+.5*((i*7)%5)/5),1,2.4,0),'st_scr',M@T(-w*.4+w*(.2+.5*((i*7)%5)/5)/2,-32.4,h*(.18-.10*i))) for i in range(5)]
def estop(p,M): p.add(box(62,40,62,5),'st_g',M@T(0,-20,0)); p.add(rev([(0,0),(12,0),(12,14),(20,18),(20,26),(14,31),(0,31)],28,0),'p_red',M@T(0,-40,0)@U)
def extr(p,a,b,w=60,m='st_al'):
    """溝つきアルミフレーム"""
    a,b=Vector(a),Vector(b); g=w*.11; o=Polygon([(-w/2,-w/2),(-g,-w/2),(-g,-w*.32),(g,-w*.32),(g,-w/2),(w/2,-w/2),(w/2,-g),(w*.32,-g),(w*.32,g),(w/2,g),(w/2,w/2),(g,w/2),(g,w*.32),(-g,w*.32),(-g,w/2),(-w/2,w/2),(-w/2,g),(-w*.32,g),(-w*.32,-g),(-w/2,-g)]); M=frame(b-a,0,a); L=(b-a).length; p.add(plate(o,lambda u,v,h:M@Vector((u,v,h)),L,0,0,0),m)
def braider(coll,M):
    import vial
    p=Part('St_braider',coll); n=24; RR=640; am=52; Z=900; zb=1840       # 組紐機 24本組み
    p.add(rev([(0,60),(620,60),(640,80),(640,520),(620,540),(0,540)],72,0),'st_w',M); [foot(p,M@R(60*i)@T(540,0,0),62) for i in range(6)]
    vial.port(p,M@R(0)@T(0,-641,420),1,1,2,210,1)      # 共通のカートリッジ供給口
    for i in range(12): Q=M@R(30*i+15); p.add(box(2,4,430,0),'st_d',Q@T(0,-641,300)); p.add(bolt(5),'bolt',Q@T(60,-637,490)@U); p.add(bolt(5),'bolt',Q@T(60,-637,110)@U)
    p.add(rev([(0,540),(560,540),(500,600),(480,820),(880,856),(890,866),(890,Z-8),(882,Z),(330,Z),(322,Z-6),(322,860),(0,860)],96,0),K,M)
    for i in range(12):                                          # 甲板の下のホーンギア(外周の窓から見える歯車)
        Q=M@R(30*i+15)@T(RR,0,0); p.add(cyl(20,820,Z+3,24,1),'st_ss',Q); [p.add(bolt(5),'bolt',Q@T(34*math.cos(a),34*math.sin(a),Z+1)) for a in(0,2.09,4.19)]
    wav=lambda a,s:RR+s*am*math.sin(12*a)                             # 2組のキャリアが互い違いに通る溝
    for s in(1,-1): p.add(sweep([M@Vector((wav(a,s)*math.cos(a),wav(a,s)*math.sin(a),Z-1)) for a in np.linspace(0,2*math.pi,361)],7,8),'st_blk')
    top=Vector((0,0,zb)); col=random.Random(5)
    for i in range(n):
        s=1 if i%2 else -1; a=2*math.pi*(i+.5*0)/n+math.radians(7.5)*.55; r_=wav(a,s); Q=M@T(r_*math.cos(a),r_*math.sin(a),Z)@R(math.degrees(a))
        p.add(loft([(0,rr(74,46,18)),(16,rr(74,46,18)),(20,rr(66,40,16))]),'st_ss',Q); p.add(cyl(6,20,235,14,1),'st_ss',Q@T(8,0,0)); f=col.uniform(.55,1); p.add(rev([(8,24),(30,24),(30,28),(9,28)],28,0),'st_w',Q@T(8,0,0)); p.add(rev([(9,28),(14+15*f,28),(14+15*f,160),(9,160)],32,0),'st_fib',Q@T(8,0,0)); p.add(rev([(8,160),(30,160),(30,164),(8,164)],28,0),'st_w',Q@T(8,0,0)); p.add(cyl(11,216,234,6,1),'accent' if i%6==0 else 'st_al',Q@T(8,0,0))
        p.add(beam((-26,0,18),(-26,0,250),9,9,2),K,Q); p.add(beam((-26,0,246),(4,0,256),9,8,2),K,Q); p.add(coil((-26,12,60),(-26,12,170),6,1.4,9) if 0 else ring(4,7,-3,3,20,0),'st_ss',Q@T(-30,0,252)@R(90,'Y')); e=Q@Vector((-30,0,252)); p.add(sweep([Q@Vector((-20,8,100)),Q@Vector((-26,8,215)),e,M@top],2.3,6),'st_fib')
    for i in range(3): Q=M@R(120*i+90); p.add(cyl(26,860,1960,28,2),'st_ss',Q@T(300,0,0)); p.add(cyl(44,860,885,28,2),'st_al',Q@T(300,0,0)); p.add(beam((300,0,1800),(74,0,1800),40,22,4),'st_al',Q)
    p.add(torus(66,13,1800,64,16),'st_ss',M); p.add(rev([(330,1950),(345,1956),(345,1974),(330,1980),(120,1980),(112,1974),(112,1956),(120,1950)],72,0),K,M) # 組み点の環と上の台
    p.add(sweep([M@top,M@Vector((0,0,2140))],2.6,10,.3),'st_fib')
    for y,s in((-60,1),(60,-1)): p.add(plate(rnd(sbox(-150,1980,250,2420),22),lambda u,v,h:M@Vector((u,y+h*s,v)),14,-0,2,0),'st_al')           # 引き取り車
    p.add(rev([(0,-40),(118,-40),(122,-36),(112,-28),(112,28),(122,36),(118,40),(0,40)],56,0),'st_ss',M@T(114.5,0,2140)@U); p.add(cyl(22,-90,120,24,2),K,M@T(114.5,0,2140)@U); p.add(rev([(0,-32),(60,-32),(62,-28),(56,-22),(56,22),(62,28),(60,32),(0,32)],40,0),'st_ss',M@T(-60,0,2320)@U); p.add(cyl(14,-80,80,20,2),K,M@T(-60,0,2320)@U); cap_bolt(p,M@T(114.5,-78,2140)@U,62,8); cap_latch(p,M@T(-60,-76,2320)@U,42); p.add(box(120,150,120,8),K,M@T(114,150,2140))
    p.add(sweep(smooth([M@Vector(q) for q in((0,0,2140),(20,0,2210),(114,0,2255),(210,0,2210),(229,0,2140),(260,0,1700),(520,-10,1320),(700,-20,1180))],8),2.6,8),'st_fib')
    Q=M@T(1080,-20,0); p.add(box(420,520,60,4),K,Q@T(0,0,80)); [caster(p,Q@T(x,y,0),30) for x in(-160,160) for y in(-200,200)]; [p.add(slabx(y,Q),'st_al') for y in(-190,190)]; p.add(cyl(20,-230,230,24,2),'st_ss',Q@T(0,0,860)@U); [p.add(rev([(0,-4),(200,-4),(204,0),(200,4),(0,4)],64,0),'st_w',Q@T(0,y,860)@U) for y in(-120,120)]; p.add(rev([(70,-116),(150,-116),(152,0),(150,116),(70,116)],64,0),'st_fib',Q@T(0,0,860)@U); p.add(box(120,90,120,8),K,Q@T(0,245,860))     # 腱の巻き台車
    Q=M@R(-72)@T(0,-1010,0); p.add(beam((0,0,0),(0,0,1080),60,60,6),'st_al',Q); p.add(box(260,220,16,4),K,Q@T(0,0,8)); hmi(p,Q@T(0,-20,1180)@R(-14,'X'),300,210); estop(p,Q@T(0,-30,1010)); p.add(sweep(smooth([Q@Vector(q) for q in((0,30,300),(0,120,60),(40,260,40),(20,370,110))],8),11,10),'cable')
    cap_lock(p,M@T(1080,-258,860)@U,70); lbl(p,'BR-24',60,M@R(0)@T(0,-641,330)); lbl(p,'TENDON BRAIDER',26,M@T(0,-641,262)); logo(p,150,'logo_p',lambda u,v,h:M@R(-60)@Vector((u,-642-h,250+v)),0,1); p.done()
def slabx(y,Q): return plate(rnd(Polygon([(-150,110),(150,110),(46,900),(-46,900)]),10),lambda u,v,h:Q@Vector((u,y+h-6,v)),12,0,2,0)
def booth(coll,M,W=3800,D=3000,H=2500):
    """清浄ブース: 天井のファンフィルタ4台から吹き下ろし、裾の隙間から抜く"""
    p=Part('St_booth_frame',coll); xs=(-W/2,0,W/2); ys=(-D/2,D/2)
    for x in xs:
        for y in ys: extr(p,M@Vector((x,y,20)),M@Vector((x,y,H))); p.add(box(140,140,12,2),'st_al',M@T(x,y,6)); [p.add(bolt(6),'bolt',M@T(x+a,y+b,12)) for a in(-52,52) for b in(-52,52)]
        extr(p,M@Vector((x,-D/2+30,H-30)),M@Vector((x,D/2-30,H-30)))
    for y in ys:
        for z in(H-30,H-330): extr(p,M@Vector((-W/2+30,y,z)),M@Vector((-30,y,z))); extr(p,M@Vector((30,y,z)),M@Vector((W/2-30,y,z)))
    for x in xs:
        for y in ys: s=-1 if y>0 else 1; p.add(plate(Polygon([(0,0),(150,0),(0,-150)]),lambda u,v,h:M@Vector((x-4+h,y+s*(30+u),H-60+v)),8,0,0,0),K)
    p.add(box(W-70,D-70,10,1),'st_w',M@T(0,0,H+8))
    for i,(x,y) in enumerate(((-950,-700),(950,-700),(-950,700),(950,700))):           # ファンフィルタ
        Q=M@T(x,y,H+14); p.add(box(1200,600,230,8),'st_w',Q@T(0,0,115)); p.add(box(1130,540,40,8),'st_al',Q@T(0,0,250)); p.add(cyl(150,270,300,48,3),K,Q); [p.add(torus(r,2.5,303,40,6),'st_ss',Q) for r in(40,75,110,142)]; [p.add(beam((-145*math.cos(a),-145*math.sin(a),306),(145*math.cos(a),145*math.sin(a),306),5,4,0),'st_ss',Q) for a in(0,1.05,2.09)]; p.add(box(130,40,90,4),K,Q@T(420,-318,120)); p.add(sweep(smooth([Q@Vector(q) for q in((420,-318,165),(420,-300,300),(300,-100,330),(-x*.5,-y*.6,330))],8),7,8),'cable')
        p.add(box(1180,580,6,0),'st_al',M@T(x,y,H-1)); [p.add(box(1150,3,3,0),'st_ss',M@T(x,y-270+k*30,H-5)) for k in range(19)]
    for x in(-950,950): p.add(box(1500,150,26,6),'st_w',M@T(x,0,H-16)); p.add(box(1460,120,3,0),'st_led',M@T(x,0,H-30.5))
    # 透明ビニルの短冊: 重なりながら垂れ、裾は床から 90mm
    r_=random.Random(3)
    def strips(a,b,gap=None):
        a,b=Vector(a),Vector(b); L=(b-a).length; d=(b-a)/L; nrm=Vector((-d.y,d.x,0)); k=int(L/165)
        for i in range(k):
            c=a+d*(L*(i+.5)/k); u=(i+.5)/k
            if gap and gap[0]<u<gap[1]: continue
            of=9 if i%2 else -9; ph=r_.uniform(0,6.28); v=[];f=[]
            for j in range(9):
                z=H-300-(H-390)*j/8; w=9*math.sin(j*.8+ph)*j/8
                for q in range(5): s=(q/4-.5); v.append(M@(c+d*(s*200)+nrm*(of+w+9*(1-4*s*s))+Vector((0,0,z))))
            f=[(j*5+q,j*5+q+1,j*5+q+6,j*5+q+5) for j in range(8) for q in range(4)]; C.add((v,f),'st_pvc')
        p.add(beam(M@(a+Vector((0,0,H-296))),M@(b+Vector((0,0,H-296))),34,10,1),'st_al')
    C=Part('St_booth_curtain',coll); strips((-W/2+30,-D/2,0),(-30,-D/2,0),(.30,.72)); strips((30,-D/2,0),(W/2-30,-D/2,0)); strips((-W/2+30,D/2,0),(-30,D/2,0),(0,.90));      # 前室が付く範囲は暖簾を張らない strips((30,D/2,0),(W/2-30,D/2,0)); strips((-W/2,-D/2+30,0),(-W/2,D/2-30,0)); strips((W/2,-D/2+30,0),(W/2,D/2-30,0)); C.done()
    import vial as V_
    Q=M@T(-W/2+360,-D/2-32,1500); p.add(box(300,110,420,6),'st_w',Q@T(0,-55,0)); hmi(p,Q@T(0,-110,70),220,150); V_.port(p,Q@T(0,-110,-310),1,1,4,170,1); p.add(cyl(42,0,16,40,2),K,Q@T(-60,-110,-110)@U); p.add(cyl(37,16,17,40,0),'st_w',Q@T(-60,-110,-110)@U); p.add(box(1.5,1,30,0),'p_red',Q@T(-54,-127.5,-102)@R(25,'Y')); estop(p,Q@T(75,-110,-110)); p.add(beam(Q@Vector((0,-20,210)),Q@Vector((0,-20,985)),40,24,2),'st_al')
    lbl(p,'GRAFT ROOM',95,M@T(950,-D/2-31,H-178),'logo_p'); lbl(p,'ISO 5 AT TABLE / KEEP CURTAIN CLOSED',34,M@T(-950,-D/2-31,H-178)); p.add(box(W-60,250,3,0),'st_w',M@T(0,-D/2-28,H-180)@U@R(0)) if 0 else [p.add(box(W/2-70,4,236,0),'st_w',M@T(x,-D/2-26,H-180)) for x in(-950,950)]; p.done()
    # --- 中: 移植台 ---
    p=Part('St_graft_table',coll); Q=M@T(250,150,0); p.add(box(1800,760,40,8),'st_ss',Q@T(0,0,880)); [p.add(box(1800,16,34,3),'st_ss',Q@T(0,s*372,913)) for s in(-1,1)]; [p.add(cyl(5,900,900.6,12,0),'st_blk',Q@T(-780+i*60,-240+j*60,0)) for i in range(27) for j in range(9) if (i+j)%2]; p.add(loft([(120,rr(420,300,50)),(400,rr(300,220,60)),(860,rr(300,220,60))]),'st_w',Q); p.add(ring(100,190,0,1,4) if 0 else box(900,560,90,20),K,Q@T(0,0,85)); [caster(p,Q@T(x,y,0),30) for x in(-380,380) for y in(-220,220)]
    for s in(-1,1):                                                           # 腱を張る治具: 荷重計つきの挟み具と送りねじ
        J=Q@T(s*430,-40,900); p.add(box(150,190,24,4),'st_al',J@T(0,0,12)); [p.add(cyl(9,-1,112,18,1),'st_ss',J@T(-85*0,y,58)@R(90*s,'Y')) for y in(-60,60)]; p.add(box(56,170,72,5),K,J@T(0,0,60)); p.add(cyl(30,0,46,32,2),'st_ss',J@T(-s*28,0,72)@R(-90*s,'Y')); p.add(box(60,56,60,5),'st_al',J@T(-s*104,0,72)); [p.add(bolt(5),'bolt',J@T(-s*104+a,b,102)) for a in(-18,18) for b in(-16,16)]; p.add(cyl(26,28,44,32,2),'accent',J@T(0,0,72)@R(90*s,'Y'))
    p.add(sweep([Q@Vector((-300,-40,972)),Q@Vector((0,-40,971)),Q@Vector((300,-40,972))],2.6,12,.3),'st_fib')
    B=muscle(Q@T(0,-40,960)); p.add(B[0],'st_med'); [p.add(g,'st_w') for g in B[1:]]; p.add(loft([(0,rr(330,130,30)),(6,rr(336,136,32)),(26,rr(336,136,32)),(26,rr(326,126,28)),(8,rr(326,126,28))]),'st_ss',Q@T(0,-40,900))
    for s in(-1,1):                                                           # 微動の操作器: 3軸ステージ+保持した針
        J=Q@T(s*230,190,900)@R(s*24); p.add(box(110,130,20,3),K,J@T(0,0,10)); p.add(cyl(14,20,150,24,1),'st_ss',J); [p.add(box(66,50,26,3),'st_al',J@T(0,-6*i,150+i*28)) for i in range(3)]; [p.add(cyl(11,0,34,24,2),K,J@T(33,-6*i,150+i*28)@R(90,'Y')) for i in range(3)]; a=Vector((0,-20,232)); b=Vector((-s*60,-190,96)); p.add(beam(a,a+(b-a)*.62,9,9,2),'st_ss',J); p.add(sweep([J@(a+(b-a)*.6),J@b],1.4,8),'st_ss')
    p.done(); p=Part('St_microscope',coll); Q=M@T(-1150,520,0)           # 床置きの実体顕微鏡: つり合い腕
    p.add(loft([(70,rr(560,520,90)),(150,rr(540,500,90)),(180,rr(260,240,60))]),'st_w',Q); [caster(p,Q@T(x,y,0),36) for x in(-210,210) for y in(-190,190)]; p.add(cyl(62,180,1560,40,4),'st_w',Q); p.add(cyl(70,1500,1610,40,4),K,Q); A0=Vector((0,0,1660)); A1=Vector((640,-140,1690)); A2=Vector((1330,-400,1560)); hd=Vector((1400,-410,1330))
    p.add(cyl(58,1610,1710,40,4),'st_w',Q); p.add(beam(A0,A1,96,84,18),'st_w',Q); p.add(cyl(60,-70,70,40,4),K,Q@T(*A1)); cap_plain(p,Q@T(*A1)@T(0,0,68),60); cap_plain(p,Q@T(*A2)@T(0,0,64),52); [p.add(beam(A1+Vector((0,0,z)),A2+Vector((0,0,z)),70,30,8),'st_w',Q) for z in(-36,36)]; p.add(sweep(coilp(Q@(A1+Vector((60,-22,0))),Q@(A1.lerp(A2,.75)),17,16),3,8),'st_ss'); p.add(cyl(52,-66,66,40,4),K,Q@T(*A2)); p.add(cyl(24,1420,1500,24,2),'st_ss',Q@T(A2.x,A2.y,0))
    J=Q@T(A2.x,A2.y,1330)@R(0); p.add(loft([(-60,rr(150,170,40)),(80,rr(160,190,46)),(100,rr(120,140,40))]),'st_w',J); p.add(cyl(42,-104,-60,40,2),K,J); p.add(ring(44,58,-112,-90,48,2),'st_d',J); p.add(ring(46,56,-113,-112,48,0),'st_led',J)
    for s in(-1,1): p.add(cyl(21,0,120,28,2),K,J@T(s*32,-86,40)@R(62,'X')); p.add(cyl(26,120,150,28,3),'cable',J@T(s*32,-86,40)@R(62,'X')); p.add(cyl(20,0,30,24,3),K,J@T(s*82,20,0)@R(90*s,'Y'))
    p.add(box(150,34,34,6),K,J@T(0,-110,-30)); p.done()
    p=Part('St_booth_fittings',coll); Q=M@T(620,150,H-40)                                      # 移植灯
    p.add(cyl(60,-40,0,32,3),'st_al',Q); p.add(cyl(20,-420,-40,24,1),'st_w',Q); p.add(cyl(34,-460,-400,28,3),K,Q); p.add(beam((0,0,-430),(-330,-60,-520),44,36,8),'st_w',Q); J=Q@T(-420,-80,-560)@R(-14,'Y')@R(8,'X'); p.add(rev([(0,60),(60,60),(200,28),(214,10),(206,0),(0,0)],56,0),'st_w',J); [p.add(cyl(23,-1.5,.5,20,0),'st_led',J@T(a*math.cos(k*2*math.pi/n+a),a*math.sin(k*2*math.pi/n+a),0)) for a,n in((0,1),(75,6),(150,12)) for k in range(n)]; p.add(cyl(13,-90,0,18,3),K,J)
    Q=M@T(1330,-560,0)@R(-20)                                                           # 器具の台車
    for z in(300,820): p.add(box(700,460,20,8),'st_ss',Q@T(0,0,z)); [p.add(box(700,6,36,2),'st_ss',Q@T(0,s*228,z+20)) for s in(-1,1)]
    [p.add(cyl(13,80,900,18,1),'st_ss',Q@T(x,y,0)) for x in(-330,330) for y in(-210,210)]; [caster(p,Q@T(x,y,0),32) for x in(-330,330) for y in(-210,210)]
    p.add(box(420,280,3,1),'st_g',Q@T(-110,0,832)); r_=random.Random(8)
    for i in range(9):                                                         # 鑷子・持針器・鋏
        x=-280+i*42; L=r_.uniform(130,190); p.add(beam((x,-L/2,838),(x+r_.uniform(-6,6),L/2,838),4,3,.5),'st_ss',Q); p.add(beam((x+7,-L/2+8,838),(x+2,L/2,838),4,3,.5),'st_ss',Q); 
        if i%3==0: [p.add(torus(10,2.2,0,24,8),'st_ss',Q@T(x+a,-L/2-9,838)) for a in(-7,15)]
    for i in range(3): p.add(rev([(0,0),(34-i*4,0),(38-i*4,70),(34-i*4,70),(30-i*4,4),(0,4)],32,0),'st_ss',Q@T(170+i*62,60-i*50,830)); 
    [p.add(box(230,170,90,6),'st_w',Q@T(-190+i*250,0,356)) for i in range(2)]
    Q=M@T(430,-560,0); p.add(cyl(170,560,625,44,18),'st_d',Q); p.add(cyl(24,140,560,24,1),'st_ss',Q); [p.add(beam((0,0,120),(250*math.cos(a),250*math.sin(a),70),34,26,6),'st_al',Q) for a in(k*2*math.pi/5 for k in range(5))]; [caster(p,Q@T(240*math.cos(a),240*math.sin(a),0),26) for a in(k*2*math.pi/5 for k in range(5))]; p.done()
def coilp(a,b,r,n):
    d=b-a; Q=frame(d,0,a); L=d.length; return [Q@Vector((r*math.cos(t),r*math.sin(t),L*t/(2*math.pi*n))) for t in np.linspace(0,2*math.pi*n,n*14)]
def muscle(M):
    """試験片: 紡錘形の筋束 1本。両端で腱(組紐)に移る"""
    P=[];n=40; m=28
    v=[];f=[]
    for i in range(n):
        u=i/(n-1); x=-125+250*u; r=3+25*math.sin(math.pi*u)**1.25
        for k in range(m): a=2*math.pi*k/m; q=r*(1+.045*math.sin(7*a+u*5)+.02*math.sin(13*a)); v.append(M@Vector((x,q*math.cos(a)*1.25,q*math.sin(a)*.8)))
    f=[(i*m+k,i*m+(k+1)%m,(i+1)*m+(k+1)%m,(i+1)*m+k) for i in range(n-1) for k in range(m)]; G=[(v,f)]
    for s in(-1,1): G.append(sweep([M@Vector((s*(118+j*.7),6.2*math.cos(j*1.1),6.2*math.sin(j*1.1))) for j in range(24)],.9,6))
    return G
def perfusion(coll,M,at):
    """灌流装置: 貯液槽3・ローラーポンプ3・中空糸の酸素付加器3・加温。1系統=標本1体"""
    import vial
    p=Part('St_perfusion',coll); p.add(box(1200,700,60,6),K,M@T(0,0,110)); vial.port(p,M@T(430,-352,420),1,1,5,200,1); [caster(p,M@T(x,y,0),36) for x in(-520,520) for y in(-280,280)]; [extr(p,M@Vector((x,y,140)),M@Vector((x,y,1750)),40) for x in(-580,580) for y in(-330,330)]; [extr(p,M@Vector((-560,y,z)),M@Vector((560,y,z)),40) for y in(-330,330) for z in(700,1730)]; [extr(p,M@Vector((x,-310,z)),M@Vector((x,310,z)),40) for x in(-580,580) for z in(700,1730)]; p.add(box(1120,620,12,1),'st_ss',M@T(0,0,726))
    for i in range(3):
        x=-370+i*370; Q=M@T(x,60,140); p.add(rev([(0,40),(60,40),(140,90),(150,110),(150,440),(140,460),(60,500),(60,515),(0,515)],56,0),'st_ss',Q); [p.add(cyl(11,0,95,14,1),'st_ss',Q@T(105*math.cos(a),105*math.sin(a),0)) for a in(.5,2.6,4.7)]; p.add(torus(151,3,275,56,8),'st_ss',Q); p.add(box(24,6,280,2),'st_blk',Q@T(0,-152,270)); p.add(box(12,2,170,0),'st_med',Q@T(0,-155.5,225))
        Q=M@T(x,-120,732); p.add(box(250,300,170,10),'st_w',Q@T(0,0,85)); p.add(cyl(86,0,26,56,2),K,Q@T(0,-150,92)@U); p.add(torus(66,8,20,56,10),'st_pvc',Q@T(0,-150,92)@U); [p.add(cyl(15,18,36,24,1),'st_ss',Q@T(46*math.cos(a),-150,92+46*math.sin(a))@U) for a in(.6,2.7,4.8)]; p.add(beam((-46*math.cos(.6),-190,92-46*math.sin(.6)),(46*math.cos(.6),-190,92+46*math.sin(.6)),16,6,2),'st_al',Q); p.add(box(80,2,22,1),'st_scr',Q@T(-60,-151,152)) if 0 else p.add(box(90,2,20,1),'st_blk',Q@T(-66,-151,156))
        Q=M@T(x,150,1080); p.add(cyl(48,0,330,40,3),'st_pvc',Q); p.add(cyl(40,20,310,32,0),'st_w',Q); [p.add(rev([(0,z),(54,z),(54,z+32),(30,z+46),(0,z+46)] if z else [(0,-14),(30,-14),(54,0),(54,32),(0,32)],40,0),K,Q) for z in(0,300)]; [p.add(cyl(9,48,84,16,1),'st_ss',Q@T(0,0,z)@U) for z in(50,280)]; p.add(beam((0,48,165),(0,176,165),30,30,4),'st_al',Q); lbl(p,f'S{i+1}',46,M@T(x-66,-271,800))
        P=[Vector((x,60,655)),Vector((x,60,690)),Vector((x+60,-230,700)),Vector((x+60,-300,760)),Vector((x+60,-292,824))]; p.add(sweep(smooth([M@q for q in P],8),9,12),'st_pvc'); p.add(sweep(smooth([M@q for q in P],8),6.5,10),'st_med')
        P=[Vector((x-60,-292,824)),Vector((x-90,-300,1000)),Vector((x-90,-60,1040)),Vector((x,110,1020)),Vector((x,150,1066))]; p.add(sweep(smooth([M@q for q in P],8),9,12),'st_pvc'); p.add(sweep(smooth([M@q for q in P],8),6.5,10),'st_med')
        c=at[i]; I=M.inverted(); L=I@Vector((c[0]*1000+330,c[1]*1000-60,0)); P=[M@Vector((x,150,1426)),M@Vector((x,150,1640)),M@Vector((x,150,2380+i*70))]; z=2380+i*70; e=Vector((c[0]*1000+250,c[1]*1000+40,z)); w=M@Vector((x,150,z)); y=e.y+0*i; mid=[Vector((w.x,2700-i*75,z)),Vector((e.x,2700-i*75,z)),e,Vector((e.x,e.y,2030))]     # 天井下を通ってカプセルの蓋へ
        p.add(sweep(fillet(P+mid,60),11,14),'st_ss'); p.add(sweep(fillet([q+Vector((34,-34 if q.y<2800 else 0,0)) for q in P+mid],60),11,14),'st_ss')
        for q in range(3):
            X=w.x+(e.x-w.x)*(q+.5)/3; p.add(cyl(5,z,4500,10,0),'st_gal',T(X,2700-i*75-17,0)); p.add(box(30,90,6,1),'st_gal',T(X,2700-i*75-17,z-14))
    # 文献どおりの付帯設備 (Said 2022 / Werner 2017)
    E_=M@T(-520,-150,0); p.add(box(260,220,300,8),'st_w',E_@T(0,0,1600)); p.add(box(210,6,180,2),'st_blk',E_@T(0,-114,1620))
    [p.add(cyl(13,0,10,16,1),'st_led' if i==1 else 'st_ss',E_@T(-70+70*i,-114,1490)@R(-90,'X')) for i in range(3)]
    lbl(p,'NMES  3 Hz / 250 us',10,E_@T(0,-116,1440)); p.add(box(260,16,80,3),'st_al',E_@T(0,-114,1772)); lbl(p,'STIM-3',18,E_@T(0,-122,1772))
    for i,(ttl,col) in enumerate((('EXCHANGE 500 mL','st_med'),('WASTE','st_d'))):     # 3時間ごとの交換液と廃液
        B_=M@T(810,-180+i*250,0)@R(-8+16*i); p.add(box(230,70,330,16),col,B_@T(0,0,1420)); p.add(box(120,24,40,6),'st_pvc',B_@T(0,0,1600))
        p.add(cyl(7,0,120,12,0),'st_ss',B_@T(0,0,1600)); p.add(box(170,5,60,1),'st_w',B_@T(0,-38,1500)); lbl(p,ttl,9,B_@T(0,-42,1500))
        p.add(sweep(smooth([B_@Vector((0,0,1255)),B_@Vector((-60,-40,1120)),M@Vector((500,-200,980))],8),7,10),'st_pvc')
        p.add(beam((580,-330+i*20,1700),(810,-180+i*250,1700),26,20,2),'st_al',M); p.add(cyl(9,1600,1706,12,1),'st_ss',B_@T(0,0,0))
    O_=M@T(-700,300,0); p.add(cyl(84,120,900,32,6),'st_w',O_); p.add(cyl(44,900,1010,24,4),'st_ss',O_); p.add(cyl(58,1010,1046,24,2),'st_d',O_)
    [p.add(torus(92,8,20,32,8),'st_ss',O_@T(0,0,z)) for z in(360,760)]; lbl(p,'O2',22,O_@T(0,-86,620)); p.add(box(120,6,60,1),'st_w',O_@T(0,-85,620))
    p.add(box(520,14,110,4),'st_al',M@T(0,-348,1520)); lbl(p,'31.5 C   93 mmHg   Hb 5 g/dL',14,M@T(0,-356,1520))
    hmi(p,M@T(0,-352,1330),360,240); p.add(box(300,30,20,3),'st_al',M@T(0,-340,1330)); [p.add(beam((s*140,-340,1330),(s*140,-340,1712),24,16,2),'st_al',M) for s in(-1,1)]; estop(p,M@T(420,-352,1330)); lbl(p,'PERFUSION PF-3',52,M@T(-250,-352,1722)); p.done()
def fillet(P,r):
    """角を丸めた配管の経路"""
    o=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        u=(a-b); v=(c-b)
        if u.length<1 or v.length<1 or u.normalized().dot(v.normalized())<-.999: continue
        k=min(r,u.length*.45,v.length*.45); A,B=b+u.normalized()*k,b+v.normalized()*k; o+=[A*(1-t)**2+b*2*t*(1-t)+B*t*t for t in np.linspace(0,1,8)]
    return o+[P[-1]]
def cold(coll,Yb):
    """南の壁沿い: 滅菌器・超低温庫・培養庫・純水と流し・液体窒素の保存容器"""
    M=T(3750,Yb+450,0)@R(180); p=Part('St_autoclave',coll)
    p.add(box(1000,860,1750,10),'st_ss',M@T(0,0,955)); p.add(box(960,800,80,2),K,M@T(0,0,40)); p.add(box(980,6,420,3),'st_w',M@T(0,-432,1590)); hmi(p,M@T(-280,-435,1590),240,170); lbl(p,'STEAM STERILIZER',34,M@T(170,-436,1640)); lbl(p,'134 C / 0.22 MPa',30,M@T(170,-436,1580)); p.add(ring(300,372,0,60,72,6),'st_ss',M@T(-40,-430,940)@U); D=M@T(-40,-490,940)
    p.add(rev([(0,60),(120,56),(240,38),(330,8),(345,0),(345,-26),(0,-26)],72,0),'st_ss',D@U); [p.add(beam((60*math.cos(a),-44,60*math.sin(a)),(372*math.cos(a),-14,372*math.sin(a)),46,26,6),'st_al',D) for a in(k*math.pi/4 for k in range(8))]; p.add(cyl(66,40,92,40,5),K,D@U); p.add(torus(170,12,120,56,12),'st_ss',D@U); [p.add(beam((0,-118,0),(168*math.cos(a),-120,168*math.sin(a)),16,12,3),'st_ss',D) for a in(.52,2.62,4.71)]; p.add(cyl(24,80,130,24,3),'st_ss',D@U); p.add(box(70,120,420,10),'st_al',M@T(368,-480,940)); [p.add(cyl(26,-60,60,24,3),K,M@T(368,-545,940+z)) for z in(-150,150)]
    p.add(cyl(34,0,18,36,2),K,M@T(260,-435,1440)@U); p.add(cyl(30,18,19,36,0),'st_w',M@T(260,-435,1440)@U); p.add(sweep(smooth([M@Vector(q) for q in((350,100,1830),(350,100,2300),(350,380,2380),(350,400,3400))],8),30,16),'st_gal'); p.done()
    M=T(4760,Yb+440,0)@R(180); p=Part('St_ult_freezer',coll); p.add(box(860,800,1890,14),'st_w',M@T(0,20,1045)); p.add(box(840,780,90,4),K,M@T(0,20,55)); p.add(box(850,90,1420,16),'st_w',M@T(0,-430,1240)); p.add(box(850,6,2,0),'st_d',M@T(0,-383,1240)); [p.add(box(780,4,8,0),K,M@T(0,-381,150+i*24)) for i in range(14)]; handle(p,M@T(-340,-475,1240),420,K); p.add(box(60,40,120,8),'st_al',M@T(-385,-490,1240)); [p.add(cyl(16,-60,60,20,2),'st_ss',M@T(424,-440,1240+z)) for z in(-560,0,560)]; hmi(p,M@T(140,-475,1800),300,110); lbl(p,'-80 C',90,M@T(150,-476,1560)); lbl(p,'MUSCLE GRAFT BANK',34,M@T(150,-476,1480)); p.done()
    M=T(5640,Yb+420,0)@R(180); p=Part('St_incubators',coll)
    for z in(140,1000):
        Q=M@T(0,0,z); p.add(box(700,680,840,16),'st_w',Q@T(0,0,425)); p.add(box(640,44,700,14),'st_w',Q@T(0,-364,395)); p.add(box(500,6,540,10),'st_blk',Q@T(0,-388,400)); p.add(box(488,3,528,8),'st_pvc',Q@T(0,-393,400)); handle(p,Q@T(-290,-386,400),200,'st_al'); p.add(box(300,3,46,2),'st_blk',Q@T(-120,-342,796)); p.add(box(70,1,22,0),'st_scr',Q@T(-200,-344.5,796)); lbl(p,'CO2 37.0 C',26,Q@T(170,-342,796))
    [p.add(box(60,60,130,4),K,M@T(x,y,70)) for x in(-300,300) for y in(-280,280)]; p.done()
    M=T(6560,Yb+392,0)@R(180); p=Part('St_sink_bench',coll); p.add(box(980,640,720,4),'st_w',M@T(0,20,460)); p.add(box(960,600,100,2),K,M@T(0,20,50)); [(p.add(box(474,18,640,3),'st_w',M@T(x,-309,470)),handle(p,M@T(x+(190 if x<0 else -190),-318,640),150)) for x in(-242,242)]
    for g in(box(260,680,36,4),): p.add(g,'st_ss',M@T(-360,0,838)); p.add(g,'st_ss',M@T(360,0,838))
    [p.add(box(460,h_,36,3),'st_ss',M@T(0,y,838)) for y,h_ in((-290,100),(290,100))]; [p.add(box(a,b,220,2),'st_ss',M@T(x,y,730)) for a,b,x,y in((460,6,0,-240),(460,6,0,240),(6,480,-230,0),(6,480,230,0))]; p.add(box(460,480,6,0),'st_ss',M@T(0,0,623)); p.add(ring(18,38,626,630,32,1),K,M); p.add(box(980,16,160,3),'st_ss',M@T(0,332,936)); p.add(sweep(smooth([M@Vector(q) for q in((0,270,856),(0,270,1130),(0,240,1190),(0,150,1200),(0,90,1170),(0,80,1100))],8),13,16),'st_ss'); [p.add(beam((s*90,270,856),(s*90,190,905),14,14,3),'st_ss',M) for s in(-1,1)]
    Q=M@T(330,130,856); p.add(box(280,360,520,12),'st_w',Q@T(0,0,260)); hmi(p,Q@T(0,-180,420),180,110); p.add(cyl(14,0,60,20,1),K,Q@T(0,-200,230)@U); lbl(p,'ULTRAPURE',26,Q@T(0,-181,320)); [p.add(rev([(0,0),(44,0),(46,8),(46,120),(18,160),(18,185),(0,185)],32,0),'st_pvc',M@T(-430+i*100,180,856)) for i in range(3)]; [p.add(cyl(22,160,190,24,1),K,M@T(-430+i*100,180,856)) for i in range(3)]; p.done()
def overhead(cP,X0,X1,Y0,Y1):
    p=Part('St_cable_ladder',cP); Z=3420
    def ladder(a,b):
        a,b=Vector(a),Vector(b); d=(b-a).normalized(); n=Vector((-d.y,d.x,0)); L=(b-a).length; [p.add(beam(a+n*s*150,b+n*s*150,70,8,1),'st_gal') for s in(-1,1)]; [p.add(beam(a+d*x-n*148+Vector((0,0,-22)),a+d*x+n*148+Vector((0,0,-22)),26,14,1),'st_gal') for x in np.arange(120,L,300)]
        for x in np.arange(800,L,1900): [p.add(cyl(5,Z-60,4640,10,0),'st_gal',T(*(a+d*x+n*s*190).xy,0)) for s in(-1,1)]; q=a+d*x; p.add(beam(q-n*215+Vector((0,0,-46)),q+n*215+Vector((0,0,-46)),30,20,1),'st_gal')
        r_=random.Random(int(L)); 
        for k in range(9):
            of=-118+k*29; P=[a+d*x+n*(of+r_.uniform(-5,5))+Vector((0,0,-4+r_.uniform(-2,3))) for x in np.arange(0,L+1,400)]; p.add(sweep(resample(smooth(P,5),90),r_.choice((8,10,12)),8),'cable')
    ladder((X0+200,-2900,Z),(X1-300,-2900,Z)); ladder((1750,Y0+300,Z),(1750,-3060,Z))
    def drop(P,k=3): [p.add(sweep(smooth([Vector(q)+Vector((i*24,i*7,0)) for q in P],8),9,8),'cable') for i in range(k)]
    drop(((1700,-5300,Z),(1560,-5300,Z+20),(1150,-5300,Z-120),(900,-5340,2900),(420,-5200,2480),(415,-5180,2160))) ; drop(((1800,-4700,Z),(1960,-4700,Z+20),(2300,-4700,3260),(2700,-4760,2960),(3150,-4790,2860))); p.done()
    p=Part('St_supply_duct',cP); x,z,rad=6650,3700,230; ya,yb=Y0+150,1200                         # スパイラルダクト: はぜの線と吹出口
    p.add(cyl(rad,0,yb-ya,56,2),'st_gal',T(x,ya,z)@R(-90,'X')); p.add(sweep([Vector((x+(rad+1)*math.cos(a),ya+a/(2*math.pi)*130,z+(rad+1)*math.sin(a))) for a in np.arange(0,(yb-ya)/130*2*math.pi,.28)],3.2,5),'st_gal')
    for y in np.arange(ya+900,yb,1500): p.add(box(520,220,60,3),'st_gal',T(x,y,z-rad-6)); p.add(box(480,180,8,1),K,T(x,y,z-rad-36)); [p.add(box(470,3,18,0),'st_w',T(x,y-80+i*20,z-rad-38)@R(30,'X')) for i in range(9)]
    for y in np.arange(ya+700,yb,2400): p.add(torus(rad+6,5,0,56,8),'st_gal',T(x,y,z)@R(90,'X')); [p.add(cyl(5,z,4660,10,0),'st_gal',T(x+s*(rad+8),y,0)) for s in(-1,1)]
    p.done(); p=Part('St_sprinkler',cP); zz=4050; p.add(cyl(44,0,X1+200-X0-3400-600,24,1),'st_g',T(X0+3100,Y0+420,zz)@R(90,'Y'))
    for x in(-1000,2900,5400):
        p.add(cyl(21,0,Y1-Y0-950,16,1),'st_g',T(x,Y0+420,zz)@R(-90,'X'))
        for y in np.arange(Y0+1300,Y1-900,2800): p.add(cyl(14,-95,0,14,1),'st_g',T(x,y,zz)); p.add(cyl(9,-128,-95,12,1),'st_ss',T(x,y,zz)); p.add(cyl(2.6,-124,-104,8,0),'p_red',T(x+0,y,zz-8)); p.add(cyl(19,-139,-136,20,0),'st_ss',T(x,y,zz)); p.add(cyl(5,0,4660-zz,10,0),'st_gal',T(x,y+400,zz)); p.add(torus(24,4,0,24,8),'st_gal',T(x,y+400,zz)@R(90,'X'))
    p.done()
def walls(cP,X0,X1,Y0,Y1):
    """拭き取れる壁パネル(南・東)。継ぎ目はシール、足元は曲面の幅木"""
    p=Part('St_wall_panels',cP); H=2380
    for k,(L,Q) in enumerate(((X1-X0,T(X0,Y0,0)@R(180)@T(-(X1-X0),0,0)),(Y1-Y0,T(X1,Y0,0)@R(-90)@T(-(Y1-Y0),0,0)))):
        n=round(L/1200); w=L/n
        for i in range(n): p.add(box(w-5,8,H-100,1.2),'st_wall',Q@T((i+.5)*w,-4,100+(H-100)/2))
        p.add(box(L,3,H-100,0),'st_d',Q@T(L/2,-1.5,100+(H-100)/2)); p.add(box(L,11,38,2),'st_al',Q@T(L/2,-5.5,H+10)); p.add(plate(Polygon([(0,0),(0,102),(9,102),(10,60),(13,26),(19,5),(24,0)]),lambda u,v,h:Q@Vector((h,-u,v)),L,0,0,0),'st_g'); p.add(box(L,18,120,5),'st_g',Q@T(L/2,-17,860)) if k==0 and 0 else None
    p.done()
def install(cP,X0,X1,Y0,Y1,H0):
    import kit,process,props,capsule; smats(); props.pmats(); f=(kit.FONT,kit.FONT_LOGO); kit.FONT=kit.FONT_LOGO=kit.font()
    import sheath as SH, heat as HT; braider(cP,T(150,-5300,0)); HT.furnace(cP,T(6600,-1000,0)@R(-90)); HT.mediatank(cP,T(6560,1200,0)@R(-90)); SH.sheath(cP,T(1760,-6250,0)); SH.counter(cP,T(-700,-6950,0)@R(180)); booth(cP,T(4150,-5500,0)); import clean as CL; CL.install(cP); perfusion(cP,T(6560,2560,0)@R(-90),capsule.AT); cold(cP,Y0+12); overhead(cP,X0,X1,Y0,Y1); walls(cP,X0,X1,Y0,Y1)
    import detail as DT; DT.install(cP,X0,X1,Y0,Y1,H0)      # 壁の配線・配管の識別表示
    p=Part('St_floor_marks',cP); [p.add(box(a,b,1,0),'h_tape',T(x,y,.8)) for a,b,x,y in((4100,50,4150,-7150),(4100,50,4150,-3850),(50,3250,2075,-5500),(50,3250,6225,-5500))]; p.add(ring(1290,1340,0,1.2,120,0),'h_tape',T(150,-5300,0)); p.done(); kit.FONT,kit.FONT_LOGO=f
if __name__=='__main__': o={k:(v if isinstance(v,str) else round(v,3 if v<1 else 2)) for k,v in need().items()}; json.dump(o,open(HERE+'/stations.json','w'),ensure_ascii=False,indent=1); [print(k,v) for k,v in o.items()]

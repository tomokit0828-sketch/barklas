"""組紐のあとの2工程 (論文の裏づけで追加):
  CS-2 被覆機 : 裸の炭素繊維腱は体内で断片化し、破片が所属リンパ節へ移る (Jenkins 1978 JBJS-Br 60-B:520 / Amis 1988 JBJS-Br 70-B:628)。
                吸収性ポリマーの鞘を浸漬で着けてから紫外線で固める。
  PC-1 断片計数器 : 被覆後の腱を洗った液の中の 20um 超の粒子を数え、上限を超えた巻きは出さない。
正面 = -Y、単位 mm"""
import math,random
from hydra import *
from stations import U,lbl,panel,screws,caster,foot,handle,hmi,estop,extr,smats
def sheath(coll,M):
    p=Part('St_sheath',coll); H=1980
    p.add(box(560,760,70,6),K,M@T(0,0,110)); [caster(p,M@T(x,y,0),32) for x in(-220,220) for y in(-300,300)]
    for x in(-240,240):
        for y in(-330,330): extr(p,M@Vector((x,y,145)),M@Vector((x,y,H)),40)
    for z in(900,H-30): [extr(p,M@Vector((-220,y,z)),M@Vector((220,y,z)),40) for y in(-330,330)]
    p.add(box(520,700,14,1),'st_ss',M@T(0,0,152))
    # 浸漬槽: 吸収性ポリマーの溶液。槽は二重で、外側に温水を回す
    Q=M@T(0,-40,0); p.add(cyl(78,300,1520,48,3),'st_pvc',Q); p.add(cyl(62,320,1500,40,0),'st_med',Q); p.add(cyl(92,280,360,48,4),'st_ss',Q); p.add(cyl(92,1480,1540,48,4),'st_ss',Q)
    [p.add(cyl(13,0,52,18,1),'st_ss',Q@T(78*math.cos(a),78*math.sin(a),z)@R(90,'Y')@R(math.degrees(a)*0,'Z')) for a,z in((0,420),(math.pi,1400))]
    p.add(sweep(smooth([Q@Vector((126,0,420)),Q@Vector((200,0,330)),Q@Vector((214,-150,260)),Q@Vector((214,-150,180))],6),9,10),'st_pvc')
    p.add(box(170,150,120,8),K,Q@T(214,-150,120)); p.add(cyl(44,120,190,32,3),'st_ss',Q@T(214,-150,0)); lbl(p,'DIP',22,M@T(214,-266,250))
    # 上の送り: 案内車 → 槽 → 紫外線の筒 → 巻取り
    for z,r_ in((1700,54),(1700,54)): pass
    T0=M@T(0,-40,1700)@R(90,'X'); p.add(cyl(54,-16,16,40,2),'st_ss',T0); p.add(ring(54,62,-18,18,40,1),'st_al',T0); p.add(cyl(9,-70,70,16,1),'st_ss',T0)
    T1=M@T(190,-40,1700)@R(90,'X'); p.add(cyl(40,-14,14,36,2),'st_ss',T1); p.add(cyl(8,-60,60,16,1),'st_ss',T1)
    # 紫外線硬化筒 (石英管 + 外側に反射の覆い)
    Q=M@T(190,-40,0); p.add(cyl(26,620,1560,32,0),'alumina' if 'alumina' in MATS else 'st_pvc',Q); p.add(cyl(13,640,1540,20,0),'st_led',Q)
    p.add(rev([(34,600),(72,600),(72,1580),(34,1580)],40,2),'st_al',Q); p.add(box(150,120,90,6),K,Q@T(0,0,540)); p.add(box(150,120,70,6),K,Q@T(0,0,1600))
    lbl(p,'UV',26,M@T(286,-116,1300),'logo_p')
    p.add(sweep(smooth([M@Vector(q) for q in((-230,-40,1700),(-54,-40,1754),(0,-40,1754),(60,-40,1730),(140,-40,1620),(190,-40,1560),(190,-40,620),(190,-40,300),(250,-40,230))],8),2.8,8),'st_fib')
    p.add(sweep(smooth([M@Vector(q) for q in((0,-40,1646),(0,-40,320),(0,-40,230),(80,-40,200))],8),2.4,8),'st_fib')
    # 操作盤・銘板
    J=M@T(0,-346,1180); hmi(p,J,300,200); screws(p,J,340,240); estop(p,M@T(-180,-346,1180))
    import vial; vial.port(p,M@T(180,-346,840),1,1,6,200,1)       # 共通のカートリッジ供給口
    p.add(box(500,12,190,2),'st_w',M@T(0,-346,1830)); [p.add(bolt(5),'bolt',M@T(x,-353,z)@U) for x in(-230,230) for z in(1756,1904)]
    lbl(p,'CS-2',48,M@T(-150,-353,1856)); lbl(p,'TENDON SHEATHING',21,M@T(-150,-353,1810)); lbl(p,'RESORBABLE / UV CURE',15,M@T(-150,-353,1782))
    logo(p,120,'logo_p',lambda u,v,h:M@Vector((u+140,-354-h,1826+v)),0,1); p.done()
def counter(coll,M):
    """断片の計数: 洗浄液を吸い上げ、20um超の粒子を数える。机と計数器と小瓶"""
    p=Part('St_fragment_count',coll); r_=random.Random(11)
    p.add(box(1200,620,34,5),'st_ss',M@T(0,0,880)); [p.add(box(1200,16,30,3),'st_ss',M@T(0,s*302,910)) for s in(-1,1)]
    for x in(-520,520):
        for y in(-250,250): extr(p,M@Vector((x,y,40)),M@Vector((x,y,880)),40); foot(p,M@T(x,y,0),44)
    p.add(box(1060,460,12,1),'st_g',M@T(0,0,420));
    Q=M@T(-220,40,897); p.add(box(360,300,300,10),'st_w',Q@T(0,0,150)); p.add(box(300,4,160,2),'st_blk',Q@T(0,-152,180)); p.add(box(270,2,8,0),'st_scr',Q@T(0,-154,232)); [p.add(box(240*(.3+.5*((i*5)%4)/4),2,5,0),'st_scr',Q@T(0,-154,200-i*16)) for i in range(4)]
    [p.add(cyl(9,0,6,16,1),'st_ss',Q@T(-120+60*i,-152,70)) for i in range(3)]; p.add(cyl(24,300,340,28,2),'st_ss',Q@T(130,-80,0)); p.add(cyl(16,0,120,20,1),'st_ss',Q@T(130,-80,340))
    p.add(sweep(smooth([Q@Vector((130,-80,452)),Q@Vector((150,-120,430)),Q@Vector((250,-150,300)),Q@Vector((250,-150,120))],6),4,8),'st_pvc')
    for i in range(4): x=180+i*78; p.add(cyl(26,0,96,28,2),'st_pvc',M@T(x,-60,914)); p.add(cyl(24,4,46,24,0),'st_med' if i<2 else 'st_pvc',M@T(x,-60,914)); p.add(cyl(27,96,108,28,1),'st_w',M@T(x,-60,914))
    import vial as V_; V_.port(p,M@T(-430,-312,560),1,0,7,160,1)
    p.add(box(300,180,22,3),'st_al',M@T(255,-60,900)); lbl(p,'PC-1',34,M@T(-220,-194,1130)); lbl(p,'FRAGMENT COUNT  > 20 um  MAX 25 /mL',16,M@T(-220,-194,1098))
    p.done()

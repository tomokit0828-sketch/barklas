"""実際の研究所に要るものを、用途から逆算する。
need(): 繊維の生産量 → 原料 → 危険 → 換気・冷却・電力 の順に計算し、設備の数と寸法を決める (python lab.py → lab.json)
equip(cP,..): その設備の造形。概念設計であり、法令・高圧ガス・消防の審査は別途必要。"""
import math,json,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); R_=22.414
def need():
    o={}; hall=12.4*14*4.7; o['建屋容積_m3']=hall
    # 1. 原料: 36時間で繊維365m(0.2g/m)と靴の被覆60g。炭素の5%が繊維になる (直接紡糸の実測 0.07-10%, Mikhalchan 2021)
    C=365*.2+60; ac=C/.05/(24/26); sl=ac/26*R_/36/60; o['成長する炭素_g']=C; o['アセチレン流量_SLM']=sl; o['アセチレン7kg容器で回せる回数']=7000/ac
    # C2H2:NH3 = 1:4 (Hofmann 2003, New J Phys 5:153 の 50:200 sccm)。NH3は非晶質炭素を削る側で、量は原料より多い
    nh3=4*sl; o['アンモニア流量_SLM(アセチレンの4倍)']=nh3; o['アンモニア10kg容器の持ち時間_h']=10000/17*R_/(nh3*60)
    h2=1.0; o['水素流量_SLM(触媒還元とパージのみ)']=h2; o['水素容器47L/15MPaの持ち時間_h']=7000/(h2*60)
    o['成長温度_C(靴型表面)']=700; o['成長速度_um/min']=3.2*1e3/(36*60); o['活性化エネルギー_eV(プラズマCVD)']=.23   # Hofmann 2003 APL 83:135
    o['靴型の材質']='アルミナ被覆鋼 (700Cに耐える。樹脂の靴型には直接生やせない)'
    # 2. 漏えい: 容器1本が全部出たときの建屋内濃度と、爆発下限・許容濃度
    for n,v,lim,u in (('水素',7.0,4.0,'爆発下限'),('アセチレン',7000/26*R_/1000,2.5,'爆発下限'),('アンモニア',10000/17*R_/1000,.0025,'許容濃度25ppm')): o[f'{n} 全量漏えい時_%']=v/hall*100; o[f'{n} {u}_%']=lim
    cab=2*.10*1.0*3600; o['ガス容器収納庫の排気_m3/h(開口0.1m2×1m/s×2台)']=cab; o['漏えい5SLMを爆発下限の1/4に薄める風量_m3/h']=5/(.25*.025)*60/1000
    o['アンモニアを25ppmまで薄めるのに要る風量_m3/h']=nh3/25e-6*60/1000      # 建屋換気では不可能 → 収納庫を密閉し、検知で元弁を閉じ、排気は水洗塔へ
    o['アンモニアの扱い']='希釈では無理。収納庫の密閉排気＋検知連動の遮断＋水洗塔(NH3は水に極めて溶けやすい)'
    # 3. 排気: 繊維粉じんの吸込みフード(レシーバ式 Q=1.4PHv)、ドラフト
    hood=1.4*(4*.9)*.55*.30*3600; draft=1.35*.45*.5*3600; tot=cab+hood+draft; o['巻取機上フード_m3/h']=hood; o['ドラフト_m3/h']=draft; o['総排気_m3/h']=tot; o['換気回数_回/h']=tot/hall; dia=lambda q:2*math.sqrt(q/3600/10/math.pi)*1000
    o['フードのダクト径_mm(10m/s)']=dia(hood); o['主ダクト径_mm(10m/s)']=dia(tot); o['収納庫のダクト径_mm']=dia(cab)
    o['繊維粉じんの管理濃度_ug/m3']=1.0; o['その測り方']='元素状炭素の呼吸性粉じん 8時間平均 (NIOSH CIB 65, 2013)'   # 長いCNTは石綿様 (Poland 2008)
    o['粉じんの処理']='捕集点を囲い、HEPAで濾してから排気'
    # 4. 真空: 1.5mbar で C2H2+NH3+H2 を流し続ける
    q=(sl+nh3+h2)*1000; o['処理ガスの合計_SLM']=q/1000; o['運転圧力_mbar']=1.5; o['必要な排気速度_m3/h']=q/1.5*60/1000
    V=4/3*math.pi*.6**3; o['粗引き時間_分(250m3/h, 1Paまで)']=V/250*math.log(1e5)*60
    # 5. プラズマ源の成立条件
    o['ECR磁場_mT(2.45GHz)']=2*math.pi*2.45e9*9.109e-31/1.602e-19*1e3       # 87.5mT = 875G (Popov 1989)
    o['ECRの遮断密度_cm-3']=7.4e10; o['ECRの運転圧力_Pa']='0.001-13'; o['ECRアーム']='成長室(150Pa)より低圧。差動排気した上流のラジカル源として使う'
    o['ICPの電子密度_cm-3']='1e10-1e12'; o['ICPの表皮厚_cm']='1.6-3.6 (Hopwood 1992)'; o['石英管の半径_cm']=9.9; o['電力の入り方']='表皮厚 < 管半径。外周の殻に入る'
    # 6. 冷却・電力
    heat=3.0+4*1.5; o['プラズマ投入電力_kW']=heat; o['冷却水_L/min(温度差5K)']=heat/(4.186*5)*60; o['冷却機の能力_kW(余裕1.3)']=heat*1.3
    kva=dict(ICP高周波電源=5,ECRマイクロ波電源=10,真空ポンプ=7,冷却機=5,排気ファン=3.7,巻取機と計測=3,照明と空調=8); k=sum(kva.values()); o['電力_kVA']=k; o['主幹電流_A(三相200V)']=k*1000/200/math.sqrt(3)
    o['無停電電源_kVA(制御・検知・排気処理・灌流)']=3; o['灌流を保つ時間_分']=30; o['緊急シャワーまでの距離_m(収納庫から, 目安15m以内)']=math.hypot(7.87-1.3,4.4-1.25); return o
def equip(cP,X0,X1,Y0,Y1,H0):
    import bpy,random; from mathutils import Vector; from kit import T,R,Part,box,cyl,rev,ring,beam,sweep,smooth,resample,torus,text,textpoly,logo,mat,MATS,bolts; from process import NORTH,digits
    mat('lab_glass','#cfd6da',0,.06,'none') if 'lab_glass' not in MATS else 0; b=next(n for n in MATS['lab_glass'][0].node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs; b['Alpha'].default_value=.16
    mat('lab_scr','#aebfc4',0,.3,'none',emit=.32) if 'lab_scr' not in MATS else 0; mat('lab_exit','#e8efe9',0,.4,'none',emit=1.6) if 'lab_exit' not in MATS else 0
    [mat(k,c,0,ro,'none') for k,c,ro in(('lab_white','#c4c3be',.42),('lab_dark','#26282b',.5)) if k not in MATS]; r=random.Random(4); W='lab_white'; D='lab_dark'; S='sus'; lab=lambda p,s,h,M,m='mk_k':text(p,s,h,m,M@NORTH)
    def feet(p,M,w,d): [p.add(cyl(22,0,40,14),'cable',M@T(x,y,0)) for x in(-w/2+50,w/2-50) for y in(-d/2+50,d/2-50)]
    import terminal; crt=terminal.unit
    # --- 1. ガス容器収納庫 ×2 (可燃: C2H2,H2 / 毒性: NH3 + 不活性 Ar) : 常時排気、ガラス窓、散水ヘッド、自動遮断弁 ---
    p=Part('Lab_gas_cabinets',cP)
    for cx,nm,gs in ((1045,'FLAMMABLE GAS',('C2H2','H2')),(1625,'TOXIC GAS',('NH3','NH3'))):      # NH3 は C2H2 の4倍流すので2本立て (使用中+予備)
        M=T(cx,Y1-335,0); [p.add(box(20,630,2050,2),W,M@T(s*279,0,1025)) for s in(-1,1)]; p.add(box(578,630,24,2),W,M@T(0,0,2062)); p.add(box(578,630,40,2),D,M@T(0,0,20)); p.add(box(560,8,2050,0),W,M@T(0,311,1025))
        F=M@T(0,-318,0); [p.add(box(578,26,h,3),W,F@T(0,0,z)) for z,h in((1960,180),(860,120),(110,140))]; [p.add(box(60,26,1700,3),W,F@T(x,0,1000)) for x in(-259,0,259)]
        for x in(-130,130): p.add(box(202,5,960,0),'lab_glass',F@T(x,0,1395)); p.add(box(202,5,620,0),'lab_glass',F@T(x,0,490)); p.add(box(14,30,150,3),'steel_b',F@T(x*.12,-22,1000))
        [p.add(box(150,4,9,0),D,F@T(0,-14,70+q*22)) for q in range(5)]; lab(p,nm,34,F@T(-60,-14,1985)); [lab(p,g,46,F@T(-140+270*i,-14,1915)) for i,g in enumerate(gs)]; p.add(box(90,40,60,4),D,F@T(215,-20,1975)); p.add(cyl(7,0,5,12),'h_ind',F@T(215,-41,1985)@R(90,'X'))
        if cx>1500:      # 不活性ガス(Ar)は別置き: 壁の金具に1本
            A_=T(2010,Y1-330,0); p.add(cyl(116,0,1480,36,6),'h_mid',A_); p.add(cyl(60,1480,1620,32,4),'steel_b',A_); p.add(cyl(78,1620,1660,32,2),'h_galv',A_)
            p.add(box(300,40,30,3),W,A_@T(0,150,1180)); p.add(box(300,40,30,3),W,A_@T(0,150,560)); [p.add(torus(124,9,20,40,10),'steel_b',A_@T(0,0,z)) for z in(560,1180)]
            p.add(box(170,6,70,2),W,A_@T(0,-120,900)); lab(p,'AR',30,A_@T(0,-124,900))
        p.add(cyl(82,2070,3470,36),'h_galv',T(cx,Y1-585,0)); p.add(ring(82,104,2074,2090,36),'h_mid',T(cx,Y1-585,0)); p.add(box(60,130,190,5),D,T(cx+105,Y1-585,2300))
    p.add(sweep([Vector((2050,Y1-585,3560)),Vector((X0+560,Y1-585,3560))],172,32,8),'h_galv'); [p.add(torus(176,5,0,36,8),'h_mid',T(x,Y1-585,3560)@R(90,'Y')) for x in range(X0+900,2000,1100)]; p.add(sweep(smooth([Vector((X0+560,Y1-585,3560)),Vector((X0+520,Y1-585,3700)),Vector((X0+520,Y1-500,4010))],8),172,32,8),'h_galv'); [p.add(cyl(5,3730,H0,8),'h_galv',T(x,Y1-585,0)) for x in(-3000,-1500,0,1500)]; p.done()
    # --- 2. 巻取機の上の吸込みフード (導電性の繊維粉じんを吸う) ---
    p=Part('Lab_fiber_hood',cP); M=T(2050,690,0); q=[(450,450,1990),(450,450,2090),(170,170,2400)]
    def fr(a,b):
        v=[]; f=[]
        for x,y,z in(a,b): v+=[Vector((x,y,z)),Vector((-x,y,z)),Vector((-x,-y,z)),Vector((x,-y,z))]
        return v,[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
    [p.add(fr(a,b),'h_galv',M) for a,b in zip(q,q[1:])]; [p.add(beam(a,b,30,30,2),'h_mid',M) for a,b in (((-450,-450,1990),(450,-450,1990)),((450,-450,1990),(450,450,1990)),((450,450,1990),(-450,450,1990)),((-450,450,1990),(-450,-450,1990)))]
    p.add(sweep(resample(smooth([M@Vector((0,0,2390)),M@Vector((0,0,3150)),Vector((2050,1100,3560)),Vector((2050,Y1-585,3560))],10),60),170,32,8),'h_galv'); [p.add(cyl(5,2095,H0,8),'h_galv',M@T(x,y,0)) for x in(-420,420) for y in(-420,420)]; lab(p,'FIBER DUST EXHAUST',38,M@T(0,-456,2040))
    # HEPA と ばく露限界の掲示 (NIOSH CIB 65: 炭素系粒子 1 ug/m3, 8h TWA)
    p.add(box(820,820,120,6),'h_galv',M@T(0,0,2150)); [p.add(box(760,24,80,2),W,M@T(0,-300+150*i,2150)) for i in range(5)]
    p.add(box(460,10,180,3),W,M@T(0,-462,1880)); lab(p,'HEPA H14',26,M@T(0,-468,1902)); lab(p,'EC 1 ug/m3  8h TWA',14,M@T(0,-468,1866))
    p.add(box(300,8,210,3),'mk_r' if 'mk_r' in MATS else D,M@T(-430,-300,1600)@R(90)); lab(p,'RESPIRATOR',13,M@T(-434,-300,1640)@R(90),'logo_w'); lab(p,'REQUIRED',13,M@T(-434,-300,1620)@R(90),'logo_w')
    p.done()
    # --- 3. 受電盤と無停電電源 ---
    p=Part('Lab_power',cP); M=T(-1950,Y1-240,0); p.add(box(900,420,1560,8),'h_steel',M@T(0,0,800)); [p.add(box(430,8,1440,4),'h_steel',M@T(x,-214,800)) for x in(-222,222)]; p.add(box(26,20,120,3),D,M@T(20,-226,820)); [p.add(cyl(38,0,14,28),D,M@T(-330+110*i,-218,1330)@R(90,'X')) for i in range(3)]; [p.add(cyl(31,14,15,28),'logo_w',M@T(-330+110*i,-218,1330)@R(90,'X')) for i in range(3)]; lab(p,'MAIN 3P 200V 125A',32,M@T(-215,-220,1450)); [p.add(cyl(26,1580,3120,16),'h_galv',M@T(x,60,0)) for x in(-280,-180,-80)]
    M=T(-1090,Y1-420,0); p.add(box(420,680,1050,8),D,M@T(0,0,560)); feet(p,M,420,680); p.add(box(250,6,90,2),'black',M@T(0,-342,930)); lab(p,'UPS 3kVA',30,M@T(0,-344,1020),'logo_w'); [p.add(box(330,5,7,0),'h_joint',M@T(0,-342,160+q*24)) for q in range(20)]; p.done()
    # --- 4. 冷却水: 循環冷却機 → 頭上配管 → 装置 ---
    p=Part('Lab_chiller',cP); M=T(6250,Y1-620,0); p.add(box(1000,800,1500,10),W,M@T(0,0,800)); feet(p,M,1000,800); [p.add(box(820,6,12,0),'h_joint',M@T(0,-402,240+q*26)) for q in range(24)]; p.add(cyl(300,1550,1640,48),D,M); [p.add(torus(60+60*i,4,0,40,6),'steel_b',M@T(0,0,1645)) for i in range(4)]; p.add(box(240,8,110,2),'black',M@T(-300,-404,1330)); lab(p,'CHILLER 12kW',42,M@T(150,-406,1340)); [p.add(cyl(42,0,16,28),'logo_w',M@T(100+120*i,-402,1150)@R(90,'X')) for i in range(3)]
    for i,(o,m) in enumerate(((0,'sus'),(110,'h_mid'))): p.add(sweep(resample(smooth([M@Vector((-500,100+o,500)),M@Vector((-620,100+o,520)),Vector((5560,Y1-150,2440-o)),Vector((5300,Y1-150,2440-o)),Vector((620+o,Y1-150,2440-o)),Vector((470+o,Y1-150,2300)),Vector((470+o,Y1-160,120)),Vector((470+o,Y1-420,40)),Vector((470+o,1500,40)),Vector((450+o,900,40)),Vector((400+o*.6,640,140)),Vector((330+o*.5,520,430))],9),70),21,12),m)
    [p.add(box(26,150,170,2),'h_mid',T(x,Y1-75,2385)) for x in range(1000,5400,1100)]; p.done()
    # --- 5. 真空排気の後段: 未反応ガスを処理塔へ ---
    p=Part('Lab_pump_exhaust',cP); p.add(sweep(resample(smooth([Vector((-1760,1250,330)),Vector((-1900,1330,330)),Vector((-2300,1330,90)),Vector((-2800,1180,90)),Vector((-3060,960,380)),Vector((-3230,910,480))],10),12),30,20,3.5),'sus'); [p.add(cyl(44,-9,9,24),'steel_b',T(x,y,z)@R(a)@R(90,'Y')) for x,y,z,a in((-1770,1255,330,150),(-3225,912,478,-160))]; p.done()
    # --- 6. 緊急シャワーと洗眼器 (アンモニア) ---
    p=Part('Lab_emergency_shower',cP); M=T(X1-330,1250,0)@R(-90); p.add(cyl(24,0,2250,20),'h_galv',M@T(0,120,0)); p.add(cyl(110,0,14,32),'h_galv',M@T(0,120,0)); p.add(sweep(smooth([(0,120,2230),(0,90,2280),(0,-300,2290),(0,-380,2240)],8),20,14),'h_galv',M); p.add(rev([(0,2235),(24,2235),(120,2170),(118,2162),(0,2165)],36),S,M@T(0,-380,0)); p.add(beam((60,-60,2280),(60,-60,1640),8,8,1),'steel_b',M); p.add(torus(60,6,0,24,8),'steel_b',M@T(60,-60,1580)@R(90,'X'))
    p.add(rev([(0,900),(40,905),(150,960),(156,960),(44,896),(0,892)],36),S,M@T(0,-90,0)); [p.add(cyl(13,960,985,16),'cable',M@T(x,-90,0)) for x in(-45,45)]; p.add(beam((0,120,930),(0,-60,900),40,30,3),'h_galv',M); p.add(box(240,6,240,2),'sign',M@T(0,146,1800)); lab(p,'EMERGENCY',30,M@T(0,142,1840)); lab(p,'SHOWER / EYE',26,M@T(0,142,1780)); p.done()
    # --- 7. ガス検知: 天井(H2,C2H2,NH3は空気より軽い)・収納庫・入口の表示盤、積層灯 ---
    p=Part('Lab_gas_detection',cP)
    for x,y,z in ((700,-900,3950),(-500,1500,3950),(1335,Y1-900,3300)): p.add(cyl(9,z,H0,10),'h_galv',T(x,y,0)); p.add(box(110,90,130,8),W,T(x,y,z-60)); p.add(cyl(26,-60,0,20),'steel_b',T(x,y,z-125))
    M=T(-2750,Y0+36,1480)@R(180); p.add(box(420,70,300,6),W,M); [p.add(box(82,4,46,1),'black',M@T(-141+94*i,-37,60)) for i in range(4)]; [lab(p,s,18,M@T(-141+94*i,-37,12)) for i,s in enumerate(('H2','C2H2','NH3','O2'))]; [p.add(cyl(6,0,4,10),'h_ind',M@T(-141+94*i,-36,-30)@R(90,'X')) for i in range(4)]; lab(p,'GAS MONITOR',26,M@T(0,-37,115))
    M=T(-90,Y1-30,2450); p.add(box(80,60,60,3),D,M); [p.add(cyl(27,40+i*48,86+i*48,24),k,M@T(0,-20,0)) for i,k in enumerate(('sign','h_mid','mk_r'))]
    M=T(X0+30,-8450,2330)@R(90); p.add(box(420,50,170,5),W,M); p.add(box(390,4,140,2),'lab_exit',M@T(0,-26,0)); lab(p,'EXIT',90,M@T(0,-29,0)); p.done()
    # --- 8. 呼吸器の収納 (入口) ---
    p=Part('Lab_scba_cabinet',cP); M=T(-3300,Y0+130,1350)@R(180); p.add(box(380,250,900,6),W,M); p.add(box(300,5,560,0),'lab_glass',M@T(0,-128,-60)); p.add(box(306,4,566,1),D,M@T(0,-126,-60)); p.add(cyl(62,-260,120,28),'h_steel',M@T(0,-180,-60)); p.add(cyl(18,120,170,16),'brass',M@T(0,-180,-60)); [p.add(beam((x,-210,-280),(x,-210,140),26,8,2),'cable',M) for x in(-70,70)]; lab(p,'RESPIRATOR',40,M@T(0,-128,340)); p.done()
    # --- 9. 操作卓: 装置から離れて遠隔運転、非常停止、鍵式の開放許可 ---
    p=Part('Lab_control_desk',cP); M=T(4950,-1500,0)@R(-112); p.add(box(1900,780,34,5),'h_wood',M@T(0,0,730)); [p.add(box(60,700,710,3),'h_mid',M@T(x,0,356)) for x in(-900,900)]; p.add(box(1740,20,420,2),'h_mid',M@T(0,340,500)); [crt(p,M@T(x,130,748)@R(a),w,seed=i) for i,(x,a,w) in enumerate(((-560,12,'map'),(-90,0,'text'),(385,-10,'wave')))]
    [terminal.keyboard(p,M@T(x,-250,747),x<-100) for x in(-620,-40)]; p.add(box(330,210,90,6),D,M@T(620,-200,790)); p.add(cyl(26,0,34,24),'estop',M@T(540,-200,836)); p.add(cyl(15,0,20,20),'steel_b',M@T(640,-200,836)); p.add(box(8,34,3,1),'steel_b',M@T(640,-200,866)); lab(p,'LID INTERLOCK',18,M@T(640,-306,800),'logo_w')
    p.add(box(230,180,60,10),D,M@T(780,60,778)); p.add(box(220,60,40,12),D,M@T(780,30,826)); [p.add(box(210,297,3+3*q,0),'p_paper',M@T(230+14*q,-190+8*q,750+3*q)@R(9*q-8)) for q in range(3)]; C=M@T(-150,-760,0)@R(24)
    [p.add(beam((0,0,90),(260*math.cos(a*1.2566),260*math.sin(a*1.2566),60),36,24,4),D,C) for a in range(5)]; [p.add(cyl(26,-12,12,16),'cable',C@T(260*math.cos(a*1.2566),260*math.sin(a*1.2566),27)@R(90,'Y')) for a in range(5)]; p.add(cyl(26,80,440,18),'steel_b',C); p.add(box(460,450,80,34),'p_chair',C@T(0,0,480)); p.add(box(430,70,480,34),'p_chair',C@T(0,-230,820)); p.add(beam((0,-190,470),(0,-236,700),60,14,3),D,C); logo(p,300,'logo_p',lambda u,v,h:M@Vector((-u,351+h,500+v)),0,1); p.done()
    # --- 10. ドラフト (前処理の溶剤) ---
    p=Part('Lab_fume_hood',cP); M=T(X1-440,2650,0)@R(-90); p.add(box(1500,780,850,6),W,M@T(0,0,425)); [p.add(box(700,8,680,3),W,M@T(x,-394,430)) for x in(-370,370)]; p.add(box(1540,820,40,4),D,M@T(0,0,870)); [p.add(box(70,780,1350,3),W,M@T(x,0,1565)) for x in(-715,715)]; p.add(box(1500,40,1350,2),W,M@T(0,370,1565)); p.add(box(1500,780,200,4),W,M@T(0,0,2270)); p.add(box(1360,8,620,0),'lab_glass',M@T(0,-350,1800)); p.add(box(1360,30,34,3),'steel_b',M@T(0,-356,1480)); p.add(cyl(125,2370,H0,36),'h_galv',M@T(0,60,0)); lab(p,'FUME HOOD',54,M@T(0,-392,2270))
    for x,h,rr in((-420,190,48),(-300,150,38),(-160,230,34),(250,160,60)): p.add(rev([(0,0),(rr,0),(rr,h*.6),(rr*.35,h*.8),(rr*.35,h),(rr*.3,h),(rr*.3,h*.8),(0,h*.7)],24),'lab_glass',M@T(x,60,892)); p.add(cyl(rr*.92,3,h*.4,24),r.choice(('h_mid','sign','h_dark')),M@T(x,60,892))
    p.add(cyl(130,892,960,32),S,M@T(480,60,0)); p.done()
    # --- 11. 分析台: 引張試験機・精密天秤・顕微鏡・小型電子顕微鏡 ---
    p=Part('Lab_analysis_bench',cP); M=T(X1-430,-900,0)@R(-90); p.add(box(3000,780,40,4),D,M@T(0,0,860)); [p.add(box(60,740,840,3),'h_steel',M@T(x,0,420)) for x in(-1450,-480,480,1450)]; [p.add(box(900,640,24,2),'h_steel',M@T(x,0,200)) for x in(-965,0,965)]
    Q=M@T(-1050,60,880); p.add(box(480,420,130,8),W,Q@T(0,0,65)); [p.add(cyl(18,130,980,20),'steel_b',Q@T(x,60,0)) for x in(-160,160)]; p.add(box(430,120,80,6),W,Q@T(0,60,600)); p.add(box(430,130,70,6),W,Q@T(0,60,990)); [p.add(cyl(30,a,b,20),'steel_b',Q@T(0,60,0)) for a,b in((130,230),(480,560))]; p.add(cyl(1.6,230,480,8),'cf',Q@T(0,60,0)); lab(p,'TENSILE 5kN',26,Q@T(0,-212,70))
    Q=M@T(-420,40,880); p.add(box(230,340,90,8),W,Q@T(0,0,45)); p.add(cyl(45,90,98,28),S,Q@T(0,40,0)); [p.add(box(a,b_,220,0),'lab_glass',Q@T(x,y,200)) for a,b_,x,y in((4,220,-100,50),(4,220,100,50),(200,4,0,-60),(200,4,0,160))]; p.add(box(208,230,8,1),W,Q@T(0,50,314)); p.add(box(110,4,34,1),'black',Q@T(0,-171,52))
    Q=M@T(60,40,880); p.add(box(200,270,46,8),W,Q@T(0,0,23)); p.add(beam((0,110,40),(0,110,330),70,60,8),W,Q); p.add(beam((0,120,320),(0,-60,350),70,60,8),W,Q); [p.add(cyl(13,0,110,16),D,Q@T(x,-60,360)@R(35,'X')) for x in(-32,32)]; p.add(cyl(26,180,300,20),'steel_b',Q@T(0,-20,0)); p.add(box(150,140,10,2),D,Q@T(0,-20,130)); [p.add(cyl(24,-90,90,20),D,Q@T(0,90,110)@R(90,'Y')) for _ in(0,)]
    Q=M@T(960,60,880); p.add(box(520,560,480,14),W,Q@T(-120,0,240)); p.add(cyl(95,480,760,36),S,Q@T(-120,40,0)); p.add(cyl(60,760,860,30),D,Q@T(-120,40,0)); p.add(cyl(70,0,30,28),'steel_b',Q@T(-120,-280,250)@R(90,'X')); crt(p,Q@T(338,0,0),'wave',.92); lab(p,'SEM',44,Q@T(-280,-282,420)); lab(p,'SAMPLE  001-047',26,M@T(0,-392,860),'logo_w'); p.done()
    # --- 12. 更衣と廃棄: 防じん服のロッカー、繊維専用の掃除機、導電性繊維の廃棄ドラム ---
    p=Part('Lab_gowning',cP); M=T(X1-270,-3900,0)@R(-90)
    for i in range(4): x=-600+400*i; p.add(box(392,500,1800,5),'h_steel',M@T(x,0,950)); p.add(box(372,10,1740,3),'h_steel',M@T(x,-254,950)); [p.add(box(200,4,8,0),'h_joint',M@T(x,-260,1600+q*22)) for q in range(6)]; p.add(box(14,22,90,3),'steel_b',M@T(x+140,-264,980))
    p.add(box(1500,320,40,4),'h_wood',M@T(0,-720,430)); [p.add(box(40,300,410,2),'h_mid',M@T(x,-720,205)) for x in(-650,650)]; lab(p,'GOWNING / NO LOOSE FIBER',44,M@T(0,-262,1890)); p.done()
    p=Part('Lab_fiber_waste',cP)
    for i,(x,y) in enumerate(((7750,-5350),(7720,-6050))): M=T(x,y,0)@R(-90+12-20*i); p.add(rev([(0,6),(286,6),(292,0),(292,290),(300,300),(292,310),(292,580),(300,590),(292,600),(292,870),(298,880),(286,884),(280,860),(0,860)],48),'h_mid',M); p.add(box(300,4,170,1),'sign',M@T(0,-297,450)); lab(p,'CARBON FIBER',30,M@T(0,-300,470)); lab(p,'CONDUCTIVE DUST',24,M@T(0,-300,420))
    M=T(7600,-7600,0)@R(-60); p.add(cyl(190,120,560,36),S,M); p.add(rev([(190,560),(196,565),(196,640),(150,760),(0,790)],36),D,M); [p.add(cyl(38,-14,14,18),'cable',M@T(160*math.cos(a),160*math.sin(a),40)@R(90,'Y')) for a in(.8,2.4,3.9,5.5)]; p.add(sweep(resample(smooth([M@Vector((0,-190,420)),M@Vector((0,-330,400)),M@Vector((-260,-420,60)),M@Vector((-420,-120,30)),M@Vector((-300,260,30))],10),12),24,14,2.5),'cable'); lab(p,'HEPA',40,M@T(0,-192,300)); p.done()
    # --- 13. 窒素 (パージ・非常時の置換) ---
    p=Part('Lab_nitrogen_dewar',cP); M=T(7700,4350,0); p.add(rev([(0,130),(200,130),(250,180),(250,1180),(200,1290),(90,1330),(90,1370),(0,1370)],48),S,M); [p.add(cyl(48,-16,16,18),'cable',M@T(190*math.cos(a),190*math.sin(a),50)@R(90,'Y')) for a in(.5,2.6,4.7)]; p.add(torus(200,12,0,40,8),'steel_b',M@T(0,0,1460)); [p.add(beam((200*math.cos(a),200*math.sin(a),1250),(200*math.cos(a),200*math.sin(a),1460),18,18,2),'steel_b',M) for a in(0,1.57,3.14,4.71)]; p.add(cyl(12,1370,1480,12),'brass',M); lab(p,'LN2 / PURGE',46,M@T(0,-252,800)); p.done()
if __name__=='__main__': o={k:(v if isinstance(v,str) else round(v,3 if v<1 else 2)) for k,v in need().items()}; json.dump(o,open(HERE+'/lab.json','w'),ensure_ascii=False,indent=1); [print(k,v) for k,v in o.items()]

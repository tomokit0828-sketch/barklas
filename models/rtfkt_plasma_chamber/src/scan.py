"""非接触三次元計測ステーション SC-1。台座に載せた立体 (FD-01) を研究対象として測る。

  何をする機械か
    回転台で対象を割り出しながら、門型の架台に載せた投影器と二台のカメラで縞を投影し、
    位相シフト法で形を測る。併せてラマン分光 (532 nm) で表面の材質を、
    赤外サーモと加振で内部の空隙や割れを調べる。どれも対象に触れない。

  数字の逆算 (石像の計測で確立された値に合わせてある)
    刻みの目標 0.25 mm。Digital Michelangelo Project (Levoy et al., SIGGRAPH 2000) が
    ノミの跡を残せる限界として採った値で、同プロジェクトの測距儀は標準距離 1.2 m、
    奥行き分解能 0.1 mm、XY 間隔 0.25 mm だった。
    ここでは同じ標準距離 1.2 m、焦点距離 25 mm、1/1.8 型 12 M 画素 (有効 14.1 x 10.3 mm) として
      視野 = 14.1 x 1200 / 25 = 677 mm  →  刻み = 677 / 4096 = 0.165 mm (目標より細かい)
      三角測量角 25 度  →  基線 = 2 x 1200 x tan(12.5) = 532 mm
      被写界深度 (F11、許容錯乱円 2 画素 = 6.9 um) = 2 N c (d/f)^2 = 350 mm
    対象の表面積は三軸 1.23 / 0.75 / 0.85 m の楕円体近似で 11.0 m^2。
    一枚の有効面積は 0.677 x 0.495 を 3 割重ねて 0.235 m^2 なので 47 枚。
    実際は割り出し 24 分割 x 高さ 3 段 = 72 枚で、余裕を見て重ねる。
    点数は 11.0 / (0.165e-3)^2 = 4.0 億点。2 mm の面に整理すると約 550 万三角形。
    回転台の割り出し誤差は外周 (半径 1.3 m) で刻みを下回らねばならない。
      0.165 mm / 1300 mm = 1.27e-4 rad = 0.0073 度  →  18 ビット絶対値エンコーダ (0.0014 度) を使う。
    寸法の基準は基準球 Ø38.1 三個と、炭素繊維の 1 m スケールバー (20 +/-2 K で +/-1 um)。

正面 = -Y、単位 mm"""
import math
import hydra as HY
from hydra import *
from stations import U,lbl,panel,screws,foot,handle,hmi,estop,smats
import vial as V
def need():
    f,w,px,d=25.,14.1,4096,1200.
    fov=w*d/f; pitch=fov/px
    base=2*d*math.tan(math.radians(12.5))
    dof=2*11*.0069*(d/f)**2
    a,b,c=1.23,.75,.85
    S=4*math.pi*((( (a*b)**1.6+(a*c)**1.6+(b*c)**1.6 )/3)**(1/1.6))
    patch=(fov/1000)*(fov*10.3/14.1/1000)*.49
    R=1.3; ang=math.degrees(pitch/1000/R)
    return {'目的':'対象に触れずに形・材質・内部の欠陥を測る','対象':'FD-01 (2.46 x 1.49 x 1.70 m)',
            '刻みの目標_mm':0.25,'目標の出典':'Digital Michelangelo Project (Levoy et al. 2000): ノミの跡を残せる間隔',
            '標準距離_mm':int(d),'焦点距離_mm':int(f),'センサ':'1/1.8型 12M画素 (14.1 x 10.3 mm)',
            '視野_mm':round(fov,0),'実際の刻み_mm':round(pitch,3),'三角測量角_度':25,'基線_mm':round(base,0),
            '被写界深度_mm':round(dof,0),'対象の表面積_m2':round(S,1),'一枚の有効面積_m2':round(patch,3),
            '必要枚数':math.ceil(S/patch),'実際の撮影':'割り出し 24 分割 x 高さ 3 段 = 72 枚',
            '総点数_億':round(S/(pitch/1000)**2/1e8,1),'整理後_万三角形':round(S/(.002**2)/1e4,0),
            '回転台_直径_mm':2600,'回転台_耐荷重_kg':500,'割り出し_度':15,
            '必要な角度分解能_度':round(ang,4),'エンコーダ':'18 ビット絶対値 (0.0014 度)',
            '寸法の基準':'基準球 Ø38.1 x 3、炭素繊維スケールバー 1000 mm','材質分析':'ラマン分光 532 nm (クラス 3B)',
            '内部の検査':'赤外サーモグラフィと加振 (20-2000 Hz) による固有振動数の変化'}
def smats2():
    smats()
    if 'sc_ball' in MATS: return
    mat('sc_ball','#d8dbdd',1,.08,'none')                    # 基準球 (SUS 鏡面)
    mat('sc_proj','#141518',0,.3,'none',emit=.0)             # 投影器の窓
    mat('sc_beam','#b9a2ff',0,.3,'none',emit=2.4)            # 投影された縞
def turntable(p,M,RT=1300,H=300):
    """回転台。外周に 24 分割の割り出し目盛、側面に駆動箱"""
    p.add(ring(0,RT+90,0,60,96,3),'st_d',M)                               # 据え付け板
    for i in range(6):                                                     # 水準出しの足 (6 点支持、500 kg)
        HY.foot(p,M@R(60*i)@T(0,RT+30,0)@R(90),150,110,74)
    p.add(ring(0,RT-40,60,H-40,96,2),'st_g',M)                            # 下部 (軸受と駆動)
    p.add(ring(0,RT,H-40,H,96,2),'st_ss',M)                               # 天板
    for i in range(24):                                                   # 割り出し目盛
        p.add(box(6,70,2,0),'st_blk',M@R(15*i)@T(0,RT-45,H+1))
    for i in range(4): lbl(p,f'{i*90:03d}',46,M@R(90*i)@T(0,RT-150,H+2)@R(90,'X')@R(180,'Z'))
    p.add(ring(0,420,H,H+12,64,2),'st_al',M)                             # 中央の受け
    drive(p,M,RT)
def drive(p,M,RT):
    """回転台の駆動。サーボ缶 -> ウォーム -> 平歯車 -> 旋回軸。側面の窓から歯車が見える"""
    import mech as MC
    D=M@T(RT-40,-240,170)
    p.add(box(420,360,300,6),'ge_dk',D)                                   # 駆動箱
    p.add(box(300,8,180,2),'cl_glass',D@T(0,-184,10))                     # 点検窓
    MC.gear(p,D@T(-60,-40,-70),20,5,16,0,40,'st_ss')                      # 平歯車 (m5 z20)
    MC.gear(p,D@T(-60,-40,-20),20,5,16,0,40,'st_ss')
    p.add(helix(22,7,-130,60,8,8,20),'st_al',D@T(60,-40,-25)@R(90,'Y'))   # ウォーム
    HY.hub(p,D@T(-60,-40,60)@R(-90,'Y'),58,46)                            # 旋回軸の出口
    HY.canister(p,D@T(150,-40,-120)@R(-90,'Y'),240,58)                    # サーボ
    for z in(-90,90):                                                     # 箱の合わせ目のボルト
        for x in(-170,0,170): p.add(bolt(9),'bolt',D@T(x,-181,z)@R(-90,'X'))
    E=M@R(-6)@T(0,RT-60,70)                                               # 18 ビット絶対値エンコーダの読み取り頭
    p.add(box(90,70,60,3),'st_g',E); p.add(box(60,10,30,1),'st_blk',E@T(0,-40,0))
    lbl(p,'18 BIT ABS',9,E@T(0,-41,34))
    p.add(ring(RT-110,RT-70,56,60,96,.6),'st_ss',M)                       # 読み取りの目盛環
    lbl(p,'500 KG',22,M@T(RT-40,-424,230)); lbl(p,'15 DEG INDEX',14,M@T(RT-40,-424,200))
def head(p,M):
    """計測ヘッド: 中央に投影器、左右にカメラ。基線 532、内向き 12.5 度"""
    p.add(box(260,180,150,6),'ge_dk',M)
    p.add(box(150,8,96,2),'sc_proj',M@T(0,-92,0))
    for s in(-1,1):
        Q=M@T(s*266,0,0)@R(-s*12.5)
        p.add(box(120,150,110,5),'ge_mid',Q); p.add(cyl(38,-76,-20,24,2),'ge_dk',Q@R(-90,'X'))
        p.add(cyl(32,-78,-76,24,0),'lens',Q@R(-90,'X'))
        p.add(box(60,40,30,3),'st_blk',Q@T(0,40,80))
    p.add(box(700,30,30,3),'st_al',M@T(0,70,0))
    HY.knuckle(p,M@T(0,92,0)@R(-90,'X'),46,70,-8)                         # 俯角の関節 (段取りで -8 度)
    HY.mesh_sleeve(p,M@T(-150,112,0)@R(-90,'X'),16,170,12,2.2)            # 配線の保護筒
    lbl(p,'SC-1',18,M@T(0,-92,96))
def gantry(p,M,W=2900,H=2700):
    """門型。片側の柱を昇降キャリッジが上下し、腕の先に計測ヘッドが付く"""
    for s in(-1,1):
        X=M@T(s*W/2,0,0)
        p.add(box(180,180,H,6),'st_al',X@T(0,0,H/2))
        p.add(box(320,320,24,4),'st_ss',X@T(0,0,12))
        [p.add(bolt(10),'bolt',X@T(x,y,26)@U) for x in(-120,120) for y in(-120,120)]
        for z in(600,1500,2400): p.add(box(200,200,14,2),'st_g',X@T(0,0,z))
    p.add(box(W,180,180,6),'st_al',M@T(0,0,H-90))
    p.add(box(W-420,60,60,3),'st_gal',M@T(0,-120,H-230))                  # 配線のレール
    for s in(-1,1):                                                        # 筋かい (測る門型は捩れを嫌う)
        A=Vector((s*W/2,120,H-180)); B=Vector((s*(W/2-60),760,420))
        HY.turnbuckle(p,M@frame(B-A,0,A),(B-A).length,26)
    Z=2300                                                                 # キャリッジの高さ (対象の頂部 1.99 m を越えて上から見下ろす)
    C=M@T(-W/2,0,Z)
    for y in(-70,70):                                                      # 直線案内 (柱の前面、2 条)
        p.add(box(28,20,2300,1),'st_ss',M@T(-W/2,y,H/2-100))
        for z in(-130,130): HY.block(p,C@T(-14,y,z)@R(90,'Y')@R(90),120,96,30,2)
    G=C@T(96,150,-60)@R(180,'X')                                           # つり合いのガススプリング (下向き)
    HY.barrel(p,G,780,26); HY.rod(p,G@T(0,0,780)@R(180,'X'),420,26,13)
    p.add(box(260,300,360,6),'st_g',C@T(110,0,0)); p.add(box(60,60,900,3),'steel_b',C@T(0,-110,0))
    p.add(box(1150,120,90,4),'st_al',C@T(575+90,-150,0))                   # 腕
    head(p,C@T(1250,-150,-60)@R(180))
    for i in range(5): p.add(box(70,16,70,2),'dt_tie',C@T(260+i*220,-150,46))
    lbl(p,'NON-CONTACT 3D SCAN',40,M@T(0,-92,H-60)); lbl(p,'SPECIMEN FD-01',24,M@T(0,-92,H-110))
    logo(p,150,'logo_p',lambda u,v,h:M@Vector((-W/2+520+u,-92-h,H-120+v)),0,1)
    p.add(box(300,4,120,0),'st_blk',M@T(W/2-460,-92,H-120))
    lbl(p,'LASER 532 NM',16,M@T(W/2-460,-95,H-95)); lbl(p,'CLASS 3B',16,M@T(W/2-460,-95,H-125))
def refs(p,M,RR=1400):
    """寸法の基準。基準球 3 個とスケールバー"""
    for a in(35,150,265):
        Q=M@R(a)@T(0,RR,0)
        p.add(cyl(26,0,300,16,2),'st_ss',Q); p.add(cyl(44,300,316,16,2),'st_al',Q)
        p.add(rev([(0,0),(19,6),(19,32),(0,38)],24,1.2),'sc_ball',Q@T(0,0,316))
        lbl(p,'REF',10,Q@T(0,-46,250))
    Q=M@R(200)@T(0,RR+120,0)
    p.add(box(1000,40,40,4),'ge_dk',Q@T(0,0,60))
    for x in(-440,0,440): p.add(cyl(16,0,2,16,0),'sc_ball',Q@T(x,-21,60)@R(90,'X'))
    p.add(box(60,60,60,4),'st_al',Q@T(-480,0,30)); p.add(box(60,60,60,4),'st_al',Q@T(480,0,30))
    lbl(p,'1000.000 MM',12,Q@T(0,-21,24))
def cart(p,M):
    """計測の制御盤。進み具合と点数を出す"""
    p.add(box(620,520,900,6),'st_w',M@T(0,0,490)); p.add(box(640,540,30,4),'st_ss',M@T(0,0,955))
    for x,y in((-240,-190),(240,-190),(-240,190),(240,190)): foot(p,M@T(x,y,0),40)
    hmi(p,M@T(0,-262,700),380,260); estop(p,M@T(220,-262,480))
    V.port(p,M@T(0,-262,250),1,1,9)
    lbl(p,'SCAN 041 / 072',14,M@T(-150,-262,430)); lbl(p,'PITCH 0.165 MM',14,M@T(-150,-262,408))
    lbl(p,'POINTS 2.31E8',14,M@T(-150,-262,386))
def station(coll,M,name='Scan_station'):
    p=Part(name,coll); smats2()
    turntable(p,M); gantry(p,M); refs(p,M); cart(p,M@T(1500,400,0)@R(196))
    p.done(); return p

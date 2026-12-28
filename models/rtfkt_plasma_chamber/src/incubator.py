"""卵の孵卵器 EI-1 (Egg Incubator)。利用者から渡された卵 (293 x 293 x 384 mm) を一個だけ扱う。

  寸法の逆算
    卵を回転楕円体とみなすと a=b=146.5 mm, c=192 mm で体積 17.3 L、密度 1.03 として質量 17.8 kg。
    転卵の回転半径は sqrt(a^2+c^2)=241 mm なので、±45 度振っても壁に当たらないよう庫の内径は 620 mm。
    高さは卵 384 + クレードル + 気流の助走で 780 mm。

  熱の逆算
    庫の表面積 = 側面 pi*0.62*0.78 + 上下 2*pi*0.31^2 = 2.12 m2。
    二重ガラス U=2.8 W/m2K、室温 20 度との差 17.5 K で貫流損失 104 W。
    加熱は 300 W のシーズヒータ (立ち上げと扉開放の回復に余裕を見て約 3 倍)。
    発生期の後半は胚自身の発熱が勝つので、同じ流路に冷却コイルを入れて切り替える
    (ダチョウ卵でも終盤は冷却側に回る: Meir & Ar 1990)。

  湿度と日数の逆算 (ここがこの機械の肝)
    殻の水蒸気コンダクタンスのアロメトリー G = 0.384 * W^0.814 (mg/day/torr, W は g: Ar & Rahn 1978) を
    17 800 g に当てはめると G = 1107 mg/day/torr。ただし鳥卵の実測は 1.5 kg 程度までで、これは外挿である。
    37.5 度の飽和水蒸気圧 48.1 torr、庫内 55 %RH なら差圧 21.6 torr、日あたり 23.9 g の減量。
    孵化までに初期質量の 15 % (2670 g) を失うとすると 112 日。
    一方、孵卵日数のアロメトリー (Rahn & Ar 1974: 質量 45 000 倍に対し日数は 8 倍) から見積もると 74 日。
    両者を合わせるには庫内 32 %RH が要る。そこで湿度は 32-55 %RH の可変とし、
    実機と同じく毎日の重量減 (0.6 %/day 目安) を見て制御する。載せ台はロードセル付き。

  転卵
    1 時間ごとに ±45 度。卵 17.8 + クレードル 6 kg、偏心を 20 mm と見て軸トルク 4.7 N*m、
    ウォーム 40:1 効率 0.7 でモータ側 0.17 N*m。

正面 = -Y、単位 mm"""
import os,math,bpy
from mathutils import Matrix,Vector
from hydra import *
from stations import U,lbl,panel,screws,foot,handle,hmi,estop,smats
import vial as V
W_EGG=17800.; A=146.5; C=192.                 # 卵: g と mm
def need():
    a,c=A/1000,C/1000; vol=4/3*math.pi*a*a*c; m=vol*1030
    Di,Hc=.62,.78; area=math.pi*Di*Hc+2*math.pi*(Di/2)**2
    U_=2.8; dT=17.5; loss=U_*area*dT
    G=.384*m*1000**0 if False else .384*(m*1000)**.814     # mg/day/torr
    psat=48.1                                              # torr @ 37.5 C
    def days(rh): return .15*m*1e6/(G*psat*(1-rh))         # 初期質量の 15% (mg) を失うまでの日数
    t_allo=8.6*(m*1000)**.22                               # 日数のアロメトリー (Rahn & Ar 1974)
    rh_fit=1-.15*m*1e6/(G*psat*t_allo)
    T=(m+6)*9.81*.020                                      # 転卵の軸トルク N*m (偏心 20 mm)
    return {'卵_長径_mm':2*C,'卵_短径_mm':2*A,'卵_体積_L':round(vol*1000,1),'卵_質量_kg':round(m,1),
            '庫_内径_mm':int(Di*1000),'庫_高さ_mm':int(Hc*1000),'転卵の回転半径_mm':round(math.hypot(A,C),0),
            '庫_表面積_m2':round(area,2),'熱貫流_W_m2K':U_,'室温との差_K':dT,'貫流損失_W':round(loss,0),
            'ヒータ_W':300,'殻のコンダクタンス_mg_day_torr':round(G,0),
            'コンダクタンスの出典':'G = 0.384 W^0.814 (Ar & Rahn 1978)。鳥卵の実測範囲を超える外挿',
            '設定温度_C':37.5,'湿度_%RH':'32-55 (可変)','日あたり減量_g_55%RH':round(G*psat*.45/1000,1),
            '孵卵日数_55%RH':round(days(.55),0),'孵卵日数_アロメトリー':round(t_allo,0),
            '両者が一致する湿度_%RH':round(rh_fit*100,0),'制御':'毎日の重量減 0.6 %/day を目標に湿度を調節 (ロードセル)',
            '転卵':'±45 度 / 60 分','転卵トルク_Nm':round(T,2),'減速':'ウォーム 40:1 効率 0.7 → モータ 0.17 N*m',
            '換気':'庫内 CO2 を 0.4 % 以下に保つ外気導入。流路はヒータと冷却コイルを兼ねる'}
def imats():
    smats()
    if 'eg_glass' in MATS: return
    mat('eg_glass','#f4f7f8',0,.006,'none',trans=.99,ior=1.473)   # ホウケイ酸ガラスの庫
    mat('eg_water','#cfd8dc',0,.02,'none',trans=.92,ior=1.333)    # 加湿槽の水
    mat('eg_pad','#2a2c31',0,.78,'rubber')                        # 卵を受けるシリコン
    mat('eg_lamp','#b9a2ff',0,.3,'none',emit=3.2)                 # 検卵灯
def _cradle(p,M):
    """卵を受ける揺りかご。輪 + シリコン当て 4 個、トラニオンで支える"""
    p.add(ring(150,168,-14,14,48,2),'st_ss',M)
    for i in range(4):
        Q=M@R(90*i+45)@T(0,158,0)
        p.add(box(46,20,120,4),'st_ss',Q@T(0,0,56)); p.add(box(52,26,44,8),'eg_pad',Q@T(0,-12,104))
    for i in range(3): p.add(box(12,300,10,2),'st_ss',M@R(60*i)@T(0,0,-16))
    for s in(-1,1):                                   # トラニオン軸
        p.add(cyl(13,0,96,20,1),'steel_b',M@T(s*168,0,0)@R(90*s,'Y'))
        p.add(rev([(13,0),(34,0),(34,18),(26,26),(13,26)],24,1),'st_al',M@T(s*248,0,0)@R(90*s,'Y'))
def _yoke(p,M,h=140):
    """クレードルを吊る門型。下は基板に締結、上でトラニオンを受ける"""
    for s in(-1,1):
        p.add(box(56,56,h,4),'st_al',M@T(s*272,0,h/2))
        [p.add(bolt(8),'bolt',M@T(s*272+x,0,10)@U) for x in(-18,18)]
        p.add(box(130,130,16,3),'st_al',M@T(s*272,0,8))
def install(coll,M,name='Egg_incubator'):
    p=Part(name,coll); imats(); n=need()
    Z0,ZG,HG=560.,620.,780.                        # 基台天端 / 庫の下端 / 庫の高さ
    # ── 基台 (送風機・加熱器・加湿の水槽・制御を収める)
    p.add(box(800,800,Z0-60,6),'st_w',M@T(0,0,(Z0-60)/2+50))
    p.add(box(770,770,24,3),'st_d',M@T(0,0,36))                       # 幅木
    for x,y in((-330,-330),(330,-330),(-330,330),(330,330)): foot(p,M@T(x,y,0),50)
    p.add(box(820,820,30,5),'st_ss',M@T(0,0,Z0-45))                   # 天板 (SUS)
    panel(p,M@T(0,-400,340),620,300,'st_g'); screws(p,M@T(0,-401,340),600,280)
    p.add(box(300,6,120,2),'st_blk',M@T(-180,-404,420))               # 吸気ガラリ
    for i in range(7): p.add(box(280,10,6,1),'st_d',M@T(-180,-407,380+i*13))
    hmi(p,M@T(190,-404,420),230,150); estop(p,M@T(330,-404,300))
    V.port(p,M@T(0,-404,170),1,1,7)                                   # 共通のバイアル供給口
    # ── 庫 (ホウケイ酸ガラスの筒。上下は SUS の鏡板)
    p.add(ring(300,340,ZG-45,ZG+10,64,2),'st_ss',M)                   # 下の鏡板
    p.add(ring(310,318,ZG,ZG+HG,64,0),'eg_glass',M)                   # 内側のガラス
    p.add(ring(332,340,ZG,ZG+HG,64,0),'eg_glass',M)                   # 外側のガラス (間が断熱層)
    p.add(ring(300,348,ZG+HG-10,ZG+HG+56,64,2),'st_ss',M)             # 上の鏡板
    p.add(rev([(0,0),(300,0),(300,34),(250,58),(0,58)],64,2),'st_w',M@T(0,0,ZG+HG+56))
    for s in(-1,1): handle(p,M@T(s*210,0,ZG+HG+120)@R(90),240,'st_ss')
    for i in range(8):                                                # 上下をつなぐ締付けボルト
        Q=M@R(45*i)@T(0,322,0)
        p.add(cyl(7,ZG-30,ZG+HG+40,10,.6),'steel_b',Q); p.add(bolt(10),'bolt',Q@T(0,0,ZG+HG+44)@U)
    # ── 気流 (背面のダクトで下から上へ回す)
    for s in(-1,1):
        p.add(cyl(60,Z0-40,ZG+HG+30,20,2),'st_gal',M@T(s*300,330,0))
        p.add(rev([(0,0),(60,0),(60,40),(0,40)],20,1),'st_gal',M@T(s*300,330,ZG+HG+30))
        p.add(box(120,16,16,2),'st_gal',M@T(s*300,316,ZG+HG+46))
    p.add(box(700,90,40,4),'st_gal',M@T(0,330,ZG+HG+70))
    # ── 内部: 加湿の水槽、クレードル、検卵灯
    p.add(ring(0,200,ZG+14,ZG+74,48,2),'st_ss',M)
    p.add(cyl(192,ZG+20,ZG+58,48,0),'eg_water',M)
    p.add(cyl(16,ZG+58,ZG+150,12,1),'st_ss',M@T(150,-90,0))           # 湿度センサの柱
    p.add(box(30,30,60,4),'st_blk',M@T(150,-90,ZG+180))
    _yoke(p,M@T(0,0,ZG+70))
    _cradle(p,M@T(0,0,ZG+70+140+20)@R(-15,'X'))                       # 15 度傾けて受ける
    for i in range(6): p.add(ring(26,34,0,6,20,1),'eg_lamp',M@R(60*i)@T(0,250,ZG+40))
    p.add(ring(236,258,ZG+HG-34,ZG+HG-22,64,1),'eg_lamp',M)           # 上の検卵灯 (環状)
    # ── 転卵の駆動 (基板の下: サーボ + ウォーム減速機 + かさ歯で縦軸へ)
    p.add(box(150,120,110,4),'ge_dk',M@T(270,120,Z0-120)); p.add(cyl(44,0,90,20,2),'st_al',M@T(270,120,Z0-60)@R(90,'Y'))
    p.add(cyl(18,Z0-60,ZG+70,14,1),'steel_b',M@T(272,0,0))
    # ── 表示
    lbl(p,'EGG INCUBATOR',30,M@T(0,-404,500)); lbl(p,'EI-1',20,M@T(0,-404,470))
    lbl(p,'37.5 C   32-55 %RH',14,M@T(-180,-404,250))
    lbl(p,'TURN +/-45 DEG / 60 MIN',14,M@T(-180,-404,228))
    lbl(p,'MASS LOSS 0.6 %/DAY',14,M@T(-180,-404,206))
    lbl(p,'DAY 041 / 112',14,M@T(-180,-404,184))
    p.add(box(220,2,120,0),'st_blk',M@T(330,-403,470)); lbl(p,'EI-1',12,M@T(330,-404,420))
    logo(p,150,'logo_p',lambda u,v,h:M@Vector((u,-404-h,560+v)),0,1)
    p.done()
    return p
def egg(coll,at,tilt=-15.,name='Egg_animus'):
    """利用者提供の卵 (環境変数 EGG に .blend)。素材の長軸は Y なので立ててから、
       クレードルと同じ角度に傾け、重心が at (m) に来るように置く"""
    path=os.environ.get('EGG')
    if not path or not os.path.exists(path): return None
    with bpy.data.libraries.load(path,link=False) as (a,b):
        b.objects=[o for o in a.objects if 'egg' in o.lower()]
    if not b.objects: return None
    o=b.objects[0]; coll.objects.link(o); o.name=name
    o.matrix_basis=Matrix.Rotation(math.radians(tilt),4,'X')@Matrix.Rotation(math.radians(90),4,'X')@o.matrix_basis
    bpy.context.view_layer.update()                      # 更新してから重心を測る (素材側は 0.01 倍で作られている)
    c=sum((o.matrix_world@Vector(q) for q in o.bound_box),Vector())/8
    o.matrix_basis=Matrix.Translation(Vector(at)-c)@o.matrix_basis
    return o

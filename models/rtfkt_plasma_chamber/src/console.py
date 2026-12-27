"""操作盤 OC-1 (SPC-1000 本体の手動操作卓)。参考画像の操縦桿一式を、実際に要る操作だけに置き換えたもの。
  左 : レバー2本  L1 引取り速度 0-30 m/h / L2 NH3:C2H2 比 0-6
  中 : 工程キー4 (PURGE / GROW / DRAW / VENT) と 弁・電源キー20。工程キーは順送りの連動で、順番どおりにしか入らない
  右 : 操縦桿 = チャンバ内マニピュレータ L0/L4 (X/Y/ひねり)、引金=把持、ハット=のぞき窓カメラ
  手前: イネーブルバー。握っている間だけ操縦桿が効く (離すと即停止)
  計器: 室内圧 (0.1-10 mbar の対数目盛)、鍵スイッチ=インターロック解錠、非常停止
正面 = -Y、単位 mm"""
import math
from hydra import *
from stations import U,lbl,hmi,estop,screws
from gear import gmats,pl,oct_,cs,knurl,slot,grip
F_='ge_shell'
LOGIC=[('L1','引取り速度','0-30 m/h','巻取機の線速度。張力腕の角度で自動補正'),
       ('L2','NH3:C2H2','0-6','非晶質炭素の削り量。4が標準 (Hofmann 2003)'),
       ('K1-K4','工程','PURGE/GROW/DRAW/VENT','前の工程が終わるまで次は押せない'),
       ('K5-K24','弁と電源','開閉','C2H2 H2 NH3 Ar / ICP ECR1-4 / 粗引き 主排気 / フード ブース 灌流'),
       ('J','操縦桿','X Y ひねり','L0/L4 マニピュレータ。イネーブルバー併用'),
       ('G','室内圧','0.1-10 mbar','対数目盛。GROW中は 1.5 mbar')]
def key(p,M,w=38,h=38,t=14,m='ge_dk',lit=0):
    p.add(box(w,h,t,3),m,M); p.add(box(w-9,h-9,2,1),'ge_pur' if lit else 'ge_mid',M@T(0,0,t/2))
def lever(p,M,a=0,L=108,m='ge_mid'):
    """送りレバー: 扇形の溝を通る"""
    Q=M@R(-a,'X'); p.add(cyl(19,-11,11,24,2),'ge_dk',M@R(90,'Y')); p.add(box(34,30,L,8),m,Q@T(0,0,L/2)); p.add(box(10,32,L-20,3),'ge_dk',Q@T(0,0,L/2))
    p.add(box(62,54,42,14),'ge_dk',Q@T(0,0,L+14)); p.add(box(42,10,22,6),'ge_pur',Q@T(0,-27,L+14)); knurl(p,Q@T(0,0,L+34),22,14,12,'ge_rub')
def console(coll,M):
    p=Part('Ge_console',coll); W,D=980,430
    # 台: 中央が低く、左右の操作部が持ち上がる
    p.add(box(W,D,42,10),F_,M@T(0,0,21)); p.add(box(W-40,D-40,16,6),'ge_dk',M@T(0,0,6))
    for x in(-1,1): p.add(box(170,D-30,34,10),'ge_mid',M@T(x*(W/2-95),6,58))
    p.add(box(W-60,70,30,10),'ge_rub',M@T(0,-D/2+28,54))                               # 手前の腕置き
    [p.add(box(26,6,10,2),'ge_pur',M@T(x,-D/2-4,54)) for x in(-W/2+120,W/2-120)]
    # --- 左: レバー2本と扇形の溝 ---
    Q=M@T(-W/2+150,30,74)
    p.add(box(230,250,46,12),'ge_mid',Q@T(0,0,0)); [p.add(bolt(6),'bolt',Q@T(x,y,24)) for x in(-98,98) for y in(-105,105)]
    for i,(x,a) in enumerate(((-52,26),(52,12))):
        p.add(box(26,210,8,2),'st_blk',Q@T(x,10,24)); lever(p,Q@T(x,10,30),a)
    lbl(p,'DRAW  m/h',11,Q@T(-52,-116,30)); lbl(p,'NH3 : C2H2',11,Q@T(52,-116,30))
    for i in range(7): p.add(box(5,2,8,0),'logo_w',Q@T(-72,-80+i*30,26)); p.add(box(5,2,8,0),'logo_w',Q@T(72,-80+i*30,26))
    # --- 中央: 工程キー4 + 弁キー20 ---
    Q=M@T(-10,24,64)@R(-12,'X')
    p.add(box(430,250,40,10),'ge_dk',Q); p.add(box(410,230,6,3),'ge_mid',Q@T(0,0,20))
    for i in range(4):                                                                 # 工程キー (大)
        x=-150+i*100; key(p,Q@T(x,78,24),86,52,20,'ge_mid',lit=(i==1)); lbl(p,('PURGE','GROW','DRAW','VENT')[i],12,Q@T(x,44,26))
    for j in range(4):
        for i in range(5): key(p,Q@T(-166+i*83,-14-j*52,22),66,38,16,'ge_dk',lit=((i+j)%7==0))
    lbl(p,'C2H2   H2    NH3    AR    ICP',9,Q@T(-10,-42,26)); lbl(p,'ECR 1  2  3  4      ROUGH',9,Q@T(-10,-94,26))
    lbl(p,'MAIN  HOOD  BOOTH  PERF  LAMP',9,Q@T(-10,-146,26)); lbl(p,'INTERLOCK  OVERRIDE  LOG  REC  CLR',9,Q@T(-10,-198,26))
    # --- 右: 操縦桿 ---
    Q=M@T(W/2-150,20,74); p.add(box(230,250,46,12),'ge_mid',Q); [p.add(bolt(6),'bolt',Q@T(x,y,24)) for x in(-98,98) for y in(-105,105)]
    p.add(rev([(0,0),(76,0),(70,26),(44,40),(40,54)],40,4),'ge_dk',Q@T(0,10,24)); p.add(rev([(0,0),(46,0),(42,16),(0,16)],32,2),'ge_rub',Q@T(0,10,66))
    J=Q@T(0,10,78)@R(-9,'X'); grip(p,J,150,22,'ge_rub'); p.add(box(56,46,46,12),'ge_dk',J@T(0,0,168))
    p.add(box(26,10,26,5),'ge_pur',J@T(0,-26,168)); p.add(cyl(9,0,10,16,1),'ge_mid',J@T(-18,-20,186)@R(-90,'X'))   # ハット・押釦
    p.add(rev([(0,0),(13,0),(13,30),(8,36),(0,36)],20,1),'ge_mid',J@T(0,-30,96)@R(-70,'X'))                        # 引金
    lbl(p,'MANIPULATOR  L0 / L4',10,Q@T(0,-116,30))
    # --- 計器・鍵・非常停止・銘板 ---
    G=M@T(-W/2+150,142,128)@R(65,'X'); p.add(cyl(62,-30,8,48,4),'ge_mid',G); p.add(cyl(54,8,10,48,0),'logo_w',G); p.add(ring(54,62,8,14,48,1.5),'ge_dk',G)
    for i in range(9): a=math.radians(215-i*25); p.add(box(3.4,13,1,0),'pr_ink',G@T(40*math.cos(a),40*math.sin(a),10.6)@R(math.degrees(a)-90))
    p.add(box(2.6,44,1,0),'ge_pur',G@T(0,18,10.9)@R(26)); p.add(cyl(7,10,14,16,1),'ge_mid',G); text(p,'mbar',8,'pr_ink',G@T(0,-28,10.7))
    K=M@T(W/2-96,-150,80); p.add(cyl(22,0,15,28,2),'ge_mid',K); p.add(box(4,24,5,1),'st_blk',K@T(0,0,15)); lbl(p,'INTERLOCK',8,K@T(0,-32,10))
    estop(p,M@T(W/2-66,-152,78))
    p.add(box(260,16,54,6),'ge_mid',M@T(-250,-D/2+2,84)); lbl(p,'OC-1',26,M@T(-310,-D/2-7,84)); lbl(p,'SPC-1000 CONSOLE',9,M@T(-310,-D/2-7,66))
    logo(p,76,'logo_p',lambda u,v,h:M@Vector((u-190,-D/2-8-h,84+v)),0,1)
    import vial; vial.port(p,M@T(-W/2+10,-60,26)@R(90),1,0,9,56,1)      # 共通のカートリッジ供給口 (卓上機器は机の母線から取るので空)
    p.add(sweep(smooth([M@Vector(q) for q in((0,D/2-20,30),(0,D/2+60,20),(120,D/2+150,16))],8),13,10),'cable')
    p.done()
def install(cP,X0,X1,Y0,Y1,H0):
    gmats(); console(cP,T(4560,-1960,752)@R(-112))      # 制御卓の上、椅子の正面
if __name__=='__main__':
    import json,os; json.dump([dict(zip(('記号','名前','範囲','論理'),q)) for q in LOGIC],open(os.path.dirname(os.path.abspath(__file__))+'/console.json','w'),ensure_ascii=False,indent=1); [print(*q) for q in LOGIC]

"""計算機ラックの電源: 壁の分配盤 CP-4 と、ラックから引き出すカートリッジ・バー CB-6。
この研究所の動力はすべてバイアル (vial.py)。CP-4 は VC-1 カートリッジ4本を 48V 直流に変換し、CB-6 はラックの装填弾倉として同じ口を6つ持つ。
参考画像の「充電パネル/充電コンダクタ」を RTFKT Industry の備品として作り直したもの。色は本体の灰と RTFKT 紫のみ。
逆算: 守る負荷 1.6kW(灌流3系統・検知・排気制御) + 計算機 1.2kW = 2.8kW。インバータ効率0.9で 30分 → 1.56kWh。
      バー1本 = 48V セル6個 ×130Wh = 780Wh。2本で 1.56kWh。充電盤は 2kW で、空のバーを 0.4h で戻す。
正面 = -Y、単位 mm"""
import math
from hydra import *
from stations import U,lbl,hmi,estop,screws,extr
from gear import gmats,pl,oct_,cs,knurl,slot,grip,sweep_flat
def need():
    load=2.8; t=.5; eff=.9; e=load*t/eff; n=6; ec=130/1000.
    return {'守る負荷_kW':load,'保持時間_h':t,'インバータ効率':eff,'必要な蓄電_kWh':e,
            'セル電圧_V':48,'セル容量_Wh':130,'バー1本のセル数':n,'バー1本_kWh':n*ec,'バーの本数':math.ceil(e/(n*ec)),
            '充電盤の出力_kW':2.0,'空のバーを満たす時間_h':n*ec/2.0,'バー1本の質量_kg':n*1.6+4.2,
            '放電電流_A(48V, 2.8kW, 2本並列)':2800/48/2}
def cellmod(p,M,lit=1.):
    """蓄電セル1個 (長手=X、窓=-Y)。下面に金接点"""
    p.add(box(176,56,40,14),'ge_dk',M); p.add(box(150,58,24,9),'ge_mid',M)
    p.add(box(104,46,16,5),'ge_glow' if lit else 'ge_mid',M@T(0,-7,0)); p.add(box(112,3,22,7),'st_blk',M@T(0,-29,0))
    if lit: p.add(box(96,1.6,11,4),'ge_pur',M@T(0,-30.6,0))
    [p.add(box(10,30,4,1.2),'ge_pad',M@T(x,0,-21)) for x in(-54,54)]
    [p.add(bolt(4),'bolt',M@T(x,-28,z)@R(-90,'X')) for x in(-80,80) for z in(-13,13)]
BL=6*62+150
def bar(p,M,n=6,lit=(1,1,1,1,1,0)):
    """蓄電バー CB-6: 枠の中にセルを立てて並べる。片端は握り、片端はラックの口金"""
    L=n*62+150
    for z in(-172,172): p.add(box(L,120,46,10),F_,M@T(0,0,z)); p.add(box(L-40,96,14,4),'ge_mid',M@T(0,0,z-16*(1 if z>0 else -1)))
    for s in(-1,1): p.add(box(34,110,310,8),F_,M@T(s*(L/2-20),0,0))
    import vial
    for i in range(n): vial.cartridge(p,M@T(-L/2+104+i*62,0,-150),lit[i%len(lit)],i+1)
    for i in range(n+1): p.add(box(10,104,20,3),'ge_mid',M@T(-L/2+73+i*62,0,150)); p.add(box(10,104,20,3),'ge_mid',M@T(-L/2+73+i*62,0,-150))
    for x in(-L/4,L/4): [p.add(box(26,4,26,6),'ge_pur',M@T(x,s*61,196)) for s in(-1,1)]              # 向きの印
    Q=M@T(-L/2-50,0,0); p.add(box(100,170,420,18),'ge_mid',Q); p.add(box(26,150,360,10),'ge_lil',Q@T(-56,0,0))      # 端金
    [p.add(bolt(6),'bolt',Q@T(-44,y,z)@R(90,'Y')) for y in(-62,62) for z in(-176,176)]
    grip(p,Q@T(-14,0,-80)@R(-90,'X')@R(0),160,15)
    Q=M@T(L/2+46,0,0); p.add(box(70,140,340,12),'ge_mid',Q); [p.add(cyl(13,0,26,20,1),'ge_pad',Q@T(35,y,z)@R(90,'Y')) for y,z in((-44,0),(44,0),(0,-70),(0,70))]
    lbl(p,'CB-6',38,M@T(-L/2+120,-62,206),'logo_w'); lbl(p,'VC-1 x 6  ->  48 V DC',14,M@T(-L/2+120,-62,182))
    logo(p,84,'logo_p',lambda u,v,h:M@Vector((u+L/2-140,-63-h,202+v)),0,1)
def dock(p,M,out=380,n=6,lit=(1,1,1,1,1,0)):
    """ラック前面の差込口 (-X へ引き出す)"""
    L=n*62+150; p.add(box(90,430,560,10),'ge_mid',M); p.add(box(44,370,330,8),'st_blk',M@T(-50,0,0))
    [p.add(bolt(7),'bolt',M@T(-46,y,z)@R(90,'Y')) for y in(-192,192) for z in(-186,186)]
    for z in(-210,210): p.add(beam((-46,-152,z),(-46-out-L*.55,-152,z),24,18,2),'st_ss',M); p.add(beam((-46,152,z),(-46-out-L*.55,152,z),24,18,2),'st_ss',M)
    bar(p,M@T(-out-L/2-50,0,0),n,lit)
    p.add(box(170,130,56,6),'ge_dk',M@T(-42,0,318)); p.add(box(120,4,36,2),'st_blk',M@T(-66,0,318))
    text(p,'CB-6 BAY',17,'logo_w',M@T(-47,70,384)@R(-90,'Y')@R(90,'X'))
def panel(p,M,open_=1.0,lit=(1,1,0,1)):
    """壁の充電盤 CP-4: 空のセルを4個まで差して充電する。扉は左右開き。M=壁面、正面=-Y"""
    W,H,D=520,900,300
    p.add(box(W,56,H,10),'ge_mid',M@T(0,-28,0)); [p.add(bolt(9),'bolt',M@T(x,-58,z)@R(-90,'X')) for x in(-W/2+40,W/2-40) for z in(-H/2+40,H/2-40)]
    for x in(-1,1): p.add(box(64,200,H-70,14),F_,M@T(x*(W/2-37),-156,0))                       # 本体は枠: 側板
    for z in(-1,1): p.add(box(W-70,200,64,14),F_,M@T(0,-156,z*(H/2-37)))                       # 天板・底板
    p.add(box(W-160,26,H-170,6),F_,M@T(0,-66,0))
    for x in(-1,1):
        for z in(-1,1): Q=M@T(x*(W/2-48),-150,z*(H/2-48)); p.add(box(96,210,96,14),'ge_mid',Q); [p.add(bolt(6),'bolt',Q@T(a,-106,b)@R(-90,'X')) for a in(-30,30) for b in(-30,30)]
    p.add(box(W-130,24,H-170,8),'st_blk',M@T(0,-70,0))                            # 奥の受け板
    import vial
    for i in range(4):
        z=H/2-160-i*190; p.add(box(190,26,120,6),'ge_mid',M@T(0,-78,z)); vial.port(p,M@T(0,-66,z)@R(90,'Y')@R(90,'Z'),lit[i%len(lit)],1,i+1,230,0)
    for s in(-1,1):                                                               # 扉 (外側の縦辺が蝶番)
        Q=M@T(s*(W/2-24),-250,0)@R(s*78*open_,'Z'); p.add(box(W/2-26,26,H-150,8),'ge_mid',Q@T(-s*(W/4-13),0,0)); p.add(box(W/2-76,8,H-230,4),'ge_dk',Q@T(-s*(W/4-13),-16,0))
        p.add(box(24,44,130,8),'ge_lil',Q@T(-s*(W/2-44),-8,0)); [p.add(bolt(5),'bolt',Q@T(-s*(W/4-13)+x,-20,z)@R(-90,'X')) for x in(-78,78) for z in(-H/2+110,H/2-110)]
        [p.add(box(28,5,28,6),'ge_pur',Q@T(-s*(W/4-13),-21,z)) for z in(-H/2+170,H/2-170)]
        for k in range(3): p.add(box(W/2-120,4,8,1),'ge_dk',Q@T(-s*(W/4-13),-18,-H/2+260+k*26))
    J=M@T(0,-262,H/2-66); p.add(box(300,26,120,6),'ge_dk',J); p.add(box(250,5,86,2),'st_blk',J@T(0,-14,0)); p.add(box(230,2,8,0),'ge_pur',J@T(0,-17,28))
    [p.add(box(200*(.35+.5*((i*7)%5)/5),2,6,0),'ge_pur',J@T(0,-17,8-i*16)) for i in range(3)]
    lbl(p,'CP-4',30,M@T(-120,-258,H/2-40)); logo(p,74,'logo_p',lambda u,v,h:M@Vector((u+110,-259-h,H/2-34+v)),0,1)
    lbl(p,'CHARGE PANEL  2 kW  /  CELL 48 V 130 Wh',13,M@T(0,-258,-H/2-6))
    # 送電ケーブル: 平たい帯でまとめ、金具で壁に留める
    P=[M@Vector((0,-110,H/2+10)),M@Vector((0,-120,H/2+180)),M@Vector((0,-90,H/2+520)),M@Vector((0,-70,H/2+900))]
    p.add(sweep_flat(smooth(P,8),M.to_3x3()@Vector((1,0,0)),130,28),'ge_rub')
    for z in(H/2+140,H/2+450,H/2+770): p.add(box(160,46,26,5),'ge_mid',M@T(0,-96,z)); [p.add(bolt(5),'bolt',M@T(x,-122,z)@R(-90,'X')) for x in(-66,66)]
    p.add(box(94,6,34,2),'ge_pur',M@T(0,-122,H/2+140)); lbl(p,'48 V',9,M@T(0,-126,H/2+140),'logo_w')
F_='ge_shell'
def install(cP,X0,X1,Y0,Y1,H0):
    gmats(); p=Part('Ge_charge',cP)
    panel(p,T(X0+30,4280,1500)@R(-90),1.0)                 # 西の壁、計算機ラックの列の端
    for i,y in enumerate((2560,3190)): dock(p,T(X0+880,y,1300)@R(180),380,6,(1,1,1,1,1,0) if i==0 else (1,1,1,0,0,0))
    p.done()
if __name__=='__main__':
    import json,os; o={k:(v if isinstance(v,str) else round(v,3)) for k,v in need().items()}
    json.dump(o,open(os.path.dirname(os.path.abspath(__file__))+'/charge.json','w'),ensure_ascii=False,indent=1); [print(k,v) for k,v in o.items()]

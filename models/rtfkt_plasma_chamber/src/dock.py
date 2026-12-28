"""無人機の充電架 AD-3。
  この研究所の動力はすべてバイアル (vial.py) なので、無人機も例外ではない。
  三体 (AUTOMATON 01-03) は作業の合間にここへ戻り、背の受け口から VC-1 を 1 本受ける。
  一体の消費を 180 W (歩行 70 W + 装具 110 W) と見て、VC-1 一本 3 kW・20 分の充電で
  約 5.5 時間ぶん。連続運転の施設なので三体を時間差で戻す運用とし、架は三台。
  置き場所は西壁の北側、配電盤 CP-4 (charge.py) の列の延長線上。通路を塞がない。
"""
import math
from mathutils import Vector
from kit import T,R,Part,box,cyl,ring,torus,text,bolts,MATS
from process import NORTH

PITCH=660; AT=(-840,2950); Z=2150          # 北の通路に独立して立てる (壁際は配電盤 CP-4 と計算機架で埋まっている)

def install(coll,X0=None,X1=None,Y0=None,Y1=None,H0=None):
    """三台並びの架。背を北に、口は南を向く"""
    import vial
    B=T(*AT,0); p=Part('Dock_automaton',coll)
    p.add(box(PITCH*3+120,90,Z,6),'h_steel',B@T(0,45,Z/2))                             # 背板
    p.add(box(PITCH*3+160,130,60,4),'h_mid',B@T(0,55,Z))                               # 冠
    p.add(box(PITCH*3+120,760,24,2),'h_galv',B@T(0,-370,12))                           # 床板
    [p.add(cyl(34,0,Z,20,3),'h_galv',B@T(x,-20,0)) for x in(-PITCH*1.5-40,PITCH*1.5+40)]
    for i in range(3):
        x=(i-1)*PITCH; M=B@T(x,0,0)
        p.add(box(24,700,Z-120,2),'h_mid',M@T(PITCH/2,-340,(Z-120)/2))                 # 仕切り
        p.add(box(560,260,40,3),'h_mid',M@T(0,-150,40))                                # 踏み台
        [p.add(cyl(14,40,120,12),'steel_b',M@T(dx,-150+dy,0)) for dx in(-230,230) for dy in(-90,90)]
        vial.port(p,M@T(0,-40,1180),1 if i<2 else .0,1 if i<2 else 0,1,200,1)          # 共通の供給口。01/02 は装填済み
        p.add(cyl(26,0,520,16,2),'h_galv',M@T(0,-60,1820)@R(90,'X'))                   # 吊り腕
        p.add(box(180,130,90,4),'h_steel',M@T(0,-580,1820)); p.add(cyl(12,0,300,10,1),'cable',M@T(0,-580,1820)@R(180,'X'))
        p.add(ring(34,46,0,10,20,2),'logo_w' if i<2 else 'black',M@T(0,-44,1560)@R(-90,'X'))   # 在席灯
        p.add(box(300,6,74,1),'sign',M@T(0,-4,1960))
        text(p,f'AUTOMATON {i+1:02d}',40,'mk_k',M@T(0,-8,1960)@NORTH)
        text(p,'VC-1   20 MIN   5.5 H',18,'mk_k',M@T(0,-8,1890)@NORTH)
        p.add(ring(250,262,0,1.2,80,0),'h_tape',M@T(0,-450,1))                         # 床の立ち位置
    p.done()

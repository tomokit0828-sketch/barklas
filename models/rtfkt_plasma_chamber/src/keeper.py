"""主の一角。
  PERPETUUS は無人機三体が回している施設だが、決めているのは主ひとり。
  その痕跡をここに集める: 書きかけの帳面、冷めた珈琲、使用済みのバイアル、
  布に広げた部品、壁一面の貼り紙と写真。ここだけは整然としていない。
  場所は操作卓 (lab.py の Lab_control_desk) の背面。卓と同じ座標系に置く。
"""
import random
from mathutils import Vector
from kit import T,R,Part,box,cyl,rev,ring,torus,text,mat,MATS
from process import NORTH

DESK=(4950,-1500)
def _mats():
    for k,c,ro in (('kp_paper','#d9d6cd',.86),('kp_note','#c8c4b6',.88),('kp_brew','#241a12',.22),
                   ('kp_cloth','#4a4c50',.95),('kp_card','#1b1c1e',.62),('kp_tool','#b3372a',.55)):
        if k not in MATS: mat(k,c,0,ro,'none')

def install(coll,X0=None,X1=None,Y0=None,Y1=None,H0=None):
    _mats(); import vial
    M=T(*DESK,0)@R(-112); r=random.Random(11); p=Part('Keeper_corner',coll)
    # 掲示板。主の走り書きと、ドラゴンの記録写真
    p.add(box(1560,18,900,2),'h_mid',M@T(0,430,1270)); p.add(box(1600,10,30,1),'h_galv',M@T(0,426,1726))
    for i in range(17):
        w,h=r.choice(((210,297),(210,297),(148,210),(297,210)))
        x=-620+(i%5)*300+r.uniform(-26,26); z=900+(i//5)*240+r.uniform(-26,26)
        p.add(box(w,1.1,h,0),'kp_paper' if i%4 else 'kp_note',M@T(x,420,z)@R(r.uniform(-6,6),'Y'))
        for q in range(r.randint(3,7)):                                   # 走り書きの線
            p.add(box(r.uniform(.35,.80)*w,.4,2.6,0),'mk_k',M@T(x+r.uniform(-20,20),418,z+h/2-40-q*22)@R(r.uniform(-3,3),'Y'))
        p.add(cyl(5,0,5,10),'mk_r' if i%3 else 'logo_w',M@T(x+r.uniform(-50,50),414,z+h/2-12)@R(-90,'X'))
    for i in range(4):                                                     # 記録写真 (白縁)
        x=-660+i*330; p.add(box(176,1.4,128,0),'kp_card',M@T(x,419,1632)@R(r.uniform(-4,4),'Y'))
        p.add(box(186,1.0,138,0),'sign',M@T(x,420,1632)@R(r.uniform(-4,4),'Y'))
        p.add(cyl(5,0,5,10),'logo_w',M@T(x,414,1688)@R(-90,'X'))
    p.add(box(190,8,44,1),'sign',M@T(-660,418,852)); text(p,'KEEPER   MELLOW',22,'mk_k',M@T(-660,412,852)@NORTH)
    # 卓上。空いているのは左端だけ (天板 z=747)
    D=M@T(-880,0,750)
    p.add(rev([(0,0),(42,0),(42,4),(37,4),(37,98),(43,100),(43,0)],28),'sign',D@T(0,170,0))      # 冷めた珈琲
    p.add(torus(30,5,0,22,8),'sign',D@T(43,170,62)@R(90,'X')); p.add(cyl(36,6,74,24),'kp_brew',D)
    p.add(box(170,240,8,1),'kp_note',D@T(10,-90,4)@R(-13)); p.add(box(166,234,3,0),'kp_paper',D@T(12,-88,9)@R(-13))
    for q in range(8): p.add(box(r.uniform(50,120),2.2,.5,0),'mk_k',D@T(8+r.uniform(-16,16),-4-q*24,11)@R(-13))
    p.add(cyl(5.5,0,140,12,1),'h_mid',D@T(26,-196,7)@R(90,'X')@R(24,'Y')); p.add(cyl(5.8,-6,8,12,0),'logo_w',D@T(26,-196,7)@R(90,'X')@R(24,'Y'))
    # 床。卓のまわりの空いている所に置く (世界座標で指定)
    A=T(4300,-150,0)@R(-22)                                                # 卓の北の隅: 布に広げた部品と使い切った VC-1
    p.add(box(430,300,1.6,0),'kp_cloth',A)
    for q in range(7): p.add(cyl(r.uniform(6,17),0,r.uniform(8,26),16,1),'steel_b' if q%2 else 'ge_mid',A@T(-150+r.uniform(0,300),-90+r.uniform(0,170),1))
    for q in range(11): p.add(box(297,210,7,0),'kp_paper',A@T(-20,320,4+q*7)@R(r.uniform(-5,5)))   # 積んだ資料
    B=T(5200,-3000,0)@R(14)                                                # 卓の南の隅: 工具箱と束ねたケーブル
    p.add(box(480,250,180,4),'kp_tool',B@T(0,0,90)); p.add(box(488,258,26,3),'kp_tool',B@T(0,0,192))
    p.add(cyl(7,0,170,10,1),'steel_b',B@T(0,0,205)@R(90,'X')); [p.add(cyl(9,-86,86,10,1),'h_mid',B@T(x,0,205)@R(90,'Y')) for x in(-80,80)]
    for q in range(6): p.add(torus(150+q*4,13,0,36,8),'cable',B@T(560,-120,16+q*26))
    for q in range(3): vial.cartridge(p,B@T(-300,300-q*86,26)@R(90,'X')@R(90,'Z')@R(r.uniform(-4,4),'X'),0,q+1)   # 使い切った VC-1
    p.done()

"""実物に必ずあって、今まで無かったもの。

  壁の配線 — コンセント・スイッチ・ジャンクションボックス・電線管。高さは実務の値:
      コンセント 400 mm (床上)、スイッチ 1,200 mm、非常停止 1,350 mm、
      分岐箱 2,200 mm (JIS C 0303 の構内電気設備、内線規程の施工高さ)。
  配管の識別 — JIS Z 9102『配管系の識別表示』: 水=青、蒸気=暗赤、空気=白、ガス=うすい黄、
      酸アルカリ=灰紫、油=茶。帯の幅は管径で決まり、流れの向きを矢印で示す。
  垂れ下がり — 天井のラックから機器へ落ちるケーブルは張らない。必ず弛ませて結束する。
      弛みは懸垂線になる。張ったまま配線する現場は無い。

正面 = -Y、単位 mm"""
import math
from hydra import *
from stations import U,lbl,panel,screws,extr
MED={'W':('#2f5fa8','WATER'),'A':('#d8d9da','AIR'),'G':('#cfc389','N2'),'S':('#7a3230','STEAM'),
     'V':('#6f6b86','VACUUM'),'D':('#6a584a','DRAIN')}
def dmats():
    if 'dt_plate' in MATS: return
    mat('dt_plate','#dcdcd8',0,.42,'plastic'); mat('dt_slot','#1a1b1e',0,.5,'plastic')
    mat('dt_cond','#9a9ca0',.5,.42,'steel'); mat('dt_tie','#2a2b2e',0,.6,'rubber')
    for k,(c,_) in MED.items(): mat('dt_'+k,c,0,.44,'none')
def socket(p,M,n=2):
    """二口コンセント。接地極つき"""
    p.add(box(118,16,118 if n==2 else 70,3),'dt_plate',M@T(0,-8,0))
    for i in range(n):
        z=(i-(n-1)/2)*52; p.add(box(78,4,40,2),'dt_plate',M@T(0,-18,z))
        for x in(-13,13): p.add(box(5,3,20,0),'dt_slot',M@T(x,-21,z+3))
        p.add(cyl(5,-21,-19,10,0),'dt_slot',M@T(0,0,z-13)@R(90,'X'))
def switch(p,M,n=1):
    p.add(box(90,14,118,3),'dt_plate',M@T(0,-7,0))
    for i in range(n): p.add(box(26,8,46,2),'dt_plate',M@T((i-(n-1)/2)*34,-16,0)@R(4))
def jbox(p,M,w=180,h=180):
    p.add(box(w,70,h,4),'dt_plate',M@T(0,-35,0)); p.add(box(w-22,6,h-22,2),'dt_cond',M@T(0,-70,0))
    [p.add(bolt(5),'bolt',M@T(x,-73,z)@R(90,'X')) for x in(-w/2+16,w/2-16) for z in(-h/2+16,h/2-16)]
def conduit(p,A,B,r=13,clip=900):
    """電線管。1 m 弱ごとにサドルで壁に留め、継手を入れる"""
    A,B=Vector(A),Vector(B); L=(B-A).length; d=(B-A)/L if L else Vector((0,0,1))
    p.add(sweep([A,B],r,12),'dt_cond')
    for i in range(1,max(1,int(L/clip))):
        c=A+d*(L*i/max(1,int(L/clip))); n=Vector((0,1,0)) if abs(d.z)>.5 else Vector((0,0,1))
        p.add(cyl(r+5,-16,16,12,1),'dt_cond',T(*c)@(R(90,'Y') if abs(d.z)>.5 else R(90,'X')))
        p.add(box(r*2+26,12,30,2),'dt_cond',T(*(c+Vector((0,-6,0)))))
    p.add(cyl(r+4,-26,26,12,1),'dt_cond',T(*(A+d*40))@(R(90,'Y') if abs(d.z)>.5 else R(90,'X')))
def estop_post(p,M):
    """壁掛けの非常停止 (1,350 mm)"""
    p.add(box(150,80,190,5),'st_g',M@T(0,-40,0)); p.add(rev([(0,0),(34,0),(34,16),(44,22),(44,32),(32,40),(0,40)],32,2),'p_red',M@T(0,-82,20)@U)
    lbl(p,'EMERGENCY STOP',11,M@T(0,-82,-62))
def band(p,M,r,med='W',w=140,arrow=1):
    """JIS Z 9102 の識別表示。色の帯と流れの矢印、物質名"""
    c,nm=MED[med]; p.add(cyl(r+2,-w/2,w/2,32,0),'dt_'+med,M@R(90,'X'))
    if arrow:
        for k in(-1,1):
            p.add(box(r*1.1,r*1.1,6,0),'logo_w',M@T(0,w/2*k*1.35,r+3)@R(45,'Z'))
    lbl(p,nm,20,M@T(0,0,r+9)@R(-90,'X')@R(180,'Z'))
def drop(p,A,B,sag=.22,r=11,m='cable',ties=2):
    """天井から機器へ落ちるケーブル。懸垂線で弛ませ、途中を結束する"""
    A,B=Vector(A),Vector(B); P=[]
    for i in range(13):
        t=i/12; q=A.lerp(B,t); q.z-=math.sin(math.pi*t)*(B-A).length*sag; P.append(q)
    S=smooth(P,6); p.add(sweep(S,r,10),m)
    for k in range(ties):
        q=S[int(len(S)*(.3+.4*k/max(1,ties-1)))] if ties>1 else S[len(S)//2]
        p.add(torus(r+4,3.5,0,16,8),'dt_tie',T(*q))
def coil(p,M,r=120,n=3,rr=10,m='cable'):
    """余長の巻き取り。床や架台に置かれる"""
    P=[M@Vector((r*math.cos(a*.08),r*math.sin(a*.08),a*.5)) for a in range(int(n*78))]
    p.add(sweep(smooth(P,4),rr,10),m)
def walls(coll,X0,X1,Y0,Y1,H0):
    """壁まわりの電気設備をまとめて置く"""
    p=Part('Hall_wall_fittings',coll); dmats()
    S_=[(X0+40,-2400,90),(X0+40,-5600,90),(X0+40,2600,90),           # 西壁: 器具は +X 側 (室内) へ出す
        (-1500,Y0+40,180),(2600,Y0+40,180),(1150,Y0+40,180),         # 南壁: +Y 側へ
        (X1-40,-3300,-90),(X1-40,-6600,-90),(X1-40,3600,-90)]        # 東壁: -X 側へ
    for x,y,a in S_:
        M=T(x,y,0)@R(a)                                               # 盤面は室内を向く
        socket(p,M@T(0,0,400)); socket(p,M@T(300,0,400))
        switch(p,M@T(-320,0,1200))
        jbox(p,M@T(0,0,2200))
        conduit(p,(M@Vector((0,-30,2110))),(M@Vector((0,-30,470))))
        conduit(p,(M@Vector((0,-30,2290))),(M@Vector((0,-30,H0-700))))
        conduit(p,(M@Vector((-30,-30,2200))),(M@Vector((-320,-30,2200))))
        conduit(p,(M@Vector((-320,-30,2180))),(M@Vector((-320,-30,1280))))
    for x,y,a in ((X0+40,-7400,90),(2600,Y0+40,180),(X1-40,-300,-90)):
        estop_post(p,T(x,y,1350)@R(a))
    p.done()
def pipes(coll):
    """主な配管に識別の帯を巻く。位置は既設の配管に合わせてある"""
    p=Part('Hall_pipe_marks',coll); dmats()
    for x,y,z,r,med,a in ((-3680,200,4020,172,'V',0),(-3680,-3200,4020,172,'V',0),
                          (1250,4600,3600,70,'W',90),(1700,4600,3600,70,'W',90),
                          (5600,4600,3350,60,'A',90),(6600,-2600,3200,54,'G',90)):
        band(p,T(x,y,z)@R(a),r,med)
    p.done()
def install(coll,X0,X1,Y0,Y1,H0):
    walls(coll,X0,X1,Y0,Y1,H0); pipes(coll)

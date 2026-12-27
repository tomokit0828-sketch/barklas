"""参考画像の要素を適材適所に。
  PF-1 靴型予熱炉 : 積層のコイル加熱段 (隙間から炉の光が漏れる)。
      逆算 — 繊維 3.2 mm を 36 h で伸ばすには 1.48 um/min、PECVD の成長速度から基材は約 700 C
      (Hofmann 2003 NJP 5:153)。樹脂の靴型では無理なのでアルミナを焼き付けた鋼の靴型を使い、
      本体へ入れる前にここで 700 C まで予熱する。炉内 180 L、断熱 100 mm、
      20→700 C を 40 分 → 平均 4.8 kW。供給口はカートリッジ1本 (3 kW) + 母線。
  MT-1 培養液タンク : 台座の上の貯液槽。灌流回路 2.5 L/系統 x 3 + 3 h ごとに 500 mL 交換
      (Said 2022) → 24 h で 4 L。予備を含めて 60 L、台座に秤を入れて残量を見る。
正面 = -Y、単位 mm"""
import math
from hydra import *
from stations import U,lbl,panel,screws,caster,foot,handle,hmi,estop,extr,smats
def need():
    V=.180; T0,T1=20.,700.; t=40.                      # 炉内容積 m3 / 温度 / 分
    m=18.; cp=.49; q=m*cp*(T1-T0)/(t*60)               # 靴型と治具 18 kg、鋼の比熱 0.49 kJ/kgK
    A=2.0; k=.045; d=.100; loss=k*A*(T1-T0)/d/1000     # 断熱材 (セラミックファイバ) からの放熱 kW
    return {'炉内容積_L':V*1000,'昇温_C':T1-T0,'昇温時間_min':t,'被熱物_kg':m,'昇温に要る熱_kW':round(q,2),
            '放熱_kW':round(loss,2),'定格_kW':round((q+loss)*1.3,1),'保持_kW':round(loss*1.25,2),
            'タンク_L':60,'1日の補給_L':4.0,'回路量_L':2.5*3}
def hmats():
    smats()
    if 'ht_glow' in MATS: return
    mat('ht_glow','#cbb6ff',0,.4,'none',emit=3.0); mat('ht_rim',LOGO['color'],0,.35,'none',emit=.7); mat('ht_glass','#cfd6da',0,.06,'none',trans=.9,ior=1.46)
def furnace(coll,M):
    """PF-1: 積層の加熱段。各段は発熱コイルの輪で、段のすきまから光が漏れる"""
    p=Part('St_preheat_furnace',coll); hmats(); H=2180; n=7
    p.add(box(1180,900,120,8),K,M@T(0,0,60)); [foot(p,M@T(x,y,0),58) for x in(-480,480) for y in(-360,360)]
    for y in(-380,380): extr(p,M@Vector((-520,y,120)),M@Vector((-520,y,H)),60); extr(p,M@Vector((520,y,120)),M@Vector((520,y,H)),60)
    p.add(box(1180,900,60,6),K,M@T(0,0,H)); p.add(box(1060,760,40,4),'st_w',M@T(0,0,H-40))
    for i in range(n):                                  # 加熱段: 外輪・コイル・すきまの光
        z=320+i*210; Q=M@T(0,0,z)
        p.add(rev([(300,-78),(430,-78),(430,78),(300,78)],48,8),'st_w',Q); p.add(ring(300,436,-84,-62,48,3),K,Q); p.add(ring(300,436,62,84,48,3),K,Q)
        p.add(ring(292,302,-70,70,48,0),'ht_glow',Q)
        for j in range(18): a=20*j; p.add(box(44,26,120,4),'st_ss',Q@R(a)@T(0,-436,0))
        p.add(ring(438,446,-7,7,48,1),'ht_rim',Q)          # 段のすきま (細い光の線。太い帯だと玩具に見える)
    p.add(cyl(288,300,320+n*210-60,48,0),'st_d',M)     # 炉心 (靴型が通る筒。耐火材)
    # 扉は真ん中の2段ぶんだけ (靴型の出し入れ口)。段の輪はむき出しにして炉の光を見せる
    F=M@T(0,-462,0); p.add(box(420,30,560,8),'st_w',F@T(0,0,1060)); p.add(box(356,10,476,4),K,F@T(0,-20,1060))
    for z in(1300,820): p.add(cyl(14,-46,46,12,2),'st_ss',F@T(-210,8,z)@R(90,'X'))   # 丁番
    p.add(rev([(0,0),(130,0),(130,14),(0,14)],48,2),'ht_glass',F@T(0,-30,1120)@R(90,'X')); p.add(ring(130,152,-32,-16,48,2),'st_ss',M@T(0,-446,1120)@R(90,'X'))
    for z in(840,1280): p.add(box(400,10,16,2),'st_ss',F@T(0,-30,z))
    handle(p,F@T(150,-44,1060),420); [p.add(bolt(7),'bolt',F@T(x,-36,z)@R(-90,'X')) for x in(-190,190) for z in(820,1300)]
    Q=M@T(560,-300,0); p.add(box(240,420,1900,10),'st_w',Q@T(0,0,1080))      # 右の操作柱
    hmi(p,Q@T(0,-212,1560),200,150); screws(p,Q@T(0,-212,1560),240,190); estop(p,Q@T(0,-212,1340))
    import vial as V_; V_.port(p,Q@T(0,-212,860),1,1,10,200,1)
    p.add(box(240,16,130,4),'st_al',Q@T(0,-214,1960)); lbl(p,'PF-1',26,Q@T(0,-222,1966)); lbl(p,'LAST PREHEAT',9,Q@T(0,-222,1940))
    lbl(p,'700 C   6.5 kW',9,Q@T(0,-222,1926)); logo(p,74,'logo_p',lambda u,v,h:Q@Vector((u,-223-h,1900+v)),0,1)
    for s in(-1,1): p.add(sweep(smooth([M@Vector(q) for q in((s*540,300,H-200),(s*620,420,H+300),(s*640,600,H+700))],8),26,12),'cable')
    p.done()
def mediatank(coll,M):
    """MT-1: 台座に載せた培養液タンク。下に秤、脇に送液ポンプと継手"""
    p=Part('St_media_tank',coll); hmats()
    p.add(rev([(0,0),(430,0),(430,60),(390,86),(390,300),(420,330),(420,360),(0,360)],48,6),K,M)   # 台座
    [p.add(bolt(10),'bolt',M@R(90*i+45)@T(330,0,360)) for i in range(4)]
    p.add(ring(300,420,352,372,48,3),'st_ss',M); p.add(box(260,30,96,4),'st_w',M@T(0,-402,200)); lbl(p,'58.4 L',16,M@T(0,-418,200))
    p.add(rev([(0,372),(360,372),(380,400),(380,1180),(350,1230),(250,1268),(0,1268)],48,8),'st_pvc',M)   # 槽
    p.add(rev([(0,392),(344,392),(344,1180),(0,1180)],48,4),'st_med',M)
    p.add(ring(240,300,1258,1292,48,3),'st_ss',M); p.add(cyl(130,1292,1360,32,4),K,M); p.add(cyl(118,1360,1392,8,3),'st_ss',M)
    for i in range(3): p.add(ring(344,366,520+i*230,560+i*230,48,2),'st_ss',M)                     # 補強帯
    p.add(box(80,12,560,2),'ht_glass',M@T(0,-384,760))     # 液面計
    for i in range(6): p.add(box(44,4,4,0),'st_blk',M@T(0,-392,540+i*92))
    Q=M@R(-62)@T(0,-420,372); p.add(box(300,240,300,8),'st_w',Q@T(0,-80,150)); p.add(cyl(70,0,60,32,3),K,Q@T(0,-80,310)@U)   # 送液ポンプ
    p.add(torus(54,7,20,48,10),'st_pvc',Q@T(0,-80,316)@U); lbl(p,'0.9 L/min',9,Q@T(0,-202,120))
    P=[M@Vector((0,-360,1180)),M@Vector((0,-520,1120)),Q@Vector((0,-80,380)),Q@Vector((0,-240,300)),M@Vector((520,-300,120))]
    p.add(sweep(smooth(P,8),16,12),'st_pvc'); p.add(sweep(smooth(P,8),11,10),'st_med')
    import vial as V_; V_.port(p,M@T(-300,-300,160)@R(-40),1,0,11,150,1)
    p.add(box(420,14,130,4),'st_al',M@T(0,-386,1340)); lbl(p,'MT-1',30,M@T(-110,-394,1340)); lbl(p,'CULTURE MEDIA  60 L',12,M@T(-110,-394,1312))
    logo(p,70,'logo_p',lambda u,v,h:M@Vector((u+120,-395-h,1336+v)),0,1)
    p.done()
def carrier(p,M,lit=1):
    """SC-1 携行容器: カートリッジ1本ぶんの試料を運ぶ。上面に操作つまみ、肩に提げ手"""
    W,D,H=320,280,560
    p.add(box(W,D,H,16),'st_w',M@T(0,0,H/2))
    p.add(box(W-40,D-40,24,6),'st_ss',M@T(0,0,12)); [p.add(cyl(14,0,18,12,1),'cable',M@T(x,y,0)) for x in(-W/2+40,W/2-40) for y in(-D/2+40,D/2-40)]
    p.add(box(W+16,D+16,70,10),'st_ss',M@T(0,0,H-40)); p.add(box(W-60,D-60,26,6),K,M@T(0,0,H+8))
    for i,x in enumerate((-80,0,80)): p.add(cyl(26,H+8,H+40,24,3),K,M@T(x,-50,0)); p.add(cyl(20,H+40,H+46,16,1),'ht_rim' if lit and i==1 else 'st_ss',M@T(x,-50,0))
    p.add(box(150,40,16,3),'st_blk',M@T(0,60,H+16)); p.add(box(126,30,3,1),'st_led' if lit else 'st_blk',M@T(0,60,H+26))
    handle(p,M@T(0,-D/2-18,H-180),240)
    p.add(box(W-70,10,150,3),'st_med',M@T(0,-D/2-2,300)); p.add(box(W-110,4,120,2),'st_led' if lit else 'st_blk',M@T(0,-D/2-7,300))
    lbl(p,'SC-1',22,M@T(0,-D/2-9,150)); lbl(p,'SAMPLE CARRIER',8,M@T(0,-D/2-9,128))
    logo(p,54,'logo_p',lambda u,v,h:M@Vector((u,-D/2-10-h,470+v)),0,1)
if __name__=='__main__':
    import json,os; o=need(); json.dump(o,open(os.path.dirname(os.path.abspath(__file__))+'/heat.json','w'),ensure_ascii=False,indent=1); [print(k,v) for k,v in o.items()]

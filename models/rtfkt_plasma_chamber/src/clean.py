"""清浄区画の前室 (エアロック/更衣室)。

  なぜ要るか — ISO 14644-4 は人と物の動線を分け、清浄区画の手前に更衣と差圧を保つ部屋を置けという。
  扉を開けた瞬間に差圧は落ちる (ASHRAE Handbook, HVAC Applications 18章) ので、扉は二枚にして
  相互インターロックを掛ける。差圧は FDA の無菌操作指針が室間 10-15 Pa、無菌室は 12.5 Pa 以上。
  EU GMP Annex 1 も等級間 10 Pa 以上。ここでは移植ブース (ISO 7) に対して +12.5 Pa を取る。
  物は人と同じ扉を通さず、壁に嵌めたパスボックス (両扉インターロック) で受け渡す。

正面 = -Y (入口側)、単位 mm"""
import math
from hydra import *
from stations import U,lbl,panel,screws,caster,foot,handle,hmi,estop,extr,smats
import vial as V
def need():
    W,D,H=1.50,1.60,2.40; vol=W*D*H
    dp=12.5                                   # Pa。ブース(ISO 7)に対する前室の陽圧
    door=0.80*2.00                            # 扉の開口 m2
    v=0.45                                    # 開扉時に逆流させない面風速 m/s (清浄区画の慣行値)
    q=door*v*3600                             # そのために要る風量 m3/h
    ffu=0.45*0.60*0.60*3600                   # FFU 1台 600x600 吹出 0.45 m/s
    return {'前室_W_m':W,'前室_D_m':D,'天井高_m':H,'容積_m3':round(vol,2),
            '差圧_Pa':dp,'差圧の根拠':'FDA 無菌操作指針 10-15 Pa / 無菌室 12.5 Pa 以上、EU GMP Annex 1 10 Pa 以上',
            '扉開口_m2':round(door,2),'開口風速_m_s':v,'開扉時に要る風量_m3_h':round(q,0),
            'FFU風量_m3_h':round(ffu,0),'換気回数_回_h':round(ffu/vol,0),
            '扉':'二枚・相互インターロック (同時開放を禁じる)','物の受け渡し':'パスボックス 500角・両扉インターロック',
            '手順':'履き替え → 跨ぎベンチ → 更衣 → 手指消毒 → 入室'}
def cmats():
    smats()
    if 'cl_glass' in MATS: return
    mat('cl_glass','#eef1f3',0,.012,'none',trans=.97,ior=1.52)   # 透明板ガラス (曇らせない)      # 合わせガラス
    mat('cl_gown','#e6e7e4',0,.78,'none')                          # 不織布のガウン
    mat('cl_mat','#2b2d33',0,.62,'rubber')                         # 粘着マット
    mat('cl_lamp','#9cff c0'.replace(' ',''),0,.3,'none',emit=2.2) # インターロックの表示灯
def _wall(p,M,w,h,t=48):
    """枠付きのガラス壁。w x h、厚み t"""
    p.add(box(w,t,60,4),'st_al',M@T(0,0,30)); p.add(box(w,t,60,4),'st_al',M@T(0,0,h-30))
    for x in(-w/2+24,w/2-24): p.add(box(48,t,h,4),'st_al',M@T(x,0,h/2))
    p.add(box(w-96,10,h-120,0),'cl_glass',M@T(0,0,h/2))
def door(p,M,w=800,h=2000,ajar=0):
    """ガラス扉。ajar 度だけ開けておく"""
    Q=M@T(-w/2,0,0)@R(ajar)@T(w/2,0,0)                       # 框だけの枠にガラスを入れる (板戸にしない)
    for z,t in((h-45,90),(45,90),(h/2,0)):
        if t: p.add(box(w,44,t,4),'st_al',Q@T(0,0,z))
    for x in(-w/2+30,w/2-30): p.add(box(60,44,h-180,4),'st_al',Q@T(x,0,h/2))
    p.add(box(w-120,10,h-180,0),'cl_glass',Q@T(0,0,h/2))
    handle(p,Q@T(w/2-70,-22,1050),260,'st_ss'); handle(p,Q@T(w/2-70,22,1050)@R(180),260,'st_ss')
    return Q
def passbox(p,M,s=500):
    """パスボックス: 壁に嵌める両扉インターロックの受け渡し箱"""
    p.add(box(s+120,320,s+120,6),'st_ss',M); p.add(box(s,300,s,4),'st_d',M)
    for y,a in((-170,-1),(170,1)):
        p.add(box(s-40,24,s-40,4),'st_ss',M@T(0,y,0)); p.add(box(s-150,8,s-150,0),'cl_glass',M@T(0,y-a*6,0))
        p.add(cyl(14,0,70,16,2),'st_ss',M@T(s/2-70,y-a*40,0)@R(90,'X'))
        p.add(rev([(0,0),(9,0),(9,16),(0,16)],16,1),'cl_lamp',M@T(-s/2+70,y-a*34,s/2-70)@R(90,'X'))
    lbl(p,'PASS BOX',26,M@T(0,-176,s/2+36)); lbl(p,'INTERLOCK',16,M@T(0,-176,s/2+8))
def gauge(p,M,txt='+12.5 PA'):
    """差圧計。前室とブースの差を見る"""
    p.add(rev([(0,0),(62,0),(66,6),(66,22),(60,30),(0,30)],32,2),'st_w',M@U)
    p.add(rev([(0,0),(58,0),(58,4),(0,4)],32,1),'st_blk',M@T(0,-31,0)@U)
    p.add(cyl(54,-1,1,32,0),'st_scr',M@T(0,-33,0)@U)
    for i in range(11): a=-120+24*i; p.add(box(3,1,10,0),'st_blk',M@T(0,-34,0)@U@R(a)@T(0,0,44))
    p.add(box(3,1,40,0),'p_red',M@T(0,-34.5,0)@U@R(18)@T(0,0,20))
    lbl(p,txt,15,M@T(0,-34.5,-44))
def anteroom(coll,M,W=1500,D=1600,H=2400):
    """移植ブースの前室。入口(-Y) → 跨ぎベンチ → 更衣 → 手指消毒 → 内扉(+Y)でブースへ"""
    p=Part('St_anteroom',coll); cmats(); V.COLL=coll
    hw,hd=W/2,D/2
    p.add(box(W+120,D+120,24,2),'st_g',M@T(0,0,12))                      # 立ち上がり床
    p.add(box(W-60,D-60,2,0),'cl_mat',M@T(0,-hd+330,25))                 # 入口の粘着マット
    for x in(-hw,hw): _wall(p,M@T(x,0,0)@R(90),D,H)                      # 側壁
    for x in(-hw+(W-800)/4,hw-(W-800)/4): _wall(p,M@T(x,-hd,0),(W-800)/2,H)
    d1=door(p,M@T(0,-hd,0),800,2000,-16)                                 # 外扉 (少し開けておく)
    for x in(-hw+(W-800)/4,hw-(W-800)/4): _wall(p,M@T(x,hd,0),(W-800)/2,H)
    door(p,M@T(0,hd,0),800,2000,0)                                       # 内扉 (ブース側。閉)
    p.add(box(W,D,60,4),'st_w',M@T(0,0,H+30))                            # 天井
    p.add(box(620,620,180,6),'st_w',M@T(0,260,H+120)); p.add(box(560,560,20,2),'st_al',M@T(0,260,H+6))   # FFU
    for i in range(13): p.add(box(540,6,6,0),'st_ss',M@T(0,260-270+i*45,H-2))
    p.add(box(900,120,26,4),'st_w',M@T(0,-hd+420,H-10)); p.add(box(860,96,3,0),'st_led',M@T(0,-hd+420,H-25))
    B=M@T(0,-80,0)                                                       # 跨ぎベンチ (履き替えの境)
    p.add(box(W-180,400,70,6),'st_ss',B@T(0,0,450)); p.add(box(W-240,340,40,4),'st_w',B@T(0,0,410))
    for x in(-hw+180,hw-180): p.add(box(70,320,380,4),'st_al',B@T(x,0,200))
    p.add(box(W-260,300,16,2),'st_al',B@T(0,0,150)); [p.add(box(230,250,8,1),'st_w',B@T(-520+i*260,0,162)) for i in range(5)]
    R_=M@T(-hw+110,220,0)                                                # ガウン掛け
    p.add(cyl(16,-300,300,16,2),'st_ss',R_@T(0,0,1820)@R(90,'X'))
    for i,y in enumerate((-180,0,180)):
        G=R_@T(0,y,0); p.add(cyl(9,0,120,12,1),'st_ss',G@T(0,0,1760))
        p.add(box(26,300,40,3),'st_al',G@T(14,0,1700)); p.add(box(10,420,760,2),'cl_gown',G@T(60,0,1340))
        p.add(box(10,330,420,2),'cl_gown',G@T(60,0,980))
    S=M@T(hw-120,hd-300,0)                                               # 手指消毒・手袋・マスク
    p.add(box(150,120,260,6),'st_w',S@T(0,0,1300)); p.add(box(90,70,40,3),'st_d',S@T(0,-70,1180))
    p.add(box(150,130,200,6),'st_w',S@T(0,-260,1560)); lbl(p,'GLOVE',12,S@T(0,-326,1560))
    p.add(rev([(0,0),(110,0),(116,30),(116,340),(0,340)],24,4),'st_d',M@T(hw-200,-hd+300,0))   # 屑入れ
    passbox(p,M@T(430,hd,900))                                           # 物の受け渡し
    gauge(p,M@T(-560,-hd-28,1500))                                       # 差圧計 (外から読む)
    N=M@T(0,-hd-30,0)                                                    # 表示
    p.add(box(760,18,330,3),'st_w',N@T(0,0,2170)); p.add(box(720,6,24,1),'st_al',N@T(0,-11,2192))
    lbl(p,'GOWNING ANTEROOM',30,N@T(-20,-10,2250))
    lbl(p,'ISO 7   +12.5 PA   DOORS INTERLOCKED',13,N@T(-20,-10,2215))
    for i,q in enumerate(('1 SHOE','2 GOWN','3 SANITIZE','4 ENTER')):
        lbl(p,q,14,N@T(-280+i*190,-10,2130))
    logo(p,78,'logo_p',lambda u,v,h:N@Vector((290+u,-11-h,2242+v)),0,1)
    V.port(p,M@T(hw+10,-hd+260,320)@R(90),0,0,10,56,1)                   # FFU 用の供給口 (空)
    p.done(); return p
def install(coll):
    anteroom(coll,T(3250,-3120,0)@R(180))      # 入口は通路側(北)、内扉がブース側(南)
if __name__=='__main__':
    import json; d=need(); print(json.dumps(d,ensure_ascii=False,indent=1)); json.dump(d,open('clean.json','w'),ensure_ascii=False,indent=1)

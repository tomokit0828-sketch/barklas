"""この研究所の動力の決まり: 取り出せる力はすべてバイアルから出る。
バイアルは単体では扱わず、VC-1 カートリッジに封じて運び、使う場所ごとの変換器で要る形に変える。
  変換塔 EX-1 (4本挿し)  : 三相200V 18kW  → プラズマ電源・真空ポンプ・冷却機・排気ファン
  分配盤 CP-4 (4本挿し)  : 48V 直流       → 計算機ラック・制御・検知 (CB-6 バーでラックへ)
  機器側の口 (1本挿し)    : その機械の中で熱・光・圧力・電力に変える
したがって全機器に同じ供給口 (VC-1 PORT) が付く。寸法 mm、正面 = -Y

逆算: 研究所の平均消費 18kW。変換効率 0.62 → バイアルからの取り出し 29kW、捨てる熱 11kW (冷却機 11.7kW と釣り合う)。
      カートリッジ1本 600kWh → 20.7h。実運用は1日1本、棚に予備。"""
import math
from hydra import *
from stations import U,lbl,extr
from gear import gmats,knurl,grip,pl,oct_
SPEC=dict(口径_mm=60,挿入長_mm=240,爪=3,接点='金めっき 2極 + 信号1極',鍵='上の溝 1箇所',表示='紫の環 = 通電中',
          カートリッジ全長_mm=300,カートリッジ質量_kg=2.4,容量_kWh=600)
def need():
    use=18.; eff=.62; inn=use/eff; cap=600.
    return {'研究所の平均消費_kW':use,'変換効率':eff,'バイアルからの取り出し_kW':inn,'捨てる熱_kW':inn-use,
            '冷却機の能力_kW':11.7,'カートリッジ容量_kWh':cap,'1本の持ち_h':cap/inn,'1日の消費_本':24/(cap/inn),
            'EX-1の挿し口':4,'EX-1の出力_kW':18,'CP-4の出力_kW':2.0,'機器側の口の定格_kW':3.0,
            '在庫_本(棚8×2段)':16,'在庫で回る日数':16*cap/inn/24}
COLL=None; _C={}
def skin(M,name='Vial_cartridge'):
    """本物のスキンバイアル (利用者提供の .blend) を 1 本置く。M は mm 空間。素材が無ければ None"""
    import os,bpy
    if COLL is None or not os.environ.get('VIAL'): return None
    W=M.copy(); W.translation=W.translation*S
    if 'o' not in _C:
        import product; o=product.vial(COLL,W); o.name=name; _C['o']=o
        if 'vl_glass' not in MATS:          # 元素材の水色と金は使わず、この研究所の色に揃える
            mat('vl_glass','#d7d5dd',0,.09,'none',trans=.92,ior=1.46); mat('vl_core',LOGO['color'],0,.3,'none',emit=1.1,trans=.25,ior=1.33)
        me=o.data
        for i,n in enumerate(('vl_glass','vl_core')):
            if i<len(me.materials): me.materials[i]=MATS[n][0]
        return o
    o=bpy.data.objects.new(name,_C['o'].data); COLL.objects.link(o); o.matrix_world=W; return o
def cartridge(p,M,lit=1.,num=1,out=0):
    """VC-1 カートリッジ: スキンバイアル1本を、下の差し込み座・4本の柱・上の襟で挟んだもの。
    長手 +Z、正面 -Y、M は差し込み座の底。バイアル 118x107x338 mm、全長 470 mm"""
    L=474; zv=88+169; O=R(22.5)
    # 下の差し込み座 (機械側の口に入る部分)
    p.add(rev([(0,0),(74,0),(92,14),(92,56),(84,68),(84,76),(0,76)],8,2),'ge_dk',M@O)
    for i in range(3): p.add(box(16,11,24,2),'ge_mid',M@R(120*i)@T(0,-91,34))                       # 回し止めの爪
    p.add(box(30,10,20,2),'ge_mid',M@T(0,-93,14)); p.add(box(20,7,9,1),'ge_pur' if lit else 'ge_dk',M@T(0,-97,14))
    [p.add(cyl(6,2,11,14,1),'ge_pad',M@T(x,y,0)) for x,y in((-18,-11),(18,-11),(0,20))]
    p.add(rev([(72,74),(84,74),(84,92),(76,98),(72,98)],8,1.4),'ge_mid',M@O)      # 中は開ける (バイアルが通る)
    # 4本の柱と上の襟
    for i in (1,2,3):                                                                            # 柱は左右と背面。正面は窓のまま開ける
        Q=M@R(90*i)@T(0,-98,0); p.add(box(26,22,348,3),'ge_mid',Q@T(0,0,254)); p.add(box(32,28,18,3),'ge_dk',Q@T(0,0,100)); p.add(box(32,28,18,3),'ge_dk',Q@T(0,0,416))
    p.add(rev([(72,416),(84,416),(92,426),(92,452),(84,462),(76,470),(0,470)],8,2),'ge_dk',M@O)
    p.add(box(20,10,30,2),'ge_mid',M@T(0,-92,462)); p.add(box(11,6,22,1),'st_blk',M@T(0,-96,462))    # 鍵の溝
    for sx in(-1,1): p.add(box(30,7,8,1),'ge_pur' if lit else 'ge_mid',M@T(sx*12,-94,426)@R(sx*40))  # 山形の印
    knurl(p,M@T(0,0,L-4),72,20,16,'ge_dk'); p.add(ring(14,20,L+6,L+10,24,0),'ge_pur' if lit else 'ge_mid',M)
    lbl(p,f'VC-1  NO {num:02d}',11,M@T(0,-92.6,56)); lbl(p,'600 kWh',8,M@T(0,-92.6,40))
    logo(p,40,'logo_p',lambda u,v,h:M@Vector((u,-92.6-h,446+v)),0,1)
    Q=M@T(0,0,zv)@R(14); o=skin(Q,f'Vial_{num:02d}')                                                # 中身 = 本物のスキンバイアル
    B_=Q@T(-44,0,0); p.add(box(44,6,300,1),'ge_dk',B_@T(0,-74,0))                                   # 窓の脇の表示帯
    text(p,'ENERGY',21,'logo_w',B_@T(0,-77.2,-10)@U@R(90)); logo(p,38,'logo_p',lambda u,v,h:B_@Vector((u,-77.4-h,122+v)),0,1)
    if o is None:                                                                                   # 素材が無いときの代用
        p.add(cyl(56,zv-169,zv+169,8,6),'ge_frost',M@O); p.add(cyl(44,zv-150,zv+150,8,4),'st_med',M@O)
    elif lit:
        p.add(cyl(60,zv-150,zv+150,16,0),'ge_glow',M) if 0 else None
def port(p,M,lit=1.,load=1,num=1,depth=250,flange=1):
    """どの機械にも付く共通の供給口。M = 取付面の中心、口は -Y を向く"""
    Q=M@R(-90,'X')                                                        # 口の軸を -Y に
    if flange:
        p.add(plate(Polygon(oct_(270,270,56)),lambda u,v,h:M@Vector((u,-h,v)),14,0,2,0),'ge_mid')
        [p.add(bolt(8),'bolt',M@T(x,-15,z)@R(-90,'X')) for x,z in((-114,-114),(114,-114),(-114,114),(114,114))]
    p.add(rev([(32,0),(44,0),(44,-14),(32,-14)],48,1),'ge_dk',Q@T(0,0,12)) if 0 else None
    p.add(cyl(106,-depth,14,8,3),'ge_dk',Q@R(22.5)); p.add(cyl(94,-depth+6,15,8,0),'st_blk',Q@R(22.5))
    for i in range(3): p.add(box(16,10,20,2),'ge_mid',Q@R(120*i+60)@T(0,-96,-22))
    p.add(box(12,9,24,1.5),'ge_mid',Q@T(0,-96,-48))
    p.add(ring(107,119,4,14,8,2),'ge_pur' if lit else 'ge_mid',M@R(-90,'X')@R(22.5))
    lbl(p,'VC',12,M@T(0,-17,-136)); lbl(p,'3 kW',8,M@T(0,-17,-150))
    if load: cartridge(p,M@T(0,-6,0)@R(90,'X')@R(180,'Z'),lit,num)
def converter(coll,M):
    """変換塔 EX-1: 下段に4本のカートリッジ、中段の柱で取り出し、上下の環で整流して母線へ"""
    p=Part('Ge_converter',coll); gmats()
    # 台座
    p.add(plate(Polygon(oct_(1500,1500,320)),lambda u,v,h:M@Vector((u,v,h)),300,0,8,0),'ge_mid')
    p.add(plate(Polygon(oct_(1380,1380,290)),lambda u,v,h:M@Vector((u,v,h)),40,0,3,0),'ge_dk',)
    for i in range(8): a=math.radians(22.5+45*i); p.add(bolt(16),'bolt',M@T(640*math.cos(a),640*math.sin(a),300))
    for i in range(4): a=math.radians(45+90*i); p.add(beam((460*math.cos(a),460*math.sin(a),300),(300*math.cos(a),300*math.sin(a),640),90,60,8),'ge_mid',M)
    # 下段の環 + 4本の挿し口 (放射状)
    for z,s in((640,1),(1960,-1)):
        p.add(rev([(300,z),(560,z),(560,z+150),(300,z+150)],64,8),'ge_dk',M); p.add(ring(300,572,z+40,z+70,64,4),'ge_mid',M); p.add(ring(300,572,z+100,z+126,64,4),'ge_mid',M)
        for i in range(8):
            a=math.radians(22.5+45*i); Q=M@R(math.degrees(a))@T(0,-566,z+75)          # 冷却の銅帯
            p.add(box(96,22,110,6),'copper' if 'copper' in MATS else 'ge_pad',Q); [p.add(box(86,4,6,0),'ge_dk',Q@T(0,-13,-40+k*16)) for k in range(6)]
    for i in range(4):
        a=90*i+45; Q=M@R(a)@T(0,-612,760)@R(-18,'X'); p.add(box(260,80,260,18),'ge_mid',M@R(a)@T(0,-596,760)@R(-18,'X')); port(p,Q,1,1,i+1)
        p.add(box(300,30,40,6),'ge_dk',M@R(a)@T(0,-600,610)); lbl(p,f'PORT {i+1}',14,M@R(a)@T(0,-616,610))
    # 中段: 取り出し柱 (石英の筒の中が光る)
    if 'ge_core' not in MATS: mat('ge_core','#6b53d8',0,.4,'none',emit=.55)
    p.add(cyl(360,790,1960,64,0),'ge_frost',M); p.add(cyl(300,800,1950,64,0),'ge_core',M); p.add(cyl(120,800,1950,32,0),'ge_glow',M)
    for i in range(26): p.add(ring(302,352,812+i*44,812+i*44+22,48,2),'ge_dk',M)          # 取り出しの板: 隙間から光が漏れる
    for i in range(8): a=math.radians(22.5+45*i); p.add(beam((372*math.cos(a),372*math.sin(a),800),(372*math.cos(a),372*math.sin(a),1950),34,26,4),'ge_mid',M)
    p.add(ring(360,396,1340,1420,64,4),'ge_dk',M); p.add(ring(360,402,1360,1400,64,2),'ge_pur',M)
    # 上: 母線の煙突と銘板
    p.add(rev([(300,2110),(560,2110),(430,2300),(300,2420),(240,2420),(240,2110)],64,6),'ge_dk',M)
    p.add(cyl(240,2420,3400,48,4),'ge_mid',M); p.add(ring(240,268,2560,2600,48,2),'ge_pur',M)
    for i in range(3): p.add(ring(240,276,2800+i*180,2830+i*180,48,3),'ge_mid',M)
    p.add(box(520,40,150,6),'ge_mid',M@T(0,-566,1720)); lbl(p,'EX-1',46,M@T(-110,-588,1720)); lbl(p,'VIAL CONVERTER  18 kW',14,M@T(-110,-588,1684))
    logo(p,100,'logo_p',lambda u,v,h:M@Vector((u+150,-589-h,1716+v)),0,1)
    hm=M@T(0,-600,1200); p.add(box(300,46,220,8),'ge_dk',hm); p.add(box(250,6,170,3),'st_blk',hm@T(0,-24,0)); p.add(box(220,2,10,0),'ge_pur',hm@T(0,-28,60))
    [p.add(box(200*(.3+.5*((i*7)%5)/5),2,6,0),'ge_pur',hm@T(0,-28,34-i*18)) for i in range(4)]
    # 床へ下りる母線と冷却の配管
    for s in(-1,1): p.add(sweep(smooth([M@Vector(q) for q in((s*300,566,700),(s*420,800,500),(s*460,1200,120))],8),34,14),'ge_dk')
    p.done()
def install(cP,X0,X1,Y0,Y1,H0):
    global COLL; COLL=cP; gmats(); converter(cP,T(-2800,1700,0)@R(14))
if __name__=='__main__':
    import json,os; o={k:(v if isinstance(v,str) else round(v,3)) for k,v in list(need().items())}
    o['規格']=SPEC; json.dump(o,open(os.path.dirname(os.path.abspath(__file__))+'/vial.json','w'),ensure_ascii=False,indent=1); [print(k,v) for k,v in o.items()]

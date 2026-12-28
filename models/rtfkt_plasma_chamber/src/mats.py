"""材質の仕様書。どの部位が実際には何でできていて、どう仕上げてあるかを一つずつ決める。

  表の読み方 — real: 想定した実材料と仕上げ / kind: 微細な表面の作り方 /
    metal: 金属性 (金属は 1、非金属は 0 しかない。中間値は「どちらでもない灰色」になる) /
    rough: 粗さ / aniso: 異方性 (研磨目の方向) / coat: 塗膜 / 根拠は末尾の note。

  kind の中身
    brushed  研磨目 (ヘアライン)。流れ方向に伸ばした細い起伏 + 異方性
    machined 切削・押出の肌。細かく均質な起伏
    hdg      溶融亜鉛めっき。スパングル (結晶) ごとに粗さと明度が変わる
    mill     黒皮の鋼。粗い起伏と斑
    peel     焼付塗装のゆず肌 (orange peel) + 塗膜。角は塗装が薄れて下地が出る
    mold     樹脂の成形肌 (シボ)。細かい粒
    rubber   ゴム。粗く、斜めから見ると白む (sheen)
    cloth    布・不織布。織りの起伏と強い sheen
    smudge   ガラス。指紋と埃で部分的に粗くなる
単位・色は sRGB"""
import math,bpy
from hydra import *
from real import G
SPEC={
 'st_ss' :dict(real='SUS304 #4 ヘアライン',     col='#c6cacb',metal=1,rough=.20,aniso=.35,kind='brushed',note='冷延後に研磨。流し・配管・作業台'),
 'st_al' :dict(real='A6063-T5 アルマイト(艶消)',col='#b3b4b3',metal=1,rough=.34,aniso=.16,kind='machined',note='押出フレーム・架台'),
 'st_gal':dict(real='溶融亜鉛めっき HDZ55',     col='#9ea4a8',metal=1,rough=.52,kind='hdg',   note='屋内の金物・ダクト吊り'),
 'h_galv':dict(real='電気亜鉛めっき鋼板',       col='#a4a9ad',metal=1,rough=.44,kind='hdg',   note='電線管・ケーブルラック'),
 'dt_cond':dict(real='ねじなし電線管 E19',      col='#9fa3a7',metal=1,rough=.46,kind='hdg',   note='JIS C 8305'),
 'h_steel':dict(real='SS400 黒皮',              col='#7e8186',metal=1,rough=.64,kind='mill',  note='鉄骨・重量架台'),
 'bolt'  :dict(real='SUS六角ボルト',            col='#babdc0',metal=1,rough=.28,kind='machined',note='転造ねじの頭'),
 'ge_mid':dict(real='A5052 切削',               col='#9b9ea3',metal=1,rough=.40,aniso=.10,kind='machined',note='機械の中間部材'),
 'ge_dk' :dict(real='黒アルマイト',             col='#1b1c1f',metal=1,rough=.46,kind='machined',note='装置の暗部'),
 'st_w'  :dict(real='メラミン焼付塗装 N9.0',    col='#cfcfca',metal=0,rough=.32,coat=.40,kind='peel',note='白い筐体'),
 'st_g'  :dict(real='メラミン焼付塗装 N6.5',    col='#7d8084',metal=0,rough=.38,coat=.28,kind='peel',note='架台・箱物'),
 'st_d'  :dict(real='粉体塗装 (暗灰)',          col='#222427',metal=0,rough=.44,coat=.20,kind='peel',note='厚膜。艶は低い'),
 'ge_shell':dict(real='2液ウレタン塗装',        col='#d7d7d2',metal=0,rough=.30,coat=.45,kind='peel',note='本体外装'),
 'cp_w'  :dict(real='クリーン塗装 (白)',        col='#d9d9d6',metal=0,rough=.30,coat=.35,kind='peel',note='培養カプセルの台'),
 'h_mid' :dict(real='焼付塗装 (中灰)',          col='#5b5e62',metal=0,rough=.40,coat=.22,kind='peel',note='建屋の金物'),
 'st_blk':dict(real='ABS 黒 (シボ)',            col='#0b0b0c',metal=0,rough=.44,kind='mold',  note='操作部の樹脂'),
 'p_plast':dict(real='ABS 乳白 (シボ)',         col='#c9cccd',metal=0,rough=.42,kind='mold',  note='小物の樹脂'),
 'dt_plate':dict(real='PC 配線器具プレート',    col='#dcdcd8',metal=0,rough=.40,kind='mold',  note='JIS C 8303'),
 'p_crt' :dict(real='ABS (旧式端末)',           col='#b7b2a4',metal=0,rough=.46,kind='mold',  note='黄ばんだ樹脂'),
 'ge_rub':dict(real='EPDM ゴム',                col='#121214',metal=0,rough=.88,kind='rubber',note='防振・パッキン'),
 'cable' :dict(real='PVC シースケーブル',       col='#101113',metal=0,rough=.84,kind='rubber',note='電線の被覆'),
 'hose'  :dict(real='樹脂ホース (補強入り)',    col='#6b7079',metal=0,rough=.78,kind='rubber',note='流体配管'),
 'h_joint':dict(real='ゴム製の継手',            col='#2c2b2a',metal=0,rough=.90,kind='rubber',note='ダクトの可とう'),
 'ge_cloth':dict(real='遮光布 (起毛)',          col='#1d1d21',metal=0,rough=.97,kind='cloth', note='遮光・防塵'),
 'cl_gown':dict(real='不織布ガウン (SMS)',      col='#e6e7e4',metal=0,rough=.95,kind='cloth', note='更衣室のガウン'),
 'p_card':dict(real='段ボール',                 col='#9a8263',metal=0,rough=.93,kind='cloth', note='資材'),
 # ── 金属 (素地・めっき・酸化) ───────────────────────────────────────────────
 'copper':dict(real='無酸素銅 C1020 (薄い酸化膜)',col='#8d8885',metal=1,rough=.30,kind='patina',note='バスバー・冷却管'),
 'brass' :dict(real='快削黄銅 C3604 旋削',      col='#a9abb0',metal=1,rough=.26,aniso=.22,kind='turned',note='継手・袋ナット'),
 'gold'  :dict(real='金めっき (接点)',          col='#b4b6bb',metal=1,rough=.18,kind='machined',note='端子・接点'),
 'ge_pad':dict(real='硬質金めっきパッド',       col='#d8b56a',metal=1,rough=.22,kind='machined',note='充電接点'),
 'sus'   :dict(real='SUS316L 2B',               col='#c0c4c6',metal=1,rough=.30,kind='brushed',note='薬液に触れる部分'),
 'steel_b':dict(real='炭素鋼 研削仕上げ',       col='#aeb1b5',metal=1,rough=.22,aniso=.30,kind='brushed',note='軸・ガイド'),
 'frame' :dict(real='A6063 押出 (アルマイト)',  col='#b0b2b3',metal=1,rough=.36,aniso=.14,kind='machined',note='フレーム材'),
 'gun'   :dict(real='黒染め鋼 (四三酸化鉄)',    col='#2a2b2e',metal=1,rough=.42,kind='mill',  note='治具・締結具'),
 'pr_al' :dict(real='アルミ ショットブラスト',  col='#a8aaac',metal=1,rough=.52,kind='blast', note='小物の外装'),
 'pr_al2':dict(real='アルミ 旋削目',            col='#b6b8b9',metal=1,rough=.28,aniso=.40,kind='turned',note='旋盤で挽いた面'),
 'cutface':dict(real='切削直後のアルミ断面',    col='#c4c6c7',metal=1,rough=.24,aniso=.35,kind='turned',note='切り口は酸化前で明るい'),
 'accent':dict(real='紫アルマイト',             col='#6b53d8',metal=1,rough=.34,kind='machined',note='意匠色'),
 'h_cyl' :dict(real='高圧ガス容器 (塗装鋼)',    col='#74777a',metal=0,rough=.42,coat=.26,kind='peel',note='高圧ガス保安法の塗色'),
 # ── 繊維・複合材 ──────────────────────────────────────────────────────────
 'st_fib':dict(real='CNT 繊維束 (艶消黒)',      col='#08080a',metal=0,rough=.34,aniso=.5,kind='tow',  note='束のまま。光は繊維方向に伸びる'),
 'cnt'   :dict(real='CNT 単糸',                 col='#0a0a0c',metal=0,rough=.36,aniso=.5,kind='tow',  note='生成直後'),
 'fiber' :dict(real='CNT 繊維 (巻き取り後)',    col='#0b0b0d',metal=0,rough=.38,aniso=.45,kind='tow', note='ボビン上'),
 'fiber_tow':dict(real='CNT トウ (24本)',       col='#090909',metal=0,rough=.36,aniso=.5,kind='tow',  note='組紐機のキャリア'),
 # ── 樹脂・ゴム ────────────────────────────────────────────────────────────
 'pr_shell':dict(real='PC/ABS アロイ',          col='#c6c8ca',metal=0,rough=.40,kind='mold',  note='小物の筐体'),
 'pr_coat':dict(real='軟質PVC ディップ',        col='#2e3034',metal=0,rough=.72,kind='rubber',note='工具の握り'),
 'p_bin' :dict(real='再生PP (バケツ)',          col='#4a4d50',metal=0,rough=.58,kind='mold',  note='廃棄物容器'),
 'p_tapeb':dict(real='PET 粘着テープ',          col='#b9a67f',metal=0,rough=.30,kind='film',  note='艶のある薄膜'),
 'jacket':dict(real='PVC 保護シース',           col='#4d5055',metal=0,rough=.70,kind='rubber',note='配線の保護'),
 'cable_v':dict(real='PVC シース (灰)',         col='#34363b',metal=0,rough=.80,kind='rubber',note='制御配線'),
 'hy_hose':dict(real='油圧ホース (編組)',       col='#1e1f22',metal=0,rough=.78,kind='braid', note='編組の跡が出る'),
 'cl_mat' :dict(real='粘着マット (PE 多層)',    col='#2b2d33',metal=0,rough=.52,kind='film',  note='前室の床。剥がして使う'),
 'tbl'   :dict(real='メラミン化粧板 (HPL)',     col='#6f7072',metal=0,rough=.26,coat=.30,kind='peel',note='作業台の天板'),
 'ge_foam':dict(real='独立気泡ウレタン',        col='#98989a',metal=0,rough=.95,kind='foam',  note='防振・断熱'),
 'pr_foam':dict(real='EVA フォーム (型抜き)',   col='#2b2c2f',metal=0,rough=.93,kind='foam',  note='収納の中敷き'),
 # ── ガラス・光学 ──────────────────────────────────────────────────────────
 'quartz':dict(real='溶融石英 (合成)',          col='#e8ecee',metal=0,rough=.005,ior=1.458,kind='optic',note='プラズマ管。紫外も通す'),
 'lab_glass':dict(real='ホウケイ酸ガラス 3.3',  col='#e6eaec',metal=0,rough=.01,ior=1.473,kind='optic',note='実験器具'),
 'lens'  :dict(real='光学ガラス BK7 (ARコート)',col='#eef2f4',metal=0,rough=.004,ior=1.517,kind='optic',note='顕微鏡・覗き窓'),
 'pr_lens':dict(real='PMMA (アクリル)',         col='#eef0f2',metal=0,rough=.02,ior=1.491,kind='optic',note='表示窓'),
 'ht_glass':dict(real='耐熱ガラス (炉の窓)',    col='#cfd6da',metal=0,rough=.03,ior=1.47,kind='optic',note='700 C を覗く'),
 'h_win' :dict(real='型板ガラス (すりガラス)',  col='#dfe8f2',metal=0,rough=.34,ior=1.52,kind='frost',note='高窓。光は通すが像は結ばない'),
 'p_glass':dict(real='CRT パネルガラス (AR)',   col='#0a0c0d',metal=0,rough=.08,kind='film',  note='反射防止膜つき'),
 'lab_scr':dict(real='液晶パネル (偏光板)',     col='#0d0f12',metal=0,rough=.18,kind='film',  note='指紋が残る'),
 # ── 液体・生体 ────────────────────────────────────────────────────────────
 'cp_liq':dict(real='培養液 (DMEM 相当)',       col='#c9c6d6',metal=0,rough=.02,ior=1.337,kind='liquid',note='水に近い屈折率'),
 'st_med':dict(real='筋組織 (灌流中)',          col='#b98f86',metal=0,rough=.42,kind='tissue',note='表面下散乱。乾くと艶が消える'),
 'cp_fleck':dict(real='組織片・結合組織',       col='#cbbfae',metal=0,rough=.62,kind='tissue',note='浮遊物'),
 # ── 建材・床・紙 ──────────────────────────────────────────────────────────
 'st_wall':dict(real='サンドイッチパネル(塗装鋼板)',col='#b9bab6',metal=0,rough=.44,coat=.18,kind='peel',note='クリーン間仕切'),
 'h_tape':dict(real='トラフィックペイント(ガラスビーズ入)',col='#c9c8c4',metal=0,rough=.55,kind='traffic',note='区画線。ビーズが光を返す'),
 'h_wood':dict(real='針葉樹合板 (パレット)',    col='#8f8a82',metal=0,rough=.72,kind='wood',  note='資材の台'),
 'p_paper':dict(real='上質紙',                  col='#d9d7cf',metal=0,rough=.90,kind='paper', note='掲示・書類'),
 'h_logo':dict(real='壁面のステンシル塗装',     col='#4b4c50',metal=0,rough=.62,kind='peel',  note='建屋の表示'),
 'cl_glass':dict(real='フロート板ガラス 5 mm',  col='#eef1f3',metal=0,rough=.02,kind='smudge',note='前室の壁'),
 'cp_glass':dict(real='ホウケイ酸ガラス',       col='#dfe3e6',metal=0,rough=.02,kind='smudge',note='培養カプセルの筒'),
}
def _edge(g,amt=.5):
    """角で塗装や被膜が薄れる量。面取りの法線と本来の法線のずれで出す"""
    bv=g.bevel(); ge,_=g.up(); dt=g.n('VectorMath',operation='DOT_PRODUCT')
    g.put(bv,dt.inputs[0]); g.put(ge.outputs['Normal'],dt.inputs[1])
    return g.m('MULTIPLY',g.rng(dt.outputs['Value'],.985,.90),amt)
def _dust(g,amt=.12):
    """上を向いた面に積もる粉じん"""
    _,uz=g.up(); return g.m('MULTIPLY',g.rng(uz,.45,.95,0,amt),g.rng(g.noise(14,6,.7),.35,.72))
def apply(names=None):
    """仕様表どおりに材質を作り直す。ここで決めた材質は後段の一般仕上げから外れる"""
    done=[]
    for n,s in SPEC.items():
        if n not in MATS or (names and n not in names): continue
        m=MATS[n][0]
        if not m.node_tree: continue
        if not any(q.type=='BSDF_PRINCIPLED' for q in m.node_tree.nodes): continue   # 自前のノードを持つ材質は触らない
        g=G(m); k=s['kind']; col=srgb(s['col']); r0=s['rough']
        g.o(Metallic=float(s['metal']),Base_Color=col)
        if 'aniso' in s and 'Anisotropic' in g.b.inputs: g.b.inputs['Anisotropic'].default_value=s['aniso']
        if k=='brushed':                      # 研磨目: 一方向に伸ばした細かい起伏
            h=g.noise(900,4,.5,st=(1,34,1)); g.o(Roughness=g.m('ADD',g.rng(h,.3,.7,r0-.05,r0+.07),_edge(g,.04)),
                                                 Normal=g.bump(h,.35,.00008))
        elif k=='machined':                   # 切削肌: 均質な微細起伏
            h=g.noise(520,5,.6); g.o(Roughness=g.rng(h,.3,.7,r0-.04,r0+.06),Normal=g.bump(h,.45,.00012))
        elif k=='hdg':                        # スパングル: 結晶ごとに粗さと明るさが変わる
            v=g.n('TexVoronoi',feature='F1'); v.inputs['Scale'].default_value=90; g.put(g.tc,v.inputs['Vector'])
            c2=tuple(x*1.14 for x in col[:3])+(1,)
            g.o(Base_Color=g.mix(g.rng(v.outputs['Color'],.3,.8,0,.55),col,c2),
                Roughness=g.rng(v.outputs['Distance'],0,.6,r0+.12,r0-.10),Normal=g.bump(v.outputs['Distance'],.3,.00022))
        elif k=='mill':                       # 黒皮: 粗い起伏と斑
            L=g.noise(60,7,.72); F=g.noise(420,5,.6)
            g.o(Base_Color=g.mix(g.rng(L,.4,.68,0,.5),col,tuple(x*.62 for x in col[:3])+(1,)),
                Roughness=g.m('ADD',g.rng(L,.35,.7,r0-.06,r0+.08),g.m('MULTIPLY',g.rng(F,.4,.7),.05)),
                Normal=g.bump(g.m('ADD',g.m('MULTIPLY',L,.7),g.m('MULTIPLY',F,.3)),.5,.00035))
        elif k=='peel':                       # ゆず肌 + 塗膜。角は下地が出る
            h=g.noise(150,6,.55); e=_edge(g,.55); d=_dust(g)
            base=g.mix(e,col,tuple(min(1,x*.6+.30) for x in col[:3])+(1,))
            g.o(Base_Color=g.mix(d,base,(.30,.29,.275,1)),
                Roughness=g.m('ADD',g.rng(h,.35,.65,r0-.03,r0+.05),g.m('ADD',g.m('MULTIPLY',e,.5),d)),
                Normal=g.bump(h,.30,.00010))
            g.b.inputs['Coat Weight'].default_value=s.get('coat',.3); g.b.inputs['Coat Roughness'].default_value=.12
        elif k=='mold':                       # シボ: 細かい粒
            v=g.n('TexVoronoi',feature='F1'); v.inputs['Scale'].default_value=620; g.put(g.tc,v.inputs['Vector'])
            g.o(Roughness=g.rng(v.outputs['Distance'],0,.5,r0+.06,r0-.04),Normal=g.bump(v.outputs['Distance'],.55,.00009))
            g.b.inputs['IOR'].default_value=1.52
        elif k=='rubber':
            h=g.noise(340,6,.65); g.o(Roughness=g.rng(h,.3,.7,r0-.05,r0+.05),Normal=g.bump(h,.6,.00018))
            if 'Sheen Weight' in g.b.inputs: g.b.inputs['Sheen Weight'].default_value=.22; g.b.inputs['Sheen Roughness'].default_value=.5
        elif k=='cloth':                      # 織り目: 直交する二つの波
            w1=g.n('TexWave',bands_direction='X'); w2=g.n('TexWave',bands_direction='Y')
            for w in (w1,w2): w.inputs['Scale'].default_value=180; w.inputs['Distortion'].default_value=1.2; g.put(g.tc,w.inputs['Vector'])
            h=g.m('ADD',g.m('MULTIPLY',w1.outputs[0],.5),g.m('MULTIPLY',w2.outputs[0],.5))
            g.o(Roughness=g.rng(h,.2,.8,r0-.04,r0+.03),Normal=g.bump(h,.7,.00022))
            if 'Sheen Weight' in g.b.inputs: g.b.inputs['Sheen Weight'].default_value=.45; g.b.inputs['Sheen Roughness'].default_value=.3
        elif k=='turned':                     # 旋削目: 同心円の細い筋
            h=g.noise(1100,4,.5,st=(26,1,26)); g.o(Roughness=g.rng(h,.3,.7,r0-.05,r0+.06),Normal=g.bump(h,.35,.00007))
        elif k=='blast':                      # ショットブラスト: 細かい窪みが一様に並ぶ
            v=g.n('TexVoronoi',feature='F1'); v.inputs['Scale'].default_value=760; g.put(g.tc,v.inputs['Vector'])
            g.o(Roughness=g.rng(v.outputs['Distance'],0,.5,r0+.08,r0-.05),Normal=g.bump(v.outputs['Distance'],.7,.00016))
        elif k=='patina':                     # 銅: 窪みに酸化が残り、触る面は磨かれる
            e=_edge(g,.8); L=g.noise(46,7,.7)
            ox=g.mix(g.rng(L,.42,.7,0,.6),col,(.055,.085,.070,1))
            g.o(Base_Color=g.mix(e,ox,tuple(min(1,x*1.25+.05) for x in col[:3])+(1,)),
                Roughness=g.m('ADD',g.rng(L,.35,.7,r0+.14,r0-.06),g.m('MULTIPLY',e,-.08)),Normal=g.bump(L,.3,.00020))
        elif k=='tow':                        # 繊維束: 繊維方向に光が伸びる。毛羽で粗さが揺れる
            h=g.noise(1400,5,.55,st=(1,52,1))
            g.o(Roughness=g.rng(h,.25,.75,r0-.07,r0+.10),Normal=g.bump(h,.55,.00012))
            if 'Sheen Weight' in g.b.inputs: g.b.inputs['Sheen Weight'].default_value=.30
        elif k=='braid':                      # 編組: 斜めの綾が出る
            w1=g.n('TexWave',bands_direction='X'); w2=g.n('TexWave',bands_direction='Y')
            for w in (w1,w2): w.inputs['Scale'].default_value=90; w.inputs['Distortion'].default_value=2.0; g.put(g.tc,w.inputs['Vector'])
            h=g.m('ADD',g.m('MULTIPLY',w1.outputs[0],.6),g.m('MULTIPLY',w2.outputs[0],.4))
            g.o(Roughness=g.rng(h,.2,.8,r0-.05,r0+.05),Normal=g.bump(h,.8,.00030))
        elif k=='film':                       # 薄膜・フィルム: 艶があり、指紋だけが残る
            sm=g.noise(30,6,.7); g.o(Roughness=g.rng(sm,.5,.8,r0,r0+.12))
            g.b.inputs['Coat Weight'].default_value=.5; g.b.inputs['Coat Roughness'].default_value=.06
        elif k=='foam':                       # 発泡体: 気泡の窪み。反射はほぼ無い
            v=g.n('TexVoronoi',feature='F1'); v.inputs['Scale'].default_value=190; g.put(g.tc,v.inputs['Vector'])
            g.o(Roughness=g.rng(v.outputs['Distance'],0,.6,r0,r0-.08),Normal=g.bump(v.outputs['Distance'],1.0,.00060))
            if 'Specular IOR Level' in g.b.inputs: g.b.inputs['Specular IOR Level'].default_value=.2
        elif k=='optic':                      # 光学ガラス: 屈折率を材料ごとに変える
            g.o(Transmission_Weight=1.,Roughness=r0); g.b.inputs['IOR'].default_value=s.get('ior',1.52)
        elif k=='frost':                      # すりガラス: 透かすが像は結ばない
            h=g.noise(260,5,.6); g.o(Transmission_Weight=.92,Roughness=g.rng(h,.3,.7,r0-.06,r0+.08),Normal=g.bump(h,.5,.00025))
            g.b.inputs['IOR'].default_value=s.get('ior',1.52)
        elif k=='liquid':                     # 液体: 水に近い屈折率。濁りは色で表す
            g.o(Transmission_Weight=.95,Roughness=r0); g.b.inputs['IOR'].default_value=s.get('ior',1.337)
        elif k=='tissue':                     # 生体組織: 表面下散乱
            h=g.noise(90,7,.7); g.o(Roughness=g.rng(h,.3,.7,r0-.08,r0+.10),Normal=g.bump(h,.6,.00045))
            if 'Subsurface Weight' in g.b.inputs:
                g.b.inputs['Subsurface Weight'].default_value=.32; g.b.inputs['Subsurface Scale'].default_value=.004
        elif k=='traffic':                    # 区画線: ガラスビーズが点で光を返す
            v=g.n('TexVoronoi',feature='F1'); v.inputs['Scale'].default_value=420; g.put(g.tc,v.inputs['Vector'])
            g.o(Roughness=g.rng(v.outputs['Distance'],0,.35,.12,r0+.10),Normal=g.bump(v.outputs['Distance'],.5,.00030))
        elif k=='wood':                       # 木目: 一方向に伸びた縞
            L=g.noise(34,7,.72,st=(1,9,1))
            g.o(Base_Color=g.mix(g.rng(L,.4,.66,0,.5),col,tuple(x*.68 for x in col[:3])+(1,)),
                Roughness=g.rng(L,.35,.7,r0-.06,r0+.08),Normal=g.bump(L,.5,.00035))
        elif k=='paper':                      # 紙: 繊維の起伏
            h=g.noise(620,6,.68); g.o(Roughness=g.rng(h,.3,.7,r0-.03,r0+.03),Normal=g.bump(h,.4,.00008))
            if 'Sheen Weight' in g.b.inputs: g.b.inputs['Sheen Weight'].default_value=.25
        elif k=='smudge':                     # ガラス: 指紋と埃で部分的に粗くなる
            sm=g.noise(26,7,.75); d=_dust(g,.05)
            g.o(Roughness=g.m('ADD',g.rng(sm,.55,.78,r0,r0+.085),d),Transmission_Weight=.96)
            g.b.inputs['IOR'].default_value=1.52
        done.append(n)
    return done
def table():
    return [(n,s['real'],s['kind'],s['metal'],s['rough'],s.get('coat',''),s['note']) for n,s in SPEC.items()]

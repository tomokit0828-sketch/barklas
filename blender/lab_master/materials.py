"""What everything is made of.  One row per substance: name in the finished file and the values of Blender's Principled BSDF that belong to it.
Paint and polymers are dielectrics (metallic 0, or a little for flake paint), bare metals are metallic 1; index of refraction, clear coat, sheen of fabric and foam,
light scattering in silicone and transmission of glass are set where the substance has them.  The colour stays with the part's script."""
import bpy

#  key: (name, {values})        ior, coat (weight, roughness), sheen (weight, roughness), sss (weight, depth in m), glass = transmission, base = colour of the bare substance (linear)
TABLE = {
    "H_Skull": ("鍛造スチール_槌目", dict(metal=.90, rough=.45, ior=1.8, base=(.66, .66, .58))),
    "H_SkullR": ("鍛造スチール_槌目_暗", dict(metal=.95, rough=.46, ior=2., base=(.24, .24, .20))),
    "H_CrownR": ("塗装スチール_オリーブグレー_暗", dict(metal=.35, rough=.44, ior=1.5, coat=(.12, .35))),
    "H_Chin": ("ポリマー_マゼンタ_顎", dict(metal=0., rough=.42, ior=1.5, coat=(.25, .3))),
    "H_MaskShell": ("ゴム_黒_つや消し", dict(metal=0., rough=.74, ior=1.52)),
    "H_Grime": ("ラベルの汚れ", dict(metal=0., rough=.8, ior=1.45)),
    "H_Crown": ("塗装スチール_オリーブグレー", dict(metal=.35, rough=.44, ior=1.5, coat=(.12, .35))),
    "H_BlueJaw": ("塗装スチール_濃紺_頬", dict(metal=.3, rough=.40, ior=1.5, coat=(.25, .24))),
    "H_Blue": ("塗装スチール_ブルーグレー", dict(metal=.35, rough=.44, ior=1.5, coat=(.18, .28))),
    "H_Cover": ("スチール_ベージュ_丸ぶた", dict(metal=1., rough=.42, ior=2.5, base=(.36, .31, .27))),
    "H_Pale": ("スチール_淡色", dict(metal=1., rough=.40, ior=2.5, base=(.30, .25, .225))),
    "H_Pleat": ("樹脂_ダークマゼンタ", dict(metal=0., rough=.44, ior=1.53, coat=(.15, .25))),
    "H_Pipe": ("ゴムホース_黒茶", dict(metal=0., rough=.62, ior=1.52)),
    "H_Rod": ("ストラップ_ダークスチール", dict(metal=.6, rough=.38, ior=1.5, base=(.016, .017, .019))),
    "H_Key": ("キートップ_白", dict(metal=0., rough=.40, ior=1.5, coat=(.2, .2), base=(.52, .52, .50))),
    "H_Console": ("サテン鋼_グレーグリーン", dict(metal=.90, rough=.46, ior=2.5, base=(.115, .130, .124))),
    "H_Bezel": ("液晶_枠の内壁", dict(metal=0., rough=.55, ior=1.5)),
    "H_Screen_Low": ("液晶ディスプレイ_下", dict(metal=0., rough=.16, ior=1.52)),
    "H_Screen_High": ("液晶ディスプレイ_上", dict(metal=0., rough=.16, ior=1.52)),
    "H_Cloth": ("内張り布_レッド", dict(metal=0., rough=.8, ior=1.5, sheen=(.2, .5))),
    "H_Lamp": ("ランプガラス_フロント", dict(metal=0., rough=.5, ior=1.5, coat=(.8, .07))),
    "H_LampFace": ("鋳造枠_暖灰", dict(metal=1., rough=.36, ior=2.5, base=(.085, .070, .066))),
    "H_LampCone": ("研磨スチール_すり鉢", dict(metal=1., rough=.18, ior=2.5)),
    "H_BoltLamp": ("ランプガラス_後頭部ボルト", dict(metal=0., rough=.35, ior=1.5, coat=(.8, .07))),
    "H_LampHot": ("発光ガラス_前灯_中心", dict(metal=0., rough=.5, ior=1.5, coat=(.8, .07))),
    "H_Teal": ("発光樹脂_ティール", dict(metal=0., rough=.4, ior=1.49)),
    "H_Bronze": ("ブロンズ_暗", dict(metal=1., rough=.32, ior=2.5, base=(.105, .050, .044))),
    "H_RedMid": ("ランプガラス_深赤", dict(metal=0., rough=.4, ior=1.5, coat=(.9, .06))),
    "H_SlitBack": ("スリット奥_暗赤", dict(metal=0., rough=.6, ior=1.45)),
    "H_SlotRim": ("塗装スチール_スリットふち", dict(metal=.4, rough=.35, ior=1.5)),
    "H_SlotFold": ("樹脂_受け皿の折り目", dict(metal=0., rough=.55, ior=1.45)),
    "H_BlueEye": ("塗装スチール_スレートネイビー_つや消し", dict(metal=.25, rough=.44, ior=1.5, coat=(.16, .28))),
    "H_BlueEdge": ("塗装スチール_ブルーグレー_面取り", dict(metal=.55, rough=.32, ior=1.5)),
    "H_BlueRim": ("塗装スチール_ブルーグレー_すり鉢", dict(metal=.45, rough=.30, ior=1.5, coat=(.2, .25))),
    "H_Cone": ("研磨スチール_緑がかり", dict(metal=1., rough=.36, ior=2.5, base=(.26, .32, .28))),
    "H_Purple": ("塗装スチール_パープル", dict(metal=0., rough=.56, ior=1.32, coat=(.05, .25))),
    "H_PurpleHex": ("滑り止め樹脂_パープル", dict(metal=0., rough=.55, ior=1.5)),
    "H_Gun": ("ガンメタル", dict(metal=1., rough=.42, ior=2.5, base=(.200, .172, .160))),
    "H_Dark": ("鋳造合金_ダーク", dict(metal=1., rough=.50, ior=2.5, base=(.050, .044, .043))),
    "H_Chrome": ("研磨スチール", dict(metal=1., rough=.30, ior=2.5)),
    "H_Ring": ("研磨スチール_暗", dict(metal=1., rough=.28, ior=2.5, base=(.20, .215, .205))),
    "H_Steel": ("引抜きスチール_明", dict(metal=1., rough=.36, ior=2.5, base=(.24, .26, .275))),
    "H_Rose": ("樹脂_ローズ", dict(metal=0., rough=.42, ior=1.53, coat=(.2, .25))),
    "H_Piping": ("縁取り布_ダークパープル", dict(metal=0., rough=.8, ior=1.35)),
    "H_LampMid": ("発光ガラス_前灯_中間", dict(metal=0., rough=.5, ior=1.5, coat=(.8, .07))),
    "H_Can": ("鋳造アルミ_艶消し黒塗装", dict(metal=0., rough=.70, ior=1.5)),
    "H_Foam": ("六角ウレタンフォーム", dict(metal=0., rough=.80, ior=1.28)),
    "H_Cushion": ("合成レザー", dict(metal=0., rough=.52, ior=1.5, sheen=(.12, .4))),
    "H_Braid": ("編み生地_黒", dict(metal=0., rough=.85, ior=1.4, sheen=(.10, .5))),
    "H_Rubber": ("ゴム_黒", dict(metal=0., rough=.42, ior=1.52)),
    "H_Black2": ("ゴム_黒_艶あり", dict(metal=0., rough=.36, ior=1.52, coat=(.2, .2))),
    "H_Navy": ("ゴム被覆_ネイビー", dict(metal=0., rough=.34, ior=1.52, coat=(.35, .2))),
    "H_HoseM": ("シリコンホース_マゼンタ", dict(metal=0., rough=.40, ior=1.41, sss=(.15, .003))),
    "H_HoseR": ("シリコンホース_レッド", dict(metal=0., rough=.40, ior=1.41, sss=(.15, .003))),
    "H_Magenta": ("樹脂_マゼンタ", dict(metal=0., rough=.42, ior=1.53, coat=(.2, .25))),
    "H_BlueTab": ("樹脂_ブルー", dict(metal=0., rough=.52, ior=1.35)),
    "H_Eye": ("ラッカー塗装ドーム_ネイビー", dict(metal=.30, rough=.42, ior=1.42, coat=(.16, .28))),
    "H_RedDim": ("ランプガラス_レッド", dict(metal=0., rough=.3, ior=1.5, coat=(1., .05))),
    "H_RedEye": ("発光樹脂_レッドアイ", dict(metal=0., rough=.8, ior=1.3)),
    "H_GreenDot": ("発光樹脂_グリーン_小灯", dict(metal=0., rough=.45, ior=1.49, coat=(.4, .12))),
    "H_Red": ("発光樹脂_レッド", dict(metal=0., rough=.4, ior=1.49, coat=(.7, .08))),
    "H_GreenEye": ("発光樹脂_グリーンアイ", dict(metal=0., rough=.45, ior=1.49, coat=(.35, .12))),
    "H_Green": ("発光樹脂_グリーン", dict(metal=0., rough=.6, ior=1.49)),
    "H_GreenDim": ("発光樹脂_グリーン_眼窩", dict(metal=0., rough=.5, ior=1.49)),
    "H_Pink": ("発光樹脂_ピンク", dict(metal=0., rough=.4, ior=1.49, coat=(.25, .2))),
    "H_Lip": ("発光樹脂_スリット内側", dict(metal=0., rough=.75, ior=1.4)),
    "H_Cord": ("編みコード_ピンク", dict(metal=0., rough=.55, ior=1.3)),
    "H_Label": ("印刷ラベル_汚れ", dict(metal=0., rough=.62, ior=1.5)),
    "H_Print": ("印刷_くすんだ白", dict(metal=0., rough=.55, ior=1.5)),
    "H_White": ("印刷_ホワイト", dict(metal=0., rough=.55, ior=1.5)),
    "H_Grey": ("印刷_グレー", dict(metal=0., rough=.5, ior=1.5)),
    "H_Black": ("開口部_黒", dict(metal=0., rough=.7, ior=1.45)),
    # frame, arms, hip unit
    "Shell_Black": ("マグネシウム_黒セラミックコート", dict(metal=0., rough=.34, ior=1.6, coat=(.5, .15))),
    "Black_Matt": ("PEEK樹脂_黒", dict(metal=0., rough=.60, ior=1.65)),
    "Titanium": ("チタン_ブラスト", dict(metal=1., rough=.32, ior=2.5)),
    "Gunmetal": ("アルミ_硬質アルマイト", dict(metal=1., rough=.36, ior=2.5)),
    "Violet_Anodised": ("アルミ_バイオレットアルマイト", dict(metal=1., rough=.30, ior=2.5)),
    "Steel": ("ばね鋼_研磨", dict(metal=1., rough=.16, ior=2.5)),
    "Carbon": ("カーボン_平織り_クリア塗装", dict(metal=0., rough=.42, ior=1.55, coat=(1., .05))),
    "Hose": ("シリコンホース_黒", dict(metal=0., rough=.46, ior=1.41, coat=(.15, .3))),
    "Tube": ("冷却チューブ_バイオレット", dict(metal=0., rough=.20, ior=1.41, coat=(.5, .08))),
    "Elastic": ("ゴムバンド_織り", dict(metal=0., rough=.78, ior=1.5, sheen=(.2, .5))),
    "Elastomer": ("TPUパッド", dict(metal=0., rough=.78, ior=1.5, sheen=(.06, .5))),
    "Lens_Black": ("コートレンズ", dict(metal=0., rough=.04, ior=1.52, coat=(1., .02))),
    "Clear": ("ホウケイ酸ガラス", dict(metal=0., rough=.02, ior=1.47, coat=(0., .03), glass=.96)),
    "Fluid": ("試料液_発光", dict(metal=0., rough=.06, ior=1.33)),
    "Glow": ("導光樹脂_バイオレット", dict(metal=0., rough=.3, ior=1.49)),
    "Glow_White": ("検査リングライト", dict(metal=0., rough=.3, ior=1.49)),
    "Mark": ("パッド印刷_グレー", dict(metal=0., rough=.5, ior=1.5)),
    # lab coat
    "Cloth": ("白衣_綿ポリ綾織り", dict(metal=0., rough=.82, ior=1.5, sheen=(.25, .5))),
    "Lining": ("白衣_裏地", dict(metal=0., rough=.42, ior=1.5, sheen=(.2, .35))),
    "Binding": ("白衣_バイアステープ", dict(metal=0., rough=.6, ior=1.5, sheen=(.1, .5))),
    "Thread": ("白衣_縫い糸", dict(metal=0., rough=.7, ior=1.5, sheen=(.15, .5))),
    "Snap": ("スナップボタン_スチール", dict(metal=1., rough=.26, ior=2.5)),
}


#  how a surface of each family breaks up the light.  round: rounding of its edges (m), smear: uneven gloss by handling, brush: fine lines of the machining, edge: gloss of a rubbed edge,
#  grain: tooth of the surface, wave: slow unevenness (orange peel of the paint, skin of a casting), rim: how sharply the wear is confined to the edge, soil: colour of what sits in the corners
FINISH = {
    "bare": dict(round=.0006, smear=.20, brush=.16, edge=-.08, grain=.10, wave=.10, rim=.030, soil=(.020, .013, .010)),
    "cast": dict(round=.0008, smear=.24, brush=.05, edge=-.08, grain=.20, wave=.35, rim=.034, soil=(.012, .009, .008)),
    "paint": dict(round=.0008, smear=.20, brush=0., edge=-.10, grain=.05, wave=.40, rim=.034, soil=(.010, .009, .010)),
    "rubber": dict(round=.0014, smear=.22, brush=0., edge=-.10, grain=.35, wave=.15, rim=.060, soil=(.010, .009, .009)),
    "plastic": dict(round=.0013, smear=.16, brush=0., edge=-.08, grain=.12, wave=.10, rim=.045, soil=(.010, .008, .010)),
    "print": dict(round=.0002, smear=.10, brush=0., edge=0., grain=.04, wave=0., rim=.045, soil=(.012, .011, .010)),
    "silicone": dict(round=.0013, smear=.14, brush=0., edge=0., grain=.05, wave=.12, rim=.055, soil=(.012, .008, .009)),
    "cloth": dict(round=.0013, smear=.10, brush=0., edge=0., grain=.45, wave=.10, rim=.055, soil=(.008, .007, .009)),
}
FAMILY = {"bare": "H_Console H_Chrome H_Ring H_Steel H_Cone H_LampCone H_Bronze H_Rod Gunmetal Titanium Violet_Anodised Steel", "cast": "H_Skull H_SkullR H_Gun H_Dark H_Pale H_Cover H_LampFace",
          "paint": "H_Blue H_BlueEye H_BlueJaw H_BlueRim H_BlueEdge H_SlotRim H_Crown H_CrownR H_Eye Shell_Black H_Purple", "print": "H_Grey H_White H_Print H_Label H_Grime Mark", "rubber": "H_Rubber H_MaskShell H_Can H_Pipe H_Black2 H_Navy Black_Matt Elastomer Hose",
          "silicone": "H_HoseM H_HoseR Tube", "cloth": "H_Foam H_Cushion H_Braid H_Piping H_Cloth H_Cord"}


def finish(name): return next((FINISH[f] for f, q in FAMILY.items() if name in q.split()), FINISH["plastic"])


def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def apply(m, key=None, textured=False):
    """Give a material the values of its substance.  textured: metal and roughness come from its pictures."""
    key = key or m.name.split(".")[0]
    if key not in TABLE: return False
    d, I = TABLE[key][1], bsdf(m).inputs; put = lambda n, v: setattr(I[n], "default_value", v)
    if "base" in d and not textured and not I["Base Color"].links: put("Base Color", (*d["base"], 1.))
    if not textured: put("Metallic", d["metal"]); put("Roughness", d["rough"])
    put("IOR", d["ior"]); w, r = d.get("coat", (0., .03)); put("Coat Weight", w); put("Coat Roughness", r); w, r = d.get("sheen", (0., .5)); put("Sheen Weight", w); put("Sheen Roughness", r)
    if "sss" in d: put("Subsurface Weight", d["sss"][0]); put("Subsurface Scale", d["sss"][1]); put("Subsurface Radius", (1., .35, .3))
    if "glass" in d: put("Transmission Weight", d["glass"]); put("Alpha", 1.)
    m["substance"] = TABLE[key][0]; return True


def title(prefix=""):
    """Readable names in the finished file."""
    for m in bpy.data.materials:
        k = m.name.split(".")[0]
        if k in TABLE: m.name = prefix + TABLE[k][0]

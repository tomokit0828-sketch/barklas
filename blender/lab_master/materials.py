"""What everything is made of.  One row per substance: name in the finished file and the values of Blender's Principled BSDF that belong to it.
Paint and polymers are dielectrics (metallic 0, or a little for flake paint), bare metals are metallic 1; index of refraction, clear coat, sheen of fabric and foam,
light scattering in silicone and transmission of glass are set where the substance has them.  The colour stays with the part's script."""
import bpy

#  key: (name, {values})        ior, coat (weight, roughness), sheen (weight, roughness), sss (weight, depth in m), glass = transmission
TABLE = {
    "H_Skull": ("鍛造スチール_槌目", dict(metal=.55, rough=.74, ior=1.7)),
    "H_SkullR": ("鍛造スチール_槌目_暗", dict(metal=.85, rough=.46, ior=2.0)),
    "H_CrownR": ("塗装スチール_オリーブグレー_暗", dict(metal=.35, rough=.44, ior=1.5, coat=(.12, .35))),
    "H_Chin": ("ポリマー_マゼンタ_顎", dict(metal=0., rough=.42, ior=1.5, coat=(.25, .3))),
    "H_MaskShell": ("ゴム_黒_つや消し", dict(metal=0., rough=.74, ior=1.52)),
    "H_Grime": ("ラベルの汚れ", dict(metal=0., rough=.8, ior=1.45)),
    "H_Crown": ("塗装スチール_オリーブグレー", dict(metal=.35, rough=.44, ior=1.5, coat=(.12, .35))),
    "H_BlueJaw": ("塗装スチール_濃紺_頬", dict(metal=.35, rough=.42, ior=1.5, coat=(.12, .3))),
    "H_Blue": ("塗装スチール_ブルーグレー", dict(metal=.45, rough=.45, ior=1.5, coat=(.14, .30))),
    "H_Cover": ("スチール_ベージュ_丸ぶた", dict(metal=.5, rough=.5, ior=1.8)),
    "H_Pale": ("スチール_淡色", dict(metal=.8, rough=.46, ior=2.5)),
    "H_Pleat": ("樹脂_ダークマゼンタ", dict(metal=0., rough=.44, ior=1.53, coat=(.15, .25))),
    "H_Pipe": ("ゴムホース_黒茶", dict(metal=0., rough=.62, ior=1.52)),
    "H_Rod": ("ストラップ_ダークスチール", dict(metal=.4, rough=.44, ior=1.5)),
    "H_Key": ("キートップ_白", dict(metal=0., rough=.34, ior=1.5, coat=(.2, .2))),
    "H_Cloth": ("内張り布_レッド", dict(metal=0., rough=.8, ior=1.5, sheen=(.2, .5))),
    "H_Lamp": ("ランプガラス_フロント", dict(metal=0., rough=.7, ior=1.4)),
    "H_LampFace": ("鋳造枠_暖灰", dict(metal=.4, rough=.5, ior=1.5)),
    "H_LampCone": ("研磨スチール_すり鉢", dict(metal=.95, rough=.22, ior=2.2)),
    "H_LampHot": ("発光ガラス_前灯_中心", dict(metal=0., rough=.75, ior=1.5)),
    "H_Teal": ("発光樹脂_ティール", dict(metal=0., rough=.4, ior=1.49)),
    "H_Bronze": ("ブロンズ_暗", dict(metal=.85, rough=.40, ior=1.6)),
    "H_RedMid": ("ランプガラス_深赤", dict(metal=0., rough=.65, ior=1.2)),
    "H_SlitBack": ("スリット奥_暗赤", dict(metal=0., rough=.6, ior=1.45)),
    "H_SlotRim": ("塗装スチール_スリットふち", dict(metal=.4, rough=.35, ior=1.5)),
    "H_SlotFold": ("樹脂_受け皿の折り目", dict(metal=0., rough=.55, ior=1.45)),
    "H_BlueEye": ("塗装スチール_スレートネイビー_つや消し", dict(metal=.30, rough=.47, ior=1.5)),
    "H_BlueEdge": ("塗装スチール_ブルーグレー_面取り", dict(metal=.55, rough=.32, ior=1.5)),
    "H_BlueRim": ("塗装スチール_ブルーグレー_すり鉢", dict(metal=.45, rough=.30, ior=1.5, coat=(.2, .25))),
    "H_Cone": ("研磨スチール_緑がかり", dict(metal=.75, rough=.62, ior=1.8)),
    "H_Purple": ("塗装スチール_パープル", dict(metal=0., rough=.66, ior=1.24)),
    "H_PurpleHex": ("滑り止め樹脂_パープル", dict(metal=0., rough=.52, ior=1.53)),
    "H_Gun": ("ガンメタル", dict(metal=1., rough=.36, ior=2.5)),
    "H_Dark": ("鋳造合金_ダーク", dict(metal=.9, rough=.44, ior=2.5)),
    "H_Chrome": ("研磨スチール", dict(metal=.9, rough=.48, ior=2.5)),
    "H_Ring": ("研磨スチール_暗", dict(metal=1., rough=.30, ior=2.4)),
    "H_Steel": ("引抜きスチール_明", dict(metal=1., rough=.48, ior=2.5)),
    "H_Rose": ("樹脂_ローズ", dict(metal=0., rough=.42, ior=1.53, coat=(.2, .25))),
    "H_Piping": ("縁取り布_ダークパープル", dict(metal=0., rough=.8, ior=1.35)),
    "H_LampMid": ("発光ガラス_前灯_中間", dict(metal=0., rough=.7, ior=1.5)),
    "H_Can": ("鋳造アルミ_艶消し黒塗装", dict(metal=0., rough=.62, ior=1.5)),
    "H_Foam": ("六角ウレタンフォーム", dict(metal=0., rough=.80, ior=1.28)),
    "H_Cushion": ("合成レザー", dict(metal=0., rough=.52, ior=1.5, sheen=(.12, .4))),
    "H_Braid": ("編み生地_黒", dict(metal=0., rough=.85, ior=1.4, sheen=(.10, .5))),
    "H_Rubber": ("ゴム_黒", dict(metal=0., rough=.42, ior=1.52)),
    "H_Black2": ("ゴム_黒_艶あり", dict(metal=0., rough=.36, ior=1.52, coat=(.2, .2))),
    "H_Navy": ("ゴム被覆_ネイビー", dict(metal=0., rough=.34, ior=1.52, coat=(.35, .2))),
    "H_HoseM": ("シリコンホース_マゼンタ", dict(metal=0., rough=.50, ior=1.27, sss=(.12, .003))),
    "H_HoseR": ("シリコンホース_レッド", dict(metal=0., rough=.50, ior=1.27, sss=(.12, .003))),
    "H_Magenta": ("樹脂_マゼンタ", dict(metal=0., rough=.42, ior=1.53, coat=(.2, .25))),
    "H_BlueTab": ("樹脂_ブルー", dict(metal=0., rough=.62, ior=1.28)),
    "H_Eye": ("ラッカー塗装ドーム_ネイビー", dict(metal=.30, rough=.50, ior=1.4, coat=(.08, .45))),
    "H_RedDim": ("ランプガラス_レッド", dict(metal=0., rough=.30, ior=1.45, coat=(.30, .20))),
    "H_RedEye": ("発光樹脂_レッドアイ", dict(metal=0., rough=.8, ior=1.3)),
    "H_GreenDot": ("発光樹脂_グリーン_小灯", dict(metal=0., rough=.6, ior=1.49)),
    "H_Red": ("発光樹脂_レッド", dict(metal=0., rough=.5, ior=1.49)),
    "H_GreenEye": ("発光樹脂_グリーンアイ", dict(metal=0., rough=.55, ior=1.49)),
    "H_Green": ("発光樹脂_グリーン", dict(metal=0., rough=.6, ior=1.49)),
    "H_GreenDim": ("発光樹脂_グリーン_眼窩", dict(metal=0., rough=.5, ior=1.49)),
    "H_Pink": ("発光樹脂_ピンク", dict(metal=0., rough=.4, ior=1.49)),
    "H_Lip": ("発光樹脂_スリット内側", dict(metal=0., rough=.75, ior=1.4)),
    "H_Cord": ("編みコード_ピンク", dict(metal=0., rough=.6, ior=1.45, sheen=(.05, .4))),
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


def bsdf(m): return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def apply(m, key=None, textured=False):
    """Give a material the values of its substance.  textured: metal and roughness come from its pictures."""
    key = key or m.name.split(".")[0]
    if key not in TABLE: return False
    d, I = TABLE[key][1], bsdf(m).inputs; put = lambda n, v: setattr(I[n], "default_value", v)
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

"""ラックの靴を「別々の材質を試した跡」にする。

これまでは成長の斑 (黒いノイズ) を一律に掛けていたので、どれも同じ汚れ方に見えた。
一足ずつ別の仕上げに差し替える。配色は白・灰・黒・紫と金属だけに留める。

  0 つや消しの黒    1 半つやの灰    2 鏡面のクローム   3 陽極酸化の紫
  4 真珠の白        5 炭素織りの艶  6 梨地の金属       7 つや消しの白
"""
import bpy, sys

TRIAL = [
    ('つや消しの黒',  (0.010, 0.010, 0.012, 1), 0.00, 0.70, 0.00, 0.00, 0.92),
    ('炭素織りの艶',  (0.022, 0.022, 0.026, 1), 0.30, 0.10, 1.00, 0.05, 0.90),
    ('鏡面のクローム',(0.62, 0.63, 0.66, 1),    1.00, 0.06, 0.00, 0.00, 0.95),
    ('陽極酸化の紫',  (0.12, 0.07, 0.55, 1),    0.90, 0.18, 0.00, 0.00, 0.90),
    ('半つやの灰',    (0.17, 0.17, 0.18, 1),    0.00, 0.40, 0.00, 0.00, 0.80),
    ('梨地の金属',    (0.34, 0.34, 0.36, 1),    1.00, 0.50, 0.00, 0.00, 0.90),
    ('真珠の白',      (0.82, 0.82, 0.84, 1),    0.10, 0.22, 1.00, 0.08, 0.60),
    ('つや消しの白',  (0.76, 0.76, 0.77, 1),    0.00, 0.85, 0.00, 0.00, 0.70),
]

def principled(nt):
    return next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)

def drop_mottle(nt, b):
    """Base Color へ入っている継ぎ足しの Mix を外す。
    ・成長の斑  : 係数が MapRange から来ていて、寄せ先が黒
    ・前回の試作: 係数が定数 (一度掛けた仕上げ)
    スウッシュを紫にする Mix は係数が MapRange、寄せ先が紫なので残る。"""
    bc = b.inputs['Base Color']
    for _ in range(8):
        if not bc.links:
            return
        src = bc.links[0].from_node
        if src.type != 'MIX':
            return
        tgt = src.inputs[7]
        v = tuple(tgt.default_value)[:3] if hasattr(tgt.default_value, '__len__') else None
        linked_fac = bool(src.inputs[0].links)
        mottle = linked_fac and v and max(v) <= 0.02
        prev = not linked_fac
        if not (mottle or prev):
            return
        if not src.inputs[6].links:
            nt.nodes.remove(src)
            return
        up = src.inputs[6].links[0].from_socket
        nt.nodes.remove(src)
        nt.links.new(up, bc)

def apply(nt, b, t):
    name, col, met, rough, coat, coat_r, f = t
    drop_mottle(nt, b)
    bc = b.inputs['Base Color']
    if bc.links:                            # 画像がつながっているときは、その上へ混ぜる
        up = bc.links[0].from_socket
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        mx.inputs[0].default_value = f
        nt.links.new(up, mx.inputs[6])
        mx.inputs[7].default_value = col
        nt.links.new(mx.outputs[2], bc)
    else:
        bc.default_value = col
    for k, v in (('Metallic', met), ('Roughness', rough),
                 ('Coat Weight', coat), ('Coat Roughness', coat_r)):
        if k in b.inputs and not b.inputs[k].links:
            b.inputs[k].default_value = v

def main(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    shoes = sorted((o for o in bpy.data.objects
                    if o.type == 'MESH' and o.name.startswith('Dunk_')
                    and o.name != 'Dunk_on_stage'), key=lambda o: o.name)
    print('棚の靴', len(shoes))
    for i, o in enumerate(shoes):
        t = TRIAL[(i * 3 + i // 8) % len(TRIAL)]       # 隣り合う靴が同じ仕上げにならない並べ方
        me = o.data
        for j, m in enumerate(list(me.materials)):
            if not m or not m.node_tree:
                continue
            c = m.copy()                               # 靴ごとに持たせる。共有のままだと全部変わる
            b = principled(c.node_tree)
            if b:
                apply(c.node_tree, b, t)
            me.materials[j] = c
        print('%-10s %s' % (o.name, t[0]))
    bpy.ops.wm.save_mainfile(filepath=path)
    print('保存', path)

main(sys.argv[-1])

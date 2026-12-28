"""操作席 (コックピット型チェア)。素材は利用者提供なのでリポジトリには含めない (環境変数 CHAIR に .blend)。

  素材の構成 — 01_Base 台座 / 02_Tilt_Chassis 傾斜台 / 02b_Actuators 電動シリンダ /
    03_Seat 座面 / 04_Swoosh_Blades 側板 / 05_Foot_Pods フットレスト / 06_Arch 支柱 /
    07_Monitors 表示器 / 08_PC_Case 計算機 / 09_Arms_Desk アーム・卓。
  99_Studio (撮影用の床と照明) と Body_CloneX (搭乗者) は読み込まない。
    前者はラボの床と二重になり、後者は「人は映さない」という決めごとに反する。
  素材は 1 m 単位で作られており、そのままの寸法で置く (全体 1.68 x 2.31 x 2.26 m)。
  正面は -Y 側 (フットレストと表示器がある側)。"""
import os,bpy,math
from mathutils import Matrix,Vector
from hydra import *
SKIP=('99_Studio','Body_CloneX')
def install(coll,M=None,name='Cockpit'):
    path=os.environ.get('CHAIR')
    if not path or not os.path.exists(path): return None
    with bpy.data.libraries.load(path,link=False) as (a,b):
        b.collections=[c for c in a.collections if c not in SKIP]
    g=bpy.data.collections.new(name); coll.children.link(g)
    for c in b.collections: g.children.link(c)
    if M is not None:
        objs=[o for c in b.collections for o in c.objects]; S=set(objs)
        for o in objs:                                  # 親が一緒に来なかったものだけを動かす (子は親に従う)
            if o.parent not in S: o.matrix_basis=M@o.matrix_basis
    bpy.context.view_layer.update()
    return g
def place(coll):
    """西側の通路。炉と組紐機のある室内側 (+X) を向かせる"""
    return install(coll,Matrix.Translation((-2.30,-1.00,0))@Matrix.Rotation(math.radians(90),4,'Z'))

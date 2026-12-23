# 腕時計 3D モデル (Blender)

| ファイル | 内容 |
|---|---|
| `watch.blend` | 本体。部品ごとに別オブジェクト、マテリアル・照明・カメラ4台込み (1 unit = 1 mm) |
| `watch.glb` | Web / AR 用 (実寸 m、文字盤テクスチャ埋め込み) |
| `renders/` | レンダリング画像 (`Photo1`〜`3` は参考写真と同じアングル) |
| `build_watch.py`, `studio.py`, `cameras.json` | モデルを再生成する Python |
| `make_dial.js` | 文字盤テクスチャの生成 (Playwright) |
| `render.py` | レンダリング |

再生成: `pip install bpy scipy` (Blender 5.3 で確認) → `node make_dial.js && python build_watch.py && python render.py renders 160`

寸法は写真からの推定値 (開口部の幅を約 33 mm と仮定)。

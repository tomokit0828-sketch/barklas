# 画面付きネックレス 3D モデル (Blender)

| ファイル | 内容 |
|---|---|
| `necklace.blend` | 本体。部品ごとに別オブジェクト、マテリアル・照明・カメラ込み (1 unit = 1 mm) |
| `necklace.glb` | Web / AR 用 (実寸 m) |
| `viewer.html` | 画面の縞が動き、手持ちの画像も映せる 3D ビューア (1ファイル完結、オフライン可) |
| `viewer_src/` | ビューアのソース |
| `renders/` | レンダリング画像 (`Photo` は参考写真と同じアングル) |
| `build_necklace.py`, `studio.py`, `render.py`, `cord_trace.json` | モデルの再生成とレンダリング (`cord_trace.json` は写真から取ったコードの中心線, px) |

再生成: `pip install bpy scipy pillow` → `python build_necklace.py && python render.py renders 64`

## スクリーンの絵を変える

- **ビューア**: 「画像を映す」で選ぶ (端末の中だけで処理)。
- **Blender**: マテリアル `Screen` の画像テクスチャを差し替える。縦横比は 125 : 119。

## 写真から推定した部分

写真は正面の1枚だけなので、次は推定: 実寸 (1 px = 0.14 mm、輪の幅 約 150 mm と仮定)、厚み (約 9 mm)、裏面、両肩の反り、左の側面ボタンと右の側面の窓の形。

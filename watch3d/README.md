# 腕時計 3D モデル (Blender)

| ファイル | 内容 |
|---|---|
| `watch.blend` | 本体。部品ごとに別オブジェクト、マテリアル・照明・カメラ4台込み (1 unit = 1 mm) |
| `watch.glb` | Web / AR 用 (実寸 m、文字盤テクスチャと針のアニメーション入り) |
| `viewer.html` | 針が現在時刻で動く 3D ビューア (1ファイル完結、オフライン可) |
| `viewer_src/` | ビューアのソース |
| `renders/` | レンダリング画像 (`Photo1`〜`3` は参考写真と同じアングル) |
| `build_watch.py`, `studio.py`, `cameras.json` | モデルを再生成する Python |
| `make_dial.js` | 文字盤テクスチャの生成 (Playwright) |
| `render.py` | レンダリング |

再生成: `pip install bpy scipy` (Blender 5.3 で確認) → `node make_dial.js && python build_watch.py && python render.py renders 160`

寸法は写真からの推定値 (開口部の幅を約 33 mm と仮定)。

## 針を動かす

- **Blender**: `Watch` を選び、オブジェクトプロパティ → カスタムプロパティの `time` を変える (10.5 = 10:30)。長針と短針が連動する。
  再生 (Space) すると 30 秒で 12 時間進む。`mode_angle` はサブダイヤルの針の角度。
- **glb**: アニメーション `Hands_12h` (30 秒ループ)。自分で動かす場合は `Hand_Hour` / `Hand_Minute` の Y 回転を
  `-(7.77° + 時刻の角度)` にする (文字盤が 7.77° 傾いているため)。

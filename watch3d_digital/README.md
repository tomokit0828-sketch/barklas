# デジタル腕時計 3D モデル (紫、Blender)

| ファイル | 内容 |
|---|---|
| `watch_digital.blend` | 本体。部品ごとに別オブジェクト、マテリアル・照明・カメラ込み (1 unit = 1 mm) |
| `watch_digital.glb` | Web / AR 用 (実寸 m)。60秒の時計アニメーション `Clock_60s` 入り |
| `viewer.html` | 液晶が現在時刻で動く 3D ビューア (1ファイル完結、オフライン可) |
| `viewer_src/` | ビューアのソース |
| `renders/` | レンダリング画像 (`Photo1`, `Photo2` は参考写真と近いアングル) |
| `build_digital.py`, `studio.py`, `cameras.json`, `render.py` | モデルの再生成とレンダリング |
| `fonts/Michroma.ttf` | ベゼルの印刷に使う書体 (SIL OFL 1.1、`fonts/OFL.txt`) |

再生成: `pip install bpy scipy pillow` → `python build_digital.py && python render.py renders 64`

## 時刻を変える

- **Blender**: `Watch` を選び、オブジェクトプロパティ → カスタムプロパティの `time` (16.5 = 16:30)。再生 (Space) で実時間どおりに進む。`speed` で速さを変えられる (60 = 1秒で1分)。
- **glb**: `Digit_<桁>_<数字>` の scale (0 / 1) で表示を切り替える。桁は H1 H2 : M1 M2 と秒の S1 S2。

数字は、中心 (1.09, 43.87) mm の扇に沿って並ぶ (写真から実測、誤差 約 0.1 mm)。`build_digital.py` と `viewer_src/main.js` の `FX, FY, fr, SLOT` は同じ値にする。

## 写真から推定した部分

寸法 (本体幅 約 42 mm と仮定)、裏ぶた、ベルトの尾錠と裏側、本体の厚み。側面ボタンの刻印は写真で読めないため入れていない。

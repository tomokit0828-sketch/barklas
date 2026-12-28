# PERPETUUS — 見て回れるページ

ラボを一枚のページで見せる。三つの様式を一つにまとめてある。

| 様式 | 中身 | 作り方 |
|---|---|---|
| 見回す | 全天球 14 地点 (2560x1280) | `pano3.sh` → `strip.py` を地点ごと・短冊ごとに別過程で回す |
| 歩く | 実寸の立体 (glTF) | `save_src.py` → `walk3.py` → gltf-transform (prune/dedup/weld/simplify/webp/meshopt) |
| 物を見る | 12 件 x 24 方向、うち 2 件は分解図 | `parts.sh` → `part1.py` |

`tour.json` に地点・連絡・品目と、その説明文 (仕様表と出典) が入っている。
`index.html` / `app.js` / `style.css` が見せ側。three.js は外部 CDN ではなく同梱する。

## 単位系の約束
Blender は Z 上向き、glTF は Y 上向きで書き出す (`export_yup=True`)。
したがって three 側の座標は **x = blender x、z = -blender y**。
全天球の方は別の対応を使うので `toWalk` と `toThree` を取り違えないこと。

## 気をつける点
- 間引きは 1 物体 4,000 面・最低比率 8 % まで。これより強いと機械が破片になる
- gltf-transform の `simplify --ratio 0.005` は使わない (容量はほとんど変わらないのに形が壊れる)
- 動作つきの glTF 書き出しは一時間かかっても終わらない。`export_animations=False` で出す
- 全天球は一枚を縦の短冊に割り、短冊ごとに別過程で焼く (記憶容量 15 GB のため)

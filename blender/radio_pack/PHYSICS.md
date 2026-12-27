# 物理で動く仕組みと素材

動きは `physics.py` の式から計算し、`mechanisms.py` / `motion.py` がキーフレームにする。`python physics.py` で数値の表示と自己検証ができる。
流体は粒子シミュレーションではなく、**解析式で形と動きを決めたもの**。

## 仕組み

| 仕組み | 使っている法則 | 計算結果 |
|---|---|---|
| VOID カプセルの渦 | 剛体回転する液面 z = ω²r²/2g(体積保存) | 180 rpm で深さ 7.0 mm |
| ガラス際の液面 | 表面張力(毛管長 √(σ/ρg)) | 毛管長 2.3 mm、壁で 2.6 mm 上昇 |
| 引き出し時・歩行時の揺れ | 円筒容器の 1 次スロッシング+壁面摩擦の減衰。引き出しの実際の加速度で駆動 | 4.83 Hz、減衰比 0.11、壁で最大 3.6 mm |
| 泡 | 終端速度(Schiller–Naumann 抗力)と、渦の中心へ寄る力 | 直径 3.4 mm、3.2 cm/s |
| 小カプセル 3 個 | 重力。回転中も液面は常に水平 | 水平からのずれ 0.00°(`level_check.py`) |
| U 字管圧力計 | 液柱の運動方程式+Poiseuille 摩擦。膜カバーの上下セルの圧力差を表示 | ±294 Pa で ±15.5 mm |
| 膜カバー | 空気量の保存。上のセルから出た分だけ下が膨らむ | 上 ±6 %、下は体積比で逆位相 |
| 荷重サスペンション | 足元から揺すられるばね・ダンパを時間積分。速さに合わせて硬さが変わる(k = EA/L) | 定速 ±4.2 cm、加減速時は最大 4.9 cm |
| 折り返し滑車 | 均一に伸びるゴムのうち、滑車より先の割合だけ回る | `physics.py` の `walk()` |

液体はグリセリン 90 % 水溶液(20 °C: 密度 1235 kg/m³、粘度 0.219 Pa·s、表面張力 0.064 N/m、屈折率 1.458)、量は約 105 mL。色は光の通る距離で濃くなる吸収(Beer–Lambert)で表現。

## スイッチの役割
対応表は `switches.py` の 1 か所だけで、名札・動き・ランプ・画面がすべてここから作られる。`python switch_check.py radio_pack.blend` で「操作が先、動作が後」を全フレーム確認できる。

| 操作部 | 名札 | 役割 |
|---|---|---|
| 横並びスイッチ | ANT / FIN / TILT / VIAL | アンテナの上げ下げ / 放熱フィンを開く / 画面を傾ける / 液体カプセルの引き出し |
| レバー | SUSP | サスペンションの固定と可変。歩行クリップでだけ上がり、背面のロックレバーも同時に外れる |
| レバー | AIR | 膜カバーの空気ポンプ。U 字管の液面も一緒に動き、切ると止まる |
| レバー | LENS / FEED | レンズの前後 / 小カプセルのポンプ |
| 四角ボタン | TEL / GRIP | 受話器の留め具を外す / 持ち手の留め具を外す |
| 画面下のキー | HOME / LOAD / PACE / FLUID | ロゴ / 重さと左右の偏り / 歩く速さとゴムの硬さ / 攪拌の回転数とカバーの空気圧 |
| ランプ | ANT / FIN / TILT / VIAL | その部分が収納位置から出ている間、点灯 |
| ランプ | WEAR OK | すべて収納され、背負える状態のときだけ点灯 |

画面の数値は `ergo_check.py` と `physics.py` の計算結果を描いた固定の絵で、実時間の計測値ではない。

## 仮定と簡略化
- 接触角 20°、攪拌 180 rpm、歩行時の前後加速度 1.5 m/s²、歩調と速さの関係、空気圧 ±294 Paは仮定値。
- 液体全体が一様に回る理想化。実際の攪拌子では中心付近だけが速く回る。揺れは 1 次モードのみ、振幅が小さい範囲の式。
- 小カプセルは回転が遅い(8 秒で 1 周)ので、揺れと遠心力を無視して水平とした。
- 泡は剛体球として扱い、泡どうしの影響は無視。
- 膜の体積は「厚み方向に一様に膨らむ」近似。
- GLB では屈折と吸収を半透明の色で代用しているため、液体は Blender の描画より簡素に見える。

## 素材(紫テーマ)
Blender のマテリアルと GLB の `extras` に素材名・仕上げ・密度を保存。値は一般的な代表値で、特定メーカー品の測定値ではない。

| マテリアル | 素材 | 仕上げ | 密度 kg/m³ | 屈折率 |
|---|---|---|---|---|
| `Paint_Body` | Aluminium 6061-T6 | bead-blasted, violet anodised | 2700 | — |
| `Metal_Dark` | Aluminium 6061-T6 | black hard-anodised | 2700 | — |
| `Metal_Box` | Aluminium 5052-H32 sheet | black anodised | 2680 | — |
| `Metal_Fin` | Aluminium 6063-T5 extrusion | black anodised | 2700 | — |
| `Metal_Tube` | Aluminium 7075-T6 tube | black anodised | 2810 | — |
| `Metal_Bright` | Stainless steel 304 | brushed | 8000 | — |
| `Chrome` | Stainless steel 316L | mirror polished | 8000 | — |
| `Steel` | Spring steel | ground | 7850 | — |
| `Brass` | Brass CuZn37 | violet lacquer | 8440 | — |
| `Carbon` | Carbon fibre / epoxy, 3K 2x2 twill | clear gloss | 1550 | 1.55 |
| `Glass` | Borosilicate glass 3.3 | fire polished | 2230 | 1.473 |
| `Liquid` | Glycerol 90 % / water 10 %, violet dye | 20 C | 1235 | 1.458 |
| `Liquid_Dark` | Glycerol 90 % / water 10 %, concentrated dye | 20 C | 1235 | 1.458 |
| `Water` | Water, violet dye | 20 C | 998 | 1.333 |
| `Bubble` | Air | bubble in glycerol | 1.2 | 1/1.458 |
| `PTFE` | PTFE | moulded, white | 2200 | 1.35 |
| `Membrane` | TPU film, 0.8 mm | frosted, RF-welded | 1200 | 1.5 |
| `Bone` | Polycarbonate | violet, edge-lit | 1200 | 1.585 |
| `Hub` | POM (acetal) | moulded, violet | 1410 | 1.48 |
| `Black` | PA66-GF30 | moulded, black | 1370 | 1.53 |
| `White_Plastic` | ASA | moulded | 1070 | 1.52 |
| `Red_Plastic` | ABS | moulded, violet | 1050 | 1.54 |
| `Blue_Plastic` | ABS | moulded, white | 1050 | 1.54 |
| `Thread_Dim` | Bonded nylon thread, Tex 70 | dull violet | 1140 | 1.53 |
| `PE_Sheet` | Polyethylene sheet, 1.5 mm | moulded, black-violet | 950 | 1.51 |
| `Rubber` | EPDM rubber | moulded | 1150 | 1.52 |
| `Rubber_Soft` | Silicone rubber, 50 Shore A | matt | 1130 | 1.41 |
| `Hose_Violet` | Polyurethane hose | extruded, violet | 1200 | 1.5 |
| `Canvas` | Cordura 500D nylon 6,6 ripstop | PU backed | 1140 | 1.53 |
| `Canvas_Strap` | Nylon 6,6 webbing | woven, violet | 1140 | 1.53 |
| `Leather_Grip` | Microfibre synthetic leather | embossed | 1100 | 1.5 |
| `Leather_Strap` | Microfibre synthetic leather | embossed | 1100 | 1.5 |
| `Piping` | TPU-coated cord | satin | 1200 | 1.5 |
| `Thread` | Bonded nylon thread, Tex 70 | — | 1140 | 1.53 |
| `Ink` | Ceramic glass ink | fired, white | — | 1.52 |
| `Screen_Map` | Aluminosilicate cover glass on OLED | polished | 2450 | 1.51 |
| `Lens_Glass` | Optical glass N-BK7 | coated | 2510 | 1.517 |

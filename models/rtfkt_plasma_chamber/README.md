# RTFKT Industry — 球形マルチポート・プラズマチャンバ SPC-1000

参考画像7点の意匠を「実在しうる装置」として逆算し、1台に統合した Blender モデル。
用途は **炭素繊維成長炉**(プラズマCVD)。アセチレンをプラズマで分解し、中に置いた Dunk の表面へ炭素繊維を直接生やして、縫い目のない黒いアッパーを作る。余った繊維は側面の口から引き出してボビンに巻く。

| 工程 | 場所 | 設備 |
|---|---|---|
| 0 原料 | 北壁 | C2H2 / NH3 / H2 / Ar のボンベ、流量盤、ガス管 |
| 1 LOAD | 装置の手前 | 上半球を開けて靴を台に載せる |
| 2 GROWTH | 球の中心 | ガス環、頂部ICP + ECR 4基、靴を載せる台 |
| 3 DRAW | 装置の右 | 差動排気の引出し口 → 巻取機、成長長さの表示器、ボビン架台 |
| 4 INSPECT | 南西 | 完成品の棚(白=未処理 / 黒=成長済み)、検査机のブラウン管、記録ボード |
| 排気 | 西壁 | 未反応ガスと飛散繊維を捕集する塔 |

映像の物語もこの用途から来ている。記録ボードでは36時間目に原料を止めたのに、長さだけが伸び続けている。

| ファイル | 内容 |
|---|---|
| `rtfkt_plasma_chamber.blend` | 本体。1 BU = 1 m の実寸、コレクション別、開閉アニメ(1–150f) |
| `rtfkt_experiment.blend` | 稼働実験シーン(容器カットモデル、プラズマ点火アニメ 1–96f、無人の実験棟) |
| `rtfkt_plasma_chamber.glb` | Web / AR 用(約87万三角形、非圧縮) |
| `renders/` | 静止画、開閉動画、寸法・断面シート |
| `src/` | 生成スクリプト一式(寸法は `build.py` 冒頭の変数) |

## 参考画像 → 工学的な解釈
| 参考の意匠 | 採用した機能 |
|---|---|
| 球体+放射状ポッド | 全ポート軸が球心を向く。溶接継手が平面の円になり製作しやすく、全機器が同じ試料を狙える |
| 10本の配置 | 正20面体の頂点。上下極を除く10方向(±26.565°)なので分割面を避けられる |
| 側面の円筒 | 1基を繊維の引出し口に変更。3段の差動排気シールで真空を保ったまま大気側へ出す |
| サッカーボール状の外装 | 切頂20面体パネル20枚を赤道で分割した着脱カバー。上段の六角孔は通気用 |
| 六角タイル球 | ECRプラズマ源の放熱タイル(162面分割)。正面だけ観測窓 |
| 稲妻の円筒(実際のICP放電に合わせ、稲妻でなく拡散した発光で表現) | 石英管+銅コイルのICPプラズマ源。荷重は管ではなくタイロッドとケージが受ける |
| ハンドル付きの円筒 | 手動直線導入機2台。ロッドを試料ステージ脇まで差し込む |
| 円筒モニタと警告縞 | 発光/X線モニタ |
| リング状フレーム | 放電管の保護ケージ兼、上半球の吊りフレーム |
| 分割球+天井吊り | 赤道フランジで分割し、マストで350 mm上昇→100°旋回 |
| ばね+トラス台座 | 5点ばね除振。中央はゲート弁とターボ分子ポンプ |
| ケーブル類 | 上半球の配線はすべてアーム経由。**分割面をまたぐ配線がない**ので外さず開けられる |

## 配色
白・グラファイト・シルバーの無彩色。色はロゴの紫とプラズマ光、非常停止ボタンの赤だけ。

ロゴ下の「Industry」は Anybody(最大幅・極太、SIL OFL)。RTFKTの字形に近い拡張幅サンセリフ。

## 実写寄りの表現 (`src/real.py`)
- 塗装: 粉体塗装の細かな凹凸、角の塗装はげ、隙間の汚れ、上面のほこり
- 金属: 研磨目、手の跡のような粗さムラ、角の丸み
- 実験棟: ひび・目地・擦れ跡のある床、鉄骨、ダクト、ケーブルラック、計器ラック、ボンベ、作業台、粗引きポンプ(排気ホースでターボ分子ポンプに接続)
- 撮影: 目線の高さ、被写界深度、AgX、弱い光のにじみ・周辺減光・粒状感

靴とスキンバイアル以外は、すべて手続きシェーダーとモデリングで作成。`.glb` には手続きシェーダーを書き出せないため、基本の色と質感だけが入る。

## 実験シーケンス (`src/experiment.py`)
頂部ICP源の点火 → ECR源のプラズマを順に投入 → 球心の試料に集束 → 照射を維持。
無人の遠隔運転を想定。ビーム状の光は見やすくした演出で、プラズマの物理計算ではない。

## ファウンドフッテージ (`src/found.py`) — 最新版
1つの出来事を3台のカメラで写した48.5秒。人・眼・流血は映らない。終わりは手持ちカメラの途中で切れる。

| カメラ | 特徴 |
|---|---|
| A 手持ち | 手の慣性・震え・歩行の衝撃を計算したぶれ。自動露出とピントは遅れて追う |
| B 監視 | 毎秒10コマ、暗くなると赤外線の白黒。**音声なし** |
| C 三脚 | 固定。塊に押されて倒れる |

物理演算 (`src/phys.py`):
- 繊維: 塊330本、跡46本、立ち姿260本、足元72本を位置ベース動力学で計算(重力・伸び・曲げ・床と装置への接触・摩擦)。塊と立ち姿の芯は決めた道筋へ引く力で動かし、残りは引かれて従う
- 剛体 (Bullet): 三脚、ボビン、箱、手から落ちるカメラ
- 装置の揺れ: 検算した固有振動数 2.1 Hz の減衰振動
- 演出として決めた動き: 上半球の上昇、スキンバイアルの浮上と回転、最後にカメラが引かれる動き

画面の効果 (`src/found_tape.py`) は機材で実際に起きるものだけ。出来事に合わせた画面の乱れは入れていない。音 (`src/found_sound.py`) は `src/sfx/` の実録音の加工。

`renders/14_making_of.mp4` は、同じ瞬間を複数のカメラと線画で並べた映像と、時間を止めて周回する映像(線画 → 粘土 → 完成)。

### 靴とスキンバイアルの素材
RTFKT × Nike Dunk とスキンバイアルの3Dデータは第三者の作品なので、**このリポジトリには含めていない**。環境変数 `DUNK` `VIAL` に .blend を渡すと読み込む(`src/product.py`)。渡さない場合は汎用の靴型になる。靴のスウッシュはロゴの紫に変えてある。

```
python src/phys.py phys.npz
PHYS=phys.npz DUNK=dunk.blend VIAL=skinvial.blend python src/found.py frames 0 1 480 360 6
PHYS=phys.npz python src/found_sound.py found.wav && python src/found_tape.py frames out.mp4 found.wav
```

## 旧版: VHS (`src/footage.py` → `src/vhs.py`)
深夜の実験棟を家庭用ビデオカメラで撮った想定の約24秒ワンカット。撮影者も含め人は映らない。
- 撮影側: 歩調に連動した手ぶれ、遅れて追従する自動露出、ピントの迷い、カメラライト
- テープ側: 480線、色にじみ、走査線の揺れ、トラッキング乱れ、ドロップアウト、強い光の縦筋、点火時の電磁ノイズ
- 音: ポンプ、ハム、足音、点火、放電音、テープヒスをすべて合成

画面の日付は演出用の架空の値(`vhs.py` の `STAMP`)。日付の字体は VT323 (SIL OFL)。

### 旧版: サイエンスホラー (`src/horror.py` → `src/horror_tape.py`)
約35秒。人物・流血・眼の描写なし。床と装置を覆う黒い浸食 → 内側から叩く音 → 覗き窓に叩きつけられる塊 → 上半球がひとりでに開く → 暗闇 → 触手 → 装置へ引きずり込まれるカメラ → 青画面まで侵食。
音は `src/horror_sound.py`: 実録音(`src/sfx/`、CC0 と CC BY 3.0)を加工し、ホールの残響 → カメラのマイク → テープの順に通す。音楽と合成の悲鳴は不使用。公開時は `src/sfx/CREDITS.md` の作者名を載せること。追加で `soundfile soxr pyroomacoustics scipy` が必要。
窓が割れた後は画面の日付が壊れていく。**明滅と大きな音を含む**ので、公開時は注意書きを推奨。

## 机上検算 (`src/verify.py` → `src/verify.json`)
| 項目 | 値 |
|---|---|
| 総質量 / 吊り上げ部 | 2,374 kg / 571 kg(アーム定格 750 kg) |
| 大気圧で閉じる力 | 84 kN(ボルトは初期シールだけ担当、約1.1 kN/本) |
| 球殻 t8 の許容外圧 | 約3.0 MPa(1気圧の約29倍。開口部の影響は未考慮) |
| 除振ばね | 沈み55 mm、固有振動数 2.1 Hz、応力 430 MPa |
| 上半球を外した時の浮き上がり | 22 mm(ガイドピン長 70 mm で吸収) |
| マスト曲げ応力 | 約50 MPa |
| アーム先端のたわみ | 約13 mm(概算) |
| 開放時の転倒余裕 | 支持範囲の縁まで206 mm(アンカー無し。実機は床固定前提) |
| 開閉時の干渉 | 18姿勢でメッシュ干渉なし(閉位置のフランジ着座を除く) |

概念設計レベルであり製作図ではない。FEM、開口補強、圧力容器・吊り具・高電圧/高周波の正式審査は未実施。

## 再生成
`pip install bpy==5.3.1 shapely pillow` (Python 3.13) → `python src/build.py` → `python src/experiment.py cut save rtfkt_experiment.blend`

## 機構部品 (`src/hydra.py` 部品集 / `src/mech.py` 組み込み)
シリンダ・ダンパ・関節・リンク・キャップなど30点を個別にモデリングし(`renders/15_mechanism_parts.png`)、可動部に使った。市販キットの形状は写さず、荷重とストロークから寸法を決めた独自形状。

| 場所 | 使った部品 |
|---|---|
| 蓋の昇降 350 mm | 昇降ラム2本(マストの旋回筒に載り、蓋と一緒に回る) |
| 蓋の旋回 100° | 旋回歯車+ギヤードモータ(シリンダ式はマストを貫通するため不採用) |
| アーム | 水平出しタイ2本、巻上モータ、ボルトキャップ |
| 除振 | コイルばね5+斜めダンパ5 |
| 転倒防止 | 後部の梁+ジャッキ脚2 |
| 試料の出し入れ | 搬送アーム(旋回ハブ、側板ラム、屈曲関節、三本爪) |
| 巻取機 | 折れリンク+ばねダンパの張力調整腕 |
| 培養カプセル | 蓋のラム、四つ爪蓋、点検蓋、標本の差し込み口 |

| 項目 | 値 |
|---|---|
| 昇降質量_kg(蓋+アーム) | 847.08 |
| 昇降ラム圧力_MPa(2本) | 2.12 |
| 昇降ラム圧力_MPa(1本故障時) | 4.23 |
| ロッド座屈安全率(1本故障時) | 63.84 |
| 旋回トルク_Nm(12秒で100°) | 213.71 |
| 歯車の接線力_N | 1424.7 |
| 歯元応力_MPa(幅24) | 39.58 |
| 小歯車軸トルク_Nm | 49.86 |
| モータ出力_W(効率0.8) | 155.41 |
| 減衰器_1本_Ns/m(減衰比0.15,5本) | 1127.4 |
| ポンプ流量_L/min(350mmを40秒) | 2.06 |

## 筋肉標本と培養カプセル (`src/body.py` `cables.py` `flesh.py` `capsule.py`)
用途: 成長させた炭素繊維を人工腱として筋へ移植し、電気刺激と灌流で生かしたまま張力を測る(架空の設定)。
- 体型は元データのまま。表面を、左右218本・86種の筋の起始と停止に沿った走行へ割り当て、線維の縞・腱・筋膜・溝を付けた。起伏は平均ゼロ。眼は作らず、眼輪筋が閉じている。
- 胎児の姿勢で3基。姿勢は少しずつ違う。
- 差し込み口は1体につき35か所。機構部品(四つ爪蓋・ボルトキャップ・配管ブロック・リンク・割り締めバンド)の流用。
- ケーブル1体47〜49本は物理演算(曲げ・浮力・粘性・体表とガラスへの接触)。標本の揺れと気泡は周期運動として与えた。
- 培養液は水の屈折率(1.335)で像が拡大され、奥ほど濁る。液面の波・ガラス際のせり上がり・壁の水滴・浮遊片つき。ケーブルは液中で浮力、液面より上で重力を受ける。液体そのものの流体計算はしていない(波は式で与えた)。
- 人体モデルと靴・書体は利用者提供のため同梱しない。環境変数 `CLONE` `CABLE` `DUNK` `VIAL` `FONT` で渡す。

## ラボ設備の逆算 (`src/lab.py`)
`python lab.py` で再計算する (→ `lab.json`)。論文と突き合わせて直した値を含む。

| 項目 | 値 |
|---|---|
| 建屋容積_m3 | 815.92 |
| 成長する炭素_g | 133.0 |
| アセチレン流量_SLM | 1.15 |
| アセチレン7kg容器で回せる回数 | 2.43 |
| アンモニア流量_SLM(アセチレンの4倍) | 4.6 |
| アンモニア10kg容器の持ち時間_h | 47.77 |
| 水素流量_SLM(触媒還元とパージのみ) | 1.0 |
| 水素容器47L/15MPaの持ち時間_h | 116.67 |
| 成長温度_C(靴型表面) | 700 |
| 成長速度_um/min | 1.48 |
| 活性化エネルギー_eV(プラズマCVD) | 0.23 |
| 靴型の材質 | アルミナ被覆鋼 (700Cに耐える。樹脂の靴型には直接生やせない) |
| 水素 全量漏えい時_% | 0.858 |
| 水素 爆発下限_% | 4.0 |
| アセチレン 全量漏えい時_% | 0.74 |
| アセチレン 爆発下限_% | 2.5 |
| アンモニア 全量漏えい時_% | 1.62 |
| アンモニア 許容濃度25ppm_% | 0.003 |
| ガス容器収納庫の排気_m3/h(開口0.1m2×1m/s×2台) | 720.0 |
| 漏えい5SLMを爆発下限の1/4に薄める風量_m3/h | 48.0 |
| アンモニアを25ppmまで薄めるのに要る風量_m3/h | 11040.97 |
| アンモニアの扱い | 希釈では無理。収納庫の密閉排気＋検知連動の遮断＋水洗塔(NH3は水に極めて溶けやすい) |
| 巻取機上フード_m3/h | 2993.76 |
| ドラフト_m3/h | 1093.5 |
| 総排気_m3/h | 4807.26 |
| 換気回数_回/h | 5.89 |
| フードのダクト径_mm(10m/s) | 325.4 |
| 主ダクト径_mm(10m/s) | 412.34 |
| 収納庫のダクト径_mm | 159.58 |
| 繊維粉じんの管理濃度_ug/m3 | 1.0 |
| その測り方 | 元素状炭素の呼吸性粉じん 8時間平均 (NIOSH CIB 65, 2013) |
| 粉じんの処理 | 捕集点を囲い、HEPAで濾してから排気 |
| 処理ガスの合計_SLM | 6.75 |
| 運転圧力_mbar | 1.5 |
| 必要な排気速度_m3/h | 270.02 |
| 粗引き時間_分(250m3/h, 1Paまで) | 2.5 |
| ECR磁場_mT(2.45GHz) | 87.53 |
| ECRの遮断密度_cm-3 | 74000000000.0 |
| ECRの運転圧力_Pa | 0.001-13 |
| ECRアーム | 成長室(150Pa)より低圧。差動排気した上流のラジカル源として使う |
| ICPの電子密度_cm-3 | 1e10-1e12 |
| ICPの表皮厚_cm | 1.6-3.6 (Hopwood 1992) |
| 石英管の半径_cm | 9.9 |
| 電力の入り方 | 表皮厚 < 管半径。外周の殻に入る |
| プラズマ投入電力_kW | 9.0 |
| 冷却水_L/min(温度差5K) | 25.8 |
| 冷却機の能力_kW(余裕1.3) | 11.7 |
| 電力_kVA | 41.7 |
| 主幹電流_A(三相200V) | 120.38 |
| 無停電電源_kVA(制御・検知・排気処理・灌流) | 3 |
| 灌流を保つ時間_分 | 30 |
| 緊急シャワーまでの距離_m(収納庫から, 目安15m以内) | 7.29 |

概算であり、実際の設計・法令・安全審査の代わりにはならない。

## 繊維から人工腱、移植までの工程設備 (`src/stations.py` `src/sheath.py`)
巻き取った繊維の行き先を工程順に置いた。数量は `python stations.py` で逆算する(→ `stations.json`)。

| 工程 | 設備 | 計算で決めたこと |
|---|---|---|
| 繊維→紐 | 24本組みの組紐機 BR-24 | アキレス腱の実測最大 9 kN×安全率2、伝達率0.575 → 束72本、紐の直径 約4.12 mm (組角18度) |
| 被覆 | 浸漬+紫外線硬化の CS-2 | 裸の炭素繊維は断片化するため吸収性の鞘を着ける (Jenkins 1978 / Amis 1988) |
| 検査 | 断片計数 PC-1 | 20 µm 超 25 個/mL を上限に、超えた巻きは出さない |
| 移植 | 清浄ブース(ファンフィルタ4台)、荷重計つきの張り治具、顕微鏡、微動操作器 | 風量 3,888 m³/h、換気 約136回/h |
| 標本の維持 | 灌流装置 PF-3(3系統)、電気刺激 STIM-3、交換液と廃液、非常用酸素 | 1体 3.42 L/min、31.5 ℃/93 mmHg/Hb 5 g/dL、3 h ごとに 500 mL 交換 |
| 滅菌・保存 | 蒸気滅菌器、超低温庫、CO2培養庫、純水と流し | 配置のみ |

<details><summary>stations.json の全項目</summary>

| 項目 | 値 |
|---|---|
| 繊維束1本の破断荷重_N(200tex×2.1N/tex) | 420.0 |
| 組紐の強度伝達率 | 0.633 |
| 必要な繊維束 | 68 |
| 組紐機のキャリア数 | 24 |
| キャリア1本に合わせる束 | 3 |
| 実装本数 | 72 |
| 腱の断面_mm2 | 8.0 |
| 破断荷重_kN(実装) | 19.15 |
| 紐の直径_mm(充填率60%) | 4.12 |
| 組みピッチ_mm(組角18度) | 39.84 |
| 組み速度_m/h(ホーンギア60rpm, 12個) | 23.9 |
| 鞘の厚み_mm(吸収性ポリマー, 被覆後の外径) | 0.35 |
| 被覆後の外径_mm | 4.82 |
| 断片検査: 1mL中の20um超の粒子 上限 | 25 |
| ブース風量_m3/h(ファン4台×0.6m2×0.45m/s) | 3888.0 |
| ブース換気回数_回/h | 136.42 |
| 標本1体の質量_kg(仮定) | 32.0 |
| うち骨格筋_kg(Janssen 2000: 男33kg) | 28.0 |
| 酸素消費_mL/min(1.1mL/kg/min) | 35.2 |
| 灌流量_L/min(前腕2.9kgで310mL/minを外挿) | 3.42 |
| 3体分のポンプ流量_L/min | 10.27 |
| 灌流圧_mmHg(収縮期) | 93 |
| 血管抵抗_mmHg/(L/min) | 173 |
| 灌流温度_C | 31.5 |
| ヘモグロビン_g/dL | 5.0 |
| 灌流液の酸素含量_mL/L | 68.0 |
| 酸素摂取率_% | 15.12 |
| 拡散だけで生きられる深さ_um | 150 |
| 供給経路 | 臍帯ソケット→動脈/静脈カニューレ |
| 回路容量_L | 2.5 |
| 停止してからの猶予_分(回路の酸素のみ) | 4.83 |
| 無停電電源で保つ負荷_kW(ポンプ3+加温3+酸素化+制御) | 1.6 |
| 必要な保持時間_分 | 30 |
| 灌流液の交換_mL/回 | 500 |
| 交換の間隔_h | 3 |
| 乳酸の打ち切り_mmol/L | 20 |
| 収縮の確認_Hz/us(経皮電気刺激) | 3 / 250 |
| 保温損失_W/基(ガラス面3.3m2, 5W/m2K, 12K差) | 198.0 |

</details>

天井の配線はしご・給気ダクト・散水管、南と東の拭き取れる壁パネルも追加し、床の紙や這う電線は撤去した。

## 携行機器と端末 (`src/gear.py` `src/props.py` `src/terminal.py`)
参考画像の構成要素を、このラボで役割のある備品に組み替えた独自設計。ガス検知器 GD-4、吊り上げ操作器 HP-1、移植用操作器 MC-2、成長時計、CO2消火器、非常用電源セル、壁面点検機 WC-8、放射温度計、光学ノード(膜の釣り合いを解いた真空パック入り)。
端末は半透明の一体型ブラウン管機の形で全5台を統一。外形は実在製品(Apple iMac G3)を参考にしており、ロゴは使っていないが、公開・商用利用の前に意匠・商標の確認が必要。

## 動力: バイアル・カートリッジ (`src/vial.py` `src/charge.py` `src/heat.py`)
この研究所の決まりとして、取り出せる力はすべてバイアルから出る。バイアルは単体では扱わず **VC-1 カートリッジ**
(利用者提供のスキンバイアル 1 本を金属の籠で挟んだもの。全長 474 mm、600 kWh) に封じて運び、使う場所ごとの
変換器で要る形に変える。逆算は `python vial.py` (→ `vial.json`)。

| 変換器 | 入力 | 出力 | 行き先 |
|---|---|---|---|
| 変換塔 EX-1 | カートリッジ4本 | 三相 200 V 18 kW | プラズマ電源・真空ポンプ・冷却機・排気ファン |
| 分配盤 CP-4 | 4本 | 48 V 直流 2 kW | 計算機ラック (引き出し式バー CB-6 が弾倉) |
| 機器側の口 VC-1 PORT | 1本 | 3 kW | その機械の中で熱・光・圧力・電力に変える |

- 平均消費 18 kW ÷ 変換効率 0.62 → バイアルからの取り出し 29 kW、捨てる熱 11 kW。既設の冷却機 11.7 kW と釣り合う。
- 1 本あたり 20.7 h = **1 日 1 本**。棚の在庫 16 本で約 14 日。
- **全機器に同じ供給口**を付けた: 本体の制御盤・組紐機 BR-24・清浄ブース・灌流装置・被覆機 CS-2・断片計数 PC-1・
  巻取機・操作盤 OC-1・予熱炉 PF-1・培養液タンク MT-1。口径 92 mm 八角、爪3・金めっき2極+信号1極、紫の環=通電中。
- `heat.py`: 積層コイルの **靴型予熱炉 PF-1** (炉内 180 L、18 kg を 40 分で 700 ℃、定格 6.5 kW) と
  **培養液タンク MT-1** (回路 2.5 L×3、3 h ごとに 500 mL 交換 → 1 日 4 L、60 L 貯槽)、携行容器 SC-1。

## 操作盤 OC-1 (`src/console.py`)
参考画像の操縦桿一式を、実際に要る操作だけに置き換えた操作卓。`python console.py` で割り当て表 (→ `console.json`)。
送りレバー2 (引取り速度 0–30 m/h / NH₃:C₂H₂ 0–6)、工程キー4 (PURGE→GROW→DRAW→VENT の順送り連動)、
弁・電源キー20、操縦桿 (チャンバ内 L0/L4 マニピュレータ、イネーブルバー併用)、室内圧計 (0.1–10 mbar 対数)、
鍵スイッチ (インターロック解錠)、非常停止。

## 点検ロボット犬 (`src/dogwalk.py`)
利用者提供の Unitree Go1 + Dunk 積載のリグ (環境変数 `DOG`)。素材の `Trot_Loop` を測り、接地は 1 周期の半分で
その間に足が胴に対して 0.110 m 送られることから、1 周期の歩幅 0.220 m・3 Hz・**0.66 m/s** を逆算して根を運ぶ。
`dogwalk.check()` で接地中の足の滑りを測ると最大 1.1 mm。搬送路 (床の帯) を南北に歩く。

## ラボの確認 (`src/labview.py` `src/overlap.py`)
- `python labview.py out_dir w h samples "名前:x,y,z,tx,ty,tz,lens"` : 映像用の演出を入れない明るいラボを描く。`save out.blend` で保存。
- `python overlap.py` : 追加設備と全物体のめり込み検査。床・壁への接地、カーテンとレール、真空パックのフィルムと中身、
  カートリッジの籠とバイアルの接触だけが残る。

## 清浄区画の前室 (`src/clean.py`)
移植ブース (ISO 7) の手前に、人と物の動線を分ける前室を置いた (ISO 14644-4)。
扉は外・内の二枚で相互インターロック、物は壁のパスボックスで受け渡す。差圧は外から読める。

| 項目 | 値 |
|---|---|
| 前室_W_m | 1.7 |
| 前室_D_m | 1.6 |
| 天井高_m | 2.4 |
| 容積_m3 | 6.53 |
| 差圧_Pa | 12.5 |
| 差圧の根拠 | FDA 無菌操作指針 10-15 Pa / 無菌室 12.5 Pa 以上、EU GMP Annex 1 10 Pa 以上 |
| 扉開口_m2 | 1.6 |
| 開口風速_m_s | 0.45 |
| 開扉時に要る風量_m3_h | 2592.0 |
| FFU風量_m3_h | 583.0 |
| 換気回数_回_h | 89.0 |
| 扉 | 二枚・相互インターロック (同時開放を禁じる) |
| 物の受け渡し | パスボックス 500角・両扉インターロック |
| 手順 | 履き替え → 跨ぎベンチ → 更衣 → 手指消毒 → 入室 |

## 卵の孵卵器 EI-1 (`src/incubator.py`)
利用者から渡された卵 (RTFKT Animus Egg、293 x 293 x 384 mm) を一個だけ扱う機械。
寸法と運転条件はすべて卵から逆算した。

| 項目 | 値 |
|---|---|
| 卵 長径 mm | 384.0 |
| 卵 短径 mm | 293.0 |
| 卵 体積 L | 17.3 |
| 卵 質量 kg | 17.8 |
| 庫 内径 mm | 620 |
| 庫 高さ mm | 780 |
| 転卵の回転半径 mm | 242.0 |
| 庫 表面積 m2 | 2.12 |
| 熱貫流 W m2K | 2.8 |
| 室温との差 K | 17.5 |
| 貫流損失 W | 104.0 |
| ヒータ W | 300 |
| 殻のコンダクタンス mg day torr | 1106.0 |
| コンダクタンスの出典 | G = 0.384 W^0.814 (Ar & Rahn 1978)。鳥卵の実測範囲を超える外挿 |
| 設定温度 C | 37.5 |
| 湿度 %RH | 32-55 (可変) |
| 日あたり減量 g 55%RH | 23.9 |
| 孵卵日数 55%RH | 111.0 |
| 孵卵日数 アロメトリー | 74.0 |
| 両者が一致する湿度 %RH | 32.0 |
| 制御 | 毎日の重量減 0.6 %/day を目標に湿度を調節 (ロードセル) |
| 転卵 | ±45 度 / 60 分 |
| 転卵トルク Nm | 4.67 |
| 減速 | ウォーム 40:1 効率 0.7 → モータ 0.17 N*m |
| 換気 | 庫内 CO2 を 0.4 % 以下に保つ外気導入。流路はヒータと冷却コイルを兼ねる |

考え方: 卵を回転楕円体とみなすと体積 17.3 L、質量 17.8 kg。転卵の回転半径が 242 mm なので
庫の内径は 620 mm。殻の水蒸気コンダクタンスのアロメトリー G = 0.384 W^0.814 (Ar & Rahn 1978) を
当てはめると、55 %RH では日に 23.9 g 失い、初期質量の 15 % を失うまで 111 日。
一方、孵卵日数のアロメトリー (Rahn & Ar 1974) からは 74 日。両者が一致する湿度は 32 %RH。
そこで湿度を 32-55 %RH の可変とし、実機と同じく毎日の重量減を見て制御する (載せ台はロードセル)。
**この質量は鳥卵の実測範囲 (〜1.5 kg) を大きく超えるので、外挿であることを承知の上で使っている。**

## 操作席 (`src/cockpit.py`) と溶岩ランプ (`src/lamp.py`)
どちらも利用者から渡された素材で、リポジトリには含めない (環境変数 `CHAIR` / `LAMP` / `EGG`)。
操作席は撮影用の床・照明と搭乗者を読み込まず、機械部分だけを西側の通路に据える。
溶岩ランプは一台 127 万ポリゴンあるので、一度だけ読み込んでコレクションインスタンスとして
5 箇所 (制御卓・流し台・分析台・検査机・棚) に置く。配色は 6 系統のうち Venom (紫) に統一した。

## 非接触三次元計測ステーション SC-1 (`src/scan.py`)
ドラゴンの立体 (FD-01) は展示物ではなく**研究対象**として扱う。回転台で割り出しながら、
門型の架台に載せた投影器と二台のカメラで縞を投影し、位相シフト法で形を測る。
併せてラマン分光 (532 nm) で表面の材質を、赤外サーモと加振で内部の空隙や割れを調べる。どれも対象に触れない。

| 項目 | 値 |
|---|---|
| 目的 | 対象に触れずに形・材質・内部の欠陥を測る |
| 対象 | FD-01 (2.46 x 1.49 x 1.70 m) |
| 刻みの目標 mm | 0.25 |
| 目標の出典 | Digital Michelangelo Project (Levoy et al. 2000): ノミの跡を残せる間隔 |
| 標準距離 mm | 1200 |
| 焦点距離 mm | 25 |
| センサ | 1/1.8型 12M画素 (14.1 x 10.3 mm) |
| 視野 mm | 677.0 |
| 実際の刻み mm | 0.165 |
| 三角測量角 度 | 25 |
| 基線 mm | 532.0 |
| 被写界深度 mm | 350.0 |
| 対象の表面積 m2 | 11.0 |
| 一枚の有効面積 m2 | 0.164 |
| 必要枚数 | 68 |
| 実際の撮影 | 割り出し 24 分割 x 高さ 3 段 = 72 枚 |
| 総点数 億 | 4.0 |
| 整理後 万三角形 | 276.0 |
| 回転台 直径 mm | 2600 |
| 回転台 耐荷重 kg | 500 |
| 割り出し 度 | 15 |
| 必要な角度分解能 度 | 0.0073 |
| エンコーダ | 18 ビット絶対値 (0.0014 度) |
| 寸法の基準 | 基準球 Ø38.1 x 3、炭素繊維スケールバー 1000 mm |
| 材質分析 | ラマン分光 532 nm (クラス 3B) |
| 内部の検査 | 赤外サーモグラフィと加振 (20-2000 Hz) による固有振動数の変化 |

刻みの目標 0.25 mm は Digital Michelangelo Project (Levoy et al., SIGGRAPH 2000) が
ノミの跡を残せる限界として採った値で、同プロジェクトの測距儀は標準距離 1.2 m、奥行き分解能 0.1 mm、
XY 間隔 0.25 mm だった。ここでも標準距離は 1.2 m に合わせ、焦点距離 25 mm・1/1.8 型 12 M 画素から
視野 677 mm、刻み 0.165 mm を得ている (目標より細かい)。
回転台の割り出し誤差は外周 (半径 1.3 m) で刻みを下回る必要があり、0.165 mm / 1300 mm = 0.0073 度。
18 ビット絶対値エンコーダ (0.0014 度) で満たす。

## 無菌室 CR-1 (`src/cleanroom.py`)
ドラゴン (FD-01) は拾ってきた出所不明の物なので、計測ステーション SC-1 ごと無菌室に入れてある。
汚すのはこちら側で、皮脂・繊維・毛髪・微生物が一度載ればラマン分光も微量分析もやり直しが利かない。
地球外試料を扱う NASA の保管室が ISO クラス 5 の清浄室に窒素置換のグローブボックスを据えているのと同じ考え方で、
対象を部屋ごと隔離し、人は入れず、物はパスボックスで受け渡す。出所が分からない以上こちらへ出さない配慮も要るので、
戻り空気も H14 HEPA を通してからホールへ返す。

| 項目 | 値 |
|---|---|
| 目的 | 出所の分からない対象を汚さずに測る。人は入れない |
| 等級 | ISO 14644-1 クラス 5 (0.5um 以上 3,520 個/m3 以下) |
| 平面 | 柱・棚・組紐機を避けた三区画の折れ平面 |
| 床面積 m2 | 15.6 |
| 天井高 m | 2.85 |
| 容積 m3 | 44.6 |
| 吹き出し風速 m s | 0.45 |
| 風量 m3 h | 25328.0 |
| 換気回数 回 h | 568.0 |
| FFU 1200x600 台 | 18 |
| 天井被覆率 % | 83.0 |
| 清浄度回復 100対1 秒 | 29.0 |
| 差圧 Pa | 室 +15 / 前室 +8 / ホール 0 |
| 差圧の根拠 | FDA 無菌操作指針 10-15 Pa、EU GMP Annex 1 等級間 10 Pa 以上 |
| 扉隙間 m2 | 0.012 |
| 隙間漏れ m3 h | 138.0 |
| 開扉時の必要風量 m3 h | 3402.0 |
| 戻り空気 | H14 HEPA (99.995% @ MPPS) を通してからホールへ返す |
| 温湿度 | 20 +/-1 度 / 45 +/-5 %RH |
| 人の出入り | なし。遠隔操作 |
| 物の出入り | パスボックス 500 角 (両扉インターロック) |
| 試料採取 | 窒素置換グローブボックス (酸素 0.1 % 未満) |
| 参考 | NASA の地球外試料保管室: ISO クラス 5 + 窒素グローブボックス |

平面は既存の柱・ダンクの棚・組紐機を避けて三区画に折れている (北 3.48 x 1.40 / 中 2.93 x 1.75 / 南 2.45 x 2.30 m)。
西側はホールの壁を隠す板壁、他の三方はガラス。隅に戻りダクトを立て、腰の高さで吸って天井の送風チャンバへ返す。
北面に 1,000 角の前室 (エアシャワーとパスボックス) を出し、外扉と内扉はインターロックで同時に開かない。
室内には窒素置換のグローブボックス (酸素 0.1 % 未満) を置き、表面の粉を採って分析に回す。

この部屋を入れるために動かしたもの: 非常口の扉と EXIT 表示 (西壁 y=-4.2 → 南西 y=-8.45)、
ガス表示盤・消火器・空気呼吸器の箱 (非常口のまわりにまとめた)、ダンクの棚 (南へ 0.84 m)、
断片計数の机 (東へ 0.3 m)、段ボール (南へ)、点検ロボットの経路と監視カメラ一台。

## 作業員 (`src/worker.py`)
装具を着けた人物を三人置いている。素材は 173 本の骨を持つが、付属の動作 (Idle / Walk / Controls / Deploy) は
装具の部品と形状キーしか動かさず体は立ったままだったので、Daz 系の骨の名前に合わせて肩・肘・腰・首・脚を
自分で回し、三通りの作業の姿を作った。背丈は兜の天で 1.64 m、空中線の先で 2.0 m。

| 作業 | 位置 | 向き | 姿勢の作り |
|---|---|---|---|
| 操作盤を操作 | (3.75, -1.60) | 東 | 肩 -40 度・肘 -70 度で両手を盤へ、首 9 度で見下ろす |
| 通路を西へ歩く | (1.60, -2.05) | 西 | 腿 -22/+16 度・膝 10/34 度で踏み出し、腕を前後に振る |
| 前室で受け渡し | (-1.00, -2.15) | 南 | 肩 -45 度・肘 -80 度で両手を前に出し、腰 10 度 |

形と材質は一体分しか持たず、二人目からは物体だけ複製して骨組みを差し替えている
(素材をそのまま三回読み込むと貼り絵の分だけ記憶が三倍になり、描画が落ちる)。

## 展示物・小物・監視カメラ (`src/display.py`, `src/cam.py`)
いずれも利用者から渡された素材で、リポジトリには含めない (環境変数 `DRAGON` / `SYRINGE` / `CAM`)。
撮影用の Studio コレクションや下絵の球は読み飛ばす。

| 物 | 実寸 | 扱い | 置き場所 |
|---|---|---|---|
| フレイムドラゴン | 2.46 x 1.49 x 1.70 m | 81 万ポリゴン。研究対象として計測ステーション SC-1 の回転台に載せる (上記) | 西側 (-2.37, -4.05)、無菌室 CR-1 の中 |
| 注射器 | 全長 206 mm (筒 外径 12.6 mm、針 53.7 mm) | 素材は 1 単位 = 1 cm なので 0.01 倍して実寸に直す。形状は一つを共有し、インスタンスで散らす | 6 箇所の天板 |
| 監視カメラ CHILLBOT | 筐体 200 x 180 x 230 mm | 素材は既に実寸。床上 3.0 m に吊り、真上の天井・梁まで吊り管 (Ø24) で繋ぐ | 7 箇所 |

置き場所は真上 (天板) / 真下 (天井) に光線を飛ばして面を探し、その高さに合わせている。
インスタンスの元データは場面に繋がない。繋いだ上で `hide_render` を立てると、
インスタンスまで描画されなくなる (一度これで消えた)。

## 材質の仕様 (72 材質 / `src/mats.py`)
部位ごとに「実際には何でできていて、どう仕上げてあるか」を決めてある。金属性は 1 か 0 しか取らない
(中間値は物理的に存在せず、金属にも樹脂にも見えない灰色になる)。微細な表面は kind ごとに手続き的に作る。

| kind | 作り方 |
|---|---|
| brushed / turned | 研磨目・旋削目。流れ方向に伸ばした起伏と異方性反射 |
| machined / blast | 切削肌・ショットブラストの梨地 |
| hdg | 溶融亜鉛めっき。スパングル (結晶) ごとに粗さと明度が変わる |
| mill | 黒皮の鋼。粗い起伏と斑 |
| patina | 銅。窪みに酸化が残り、手の触れる面は磨かれる |
| peel | 焼付塗装のゆず肌 + 塗膜。角は塗装が薄れて下地が出る |
| mold / film | 樹脂のシボ / 艶のある薄膜 (指紋が残る) |
| rubber / braid | ゴム / 編組の綾 |
| tow / cloth | 繊維束 (繊維方向に光が伸びる) / 織り目 |
| foam / paper / wood | 発泡体の気泡 / 紙の繊維 / 木目 |
| optic / frost / smudge / liquid | 光学ガラス (屈折率を材料ごとに) / すりガラス / 指紋と埃 / 液体 |
| tissue | 生体組織。表面下散乱 |
| traffic | 区画線。ガラスビーズが点で光を返す |

| 材質 | 実材料・仕上げ | kind | 色 | 金属性 | 粗さ | 異方性 | 塗膜 | 屈折率 | 用途・備考 |
|---|---|---|---|---|---|---|---|---|---|
| `st_ss` | SUS304 #4 ヘアライン | — | #c6cacb | 1 | .20 | .35 | — | — | 冷延後に研磨。流し・配管・作業台 |
| `st_al` | A6063-T5 アルマイト(艶消) | — | #b3b4b3 | 1 | .34 | .16 | — | — | 押出フレーム・架台 |
| `st_gal` | 溶融亜鉛めっき HDZ55 | — | #9ea4a8 | 1 | .52 | — | — | — | 屋内の金物・ダクト吊り |
| `h_galv` | 電気亜鉛めっき鋼板 | — | #a4a9ad | 1 | .44 | — | — | — | 電線管・ケーブルラック |
| `dt_cond` | ねじなし電線管 E19 | — | #9fa3a7 | 1 | .46 | — | — | — | JIS C 8305 |
| `h_steel` | SS400 黒皮 | — | #7e8186 | 1 | .64 | — | — | — | 鉄骨・重量架台 |
| `bolt` | SUS六角ボルト | — | #babdc0 | 1 | .28 | — | — | — | 転造ねじの頭 |
| `ge_mid` | A5052 切削 | — | #9b9ea3 | 1 | .40 | .10 | — | — | 機械の中間部材 |
| `ge_dk` | 黒アルマイト | — | #1b1c1f | 1 | .46 | — | — | — | 装置の暗部 |
| `st_w` | メラミン焼付塗装 N9.0 | — | #cfcfca | 0 | .32 | — | .40 | — | 白い筐体 |
| `st_g` | メラミン焼付塗装 N6.5 | — | #7d8084 | 0 | .38 | — | .28 | — | 架台・箱物 |
| `st_d` | 粉体塗装 (暗灰) | — | #222427 | 0 | .44 | — | .20 | — | 厚膜。艶は低い |
| `ge_shell` | 2液ウレタン塗装 | — | #d7d7d2 | 0 | .30 | — | .45 | — | 本体外装 |
| `cp_w` | クリーン塗装 (白) | — | #d9d9d6 | 0 | .30 | — | .35 | — | 培養カプセルの台 |
| `h_mid` | 焼付塗装 (中灰) | — | #5b5e62 | 0 | .40 | — | .22 | — | 建屋の金物 |
| `st_blk` | ABS 黒 (シボ) | — | #0b0b0c | 0 | .44 | — | — | — | 操作部の樹脂 |
| `p_plast` | ABS 乳白 (シボ) | — | #c9cccd | 0 | .42 | — | — | — | 小物の樹脂 |
| `dt_plate` | PC 配線器具プレート | — | #dcdcd8 | 0 | .40 | — | — | — | JIS C 8303 |
| `p_crt` | ABS (旧式端末) | — | #b7b2a4 | 0 | .46 | — | — | — | 黄ばんだ樹脂 |
| `ge_rub` | EPDM ゴム | — | #121214 | 0 | .88 | — | — | — | 防振・パッキン |
| `cable` | PVC シースケーブル | — | #101113 | 0 | .84 | — | — | — | 電線の被覆 |
| `hose` | 樹脂ホース (補強入り) | — | #6b7079 | 0 | .78 | — | — | — | 流体配管 |
| `h_joint` | ゴム製の継手 | — | #2c2b2a | 0 | .90 | — | — | — | ダクトの可とう |
| `ge_cloth` | 遮光布 (起毛) | — | #1d1d21 | 0 | .97 | — | — | — | 遮光・防塵 |
| `cl_gown` | 不織布ガウン (SMS) | — | #e6e7e4 | 0 | .95 | — | — | — | 更衣室のガウン |
| `p_card` | 段ボール | — | #9a8263 | 0 | .93 | — | — | — | 資材 |
| `copper` | 無酸素銅 C1020 (薄い酸化膜) | — | #8d8885 | 1 | .30 | — | — | — | バスバー・冷却管 |
| `brass` | 快削黄銅 C3604 旋削 | — | #a9abb0 | 1 | .26 | .22 | — | — | 継手・袋ナット |
| `gold` | 金めっき (接点) | — | #b4b6bb | 1 | .18 | — | — | — | 端子・接点 |
| `ge_pad` | 硬質金めっきパッド | — | #d8b56a | 1 | .22 | — | — | — | 充電接点 |
| `sus` | SUS316L 2B | — | #c0c4c6 | 1 | .30 | — | — | — | 薬液に触れる部分 |
| `steel_b` | 炭素鋼 研削仕上げ | — | #aeb1b5 | 1 | .22 | .30 | — | — | 軸・ガイド |
| `frame` | A6063 押出 (アルマイト) | — | #b0b2b3 | 1 | .36 | .14 | — | — | フレーム材 |
| `gun` | 黒染め鋼 (四三酸化鉄) | — | #2a2b2e | 1 | .42 | — | — | — | 治具・締結具 |
| `pr_al` | アルミ ショットブラスト | — | #a8aaac | 1 | .52 | — | — | — | 小物の外装 |
| `pr_al2` | アルミ 旋削目 | — | #b6b8b9 | 1 | .28 | .40 | — | — | 旋盤で挽いた面 |
| `cutface` | 切削直後のアルミ断面 | — | #c4c6c7 | 1 | .24 | .35 | — | — | 切り口は酸化前で明るい |
| `accent` | 紫アルマイト | — | #6b53d8 | 1 | .34 | — | — | — | 意匠色 |
| `h_cyl` | 高圧ガス容器 (塗装鋼) | — | #74777a | 0 | .42 | — | .26 | — | 高圧ガス保安法の塗色 |
| `st_fib` | CNT 繊維束 (艶消黒) | — | #08080a | 0 | .34 | .5 | — | — | 束のまま。光は繊維方向に伸びる |
| `cnt` | CNT 単糸 | — | #0a0a0c | 0 | .36 | .5 | — | — | 生成直後 |
| `fiber` | CNT 繊維 (巻き取り後) | — | #0b0b0d | 0 | .38 | .45 | — | — | ボビン上 |
| `fiber_tow` | CNT トウ (24本) | — | #090909 | 0 | .36 | .5 | — | — | 組紐機のキャリア |
| `pr_shell` | PC/ABS アロイ | — | #c6c8ca | 0 | .40 | — | — | — | 小物の筐体 |
| `pr_coat` | 軟質PVC ディップ | — | #2e3034 | 0 | .72 | — | — | — | 工具の握り |
| `p_bin` | 再生PP (バケツ) | — | #4a4d50 | 0 | .58 | — | — | — | 廃棄物容器 |
| `p_tapeb` | PET 粘着テープ | — | #b9a67f | 0 | .30 | — | — | — | 艶のある薄膜 |
| `jacket` | PVC 保護シース | — | #4d5055 | 0 | .70 | — | — | — | 配線の保護 |
| `cable_v` | PVC シース (灰) | — | #34363b | 0 | .80 | — | — | — | 制御配線 |
| `hy_hose` | 油圧ホース (編組) | — | #1e1f22 | 0 | .78 | — | — | — | 編組の跡が出る |
| `cl_mat` | 粘着マット (PE 多層) | — | #2b2d33 | 0 | .52 | — | — | — | 前室の床。剥がして使う |
| `tbl` | メラミン化粧板 (HPL) | — | #6f7072 | 0 | .26 | — | .30 | — | 作業台の天板 |
| `ge_foam` | 独立気泡ウレタン | — | #98989a | 0 | .95 | — | — | — | 防振・断熱 |
| `pr_foam` | EVA フォーム (型抜き) | — | #2b2c2f | 0 | .93 | — | — | — | 収納の中敷き |
| `quartz` | 溶融石英 (合成) | — | #e8ecee | 0 | .005 | — | — | 1.458 | プラズマ管。紫外も通す |
| `lab_glass` | ホウケイ酸ガラス 3.3 | — | #e6eaec | 0 | .01 | — | — | 1.473 | 実験器具 |
| `lens` | 光学ガラス BK7 (ARコート) | — | #eef2f4 | 0 | .004 | — | — | 1.517 | 顕微鏡・覗き窓 |
| `pr_lens` | PMMA (アクリル) | — | #eef0f2 | 0 | .02 | — | — | 1.491 | 表示窓 |
| `ht_glass` | 耐熱ガラス (炉の窓) | — | #cfd6da | 0 | .03 | — | — | 1.47 | 700 C を覗く |
| `h_win` | 型板ガラス (すりガラス) | — | #dfe8f2 | 0 | .34 | — | — | 1.52 | 高窓。光は通すが像は結ばない |
| `p_glass` | CRT パネルガラス (AR) | — | #0a0c0d | 0 | .08 | — | — | — | 反射防止膜つき |
| `lab_scr` | 液晶パネル (偏光板) | — | #0d0f12 | 0 | .18 | — | — | — | 指紋が残る |
| `cp_liq` | 培養液 (DMEM 相当) | — | #c9c6d6 | 0 | .02 | — | — | 1.337 | 水に近い屈折率 |
| `st_med` | 筋組織 (灌流中) | — | #b98f86 | 0 | .42 | — | — | — | 表面下散乱。乾くと艶が消える |
| `cp_fleck` | 組織片・結合組織 | — | #cbbfae | 0 | .62 | — | — | — | 浮遊物 |
| `st_wall` | サンドイッチパネル(塗装鋼板) | — | #b9bab6 | 0 | .44 | — | .18 | — | クリーン間仕切 |
| `h_tape` | トラフィックペイント(ガラスビーズ入) | — | #c9c8c4 | 0 | .55 | — | — | — | 区画線。ビーズが光を返す |
| `h_wood` | 針葉樹合板 (パレット) | — | #8f8a82 | 0 | .72 | — | — | — | 資材の台 |
| `p_paper` | 上質紙 | — | #d9d7cf | 0 | .90 | — | — | — | 掲示・書類 |
| `h_logo` | 壁面のステンシル塗装 | — | #4b4c50 | 0 | .62 | — | — | — | 建屋の表示 |
| `cl_glass` | フロート板ガラス 5 mm | — | #eef1f3 | 0 | .02 | — | — | — | 前室の壁 |
| `cp_glass` | ホウケイ酸ガラス | — | #dfe3e6 | 0 | .02 | — | — | — | 培養カプセルの筒 |

ここに載っていない材質は `gear.finish_all()` が一般の仕上げ (細かい凹凸・粗さのムラ・角の擦れ・上向き面の粉じん) を掛ける。

## 参照した文献 (148 件)
`src/refs.py` に機械可読で持たせてある (`python refs.py` で分野別の件数、`python refs.py md` でこの表)。
各行は「文献 → そこから取った値や考え方 → 反映先のファイル」。印は [検] この作業中に検索して確認 /
[書] 書籍・教科書 / [規] 規格・公的指針 / [要] 要旨のみ確認。実在を確かめられない文献は載せていない。

<details><summary>全件</summary>

| 分野 | 文献 | そこから取った値・考え方 | 反映先 |
|---|---|---|---|
| 繊維 | Iijima S. 1991, Nature 354:56 — Helical microtubules of graphitic carbon | CNT そのものの発見。直径 1-50 nm の同軸管という前提 | `kit/product 全体` |
| 繊維 | Baughman R.H. et al. 2002, Science 297:787 — Carbon nanotubes: the route toward applications | CNT 集合体の強度は単体の 1/10 以下に落ちる。束ねる設計の前提 | `stations.braider` |
| 繊維 | Ericson L.M. et al. 2004, Science 305:1447 — Macroscopic, neat SWNT fibers | 湿式紡糸繊維の比強度の初期値 0.05-0.5 N/tex [検] | `stations.need` |
| 繊維 | Koziol K. et al. 2007, Science 318:1892 — High-performance carbon nanotube fiber | 短いつかみ長さでの高強度 (9 N/tex) は比較に使えない [検] | `stations.need の安全率` |
| 繊維 | Behabtu N. et al. 2013, Science 339:182 — Strong, light, multifunctional fibers of CNT | 酸紡糸繊維の密度 1.3 g/cm3 と導電率。繊維の見かけ密度 | `product.fiber` |
| 繊維 | Mikhalchan A. & Vilatela J.J. 2021, arXiv:2105.02554 — A perspective on high-performance CNT fibres for structural composites | N/tex で書くべき理由と、直紡繊維の実力 1.5 N/tex [検] | `stations.need` |
| 繊維 | Vilatela J.J. & Windle A.H. 2010, Adv. Mater. 22:4959 — Yarn-like CNT fibres | 紡糸繊維の破断は束の滑りで決まる。撚りが要る理由 | `stations.braider` |
| 繊維 | Zhang X. et al. 2022, Nanomaterials 12:3362 — Multiscale CNT fibers: preparation and strength | 整列度 80% の連続糸で 1.77 N/tex [検] | `stations.need` |
| 繊維 | Jiang K., Li Q. & Fan S. 2002, Nature 419:801 — Spinning continuous carbon nanotube yarns | アレイから直接引き出す紡糸。巻取機の引き出し方 | `process.winder` |
| 繊維 | Zhang M. et al. 2004, Science 306:1358 — Multifunctional CNT yarns by downsizing an ancient technology | 撚り角 15-20 度が最大強度 [検]。組紐の打ち数 | `stations.braider` |
| 繊維 | Miao M. 2013, Carbon 54:1 — Yarn spun from carbon nanotube forests | 撚りと径の関係、充填率 0.6 前後 | `stations.need` |
| 繊維 | Hearle J.W.S., Grosberg P. & Backer S., Structural Mechanics of Fibers, Yarns and Fabrics [書] | 撚り構造の伝達率。束 96 本 → 伝達率 0.575 の根拠 | `stations.need` |
| 繊維 | Vu-Khanh T. & Durville D. 2015 — Finite element simulation of textile braiding | 24 打組紐の幾何と打ち数の決め方 | `stations.braider` |
| 繊維 | Jenkins D.H.R. 1978, J. Bone Joint Surg. 60-B:520 — The repair of cruciate ligaments with flexible carbon fibre | 裸の炭素繊維は体内で断片化する。鞘を着ける理由 | `sheath.sheath` |
| 繊維 | Amis A.A. 1988, J. Bone Joint Surg. 70-B:838 — Filamentous carbon fibre in ligament reconstruction | 断片の大きさと数の管理。20 um 超 25 個/mL の上限 | `sheath.counter` |
| 繊維 | Rajan G. et al. 2016 — Wet-spun CNT fibre mechanical testing standards [要] | 試験つかみ長さと値の比較可能性 | `stations.need` |
| 繊維 | Wang J.N. et al. 2014, Nature Commun. 5:3848 — High-strength CNT fibre-like ribbon | 後処理 (緻密化) で 3.3 N/tex まで上がる [検] | `stations.need の上限` |
| 繊維 | Lu W., Zu M., Byun J.H. et al. 2012, Adv. Mater. 24:1805 — State of the art of carbon nanotube fibers | 総説。紡糸法ごとの比強度の幅 [検] | `README の前提` |
| 繊維 | Beese A.M. et al. 2014 — Twist-dependent behaviour of CNT yarns [要] | 撚り角と強度の関係の確認 | `stations.braider` |
| 繊維 | Qiu J. et al. 2013 — Carbon nanotube yarn abrasion and handling [要] | 取り回しで毛羽立つ。ガイドローラの径 | `process.winder` |
| 化学 | Hofmann S. et al. 2003, New J. Phys. 5:153 — Low-temperature growth of CNT by PECVD | 活性化エネルギー 0.23 eV、成長速度と温度。靴型 700 C の根拠  | `lab.need / heat.need` |
| 化学 | Chhowalla M. et al. 2001, J. Appl. Phys. 90:5308 — Growth process conditions of vertically aligned CNT using PECVD | C2H2:NH3 の比と整列。アンモニアを 4 倍流す根拠 | `lab.need` |
| 化学 | Meyyappan M. et al. 2003, Plasma Sources Sci. Technol. 12:205 — CNT growth by PECVD: a review | 圧力 1-20 mbar、投入電力の範囲 | `real / lab.need` |
| 化学 | Bower C. et al. 2000, Appl. Phys. Lett. 77:2767 — Plasma-induced alignment of carbon nanotubes | 電界で立つ。成長方向の造形 | `product.fiber` |
| 化学 | Kong J., Cassell A.M. & Dai H. 1998, Chem. Phys. Lett. 292:567 — CVD of methane for SWNT | 触媒粒径が径を決める | `process の触媒工程` |
| 化学 | Dupuis A.-C. 2005, Prog. Mater. Sci. 50:929 — The catalyst in the CCVD of carbon nanotubes | Fe/Ni/Co 触媒の挙動と失活 | `process の触媒工程` |
| 化学 | Nessim G.D. 2010, Nanoscale 2:1306 — Properties, synthesis, and growth mechanisms of CNT with special focus on thermal CVD | 還元工程に H2 が要る。水素の流量を触媒還元とパージ分だけにした根拠 | `lab.need` |
| 化学 | Puretzky A.A. et al. 2005, Appl. Phys. A 81:223 — In situ measurements of the growth kinetics of VACNT | 成長の時間変化。36 h で 3.2 mm | `process.lab` |
| 化学 | Futaba D.N. et al. 2006, Nature Mater. 5:987 — Water-assisted highly efficient synthesis | 微量の水で寿命が延びる。将来の改良として記録 | `README` |
| 化学 | Hata K. et al. 2004, Science 306:1362 — Water-assisted highly efficient synthesis of impurity-free SWNT | 同上 | `README` |
| 化学 | Jourdain V. & Bichara C. 2013, Carbon 58:2 — Current understanding of the growth of CNT in CCVD | 炭素の供給と析出の収支。炭素 133 g/足の計算 | `lab.need` |
| 化学 | Lide D.R. (ed.), CRC Handbook of Chemistry and Physics [書] | C2H2/H2/NH3 の密度・爆発範囲・溶解度 | `lab.need` |
| 化学 | NFPA 55, Compressed Gases and Cryogenic Fluids Code [規] | 可燃性ガス容器の屋内収納と排気の考え方 | `lab.gas_store` |
| 化学 | ACGIH TLV: アンモニア 25 ppm (8h TWA) [規] | NH3 を希釈で守れない計算 (11,041 m3/h) の基準 | `lab.need` |
| 化学 | 高圧ガス保安法 一般高圧ガス保安規則 [規] | 容器の固定・転倒防止・集合装置 | `lab.gas_supply` |
| 物理 | Lieberman M.A. & Lichtenberg A.J., Principles of Plasma Discharges and Materials Processing [書] | ICP/ECR の基礎式。電子密度と表皮厚 | `real / lab.need` |
| 物理 | Hopwood J. 1992, Plasma Sources Sci. Technol. 1:109 — Review of inductively coupled plasmas | 表皮厚 1.6-3.6 cm。石英管半径 9.9 cm より薄い → 外周に電力が入る | `lab.need` |
| 物理 | Popov O.A. 1989, J. Vac. Sci. Technol. A 7:894 — ECR plasma sources | 2.45 GHz の共鳴磁場 87.5 mT。ECR アームの磁石 | `real.ecr` |
| 物理 | Chen F.F., Introduction to Plasma Physics and Controlled Fusion [書] | 遮断密度 7.4e10 cm-3 の算出 | `lab.need` |
| 物理 | Lafferty J.M. (ed.), Foundations of Vacuum Science and Technology [書] | 粗引き時間と排気速度の式 | `real.need` |
| 物理 | O'Hanlon J.F., A User's Guide to Vacuum Technology [書] | ルーツブースタを重ねる判断。270 m3/h | `real.booster` |
| 物理 | Incropera F.P. & DeWitt D.P., Fundamentals of Heat and Mass Transfer [書] | 炉の昇温 2.50 kW と放熱 0.61 kW | `heat.need` |
| 物理 | ASHRAE Handbook — Fundamentals [書] | 風量と圧力損失、ダクト径 10 m/s | `lab.need` |
| 物理 | Bird R.B., Stewart W.E. & Lightfoot E.N., Transport Phenomena [書] | 灌流回路の圧力損失と流量 | `stations.perfusion` |
| 物理 | Moody L.F. 1944, Trans. ASME 66:671 — Friction factors for pipe flow | 配管の摩擦。冷却水 25.8 L/min の配管径 | `real.chiller` |
| 物理 | Kaye & Laby, Tables of Physical and Chemical Constants [書] | 鋼の比熱 0.49 kJ/kgK など | `heat.need` |
| 物理 | JIS B 8265 圧力容器の構造 [規] | 球殻の肉厚と補強。本体の造形 | `build.shell` |
| 生体力学 | Komi P.V. 1990, J. Biomech. 23 Suppl 1:23 — Relevance of in vivo force measurements | アキレス腱の実測最大 9 kN。安全率 2 → 設計 18 kN | `stations.need` |
| 生体力学 | Wren T.A.L. et al. 2001, Clin. Biomech. 16:245 — Mechanical properties of the human Achilles tendon | 破断応力と弾性率。束の断面積 | `stations.need` |
| 生体力学 | Lieber R.L. & Fridén J. 2000, Muscle Nerve 23:1647 — Functional and clinical significance of skeletal muscle architecture | 羽状角と生理学的断面積。標本の筋束の向き | `capsule.body` |
| 生体力学 | Zajac F.E. 1989, Crit. Rev. Biomed. Eng. 17:359 — Muscle and tendon: properties, models, scaling | 腱と筋の直列ばね。張力治具の剛性 | `stations.booth` |
| 生体力学 | Maganaris C.N. & Paul J.P. 1999, J. Physiol. 521:307 — In vivo human tendon mechanical properties | 伸び 4-5% で塑性域。張力治具の表示範囲 | `stations.booth` |
| 生体力学 | Butler D.L. et al. 1978, Exerc. Sport Sci. Rev. 6:125 — Biomechanics of ligament and tendon | 試験の掴み方。チャック形状 | `sheath.counter` |
| 生体力学 | Woo S.L-Y. et al. 1999 — Tissue engineering of ligament and tendon healing [要] | 移植後の再構築に要る期間 | `README` |
| 生体力学 | Rumian A.P., Wallace A.L. & Birch H.L. 2007, J. Orthop. Res. 25:458 — Tendons and ligaments are anatomically distinct | 鞘の要否の違い | `sheath.sheath` |
| 生体力学 | Thorpe C.T. et al. 2012 — Helical sub-structures in energy-storing tendons [要] | 螺旋構造。組紐の撚り方向 | `stations.braider` |
| 生体力学 | Kastelic J., Galeski A. & Baer E. 1978, Connect. Tissue Res. 6:11 — The multicomposite structure of tendon | 階層構造。束→紐→腱の設計 | `stations.braider` |
| 生体力学 | Alexander R.McN. 1984, Int. J. Robotics Res. 3:49 — The gait of bipedal and quadrupedal animals | フルード数で歩容が決まる | `dogwalk.check` |
| 生体力学 | Hildebrand M. 1965, Science 150:701 — Symmetrical gaits of horses | トロットの接地率 0.5。歩幅を 1 周期 0.220 m とした根拠 | `dogwalk` |
| 生物 | Hill A.V. 1938, Proc. R. Soc. B 126:136 — The heat of shortening and the dynamic constants of muscle | 力-速度関係。刺激時の張力の見積り | `stations.perfusion` |
| 生物 | Huxley A.F. 1957, Prog. Biophys. 7:255 — Muscle structure and theories of contraction | 滑り説。筋束の造形の前提 | `capsule.body` |
| 生物 | Janssen I. et al. 2000, J. Appl. Physiol. 89:81 — Skeletal muscle mass and distribution in 468 men and women | 体重に対する骨格筋 38-42%。標本の質量 | `capsule.need` |
| 生物 | Clarys J.P., Martin A.D. & Drinkwater D.T. 1984, Hum. Biol. 56:459 — Gross tissue weights in the human body by cadaver dissection | 部位ごとの筋量。標本の部位配分 | `capsule.body` |
| 生物 | Schoenfeld B.J. 2010 — Mechanisms of muscle hypertrophy [要] | 刺激と肥大の関係。電気刺激の意味づけ | `stations.perfusion` |
| 生物 | Gollnick P.D. et al. 1972, J. Appl. Physiol. 33:312 — Enzyme activity and fiber composition | 遅筋・速筋の比率。色の差 | `capsule.body` |
| 生物 | Wang Z. et al. 1999, Am. J. Clin. Nutr. 70:80 — Hydration of fat-free body mass | 筋の含水率 73-76%。浸漬液の比重と浮力 | `capsule.need` |
| 生物 | Ward S.R. & Lieber R.L. 2005, J. Biomech. 38:2317 — Density and hydration of fresh muscle tissue | 筋の密度 1.056 g/cm3。質量計算 | `capsule.need` |
| 生物 | Mitchell A.D. et al. 1998 — Body composition analysis [要] | 体組成の測り方。標本の記録板の項目 | `capsule.plate` |
| 生物 | Moore K.L., Dalley A.F. & Agur A.M.R., Clinically Oriented Anatomy [書] | 筋の起始停止。ケーブルの取り付け位置 | `capsule.body` |
| 生物 | Standring S. (ed.), Gray's Anatomy [書] | 胎児姿勢の関節角 | `capsule.body` |
| 生物 | Nishimura T. 2015, Anim. Sci. J. 86:1 — Role of extracellular matrix in muscle tissue | 筋内膜・筋周膜。表面の質感 | `capsule.body の材質` |
| 生物 | Purslow P.P. 2002, Comp. Biochem. Physiol. A 133:947 — The structure and functional significance of variations in the connective tissue | 結合組織の光り方 | `capsule.body の材質` |
| 生物 | Kjaer M. 2004, Physiol. Rev. 84:649 — Role of extracellular matrix in adaptation of tendon and skeletal muscle to mechanical loading | 負荷で結合組織が変わる。刺激条件 | `stations.perfusion` |
| 培養 | Eagle H. 1959, Science 130:432 — Amino acid metabolism in mammalian cell cultures | 基本培地の組成。培地の量 | `heat.need` |
| 培養 | Freshney R.I., Culture of Animal Cells [書] | 交換頻度と無菌操作。3 h ごと 500 mL | `stations.perfusion` |
| 培養 | Vandenburgh H.H. et al. 1988, In Vitro Cell. Dev. Biol. 24:166 — Maintenance of highly contractile tissue-cultured avian skeletal myotubes | 機械刺激で筋管が保たれる | `stations.perfusion` |
| 培養 | Dennis R.G. & Kosnik P.E. 2000, In Vitro Cell. Dev. Biol. Anim. 36:327 — Excitability and isometric contractile properties of mammalian skeletal muscle constructs | 自己組織化した筋構築体の張力 | `stations.perfusion` |
| 培養 | Juhas M. et al. 2014, PNAS 111:5508 — Biomimetic engineered muscle with capacity for vascular integration | 血管との統合。灌流の前提 | `stations.perfusion` |
| 培養 | Madden L. et al. 2015, eLife 4:e04885 — Bioengineered human myobundles mimic clinical responses | ヒト筋束の酸素消費と培地 | `stations.perfusion` |
| 培養 | Khodabukus A. et al. 2019, Biomaterials 198:259 — Electrical stimulation increases hypertrophy and metabolic flux | 刺激条件 (周波数・パルス幅) | `stations.perfusion STIM-3` |
| 培養 | Bursac N., Juhas M. & Rando T.A. 2015, Annu. Rev. Biomed. Eng. 17:217 — Synergizing engineering and biology to treat and model skeletal muscle injury | 厚みと拡散限界 (約 200 um) | `capsule の灌流設計` |
| 培養 | Radisic M. et al. 2006, Tissue Eng. 12:2077 — Oxygen carriers improve cell viability in perfused constructs | 酸素運搬体を入れる根拠。Hb 5 g/dL | `stations.perfusion` |
| 培養 | Lovett M. et al. 2009, Tissue Eng. B 15:353 — Vascularization strategies for tissue engineering | 厚い組織は灌流が要る | `stations.perfusion` |
| 培養 | Ortega-Ribera M. et al. 2022 — Oxygen transport in muscle-on-chip (Fletcher ら含む) [要] / PMC9372644 [検] | 流量を上げても消費は頭打ち。1.5 uL/s 以上で律速が移る | `stations.need` |
| 培養 | Nguyen D. et al. 2019 — Microphysiological flow chamber oxygen consumption [要][検] | 流量と下流酸素濃度の関係 | `stations.need` |
| 培養 | Carrier R.L. et al. 2002, Tissue Eng. 8:175 — Perfusion improves tissue architecture of engineered cardiac muscle | 灌流の有無で構造が変わる | `stations.perfusion` |
| 培養 | Portner R. et al. 2005, J. Biosci. Bioeng. 100:235 — Bioreactor design for tissue engineering | バイオリアクタの制御項目。表示盤の項目 | `stations.perfusion の HMI` |
| 刺激 | Donnelly K. et al. 2010, Tissue Eng. C 16:711 — A novel bioreactor for stimulating skeletal muscle in vitro | 刺激装置の構成。STIM-3 の造形 | `stations.perfusion` |
| 刺激 | Khodabukus A. & Baar K. 2012, Tissue Eng. C 18:349 — Defined electrical stimulation emphasizing excitability | 3 Hz / 250 us の条件 | `stations.perfusion` |
| 刺激 | Fujita H., Nedachi T. & Kanzaki M. 2007, Exp. Cell Res. 313:1853 — Sarcolemmal depolarization-induced contraction | 刺激強度と収縮 | `stations.perfusion` |
| 刺激 | Ito A. et al. 2014, Sci. Rep. 4:4781 — Induction of functional tissue-engineered skeletal muscle constructs by defined electrical stimulation | 長期刺激の効果 | `stations.perfusion` |
| 刺激 | Maffiuletti N.A. 2010, Eur. J. Appl. Physiol. 110:223 — Physiological and methodological considerations for NMES | NMES の用語と条件 | `銘板の表記` |
| 刺激 | Lieber R.L. 1986 — Skeletal muscle adaptability to electrical stimulation [要] | 刺激の長期影響 | `README` |
| 規格 | ISO 14644-1 Cleanrooms — classification of air cleanliness [規] | ブースを ISO 7 とした | `stations.booth` |
| 規格 | ISO 14644-4 Cleanrooms — design, construction and start-up [規] | 人と物の動線を分ける。前室を置く | `clean.anteroom` |
| 規格 | FDA Guidance for Industry: Sterile Drug Products Produced by Aseptic Processing (2004) [規][検] | 室間差圧 10-15 Pa、無菌室は 12.5 Pa 以上 | `clean.need` |
| 規格 | EudraLex Vol.4 Annex 1 (2022) Manufacture of Sterile Medicinal Products [規][検] | 等級間 最低 10 Pa | `clean.need` |
| 規格 | ASHRAE Handbook — HVAC Applications, Ch.18 Clean Spaces [書][検] | エアロックの扉は相互インターロック。開扉時に差圧が落ちる | `clean.anteroom` |
| 規格 | ANSI/AIHA Z9.5 Laboratory Ventilation [規] | ドラフトの面風速と排気 | `lab.hood` |
| 規格 | NFPA 45 Fire Protection for Laboratories Using Chemicals [規] | 換気回数と可燃物の扱い | `lab.need` |
| 規格 | ANSI/ISEA Z358.1 Emergency Eyewash and Shower Equipment [規] | 10 秒以内 = 約 15 m。収納庫から 7.29 m | `lab.need` |
| 規格 | NIOSH Current Intelligence Bulletin 65 (2013) Occupational Exposure to Carbon Nanotubes and Nanofibers [規] | 元素状炭素 1 ug/m3 8h TWA。フードの掲示 | `lab.fiber_hood` |
| 規格 | Poland C.A. et al. 2008, Nature Nanotech. 3:423 — Carbon nanotubes introduced into the abdominal cavity of mice show asbestos-like pathogenicity | 長い繊維の毒性。囲い込みと HEPA | `lab.fiber_hood` |
| 規格 | Donaldson K. et al. 2006, Toxicol. Sci. 92:5 — Carbon nanotubes: a review of their properties in relation to pulmonary toxicology | 呼吸性粉じんの管理 | `lab.fiber_hood` |
| 規格 | EN 1822 / ISO 29463 High efficiency air filters [規] | H14 の捕集率 99.995% | `lab.fiber_hood` |
| 規格 | 労働安全衛生法 特定化学物質障害予防規則 [規] | 局所排気と掲示 | `lab 全体` |
| 規格 | 建築基準法 施行令 第120-121条 (歩行距離・2方向避難) [規] | 通路 1.2 m、出口まで 30 m 以内 | `real.hall` |
| 建築 | 日本建築学会『建築設計資料集成』[書] | 実験施設の寸法計画。機器の前面 900 mm、主通路 1800 mm | `real.hall の通路` |
| 建築 | Neufert E., Architects' Data [書] | 通行 1 人 625 mm、2 人すれ違い 1250 mm。通路 1.2 m の裏取り | `real.hall` |
| 建築 | Panero J. & Zelnik M., Human Dimension & Interior Space [書] | 立位作業面 900-1000 mm、座位 720 mm。机と操作盤の高さ | `console / lab.bench` |
| 建築 | DiBerardinis L.J. et al., Guidelines for Laboratory Design (Wiley) [書] | 実験室の基本寸法とモジュール 3.2 m。架台の列の間隔 | `real.hall` |
| 建築 | Ruys T. (ed.), Handbook of Facilities Planning Vol.1: Laboratory Facilities [書] | 用途別ゾーニングと設備スペース率 (30-40%) | `real.hall の設備帯` |
| 建築 | NIH Design Requirements Manual [規] | 実験室の気流方向と室圧の決め方 | `clean.need` |
| 建築 | WBDG Research Laboratory (Whole Building Design Guide) [規] | 汚染の出る部屋は負圧、清浄室は陽圧 | `lab / clean` |
| 建築 | 建築基準法 施行令 第112条 防火区画 [規] | ガス収納庫と実験室の区画 | `lab.gas_store` |
| 建築 | 建築基準法 施行令 第126条の2 排煙設備 [規] | 高天井の排煙と天井面 | `real.hall` |
| 建築 | 消防法施行令 第21条 自動火災報知設備 [規] | 感知器の配置。天井の点在する検知器 | `lab.detectors` |
| 建築 | NFPA 101 Life Safety Code [規] | 歩行距離と2方向避難の考え方 | `real.hall の出口` |
| 建築 | 日本建築学会『建築物荷重指針・同解説』[書] | 実験室の積載荷重 3,000-5,000 N/m2。機器を置ける根拠 | `real.hall の床` |
| 建築 | 日本建築学会『鋼構造設計規準』[書] | 柱スパンと梁せい。架構の見え方 | `real.hall の鉄骨` |
| 建築 | AISC Steel Construction Manual [書] | H形鋼の断面の比率。梁の造形 | `real.hall の鉄骨` |
| 建築 | Ching F.D.K., Building Construction Illustrated [書] | 折板屋根・デッキプレート・胴縁の納まり | `real.hall の屋根と壁` |
| 建築 | JIS Z 9110 照度基準 [規] | 精密作業 750-1500 lx、一般 300-500 lx。天井灯の台数 | `labview の灯具` |
| 建築 | ISO 8995-1 / CIE S 008 Lighting of work places [規] | 作業面照度と不快グレア | `labview の灯具` |
| 建築 | JIS Z 9101 安全色及び安全標識 [規] | 通路境界の白線、禁止の赤。床の標示 | `process.floor_marks` |
| 建築 | ISO 7010 図記号 — 安全標識 [規] | 非常口と注意の図記号 | `lab.signs` |
| 建築 | ASHRAE Standard 55 Thermal Environmental Conditions [規] | 作業域 23-26 C。空調の設定 | `lab.need` |
| 建築 | ISO 7730 PMV/PPD による温熱環境評価 [規] | 気流 0.25 m/s 以下。吹出しの向き | `clean.anteroom` |
| 建築 | Szokolay S.V., Introduction to Architectural Science [書] | 熱・光・音の基礎。外壁の断熱と窓 | `real.hall` |
| 建築 | Baker N. & Steemers K., Daylight Design of Buildings [書] | 高窓からの昼光。窓面積比 1/7 前後 | `real.hall の高窓` |
| 建築 | Egan M.D., Architectural Acoustics [書] | 機械室の遮音と残響。吸音天井の要否 | `real.hall` |
| 建築 | ISO 3382-3 オープンプランの室内音響 [規] | 広い室の残響。設備音の扱い | `README` |
| 建築 | 日本建築学会 環境基準 AIJES-A002 室内空気質 [規] | 換気量の下限 | `lab.need` |
| 建築 | 国土交通省『建築設備設計基準』[規] | ダクト・配管の空間確保。天井内 600 mm | `real.hall の設備帯` |
| 建築 | Hamilton D.K. & Watkins D.H., Evidence-Based Design for Multiple Building Types [書] | 視線の通る計画。ガラス壁で工程を見せる判断 | `clean.anteroom / booth` |
| ロボ | Raibert M.H., Legged Robots That Balance [書] | 脚ロボットの歩容制御の基礎 | `dogwalk` |
| ロボ | Hoyt D.F. & Taylor C.R. 1981, Nature 292:239 — Gait and the energetics of locomotion in horses | 歩容の切り替えとエネルギー。3 Hz を選んだ根拠 | `dogwalk.check` |
| ロボ | Alexander R.McN. 1989, Physiol. Rev. 69:1199 — Optimization and gaits in the locomotion of vertebrates | フルード数 0.15 → 歩行域 | `dogwalk.check` |
| ロボ | Hutter M. et al. 2016, IROS — ANYmal: a highly mobile and dynamic quadrupedal robot | 点検ロボットの用途と速度域 | `dogwalk` |
| ロボ | Bledt G. et al. 2018, IROS — MIT Cheetah 3 | トロットの接地率と周期 | `dogwalk` |
| ロボ | Winkler A.W. et al. 2018, RA-L 3:1560 — Gait and trajectory optimization | 経路の角を丸めて歩きながら曲がる | `dogwalk.route` |
| ロボ | ISO 10218 / ISO 3691-4 (産業用ロボット・無人搬送車の安全) [規] | 人と同じ床を走る機械の速度と停止 | `dogwalk` |
| ロボ | Siciliano B. & Khatib O. (eds.), Springer Handbook of Robotics [書] | 脚の運動学。足先の滑りの測り方 | `dogwalk.check` |
| 電力 | IEC 60364 / 内線規程 [規] | 主幹 120 A、三相 200 V の選定 | `lab.need` |
| 電力 | Linden D. & Reddy T.B., Handbook of Batteries [書] | カートリッジの容量密度の現実味 | `vial.need` |
| 電力 | IEEE 519 Harmonic control in electrical power systems [規] | 高周波電源の高調波対策 | `real.rf` |
| 電力 | ISO 50001 エネルギーマネジメント [規] | 消費の記録と表示 | `vial.converter の表示` |
| 電力 | IEC 61010-1 測定・制御・試験室用機器の安全 [規] | 非常停止と鍵スイッチ | `console.py` |

</details>


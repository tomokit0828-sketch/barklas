# システム音声（ささやき声）の台本（ElevenLabs 用）

**sys_01・sys_02 は組み込み済み**。残り：**47本**（sys_03・sys_04）。図鑑の読み上げは作らない

## 使い方

1. ElevenLabs の Text to Speech で、**前にシステム音声（Menu・Confirmed・Skin equipped など）で使ったささやき声**を選ぶ
2. `sys_01.txt` の中身をそのまま貼って生成 → mp3 をダウンロード（Eleven v3 なら `_v3.txt` の方）
3. そろったら、このチャットに mp3 を送ってください。こちらで1本ずつに切り、前のシステム音声と同じ音量にそろえて組み込みます
4. **コードの配線は済んでいます**。音声が入ったものから自動で鳴ります（入るまでは今までどおり無音）

声の設定：前のシステム音声と同じ（低めの Stability で、ささやき・平坦・機械的に）。Speed 1.0

注意：行の順番を変えたり、足したり消したりしないでください。読み方のため、全部大文字の名前は普通の書き方にしてあります（MNLTH→Monolith、3D→Three D、II→Two、-40C→minus forty degrees）

### sys_01（24本・314字）
内容：メニュー・設定・知らせ・警告・様式の名前

1. `menu_kicks` Kicks.　（メニュー：スニーカー）
2. `menu_holo` Hologram.　（メニュー：ホロ）
3. `set_hazard` Hazard effects.　（設定：危険な演出）
4. `set_bgm` Music.　（設定：BGM）
5. `set_style` Style.　（設定：様式）
6. `set_senses` Senses.　（設定：外の情報）
7. `val_shuffle` Shuffle.　（値：シャッフル）
8. `note_bgm_off` Music off.　（知らせ：BGMを止めた）
9. `note_low_light` Low light. Charging.　（知らせ：光が少ないので充電）
10. `note_no_kicks` No kicks found.　（知らせ：スニーカーなし）
11. `note_senses_on` Senses online.　（知らせ：外の情報を使う）
12. `note_senses_off` Senses offline.　（知らせ：外の情報を使わない）
13. `note_mood_set` Mood locked. Auto off.　（知らせ：きもちを決めた（おまかせオフ））
14. `warn_unstable` Warning. Core unstable.　（警告：崩れそう（揺らしすぎ））
15. `alert_berserk` Alert. Berserk mode.　（警告：バーサーカーモード）
16. `bzk_shrunk` Energy depleted. Compact form.　（放電のあと小さくなった）
17. `bzk_restored` Full size restored.　（元の大きさに戻った）
18. `scat_breach` Containment breach.　（崩れた（液体になった））
19. `scat_reform` Form restored.　（形に戻った）
20. `sty_animus` Animus.　（様式の名前）
21. `sty_clonex` Clone X.　（様式の名前）
22. `sty_punks` Punks.　（様式の名前）
23. `sty_mnlth` Monolith.　（様式の名前）
24. `sty_cyber` Cyber.　（様式の名前）

```
Kicks. <break time="1.5s" />
Hologram. <break time="1.5s" />
Hazard effects. <break time="1.5s" />
Music. <break time="1.5s" />
Style. <break time="1.5s" />
Senses. <break time="1.5s" />
Shuffle. <break time="1.5s" />
Music off. <break time="1.5s" />
Low light. Charging. <break time="1.5s" />
No kicks found. <break time="1.5s" />
Senses online. <break time="1.5s" />
Senses offline. <break time="1.5s" />
Mood locked. Auto off. <break time="1.5s" />
Warning. Core unstable. <break time="1.5s" />
Alert. Berserk mode. <break time="1.5s" />
Energy depleted. Compact form. <break time="1.5s" />
Full size restored. <break time="1.5s" />
Containment breach. <break time="1.5s" />
Form restored. <break time="1.5s" />
Animus. <break time="1.5s" />
Clone X. <break time="1.5s" />
Punks. <break time="1.5s" />
Monolith. <break time="1.5s" />
Cyber.
```

### sys_02（27本・237字）
内容：BGM の曲名（選曲の一覧・決めたとき）

1. `bgm_bgm4` Rimowa.　（BGMの曲名）
2. `bgm_bgm35` Minting.　（BGMの曲名）
3. `bgm_bgm5` Rimowa Two.　（BGMの曲名）
4. `bgm_bgm6` Afterglow.　（BGMの曲名）
5. `bgm_bgm8` Drift.　（BGMの曲名）
6. `bgm_bgm9` Geisai.　（BGMの曲名）
7. `bgm_bgm11` Three D Files.　（BGMの曲名）
8. `bgm_bgm3` Highlight.　（BGMの曲名）
9. `bgm_bgm1` Exodus.　（BGMの曲名）
10. `bgm_bgm2` Challenge.　（BGMの曲名）
11. `bgm_bgm12` Clone X.　（BGMの曲名）
12. `bgm_bgm14` Mechanics.　（BGMの曲名）
13. `bgm_bgm15` Party.　（BGMの曲名）
14. `bgm_bgm16` Horizon.　（BGMの曲名）
15. `bgm_bgm18` Animus.　（BGMの曲名）
16. `bgm_bgm20` Spotlight.　（BGMの曲名）
17. `bgm_bgm21` Exodus Three.　（BGMの曲名）
18. `bgm_bgm22` Mixtape.　（BGMの曲名）
19. `bgm_bgm24` Arrival.　（BGMの曲名）
20. `bgm_bgm25` Arrival Two.　（BGMの曲名）
21. `bgm_bgm26` Trial.　（BGMの曲名）
22. `bgm_bgm27` Showcase.　（BGMの曲名）
23. `bgm_bgm28` Film.　（BGMの曲名）
24. `bgm_bgm30` Creators.　（BGMの曲名）
25. `bgm_bgm32` Ultima.　（BGMの曲名）
26. `bgm_bgm33` Evolution.　（BGMの曲名）
27. `bgm_bgm34` Exodus Two.　（BGMの曲名）

```
Rimowa. <break time="1.5s" />
Minting. <break time="1.5s" />
Rimowa Two. <break time="1.5s" />
Afterglow. <break time="1.5s" />
Drift. <break time="1.5s" />
Geisai. <break time="1.5s" />
Three D Files. <break time="1.5s" />
Highlight. <break time="1.5s" />
Exodus. <break time="1.5s" />
Challenge. <break time="1.5s" />
Clone X. <break time="1.5s" />
Mechanics. <break time="1.5s" />
Party. <break time="1.5s" />
Horizon. <break time="1.5s" />
Animus. <break time="1.5s" />
Spotlight. <break time="1.5s" />
Exodus Three. <break time="1.5s" />
Mixtape. <break time="1.5s" />
Arrival. <break time="1.5s" />
Arrival Two. <break time="1.5s" />
Trial. <break time="1.5s" />
Showcase. <break time="1.5s" />
Film. <break time="1.5s" />
Creators. <break time="1.5s" />
Ultima. <break time="1.5s" />
Evolution. <break time="1.5s" />
Exodus Two.
```

### sys_03（24本）
内容：きもちの系統の名前（FEEL の一覧）

1. `w_joy` Joy.
2. `w_anger` Anger.
3. `w_sorrow` Sorrow.
4. `w_fear` Fear.
5. `w_surprise` Surprise.
6. `w_love` Love.
7. `w_calm` Calm.
8. `w_thought` Thought.
9. `w_social` Social.
10. `w_body` Body.
11. `w_fluid` Fluid.
12. `w_comic` Comic.
13. `w_core` Core.
14. `w_vessel` Vessel.
15. `w_phase` Phase.
16. `w_spirit` Spirit.
17. `w_cyber` Cyber.
18. `w_senses` Senses.
19. `w_bond` Bond.
20. `w_instinct` Instinct.
21. `w_time` Time.
22. `w_play` Play.
23. `w_heart` Heart.
24. `w_sounds` Sounds.

```
Joy. <break time="1.5s" />
Anger. <break time="1.5s" />
Sorrow. <break time="1.5s" />
Fear. <break time="1.5s" />
Surprise. <break time="1.5s" />
Love. <break time="1.5s" />
Calm. <break time="1.5s" />
Thought. <break time="1.5s" />
Social. <break time="1.5s" />
Body. <break time="1.5s" />
Fluid. <break time="1.5s" />
Comic. <break time="1.5s" />
Core. <break time="1.5s" />
Vessel. <break time="1.5s" />
Phase. <break time="1.5s" />
Spirit. <break time="1.5s" />
Cyber. <break time="1.5s" />
Senses. <break time="1.5s" />
Bond. <break time="1.5s" />
Instinct. <break time="1.5s" />
Time. <break time="1.5s" />
Play. <break time="1.5s" />
Heart. <break time="1.5s" />
Sounds.
```

### sys_04（23本）
内容：見え方の項目（DISPLAY・ホロの体の色）・スニーカーの名前（KICKS の一覧。種族と同じ名前はスキンの声を使う）

1. `w_color` Color.
2. `w_dots` Dots.
3. `w_shape` Shape.
4. `w_move` Move.
5. `w_glow` Glow.
6. `w_hue` Hue.
7. `w_mode` Mode.
8. `w_sat` Saturation.
9. `w_light` Light.
10. `w_all` All.
11. `w_cybrstomper` Cyber Stomper.
12. `w_nzxt` N-Z-X-T.
13. `w_xevolution` X Evolution.
14. `w_mkpigeon` M-K Pigeon.
15. `w_kminuspigeon` K-Minus Pigeon.
16. `w_colorways` Colorways.
17. `w_evo` Evo.
18. `w_arhelmet` A-R Helmet.
19. `w_pigeonff` Pigeon F-F.
20. `w_pigeonog` Pigeon O-G.
21. `w_clonexvial` Clone X Vial.
22. `w_fewobox` Fewo Box.
23. `w_arhoodie` A-R Hoodie.

```
Color. <break time="1.5s" />
Dots. <break time="1.5s" />
Shape. <break time="1.5s" />
Move. <break time="1.5s" />
Glow. <break time="1.5s" />
Hue. <break time="1.5s" />
Mode. <break time="1.5s" />
Saturation. <break time="1.5s" />
Light. <break time="1.5s" />
All. <break time="1.5s" />
Cyber Stomper. <break time="1.5s" />
N-Z-X-T. <break time="1.5s" />
X Evolution. <break time="1.5s" />
M-K Pigeon. <break time="1.5s" />
K-Minus Pigeon. <break time="1.5s" />
Colorways. <break time="1.5s" />
Evo. <break time="1.5s" />
A-R Helmet. <break time="1.5s" />
Pigeon F-F. <break time="1.5s" />
Pigeon O-G. <break time="1.5s" />
Clone X Vial. <break time="1.5s" />
Fewo Box. <break time="1.5s" />
A-R Hoodie.
```


## ElevenLabs の設定（元の声と同じにする）
- 声：Laura - Enthusiast Quirky Attitude、モデル v4
- **Stability 0・Similarity 100**（元の声の設定。2026-11-23 の KAIJU などのファイル名 `_s0_sim100_v4` より）
- Stability 100・Similarity 0 にすると、声がこもって息っぽさが減り、響きも約1.5半音低くなる

## 組み込むときの加工
**2026-12-15 の Stability 100・Similarity 100（ファイル名 `_s100_sim100_v4`）** は元の声に近い（響きの差は約2%）。元と同じく4半音下げるだけで合う。
Kicks・Hologram・Hazard effects・Music・Style・Senses・Shuffle・Music off の8本はこの設定で作り直して差し替え済み（150Hz・110Hz ハイパス、3.3kHz +9dB、7kHz −4dB）。

元の声（s0・sim100）の場合：ピッチを **4半音下げる**だけ（rubberband pitch=0.7937、響きも一緒に下がる）。既存の81本はすべてこれ。

s100・sim0 で作った声の場合（sys_01・sys_02 の51本）は、設定の違いを埋めるために次のようにした：
- WORLD で分析し、声の高さは **4半音下げ**、響き（フォルマント）は **0.866倍**（約2.5半音下げ）にとどめる
- 話す速さ **1.13倍**、非周期成分を 45% 雑音側へ寄せて息っぽさを足す
- 190Hz・130Hz のハイパス、3.3kHz +7dB、7kHz −4dB、7.6kHz ローパス×2、軽いコンプレッサー（比 3）

共通：音量は項目名（menu・set・val・ui・sty・bgm・w）**−23.3 LUFS**、知らせ・警告（note・warn・alert・bzk・scat）**−19.7 LUFS**。声はすぐ始め、後ろに約0.1秒の無音。44.1kHz・モノラル・96kbps の mp3

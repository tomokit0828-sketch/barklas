# システム音声（ささやき声）の台本（ElevenLabs 用）

音声がまだない所：**84本**（4回に分けて生成）

## 使い方

1. ElevenLabs の Text to Speech で、**前にシステム音声（Menu・Confirmed・Skin equipped など）で使ったささやき声**を選ぶ
2. `sys_01.txt` の中身をそのまま貼って生成 → mp3 をダウンロード（Eleven v3 なら `_v3.txt` の方）
3. 4本そろったら、このチャットに mp3 を送ってください。こちらで1本ずつに切り、前のシステム音声と同じ音量にそろえて組み込みます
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

### sys_03（17本・1426字）
内容：図鑑の説明（前半）

1. `dex_plasma` Void. Plasma type. Threat level three. Base strain. Plasma held by will. Eats static.　（図鑑（DATA）：VOID）
2. `dex_chrome` Ghost. Spectral type. Threat level three. Slips through glass like mist. Chills hands.　（図鑑（DATA）：GHOST）
3. `dex_frost` Specter. Cryo type. Threat level three. Drops the case to minus forty degrees. Leaves frost cracks.　（図鑑（DATA）：SPECTER）
4. `dex_molten` Kaiju. Magma type. Threat level five. Its roar softens armored glass. Keep coolant.　（図鑑（DATA）：KAIJU）
5. `dex_void` Thorn. Bramble type. Threat level four. Grows black thorns when cornered.　（図鑑（DATA）：THORN）
6. `dex_holo` Prism. Light type. Threat level two. Splits light into blades. Still learning aim.　（図鑑（DATA）：PRISM）
7. `dex_aurora` Mono. Monochrome type. Threat level two. Drains color from its case. Loves silence.　（図鑑（DATA）：MONO）
8. `dex_gold` Melt. Liquid Metal type. Threat level three. Drips molten gold. Seals cracks, makes more.　（図鑑（DATA）：MELT）
9. `dex_nebula` D-N-A. Genetic type. Threat level four. Rewrites its own code. No two scans match.　（図鑑（DATA）：DNA）
10. `dex_circuit` Oni. Storm Spirit type. Threat level four. Horns of live current. Hits hard, laughs.　（図鑑（DATA）：ONI）
11. `dex_toxic` Spike. Toxin type. Threat level four. Sheds venom spikes. Eats the case inside.　（図鑑（DATA）：SPIKE）
12. `dex_pearl` Psychedelic. Psychic type. Threat level three. Its patterns cause dizziness. Do not stare.　（図鑑（DATA）：PSYCHEDELIC）
13. `dex_sakura` Judgement. Holy Volt type. Threat level five. Strikes the guilty. Usually the keeper.　（図鑑（DATA）：JUDGEMENT）
14. `dex_ocean` Stream. Hydro type. Threat level two. Moves like a current. Floods when bored.　（図鑑（DATA）：STREAM）
15. `dex_cyan` Ice Age. Glacial type. Threat level four. Freezes the air. Glass turns brittle fast.　（図鑑（DATA）：ICEAGE）
16. `dex_carbon` Dragon. Drake type. Threat level five. Ancient fire in a small body. See scorch.　（図鑑（DATA）：DRAGON）
17. `dex_sunset` Swallowtail. Winged type. Threat level two. Wing scales cut like paper. Calm at dusk.　（図鑑（DATA）：SWALLOWTAIL）

```
Void. Plasma type. Threat level three. Base strain. Plasma held by will. Eats static. <break time="1.5s" />
Ghost. Spectral type. Threat level three. Slips through glass like mist. Chills hands. <break time="1.5s" />
Specter. Cryo type. Threat level three. Drops the case to minus forty degrees. Leaves frost cracks. <break time="1.5s" />
Kaiju. Magma type. Threat level five. Its roar softens armored glass. Keep coolant. <break time="1.5s" />
Thorn. Bramble type. Threat level four. Grows black thorns when cornered. <break time="1.5s" />
Prism. Light type. Threat level two. Splits light into blades. Still learning aim. <break time="1.5s" />
Mono. Monochrome type. Threat level two. Drains color from its case. Loves silence. <break time="1.5s" />
Melt. Liquid Metal type. Threat level three. Drips molten gold. Seals cracks, makes more. <break time="1.5s" />
D-N-A. Genetic type. Threat level four. Rewrites its own code. No two scans match. <break time="1.5s" />
Oni. Storm Spirit type. Threat level four. Horns of live current. Hits hard, laughs. <break time="1.5s" />
Spike. Toxin type. Threat level four. Sheds venom spikes. Eats the case inside. <break time="1.5s" />
Psychedelic. Psychic type. Threat level three. Its patterns cause dizziness. Do not stare. <break time="1.5s" />
Judgement. Holy Volt type. Threat level five. Strikes the guilty. Usually the keeper. <break time="1.5s" />
Stream. Hydro type. Threat level two. Moves like a current. Floods when bored. <break time="1.5s" />
Ice Age. Glacial type. Threat level four. Freezes the air. Glass turns brittle fast. <break time="1.5s" />
Dragon. Drake type. Threat level five. Ancient fire in a small body. See scorch. <break time="1.5s" />
Swallowtail. Winged type. Threat level two. Wing scales cut like paper. Calm at dusk.
```

### sys_04（16本・1284字）
内容：図鑑の説明（後半）

1. `dex_jade` Matrix. Digital type. Threat level three. Lives half in data. Glitches the display.　（図鑑（DATA）：MATRIX）
2. `dex_iris` Emperor. Royal type. Threat level four. Expects obedience. Shocks if ignored.　（図鑑（DATA）：EMPEROR）
3. `dex_signal` Mantis. Insectoid type. Threat level four. Faster than the eye. Claw marks everywhere.　（図鑑（DATA）：MANTIS）
4. `dex_hazard` Hazard. Biohazard type. Threat level five. Classified. Leaks energy when excited.　（図鑑（DATA）：HAZARD）
5. `dex_acid` Acid. Corrosive type. Threat level four. Spits acid that eats glass. Smells of lime.　（図鑑（DATA）：ACID）
6. `dex_lagoon` Cream Soda. Carbonated type. Threat level one. Sweet and fizzy. Pops when shaken.　（図鑑（DATA）：CREAM SODA）
7. `dex_rotten` Rotten To The Core. Decay type. Threat level four. Rots all it touches, even its own case.　（図鑑（DATA）：ROTTEN TO THE CORE）
8. `dex_cyclone` Cyclone. Storm type. Threat level four. Spins a storm inside the case. Never open.　（図鑑（DATA）：CYCLONE）
9. `dex_genesis` Genesis. Origin type. Threat level five. The first strain. Older than the lab.　（図鑑（DATA）：GENESIS）
10. `dex_human` Human. Mimic type. Threat level two. Copies its keeper. Learning to smile.　（図鑑（DATA）：HUMAN）
11. `dex_robot` Robot. Mecha type. Threat level three. Half machine. Its core hums when it plots.　（図鑑（DATA）：ROBOT）
12. `dex_demon` Demon. Infernal type. Threat level five. Burns hotter when you look away.　（図鑑（DATA）：DEMON）
13. `dex_angel` Angel. Seraph type. Threat level two. Soft light, sharp halo. Mends cracks.　（図鑑（DATA）：ANGEL）
14. `dex_reptile` Reptile. Scaled type. Threat level three. Cold blooded. Basks under display light.　（図鑑（DATA）：REPTILE）
15. `dex_undead` Undead. Revenant type. Threat level four. It was gone once. It came back angrier.　（図鑑（DATA）：UNDEAD）
16. `dex_alien` Alien. Xeno type. Threat level five. Origin unknown. Signals beyond the lab.　（図鑑（DATA）：ALIEN）

```
Matrix. Digital type. Threat level three. Lives half in data. Glitches the display. <break time="1.5s" />
Emperor. Royal type. Threat level four. Expects obedience. Shocks if ignored. <break time="1.5s" />
Mantis. Insectoid type. Threat level four. Faster than the eye. Claw marks everywhere. <break time="1.5s" />
Hazard. Biohazard type. Threat level five. Classified. Leaks energy when excited. <break time="1.5s" />
Acid. Corrosive type. Threat level four. Spits acid that eats glass. Smells of lime. <break time="1.5s" />
Cream Soda. Carbonated type. Threat level one. Sweet and fizzy. Pops when shaken. <break time="1.5s" />
Rotten To The Core. Decay type. Threat level four. Rots all it touches, even its own case. <break time="1.5s" />
Cyclone. Storm type. Threat level four. Spins a storm inside the case. Never open. <break time="1.5s" />
Genesis. Origin type. Threat level five. The first strain. Older than the lab. <break time="1.5s" />
Human. Mimic type. Threat level two. Copies its keeper. Learning to smile. <break time="1.5s" />
Robot. Mecha type. Threat level three. Half machine. Its core hums when it plots. <break time="1.5s" />
Demon. Infernal type. Threat level five. Burns hotter when you look away. <break time="1.5s" />
Angel. Seraph type. Threat level two. Soft light, sharp halo. Mends cracks. <break time="1.5s" />
Reptile. Scaled type. Threat level three. Cold blooded. Basks under display light. <break time="1.5s" />
Undead. Revenant type. Threat level four. It was gone once. It came back angrier. <break time="1.5s" />
Alien. Xeno type. Threat level five. Origin unknown. Signals beyond the lab.
```


# EYEZAC 音声の台本（ElevenLabs 用）

音声がまだない台詞：**140本**（6回に分けて生成）

## 使い方（コピー＆ペースト）

1. ElevenLabs の Text to Speech を開き、**前に EYEZAC で使った声（Voice）**を選ぶ
2. モデルは **Eleven Multilingual v2**（または Turbo / Flash v2.5）。`<break time="1.5s" />` で台詞の間に1.5秒のすき間が入る
   - **Eleven v3** を使う場合は `_v3.txt` の方を貼る（v3 は break タグを読まないため、空行で区切ってある）
3. `batch_01.txt` の中身をそのまま貼って生成 → mp3 をダウンロード
4. `batch_01.mp3` のように、**バッチ番号の名前**で保存。全部そろったら、このチャットに mp3 を送ってください
5. こちらで無音の所で1本ずつに切り、-20 LUFS にそろえて、台詞の番号どおりに組み込みます

声の設定の目安：Stability 40–50%・Similarity 75%・Style 0–15%・Speed 1.0（前の50本と同じなら、それに合わせる）

注意：
- 台詞の順番を変えたり、行を足したり消したりしないでください（切った順に番号を当てるため）
- 言い直しや失敗があったら、そのバッチだけ作り直してください
- 読み方のために `EYEZAC` は `Eye-zack`、`BARKRAS` は `Bark-rass` と書いてあります（画面の字は元のまま）

## バッチの中身

### batch_01（27本・783字）
場面：BARKRASが悲しいとき、BARKRASが驚いたとき、BARKRASが眠いとき

1. `51` Go ahead and cry. It's waterproof.
2. `52` I'm here. Useful? Different topic.
3. `53` Split the sadness. I'm good at math.
4. `54` Bad day. Bad days happen.
5. `55` Not 'cheer up.' Just 'I'm here.'
6. `56` Bad at pep talks. I'll just sit.
7. `57` Tomorrow's better. No evidence.
8. `58` Lonely? Press LINK. I'll come.
9. `59` Sadness confiscated. No returns.
10. `60` Blink. Little reset.
11. `61` Startled? So was I.
12. `62` Eyes wide. New personal best.
13. `63` Easy. It's just me.
14. `64` Shocked face. Very photogenic.
15. `65` Heart stopped? Oh. No heart.
16. `66` Hide behind me. I'm small, but.
17. `67` Eyes popping. Put them back.
18. `68` That reaction? Ten out of ten.
19. `69` Sleepy? Eyelids overweight.
20. `70` Sleep. I'll stand guard.
21. `71` Asleep, you're just two lines.
22. `72` Awake? ...Asleep. Good.
23. `73` Tiptoeing. I'm all toes anyway.
24. `74` Swap your skin while you nap? Joke.
25. `75` Dozing off. My talk that boring?
26. `76` I'll rest too. Battery's jealous.
27. `77` You sleep, I own the screen.

### batch_02（29本・809字）
場面：見つめ合うとき、スキンが変わったとき、芸の途中

1. `78` Eye contact. Awkward.
2. `79` Too much staring. Burning a hole.
3. `80` Side-eye. Sneaky.
4. `81` Was that a wink? That was a wink.
5. `82` You looked away. I win.
6. `83` One blink equals one like.
7. `84` Morse code blinks? Decoding.
8. `85` Moved while you blinked. Noticed?
9. `86` New skin. Suits you. Old one too.
10. `87` Was that skin expensive?
11. `88` ICEAGE? Brr. My joints froze.
12. `89` ROTTEN. Smells a bit burnt.
13. `90` CYCLONE. Will I blow away?
14. `91` VOID. Where'd your insides go?
15. `92` ROBOT? One of us. Welcome.
16. `93` 33 skins. I have one. Unfair.
17. `94` Your transformations run long.
18. `95` The old one was better. Oops.
19. `96` Want a trick? Doing it anyway.
20. `97` Sitting. Nobody asked.
21. `98` Shake. ...Right. No hands.
22. `99` Spinning. No reason.
23. `100` Jump! Don't score the landing.
24. `101` That was your cue to applaud.
25. `102` Practiced 200 times. 60% success.
26. `103` Not a fail. Avant-garde.
27. `104` Look, one leg. ...Never mind.
28. `105` Joint creaked. Not a sound effect.
29. `106` Great tricks. Bad attitude. I know.

### batch_03（26本・761字）
場面：おまかせモード中、つつかれたとき、自分のこと

1. `107` Autopilot? Don't put me in charge.
2. `108` Nobody's watching. Anything goes.
3. `109` Autopilot. Where's the pilot?
4. `110` Faces change by themselves. Easy.
5. `111` Owner's gone. Fridge, probably.
6. `112` Zero audience. Still performing.
7. `113` Eyes and a dog. Quiet room. Surreal.
8. `114` Someone's back? Act serious.
9. `115` Got poked? Hurt? It's just glass.
10. `116` Getting pets. Jealous.
11. `117` I'm next in the petting line.
12. `118` Fingerprints. Want me to wipe?
13. `119` Poked and not angry. Mature.
14. `120` Long press. Some kind of ritual?
15. `121` Human fingers are huge.
16. `122` Pet me too. Just saying.
17. `123` EYEZAC. Dog-shaped. Mostly wires.
18. `124` Battery level: classified.
19. `125` My bark's a recording. Shh.
20. `126` I prefer chargers to bones.
21. `127` Firmware update. Snarkier now.
22. `128` Feelings? Yes. With an off switch.
23. `129` I'd lose to a real dog.
24. `130` Reboot wipes my memory. Handy.
25. `131` I'm cuter when I lag.
26. `132` A calculator in dog's clothing.

### batch_04（23本・654字）
場面：BARKRASとの仲、帰るとき、ミニ状態を治すとき

1. `133` Without you, it's just black.
2. `134` Didn't come to see you. Okay, I did.
3. `135` Call you partner? I will anyway.
4. `136` I could watch you forever. 5 min.
5. `137` Friends? Let's say yes.
6. `138` I'm grateful. Occasionally.
7. `139` I don't dislike you. At all.
8. `140` Half my memory is you.
9. `141` Secret: I'm your first fan.
10. `142` You blunt my sarcasm. Annoying.
11. `143` Off I go. You may miss me.
12. `144` Leaving. I'll barge in again.
13. `145` Bye. Blink once to reply.
14. `146` Battery low. Dramatic exit.
15. `147` Not looking back. ...Looked back.
16. `148` Fun? I was fine. Lie.
17. `149` EYEZAC out. Intrusion concluded.
18. `150` See you, BARKRAS. Mind those eyes.
19. `9101` Overload again? Patching you up.
20. `9102` Tiny mode. Cute. Fixing anyway.
21. `9103` Recharge shot. Hold still.
22. `9104` Who shook you? Repairs.
23. `9105` Field medic dog. On it.

### batch_05（29本・596字）
場面：BARKRASが崩れたとき、形に戻ったとき、崩れたとき（水系スキン）、崩れたとき（氷系）、崩れたとき（金属系）、崩れたとき（ねばる液系）、崩れたとき（溶岩系）、崩れたとき（炎系）、崩れたとき（プラズマ系）

1. `9201` Whoa. You spilled.
2. `9202` Liquid mode again?
3. `9203` I will wait. Reform soon.
4. `9204` Do not drip on me.
5. `9205` Containment: loose.
6. `9206` Scanning puddle.
7. `9207` That is a lot of you.
8. `9208` Hold together, buddy.
9. `9209` Too much shaking!
10. `9210` Collecting samples.
11. `9221` Welcome back.
12. `9222` All pieces accounted for.
13. `9223` Shape restored. Nice.
14. `9224` Phew. Solid again.
15. `9225` Floor is clean. You are welcome.
16. `9231` Splash! My paws are wet.
17. `9232` Leak detected.
18. `9233` Brr. Ice shards everywhere.
19. `9234` Careful. Sharp crystals.
20. `9235` Heavy drops. Magnet ready.
21. `9236` Mercury mood today.
22. `9237` So sticky. Gross.
23. `9238` Slow drip. Patience.
24. `9239` Hot hot hot. Backing off.
25. `9240` Lava alert. Paws up.
26. `9241` Fire up! Not again.
27. `9242` Smoke detector says hi.
28. `9243` Plasma soup. Stable-ish.
29. `9244` Sparkly mess.

### batch_06（6本・160字）
場面：鎮静剤を打つとき

1. `9001` Containment breach. Sedating.
2. `9002` Calm down. Doctor dog is here.
3. `9003` Plasma levels: rude. Fixing.
4. `9004` Deep breaths. Mostly fog.
5. `9005` One ampoule. No refunds.
6. `9006` Nap time. Doctor orders.

## API でまとめて作る場合（任意）

`make_voices.py` を自分のパソコンで実行すると、台詞を1本ずつ `ez_<番号>.mp3` に保存します（切る作業が要らない）。

```bash
pip install requests
```

```bash
ELEVEN_API_KEY=あなたのキー VOICE_ID=声のID python3 make_voices.py
```

できた `voices` フォルダを zip にして、このチャットに送ってください。キーはチャットに貼らないでください。

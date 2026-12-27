# RTFKT ゴーグル

`goggles.py` 着用者の顔を測って、ヘッドギアのバンドの下に収まるゴーグルを作る。`fit_check.py` 顔・ヘッドギア・バックパックとの干渉を調べる。

- **X**: ロゴの稲妻 4 本を上下左右に反転し、中心から四隅へ伸ばした。5.5 mm せり上がるアルマイトの枠、紫のガラス窓、前へ突き出すレンズ。
- **左右の役割**: 着用者の右側は排気の溝と調整ダイヤル、左側は無地の奥行きセンサー窓と小さな印刷ロゴ。上の 2 本にカメラ 2 個ずつ、下の 2 本にカメラと赤外線を 1 個ずつ。
- **素材**: 細かいシボの黒い樹脂、角が少し擦れたアルマイト、織りのストラップ。むらと擦れは Blender の手続き型なので GLB には入らない。
- **光**: 窓の縁の細い線と表示灯だけ(`Gog_Glow`)。`lab_coat/outfit.py` の場面ではバックパックの拍に合わせて明滅する。
- **接触**: 顔のクッション、耳の上と後頭部のストラップだけ(最大 3 mm 程度の食い込み)。クッションは目尻のまつ毛にも触れる。

着用者とヘッドギアの本体は、このリポジトリに含めていない。

## Pushed up on the forehead

`lift.py` moves the goggles like ski goggles: the front goes out, up 7.8 cm and tips back 12 degrees, the arms fold 50 degrees at their hinges, the foam
gives way against the headgear. `rubber.py` treats the strap as a rubber band (Hooke's tension, contact with the head, friction 0.3, constant volume).
In the rigged GLB (`lab_coat/rig.py`) this is the clip `Goggles_Up`; any frame between 25 and 60 is a height in between.

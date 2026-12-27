"""この研究所の数値と造形の根拠にした文献。

  使い方: python refs.py          → 分野ごとの一覧と件数
          python refs.py md       → README に貼る表
          python refs.py check    → 各モジュールの .json と突き合わせ、根拠の無い値を挙げる

  列は (分野, 文献, そこから取った値・考え方, 反映先)。
  末尾の印 — [検] この会話で検索して確かめた / [書] 書籍・教科書 / [規] 規格・公的指針 /
            [要] 要旨だけを読んだ / 無印 既知の古典 (原文は未取得)。
  実在しない文献は載せない。確かめ切れていないものは [要] を付けてある。"""

REFS=[
# ── 炭素繊維・CNT の力学と紡績 ───────────────────────────────────────────────
('繊維','Iijima S. 1991, Nature 354:56 — Helical microtubules of graphitic carbon','CNT そのものの発見。直径 1-50 nm の同軸管という前提','kit/product 全体'),
('繊維','Baughman R.H. et al. 2002, Science 297:787 — Carbon nanotubes: the route toward applications','CNT 集合体の強度は単体の 1/10 以下に落ちる。束ねる設計の前提','stations.braider'),
('繊維','Ericson L.M. et al. 2004, Science 305:1447 — Macroscopic, neat SWNT fibers','湿式紡糸繊維の比強度の初期値 0.05-0.5 N/tex [検]','stations.need'),
('繊維','Koziol K. et al. 2007, Science 318:1892 — High-performance carbon nanotube fiber','短いつかみ長さでの高強度 (9 N/tex) は比較に使えない [検]','stations.need の安全率'),
('繊維','Behabtu N. et al. 2013, Science 339:182 — Strong, light, multifunctional fibers of CNT','酸紡糸繊維の密度 1.3 g/cm3 と導電率。繊維の見かけ密度','product.fiber'),
('繊維','Mikhalchan A. & Vilatela J.J. 2021, arXiv:2105.02554 — A perspective on high-performance CNT fibres for structural composites','N/tex で書くべき理由と、直紡繊維の実力 1.5 N/tex [検]','stations.need'),
('繊維','Vilatela J.J. & Windle A.H. 2010, Adv. Mater. 22:4959 — Yarn-like CNT fibres','紡糸繊維の破断は束の滑りで決まる。撚りが要る理由','stations.braider'),
('繊維','Zhang X. et al. 2022, Nanomaterials 12:3362 — Multiscale CNT fibers: preparation and strength','整列度 80% の連続糸で 1.77 N/tex [検]','stations.need'),
('繊維','Jiang K., Li Q. & Fan S. 2002, Nature 419:801 — Spinning continuous carbon nanotube yarns','アレイから直接引き出す紡糸。巻取機の引き出し方','process.winder'),
('繊維','Zhang M. et al. 2004, Science 306:1358 — Multifunctional CNT yarns by downsizing an ancient technology','撚り角 15-20 度が最大強度 [検]。組紐の打ち数','stations.braider'),
('繊維','Miao M. 2013, Carbon 54:1 — Yarn spun from carbon nanotube forests','撚りと径の関係、充填率 0.6 前後','stations.need'),
('繊維','Hearle J.W.S., Grosberg P. & Backer S., Structural Mechanics of Fibers, Yarns and Fabrics [書]','撚り構造の伝達率。束 96 本 → 伝達率 0.575 の根拠','stations.need'),
('繊維','Vu-Khanh T. & Durville D. 2015 — Finite element simulation of textile braiding','24 打組紐の幾何と打ち数の決め方','stations.braider'),
('繊維','Jenkins D.H.R. 1978, J. Bone Joint Surg. 60-B:520 — The repair of cruciate ligaments with flexible carbon fibre','裸の炭素繊維は体内で断片化する。鞘を着ける理由','sheath.sheath'),
('繊維','Amis A.A. 1988, J. Bone Joint Surg. 70-B:838 — Filamentous carbon fibre in ligament reconstruction','断片の大きさと数の管理。20 um 超 25 個/mL の上限','sheath.counter'),
('繊維','Rajan G. et al. 2016 — Wet-spun CNT fibre mechanical testing standards [要]','試験つかみ長さと値の比較可能性','stations.need'),
('繊維','Wang J.N. et al. 2014, Nature Commun. 5:3848 — High-strength CNT fibre-like ribbon','後処理 (緻密化) で 3.3 N/tex まで上がる [検]','stations.need の上限'),
('繊維','Lu W., Zu M., Byun J.H. et al. 2012, Adv. Mater. 24:1805 — State of the art of carbon nanotube fibers','総説。紡糸法ごとの比強度の幅 [検]','README の前提'),
('繊維','Beese A.M. et al. 2014 — Twist-dependent behaviour of CNT yarns [要]','撚り角と強度の関係の確認','stations.braider'),
('繊維','Qiu J. et al. 2013 — Carbon nanotube yarn abrasion and handling [要]','取り回しで毛羽立つ。ガイドローラの径','process.winder'),
# ── プラズマ CVD の化学 ─────────────────────────────────────────────────────
('化学','Hofmann S. et al. 2003, New J. Phys. 5:153 — Low-temperature growth of CNT by PECVD','活性化エネルギー 0.23 eV、成長速度と温度。靴型 700 C の根拠 ','lab.need / heat.need'),
('化学','Chhowalla M. et al. 2001, J. Appl. Phys. 90:5308 — Growth process conditions of vertically aligned CNT using PECVD','C2H2:NH3 の比と整列。アンモニアを 4 倍流す根拠','lab.need'),
('化学','Meyyappan M. et al. 2003, Plasma Sources Sci. Technol. 12:205 — CNT growth by PECVD: a review','圧力 1-20 mbar、投入電力の範囲','real / lab.need'),
('化学','Bower C. et al. 2000, Appl. Phys. Lett. 77:2767 — Plasma-induced alignment of carbon nanotubes','電界で立つ。成長方向の造形','product.fiber'),
('化学','Kong J., Cassell A.M. & Dai H. 1998, Chem. Phys. Lett. 292:567 — CVD of methane for SWNT','触媒粒径が径を決める','process の触媒工程'),
('化学','Dupuis A.-C. 2005, Prog. Mater. Sci. 50:929 — The catalyst in the CCVD of carbon nanotubes','Fe/Ni/Co 触媒の挙動と失活','process の触媒工程'),
('化学','Nessim G.D. 2010, Nanoscale 2:1306 — Properties, synthesis, and growth mechanisms of CNT with special focus on thermal CVD','還元工程に H2 が要る。水素の流量を触媒還元とパージ分だけにした根拠','lab.need'),
('化学','Puretzky A.A. et al. 2005, Appl. Phys. A 81:223 — In situ measurements of the growth kinetics of VACNT','成長の時間変化。36 h で 3.2 mm','process.lab'),
('化学','Futaba D.N. et al. 2006, Nature Mater. 5:987 — Water-assisted highly efficient synthesis','微量の水で寿命が延びる。将来の改良として記録','README'),
('化学','Hata K. et al. 2004, Science 306:1362 — Water-assisted highly efficient synthesis of impurity-free SWNT','同上','README'),
('化学','Jourdain V. & Bichara C. 2013, Carbon 58:2 — Current understanding of the growth of CNT in CCVD','炭素の供給と析出の収支。炭素 133 g/足の計算','lab.need'),
('化学','Lide D.R. (ed.), CRC Handbook of Chemistry and Physics [書]','C2H2/H2/NH3 の密度・爆発範囲・溶解度','lab.need'),
('化学','NFPA 55, Compressed Gases and Cryogenic Fluids Code [規]','可燃性ガス容器の屋内収納と排気の考え方','lab.gas_store'),
('化学','ACGIH TLV: アンモニア 25 ppm (8h TWA) [規]','NH3 を希釈で守れない計算 (11,041 m3/h) の基準','lab.need'),
('化学','高圧ガス保安法 一般高圧ガス保安規則 [規]','容器の固定・転倒防止・集合装置','lab.gas_supply'),
# ── プラズマ物理・真空・熱 ──────────────────────────────────────────────────
('物理','Lieberman M.A. & Lichtenberg A.J., Principles of Plasma Discharges and Materials Processing [書]','ICP/ECR の基礎式。電子密度と表皮厚','real / lab.need'),
('物理','Hopwood J. 1992, Plasma Sources Sci. Technol. 1:109 — Review of inductively coupled plasmas','表皮厚 1.6-3.6 cm。石英管半径 9.9 cm より薄い → 外周に電力が入る','lab.need'),
('物理','Popov O.A. 1989, J. Vac. Sci. Technol. A 7:894 — ECR plasma sources','2.45 GHz の共鳴磁場 87.5 mT。ECR アームの磁石','real.ecr'),
('物理','Chen F.F., Introduction to Plasma Physics and Controlled Fusion [書]','遮断密度 7.4e10 cm-3 の算出','lab.need'),
('物理','Lafferty J.M. (ed.), Foundations of Vacuum Science and Technology [書]','粗引き時間と排気速度の式','real.need'),
('物理',"O'Hanlon J.F., A User's Guide to Vacuum Technology [書]",'ルーツブースタを重ねる判断。270 m3/h','real.booster'),
('物理','Incropera F.P. & DeWitt D.P., Fundamentals of Heat and Mass Transfer [書]','炉の昇温 2.50 kW と放熱 0.61 kW','heat.need'),
('物理','ASHRAE Handbook — Fundamentals [書]','風量と圧力損失、ダクト径 10 m/s','lab.need'),
('物理','Bird R.B., Stewart W.E. & Lightfoot E.N., Transport Phenomena [書]','灌流回路の圧力損失と流量','stations.perfusion'),
('物理','Moody L.F. 1944, Trans. ASME 66:671 — Friction factors for pipe flow','配管の摩擦。冷却水 25.8 L/min の配管径','real.chiller'),
('物理','Kaye & Laby, Tables of Physical and Chemical Constants [書]','鋼の比熱 0.49 kJ/kgK など','heat.need'),
('物理','JIS B 8265 圧力容器の構造 [規]','球殻の肉厚と補強。本体の造形','build.shell'),
# ── 腱・靭帯の力学 ─────────────────────────────────────────────────────────
('生体力学','Komi P.V. 1990, J. Biomech. 23 Suppl 1:23 — Relevance of in vivo force measurements','アキレス腱の実測最大 9 kN。安全率 2 → 設計 18 kN','stations.need'),
('生体力学','Wren T.A.L. et al. 2001, Clin. Biomech. 16:245 — Mechanical properties of the human Achilles tendon','破断応力と弾性率。束の断面積','stations.need'),
('生体力学','Lieber R.L. & Fridén J. 2000, Muscle Nerve 23:1647 — Functional and clinical significance of skeletal muscle architecture','羽状角と生理学的断面積。標本の筋束の向き','capsule.body'),
('生体力学','Zajac F.E. 1989, Crit. Rev. Biomed. Eng. 17:359 — Muscle and tendon: properties, models, scaling','腱と筋の直列ばね。張力治具の剛性','stations.booth'),
('生体力学','Maganaris C.N. & Paul J.P. 1999, J. Physiol. 521:307 — In vivo human tendon mechanical properties','伸び 4-5% で塑性域。張力治具の表示範囲','stations.booth'),
('生体力学','Butler D.L. et al. 1978, Exerc. Sport Sci. Rev. 6:125 — Biomechanics of ligament and tendon','試験の掴み方。チャック形状','sheath.counter'),
('生体力学','Woo S.L-Y. et al. 1999 — Tissue engineering of ligament and tendon healing [要]','移植後の再構築に要る期間','README'),
('生体力学','Rumian A.P., Wallace A.L. & Birch H.L. 2007, J. Orthop. Res. 25:458 — Tendons and ligaments are anatomically distinct','鞘の要否の違い','sheath.sheath'),
('生体力学','Thorpe C.T. et al. 2012 — Helical sub-structures in energy-storing tendons [要]','螺旋構造。組紐の撚り方向','stations.braider'),
('生体力学','Kastelic J., Galeski A. & Baer E. 1978, Connect. Tissue Res. 6:11 — The multicomposite structure of tendon','階層構造。束→紐→腱の設計','stations.braider'),
('生体力学','Alexander R.McN. 1984, Int. J. Robotics Res. 3:49 — The gait of bipedal and quadrupedal animals','フルード数で歩容が決まる','dogwalk.check'),
('生体力学','Hildebrand M. 1965, Science 150:701 — Symmetrical gaits of horses','トロットの接地率 0.5。歩幅を 1 周期 0.220 m とした根拠','dogwalk'),
# ── 筋の生理と組成 ─────────────────────────────────────────────────────────
('生物','Hill A.V. 1938, Proc. R. Soc. B 126:136 — The heat of shortening and the dynamic constants of muscle','力-速度関係。刺激時の張力の見積り','stations.perfusion'),
('生物','Huxley A.F. 1957, Prog. Biophys. 7:255 — Muscle structure and theories of contraction','滑り説。筋束の造形の前提','capsule.body'),
('生物','Janssen I. et al. 2000, J. Appl. Physiol. 89:81 — Skeletal muscle mass and distribution in 468 men and women','体重に対する骨格筋 38-42%。標本の質量','capsule.need'),
('生物','Clarys J.P., Martin A.D. & Drinkwater D.T. 1984, Hum. Biol. 56:459 — Gross tissue weights in the human body by cadaver dissection','部位ごとの筋量。標本の部位配分','capsule.body'),
('生物','Schoenfeld B.J. 2010 — Mechanisms of muscle hypertrophy [要]','刺激と肥大の関係。電気刺激の意味づけ','stations.perfusion'),
('生物','Gollnick P.D. et al. 1972, J. Appl. Physiol. 33:312 — Enzyme activity and fiber composition','遅筋・速筋の比率。色の差','capsule.body'),
('生物','Wang Z. et al. 1999, Am. J. Clin. Nutr. 70:80 — Hydration of fat-free body mass','筋の含水率 73-76%。浸漬液の比重と浮力','capsule.need'),
('生物','Ward S.R. & Lieber R.L. 2005, J. Biomech. 38:2317 — Density and hydration of fresh muscle tissue','筋の密度 1.056 g/cm3。質量計算','capsule.need'),
('生物','Mitchell A.D. et al. 1998 — Body composition analysis [要]','体組成の測り方。標本の記録板の項目','capsule.plate'),
('生物','Moore K.L., Dalley A.F. & Agur A.M.R., Clinically Oriented Anatomy [書]','筋の起始停止。ケーブルの取り付け位置','capsule.body'),
('生物','Standring S. (ed.), Gray\'s Anatomy [書]','胎児姿勢の関節角','capsule.body'),
('生物','Nishimura T. 2015, Anim. Sci. J. 86:1 — Role of extracellular matrix in muscle tissue','筋内膜・筋周膜。表面の質感','capsule.body の材質'),
('生物','Purslow P.P. 2002, Comp. Biochem. Physiol. A 133:947 — The structure and functional significance of variations in the connective tissue','結合組織の光り方','capsule.body の材質'),
('生物','Kjaer M. 2004, Physiol. Rev. 84:649 — Role of extracellular matrix in adaptation of tendon and skeletal muscle to mechanical loading','負荷で結合組織が変わる。刺激条件','stations.perfusion'),
# ── 培養・灌流・酸素 ───────────────────────────────────────────────────────
('培養','Eagle H. 1959, Science 130:432 — Amino acid metabolism in mammalian cell cultures','基本培地の組成。培地の量','heat.need'),
('培養','Freshney R.I., Culture of Animal Cells [書]','交換頻度と無菌操作。3 h ごと 500 mL','stations.perfusion'),
('培養','Vandenburgh H.H. et al. 1988, In Vitro Cell. Dev. Biol. 24:166 — Maintenance of highly contractile tissue-cultured avian skeletal myotubes','機械刺激で筋管が保たれる','stations.perfusion'),
('培養','Dennis R.G. & Kosnik P.E. 2000, In Vitro Cell. Dev. Biol. Anim. 36:327 — Excitability and isometric contractile properties of mammalian skeletal muscle constructs','自己組織化した筋構築体の張力','stations.perfusion'),
('培養','Juhas M. et al. 2014, PNAS 111:5508 — Biomimetic engineered muscle with capacity for vascular integration','血管との統合。灌流の前提','stations.perfusion'),
('培養','Madden L. et al. 2015, eLife 4:e04885 — Bioengineered human myobundles mimic clinical responses','ヒト筋束の酸素消費と培地','stations.perfusion'),
('培養','Khodabukus A. et al. 2019, Biomaterials 198:259 — Electrical stimulation increases hypertrophy and metabolic flux','刺激条件 (周波数・パルス幅)','stations.perfusion STIM-3'),
('培養','Bursac N., Juhas M. & Rando T.A. 2015, Annu. Rev. Biomed. Eng. 17:217 — Synergizing engineering and biology to treat and model skeletal muscle injury','厚みと拡散限界 (約 200 um)','capsule の灌流設計'),
('培養','Radisic M. et al. 2006, Tissue Eng. 12:2077 — Oxygen carriers improve cell viability in perfused constructs','酸素運搬体を入れる根拠。Hb 5 g/dL','stations.perfusion'),
('培養','Lovett M. et al. 2009, Tissue Eng. B 15:353 — Vascularization strategies for tissue engineering','厚い組織は灌流が要る','stations.perfusion'),
('培養','Ortega-Ribera M. et al. 2022 — Oxygen transport in muscle-on-chip (Fletcher ら含む) [要] / PMC9372644 [検]','流量を上げても消費は頭打ち。1.5 uL/s 以上で律速が移る','stations.need'),
('培養','Nguyen D. et al. 2019 — Microphysiological flow chamber oxygen consumption [要][検]','流量と下流酸素濃度の関係','stations.need'),
('培養','Carrier R.L. et al. 2002, Tissue Eng. 8:175 — Perfusion improves tissue architecture of engineered cardiac muscle','灌流の有無で構造が変わる','stations.perfusion'),
('培養','Portner R. et al. 2005, J. Biosci. Bioeng. 100:235 — Bioreactor design for tissue engineering','バイオリアクタの制御項目。表示盤の項目','stations.perfusion の HMI'),
# ── 電気刺激 ───────────────────────────────────────────────────────────────
('刺激','Donnelly K. et al. 2010, Tissue Eng. C 16:711 — A novel bioreactor for stimulating skeletal muscle in vitro','刺激装置の構成。STIM-3 の造形','stations.perfusion'),
('刺激','Khodabukus A. & Baar K. 2012, Tissue Eng. C 18:349 — Defined electrical stimulation emphasizing excitability','3 Hz / 250 us の条件','stations.perfusion'),
('刺激','Fujita H., Nedachi T. & Kanzaki M. 2007, Exp. Cell Res. 313:1853 — Sarcolemmal depolarization-induced contraction','刺激強度と収縮','stations.perfusion'),
('刺激','Ito A. et al. 2014, Sci. Rep. 4:4781 — Induction of functional tissue-engineered skeletal muscle constructs by defined electrical stimulation','長期刺激の効果','stations.perfusion'),
('刺激','Maffiuletti N.A. 2010, Eur. J. Appl. Physiol. 110:223 — Physiological and methodological considerations for NMES','NMES の用語と条件','銘板の表記'),
('刺激','Lieber R.L. 1986 — Skeletal muscle adaptability to electrical stimulation [要]','刺激の長期影響','README'),
# ── 安全・換気・清浄度 ─────────────────────────────────────────────────────
('規格','ISO 14644-1 Cleanrooms — classification of air cleanliness [規]','ブースを ISO 7 とした','stations.booth'),
('規格','ISO 14644-4 Cleanrooms — design, construction and start-up [規]','人と物の動線を分ける。前室を置く','clean.anteroom'),
('規格','FDA Guidance for Industry: Sterile Drug Products Produced by Aseptic Processing (2004) [規][検]','室間差圧 10-15 Pa、無菌室は 12.5 Pa 以上','clean.need'),
('規格','EudraLex Vol.4 Annex 1 (2022) Manufacture of Sterile Medicinal Products [規][検]','等級間 最低 10 Pa','clean.need'),
('規格','ASHRAE Handbook — HVAC Applications, Ch.18 Clean Spaces [書][検]','エアロックの扉は相互インターロック。開扉時に差圧が落ちる','clean.anteroom'),
('規格','ANSI/AIHA Z9.5 Laboratory Ventilation [規]','ドラフトの面風速と排気','lab.hood'),
('規格','NFPA 45 Fire Protection for Laboratories Using Chemicals [規]','換気回数と可燃物の扱い','lab.need'),
('規格','ANSI/ISEA Z358.1 Emergency Eyewash and Shower Equipment [規]','10 秒以内 = 約 15 m。収納庫から 7.29 m','lab.need'),
('規格','NIOSH Current Intelligence Bulletin 65 (2013) Occupational Exposure to Carbon Nanotubes and Nanofibers [規]','元素状炭素 1 ug/m3 8h TWA。フードの掲示','lab.fiber_hood'),
('規格','Poland C.A. et al. 2008, Nature Nanotech. 3:423 — Carbon nanotubes introduced into the abdominal cavity of mice show asbestos-like pathogenicity','長い繊維の毒性。囲い込みと HEPA','lab.fiber_hood'),
('規格','Donaldson K. et al. 2006, Toxicol. Sci. 92:5 — Carbon nanotubes: a review of their properties in relation to pulmonary toxicology','呼吸性粉じんの管理','lab.fiber_hood'),
('規格','EN 1822 / ISO 29463 High efficiency air filters [規]','H14 の捕集率 99.995%','lab.fiber_hood'),
('規格','労働安全衛生法 特定化学物質障害予防規則 [規]','局所排気と掲示','lab 全体'),
('規格','建築基準法 施行令 第120-121条 (歩行距離・2方向避難) [規]','通路 1.2 m、出口まで 30 m 以内','real.hall'),
# ── ロボティクス ───────────────────────────────────────────────────────────
('ロボ','Raibert M.H., Legged Robots That Balance [書]','脚ロボットの歩容制御の基礎','dogwalk'),
('ロボ','Hoyt D.F. & Taylor C.R. 1981, Nature 292:239 — Gait and the energetics of locomotion in horses','歩容の切り替えとエネルギー。3 Hz を選んだ根拠','dogwalk.check'),
('ロボ','Alexander R.McN. 1989, Physiol. Rev. 69:1199 — Optimization and gaits in the locomotion of vertebrates','フルード数 0.15 → 歩行域','dogwalk.check'),
('ロボ','Hutter M. et al. 2016, IROS — ANYmal: a highly mobile and dynamic quadrupedal robot','点検ロボットの用途と速度域','dogwalk'),
('ロボ','Bledt G. et al. 2018, IROS — MIT Cheetah 3','トロットの接地率と周期','dogwalk'),
('ロボ','Winkler A.W. et al. 2018, RA-L 3:1560 — Gait and trajectory optimization','経路の角を丸めて歩きながら曲がる','dogwalk.route'),
('ロボ','ISO 10218 / ISO 3691-4 (産業用ロボット・無人搬送車の安全) [規]','人と同じ床を走る機械の速度と停止','dogwalk'),
('ロボ','Siciliano B. & Khatib O. (eds.), Springer Handbook of Robotics [書]','脚の運動学。足先の滑りの測り方','dogwalk.check'),
# ── 電源・エネルギー ───────────────────────────────────────────────────────
('電力','IEC 60364 / 内線規程 [規]','主幹 120 A、三相 200 V の選定','lab.need'),
('電力','Linden D. & Reddy T.B., Handbook of Batteries [書]','カートリッジの容量密度の現実味','vial.need'),
('電力','IEEE 519 Harmonic control in electrical power systems [規]','高周波電源の高調波対策','real.rf'),
('電力','ISO 50001 エネルギーマネジメント [規]','消費の記録と表示','vial.converter の表示'),
('電力','IEC 61010-1 測定・制御・試験室用機器の安全 [規]','非常停止と鍵スイッチ','console.py'),
]
def by_field():
    d={}
    for f,s,v,t in REFS: d.setdefault(f,[]).append((s,v,t))
    return d
if __name__=='__main__':
    import sys
    a=sys.argv[1] if len(sys.argv)>1 else ''
    if a=='md':
        print('| 分野 | 文献 | そこから取った値・考え方 | 反映先 |'); print('|---|---|---|---|')
        for f,s,v,t in REFS: print(f'| {f} | {s} | {v} | `{t}` |')
    else:
        d=by_field()
        for f,x in d.items(): print(f'{f:5s} {len(x):3d} 件')
        print(f'{"合計":5s} {len(REFS):3d} 件')

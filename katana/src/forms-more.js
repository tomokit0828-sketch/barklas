// 130 further forms: id, role, name, what it is for, joints.
// S short grip, H half haft, M three-quarter haft, P full haft; then joint+value. A joint with no value is 1.
const KAMA = 'slide1.06 stow', GEKI = 'slide1.06 stow fold-1.42 foldB0', TSURU = 'slide1.06 stow fold-1.42 foldB1.42', IKARI = 'slide1.15 stow fold-2 foldB2', AXE = 'sz.1 sfwd1.75 srot.3 srotR1.15', ORI = 'stow fold2.8', KATA = 'slide.75 fold0 foldB1.42';
const RYU = 'slide.8 fold.16 foldB1.15 seg.46 curl.2', HEBI = 'seg.42 curl-.3', FUTA = 'bslide.9 bfan.14', KEN = 'hook grip1.47', JU = 'lift.33 bslide1.75 grip.5', NIMAI = 'lift.36 bslide.5';
const GAT = 'hop.5 slide1.2 fold0 foldB-.36 bslide.12 by.23 br.13 rollPI latch.08', RYOBA = 'hop.5 slide.25 fold0 foldB-.3 bslide.12 by.175 br.08 rollPI latch.08';
const NITO = 'drum-T by1.5 bx-.7 br.13 tang.95 fin1.75', RYOTO = 'S hop2.2 bx-6.35 by.03 brPI-.26 tang.3', RYONAGI = 'P hop2.6 bx-9.94 by.92 brPI-.414 tang.3';
const TABLE = `
tachi|斬|太刀|反りを少し深め、抜き打ちのまま引いて斬る。|S fold.25
nagatachi|斬|長太刀|反りと長さを足し、馬上の間合いから斬り下ろす。|S slide1.1 fold.15
kenuki|斬|毛抜形太刀|中ほどまで伸ばし、反りを深めて振り抜く。|S slide.6 fold.22
onaginata|斬|大薙刀|長柄と長い刀身で、近づく前に薙ぎ払う。|P slide1.1 fold.3
konaginata|斬|小薙刀|短い柄の薙刀。狭い所でも刃を回せる。|H fold.3
tomoe|斬|巴形薙刀|反りを大きく取り、当たった刃を長く滑らせる。|P fold.45
shizuka|斬|静形薙刀|反りを抑えて先を伸ばし、薙ぎと突きを兼ねる。|P slide.6 fold.15
naoshi|斬|長巻直し|柄を七分に伸ばし、両手の幅で刀身を回す。|M slide.5
mikazuki|斬|三日月刀|先を深く反らせ、すれ違いざまに引き斬る。|S fold.45
engetsu|斬|偃月刀|深い反りの長柄。石突の剣で返しを突く。|P fold.45 spike
seiryu|斬|青龍刀|反りの深い刀身で払い、鍔の刃で懐を守る。|H fold.4 iris
wanto|斬|彎刀|伸ばして反らせ、盾の縁を越えて斬る。|S slide.6 fold.4
nokotachi|斬|鋸太刀|反りに沿って歯を起こし、引くほど深く裂く。|S fold.15 fang
nokonagi|斬|鋸薙刀|長柄の速さで歯を走らせ、一薙ぎで裂く。|P fold.3 fang
nokomaki|斬|鋸長巻|両手の引きを歯に集める。|H fang
nokohebi|斬|鋸蛇腹|節ごとに歯を起こし、巻きつけて引き裂く。|S ${HEBI} fang
orochi|斬|大蛇|伸ばしきった節をしならせ、遠くから回し斬る。|S slide1.85 seg.46 curl-.2
nagahebi|斬|長柄蛇腹|長柄の先で節を走らせ、障害の裏まで斬る。|P ${HEBI}
makihebi|斬|巻蛇腹|節を深く曲げ、受けた武器ごと巻き込む。|S seg.42 curl-.42
naminagi|斬|波薙刀|長柄の先で節を反らせ、刃を波打たせて薙ぐ。|P fold.16 foldB1.15 seg.46 curl.14
ryuso|斬|龍爪|反らせた節で斬り、鍔の四枚で掴み合いを断つ。|S ${RYU} iris
nagaryubi|斬|長柄龍尾|長柄の遠心力を、反らせた節の全長に乗せる。|P ${RYU}
nagakama|斬|長柄鎌|長柄の先で折り、足元を刈る。|P ${KAMA} fold-1.3
hangama|斬|半鎌|浅めに折り、打ち込みと引き斬りを両立する。|H ${KAMA} fold-1.1
kagito|斬|鉤刀|先を刃の内へ倒し、盾の縁を回り込んで斬る。|S ${KAMA} fold-.6
nataga|斬|鉈鎌|わずかに内へ折り、当たる刃を斜めに入れる。|S ${KAMA} fold-.4
rodokama|斬|両手鎌刀|内へ倒した刃を両手で引き下ろす。|H ${KAMA} fold-.6
shinigama|斬|死神鎌|直角の刀身をさらに反らせ、広く刈り取る。|P hook grip1.42 fold.3
kusanagi|斬|草薙|柄を寝かせ、低い位置を滑るように薙ぐ。|H hook grip1.2 fold.15
wakigama|斬|脇鎌|柄を折り、体の横から引き斬る。|S hook grip1.2
nokokagi|斬|鋸鉤刀|内へ倒した刃に歯を起こし、掛けて裂く。|S ${KAMA} fold-.6 fang
ikarito|斬|投錨刀|柄尻の錨を光の線で飛ばし、寄せて斬る。|S fold.15 pom
nagaikarito|斬|長錨刀|錨で足を止め、伸ばした刀身で斬る。|S slide1.1 pom
hebiikari|斬|蛇錨|節の刀身と錨を前後に放ち、逃げ道を断つ。|S ${HEBI} pom
orimaki|斬|折長巻|刀身を畳んで軽くし、長い柄で素早く打つ。|H ${ORI}
tsubanagi|斬|鍔薙刀|薙いだ後の懐を、鍔の四枚刃で守る。|P fold.3 iris
tsubatachi|斬|鍔太刀|長い刀身と鍔の刃で、二つの距離を持つ。|S slide1.1 iris
tsubagama|斬|鍔鎌|掛けて引き寄せ、鍔の刃で止めを入れる。|S ${KAMA} fold-1.3 iris
hotachi|斬|砲太刀|双銃身で動きを止め、伸ばした刀身で斬る。|S slide1.1 gun
honagi|斬|砲薙刀|撃って崩し、長柄で薙ぐ。|P fold.3 gun
ishinagi|斬|石突薙刀|薙いだ勢いのまま、石突の剣で突く。|P slide.6 fold.3 spike
ishikama|斬|石突鎌|前は鎌、後ろは剣。引いた手で突き返す。|P ${KAMA} fold-1.3 spike
tsubahebi|斬|鍔蛇腹|節を放った隙を、鍔の刃で埋める。|S ${HEBI} iris
suyari|刺|素槍|刀身をそのまま穂先にした、最も軽い長槍。|P
teyari|刺|手槍|短い柄で素早く突き、素早く引く。|H
nagae|刺|長柄槍|穂先を伸ばし、隊列の後ろから突く。|P slide1.1
kudayari|刺|管槍|七分の柄に最長の穂先。手の内で滑らせて突く。|M slide1.85
tosken|刺|突剣|柄を伸ばさず刀身だけで間合いを取る刺突剣。|S slide1.4
ryogama|刺|両鎌槍|斜め前の枝刃で、突きながら左右を斬る。|P sz.1 sfwd2.7 srot1.2
chidori|刺|千鳥十文字|後ろへ反った枝で、引くときにも斬る。|P sz.1 sfwd2.7 srot2.2
tsukigata|刺|月形槍|枝刃を少し後ろへ倒し、受けた武器を絡め取る。|P sz.1 sfwd2.3 srot1.9
gyukaku|刺|牛角槍|左右の角を広く開き、逃げる的を捉える。|P sz.1 sfwd2.7 srot.6
tejumonji|刺|手十文字|短い柄の十文字。室内で突きと引きを使う。|H sz.1 sfwd2.3 srot1.5
temori|刺|手銛|短い柄の銛。刺して返しで留める。|H sz.1 sfwd3.1 srot2.75
ishimori|刺|石突銛|刺さって抜けないとき、石突の剣で戦い続ける。|P sz.1 sfwd3.1 srot2.75 spike
nagasansa|刺|長三叉|七分の柄に三本の穂先。取り回しと捕捉の両立。|M sz.1 sfwd2.7 srot.34
tefuta|刺|手双穂|短い柄の二本穂。小さな的を挟んで突く。|H ${FUTA}
ofuta|刺|大双穂|二本の穂先を広く開き、長柄で突く。|P bslide.9 bfan.22
sohoken|刺|双穂剣|片手で二本の穂先を同時に入れる。|S ${FUTA}
nagajuken|刺|長銃剣|柄を継ぎ、前へ送った棟刀で深く突く。|H lift.33 bslide1.75
hojuken|刺|砲銃剣|撃ってから、前へ出した刃で突く。|S ${JU} gun
jujiken|刺|十文字剣|片手で突き、枝刃で受けた刃を止める。|S sz.1 sfwd2.3 srot1.5
sai|刺|釵|三本の先で刃を挟み、捻って奪う。|S sz.1 sfwd2.7 srot.34
tsubajuji|刺|鍔十文字|十文字と鍔の刃で、前と手元の両方を斬る。|P sz.1 sfwd2.3 srot1.5 iris
ishijuji|刺|石突十文字|十文字の反対側に剣。前後を同時に制す。|P sz.1 sfwd2.3 srot1.5 spike
ishisansa|刺|石突三叉|三叉で押さえ、返す石突で突く。|P sz.1 sfwd2.7 srot.34 spike
shinken|刺|伸拳刃|拳の先の刀身を伸ばし、腕の外から突く。|S ${KEN} slide1.1
jujiken2|刺|十字拳|拳の先で突き、枝刃で払いを止める。|S ${KEN} sz.1 sfwd2.3 srot1.5
sokenba|刺|双拳刃|拳の先に二本の刃。突きが二筋になる。|S ${KEN} bslide.3 bfan.16
nagakui|刺|長柄杭撃|長柄の先から杭を打ち、離れて貫く。|P ${ORI} gun pile
kuijuken|刺|杭銃剣|刃を突き入れ、奥で二本の杭を打つ。|S ${JU} gun pile
kuiyari|刺|杭槍|穂先で止め、双銃身の杭で貫く。|P slide1.1 gun pile
tekatakama|刺|手片鎌|短い柄の片鎌。突きを外しても棟で掛ける。|H ${KATA}
ishikatakama|刺|石突片鎌|穂先、掛け刃、石突の三つで間断なく攻める。|P ${KATA} spike
teyotsu|刺|手四叉|短い柄に四本の穂先。近い的を広く捉える。|H sz.1 sfwd2.7 srot.4 bslide.9 bfan.16
yotsuken|刺|四叉剣|片手で四本の先を突き出す。|S sz.1 sfwd2.7 srot.4 bslide.9 bfan.16
tsubayotsu|刺|鍔四叉|四本の穂先を抜けた敵を、鍔の刃が迎える。|P sz.1 sfwd2.7 srot.4 bslide.9 bfan.16 iris
sakaono|重|逆斧|斧刃を上に起こし、振り上げで打つ。|P ${ORI} sz.1 sfwd1.75 srot1.15 srotR.3
hanono|重|半柄斧|両手で短く持ち、重い一撃を続ける。|H ${ORI} ${AXE}
ryoono|重|両刃斧|左右に斧刃を張り、返す手でも打つ。|P ${ORI} sz.1 sfwd1.75 srot1.15 srotR1.15
teryoono|重|手両斧|短い両刃斧。向きを変えずに往復で打つ。|S ${ORI} sz.1 sfwd1.75 srot1.15 srotR1.15
masakari|重|鉞|刀身を残したまま斧刃を張り、割って突く。|P ${AXE}
temasakari|重|手鉞|刀の間合いに斧の重さを足す。|S ${AXE}
tsubaono|重|鍔斧|打ち込んで詰まった間合いを、鍔の刃で開く。|H ${ORI} ${AXE} iris
hoono|重|砲斧|砲で体勢を崩し、斧で割る。|P ${ORI} ${AXE} gun
nagaenata|重|長柄鉈|装甲を物打ちへ寄せ、長柄で叩き斬る。|P sz.1 sfwd3.1
tetsuru|重|手鶴嘴|短い鶴嘴。装甲の継ぎ目へ打ち込む。|S ${TSURU}
tegeki|重|手戟|短い戟。突いて、掛けて、引き倒す。|S ${GEKI}
hoten|重|方天戟|穂先、横刃、鍔の刃。どの向きでも当たる。|P ${GEKI} iris
hogeki|重|砲戟|撃って止め、横刃で刈る。|P ${GEKI} gun
nagaikari|重|長柄錨|長柄の先に両側の鉤。大きく振って打ち込む。|P ${IKARI}
ishiikari|重|石突錨|鉤を打ち込み、柄尻の剣で止めを刺す。|P ${IKARI} spike
tezanba|重|手斬馬|柄を伸ばさず、幅広の刀身の重さだけで斬る。|S lift.36 slide1.1
ozanba|重|大斬馬|幅広の刀身を最長まで伸ばした、最も重い振り。|P lift.36 slide1.85
hozanba|重|砲斬馬|双銃身の重さを加え、馬ごと断つ。|P lift.36 slide1.1 gun
tehozuchi|重|手砲鎚|短い柄の鎚。撃つ、打つを一息で行う。|S sz.1 sfwd3.1 gun
kuizuchi|重|杭鎚|叩きつけた瞬間に杭を打ち込む。|P sz.1 sfwd3.1 gun pile
ryusei|重|流星錘|錨を投げて絡め、重い先で叩く。|S sz.1 sfwd3.1 pom
ishitsuru|重|石突鶴嘴|嘴で割り、石突の剣で突く。|P ${TSURU} spike
nokozanba|重|鋸斬馬|幅広の刀身に歯を起こし、重さで裂く。|P lift.36 slide1.1 fang
nokonata|重|鋸鉈|重い先に歯を並べ、叩いて引き裂く。|S sz.1 sfwd3.1 fang
tsubatsuru|重|鍔鶴嘴|打ち込みの隙を鍔の刃で守る。|S ${TSURU} iris
nagagattai|連|長柄合体剣|合体した大剣を長柄で振る。|P ${GAT}
hangattai|連|半柄合体剣|合体した大剣を両手の幅で扱う。|H ${GAT}
nagaryoba|連|長柄両刃剣|長柄の先の両刃。払いと返しの両方で斬る。|P ${RYOBA}
tsubaryoba|連|鍔両刃剣|両刃で斬り込み、鍔迫り合いを鍔の刃で制す。|S ${RYOBA} iris
ishiryoba|連|石突両刃剣|前は両刃、後ろは剣。|P ${RYOBA} spike
naganimai|連|長柄二枚刃|平行な二枚を長柄の速さで振る。|P ${NIMAI}
okurinimai|連|送り二枚刃|二枚目を前へ送り、時間差で二度斬る。|S lift.36 bslide1.1
tsubanimai|連|鍔二枚刃|二枚で斬り、鍔の四枚で守る。|S ${NIMAI} iris
ishinimai|連|石突二枚刃|二枚で斬り、返す石突で突く。|P ${NIMAI} spike
honimai|連|砲二枚刃|撃って止め、二筋に斬る。|S ${NIMAI} gun
naganokonimai|連|長柄鋸二枚|歯を起こした二枚を長柄で引く。|P ${NIMAI} fang
daisho|連|大小|伸ばした刀と脇差。遠近を両手に分ける。|${NITO} slide1.1
nagaenito|連|長柄二刀|片手に長柄、片手に脇差。払って詰める。|P ${NITO}
nokonito|連|鋸二刀|歯を起こした刀で受け、脇差で突く。|${NITO} fang
kamanito|連|鎌二刀|鎌で武器を掛け、脇差で入る。|${NITO} ${KAMA} fold-1.3 foldB0
hebinito|連|蛇腹二刀|節の刀身を走らせ、脇差で手元を守る。|${NITO} ${HEBI}
tsubanito|連|鍔二刀|鍔の刃を盾に、脇差で斬る。|${NITO} iris
honito|連|砲二刀|撃ちながら脇差で詰める。|${NITO} gun
sorinito|連|反り二刀|反らせた刀で引き斬り、脇差で追う。|${NITO} fold.3 foldB0
nagaryoto|連|長双頭刃|前の刃を伸ばし、回すたびに間合いを変える。|${RYOTO} slide1.1
nokoryoto|連|鋸双頭刃|回転で歯を走らせる。|${RYOTO} fang
kamaryoto|連|鎌双頭刃|前で掛け、後ろの刃で斬る。|${RYOTO} ${KAMA} fold-1.3 foldB0
tsubaryoto|連|鍔双頭刃|前後の刃と鍔の四枚。囲まれても止まらない。|${RYOTO} iris
nagaryonagi|連|長両薙刀|両端の刃をさらに伸ばし、最も広く払う。|${RYONAGI} slide1.1
soriryonagi|連|反り両薙刀|前の刃を反らせ、回転を引き斬りに変える。|${RYONAGI} fold.3 foldB0
kamaryonagi|連|鎌両薙刀|前は鎌、後ろは薙刀。刈って払う。|${RYONAGI} ${KAMA} fold-1.3 foldB0
nokoryonagi|連|鋸両薙刀|長柄の回転で歯を引く。|${RYONAGI} fang
horyonagi|連|砲両薙刀|中央の砲で撃ち、両端の刃で囲みを破る。|${RYONAGI} gun
`;
const PI = Math.PI, T = 2 * PI / 3, HAFT = { S: 0, H: .46, M: .7, P: 1 };
const num = v => !v ? 1 : v === 'PI' ? PI : v === '-T' ? -T : v.startsWith('PI') ? PI + +v.slice(2) : +v;
export const MORE = TABLE.trim().split('\n').map(l => {
  const [id, role, name, note, spec] = l.split('|'), p = { drum: T };
  for (const w of spec.split(' ')) { if (w in HAFT) { if (HAFT[w]) p.pole = HAFT[w]; } else { const [, k, v] = w.match(/^([a-z]+[A-Z]?)(?=$|[-.\d]|PI|-T)(.*)$/); p[k] = num(v); } }
  p.glow = +Math.min(1, .3 + .35 * (p.slide || 0) + .2 * Object.keys(p).filter(k => ['iris', 'spike', 'fang', 'gun', 'pile', 'seg', 'bslide'].includes(k)).length).toFixed(2);
  return [id, role, name, note, p, { ...(p.tang === .3 ? { tang: [.92, 1] } : {}), ...(p.seg && p.slide > 1 ? { slide: [.4, .8], seg: [.6, 1] } : {}) }];
});

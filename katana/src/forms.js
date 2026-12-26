import { MORE } from './forms-more.js';
// The first 50 of the 180 forms; the others are in forms-more.js. Each is a set of joint targets; evaluate() staggers them so parts clear each other.
const PI = Math.PI, clamp = x => Math.min(1, Math.max(0, x));
const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const snap = x => 1 + 2.1 * Math.pow(x - 1, 3) + 1.1 * Math.pow(x - 1, 2);
// joint: [start, end, easing]
const WIN = {
  drum: [.08, .3], stow: [.05, .3], hook: [.1, .26, snap], sz: [.12, .28], posts: [.2, .42], glow: [.2, .85],
  lift: [.15, .38, snap], grip: [.18, .58], by: [.2, .55], hop: [.2, .92], bz: [.2, .42], bslide: [.3, .62], bfan: [.45, .9, snap],
  bx: [.36, .86], br: [.36, .86], yaw: [.36, .86], roll: [.36, .86], slide: [.3, .66, snap], sfwd: [.28, .6], srot: [.42, .85, snap], shell: [.2, .5, snap],
  fold: [.6, 1], foldB: [.6, 1], seg: [.45, .8], curl: [.55, 1], pole: [.45, .95, snap], tang: [.62, .92, snap], fin: [.74, 1, snap], pom: [.5, .95], fan2: [.6, .95, snap],
  fang: [.72, .96, snap], iris: [.3, .62, snap], spike: [.55, .95, snap], gun: [.14, .74], pile: [.76, 1, snap],
  wide: [.46, .78, snap], wing: [.55, .95, snap], bloom: [.3, .6, snap], sweep: [.5, .92, snap],
};
const T = 2 * PI / 3, pole = { drum: T, pole: 1 }, half = { drum: T, pole: .46 };
// Blades every form brings out on top of its own change, by what it is for.
// wide: the edge moves out and the blade grows broader. wing: ten blades rise from the spine. bloom: crescents open round the sphere. sweep: blades fan out from under the armour.
function extra(id, role, p) {
  const folded = Math.abs(p.fold || 0) > 2, x = { 斬: { wing: 1, wide: 1, sweep: .45 }, 刺: { bloom: 1, wing: .5, sweep: .22 }, 重: { wide: 1, bloom: 1, sweep: .8 }, 連: { bloom: 1, wing: .8, sweep: 1 } }[role];
  if (p.fang) { delete x.wide; x.bloom = 1; }                       // the teeth need the edge where it is
  if (p.roll || p.foldB === 1.15) { delete x.wing; x.wide = 1; } // here the spine faces the other blade
  if (folded) { delete x.wing; x.bloom = 1; x.wide = 1; }           // the point lies over the spine
  if ((p.fold || 0) <= -1.9) delete x.wide;                                // swept back this far, the edge needs the room
  return x;
}
// Every form states what it is for. role: 斬 slice, 刺 thrust, 重 mass, 連 two edges at once.
// Slice/push, effective mass, percussion centre: see mechanics.js. No joint moves unless the form needs it.
export const FORMS = [
  ['uchigatana', '斬', '打刀', '基準の形。反りだけで引き斬りの成分を生む。', {}],
  ['odachi', '斬', '大太刀', 'シリンダーの力で刀身を反りに沿って送り出し、間合いを伸ばす。', { drum: T, lift: .07, slide: 1.85, glow: 1 }, { slide: [.5, 1, snap] }],
  ['fukazori', '斬', '深反り', '切先側を峰へ反らせ、刃を寝かせて引き斬りを増やす。', { drum: T, fold: .3, glow: .5 }],
  ['nata', '重', '鉈刀', '装甲を物打ちまで送り出し、当たる点へ質量を寄せる。', { drum: T, sz: .1, sfwd: 3.1, glow: .5 }],
  ['nagamaki', '斬', '長巻', '柄を一段伸ばす。両手の幅が広がり、重い刀身を振り切れる。', { ...half, glow: .3 }],
  ['nodachi', '斬', '野太刀', '刀身を節ごとに送り出し、芯でつないだまま伸ばしきる。斬りの最長形。', { ...half, slide: 1.85, seg: .42, lift: .07, glow: 1 }, { slide: [.4, .8], seg: [.6, 1] }],
  ['naginata', '斬', '薙刀', '長柄の先で刀身を反らせ、遠心力と引き斬りを重ねる。', { ...pole, fold: .3, glow: .6 }],
  ['ogama', '斬', '大鎌', '刀身を柄へ直角に立て、引く動きをそのまま斬りに変える。', { ...pole, hook: 1, grip: 1.42, glow: .5 }],
  ['kama', '斬', '鎌剣', '切先側を刃の内へ折り、引き寄せて斬る。', { drum: T, slide: 1.06, stow: 1, fold: -1.3, glow: .4 }],
  ['kusarigama', '斬', '鎖鎌', '鎌に折った刀身と、レーザーの線でつないだ三本爪の錨。掛けて引き寄せ、斬る。', { drum: T, slide: 1.06, stow: 1, fold: -1.5, pom: 1, glow: .5 }],
  ['jabara', '斬', '蛇腹剣', '節を芯線でつないだまま放ち、間合いの外から巻いて斬る。', { drum: T, seg: .42, curl: -.3, glow: .8 }],
  ['ryubi', '斬', '龍尾', '節を反りの向きへしならせ、全長にわたり引き斬る。', { drum: T, slide: .8, fold: .16, foldB: 1.15, seg: .46, curl: .2, glow: 1 }],
  ['yari', '刺', '大身槍', '柄と刀身を伸ばした、全形態で最長の刺突。', { ...pole, slide: 1.85, glow: .8 }],
  ['jumonji', '刺', '十文字槍', '左右の装甲を枝刃にし、突きと引きの両方で斬る。', { ...pole, sz: .1, sfwd: 2.3, srot: 1.5, glow: .4 }],
  ['sansa', '刺', '三叉槍', '装甲を穂先の両脇へ送り、三点で捉える。', { ...pole, sz: .1, sfwd: 2.7, srot: .34, glow: .6 }],
  ['futamata', '刺', '双穂槍', '刃と棟を二本の穂先に分けて突く。', { ...pole, bslide: .9, bfan: .14, glow: .6 }],
  ['mori', '刺', '銛', '装甲を後ろ向きの返しにし、刺さった穂先を抜けなくする。', { ...pole, sz: .1, sfwd: 3.1, srot: 2.75, glow: .5 }],
  ['tezuki', '刺', '手突槍', '柄を継ぎ、装甲を穂先の両脇に添えた短い槍。', { ...half, sz: .1, sfwd: 2.7, srot: .3, glow: .4 }],
  ['juken', '刺', '銃剣', '棟刀を前へ送り、握りを折って腕の力を真っ直ぐ伝える。', { drum: T, lift: .33, bslide: 1.75, grip: .5, glow: .6 }],
  ['katar', '刺', '拳刃', '柄を直角に立て、前腕の延長線上に刀身を置く。', { drum: T, hook: 1, grip: 1.47, glow: .3 }],
  ['kagizume', '刺', '鉤爪', '拳の前へ四本の刃を並べ、一度に四筋を入れる。', { drum: T, hook: 1, grip: 1.47, sz: .1, sfwd: 1.9, srot: .16, srotR: .2, bslide: .3, bfan: .16, glow: .5 }],
  ['ono', '重', '戦斧', '刀身を折り重ね、長柄の先に質量を集める。', { ...pole, stow: 1, fold: 2.8, sz: .1, sfwd: 1.75, srot: .3, srotR: 1.15, glow: .4 }],
  ['teono', '重', '手斧', '刃を折り重ね、装甲を斧刃にする。短いまま重く打てる。', { drum: T, stow: 1, fold: 2.86, sz: .1, sfwd: 1.75, srot: .3, srotR: 1.15, glow: .3 }],
  ['tsuruhashi', '重', '鶴嘴', '長柄の先で左右へ直角に張り、一点に衝撃を集める。', { ...pole, slide: 1.06, stow: 1, fold: -1.42, foldB: 1.42, glow: .5 }],
  ['geki', '重', '戟', '刃を横へ倒し、棟は穂先に残す。突き、掛け、薙ぐ。', { ...pole, slide: 1.06, stow: 1, fold: -1.42, foldB: 0, glow: .6 }],
  ['ikari', '重', '錨', '刃と棟を上下へ割り、柄のまま両側の鉤で打ち込む。', { drum: T, slide: 1.15, stow: 1, fold: -2, foldB: 2, glow: .6 }],
  ['zanba', '重', '斬馬刀', '刃と棟の間に炉心を溜め、幅広の刀身を長柄で振り下ろす。', { ...pole, lift: .36, slide: 1.1, glow: 1 }],
  ['gattai', '連', '合体剣', '子刀を返して親刀の背に沿わせ、鍔の鉤で噛ませた大剣。', { drum: T, hop: .5, slide: 1.2, fold: 0, foldB: -.36, bslide: .12, by: .23, br: .13, roll: PI, latch: .08, glow: 1 }],
  ['ryoba', '連', '両刃剣', '打刀の長さのまま背中合わせに噛ませ、返す刀でも斬る。', { drum: T, hop: .5, slide: .25, fold: 0, foldB: -.3, bslide: .12, by: .175, br: .08, roll: PI, latch: .08, glow: .5 }],
  ['nimaiba', '連', '二枚刃', '二枚の刃を支柱で平行に保ち、一振りで二度斬る。', { drum: T, lift: .36, bslide: .5, glow: 1 }],
  ['nito', '連', '二刀', '棟が離れて脇差になる。両手とも軽く、速くなる。', { drum: -T, by: 1.5, bx: -.7, br: .13, tang: .95, fin: 1.75, glow: .4 }],
  ['ryoto', '連', '双頭刃', '子刀を柄尻に継ぐ。重心が手元へ戻り、往復で斬る。', { drum: T, hop: 2.2, bx: -6.35, by: .03, br: PI - .26, tang: .3, glow: .5 }, { tang: [.92, 1] }],
  ['ryonagi', '連', '両薙刀', '長柄の両端に刃を置き、石突側でも斬る。', { ...pole, hop: 2.6, bx: -9.94, by: .92, br: PI - .414, tang: .3, glow: .5 }, { tang: [.92, 1] }],
  ['katakama', '刺', '片鎌槍', '刃を穂先に残し、棟だけを起こして掛け刃にする。', { ...pole, slide: .75, fold: 0, foldB: 1.42, glow: .6 }],
  ['oriba', '斬', '折刃', '切先側を峰へ畳み、慣性を最小にした屋内の構え。', { drum: T, grip: .4, stow: 1, fold: 2.86, glow: .3 }, { fold: [.38, 1] }],
  // fang: teeth that stand out past the edge. iris: four blades out of the guard. spike: a dagger from the butt. pile: stakes through the barrels.
  ['nokogiri', '斬', '鋸刀', '刃の外へ八本の歯が起き、引く動きのたびに裂く。', { drum: T, fang: 1, glow: .5 }],
  ['nokogama', '斬', '鋸鎌', '直角に立てた刀身に歯を起こし、掛けて引き裂く長柄の鎌。', { ...pole, hook: 1, grip: 1.42, fang: 1, glow: .7 }],
  ['kamanagi', '斬', '鎌薙刀', '長柄の先を刃の内へ折る。薙ぐと刃が斜めに入り、滑って切れる。', { ...pole, slide: 1.06, stow: 1, fold: -.75, glow: .6 }],
  ['choda', '斬', '長蛇', '長柄と節の刀身を伸ばしきり、最も遠くからしならせて斬る。', { ...pole, slide: 1.85, seg: .46, curl: -.09, glow: 1 }, { slide: [.3, .7], seg: [.55, .9] }],
  ['ishizuki', '刺', '石突槍', '柄尻から二段の短剣を出す。突いた後、返す手でも刺す。', { ...half, spike: 1, glow: .4 }],
  ['yotsumata', '刺', '四叉槍', '刃、棟、左右の装甲を扇に開き、広い面を一度に突く。', { ...pole, sz: .1, sfwd: 2.7, srot: .4, bslide: .9, bfan: .16, glow: .7 }],
  ['kuiuchi', '刺', '杭撃', '刀身を畳み、双銃身から二本の杭を打ち出す。密着の一撃。', { drum: T, grip: .3, stow: 1, fold: 2.86, gun: 1, pile: 1, glow: .8 }, { fold: [.3, .8] }],
  ['tsubayari', '刺', '鍔刃槍', '長い穂先で突き、詰められたら鍔の四枚刃で手元を斬る。', { ...pole, slide: 1.1, iris: 1, glow: .6 }],
  ['hozuchi', '重', '砲鎚', '装甲と双銃身を前へ送り、長柄の先の重さで叩き割る。', { ...pole, sz: .1, sfwd: 3.1, gun: 1, glow: .8 }],
  ['sakageki', '重', '逆戟', '刃を横へ倒し、石突からも剣を出す。両端で打ち、突く。', { ...pole, slide: 1.06, stow: 1, fold: -1.42, foldB: 0, spike: 1, glow: .6 }],
  ['rinto', '連', '輪刀', '鍔から四枚の刃が旋回して開き、鍔迫り合いで手を斬る。', { drum: T, iris: 1, glow: .5 }],
  ['santo', '連', '三刀', '脇差を抜き、柄尻からも短剣を出す。前後と両手の三本。', { drum: -T, by: 1.5, bx: -.7, br: .13, tang: .95, fin: 1.75, spike: 1, glow: .5 }],
  ['nokonimai', '連', '鋸二枚刃', '平行な二枚の刃に歯を起こし、傷口を二筋に裂く。', { drum: T, lift: .36, bslide: .5, fang: 1, glow: 1 }],
  ['rokujin', '連', '六刃薙刀', '両端の刃に鍔の四枚を加え、持ち手のほか全周に刃を置く。', { ...pole, hop: 2.6, bx: -9.94, by: .92, br: PI - .414, tang: .3, iris: 1, glow: .7 }, { tang: [.92, 1] }],
  ['sandan', '連', '三段薙刀', '切先、鍔、石突の三か所に刃を出す。どの距離でも当たる。', { ...pole, fold: .3, iris: 1, spike: 1, glow: .7 }],
  ...MORE,
].map(([id, role, name, note, p, w]) => [id, role, name, note, id === 'uchigatana' ? p : { ...extra(id, role, p), ...p }, p.sfwd ? { bloom: [.1, .3], sfwd: [.26, .52], ...w } : w]).sort((a, b) => '斬刺重連'.indexOf(a[1]) - '斬刺重連'.indexOf(b[1])).map(([id, role, name, note, p, w], i) => ({ id, role, name, note, p, w: w || {}, no: i + 1 }));
export const MODES = FORMS.map(f => f.id);
const BY = Object.fromEntries(FORMS.map(f => [f.id, f])), ZERO = Object.fromEntries(Object.keys(WIN).map(k => [k, 0]));
export function evaluate(id, t) {
  const f = BY[id], out = { ...ZERO, srotR: 0, latch: 0 };
  const u = k => { const [a, b, e = ease] = f.w[k] || WIN[k]; return e(clamp((t - a) / (b - a))); };
  for (const k in WIN) if (f.p[k]) out[k] = u(k) * f.p[k];
  out.srotR = u('srot') * (f.p.srotR ?? f.p.srot ?? 0);
  if (f.p.foldB === undefined) out.foldB = out.fold;
  if (f.p.hop) { const [a, b] = WIN.hop; out.hop = f.p.hop * Math.sin(PI * clamp((t - a) / (b - a))) ** 1; }
  // interlock: upper trigger locks on -> lower trigger acts -> shells vent, bolts out -> parts travel -> bolts home
  const on = (a, b) => ease(clamp((t - a) / (b - a))), locks = id !== 'uchigatana';
  out.stowB = f.p.slide ? 0 : out.stow; // the hinge travels with a blade that slides out before it folds
  out.vent = locks ? on(.06, .5) : 0; out.laser = locks ? .45 + .55 * on(.1, .4) : .45;
  // cables plug in first, then the charge fills the blade from the hilt to the point
  out.port = f.p.sfwd ? 1 : 0; out.bloomLow = (f.p.grip || 0) > .15 ? 0 : out.bloom; // which socket the cables take; crescents under a turned grip stay shut
  const late = out.port ? .38 : 0; // armour that travels is plugged in once it is past the barrels
  out.plug = locks ? on(.02 + late, .2 + late) : 0; out.plugP = f.p.pom || !locks ? 0 : on(.02, .2); out.charge = locks ? clamp((t - .14 - late) / (.56 - late * .4)) : 0;
  out.aim = locks ? on(0, .05) : 0; out.unlock2 = locks ? on(.08, .16) - (f.p.fold || f.p.seg ? 0 : on(.9, .97)) : 0;
  out.unlock = locks ? on(.05, .13) - (f.p.fold || f.p.seg ? 0 : on(.93, 1)) : 0; out.lever = locks ? on(.04, .09) - on(.13, .26) : 0; out.ring = locks ? on(.07, .22) : 0;
  out.cyl = locks ? [0, 1, 2, 3].reduce((n, i) => n + on(.08 + i * .21, .2 + i * .21), 0) : 0; // indexed, one chamber at a time
  // the docking hook lets go before the spine blade moves; two forms bite it again
  if (['by', 'bx', 'lift', 'bslide', 'roll'].some(k => f.p[k])) out.latch = on(.09, .2) - (f.p.latch ? (1 - f.p.latch) * on(.9, 1) : 0);
  if (['by', 'bx', 'roll', 'yaw', 'bfan'].some(k => f.p[k])) out.posts = u('posts');
  out.sw = skin(f, t); out.own = f.p.gun ? 1 : 0;
  return out;
}

// The skin: thousands of small plates in channels. A channel runs 0-3: 1 unlocked, 2 slid clear of its neighbour, 3 stood up.
// scale: barbs on the flats. wide: the same on the wide edge. tooth: saw teeth on the light. mail: armour. quill: spine. pad: grip. rim: guard.
// spine: haft, so that it cannot be seized. louvre: heat shells. petal: crescents. fin: barrels, driven by the barrels themselves.
const line = (k, n, a, step, dur) => Array.from({ length: n }, (_, i) => [k + i, a + i * step, dur]);
export const CHANNELS = [...line('scaleA', 8, .3, .055, .3), ...line('scaleB', 4, .5, .06, .3), ...line('wide', 5, .78, .012, .17), ...line('tooth', 5, .56, .05, .22), ...line('mail', 4, .6, .06, .22), ...line('quill', 4, .56, .06, .24),
  ...line('pad', 6, .04, .05, .22), ...line('rim', 2, .16, .06, .24), ...line('spineA', 6, .84, .012, .1), ...line('spineB', 6, .84, .012, .1), ...line('louvre', 2, .12, .05, .2), ...line('petal', 2, .66, .06, .24), ...line('fin', 2, 0, 0, 1)];
const SKIN = { 斬: { scale: 2, wide: 2, tooth: 3, mail: 2.4, quill: 2.4 }, 刺: { scale: 3, wide: 3, tooth: 1.6, mail: 3, quill: 3 }, 重: { scale: 2.5, wide: 3, tooth: 2.2, mail: 3, quill: 2.7 }, 連: { scale: 2.7, wide: 2.6, tooth: 3, mail: 2.7, quill: 3 } };
function skin(f, t) {
  const o = {}, pole = f.p.pole || 0;
  for (const [ch, a, d] of CHANNELS) {
    const k = ch.match(/^[a-z]+/)[0], i = +ch.at(-1); let x = f.id === 'uchigatana' || k === 'fin' ? 0 : SKIN[f.role][k] ?? 3;
    if (k === 'wide' && !f.p.wide || k === 'petal' && !f.p.bloom) x = 0;
    if (k === 'spine') { const s = -.3 - i * .3; if (!pole || (ch[5] === 'A' ? s - 1.8 * pole > -2.35 : s - 1.9 * pole > -2.35)) x = 0; } // only what stands clear of the grip and of the outer tube
    o[ch] = x ? x * ease(clamp((t - a) / d)) : 0;
  }
  return o;
}

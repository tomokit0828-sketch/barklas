// The 35 forms. Each is a set of joint targets; evaluate() staggers them so parts clear each other.
const PI = Math.PI, clamp = x => Math.min(1, Math.max(0, x));
const ease = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
const snap = x => 1 + 2.1 * Math.pow(x - 1, 3) + 1.1 * Math.pow(x - 1, 2);
// joint: [start, end, easing]
const WIN = {
  drum: [0, .3], stow: [.05, .3], hook: [.02, .22, snap], wing: [.08, .36, snap], wingLow: [.12, .4, snap], sz: [.08, .26], posts: [.2, .42], glow: [.2, .85],
  lift: [.15, .38, snap], grip: [.18, .58], gout: [.3, .7], by: [.2, .55], hop: [.2, .92], bz: [.2, .42], bslide: [.3, .62], bfan: [.45, .9, snap],
  bx: [.36, .86], br: [.36, .86], yaw: [.36, .86], roll: [.36, .86], slide: [.3, .66, snap], sfwd: [.28, .6], srot: [.42, .85, snap], shell: [.2, .5, snap],
  fold: [.6, 1], foldB: [.6, 1], seg: [.45, .8], curl: [.55, 1], pole: [.45, .95, snap], tang: [.62, .92, snap], fin: [.74, 1, snap], pom: [.5, .95], str: [.86, 1],
};
const T = 2 * PI / 3, wings = 1.95, long = { pole: 1, drum: T };
export const FORMS = [
  ['uchigatana', '打刀', '刃と棟が噛み合った基本形。隙間に赤い炉心だけが覗く。', {}],
  ['odachi', '大太刀', '刀身が反りに沿って伸び、露出した芯が刃になる。', { drum: T, wing: wings, wingLow: wings, shell: 1, lift: .13, slide: 1.85, glow: 1 }, { slide: [.5, 1, snap] }],
  ['nito', '二刀', '棟が離れて脇差になり、茎が伸びて柄を継ぐ。', { drum: -T, wing: wings, wingLow: wings, by: 1.5, bx: -.7, br: .13, tang: .95, fin: 1.75, glow: .5 }],
  ['oriba', '折刃', '蝶番で切先側を畳み、柄を折った短い構え。', { drum: 2 * T, grip: .6, wingLow: 2.1, stow: 1, fold: 2.86, glow: .4 }, { fold: [.38, 1] }],
  ['nagamaki', '長巻', '柄を一段伸ばし、両手で振り抜く。', { drum: T, pole: .46, wing: .5, wingLow: .5, glow: .2 }],
  ['naginata', '薙刀', '柄を二段に伸ばした長柄。炉が開く。', { ...long, lift: .13, shell: 1, wing: 1.1, wingLow: 1.1, glow: .7 }],
  ['yari', '大身槍', '柄と刀身を同時に伸ばす、最長の形。', { ...long, slide: 1.85, glow: .8 }],
  ['jumonji', '十文字槍', '左右の装甲が横へ開いて枝刃になる。', { ...long, sz: .1, sfwd: 1.6, srot: 1.5, glow: .4 }],
  ['ogama', '大鎌', '柄を直角に折って伸ばし、刀身ごと鎌刃にする。', { ...long, hook: 1, grip: 1.42, wing: 1.2, glow: .5 }],
  ['kusarigama', '鎖鎌', '切先が鎌に折れ、柄頭が光の鎖で飛ぶ。', { drum: T, slide: .75, fold: -1.5, pom: 1, str: 1, glow: .5 }],
  ['kama', '鎌剣', '切先側が刃の内へ折れる鉤の剣。', { drum: -T, slide: .75, fold: -1.95, wing: wings, glow: .4 }],
  ['ikari', '錨', '刃と棟が上下へ割れて返しになる。', { drum: T, slide: .75, fold: -2.35, foldB: 2.35, wing: .8, wingLow: .8, glow: .6 }],
  ['ryoto', '双頭刃', '棟刀が柄尻へ回り、S字の両剣になる。', { drum: 2 * T, hop: 2.2, bx: -6.35, by: .03, br: PI - .26, glow: .6 }],
  ['yumi', '弓', '棟刀が柄尻で反りを継ぎ、切先を光の弦が結ぶ。', { drum: T, hop: 2.2, bx: -6.35, by: .03, br: -.065, yaw: PI, str: 1, glow: .8 }],
  ['juji', '十字剣', '棟刀が機関部を貫いて直角に交わる。', { drum: T, bz: .4, bx: -1.95, by: -.29, br: PI / 2 - .1, hop: .9, tang: .95, fin: 1.75, glow: .4 }],
  ['kazaguruma', '風車', '刃・棟・柄・羽が円盤を軸に四方へ張る。', { drum: 3 * T, hook: 1, grip: 1.55, hop: 2.2, bx: -3.35, by: -.32, br: PI - .1, wing: 1.3, glow: .6 }],
  ['ogi', '扇', '棟・刃・装甲が要を中心に扇状へ開く。', { drum: T, bslide: .3, bfan: .85, sz: .1, srot: .42, srotR: .5, glow: .6 }],
  ['sasumata', '刺股', '長柄の先で刃と棟がY字に分かれる。', { ...long, bslide: .25, bfan: .24, glow: .7 }],
  ['hasami', '鋏', '刃と棟が中ほどで交差し、柄が二本に分かれる。', { drum: T, bz: .3, hop: .5, bx: .18, by: .51, br: -.55, tang: .95, fin: 1.2, glow: .3 }],
  ['tonfa', '旋棍', '柄だけが直角に立つ。', { drum: T, hook: 1, grip: 1.57, stow: 0, wing: 2.5, glow: .2 }],
  ['hojin', '砲刃', '刃と棟が上下の軌条に開き、間に炉心を通す。', { drum: 4 * T, lift: .36, slide: 1.3, grip: .85, shell: 1, wing: 2.4, wingLow: 2.4, glow: 1 }],
  ['juken', '銃剣', '柄を折り、棟刀を前へ突き出す二段の切先。', { drum: T, lift: .33, bslide: 1.75, grip: .5, wingLow: 2.2, glow: .6 }],
  ['jabara', '蛇腹剣', '刀身が節で離れ、芯線でつながる。', { drum: T, seg: .42, curl: -.3, wing: 1, wingLow: 1, glow: .8 }],
  ['ryubi', '龍尾', '節をさらに放ち、尾のように巻き込む。', { drum: 2 * T, slide: .8, fold: -.62, foldB: 0, seg: .5, curl: -.85, wing: wings, wingLow: wings, glow: 1 }],
  ['ono', '戦斧', '刀身を折り重ね、長柄の先に厚い刃を作る。', { ...long, stow: 1, fold: 2.8, sz: .1, sfwd: 1.75, srot: .3, srotR: 1.15, wing: .9, wingLow: 1.6, glow: .4 }],
  ['tsuruhashi', '鶴嘴', '長柄の先で刃と棟が左右へ直角に張る。', { ...long, slide: .75, fold: -1.42, foldB: 1.42, glow: .5 }],
  ['sansa', '三叉', '装甲が前へ滑り、穂先の両脇に立つ。', { ...long, sz: .1, sfwd: 2.7, srot: .34, wing: .6, wingLow: .6, glow: .6 }],
  ['yokujin', '翼刃', '装甲が後方へ翻り、鍔羽と重なって翼になる。', { drum: T, sz: .24, srot: 2.2, wing: 2.6, wingLow: 2.6, lift: .13, glow: .8 }],
  ['kocho', '胡蝶', '刃と棟が大きく開き、柄が下がる蝶の形。', { drum: T, hook: 1, bslide: .4, bfan: 1.25, grip: 1.05, sz: .1, srot: .55, srotR: .7, glow: .6 }],
  ['tate', '盾', '刀身を畳み、装甲と羽で前面を覆う。', { drum: 2 * T, stow: 1, fold: 2.86, hook: 1, grip: 1.5, sz: .24, srot: 1.3, srotR: 1.1, wing: 1.1, wingLow: 1.1, glow: .5 }],
  ['kaika', '開花', '打刀の長さのまま、全ての花弁が起きる。', { drum: 3 * T, lift: .13, sz: .1, srot: .75, wing: 1.25, wingLow: 1.25, seg: .1, glow: 1 }],
  ['kagizume', '鉤爪', '柄を立て、四本の刃を前へ並べる。', { drum: T, hook: 1, grip: 1.57, sz: .1, sfwd: 1.9, srot: .16, srotR: .2, bslide: .3, bfan: .16, glow: .5 }],
  ['gyakuga', '逆牙', '棟刀が裏返り、刃を外へ向けて反り返る。', { drum: -T, hop: .6, by: .2, bx: 0, roll: PI, wing: 1.2, wingLow: 1.2, glow: .6 }],
  ['kaichu', '懐刀', '刀身と柄を畳みきった最小の形。', { drum: -T, stow: 1, hook: 1, fold: 2.86, grip: 1.6, glow: 0 }],
  ['sange', '散華', '全ての部品が炉心の引力だけで宙に浮く。', { drum: 5 * T, slide: 1, by: .75, br: .05, gout: .7, pole: .16, sz: .24, srot: .9, wing: wings, wingLow: wings, seg: .4, tang: .6, fin: 1.75, glow: 1 }],
].map(([id, name, note, p, w], i) => ({ id, name, note, p, w: w || {}, no: i + 1 }));
export const MODES = FORMS.map(f => f.id);
const BY = Object.fromEntries(FORMS.map(f => [f.id, f])), ZERO = Object.fromEntries(Object.keys(WIN).map(k => [k, 0]));
export function evaluate(id, t) {
  const f = BY[id], out = { ...ZERO, srotR: 0, bow: id === 'yumi' };
  const u = k => { const [a, b, e = ease] = f.w[k] || WIN[k]; return e(clamp((t - a) / (b - a))); };
  for (const k in WIN) if (f.p[k]) out[k] = u(k) * f.p[k];
  out.srotR = u('srot') * (f.p.srotR ?? f.p.srot ?? 0);
  if (f.p.foldB === undefined) out.foldB = out.fold;
  if (f.p.hop) { const [a, b] = WIN.hop; out.hop = f.p.hop * Math.sin(PI * clamp((t - a) / (b - a))) ** 1; }
  if (['by', 'bx', 'roll', 'yaw', 'bfan'].some(k => f.p[k])) out.posts = u('posts');
  return out;
}

// The folding rule: two stacks of ten steel blades, hinged end to end like a carpenter's rule, on a carriage that rides the spine.
// Every blade lies in a layer of its own, so a stack can open into any curve without a blade meeting another. Each blade carries a leaf that swings out of it and broadens the edge.
export const LINKS = 10, LEN = .6, HOME = 3.05, BASE = .54, LAYER = .0175;
const D = Math.PI / 180, all = f => Array.from({ length: LINKS }, (_, i) => f(i) * D);
const shape = (phi, f) => ({ phi: phi * D, th: all(i => i ? f(i) : 0) }), at = (o, d = 0) => i => o[i] ?? d;
const pair = (phi, f) => [shape(90 + phi, f), shape(90 - phi, i => -f(i))]; // mirror images, either side of straight up
const front = (phi, f) => [shape(phi, f), shape(-phi, i => -f(i))]; // mirror images above and below the point
// [left stack, right stack]: first the direction it leaves the carriage (0 is towards the point, 90 is up), then the turn at each hinge
export const RULES = {
  kama: [shape(82, () => -15), null], kaeshi: [null, shape(98, () => 15)], wa: pair(81, () => -18), futawa: pair(72, () => -36), tsuno: pair(-14, () => -12), kuwa: pair(44, () => -10), ikari: pair(0, i => i < 5 ? 0 : -34), tei: pair(0, at({ 5: -90 })),
  kagi: [shape(90, i => i < 5 ? 0 : -42), null], uzu: [null, shape(60, i => 16 + 6 * i)], nami: [shape(90, i => 52 * Math.cos(i * 1.25)), null], kaminari: [shape(112, at({ 2: -95, 4: 95, 6: -95, 8: 95 })), null], mata: pair(28, () => 0), sao: [shape(90, () => 0), null],
  ha: pair(36, () => -8), kasa: pair(-10, at({ 3: -65 })),
  hoko: front(90, at({ 2: -90 })), hasami: front(82, () => -16), ono: front(-72, () => -15), ju: front(90, () => 0), yumi: front(62, i => i < 3 ? 14 : i > 6 ? -18 : 5), futauzu: front(-70, i => -13 - 6 * i), sasu: front(90, i => i < 4 ? -22 : 0), yari: [shape(0, () => 0), null], muchi: [shape(30, i => -44 * Math.cos((i - .5) * 1.1)), null], tsuki: front(25, i => i < 5 ? 16 : -26), ryogama: front(90, i => i < 3 ? 0 : -20),
  tobi: [shape(90, at({ 6: -110 })), null], shin: [shape(64, () => -5), null], esu: [shape(70, i => i < 5 ? 20 : -24), null], hiza: [shape(120, at({ 4: -100 })), null], kabuto: pair(-40, i => i < 4 ? 0 : 20), hane: pair(20, i => i < 3 ? 8 : -13), ato: front(-60, at({ 4: 75 })), ho: front(40, i => i < 5 ? 0 : -22),
};
// how far the leaves swing out: closed shapes stay smooth, bars and forks bristle
export const LEAF = { wa: 0, futawa: 0, uzu: 0, futauzu: 0, kuwa: .2, ha: .2, ju: .8, mata: .8, tei: .8, kasa: .8, hoko: .65, sasu: .65, sao: .8, tobi: .6, hiza: .5, ato: .6, yari: .55, kaminari: .55 };

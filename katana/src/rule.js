// The arms: two stacks of five sword segments on a carriage that grips the rail along the spine.
// Every segment lies in a layer of its own and turns on a lens-capped pivot, so an arm can open into any curve without a segment meeting another. A second edge slides out of each segment at the end.
export const LINKS = 5, LEN = .9, HOME = 3.64, BASE = .53, LAYER = .034, Z0 = .086;
const D = Math.PI / 180, all = f => Array.from({ length: LINKS }, (_, i) => f(i) * D);
const shape = (phi, f = () => 0) => ({ phi: phi * D, th: all(i => i ? f(i) : 0) }), at = (o, d = 0) => i => o[i] ?? d;
const pair = (phi, f = () => 0) => [shape(90 + phi, f), shape(90 - phi, i => -f(i))]; // mirror images, either side of straight up
const front = (phi, f = () => 0) => [shape(phi, f), shape(-phi, i => -f(i))]; // mirror images above and below the point
// [left arm, right arm]: first the direction it leaves the carriage (0 is towards the point, 90 is up), then the turn at each pivot
export const RULES = {
  kama: [shape(84, () => -33), null], kaeshi: [null, shape(96, () => 33)], wa: pair(72, () => -36), tsuno: pair(-14, () => -26), kuwa: pair(42, () => -21), ikari: pair(0, i => i < 3 ? 0 : -72), tei: pair(0, at({ 3: -90 })),
  kagi: [shape(90, i => i < 3 ? 0 : -75), null], uzu: [null, shape(60, i => 42 + 9 * i)], nami: [shape(115, i => i % 2 ? -52 : 52), null], kaminari: [shape(112, i => i % 2 ? -100 : 100), null], mata: pair(28), sao: [shape(100), null],
  kasa: pair(-10, at({ 2: -65 })), hoko: front(90, at({ 1: -90 })), hasami: front(76, () => -36), ono: front(-72, () => -33), ju: front(90), yumi: front(62, at({ 1: 24, 2: 14, 3: -10, 4: -42 })), futauzu: front(-70, i => -34 - 11 * i), sasu: front(90, i => i < 3 ? -42 : 0),
  yari: [shape(0), null], muchi: [shape(38, i => i % 2 ? -72 : 72), null], tsuki: front(25, i => i < 3 ? 34 : -52), ryogama: front(90, i => i < 2 ? 0 : -44), tobi: [shape(90, at({ 3: -110 })), null], shin: [shape(64, () => -9), null], esu: [shape(70, i => i < 3 ? 45 : -58), null],
  hiza: [shape(120, at({ 2: -100 })), null], kabuto: pair(-40, i => i < 2 ? 0 : 42), hane: pair(20, i => i < 2 ? 18 : -30), ato: front(-60, at({ 2: 75 })), ho: front(40, i => i < 3 ? 0 : -52),
};

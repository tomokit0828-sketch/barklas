// What the steel does. Tokens: joint + value, as in forms.js; w: windows that differ from the usual ones.
const PI = Math.PI, T = 2 * PI / 3;
export const HAFT = { S: 0, H: .46, M: .7, P: 1 };
const num = v => !v ? 1 : v === 'PI' ? PI : v === '-T' ? -T : v.startsWith('PI') ? PI + +v.slice(2) : +v;
export const read = spec => { const p = { drum: T }; for (const w of spec.split(' ')) if (w in HAFT) { if (HAFT[w]) p.pole = HAFT[w]; } else if (w) { const [, k, v] = w.match(/^([a-z]+[ABLRP]?)(?=$|[-.\d]|PI|-T)(.*)$/); p[k] = num(v); } return p; };
export const SKELETON = {
  tachi: 'S', choto: 'S lift.07 slide1.85', nagae: 'P', oyari: 'P lift.07 slide1.85', sori: 'S fold.5', nagi: 'P fold.5',
  kama: 'S slide1.06 stow fold-1.3', kagi: 'P slide1.06 stow fold-.65', tsuru: 'P slide1.06 stow fold-1.42 foldB1.42', geki: 'P slide1.06 stow fold-1.42 foldB0', ikari: 'S slide1.15 stow fold-2 foldB2',
  tate: 'S slide1.06 stow fold1.42', kata: 'P slide.75 fold0 foldB1.42', ori: 'H stow fold2.8', hebi: 'S seg.42 curl-.42', nagahebi: 'P slide1.85 seg.46 curl-.3', ryu: 'S slide.8 fold.16 foldB1.15 seg.46 curl.24', uzu: 'S slide1.06 stow fold-.5 foldB.3 seg.46 curl-.8',
  shini: 'P hook grip1.42', ken: 'S hook grip1.47', futa: 'P bslide.9 bfan.2', matsuba: 'S lift.3 bslide.9 bfan.7', chokaku: 'S lift.36 bslide.9 bfan1.45', kaeru: 'S lift.36 bslide.9 bfan2.1', 
  futaken: 'S hook grip1.47 lift.3 bslide.9 bfan.7', batsu: 'S by4 bx2.6 br-.75 tang.95', ukabi: 'S by2 bx3 br.45 tang.95', gyaku: 'S slide1.06 stow fold-.35', nagakama: 'P slide1.06 stow fold-1.6', nagamatsu: 'P lift.3 bslide.9 bfan1', tatenaga: 'P slide1.06 stow fold1.42', oriken: 'S hook grip1.47 stow fold2.8', hebiken: 'S hook grip1.47 seg.42 curl-.42', 
  nimai: 'S lift.36 bslide.5', juken: 'S lift.33 bslide1.75 grip.5', gattai: 'S hop.5 slide1.2 fold0 foldB-.36 bslide.12 by.23 br.13 rollPI latch.08',
  nito: 'S drum-T by1.5 bx-.7 br.13 tang.95 fin1.75', jito: 'S by2.6 bx2 br1.57 tang.95', soto: 'S hop2.2 bx-6.35 by.03 brPI-.26 tang.3', ryonagi: 'P hop2.6 bx-9.94 by.92 brPI-.414 tang.3',
  hana: 'S sz.1 sfwd2.75 srot1.1 srotR2.2 sweep2', nagahana: 'P sz.1 sfwd3.1 srot.4 srotR.9 sweep1.7', jumonji: 'P sz.1 sfwd2.3 srot1.5', sansa: 'P sz.1 sfwd2.7 srot.34 sweep.3', mori: 'S sz.1 sfwd3.1 srot2.6 sweep.6',
  hane: 'S wing1.7', nagahane: 'P wing1 slide1.1', nageikari: 'S pom', nokogiri: 'H fang', 
};
export const windows = p => ({ ...(p.tang === .3 ? { tang: [.92, 1] } : {}), ...(p.slide > 1.8 && !p.seg ? { slide: [.5, .95] } : {}), ...(p.seg && p.slide > 1 ? { slide: [.4, .8], seg: [.6, 1] } : {}) });

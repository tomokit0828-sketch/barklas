"""Images for the RTFKT edition: dot-matrix screen, lens HUD, clone tank, VOID vial, circuit-space sky."""
import json, math, os, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont
from textures import _fbm

LOGO = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo_outline.json")))
BOLT = LOGO[0]


def glow(im, r, k=1.):
    return ImageChops.screen(im, im.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * k))))


def topo(w, h, rnd, step=14, width=3, base=4):
    """Contour lines of a smooth random field as a mask."""
    f = _fbm(max(w, h), rnd, base).filter(ImageFilter.GaussianBlur(max(w, h) / 90)).crop((0, 0, w, h))
    q = f.point(lambda v: (v // step) * step)
    e = ImageChops.difference(q.filter(ImageFilter.MaxFilter(3)), q).point(lambda v: 255 if v else 0)
    return e.filter(ImageFilter.MaxFilter(width))


def draw_logo(d, cx, cy, s, fill, hole, only_bolt=False):
    for i, c in enumerate([BOLT] if only_bolt else LOGO):
        d.polygon([(cx + u * s, cy - v * s) for u, v in c], fill=hole if i == 6 else fill)


def screen(path, n=1024):
    rnd = random.Random(5)
    im = Image.new("RGB", (n, n), (7, 2, 16))
    im.paste((62, 16, 120), mask=topo(n, n, rnd, 12, 3))
    # dot-matrix logo
    c = 88; lo = Image.new("L", (c, c), 0)
    draw_logo(ImageDraw.Draw(lo), c / 2, c / 2, c * .8, 255, 0)
    d = ImageDraw.Draw(im); q = n / c
    for y in range(c):
        for x in range(c):
            if lo.getpixel((x, y)) > 100:
                d.rectangle((x * q + 1, y * q + 1, x * q + q - 2, y * q + q - 2), fill=(236, 226, 255))
    f = ImageFont.load_default(30)
    d.text((44, 40), "FORGING", font=f, fill=(190, 110, 255)); d.text((n - 210, 40), "SYNC 100%", font=f, fill=(190, 110, 255))
    d.text((44, n - 80), "CLONE X / VOID", font=f, fill=(190, 110, 255))
    d.rectangle((n - 330, n - 66, n - 44, n - 54), outline=(190, 110, 255)); d.rectangle((n - 330, n - 66, n - 110, n - 54), fill=(190, 110, 255))
    glow(im, 12, .7).save(path)


def lens(path, n=512):
    im = Image.new("RGB", (n, n), (16, 3, 34)); d = ImageDraw.Draw(im); c = n / 2
    for r, w, col in ((236, 8, (110, 30, 210)), (205, 3, (220, 170, 255)), (170, 2, (110, 30, 210))):
        d.ellipse((c - r, c - r, c + r, c + r), outline=col, width=w)
    for i in range(60):
        a = 2 * math.pi * i / 60; r = 212 if i % 5 else 200
        d.line((c + r * math.cos(a), c + r * math.sin(a), c + 230 * math.cos(a), c + 230 * math.sin(a)), fill=(220, 170, 255), width=3)
    b = [(c + u * 330, c - (v - .15) * 330) for u, v in BOLT]
    d.polygon(b, fill=(240, 228, 255))
    glow(im, 14, 1.).save(path)


# condensed block letters on a 6 x 14 cell, with octagonal corners
GLYPH = {
    "C": [[(1, 0), (6, 0), (6, 3), (3, 3), (3, 11), (6, 11), (6, 14), (1, 14), (0, 13), (0, 1)]],
    "L": [[(0, 0), (3, 0), (3, 11), (6, 11), (6, 14), (0, 14)]],
    "O": [[(1, 0), (5, 0), (6, 1), (6, 13), (5, 14), (1, 14), (0, 13), (0, 1)], [(2.6, 3), (3.4, 3), (3.4, 11), (2.6, 11)]],
    "N": [[(0, 0), (2.6, 0), (3.7, 6), (3.7, 0), (6, 0), (6, 14), (3.4, 14), (2.3, 8), (2.3, 14), (0, 14)]],
    "E": [[(0, 0), (6, 0), (6, 3), (3, 3), (3, 5.5), (5.4, 5.5), (5.4, 8.5), (3, 8.5), (3, 11), (6, 11), (6, 14), (0, 14)]],
    "X": [[(0, 0), (2.6, 0), (3, 3.4), (3.4, 0), (6, 0), (4.8, 7), (6, 14), (3.4, 14), (3, 10.6), (2.6, 14), (0, 14), (1.2, 7)]],
}


def tank(path, w=2048, h=4096):
    """u = along the tank, v = around it; the front sits at mid-height."""
    rnd = random.Random(9)
    a = _fbm(h, rnd, 6).crop((0, 0, w, h))
    im = Image.merge("RGB", (a.point(lambda v: min(255, max(0, int((v - 70) * 1.75)))), a.point(lambda v: max(0, (v - 150)) // 2),
                             a.point(lambda v: min(255, max(40, int((v - 40) * 1.9))))))
    im = ImageChops.multiply(im, Image.new("RGB", (w, h), (205, 120, 240)))
    d = ImageDraw.Draw(im)
    for _ in range(700):
        x, y, r = rnd.randrange(w), rnd.randrange(h), rnd.choice((2, 3, 3, 5, 8))
        d.ellipse((x - r, y - r, x + r, y + r), outline=(240, 170, 255), width=2)

    def wire(x, y, ang, L, wd):                 # dark neural veins
        for _ in range(int(L / 14)):
            ang += rnd.uniform(-.4, .4); x2, y2 = x + 14 * math.cos(ang), y + 14 * math.sin(ang)
            d.line((x, y, x2, y2), fill=(26, 4, 48), width=max(1, int(wd))); x, y = x2, y2; wd *= .97
            if rnd.random() < .07 and L > 120: wire(x, y, ang + rnd.choice((-.8, .8)), L * .5, wd * .7)
    for _ in range(26): wire(rnd.randrange(w), rnd.randrange(h), rnd.uniform(0, 6.3), 460, 9)
    im = glow(im, 18, .35); d = ImageDraw.Draw(im)
    cx, cy, k = w * (1.8 / 3.4), h * .475, 12.   # centred between the two belts
    x0 = cx - (6 * 6.0 + 5 * .7) * k * 1.05 / 2 + 0
    for i, ch in enumerate("CLONEX"):
        ox = x0 + i * 6.7 * k
        for j, p in enumerate(GLYPH[ch]):
            q = [(ox + a_ * k, cy - 7 * k * 1.9 + b_ * k * 1.9) for a_, b_ in p]
            if ch == "X": d.polygon(q, fill=(30, 6, 60)); d.line(q + q[:2], fill="white", width=8, joint="curve")
            else: d.polygon(q, fill="white" if j == 0 else (70, 14, 120))
    ex, ey = x0 + 6 * 6.7 * k - 24, cy + 7 * k * 1.9
    d.polygon([(ex + u * 190, ey - v * 190 + 10) for u, v in BOLT], fill="white")
    f = ImageFont.load_default(24); y = cy + 215; x = x0
    for _ in range(46):
        bw = rnd.choice((2, 3, 5)); d.rectangle((x, y, x + bw, y + 60), fill="white"); x += bw + rnd.choice((3, 4, 6))
        if x > x0 + 190: break
    d.text((x0 + 215, y - 4), "CODENAME: RTFKT PACK", font=f, fill="white")
    d.text((x0 + 215, y + 30), "TRAIT: LEGENDARY", font=f, fill="white")
    im.save(path)


def vial(path, w=512, h=1664):
    """Raised contour skin with VOID running up the panel."""
    rnd = random.Random(21)
    im = Image.new("RGB", (w, h), (24, 4, 52))
    im.paste((150, 50, 255), mask=topo(w, h, rnd, 9, 5, 9))
    t = Image.new("L", (640, 230), 0)
    ImageDraw.Draw(t).text((320, 115), "VOID", font=ImageFont.load_default(230), fill=255, anchor="mm", stroke_width=8)
    t = t.rotate(90, expand=True); x, y = (w - t.width) // 2, (h - t.height) // 2
    halo = Image.new("L", (w, h), 0); halo.paste(t, (x, y))
    im.paste((10, 2, 24), mask=halo.filter(ImageFilter.MaxFilter(25)))
    im.paste((245, 236, 255), mask=halo)
    glow(im, 9, .6).save(path)


def sky(path, w=6144, h=3072):
    """Equirectangular purple space threaded with stepped circuit traces."""
    rnd = random.Random(3); s = w // 512
    blob = Image.new("RGB", (512, 256), (5, 3, 12)); d = ImageDraw.Draw(blob)
    for _ in range(26):
        x, y, r = rnd.randrange(512), rnd.randrange(30, 190), rnd.randrange(18, 60)
        c = rnd.choice(((46, 14, 104), (34, 10, 80), (60, 26, 124), (8, 4, 20), (8, 4, 20)))
        for ox in (-512, 0, 512): d.ellipse((x + ox - r, y - r, x + ox + r, y + r), fill=c)
    im = blob.filter(ImageFilter.GaussianBlur(24)).resize((w, h), Image.BICUBIC)
    lines = Image.new("RGB", (w, h)); d = ImageDraw.Draw(lines)
    for _ in range(110):
        x, y = rnd.randrange(w), rnd.randrange(int(h * .1), int(h * .72)); a = rnd.uniform(-.35, .35) + rnd.choice((0, math.pi / 2)); p = [(x, y)]
        for i in range(rnd.randint(4, 11)):
            L = rnd.randint(40, 210); b = a + (i % 2) * rnd.choice((-1, 1)) * math.pi / 2
            x += L * math.cos(b); y += L * math.sin(b); p.append((x, y))
        k = rnd.uniform(.35, 1.); d.line(p, fill=(int(150 * k), int(60 * k), int(255 * k)), width=rnd.choice((3, 4, 5)), joint="curve")
    im = ImageChops.screen(im, glow(lines, 16, 1.4)); st = Image.new("RGB", (w, h)); d = ImageDraw.Draw(st)
    for _ in range(2600):
        x, y = rnd.randrange(w), rnd.randrange(h); r = rnd.choice((1, 1, 2, 2, 3, 5)); v = rnd.randint(110, 255)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(v, v, min(255, v + 25)))
    ImageChops.screen(im, glow(st, 4, 1.)).filter(ImageFilter.GaussianBlur(1.3)).save(path, quality=92)


def make(folder):
    os.makedirs(folder, exist_ok=True); out = {}
    for n, fn, ext in (("screen", screen, "png"), ("lens", lens, "png"), ("tank", tank, "jpg"), ("vial", vial, "png"), ("sky", sky, "jpg")):
        out[n] = os.path.join(folder, f"rtfkt_{n}.{ext}"); fn(out[n])
    return out

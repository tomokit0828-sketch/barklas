"""Images for the RTFKT edition: dot-matrix screen, lens HUD, clone tank, VOID vial, circuit-space sky."""
import json, math, os, random
import physics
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
    # dot-matrix logo
    c = 88; lo = Image.new("L", (c, c), 0)
    draw_logo(ImageDraw.Draw(lo), c / 2, c / 2, c * .8, 255, 0)
    d = ImageDraw.Draw(im); q = n / c
    for y in range(c):
        for x in range(c):
            if lo.getpixel((x, y)) > 100:
                d.rectangle((x * q + 1, y * q + 1, x * q + q - 2, y * q + q - 2), fill=(236, 226, 255))
    glow(im, 12, .7).save(path)


def page(kind):
    """Display pages behind the keys. Fixed read-outs of this model's own calculations (ergo_check.py, physics.py), not live data."""
    def draw(path, n=1024):
        im = Image.new("RGB", (n, n), (7, 2, 16)); d = ImageDraw.Draw(im); W, V = (240, 232, 255), (176, 92, 255); D = (70, 34, 120)
        t = lambda x, y, s, size, c=W, a="mm": d.text((x, y), s, font=ImageFont.load_default(size), fill=c, anchor=a)
        t(n / 2, 120, kind, 84, V)
        if kind == "LOAD":                     # side balance: the load sits 1.3 cm right of centre
            t(n / 2, 330, "13.2 kg", 190)
            d.rounded_rectangle((132, 540, 892, 580), 20, fill=D); d.rectangle((508, 510, 516, 610), fill=W)
            x = 512 + 1.3 / 6 * 380; d.ellipse((x - 42, 518, x + 42, 602), fill=V); t(100, 560, "L", 70); t(924, 560, "R", 70)
            t(n / 2, 740, "1.3 cm RIGHT", 96); t(n / 2, 870, "SHIFT CARGO LEFT", 84, V)
        if kind == "PACE":                     # cord stiffness follows the walking speed
            t(n / 2, 310, f"{physics.SPEED} km/h", 180)
            vs = (4., 4.8, 5.6, 6.4)
            for i, v in enumerate(vs):
                h = physics.stiffness(v) * .62; x = 212 + i * 200; d.rounded_rectangle((x - 62, 800 - h, x + 62, 800), 14, fill=V if v == physics.SPEED else D); t(x, 850, f"{v:g}", 60)
            t(n / 2, 940, f"CORD {round(physics.stiffness(physics.SPEED), -1):.0f} N/m", 84, V)
        if kind == "FLUID":                    # stirrer speed, air pressure of the cover
            t(n / 2, 310, f"{physics.STIR * 60 / 2 / math.pi:.0f} rpm", 180); d.line((180, 450, 844, 450), fill=D, width=8)
            t(n / 2, 590, f"\u00b1{physics.DP:.0f} Pa", 160); t(n / 2, 740, "COVER AIR", 84, V)
            for i in range(4): d.rounded_rectangle((292 + (i % 2) * 230, 800 + (i // 2) * 74, 502 + (i % 2) * 230, 860 + (i // 2) * 74), 22, fill=V if i < 2 else D)
        if kind == "SYNC":                     # cables locked: the pack's beat runs to the headgear and the chest dock
            d.line((190, 290, 834, 290), fill=V, width=16)
            for x, w in ((190, "HEAD"), (512, "PACK"), (834, "BODY")): d.ellipse((x - 84, 290 - 84, x + 84, 290 + 84), fill=(7, 2, 16), outline=V, width=16); d.ellipse((x - 34, 290 - 34, x + 34, 290 + 34), fill=W); t(x, 435, w, 66)
            t(n / 2, 640, f"{60 / physics.BEAT:.0f} / min", 170); q = [(130, 850), (330, 850), (380, 780), (440, 930), (500, 850), (640, 850), (670, 815), (700, 880), (730, 850), (894, 850)]; d.line(q, fill=V, width=14, joint="curve")
        glow(im, 10, .5).save(path)
    return draw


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


def tank(path, w=1024, h=2048):
    """Calm glowing fluid: soft clouds, no print. u = along the tank, v = around it."""
    a = _fbm(h, random.Random(9), 4).crop((0, 0, w, h)).filter(ImageFilter.GaussianBlur(9))
    Image.merge("RGB", (a.point(lambda v: min(255, max(16, int((v - 70) * 1.5)))), a.point(lambda v: max(4, (v - 120) // 3)), a.point(lambda v: min(255, max(50, int((v - 50) * 1.8)))))).save(path)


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


def sky(path, w=2048, h=1024):
    """Plain violet-black backdrop, a little lighter at the horizon."""
    im = Image.new("RGB", (1, h))
    for y in range(h):
        k = math.exp(-((y / h - .5) / .13) ** 2); im.putpixel((0, y), (int(5 + 30 * k), int(3 + 11 * k), int(12 + 60 * k)))
    im.resize((w, h)).save(path, quality=95)


def make(folder):
    os.makedirs(folder, exist_ok=True); out = {}
    for n, fn, ext in (("screen", screen, "png"), ("lens", lens, "png"), ("tank", tank, "jpg"), ("vial", vial, "png"), ("sky", sky, "jpg"), *((k, page(k), "png") for k in ("LOAD", "PACE", "FLUID", "SYNC"))):
        out[n] = os.path.join(folder, f"rtfkt_{n}.{ext}"); fn(out[n])
    return out

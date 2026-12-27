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
    # dot-matrix logo
    c = 88; lo = Image.new("L", (c, c), 0)
    draw_logo(ImageDraw.Draw(lo), c / 2, c / 2, c * .8, 255, 0)
    d = ImageDraw.Draw(im); q = n / c
    for y in range(c):
        for x in range(c):
            if lo.getpixel((x, y)) > 100:
                d.rectangle((x * q + 1, y * q + 1, x * q + q - 2, y * q + q - 2), fill=(236, 226, 255))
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
    for n, fn, ext in (("screen", screen, "png"), ("lens", lens, "png"), ("tank", tank, "jpg"), ("vial", vial, "png"), ("sky", sky, "jpg")):
        out[n] = os.path.join(folder, f"rtfkt_{n}.{ext}"); fn(out[n])
    return out

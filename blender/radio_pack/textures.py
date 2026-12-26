"""Draws the two green display images (map CRT, lens reticle)."""
import math, os, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops


def _noise(size, cells, rnd):
    im = Image.new("L", (cells, cells))
    im.putdata([rnd.randint(0, 255) for _ in range(cells * cells)])
    return im.resize((size, size), Image.BICUBIC)


def _fbm(size, rnd, base=4):
    out = _noise(size, base, rnd)
    for i, w in enumerate((.28, .16, .08, .05)):
        out = Image.blend(out, _noise(size, base * 2 ** (i + 1), rnd), w)
    return out


def screen(path, n=1024):
    rnd = random.Random(11)
    f = _fbm(n, rnd, 5)
    im = Image.new("RGB", (n, n), (8, 104, 14))
    im.paste((9, 78, 16), mask=f.point(lambda v: 255 if v > 128 else 0))
    im.paste((9, 46, 16), mask=f.point(lambda v: 255 if v > 150 else 0))
    # river / contour line: thin iso-band of a second field
    g = _fbm(n, rnd, 3)
    im.paste((5, 38, 12), mask=g.point(lambda v: 255 if 122 < v < 126 else 0))
    d = ImageDraw.Draw(im)
    for _ in range(58):                       # little map labels
        x, y = rnd.randint(30, n - 110), rnd.randint(30, n - 40)
        for _ in range(rnd.choice((1, 1, 1, 2))):
            cx = x
            for _ in range(rnd.randint(2, 5)):
                w = rnd.randint(6, 16)
                d.rectangle((cx, y, cx + w, y + 6), fill=(100, 225, 80))
                cx += w + 4
            y += 13
    for y in range(0, n, 6):                  # scan lines
        d.line((0, y, n, y), fill=(4, 60, 10), width=1)
    glow = im.filter(ImageFilter.GaussianBlur(7))
    ImageChops.screen(im, glow.point(lambda v: v // 3)).save(path)


def lens(path, n=512):
    im = Image.new("RGB", (n, n), (3, 40, 12))
    d = ImageDraw.Draw(im)
    c = n / 2
    hi, mid = (60, 220, 80), (16, 110, 32)

    def ring(x, y, r, w, col):
        d.ellipse((x - r, y - r, x + r, y + r), outline=col, width=w)

    def gear(x, y, r, teeth, col):
        pts = []
        for i in range(teeth * 4):
            a = 2 * math.pi * i / (teeth * 4)
            q = r if i % 4 < 2 else r * .8
            pts.append((x + q * math.cos(a), y + q * math.sin(a)))
        d.polygon(pts, fill=col)
        d.ellipse((x - r * .4, y - r * .4, x + r * .4, y + r * .4), fill=(3, 40, 12))

    ring(c, c, 235, 10, mid); ring(c, c, 205, 4, hi)
    gear(c + 60, c - 25, 105, 12, mid)
    gear(c - 85, c + 70, 62, 9, hi)
    gear(c - 80, c - 80, 48, 8, mid)
    for i in range(48):
        a = 2 * math.pi * i / 48
        d.line((c + 212 * math.cos(a), c + 212 * math.sin(a),
                c + 228 * math.cos(a), c + 228 * math.sin(a)), fill=hi, width=3)
    im.save(path)


def purple(path):
    """Recolour a green display to violet, keeping its brightness structure."""
    r, g, b = Image.open(path).convert("RGB").split()
    Image.merge("RGB", (g.point(lambda v: int(v * .78)), r.point(lambda v: int(v * .5)),
                        g.point(lambda v: min(255, int(v * 1.25))))).save(path)


def make(folder, theme="purple"):
    os.makedirs(folder, exist_ok=True)
    a, b = os.path.join(folder, "screen.png"), os.path.join(folder, "lens.png")
    screen(a); lens(b)
    if theme == "purple": purple(a); purple(b)
    return a, b

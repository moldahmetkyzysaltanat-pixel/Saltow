"""Фотосы табылмаған көріністерге стильдендірілген иллюстрациялар:
кең дала (күн батысы, қау) және Астана (Бәйтерек, Хан Шатыр, Ақорда)."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter


def _grad(w, h, stops):
    ys = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, 1, 3))
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = ((ys >= p0) & (ys <= p1))[..., None]
        k = ((ys - p0) / max(p1 - p0, 1e-6))[..., None]
        out = np.where(m, np.array(c0) * (1 - k) + np.array(c1) * k, out)
    return np.repeat(out, w, axis=1)


def _glow(im, xy, r, col, strength=1.0):
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x, y = xy
    for k in range(10, 0, -1):
        rr = r * k / 3
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=col + (int(14 * strength),))
    lay = lay.filter(ImageFilter.GaussianBlur(r * 0.6))
    im.alpha_composite(lay)


def _ridge(rng, w, base, amp, n=6):
    xs = np.arange(w)
    y = np.full(w, float(base))
    for i in range(n):
        f = (i + 1) * rng.uniform(0.6, 1.4) / w * 2 * math.pi
        y += amp / (i + 1) ** 1.2 * np.sin(xs * f + rng.uniform(0, 6.28))
    return y


def steppe(w=1600, h=1920, seed=5):
    rng = np.random.default_rng(seed)
    hz = int(h * 0.56)
    sky = _grad(w, h, [(0, (38, 62, 128)), (0.32, (120, 120, 170)), (0.48, (246, 170, 112)),
                       (0.56, (255, 214, 150)), (1, (255, 214, 150))])
    im = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")
    # бұлттар
    cl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(cl)
    for _ in range(26):
        x, y = rng.uniform(-100, w), rng.uniform(h * 0.08, h * 0.42)
        rw, rh = rng.uniform(120, 360), rng.uniform(16, 40)
        d.ellipse((x, y, x + rw, y + rh), fill=(255, 196, 170, 70))
    im.alpha_composite(cl.filter(ImageFilter.GaussianBlur(14)))
    _glow(im, (w * 0.62, hz - 40), 120, (255, 220, 160), 1.4)
    d = ImageDraw.Draw(im)
    d.ellipse((w * 0.62 - 58, hz - 98, w * 0.62 + 58, hz + 18), fill=(255, 236, 190, 255))
    # алыс қыраттар
    for k, (col, base, amp) in enumerate([((150, 120, 150), hz - 30, 30), ((176, 128, 120), hz - 8, 18)]):
        y = _ridge(rng, w, base, amp)
        poly = [(0, h)] + [(x, y[x]) for x in range(0, w, 8)] + [(w, h)]
        d.polygon(poly, fill=col + (255,))
    # дала — алтын шөп, тереңдікке қарай ашық
    ground = _grad(w, h - hz, [(0, (214, 160, 92)), (0.35, (196, 138, 64)), (1, (120, 82, 40))])
    g = Image.fromarray(ground.astype(np.uint8)).convert("RGBA")
    im.alpha_composite(g, (0, hz))
    d = ImageDraw.Draw(im, "RGBA")
    # жылқылар (алыс силуэт)
    for hx in (w * 0.22, w * 0.27, w * 0.31, w * 0.80):
        hy = hz + 26 + rng.uniform(-4, 6)
        s = rng.uniform(0.9, 1.15)
        c = (70, 44, 30, 235)
        d.ellipse((hx - 16 * s, hy - 10 * s, hx + 14 * s, hy + 3 * s), fill=c)
        d.polygon([(hx + 10 * s, hy - 6 * s), (hx + 22 * s, hy - 20 * s), (hx + 26 * s, hy - 16 * s),
                   (hx + 16 * s, hy - 2 * s)], fill=c)
        for lx in (-12, -6, 6, 11):
            d.line([(hx + lx * s, hy), (hx + lx * s, hy + 13 * s)], fill=c, width=2)
    # қау / шөп сабақтары
    for _ in range(5200):
        y0 = hz + (rng.random() ** 1.6) * (h - hz)
        depth = (y0 - hz) / (h - hz)
        x0 = rng.uniform(-20, w + 20)
        L = 6 + depth * 120 * rng.uniform(0.5, 1.2)
        ang = -math.pi / 2 + rng.normal(0.18, 0.18)
        x1, y1 = x0 + math.cos(ang) * L, y0 + math.sin(ang) * L
        lum = rng.uniform(0.8, 1.15)
        col = (int(min(255, 236 * lum)), int(min(255, 188 * lum)), int(min(255, 110 * lum)), int(120 + 100 * depth))
        d.line([(x0, y0), (x1, y1)], fill=col, width=max(1, int(1 + depth * 3)))
    # ақ қау шашақтары жарықта
    for _ in range(260):
        y0 = hz + 60 + rng.random() * (h - hz - 60)
        depth = (y0 - hz) / (h - hz)
        x0 = rng.uniform(0, w)
        L = 40 + depth * 160
        pts = [(x0 + i * L / 10 + math.sin(i * 0.5) * 6, y0 - i * L / 14) for i in range(11)]
        d.line(pts, fill=(255, 240, 210, int(110 + 100 * depth)), width=max(1, int(depth * 4)))
    vign = Image.new("L", (w, h), 0)
    ImageDraw.Draw(vign).ellipse((-w * 0.2, -h * 0.1, w * 1.2, h * 1.1), fill=255)
    vign = vign.filter(ImageFilter.GaussianBlur(200))
    dark = Image.new("RGBA", (w, h), (30, 18, 20, 255))
    out = Image.composite(im, dark, vign.point(lambda v: int(90 + v * 165 / 255)))
    return out.convert("RGB")


def astana(w=1600, h=1920, seed=8):
    rng = np.random.default_rng(seed)
    hz = int(h * 0.62)
    sky = _grad(w, h, [(0, (22, 18, 64)), (0.3, (70, 40, 120)), (0.5, (196, 92, 120)), (0.62, (255, 170, 110)),
                       (1, (255, 170, 110))])
    im = Image.fromarray(sky.astype(np.uint8)).convert("RGBA")
    _glow(im, (w * 0.3, hz - 30), 160, (255, 190, 130), 1.2)
    # жұлдыздар
    d = ImageDraw.Draw(im, "RGBA")
    for _ in range(90):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.3)
        d.ellipse((x, y, x + 2.2, y + 2.2), fill=(255, 255, 255, int(rng.uniform(60, 200))))
    sil = (28, 20, 48, 255)
    # артқы мұнаралар
    x = -20
    while x < w:
        bw = rng.uniform(50, 120)
        bh = rng.uniform(120, 420)
        col = (44, 30, 70, 255)
        d.rectangle((x, hz - bh, x + bw, hz), fill=col)
        for wy in range(int(hz - bh + 14), hz - 10, 22):
            for wx in range(int(x + 8), int(x + bw - 8), 16):
                if rng.random() < 0.38:
                    d.rectangle((wx, wy, wx + 6, wy + 9), fill=(255, 206, 130, int(rng.uniform(120, 230))))
        x += bw + rng.uniform(4, 30)
    # Хан Шатыр (шатыр)
    kx = w * 0.16
    d.polygon([(kx - 190, hz), (kx + 30, hz - 360), (kx + 46, hz - 380), (kx + 230, hz)], fill=(56, 42, 92, 255))
    d.line([(kx + 30, hz - 360), (kx + 46, hz - 380)], fill=(255, 220, 170, 255), width=4)
    # Ақорда (күмбез)
    ax = w * 0.80
    d.ellipse((ax - 90, hz - 245, ax + 90, hz - 65), fill=(70, 120, 200, 255))
    d.rectangle((ax - 150, hz - 150, ax + 150, hz), fill=sil)
    for wx in range(int(ax - 130), int(ax + 130), 26):
        d.rectangle((wx, hz - 120, wx + 10, hz - 40), fill=(255, 214, 150, 170))
    d.line([(ax, hz - 290), (ax, hz - 243)], fill=(255, 214, 120, 255), width=5)
    d.ellipse((ax - 9, hz - 302, ax + 9, hz - 284), fill=(255, 214, 120, 255))
    # Бәйтерек: ақ діңгек, жоғарыда тостаған тәрізді «бұтақтар», ішінде алтын шар
    bx, top = w * 0.5, hz - 900
    sph_y, sph_r = top + 120, 92
    white = (244, 240, 236, 255)
    d.polygon([(bx - 58, hz), (bx - 17, sph_y + 170), (bx + 17, sph_y + 170), (bx + 58, hz)], fill=white)
    for i in range(1, 12):
        k = i / 12
        y = hz - k * (hz - sph_y - 170)
        hwid = 58 - 41 * k
        d.line([(bx - hwid, y), (bx + hwid, y - 30)], fill=(200, 196, 210, 255), width=2)
        d.line([(bx + hwid, y), (bx - hwid, y - 30)], fill=(200, 196, 210, 255), width=2)
    for i in range(19):
        a = math.pi * (0.12 + 0.76 * i / 18)
        x2, y2 = bx + math.cos(a) * 128, sph_y + 30 - math.sin(a) * 40
        d.line([(bx, sph_y + 175), (x2, y2)], fill=white, width=6)
    _glow(im, (bx, sph_y), sph_r, (255, 200, 90), 2.2)
    d = ImageDraw.Draw(im, "RGBA")
    sph = Image.new("RGBA", (sph_r * 2 + 2, sph_r * 2 + 2), (0, 0, 0, 0))
    g = _grad(sph_r * 2 + 2, sph_r * 2 + 2, [(0, (255, 236, 160)), (0.5, (246, 176, 54)), (1, (170, 96, 20))])
    gi = Image.fromarray(g.astype(np.uint8)).convert("RGBA")
    m = Image.new("L", gi.size, 0)
    ImageDraw.Draw(m).ellipse((0, 0, gi.width - 1, gi.height - 1), fill=255)
    gi.putalpha(m)
    im.alpha_composite(gi, (int(bx - sph_r), int(sph_y - sph_r)))
    d.ellipse((bx - sph_r * 0.55, sph_y - sph_r * 0.7, bx - sph_r * 0.05, sph_y - sph_r * 0.3), fill=(255, 255, 240, 120))
    # жағалау + Есіл өзеніндегі шағылыс
    d.rectangle((0, hz, w, hz + 14), fill=sil)
    refl = im.crop((0, hz - (h - hz - 14), w, hz)).transpose(Image.FLIP_TOP_BOTTOM)
    refl = refl.filter(ImageFilter.GaussianBlur(3))
    water = Image.new("RGBA", refl.size, (20, 20, 60, 140))
    refl.alpha_composite(water)
    arr = np.asarray(refl).astype(np.float32)
    rows = np.arange(arr.shape[0])
    shift = (np.sin(rows * 0.21) * 6).astype(int)
    arr = np.stack([np.roll(arr[i], shift[i], axis=0) for i in rows])
    im.alpha_composite(Image.fromarray(arr.astype(np.uint8)), (0, hz + 14))
    return im.convert("RGB")


if __name__ == "__main__":
    import sys
    steppe().save(sys.argv[1] + "/steppe.jpg", quality=92)
    astana().save(sys.argv[1] + "/astana.jpg", quality=92)

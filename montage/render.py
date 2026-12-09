"""ADecor.kz — Del Papa × Nutella пряник үйі, Instagram Reels монтажы.

Стиль: docs/style/MOTION_STYLE.md (шрифт + моушн), бірақ графика ақ-қара.
Қолдануы: python3 render.py <src_dir> <gfx_dir> <out.mp4>
"""
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from music import BEAT, make_music  # noqa: E402

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, GFX, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS = 1080, 1920, 30
FONT_DIR = "/usr/share/fonts/opentype/inter/"
F_BLACK = FONT_DIR + "InterDisplay-Black.otf"
F_BOLD = FONT_DIR + "InterDisplay-Bold.otf"
F_SEMI = FONT_DIR + "InterDisplay-SemiBold.otf"
XF = 6  # crossfade frames between shots

# ---------------------------------------------------------------- shots
# file, start, dur, zoom_from, zoom_to, (cx0,cy0)->(cx1,cy1), shot type
XS = XF / FPS


def beats(n):  # кадр ұзақтығы битке тураланады (100 BPM)
    return round(n * BEAT + XS, 3)


SHOTS = [
    ("IMG_4849.mov", 0.0, beats(4), 1.00, 1.10, (0.5, 0.42), (0.5, 0.42)),   # жалпы — hook
    ("IMG_4869.mov", 1.4, beats(4), 1.00, 1.06, (0.5, 0.45), (0.5, 0.42)),   # орта — фасад
    ("IMG_4838.mov", 0.4, beats(4), 1.30, 1.42, (0.55, 0.30), (0.55, 0.32)), # деталь — жарық
    ("IMG_4850.mov", 0.3, beats(4), 1.10, 1.00, (0.45, 0.50), (0.45, 0.50)), # ірі — пряник адам
    ("IMG_4853.mov", 2.0, beats(4), 1.00, 1.06, (0.5, 0.5), (0.5, 0.5)),     # деталь — сыйлық, шырша
    ("IMG_4857.mov", 0.4, beats(3), 1.16, 1.04, (0.5, 0.45), (0.5, 0.45)),   # орта — өрнек
    ("IMG_4843.mov", 0.0, beats(3), 1.00, 1.10, (0.45, 0.50), (0.42, 0.50)), # орта
    ("IMG_4840.mov", 1.2, beats(6), 1.12, 1.00, (0.45, 0.48), (0.55, 0.48)), # жалпы — тапсырыс
    ("IMG_4869.mov", 3.5, beats(4), 1.00, 1.12, (0.5, 0.40), (0.5, 0.36)),   # орта/ірі — жекеге жаз
]
END_SRC = ("IMG_4840.mov", 4.6, 1.2)  # соңғы карточка фоны
END_DUR = 6 * BEAT
CLICK = 2.3  # соңғы карточкада батырма басылатын сәт


def load_frames(name, start, dur):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", f"{SRC}/{name}",
           "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return [np.frombuffer(raw, np.uint8, W * H * 3, i * W * H * 3).reshape(H, W, 3) for i in range(n)]


def ease(t):  # easeOutCubic
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.4):
    t = min(max(t, 0.0), 1.0) - 1
    return t * t * ((s + 1) * t + s) + 1


def kenburns(frame, z, cx, cy):
    im = Image.fromarray(frame)
    cw, ch = W / z, H / z
    x0 = min(max(cx * W - cw / 2, 0), W - cw)
    y0 = min(max(cy * H - ch / 2, 0), H - ch)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


_VIG = None


def vignette():
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = ((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2
        _VIG = (1 - 0.35 * np.clip(d, 0, 1))[..., None].astype(np.float32)
    return _VIG


def grade_fast(im):
    a = np.asarray(im).astype(np.float32) / 255
    a = np.where(a > 0.85, 0.85 + (a - 0.85) * 0.7, a)
    a = 0.5 + (a - 0.5) * 1.06
    lum = a.mean(2, keepdims=True)
    a = lum + (a - lum) * 0.92
    a = a * vignette()
    return np.clip(a * 255, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- graphics
def font(path, size):
    return ImageFont.truetype(path, size)


def text_layer(txt, fnt, fill=(255, 255, 255), shadow=True, tracking=0):
    """Мәтінді RGBA қабат ретінде (көлеңкесімен) салу."""
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    widths = [d0.textlength(c, font=fnt) for c in txt]
    tw = int(sum(widths) + tracking * (len(txt) - 1)) + 4
    asc, desc = fnt.getmetrics()
    th = asc + desc
    pad = 40
    lay = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = pad
    for c, w in zip(txt, widths):
        d.text((x, pad), c, font=fnt, fill=fill + (255,))
        x += w + tracking
    if shadow:
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        alpha = lay.split()[3].filter(ImageFilter.GaussianBlur(14))
        sh.putalpha(alpha.point(lambda v: int(v * 0.55)))
        sh.alpha_composite(lay)
        lay = sh
    return lay


def place(canvas, lay, cx, cy, opacity=1.0, scale=1.0, blur=0.0, dy=0):
    if opacity <= 0.01:
        return
    if scale != 1.0:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.BICUBIC)
    if blur > 0.3:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    if opacity < 1:
        a = lay.split()[3].point(lambda v: int(v * opacity))
        lay = lay.copy()
        lay.putalpha(a)
    canvas.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2 + dy)))


_SPARK = None


def sparkle_img():
    """4 сәулелі жарқыл (✨) — ақ, жұмсақ жарқырауымен."""
    global _SPARK
    if _SPARK is None:
        S = 160
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c, L, w = S / 2, S * 0.42, S * 0.07
        d.polygon([(c, c - L), (c + w, c - w), (c + L, c), (c + w, c + w), (c, c + L),
                   (c - w, c + w), (c - L, c), (c - w, c - w)], fill=(255, 255, 255, 255))
        glow = im.filter(ImageFilter.GaussianBlur(10))
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        out.alpha_composite(glow)
        out.alpha_composite(glow)
        out.alpha_composite(im)
        _SPARK = out
    return _SPARK


def draw_sparkle(cv, x, y, t, t0, size=1.0, dur=1.1):
    p = (t - t0) / dur
    if not 0 < p < 1:
        return
    k = math.sin(p * math.pi) ** 1.5
    im = sparkle_img().rotate(p * 90, resample=Image.BICUBIC)
    place(cv, im, x, y, opacity=k, scale=max(0.05, k * size))


class Keyword:
    """Үлкен кілт сөз: әріп-әріппен blur-in + көтерілу, астынан сызық, жарқыл."""

    def __init__(self, txt, t0, t1, y=470, size=160, sparkle=True):
        while True:
            f = font(F_BLACK, size)
            tr = -size * 0.03
            d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
            ws = [d0.textlength(c, font=f) for c in txt]
            tot = sum(ws) + tr * (len(txt) - 1)
            if tot <= W * 0.88 or size < 60:
                break
            size = int(size * 0.94)
        self.chars = []
        x = W / 2 - tot / 2
        for c, w in zip(txt, ws):
            if c != " ":
                self.chars.append((text_layer(c, f), x + w / 2))
            x += w + tr
        self.tot, self.size = tot, size
        self.t0, self.t1, self.y, self.sparkle = t0, t1, y, sparkle

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        o = ease((self.t1 - t) / 0.3)
        for k, (lay, cx) in enumerate(self.chars):
            i = ease((t - self.t0 - k * 0.035) / 0.4)
            a = min(i, o)
            if a > 0.01:
                place(cv, lay, cx, self.y, opacity=a, blur=(1 - a) * 14, dy=(1 - i) * 50)
        # астыңғы сызық — ортадан екі жаққа өседі
        g = ease((t - self.t0 - 0.3) / 0.45) * o
        if g > 0.01:
            half = self.tot * 0.18 * g
            yl = self.y + self.size * 0.62
            ImageDraw.Draw(cv, "RGBA").rounded_rectangle(
                (W / 2 - half, yl, W / 2 + half, yl + 6), radius=3, fill=(255, 255, 255, int(230 * o)))
        if self.sparkle:
            draw_sparkle(cv, W / 2 - self.tot / 2 - 10, self.y - self.size * 0.55, t, self.t0 + 0.35, 0.75)
            draw_sparkle(cv, W / 2 + self.tot / 2 + 5, self.y + self.size * 0.30, t, self.t0 + 0.6, 0.5)


class Subtitle:
    """Сөзбе-сөз субтитр (blur + opacity)."""

    def __init__(self, txt, t0, t1, y=1240, size=58, step=0.11, font_path=F_BOLD):
        self.f = font(font_path, size)
        self.t0, self.t1, self.y, self.step = t0, t1, y, step
        words = txt.split()
        d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        space = d0.textlength(" ", font=self.f)
        # жолдарға бөлу
        lines, cur, cw = [], [], 0
        for w in words:
            ww = d0.textlength(w, font=self.f)
            if cur and cw + space + ww > W * 0.80:
                lines.append(cur)
                cur, cw = [], 0
            cur.append((w, ww))
            cw += (space if len(cur) > 1 else 0) + ww
        lines.append(cur)
        lh = size * 1.22
        self.items = []
        y0 = y - (len(lines) - 1) * lh / 2
        for li, line in enumerate(lines):
            tot = sum(ww for _, ww in line) + space * (len(line) - 1)
            x = W / 2 - tot / 2
            for w, ww in line:
                self.items.append((text_layer(w, self.f), x + ww / 2, y0 + li * lh))
                x += ww + space

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        o = ease((self.t1 - t) / 0.25)
        for k, (lay, cx, cy) in enumerate(self.items):
            i = ease((t - self.t0 - k * self.step) / 0.22)
            a = min(i, o)
            if a > 0:
                place(cv, lay, cx, cy, opacity=a, blur=(1 - a) * 9, dy=(1 - i) * 14)


class Pill:
    """Ақ таблетка-белгі (қара мәтін)."""

    def __init__(self, txt, t0, t1, y, size=44, inverted=False, icon=False):
        f = font(F_BOLD, size)
        d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        tw = d0.textlength(txt, font=f)
        iw = size * 1.3 if icon else 0
        ph, pw = int(size * 2.0), int(tw + iw + size * 1.6)
        lay = Image.new("RGBA", (pw + 60, ph + 60), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        bg, fg = ((255, 255, 255, 240), (0, 0, 0, 255)) if not inverted else ((0, 0, 0, 200), (255, 255, 255, 255))
        d.rounded_rectangle((30, 30, 30 + pw, 30 + ph), radius=ph // 2, fill=bg)
        if inverted:
            d.rounded_rectangle((30, 30, 30 + pw, 30 + ph), radius=ph // 2, outline=(255, 255, 255, 120), width=2)
        asc, desc = f.getmetrics()
        tx = 30 + (pw - tw - iw) / 2 + iw
        d.text((tx, 30 + (ph - asc - desc) / 2 + 2), txt, font=f, fill=fg)
        if icon:  # қағаз ұшақ
            ix, iy, s = tx - iw, 30 + ph / 2, size * 0.5
            d.polygon([(ix, iy - s * 0.1), (ix + s * 2, iy - s), (ix + s * 1.3, iy + s),
                       (ix + s * 0.8, iy + s * 0.25)], fill=fg)
            d.line([(ix + s * 0.8, iy + s * 0.25), (ix + s * 2, iy - s)], fill=bg, width=3)
        self.lay, self.t0, self.t1, self.y = lay, t0, t1, y

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        i = ease_back((t - self.t0) / 0.35)
        o = ease((self.t1 - t) / 0.25)
        k = min(ease((t - self.t0) / 0.25), o)
        place(cv, self.lay, W / 2, self.y, opacity=k, scale=0.85 + 0.15 * i, blur=(1 - k) * 10)


class Logo:
    def __init__(self, path, width, t0, t1, y, opacity=1.0):
        im = Image.open(path).convert("RGBA")
        self.lay = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
        self.t0, self.t1, self.y, self.op = t0, t1, y, opacity

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        i = ease((t - self.t0) / 0.5)
        o = ease((self.t1 - t) / 0.3)
        k = min(i, o)
        place(cv, self.lay, W / 2, self.y, opacity=k * self.op, scale=1.06 - 0.06 * i, blur=(1 - k) * 16)


class Snow:
    """Жеңіл қар — екі тереңдік қабаты, көзге жұмсақ."""

    def __init__(self, n=55, seed=3):
        r = np.random.default_rng(seed)
        self.f = [(r.uniform(0, W), r.uniform(0, H), r.uniform(50, 170), r.uniform(1.5, 6.5),
                   r.uniform(15, 45), r.uniform(0, 6.28), r.uniform(0.6, 1.4)) for _ in range(n)]

    def draw(self, cv, t):
        d = ImageDraw.Draw(cv, "RGBA")
        for x0, y0, v, sz, amp, ph, fr in self.f:
            y = (y0 + v * t) % (H + 40) - 20
            x = x0 + amp * math.sin(t * fr + ph)
            a = int(60 + 120 * (sz - 1.5) / 5)
            d.ellipse((x - sz * 1.8, y - sz * 1.8, x + sz * 1.8, y + sz * 1.8), fill=(255, 255, 255, a // 5))
            d.ellipse((x - sz, y - sz, x + sz, y + sz), fill=(255, 255, 255, a))


class Chips:
    """Тапсырыс түрлері — қара-ақ таблеткалар кезекпен «секіріп» шығады."""

    def __init__(self, items, t0, t1, y, size=42, per_row=2, times=None):
        self.pills = []
        rows = [items[i:i + per_row] for i in range(0, len(items), per_row)]
        k = 0
        for ri, row in enumerate(rows):
            lays = [Pill(x, 0, 0, 0, size=size, inverted=True).lay for x in row]
            tot = sum(l.width - 60 for l in lays) + 24 * (len(lays) - 1)
            x = W / 2 - tot / 2
            for l in lays:
                cx = x + (l.width - 60) / 2
                ts = times[k] if times else t0 + k * 0.18
                self.pills.append((l, cx, y + ri * (size * 2.0 + 26), ts))
                x += l.width - 60 + 24
                k += 1
        self.t1 = t1

    def draw(self, cv, t):
        o = ease((self.t1 - t) / 0.25)
        for lay, cx, cy, ts in self.pills:
            if ts <= t <= self.t1:
                i = ease_back((t - ts) / 0.35, 2.0)
                a = min(ease((t - ts) / 0.2), o)
                place(cv, lay, cx, cy, opacity=a, scale=0.6 + 0.4 * i, blur=(1 - a) * 8)



# ================================================================ моушн-графика v3
def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255)
    return m


def frosted(cv, box, r, opacity, tint=0.13):
    """Артындағыны бұлыңғырлап, ақ реңк береді — glass эффект."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, W), min(y1, H)
    w, h = x1 - x0, y1 - y0
    if w < 4 or h < 4 or opacity <= 0.01:
        return
    reg = cv.crop((x0, y0, x1, y1)).convert("RGB")
    small = reg.resize((max(1, w // 4), max(1, h // 4)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
    a = np.asarray(small.resize((w, h), Image.BICUBIC)).astype(np.float32)
    a = a * (1 - tint) + 255 * tint
    a = a * 0.92
    gl = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    m = rounded_mask(w, h, r).point(lambda v: int(v * opacity))
    gl.putalpha(m)
    cv.alpha_composite(gl, (x0, y0))
    d = ImageDraw.Draw(cv, "RGBA")
    d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=r, outline=(255, 255, 255, int(110 * opacity)), width=2)


class GlassCard:
    """Reference-тегі iOS glass-карточка: Dynamic Island + екі жақта glass иконкалар."""

    def __init__(self, t0, t1, box, icons=True):
        self.t0, self.t1, self.box, self.icons = t0, t1, box, icons

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        i = ease_back((t - self.t0) / 0.55, 1.2)
        o = ease((self.t1 - t) / 0.3)
        k = min(ease((t - self.t0) / 0.35), o)
        x0, y0, x1, y1 = self.box
        dy = (1 - i) * -140
        sc = 0.92 + 0.08 * i
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2 + dy
        hw, hh = (x1 - x0) / 2 * sc, (y1 - y0) / 2 * sc
        frosted(cv, (cx - hw, cy - hh, cx + hw, cy + hh), 56, k)
        d = ImageDraw.Draw(cv, "RGBA")
        # Dynamic Island
        d.rounded_rectangle((cx - 80, cy - hh + 22, cx + 80, cy - hh + 58), radius=18, fill=(255, 255, 255, int(235 * k)))
        if not self.icons:
            return
        # сол жақ: ↗ таблетка, оң жақ: ✓ шаршы — сәл кешігіп, ұшып келеді
        j = ease_back((t - self.t0 - 0.35) / 0.5, 1.6)
        kk = min(ease((t - self.t0 - 0.35) / 0.3), o)
        if kk <= 0.01:
            return
        bob = math.sin(t * 2.2) * 6
        lx, ly = cx - hw - 10 - (1 - j) * 120, cy + hh * 0.35 + bob
        frosted(cv, (lx - 60, ly - 32, lx + 60, ly + 32), 32, kk)
        d = ImageDraw.Draw(cv, "RGBA")
        wcol = (255, 255, 255, int(255 * kk))
        d.line([(lx - 14, ly + 14), (lx + 14, ly - 14)], fill=wcol, width=5)
        d.line([(lx - 2, ly - 14), (lx + 14, ly - 14), (lx + 14, ly + 2)], fill=wcol, width=5)
        rx, ry = cx + hw + 10 + (1 - j) * 120, cy - hh * 0.05 - bob
        frosted(cv, (rx - 46, ry - 46, rx + 46, ry + 46), 24, kk)
        d = ImageDraw.Draw(cv, "RGBA")
        d.ellipse((rx - 22, ry - 22, rx + 22, ry + 22), fill=wcol)
        d.line([(rx - 10, ry), (rx - 3, ry + 8), (rx + 11, ry - 8)], fill=(0, 0, 0, int(255 * kk)), width=5)


def icon_draw(d, kind, cx, cy, s, col):
    if kind == "pen":  # дизайн — қалам
        a = math.radians(-45)
        ux, uy, vx, vy = math.cos(a), math.sin(a), -math.sin(a), math.cos(a)
        L, w = s * 0.85, s * 0.22

        def P(u, v):
            return (cx + ux * u + vx * v, cy + uy * u + vy * v)
        d.polygon([P(-L, -w), P(L * 0.55, -w), P(L, 0), P(L * 0.55, w), P(-L, w)], outline=col, width=5)
        d.line([P(L * 0.55, -w), P(L * 0.55, w)], fill=col, width=4)
        d.line([P(-L * 0.6, -w), P(-L * 0.6, w)], fill=col, width=4)
    elif kind == "gear":  # өндіріс — тісті дөңгелек
        pts = []
        for n in range(32):
            ang = n * 2 * math.pi / 32
            r = s if (n // 2) % 2 == 0 else s * 0.75
            pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
        d.polygon(pts, outline=col, width=5)
        r = s * 0.3
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=5)
    elif kind == "house":  # монтаж — үй
        d.line([(cx - s, cy - s * 0.05), (cx, cy - s), (cx + s, cy - s * 0.05)], fill=col, width=5, joint="curve")
        d.rectangle((cx - s * 0.72, cy - s * 0.25, cx + s * 0.72, cy + s * 0.85), outline=col, width=5)
        d.rectangle((cx - s * 0.2, cy + s * 0.25, cx + s * 0.2, cy + s * 0.85), outline=col, width=4)
    elif kind == "star":
        pts = []
        for n in range(10):
            r = s if n % 2 == 0 else s * 0.45
            a = -math.pi / 2 + n * math.pi / 5
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        d.polygon(pts, outline=col, width=5)
    elif kind == "target":
        for r in (s, s * 0.6, s * 0.22):
            d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=5)
    elif kind == "spark":
        L, w = s, s * 0.22
        d.polygon([(cx, cy - L), (cx + w, cy - w), (cx + L, cy), (cx + w, cy + w), (cx, cy + L),
                   (cx - w, cy + w), (cx - L, cy), (cx - w, cy - w)], outline=col, width=5)


class IconStack:
    """1-2-3 glass тақташалар, кезекпен белсенді болады (reference-тегі сияқты)."""

    def __init__(self, items, t0, t1, actives, x=905, ys=(640, 835, 1030)):
        self.items, self.t0, self.t1, self.actives, self.x, self.ys = items, t0, t1, actives, x, ys
        self.f = font(F_BOLD, 28)
        self.fn = font(F_BLACK, 24)

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        o = ease((self.t1 - t) / 0.3)
        for n, ((label, kind), y) in enumerate(zip(self.items, self.ys)):
            i = ease_back((t - self.t0 - n * 0.12) / 0.45, 1.6)
            k = min(ease((t - self.t0 - n * 0.12) / 0.3), o)
            if k <= 0.01:
                continue
            a0, a1 = self.actives[n]
            act = ease((t - a0) / 0.25) * ease((a1 - t) / 0.25) if a0 <= t <= a1 else 0
            sc = 1 + 0.12 * act
            w, h = 150 * sc, 170 * sc
            cx = self.x + (1 - i) * 220
            box = (cx - w / 2, y - h / 2, cx + w / 2, y + h / 2)
            frosted(cv, box, 30, k * (1 - act * 0.6))
            d = ImageDraw.Draw(cv, "RGBA")
            if act > 0:
                glow = Image.new("RGBA", (int(w) + 80, int(h) + 80), (0, 0, 0, 0))
                ImageDraw.Draw(glow).rounded_rectangle((40, 40, 40 + w, 40 + h), radius=30,
                                                       fill=(255, 255, 255, int(150 * act * k)))
                cv.alpha_composite(glow.filter(ImageFilter.GaussianBlur(20)), (int(box[0] - 40), int(box[1] - 40)))
                d = ImageDraw.Draw(cv, "RGBA")
                d.rounded_rectangle(box, radius=30, fill=(255, 255, 255, int(245 * act * k)))
            fg = tuple(int(255 * (1 - act)) for _ in range(3)) + (int(255 * k),)
            icon_draw(d, kind, cx, y - 18 * sc, 34 * sc, fg)
            tw = d.textlength(label, font=self.f)
            d.text((cx - tw / 2, y + 34 * sc), label, font=self.f, fill=fg)
            # нөмір
            nx, ny = box[0] + 4, box[1] + 4
            d.ellipse((nx - 20, ny - 20, nx + 20, ny + 20), fill=(255, 255, 255, int(255 * k)))
            nt = str(n + 1)
            d.text((nx - d.textlength(nt, font=self.fn) / 2, ny - 15), nt, font=self.fn, fill=(0, 0, 0, int(255 * k)))


class Slider:
    """Минимализм → Күрделі: glass шкала, тұтқа жылжиды."""

    def __init__(self, t0, t_mid, t1, y=1250, labels=("Минимал", "Күрделі")):
        self.t0, self.tm, self.t1, self.y, self.labels = t0, t_mid, t1, y, labels
        self.f = font(F_BOLD, 34)

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        o = ease((self.t1 - t) / 0.3)
        k = min(ease((t - self.t0) / 0.35), o)
        x0, x1, y = 150, W - 150, self.y
        frosted(cv, (x0 - 40, y - 85, x1 + 40, y + 75), 40, k)
        d = ImageDraw.Draw(cv, "RGBA")
        p = 0.08 + 0.84 * (0.25 * ease((t - self.t0 - 0.2) / 0.6) + 0.75 * ease((t - self.tm - 0.1) / 0.9))
        d.rounded_rectangle((x0, y + 10, x1, y + 22), radius=6, fill=(255, 255, 255, int(70 * k)))
        kx = x0 + (x1 - x0) * p
        d.rounded_rectangle((x0, y + 10, kx, y + 22), radius=6, fill=(255, 255, 255, int(240 * k)))
        for n in range(11):
            tx = x0 + (x1 - x0) * n / 10
            d.line([(tx, y + 32), (tx, y + 40)], fill=(255, 255, 255, int(90 * k)), width=2)
        glow = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((30, 30, 90, 90), fill=(255, 255, 255, int(200 * k)))
        cv.alpha_composite(glow.filter(ImageFilter.GaussianBlur(12)), (int(kx - 60), int(y + 16 - 60)))
        d = ImageDraw.Draw(cv, "RGBA")
        d.ellipse((kx - 24, y - 8, kx + 24, y + 40), fill=(255, 255, 255, int(255 * k)))
        d.ellipse((kx - 8, y + 8, kx + 8, y + 24), fill=(0, 0, 0, int(255 * k)))
        for txt, x, right, on in ((self.labels[0], x0, False, p < 0.5), (self.labels[1], x1, True, p >= 0.5)):
            tw = d.textlength(txt, font=self.f)
            a = int(255 * k * (1 if on else 0.45))
            d.text((x - tw if right else x, y - 62), txt, font=self.f, fill=(255, 255, 255, a))


class PhotoCards:
    """Деталь кадрлары: ақ жиекті фото-карточкалар, серпіліп ұшып келеді."""

    def __init__(self, stills, t0, t1, y=880):
        self.cards = []
        conf = [(-275, -9, 0.0), (0, 4, 0.12), (275, -4, 0.24)]
        for im, (dx, rot, dl) in zip(stills, conf):
            w, h = 250, 320
            src = Image.fromarray(im)
            sw, sh = src.size
            cw = sw * 0.62
            ch = cw * h / w
            src = src.resize((w, h), Image.LANCZOS, box=(sw / 2 - cw / 2, sh * 0.42 - ch / 2, sw / 2 + cw / 2, sh * 0.42 + ch / 2))
            card = Image.new("RGBA", (w + 24 + 60, h + 24 + 60), (0, 0, 0, 0))
            sh_ = Image.new("RGBA", card.size, (0, 0, 0, 0))
            ImageDraw.Draw(sh_).rounded_rectangle((30, 36, 30 + w + 24, 36 + h + 24), radius=26, fill=(0, 0, 0, 140))
            card.alpha_composite(sh_.filter(ImageFilter.GaussianBlur(14)))
            ImageDraw.Draw(card).rounded_rectangle((30, 30, 30 + w + 24, 30 + h + 24), radius=26, fill=(255, 255, 255, 255))
            ph = src.convert("RGBA")
            ph.putalpha(rounded_mask(w, h, 16))
            card.alpha_composite(ph, (42, 42))
            self.cards.append((card, dx, rot, dl))
        self.t0, self.t1, self.y = t0, t1, y

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        o = ease((self.t1 - t) / 0.3)
        for card, dx, rot, dl in self.cards:
            p = (t - self.t0 - dl) / 0.6
            if p <= 0:
                continue
            i = ease_back(p, 2.2)
            k = min(ease(p / 0.5), o)
            fl = math.sin(t * 1.8 + dx) * 5
            im = card.rotate(rot + (1 - i) * 25, resample=Image.BICUBIC, expand=True)
            place(cv, im, W / 2 + dx + (1 - i) * 700, self.y + fl + (1 - i) * 120, opacity=k,
                  scale=0.7 + 0.3 * i, blur=(1 - k) * 8)


class NeonIris:
    """Қара фон + неон сыйлық иконкасы + айналатын доға, сосын шеңбер-ашылу (iris)."""

    def __init__(self, t0, hold=0.75, open_=0.5, cy=820):
        self.t0, self.hold, self.open, self.cy = t0, hold, open_, cy
        S = 420
        ic = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(ic)
        c = S / 2
        d.rounded_rectangle((c - 150, c - 150, c + 150, c + 150), radius=60, outline=(255, 255, 255, 255), width=7)
        d.rounded_rectangle((c - 80, c - 25, c + 80, c + 85), radius=8, outline=(255, 255, 255, 255), width=6)
        d.rounded_rectangle((c - 92, c - 60, c + 92, c - 25), radius=8, outline=(255, 255, 255, 255), width=6)
        d.line([(c, c - 60), (c, c + 85)], fill=(255, 255, 255, 255), width=6)
        d.ellipse((c - 52, c - 100, c - 2, c - 60), outline=(255, 255, 255, 255), width=6)
        d.ellipse((c + 2, c - 100, c + 52, c - 60), outline=(255, 255, 255, 255), width=6)
        glow = ic.filter(ImageFilter.GaussianBlur(14))
        out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        for _ in range(3):
            out.alpha_composite(glow)
        out.alpha_composite(ic)
        self.icon = out

    def draw(self, cv, t):
        lt = t - self.t0
        if not (-0.15 <= lt <= self.hold + self.open):
            return
        cy = self.cy
        fade_in = ease((lt + 0.15) / 0.15)
        if lt < self.hold:
            r = 0
        else:
            r = 1300 * ease((lt - self.hold) / self.open) ** 1.4
        blk = Image.new("RGBA", (W, H), (6, 6, 8, int(255 * fade_in)))
        if r > 0:
            m = Image.new("L", (W, H), 255)
            ImageDraw.Draw(m).ellipse((W / 2 - r, cy - r, W / 2 + r, cy + r), fill=0)
            m = m.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * fade_in))
            blk.putalpha(m)
        cv.alpha_composite(blk)
        ki = ease(lt / 0.35) if lt < self.hold else 1 - ease((lt - self.hold) / (self.open * 0.7))
        if ki > 0.01:
            sc = 0.8 + 0.2 * ease(lt / 0.4) + (0.6 * ease((lt - self.hold) / self.open) if lt > self.hold else 0)
            place(cv, self.icon, W / 2, cy, opacity=ki, scale=sc, blur=(1 - ki) * 10)
            # айналатын неон доға
            p = ease(lt / (self.hold * 0.9))
            arc = Image.new("RGBA", (700, 700), (0, 0, 0, 0))
            ImageDraw.Draw(arc).arc((60, 60, 640, 640), -90, -90 + 360 * p, fill=(255, 255, 255, 255), width=8)
            g = arc.filter(ImageFilter.GaussianBlur(12))
            arc2 = Image.new("RGBA", arc.size, (0, 0, 0, 0))
            arc2.alpha_composite(g)
            arc2.alpha_composite(g)
            arc2.alpha_composite(arc)
            place(cv, arc2, W / 2, cy, opacity=ki, scale=sc)


class Progress:
    """Жұқа ақ прогресс сызығы — көрерменді соңына дейін ұстайды."""

    def __init__(self, t1):
        self.t1 = t1

    def draw(self, cv, t):
        if t >= self.t1:
            return
        d = ImageDraw.Draw(cv, "RGBA")
        x = int(80 + (W - 160) * min(t / self.t1, 1))
        d.rounded_rectangle((80, 1560, W - 80, 1566), radius=3, fill=(255, 255, 255, 50))
        d.rounded_rectangle((80, 1560, max(x, 86), 1566), radius=3, fill=(255, 255, 255, 220))


class EndCard:
    """Соңы: логотип + «Парақшаға тіркел» + батырма, курсор басады."""

    def __init__(self, t0):
        self.t0 = t0
        self.logo = Logo(f"{GFX}/logo_white.png", 760, t0 + 0.1, 99, 700)
        self.title = Subtitle("Парақшаға тіркел", t0 + 0.6, 99, y=960, size=92, step=0.14, font_path=F_BLACK)
        self.sub = Subtitle("Алда бұдан да ерекше жұмыстар!", t0 + 1.0, 99, y=1060, size=46, step=0.07,
                            font_path=F_SEMI)
        f = font(F_BLACK, 50)
        self.btn = {}
        for state, (bg, fg) in {"off": ((255, 255, 255, 255), (0, 0, 0, 255)),
                                "on": ((0, 0, 0, 255), (255, 255, 255, 255))}.items():
            txt = "+  Тіркелу" if state == "off" else "✓  Тіркелдің"
            d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
            tw = d0.textlength(txt, font=f)
            pw, ph = int(tw + 130), 120
            lay = Image.new("RGBA", (pw + 80, ph + 80), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            glow = Image.new("RGBA", lay.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).rounded_rectangle((40, 40, 40 + pw, 40 + ph), radius=60, fill=(255, 255, 255, 90))
            lay.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
            d.rounded_rectangle((40, 40, 40 + pw, 40 + ph), radius=60, fill=bg,
                                outline=(255, 255, 255, 255), width=3)
            asc, desc = f.getmetrics()
            d.text((40 + (pw - tw) / 2, 40 + (ph - asc - desc) / 2 + 2), txt, font=f, fill=fg)
            self.btn[state] = lay
        # курсор
        c = Image.new("RGBA", (90, 110), (0, 0, 0, 0))
        dc = ImageDraw.Draw(c)
        pts = [(10, 6), (10, 86), (30, 68), (44, 100), (58, 94), (44, 62), (72, 62)]
        dc.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
        dc.line(pts + [pts[0]], fill=(0, 0, 0, 255), width=4)
        self.cursor = c

    def draw(self, cv, t):
        if t < self.t0:
            return
        lt = t - self.t0
        self.logo.draw(cv, t)
        self.title.draw(cv, t)
        self.sub.draw(cv, t)
        bt = lt - 1.3
        if bt > 0:
            click = CLICK
            state = "on" if lt > click else "off"
            i = ease_back(bt / 0.4)
            sc = 0.8 + 0.2 * i
            if click < lt < click + 0.3:  # басу сәтіндегі «серпіліс»
                p = (lt - click) / 0.3
                sc *= 1 - 0.08 * np.sin(p * np.pi)
            place(cv, self.btn[state], W / 2, 1230, opacity=ease(bt / 0.25), scale=sc, blur=max(0, 1 - bt / 0.25) * 10)
            # курсор оңнан-төменнен келеді
            ct = ease((lt - 1.6) / 0.5)
            if lt > 1.6:
                cx = W / 2 + 120 + (1 - ct) * 260
                cy = 1250 + (1 - ct) * 300
                csc = 0.85 if click < lt < click + 0.15 else 1.0
                place(cv, self.cursor, cx + 45, cy + 55, opacity=ct, scale=csc)


# ---------------------------------------------------------------- timeline
def build():
    clips = []
    starts = []
    t = 0.0
    for s in SHOTS:
        n = int(round(s[2] * FPS))
        starts.append(t)
        clips.append((s, n))
        t += n / FPS - XF / FPS
    end_start = t
    end_fr = load_frames(*END_SRC)
    total = end_start + END_DUR
    return clips, starts, end_fr, end_start, total


def main():
    clips, starts, end_fr, end_start, total = build()
    s = starts
    stills = [load_frames(n_, t_, 0.05)[0] for n_, t_ in
              (("IMG_4850.mov", 1.0), ("IMG_4838.mov", 1.5), ("IMG_4853.mov", 4.2))]
    ov = [
        NeonIris(s[7]),
        Snow(),
        Logo(f"{GFX}/logo_white.png", 300, 0.0, end_start - 0.1, 175, opacity=0.85),
        # 1 — HOOK: glass-карточка
        GlassCard(0.0, s[1] + 0.1, (165, 245, 915, 640)),
        Pill("Del Papa × Nutella", 0.15, s[1] + 0.1, 340, size=50),
        Keyword("ЕРЕКШЕ", 0.35, s[1] + 0.15, size=180, y=500),
        Subtitle("жаңа жылдық коллаборация", 0.7, s[1] + 0.15),
        # 2–3 — 1-2-3 иконка-стек
        IconStack([("Дизайн", "pen"), ("Өндіріс", "gear"), ("Монтаж", "house")],
                  s[1] + 0.2, s[3] + 0.05,
                  [(s[1] + 0.5, s[2] + 0.1), (s[2] + 0.1, s[2] + 1.1), (s[2] + 1.1, s[3] + 0.05)]),
        Keyword("ҚОЛДАН", s[1] + 0.1, s[2] + 0.1, sparkle=False),
        Subtitle("Әр бөлшегі — қолдан жасалған", s[1] + 0.2, s[2] + 0.1),
        Keyword("ҰҚЫПТЫ", s[2] + 0.1, s[3] + 0.1),
        Subtitle("Әр элементі — ұқыптылықпен", s[2] + 0.2, s[3] + 0.1),
        # 4–5 — слайдер
        Slider(s[3] + 0.1, s[4], s[5] + 0.1),
        Keyword("МИНИМАЛИЗМНЕН", s[3] + 0.1, s[4] + 0.1, sparkle=False),
        Keyword("КҮРДЕЛІГЕ ДЕЙІН", s[4] + 0.1, s[5] + 0.1),
        # 6–7 — фото-карточкалар
        PhotoCards(stills, s[5] + 0.15, s[7] + 0.05),
        Subtitle("Бәрін сіздің қалауыңызша жасаймыз", s[5] + 0.1, s[6] + 0.1),
        Keyword("СІЗДІҢ ИДЕЯҢЫЗ", s[6] + 0.1, s[7] + 0.1),
        Subtitle("басты орында!", s[6] + 0.25, s[7] + 0.1),
        # 8 — неон-интро → тапсырыс түрлері
        Keyword("ТАПСЫРЫС", s[7] + 0.85, s[8] + 0.1),
        Subtitle("қабылдаймыз", s[7] + 1.0, s[8] + 0.1, y=1090),
        Chips(["Жаңа жыл", "Мерекелік кеш", "Фотозона", "Сыйлықтар"],
              s[7] + 1.3, s[8] + 0.1, 1220),
        # 9 — жекеге жаз: glass-карточка
        GlassCard(s[8] - 0.05, end_start + 0.1, (165, 245, 915, 640)),
        Pill("Директ", s[8] + 0.1, end_start + 0.1, 340, size=50, icon=True),
        Keyword("ЖЕКЕГЕ ЖАЗ", s[8] + 0.2, end_start + 0.1, y=500),
        Subtitle("Бағасы мен тапсырыс — директте", s[8] + 0.3, end_start + 0.1),
        Progress(end_start),
        EndCard(end_start),
    ]

    # дыбыс: әр кадрдың өз амбиенті, жұмсақ crossfade (Instagram-да трендтік музыка қосуға болады)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT + ".video.mp4"]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    n_total = int(round(total * FPS))
    end_bg_cache = {}
    cache = {}
    for fi in range(n_total):
        t = fi / FPS
        # фон кадры
        frame = None
        if t < end_start + XF / FPS:
            layers = []
            for ci, ((shot, nfr), st) in enumerate(zip(clips, starts)):
                lf = fi - int(round(st * FPS))
                if lf >= nfr and ci in cache:
                    del cache[ci]
                if 0 <= lf < nfr:
                    if ci not in cache:
                        cache[ci] = load_frames(shot[0], shot[1], shot[2] + 0.2)
                    fr = cache[ci]
                    lf = min(lf, len(fr) - 1)
                    p = lf / max(nfr - 1, 1)
                    pe = p * p * (3 - 2 * p)
                    z = shot[3] + (shot[4] - shot[3]) * pe
                    cx = shot[5][0] + (shot[6][0] - shot[5][0]) * pe
                    cy = shot[5][1] + (shot[6][1] - shot[5][1]) * pe
                    if st > 0:  # кіру сәтіндегі жеңіл zoom-punch
                        z *= 1 + 0.07 * (1 - ease(lf / FPS / 0.45))
                    a = min(1.0, (lf + 1) / XF) if st > 0 else 1.0
                    layers.append((kenburns(fr[lf], z, cx, cy), a))
            if layers:
                frame = np.asarray(layers[0][0]).astype(np.float32)
                for im, a in layers[1:]:
                    frame = frame * (1 - a) + np.asarray(im).astype(np.float32) * a
                frame = grade_fast(Image.fromarray(frame.astype(np.uint8)))
        if t >= end_start:
            lf = min(fi - int(round(end_start * FPS)), len(end_fr) - 1)
            lt = t - end_start
            k = ease(lt / 0.6)
            if lf not in end_bg_cache:
                small = Image.fromarray(end_fr[max(lf, 0)]).resize((W // 4, H // 4), Image.BILINEAR)
                end_bg_cache[lf] = small
            small = end_bg_cache[lf].filter(ImageFilter.GaussianBlur(2 + 8 * k))
            bg = np.asarray(small.resize((W, H), Image.BICUBIC)).astype(np.float32)
            bg = bg.mean(2, keepdims=True) * k + bg * (1 - k)  # ақ-қараға өту
            bg = bg * (1 - 0.72 * k)
            bg = np.clip(bg, 0, 255).astype(np.uint8)
            if frame is not None and lt < XF / FPS * 2:
                a = lt / (XF / FPS * 2)
                bg = (frame * (1 - a) + bg * a).astype(np.uint8)
            frame = bg
        cv = Image.fromarray(frame).convert("RGBA")
        for o in ov:
            o.draw(cv, t)
        enc.stdin.write(np.asarray(cv.convert("RGB")).tobytes())
        if fi % 60 == 0:
            print(f"{fi}/{n_total}", flush=True)
    enc.stdin.close()
    enc.wait()

    # ---- дыбыс: музыка + SFX + түсірілімнің амбиенті (ақырын)
    wav = OUT + ".music.wav"
    make_music(total, cuts=list(starts[1:]) + [end_start], drop_at=end_start,
               click_at=end_start + CLICK,
               sparkles=[0.6, s[1] + 0.5, s[2] + 0.1, s[2] + 1.1, s[5] + 0.25, s[5] + 0.4,
                         s[5] + 0.55, s[7] + 0.1, s[7] + 1.3, s[8] + 0.4], out_wav=wav)
    parts, filt = [], []
    for (shot, nfr), st in zip(clips, starts):
        parts += ["-ss", str(shot[1]), "-t", str(nfr / FPS), "-i", f"{SRC}/{shot[0]}"]
    n = len(clips)
    for k in range(n):
        filt.append(f"[{k + 2}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.18[a{k}]")
    chain = "[a0]"
    for k in range(1, n):
        filt.append(f"{chain}[a{k}]acrossfade=d={XS}:c1=tri:c2=tri[x{k}]")
        chain = f"[x{k}]"
    filt.append(f"{chain}apad,atrim=0:{total},afade=t=out:st={end_start - 0.4}:d=1.0[amb]")
    filt.append("[1:a][amb]amix=inputs=2:normalize=0[aout]")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", OUT + ".video.mp4", "-i", wav] + parts + [
        "-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(total), "-movflags", "+faststart", OUT]
    subprocess.run(cmd, check=True)
    print("done", total)


if __name__ == "__main__":
    main()

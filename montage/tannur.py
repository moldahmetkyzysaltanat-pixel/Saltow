"""TANNUR Cosmetics — офис/бокстар рилсі (1080×1920), озвучка + сөзбе-сөз субтитр + логотип моушн.

Стиль: docs/style/MOTION_STYLE.md (Inter Display, Royal Violet), логотип — Cinzel (сериф) + күн сәулелері.
Қолдануы: python3 tannur.py <media_dir> <out.mp4>     ONLY=1.0,6.0 — тест кадрлар
media_dir: v1.mov, v2.mov, photo.jpg, vo.m4a
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK, F_BOLD, F_SEMI, F_LIGHT = (FD + "InterDisplay-Black.otf", FD + "InterDisplay-Bold.otf",
                                    FD + "InterDisplay-SemiBold.otf", FD + "InterDisplay-Light.otf")
F_SERIF = os.path.join(HERE, "gfx", "Cinzel.ttf")
ACC, ACC_L, GLOW = (124, 58, 237), (167, 139, 250), (139, 92, 246)
TOTAL = 23.6

# ------------------------------------------------------------------ озвучка мәтіні (сөз уақыты — Whisper)
SUBS = [
    (0.10, 4.52, "Офиске келдім, қараңыздаршы, қандай күшті, әдемі бокстар жасап жатыр."),
    (5.32, 7.80, "Бокстың бәрі сатылымға кетіп жатыр."),
    (8.62, 16.00, "Егер сыйлыққа осылай алам десеңіздер, сіздерге осылай брендовый лентамен жасап бере аламыз."),
    (17.78, 20.84, "Бірақ коробочкаға оплата отдельно болады."),
]
SHOTS = [  # (басы, көзі, src уақыты, жылдамдық, z0, z1, (cx,cy)0, (cx,cy)1)
    (0.00, "v2", 1.40, 1.0, 1.00, 1.06, (0.5, 0.5), (0.5, 0.48)),
    (4.60, "photo", 0.0, 1.0, 1.02, 1.16, (0.45, 0.55), (0.40, 0.58)),
    (8.60, "v1", 1.40, 1.0, 1.00, 1.05, (0.5, 0.5), (0.5, 0.52)),
    (20.95, "end", 0.0, 1.0, 1.0, 1.0, (0.5, 0.5), (0.5, 0.5)),
]
KEYWORDS = [  # (мәтін, басы, соңы)
    ("БОКСТАР", 3.35, 5.0),
    ("САТЫЛЫМДА", 5.9, 8.2),
    ("СЫЙЛЫҚҚА", 8.75, 11.4),
]
PILLS = [  # (белгі, мәтін, басы, соңы)
    ("ribbon", "Брендтік лентамен", 12.6, 16.6),
    ("box", "Коробочка — бөлек төленеді", 18.0, 21.0),
]


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.6):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def with_alpha(im, k):
    if k >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    return im


def put(cv, im, x, y, alpha=1.0, blur=0.0, scale=1.0):
    if alpha <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        w, h = im.size
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        im = im.resize((nw, nh), Image.BICUBIC)
        x, y = x + (w - nw) / 2, y + (h - nh) / 2
    if blur > 0.4:
        p = int(blur * 3)
        big = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0))
        big.paste(im, (p, p))
        im, x, y = big.filter(ImageFilter.GaussianBlur(blur)), x - p, y - p
    cv.alpha_composite(with_alpha(im, alpha), (int(round(x)), int(round(y))))


def rounded(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m


def glass(cv, box, r, k, tint=0.14, active=0.0):
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    w, h = x1 - x0, y1 - y0
    if k <= 0.01 or w < 4 or h < 4:
        return
    a = np.asarray(cv.crop((x0, y0, x1, y1)).convert("RGB").filter(ImageFilter.GaussianBlur(24))).astype(np.float32)
    a = a * 0.72 + 255 * tint
    if active > 0:
        a = a * (1 - 0.8 * active) + np.array(ACC, np.float32) * 0.8 * active
    pane = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    pane.putalpha(rounded(w, h, r).point(lambda v: int(v * k)))
    cv.alpha_composite(pane, (x0, y0))
    bd = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(bd).rounded_rectangle((1, 1, w - 2, h - 2), r, outline=(255, 255, 255, int(110 * k)), width=2)
    cv.alpha_composite(bd, (x0, y0))


def text_sprite(txt, f, fill=(255, 255, 255), pad=24, shadow=0.0, tracking=0.0):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    asc, desc = f.getmetrics()
    xs, x = [], 0
    for ch in txt:
        xs.append(x)
        x += d0.textlength(ch, font=f) + tracking * f.size
    w = int(x - tracking * f.size) + 2 * pad + 4
    m = Image.new("L", (w, asc + desc + 2 * pad), 0)
    dm = ImageDraw.Draw(m)
    if tracking:
        for ch, cx in zip(txt, xs):
            dm.text((pad + cx, pad), ch, font=f, fill=255)
    else:
        dm.text((pad, pad), txt, font=f, fill=255)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", m.size, (0, 0, 0, 255))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * shadow)))
        im.alpha_composite(sh)
        sh2 = Image.new("RGBA", m.size, (0, 0, 0, 255))
        sh2.putalpha(m.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: int(v * shadow * 0.7)))
        im.alpha_composite(sh2)
    fg = Image.new("RGBA", m.size, fill + (255,))
    fg.putalpha(m)
    im.alpha_composite(fg)
    return im


def grad_sprite(txt, f, pad=60, tracking=-0.03):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    sz, xs, x = f.size, [], 0
    for ch in txt:
        xs.append(x)
        x += d0.textlength(ch, font=f) + tracking * sz
    asc, desc = f.getmetrics()
    w, h = int(x - tracking * sz) + 2 * pad, asc + desc + 2 * pad
    m = Image.new("L", (w, h), 0)
    dm = ImageDraw.Draw(m)
    for ch, cx in zip(txt, xs):
        dm.text((pad + cx, pad), ch, font=f, fill=255)
    gy = np.linspace(0, 1, h)[:, None]
    g = np.clip((gy - pad / h - 0.08) / (1 - 2 * pad / h), 0, 1)[..., None]
    col = (np.array(ACC_L, np.float32) * (1 - g) + np.array(ACC, np.float32) * g) * np.ones((1, w, 1))
    fg = Image.fromarray(col.astype(np.uint8)).convert("RGBA")
    fg.putalpha(m)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (10, 4, 24, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.55)))
    im.alpha_composite(sh)
    gl = Image.new("RGBA", (w, h), GLOW + (255,))
    gl.putalpha(m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.5)))
    im.alpha_composite(gl)
    im.alpha_composite(fg)
    return im, pad


# ------------------------------------------------------------------ логотип (сәулелер + TANNUR + COSMETICS)
class Logo:
    """Векторлы логотип: бөліктері бөлек сызылады — анимация үшін (сәулелер, әріптер, жол)."""

    def __init__(self, width, color=(255, 255, 255)):
        self.color = color
        self.w = width
        f = ImageFont.truetype(F_SERIF, int(width * 0.24))
        f.set_variation_by_axes([800])
        self.f = f
        self.fs = ImageFont.truetype(F_LIGHT, int(width * 0.062))
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        self.letters, x = [], 0
        trk = 0.06 * f.size
        for ch in "TANNUR":
            self.letters.append((ch, x))
            x += d0.textlength(ch, font=f) + trk
        self.tw = x - trk
        self.sub = text_sprite("COSMETICS", self.fs, fill=color, pad=10, tracking=0.42)

    def render(self, t):
        """t: 0..1 анимация прогресі → RGBA спрайт (ені self.w*1.15)."""
        S = 2
        cw, ch = int(self.w * 1.2), int(self.w * 0.78)
        lay = Image.new("RGBA", (cw * S, ch * S), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        col = self.color
        cx = cw / 2
        base_y = ch * 0.40                          # әріптердің жоғарғы сызығы
        oy = base_y - self.w * 0.03                 # сәулелер орталығы
        # сәулелер — ортадан жоғары желпуіш (сызылып шығады)
        n = 9
        for i in range(n):
            a = math.radians(-64 + 128 * i / (n - 1))
            q = ease((t - 0.05 - abs(i - n // 2) * 0.035) / 0.35)
            if q <= 0:
                continue
            r0 = self.w * (0.10 if i != n // 2 else 0.0)
            r1 = r0 + self.w * (0.20 if i != n // 2 else 0.33) * q
            wth = self.w * 0.018
            ux, uy = math.sin(a), -math.cos(a)
            px, py = -uy, ux
            p0 = (cx + ux * r0, oy + uy * r0)
            p1 = (cx + ux * r1, oy + uy * r1)
            pts = [(p0[0], p0[1]), (p1[0] + px * wth, p1[1] + py * wth), (p1[0] - px * wth, p1[1] - py * wth)]
            d.polygon([(x * S, y * S) for x, y in pts], fill=col + (255,))
        # ортадағы тік сызық — төмен түседі
        q = ease((t - 0.1) / 0.45)
        if q > 0:
            d.line([(cx * S, oy * S), (cx * S, (oy + self.w * 0.40 * q) * S)], fill=col + (255,), width=int(2.2 * S))
        lay = lay.resize((cw, ch), Image.LANCZOS)
        # әріптер — кезекпен blur-in
        x0 = cx - self.tw / 2
        for i, (c, lx) in enumerate(self.letters):
            k = ease((t - 0.25 - i * 0.05) / 0.3)
            if k <= 0:
                continue
            sp = text_sprite(c, self.f, fill=col, pad=16)
            put(lay, sp, x0 + lx - 16, base_y - 16 + (1 - k) * 14, k, (1 - k) * 8)
        k = ease((t - 0.6) / 0.35)
        if k > 0:
            put(lay, self.sub, cx - self.sub.width / 2, base_y + self.f.size * 1.08, k, (1 - k) * 6)
        return lay


# ------------------------------------------------------------------ субтитр (сөзбе-сөз)
class Subs:
    SIZE, LH, MAXW, Y = 58, 74, W * 0.82, 1290

    def __init__(self, words):
        self.f = ImageFont.truetype(F_BOLD, self.SIZE)
        flat = [(w, a) for seg in words for w, a, _ in seg["words"]]
        self.items = []
        for i, (a, b, txt) in enumerate(SUBS):
            b2 = min(b + 0.45, SUBS[i + 1][0] - 0.1) if i + 1 < len(SUBS) else b + 0.6
            ws = txt.split()
            wt = [x for x in flat if a - 0.08 <= x[1] <= b]
            if len(wt) == len(ws):
                times = [x[1] for x in wt]
            else:
                L = [len(w) + 1 for w in ws]
                c, times = 0, []
                for l in L:
                    times.append(a + (b - a) * 0.95 * c / sum(L))
                    c += l
            # ұзын сөйлем — 2 жолдан бөліктерге
            self.items.extend(self.chunk(ws, times, b2))
        self.cache = {}

    def chunk(self, ws, times, end):
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        sp = d0.textlength(" ", font=self.f)
        out, cur, lines, cw = [], [], 1, 0
        for w, tm in zip(ws, times):
            ww = d0.textlength(w, font=self.f)
            if cur and cw + sp + ww > self.MAXW:
                if lines == 2:
                    out.append(cur)
                    cur, lines, cw = [], 1, 0
                else:
                    lines, cw = 2, 0
            cur.append((w, tm))
            cw += (sp if cw else 0) + ww
        out.append(cur)
        res = []
        for i, c in enumerate(out):
            e = out[i + 1][0][1] - 0.05 if i + 1 < len(out) else end
            res.append((c[0][1], e, c))
        return res

    def layout(self, i):
        if i in self.cache:
            return self.cache[i]
        _, _, words = self.items[i]
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        sp = d0.textlength(" ", font=self.f)
        lines, cur, cw = [], [], 0
        for w, tm in words:
            ww = d0.textlength(w, font=self.f)
            if cur and cw + sp + ww > self.MAXW:
                lines.append((cur, cw))
                cur, cw = [], 0
            cur.append((w, tm, ww))
            cw += (sp if cw else 0) + ww
        lines.append((cur, cw))
        spr = []
        for li, (ln, lw) in enumerate(lines):
            x = (W - lw) / 2
            for w, tm, ww in ln:
                spr.append((tm, text_sprite(w, self.f, shadow=0.8, pad=24), x - 24, li * self.LH - 24))
                x += ww + sp
        self.cache[i] = spr
        return spr

    def draw(self, cv, t):
        for i, (a, b, _) in enumerate(self.items):
            if not (a - 0.05 <= t <= b):
                continue
            out = ease((b - t) / 0.18)
            for tw, im, x, y in self.layout(i):
                k = ease((t - tw + 0.04) / 0.18)
                if k > 0:
                    put(cv, im, x, self.Y + y + (1 - k) * 8, k * out, (1 - k) * 7 + (1 - out) * 7)


class Keywords:
    def __init__(self):
        f = ImageFont.truetype(F_BLACK, 150)
        self.items = []
        for txt, a, b in KEYWORDS:
            im, pad = grad_sprite(txt, f)
            if im.width > W * 0.94:
                im = im.resize((int(W * 0.94), int(im.height * W * 0.94 / im.width)), Image.LANCZOS)
            self.items.append((im, a, b))

    def draw(self, cv, t):
        for im, a, b in self.items:
            if a <= t <= b:
                k = ease((t - a) / 0.35)
                out = ease((b - t) / 0.3)
                put(cv, im, (W - im.width) / 2, 330 - im.height / 2, k * out, (1 - k) * 16 + (1 - out) * 12,
                    1.06 - 0.06 * k)


def pill_icon(d, kind, cx, cy, s, col):
    if kind == "ribbon":   # бантик
        d.polygon([(cx, cy), (cx - s, cy - s * 0.6), (cx - s, cy + s * 0.6)], outline=col, width=4)
        d.polygon([(cx, cy), (cx + s, cy - s * 0.6), (cx + s, cy + s * 0.6)], outline=col, width=4)
        d.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=col)
        d.line([(cx - 3, cy + 4), (cx - s * 0.5, cy + s * 1.1)], fill=col, width=4)
        d.line([(cx + 3, cy + 4), (cx + s * 0.5, cy + s * 1.1)], fill=col, width=4)
    else:                  # қорап
        d.rectangle((cx - s, cy - s * 0.35, cx + s, cy + s * 0.85), outline=col, width=4)
        d.rectangle((cx - s * 1.1, cy - s * 0.75, cx + s * 1.1, cy - s * 0.35), outline=col, width=4)
        d.line([(cx, cy - s * 0.75), (cx, cy + s * 0.85)], fill=col, width=4)


class Pills:
    def __init__(self):
        self.f = ImageFont.truetype(F_SEMI, 46)
        self.items = [(k, text_sprite(txt, self.f, pad=0), a, b) for k, txt, a, b in PILLS]

    def draw(self, cv, t):
        for kind, im, a, b in self.items:
            if not (a <= t <= b):
                continue
            k = ease_back((t - a) / 0.5)
            out = ease((b - t) / 0.3)
            kk = min(ease((t - a) / 0.3), 1) * out
            ph = 112
            pw = im.width + ph + 70
            x = (W - pw) / 2
            y = 1060 + (1 - min(k, 1)) * 30
            act = ease((t - a - 0.3) / 0.3)
            g = Image.new("RGBA", (pw + 140, ph + 140), (0, 0, 0, 0))
            ImageDraw.Draw(g).rounded_rectangle((70, 70, 70 + pw, 70 + ph), ph // 2, fill=GLOW + (int(120 * act * kk),))
            cv.alpha_composite(g.filter(ImageFilter.GaussianBlur(24)), (int(x - 70), int(y - 70)))
            glass(cv, (x, y, x + pw, y + ph), ph // 2, kk, active=0.85 * act)
            d = ImageDraw.Draw(cv, "RGBA")
            cx, cy = x + ph / 2 + 6, y + ph / 2
            d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=(255, 255, 255, int(255 * kk)))
            pill_icon(d, kind, cx, cy - 2, 20, ACC + (int(255 * kk),))
            put(cv, im, x + ph + 30, y + (ph - im.height) / 2 - 6, kk)


# ------------------------------------------------------------------ кадрлар
def load_video(name, start, dur, speed):
    vf = [f"fps={FPS}", f"scale={W}:{H}:flags=lanczos", "unsharp=5:5:0.7"]
    if speed < 0.99:
        vf = [f"setpts=PTS/{speed}"] + vf
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur * speed + 0.2), "-i",
                          f"{SRC}/{name}.mov", "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return [np.frombuffer(raw, np.uint8, W * H * 3, i * W * H * 3).reshape(H, W, 3) for i in range(n)]


def kenburns(fr, z, cx, cy):
    im = Image.fromarray(fr) if isinstance(fr, np.ndarray) else fr
    sw, sh = im.size
    s = max(W / sw, H / sh)
    cw, ch = W / (s * z), H / (s * z)
    x0 = min(max(cx * sw - cw / 2, 0), sw - cw)
    y0 = min(max(cy * sh - ch / 2, 0), sh - ch)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


_VIG = None


def finish(im):
    """Жеңіл грейд: жылы-қызғылт, контраст, виньетка, төменгі градиент (субтитр үшін)."""
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1 - 0.25 * np.clip(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2, 0, 1)
        b = 1 - 0.40 * np.clip((yy - H * 0.55) / (H * 0.45), 0, 1) ** 1.3
        t = 1 - 0.30 * np.clip((H * 0.24 - yy) / (H * 0.24), 0, 1) ** 1.5
        _VIG = (v * b * t)[..., None]
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255
    a = 0.5 + (a - 0.5) * 1.05
    a = a * np.array([1.02, 0.99, 0.99], np.float32)
    return Image.fromarray((np.clip(a * _VIG, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


def main():
    import json
    words = json.load(open(f"{SRC}/words.json"))
    starts = [s[0] for s in SHOTS] + [TOTAL]
    photo = Image.open(f"{SRC}/photo.jpg").convert("RGB")
    cache = {}
    subs, kws, pills = Subs(words), Keywords(), Pills()
    logo_big = Logo(760)
    logo_small = Logo(250)
    small_spr = logo_small.render(1.0)

    def base(ci, t):
        name, st, sp = SHOTS[ci][1], SHOTS[ci][2], SHOTS[ci][3]
        a, b = starts[ci], starts[ci + 1]
        p = ease_io((t - a) / (b - a))
        sh = SHOTS[ci]
        z = sh[4] + (sh[5] - sh[4]) * p
        cx = sh[6][0] + (sh[7][0] - sh[6][0]) * p
        cy = sh[6][1] + (sh[7][1] - sh[6][1]) * p
        if name == "photo":
            return kenburns(photo, z, cx, cy)
        if name == "end":
            return None
        if ci not in cache:
            cache[ci] = load_video(name, st, b - a + 0.4, sp)
        fr = cache[ci]
        return kenburns(fr[min(int((t - a) * FPS), len(fr) - 1)], z, cx, cy)

    end_bg = {}

    def frame(fi):
        t = fi / FPS
        ci = max(i for i in range(len(SHOTS)) if starts[i] <= t)
        if SHOTS[ci][1] == "end":
            # соңғы карточка: алдыңғы кадр бұлыңғыр + кремді реңк + үлкен логотип
            if "bg" not in end_bg:
                last = base(ci - 1, starts[ci] - 0.01)
                bl = np.asarray(last.convert("RGB").filter(ImageFilter.GaussianBlur(30))).astype(np.float32)
                cream = np.array([238, 222, 212], np.float32)
                end_bg["bg"] = bl * 0.35 + cream * 0.65
                end_bg["last"] = last
            q = ease((t - starts[ci]) / 0.5)
            a = np.asarray(end_bg["last"].convert("RGB")).astype(np.float32) * (1 - q) + end_bg["bg"] * q
            cv = Image.fromarray(a.astype(np.uint8)).convert("RGBA")
            lt = (t - starts[ci] - 0.25) / 1.6
            spr = Logo(760, color=(20, 16, 16)).render(min(lt, 1.0)) if lt < 1.0 else end_bg.setdefault(
                "logo", Logo(760, color=(20, 16, 16)).render(1.0))
            put(cv, spr, (W - spr.width) / 2, H * 0.42 - spr.height / 2, ease(lt * 3))
            # күлгін жұқа сызық + қолтаңба
            k = ease((t - starts[ci] - 1.4) / 0.5)
            if k > 0:
                d = ImageDraw.Draw(cv, "RGBA")
                lw = 240 * k
                d.line([(W / 2 - lw / 2, H * 0.42 + 230), (W / 2 + lw / 2, H * 0.42 + 230)], fill=ACC + (255,),
                       width=4)
            out = ease((TOTAL - t) / 0.4)
            return np.asarray(cv.convert("RGB")).astype(np.float32) * out
        img = base(ci, t)
        if ci > 0 and t - starts[ci] < 0.25:     # қысқа blur-ауысу (MOTION_STYLE: хард-кат жоқ)
            q = ease_io((t - starts[ci]) / 0.25)
            prev = base(ci - 1, t)
            img = Image.blend(prev.filter(ImageFilter.GaussianBlur(12 * q)), img.filter(
                ImageFilter.GaussianBlur(12 * (1 - q))), q)
        cv = finish(img)
        # интро: үлкен логотип ортада сызылып шығады, кейін кішірейіп жоғарыға
        if t < 3.0:
            lt = t / 1.7
            spr = logo_big.render(min(lt, 1.0))
            mv = ease_io((t - 1.9) / 0.8)
            if mv > 0:
                sc = 1 - (1 - 250 / 760) * mv
                x = (W - spr.width) / 2
                y = (H * 0.40 - spr.height / 2) * (1 - mv) + (60 - spr.height * 0.18) * mv
                dim = 1 - mv
            else:
                sc, x, y, dim = 1.0, (W - spr.width) / 2, H * 0.40 - spr.height / 2, 1.0
            if dim > 0.01:   # фонды сәл күңгірттеу
                a = np.asarray(cv.convert("RGB")).astype(np.float32) * (1 - 0.35 * dim * ease(t / 0.4))
                cv = Image.fromarray(a.astype(np.uint8)).convert("RGBA")
            put(cv, spr, x, y, 1.0, 0, sc)
        else:     # тұрақты кіші логотип жоғарыда
            put(cv, small_spr, (W - small_spr.width) / 2, 60 - small_spr.height * 0.18 - 0, 0.92)
        kws.draw(cv, t)
        pills.draw(cv, t)
        subs.draw(cv, t)
        a = np.asarray(cv.convert("RGB")).astype(np.float32)
        return a * ease(t / 0.3)

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            cache.clear()
            Image.fromarray(frame(int(float(s) * FPS)).astype(np.uint8)).save(OUT.replace(".mp4", f"_{s}.png"))
        return
    n = int(TOTAL * FPS)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", f"{SRC}/vo.m4a",
                            "-af", "highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150,"
                                   "loudnorm=I=-15:TP=-1.5:LRA=9",
                            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", str(TOTAL),
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for fi in range(n):
        enc.stdin.write(frame(fi).astype(np.uint8).tobytes())
        for k in list(cache):
            if k < max(i for i in range(len(SHOTS)) if starts[i] <= fi / FPS) - 1:
                del cache[k]
    enc.stdin.close()
    enc.wait()
    print("done")


if __name__ == "__main__":
    main()

"""«Алаш аманаты» — дайын монтаж үстіне моушн-графика (кадр реті өзгермейді).

Тапсырыс:
  • кадрлардың орны өзгермейді, озвучка толық (2:39), фондық музыка жоқ;
  • төменде сөзбе-сөз субтитр;
  • қала аталғанда ғана — шыны карточкадағы Қазақстан картасы, пин, бағыт;
  • жыл аталғанда — үлкен күлгін сандар (MOTION_STYLE: Inter Display Black, #A78BFA→#7C3AED, glow);
  • қажет жерде: есімдер (lower third), «Парта/тақта/кітап жоқ» және «заманауи сынып» иконка-стектері.

Қолдануы:
  python3 alash_gfx.py <src.mp4> <out.mp4> [jobs]      — толық рендер (бөліктерге бөліп, қатар)
  ONLY=14.2,38.5 python3 alash_gfx.py <src.mp4> <out_prefix>   — тест кадрлар (PNG)
"""
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
W, H, FPS = 1920, 1080, 30
TOTAL = 159.45
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK = FD + "InterDisplay-Black.otf"
F_BOLD = FD + "InterDisplay-Bold.otf"
F_SEMI = FD + "InterDisplay-SemiBold.otf"
F_MED = FD + "InterDisplay-Medium.otf"
ACC, ACC_L, ACC_D, GLOW = (124, 58, 237), (167, 139, 250), (76, 29, 149), (139, 92, 246)
WHITE = (255, 255, 255)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.5):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


def env(t, a, b, fin=0.3, fout=0.28):
    """0→1→0 конверт: кіру/шығу (blur үшін де қолданылады)."""
    if t < a or t > b:
        return 0.0
    return min(ease((t - a) / fin), ease((b - t) / fout))


_FC = {}


def font(p, s):
    if (p, s) not in _FC:
        _FC[(p, s)] = ImageFont.truetype(p, s)
    return _FC[(p, s)]


def with_alpha(im, k):
    if k >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    return im


def put(cv, im, x, y, alpha=1.0, blur=0.0, scale=1.0):
    """Спрайтты (сол-жоғарғы бұрышы x,y) blur/scale/opacity-мен қою."""
    if alpha <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        w, h = im.size
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        im = im.resize((nw, nh), Image.BICUBIC)
        x, y = x + (w - nw) / 2, y + (h - nh) / 2
    if blur > 0.4:
        pad = int(blur * 3)
        big = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
        big.paste(im, (pad, pad))
        im = big.filter(ImageFilter.GaussianBlur(blur))
        x, y = x - pad, y - pad
    cv.alpha_composite(with_alpha(im, alpha), (int(round(x)), int(round(y))))


def rounded(w, h, r):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    return m


def glass(cv, box, r=28, k=1.0, tint=0.13, border=0.38, active=0.0):
    """iOS frosted glass: артындағы кадр бұлыңғыр + ақ реңк + жұқа жиек."""
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(x0, 0), max(y0, 0)
    x1, y1 = min(x1, W), min(y1, H)
    w, h = x1 - x0, y1 - y0
    if w < 4 or h < 4 or k <= 0.01:
        return
    crop = cv.crop((x0, y0, x1, y1)).convert("RGB").filter(ImageFilter.GaussianBlur(22))
    a = np.asarray(crop).astype(np.float32)
    a = a * 0.78 + 255 * tint                    # күңгірттеу + ақ реңк
    if active > 0:
        a = a * (1 - 0.75 * active) + np.array(ACC, np.float32) * 0.75 * active
    m = rounded(w, h, r)
    pane = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    pane.putalpha(m.point(lambda v: int(v * k)))
    cv.alpha_composite(pane, (x0, y0))
    bd = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(bd).rounded_rectangle((1, 1, w - 2, h - 2), r, outline=(255, 255, 255, int(255 * border * k)),
                                         width=2)
    cv.alpha_composite(bd, (x0, y0))


def text_sprite(txt, f, fill=WHITE, shadow=0.55, pad=40):
    """Мәтін спрайты — барлық сөздің негізгі сызығы (baseline) бірдей болуы үшін font метрикасымен."""
    asc, desc = f.getmetrics()
    w = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f)) + pad * 2 + 4
    h = asc + desc + pad * 2
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).text((pad, pad), txt, font=f, fill=255)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * shadow)))
        im.alpha_composite(sh)
        sh2 = Image.new("RGBA", (w, h), (0, 0, 0, 255))
        sh2.putalpha(m.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: int(v * shadow * 0.8)))
        im.alpha_composite(sh2)
    fg = Image.new("RGBA", (w, h), fill + (255,))
    fg.putalpha(m)
    im.alpha_composite(fg)
    return im, pad


def grad_sprite(txt, f, pad=60, tracking=-0.03):
    """Үлкен сан: вертикаль градиент #A78BFA→#7C3AED + сыртқы glow + жұмсақ қара көлеңке."""
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    sz = f.size
    xs, x = [], 0
    for ch in txt:
        xs.append(x)
        x += d0.textlength(ch, font=f) + tracking * sz
    bb = d0.textbbox((0, 0), txt, font=f)
    w, h = int(x - tracking * sz) + pad * 2, bb[3] - bb[1] + pad * 2
    m = Image.new("L", (w, h), 0)
    dm = ImageDraw.Draw(m)
    for ch, cx in zip(txt, xs):
        dm.text((pad + cx, pad - bb[1]), ch, font=f, fill=255)
    gy = np.linspace(0, 1, h)[:, None]
    top, bot = np.array(ACC_L, np.float32), np.array(ACC, np.float32)
    y0, y1 = (pad) / h, (h - pad) / h
    g = np.clip((gy - y0) / (y1 - y0), 0, 1)[..., None]
    col = (top * (1 - g) + bot * g) * np.ones((1, w, 1))
    fg = Image.fromarray(col.astype(np.uint8)).convert("RGBA")
    fg.putalpha(m)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (8, 4, 18, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.55)))
    im.alpha_composite(sh)
    gl = Image.new("RGBA", (w, h), GLOW + (255,))
    gl.putalpha(m.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.45)))
    im.alpha_composite(gl)
    im.alpha_composite(fg)
    # жоғарғы жиекке жұқа ақ жарқыл
    hl = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    hm = np.asarray(m).astype(np.float32) * np.clip(1.4 - gy * 2.6, 0, 1) * 0.22
    hl.putalpha(Image.fromarray(hm.astype(np.uint8)))
    im.alpha_composite(hl)
    return im, pad


# ------------------------------------------------------------------ субтитр (сөзбе-сөз)
from alash import SUBS  # noqa: E402  — түзетілген қазақша мәтін, уақыт Whisper бойынша

WORDS = json.load(open(os.path.join(HERE, "gfx", "alash_words.json")))


class Subs:
    SIZE, LH, MAXW = 50, 66, W * 0.70

    def __init__(self):
        self.f = font(F_BOLD, self.SIZE)
        self.items = []
        flat = [(w, a) for seg in WORDS for w, a, _ in seg["words"]]
        for i, (a, b, txt) in enumerate(SUBS):
            b = min(b + 0.3, SUBS[i + 1][0] - 0.08) if i + 1 < len(SUBS) else b + 0.8
            words = txt.split()
            wt = [x for x in flat if a - 0.06 <= x[1] <= b - 0.05]
            if len(wt) == len(words):
                times = [x[1] for x in wt]
            else:  # әріп санына пропорционал
                L = [len(w) + 1 for w in words]
                span = (SUBS[i][1] - a) * 0.92
                c, times = 0, []
                for l in L:
                    times.append(a + span * c / sum(L))
                    c += l
            self.items.append((a, b, words, times))
        self.cache = {}

    def layout(self, i):
        if i in self.cache:
            return self.cache[i]
        a, b, words, times = self.items[i]
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        sp = d0.textlength(" ", font=self.f)
        lines, cur, cw = [], [], 0
        for wi, w in enumerate(words):
            ww = d0.textlength(w, font=self.f)
            if cur and cw + sp + ww > self.MAXW:
                lines.append((cur, cw))
                cur, cw = [], 0
            cur.append((wi, w, ww))
            cw += (sp if cw else 0) + ww
        lines.append((cur, cw))
        spr = []
        for li, (ln, lw) in enumerate(lines):
            x = (W - lw) / 2
            for wi, w, ww in ln:
                im, pad = text_sprite(w, self.f, shadow=0.75, pad=24)
                spr.append((times[wi], im, x - pad, li * self.LH - pad))
                x += ww + sp
        self.cache[i] = (spr, len(lines))
        return self.cache[i]

    def draw(self, cv, t):
        for i, (a, b, words, times) in enumerate(self.items):
            if not (a - 0.05 <= t <= b):
                continue
            spr, nl = self.layout(i)
            out = ease((b - t) / 0.2)
            base = (H - 92 if t < 153.95 else H - 230) - nl * self.LH
            for tw, im, x, y in spr:
                k = ease((t - tw + 0.04) / 0.2)
                if k <= 0:
                    continue
                al = k * out
                bl = (1 - k) * 7 + (1 - out) * 8
                put(cv, im, x, base + y + (1 - k) * 8, al, bl)


# ------------------------------------------------------------------ жылдар (үлкен күлгін сандар)
YEARS = [  # бөліктер [(мәтін, шығу уақыты)], кету уақыты, түсіндірме таблетка
    ([("1905", 12.25)], 15.6, "Қарқаралы петициясы"),
    ([("1895", 34.35), ("–1909", 36.65)], 38.0, "Байтұрсынұлы — ұстаз"),
    ([("1909", 49.85)], 52.75, "Семей түрмесі"),
    ([("1911", 57.85)], 61.2, "Дулатұлы тұтқындалды"),
    ([("1912", 73.07)], 76.9, "«Оқу құралы» әліппесі"),
    ([("1914", 88.6)], 92.9, "Тұңғыш математика оқулығы"),
    ([("1922", 97.85)], 101.3, "«Педагогика»"),
    ([("1913", 110.95)], 113.9, "2 ақпан · «Қазақ» газеті"),
    ([("1915", 126.25)], 129.3, "Қайта тұтқындау"),
    ([("1937", 133.13), ("–1938", 134.75)], 138.9, "Қуғын-сүргін"),
    ([("1988", 140.67)], 144.0, "Ақталу"),
]


class Years:
    X, Y = 96, 54

    def __init__(self):
        self.f = font(F_BLACK, 188)
        self.fp = font(F_SEMI, 34)
        self.items = []
        for parts, t1, pill in YEARS:
            sp = []
            x = 0
            for txt, ta in parts:
                im, pad = grad_sprite(txt, self.f)
                sp.append((ta, im, x - pad, -pad))
                x += im.width - pad * 2
            pim, ppad = text_sprite(pill, self.fp, shadow=0.0, pad=0)
            self.items.append((parts[0][1], t1, sp, pim, x))

    def draw(self, cv, t):
        for t0, t1, sp, pim, wtot in self.items:
            if not (t0 - 0.02 <= t <= t1):
                continue
            out = ease((t1 - t) / 0.3)
            for ta, im, x, y in sp:
                k = ease((t - ta) / 0.38)
                if k <= 0:
                    continue
                put(cv, im, self.X + x, self.Y + y, k * out, (1 - k) * 16 + (1 - out) * 12, 1.05 - 0.05 * k)
            # таблетка — санның астында, кешігіп жоғары сырғиды
            kp = ease((t - t0 - 0.25) / 0.4) * out
            if kp > 0.01:
                pw, ph = pim.width + 52, pim.height + 20
                px, py = self.X + 8, self.Y + 200 + (1 - kp) * 14
                glass(cv, (px, py, px + pw, py + ph), r=ph // 2, k=kp, tint=0.16)
                d = ImageDraw.Draw(cv)
                d.ellipse((px + 18, py + ph / 2 - 6, px + 30, py + ph / 2 + 6), fill=ACC_L + (int(255 * kp),))
                put(cv, pim, px + 40, py + 10, kp)


# ------------------------------------------------------------------ есімдер (lower third)
NAMES = [
    ("Ахмет Байтұрсынұлы", "ағартушы, тіл ғалымы", 33.0, 37.6),
    ("Міржақып Дулатұлы", "ақын, жазушы", 59.6, 64.4),
    ("«Қырық мысал»", "Крылов мысалдарының аудармасы", 86.75, 88.45),
    ("Мағжан Жұмабаев", "ақын, педагог", 99.5, 103.1),
    ("Жүсіпбек Аймауытұлы", "жазушы, психология оқулығының авторы", 103.4, 106.45),
]


class LowerThird:
    X, Y = 96, H - 430

    def __init__(self):
        self.items = []
        for n, r, a, b in NAMES:
            ni, _ = text_sprite(n, font(F_BOLD, 50), shadow=0.0, pad=0)
            ri, _ = text_sprite(r, font(F_MED, 30), fill=(236, 230, 255), shadow=0.0, pad=0)
            self.items.append((ni, ri, a, b))

    def draw(self, cv, t):
        for ni, ri, a, b in self.items:
            if not (a <= t <= b):
                continue
            k = ease((t - a) / 0.35)
            out = ease((b - t) / 0.3)
            kk = k * out
            w = max(ni.width, ri.width) + 92
            h = 140
            x = self.X - (1 - k) * 40
            glass(cv, (x, self.Y, x + w, self.Y + h), r=24, k=kk, tint=0.12)
            d = ImageDraw.Draw(cv)
            bh = (h - 44) * ease((t - a - 0.1) / 0.35)
            d.rounded_rectangle((x + 28, self.Y + 22, x + 36, self.Y + 22 + max(bh, 1)), 4, fill=ACC_L + (int(255 * kk),))
            put(cv, ni, x + 58, self.Y + 18 + (1 - k) * 6, kk, (1 - k) * 6)
            put(cv, ri, x + 60, self.Y + 84 + (1 - k) * 10, kk * ease((t - a - 0.15) / 0.35))


# ------------------------------------------------------------------ иконкалар
def icon(d, kind, cx, cy, s, col, w=5):
    def P(u, v):
        return cx + u * s, cy + v * s
    if kind == "desk":
        d.line([P(-0.62, -0.18), P(0.62, -0.18)], fill=col, width=w + 2)
        d.line([P(-0.5, -0.18), P(-0.5, 0.5)], fill=col, width=w)
        d.line([P(0.5, -0.18), P(0.5, 0.5)], fill=col, width=w)
        d.line([P(-0.5, 0.12), P(0.5, 0.12)], fill=col, width=w - 1)
    elif kind == "board":
        d.rounded_rectangle([P(-0.62, -0.52), P(0.62, 0.22)], 4, outline=col, width=w)
        d.line([P(-0.35, 0.22), P(-0.5, 0.58)], fill=col, width=w)
        d.line([P(0.35, 0.22), P(0.5, 0.58)], fill=col, width=w)
        d.line([P(-0.38, -0.24), P(0.1, -0.24)], fill=col, width=w - 1)
        d.line([P(-0.38, -0.04), P(0.3, -0.04)], fill=col, width=w - 1)
    elif kind == "book":
        d.line([P(0, -0.38), P(0, 0.46)], fill=col, width=w)
        d.polygon([P(0, -0.38), P(-0.62, -0.5), P(-0.62, 0.36), P(0, 0.46)], outline=col, width=w)
        d.polygon([P(0, -0.38), P(0.62, -0.5), P(0.62, 0.36), P(0, 0.46)], outline=col, width=w)
    elif kind == "sun":
        d.ellipse([P(-0.24, -0.24), P(0.24, 0.24)], outline=col, width=w)
        for i in range(8):
            a = i * math.pi / 4
            d.line([P(0.38 * math.cos(a), 0.38 * math.sin(a)), P(0.58 * math.cos(a), 0.58 * math.sin(a))],
                   fill=col, width=w)
    elif kind == "tablet":
        d.rounded_rectangle([P(-0.46, -0.56), P(0.46, 0.56)], 10, outline=col, width=w)
        d.ellipse([P(-0.05, 0.38), P(0.05, 0.48)], fill=col)
    elif kind == "wifi":
        for r in (0.62, 0.42, 0.22):
            d.arc([P(-r, -r + 0.3), P(r, r + 0.3)], 220, 320, fill=col, width=w)
        d.ellipse([P(-0.07, 0.23), P(0.07, 0.37)], fill=col)


STACKS = [  # (иконкалар [(түр, шығу, «жоқ» сызығы немесе белсенді)], басы, соңы, режим)
    ([("desk", 21.6, 22.15), ("board", 23.02, 23.45), ("book", 23.82, 24.67)], 21.55, 25.35, "strike"),
    ([("sun", 147.8, None), ("tablet", 148.7, None), ("wifi", 150.4, None), ("book", 151.6, None)],
     147.75, 153.55, "active"),
]


class IconStack:
    S = 118

    def draw(self, cv, t):
        for items, a, b, mode in STACKS:
            if not (a <= t <= b):
                continue
            out = ease((b - t) / 0.3)
            n = len(items)
            gap = 22
            y0 = H / 2 - (n * self.S + (n - 1) * gap) / 2 - 40
            x = W - 96 - self.S
            for i, (kind, ti, tx) in enumerate(items):
                k = ease_back((t - ti) / 0.4) if t >= ti else 0
                if k <= 0.01:
                    continue
                kk = min(k, 1.0) * out
                if mode == "active":
                    nxt = items[i + 1][1] if i + 1 < n else b
                    act = ease((t - ti) / 0.2) * (1 - 0.6 * ease((t - nxt) / 0.3))
                else:
                    act = 0.0
                sc = 0.85 + 0.15 * k + 0.07 * act
                s = self.S * sc
                cx, cy = x + self.S / 2, y0 + i * (self.S + gap) + self.S / 2
                bx = (cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2)
                if act > 0.05:   # белсенді — күлгін glow
                    g = Image.new("RGBA", (int(s) + 120, int(s) + 120), (0, 0, 0, 0))
                    ImageDraw.Draw(g).rounded_rectangle((60, 60, 60 + s, 60 + s), 28,
                                                        fill=GLOW + (int(150 * act * kk),))
                    cv.alpha_composite(g.filter(ImageFilter.GaussianBlur(22)), (int(bx[0] - 60), int(bx[1] - 60)))
                glass(cv, bx, r=28, k=kk, tint=0.14, active=act * 0.9)
                d = ImageDraw.Draw(cv, "RGBA")
                icon(d, kind, cx, cy, s * 0.36, (255, 255, 255, int(255 * kk)))
                if mode == "strike" and tx is not None and t >= tx:   # «жоқ» — күлгін сызық
                    q = ease((t - tx) / 0.25)
                    p0 = (bx[0] + 18, bx[3] - 18)
                    p1 = (p0[0] + (s - 36) * q, p0[1] - (s - 36) * q)
                    d.line([p0, p1], fill=(255, 255, 255, int(220 * kk)), width=12)
                    d.line([p0, p1], fill=ACC + (int(255 * kk),), width=7)
                    dim = Image.new("RGBA", (int(s), int(s)), (0, 0, 0, 0))
                    ImageDraw.Draw(dim).rounded_rectangle((0, 0, int(s) - 1, int(s) - 1), 28,
                                                          fill=(10, 6, 20, int(70 * q * kk)))
                    cv.alpha_composite(dim, (int(bx[0]), int(bx[1])))


# ------------------------------------------------------------------ карта (шыны карточкада)
CITIES = {"Қарқаралы": (75.47, 49.41), "Ақтөбе": (57.17, 50.28), "Қостанай": (63.62, 53.21),
          "Семей": (80.23, 50.41), "Орынбор": (55.10, 51.77)}
MAPCARDS = [  # (басы, соңы, [(қала, уақыт)], бағыт)
    (13.8, 16.9, [("Қарқаралы", 14.01)], False),
    (38.05, 42.7, [("Ақтөбе", 38.29), ("Қостанай", 39.09), ("Қарқаралы", 40.23)], True),
    (52.75, 55.8, [("Семей", 52.97)], False),
    (114.2, 117.2, [("Орынбор", 114.45)], False),
]
COS = math.cos(math.radians(48))
LBL = {"Қарқаралы": "r", "Ақтөбе": "b", "Қостанай": "t", "Семей": "l", "Орынбор": "t"}


class MapCard:
    BW, BH = 700, 440
    X, Y = W - 96 - 700, 54

    def __init__(self):
        geo = json.load(open(os.path.join(HERE, "gfx", "kz_region.json")))
        self.kz = geo.pop("KAZ")
        self.others = [r for v in geo.values() for r in v]
        self.s = 23.5
        self.c = (66.6, 48.2)
        SS = 2
        lay = Image.new("RGBA", (self.BW * SS, self.BH * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)

        def P(ring):
            return [(x * SS, y * SS) for x, y in (self.proj(lo, la) for lo, la in ring)]
        for ring in self.others:
            d.polygon(P(ring), fill=(255, 255, 255, 16), outline=(255, 255, 255, 46))
        for ring in self.kz:
            d.polygon(P(ring), fill=(255, 255, 255, 52))
        bl = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        db = ImageDraw.Draw(bl)
        for ring in self.kz:
            db.line(P(ring), fill=(255, 255, 255, 235), width=5, joint="curve")
        gl = bl.filter(ImageFilter.GaussianBlur(10))
        gl = Image.composite(Image.new("RGBA", lay.size, ACC_L + (255,)), Image.new("RGBA", lay.size, (0, 0, 0, 0)),
                             gl.getchannel("A").point(lambda v: int(v * 0.7)))
        lay.alpha_composite(gl)
        lay.alpha_composite(bl)
        self.base = lay.resize((self.BW, self.BH), Image.LANCZOS)
        m = rounded(self.BW, self.BH, 30)
        self.base.putalpha(Image.fromarray(np.minimum(np.asarray(self.base.getchannel("A")), np.asarray(m))))
        self.f = font(F_SEMI, 34)
        self.lbl = {n: text_sprite(n, self.f, shadow=0.6, pad=16) for n in CITIES}

    def proj(self, lon, lat):
        return self.BW / 2 + (lon - self.c[0]) * COS * self.s, self.BH / 2 + 6 - (lat - self.c[1]) * self.s

    def draw(self, cv, t):
        for a, b, pins, route in MAPCARDS:
            if not (a <= t <= b):
                continue
            k = ease((t - a) / 0.35)
            out = ease((b - t) / 0.3)
            kk = k * out
            ox, oy = self.X, self.Y - (1 - k) * 40
            glass(cv, (ox, oy, ox + self.BW, oy + self.BH), r=30, k=kk, tint=0.10)
            put(cv, self.base, ox, oy, kk, (1 - k) * 10)
            lay = Image.new("RGBA", (self.BW, self.BH), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay, "RGBA")
            if route:
                for (c0, t0), (c1, t1) in zip(pins, pins[1:]):
                    q = ease((t - t1 + 0.45) / 0.5)
                    if q <= 0:
                        continue
                    x0, y0 = self.proj(*CITIES[c0])
                    x1, y1 = self.proj(*CITIES[c1])
                    L = math.hypot(x1 - x0, y1 - y0)
                    ns = max(4, int(L / 14))

                    def bend(f):
                        return (x0 + (x1 - x0) * f - (y1 - y0) * 0.14 * math.sin(math.pi * f),
                                y0 + (y1 - y0) * f + (x1 - x0) * 0.14 * math.sin(math.pi * f))
                    for i in range(ns):
                        f0, f1 = i / ns, (i + 0.55) / ns
                        if f0 > q:
                            break
                        d.line([bend(f0), bend(min(f1, q))], fill=ACC_L + (235,), width=4)
            for name, tp in pins:
                lt = t - tp + 0.1
                if lt < 0:
                    continue
                x, y = self.proj(*CITIES[name])
                for ph in (0.0, 0.8):
                    w = ((lt + ph) % 1.6) / 1.6
                    r = 10 + 46 * w
                    d.ellipse((x - r, y - r, x + r, y + r), outline=ACC_L + (int(170 * (1 - w) * min(1, lt / 0.3)),),
                              width=3)
                sc = ease_back(lt / 0.42)
                g = Image.new("RGBA", (120, 120), (0, 0, 0, 0))
                ImageDraw.Draw(g).ellipse((30, 30, 90, 90), fill=ACC + (int(170 * min(1, lt / 0.3)),))
                lay.alpha_composite(g.filter(ImageFilter.GaussianBlur(12)), (int(x - 60), int(y - 60)))
                d = ImageDraw.Draw(lay, "RGBA")
                r = 12 * sc
                d.ellipse((x - r, y - r, x + r, y + r), fill=ACC + (255,), outline=(255, 255, 255, 255), width=4)
                d.ellipse((x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3), fill=(255, 255, 255, 255))
                kl = ease((lt - 0.15) / 0.4)
                if kl > 0:
                    im, pad = self.lbl[name]
                    tw, th = im.width - pad * 2, im.height - pad * 2
                    side = LBL[name]
                    if side == "r":
                        lx, ly = x + 22 + (1 - kl) * 16, y - th / 2
                    elif side == "l":
                        lx, ly = x - 22 - tw - (1 - kl) * 16, y - th / 2
                    elif side == "t":
                        lx, ly = x - tw / 2, y - 22 - th - (1 - kl) * 12
                    else:
                        lx, ly = x - tw / 2, y + 20 + (1 - kl) * 12
                    put(lay, im, lx - pad, ly - pad, kl)
                    d = ImageDraw.Draw(lay, "RGBA")
            put(cv, lay, ox, oy, kk)


# ------------------------------------------------------------------ рендер
_BOT = None
_VIG = None
MODERN_FROM = 144.62    # осы уақыттан бастап — бүгінгі заман: түсті күйінде қалады
# жылы амбер «шам жарығы» градиент-картасы (lum → түс): қоңыр көлеңке → амбер → кремді жарық
GMAP_X = np.array([0.0, 0.18, 0.45, 0.75, 1.0], np.float32)
GMAP_C = np.array([[16, 8, 4], [70, 36, 16], [186, 112, 52], [244, 182, 112], [255, 232, 196]], np.float32) / 255
LUT = np.stack([np.interp(np.linspace(0, 1, 256), GMAP_X, GMAP_C[:, c]) for c in range(3)], 1).astype(np.float32)


# референс — дала видеосы (бәсең жылы қоңыр-зәйтүн, сұрғылт аспан): YCbCr орта мәні мен ауытқуы
REF_MEAN = np.array([0.364, -0.059, 0.0485], np.float32)
REF_STD = np.array([0.169, 0.016, 0.0128], np.float32)
_M = np.array([[0.299, 0.587, 0.114], [-0.168736, -0.331264, 0.5], [0.5, -0.418688, -0.081312]], np.float32)
_MI = np.linalg.inv(_M).astype(np.float32)


def grade(fr):
    """Тарихи кадрлар референс-видеоның түсіне келтіріледі (Reinhard түс тасымалдауы, YCbCr)."""
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1 - 0.20 * np.clip(((xx - W / 2) / (W * 0.68)) ** 2 + ((yy - H / 2) / (H * 0.68)) ** 2, 0, 1)
        _VIG = v[..., None]
    a = fr.astype(np.float32) / 255
    y = a @ _M.T
    sm = y[::6, ::6].reshape(-1, 3)
    mu, sd = sm.mean(0), sm.std(0) + 1e-4
    # жарықтық: орта мән мен контрастты жартылай референске тарту
    ty_m = mu[0] + (REF_MEAN[0] - mu[0]) * 0.6
    ty_s = sd[0] + (REF_STD[0] - sd[0]) * 0.5
    y0 = (y[..., 0] - mu[0]) * (ty_s / sd[0]) + ty_m
    # түс (Cb, Cr): толық референске — бәсең, жылы
    r = np.clip(REF_STD[1:] / sd[1:], 0.15, 1.2)
    c = (y[..., 1:] - mu[1:]) * r + REF_MEAN[1:]
    out = np.concatenate([y0[..., None], c], -1) @ _MI.T
    out = np.where(out > 0.86, 0.86 + (out - 0.86) * 0.5, out)
    return np.clip(out, 0, 1) * _VIG


def compose(fr, t, gfx):
    global _BOT
    if _BOT is None:   # субтитр үшін жұмсақ төменгі градиент
        yy = np.linspace(0, 1, H)[:, None, None]
        _BOT = (1 - 0.38 * np.clip((yy - 0.72) / 0.28, 0, 1) ** 1.5).astype(np.float32)
    g = grade(fr) if t < MODERN_FROM else fr.astype(np.float32) / 255
    a = (np.clip(g * _BOT, 0, 1) * 255).astype(np.uint8)
    cv = Image.fromarray(a).convert("RGBA")
    for g in gfx:
        g.draw(cv, t)
    return np.asarray(cv.convert("RGB"))


def make_gfx():
    return [Years(), MapCard(), IconStack(), LowerThird(), Subs()]


def render_chunk(args):
    src, out, f0, f1 = args
    gfx = make_gfx()
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{f0 / FPS:.6f}", "-i", src, "-frames:v", str(f1 - f0),
                            "-vf", f"fps={FPS}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                            "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    sz = W * H * 3
    last = None
    for fi in range(f0, f1):
        raw = dec.stdout.read(sz)
        if len(raw) == sz:
            last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        enc.stdin.write(compose(last, fi / FPS, gfx).tobytes())
        if (fi - f0) % 300 == 0:
            print(f"[{f0}] {fi - f0}/{f1 - f0}", flush=True)
    enc.stdin.close()
    enc.wait()
    dec.wait()
    return out


def main():
    src, out = sys.argv[1], sys.argv[2]
    only = os.environ.get("ONLY")
    if only:
        gfx = make_gfx()
        for s in only.split(","):
            t = float(s)
            raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", src, "-frames:v", "1", "-f", "rawvideo",
                                  "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
            fr = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
            Image.fromarray(compose(fr, t, gfx)).save(f"{out}_{s}.png")
        return
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    n = int(round(TOTAL * FPS))
    bounds = [round(n * i / jobs) for i in range(jobs + 1)]
    tmp = out + ".parts"
    os.makedirs(tmp, exist_ok=True)
    tasks = [(src, f"{tmp}/p{i}.mp4", bounds[i], bounds[i + 1]) for i in range(jobs)]
    with ProcessPoolExecutor(jobs) as ex:
        parts = list(ex.map(render_chunk, tasks))
    with open(f"{tmp}/list.txt", "w") as fh:
        fh.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    # озвучка — бастапқы видеодағы дыбыс, өзгеріссіз (музыка жоқ)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{tmp}/list.txt", "-i", src,
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-t", str(TOTAL), "-movflags", "+faststart", out], check=True)
    print("done")


if __name__ == "__main__":
    main()

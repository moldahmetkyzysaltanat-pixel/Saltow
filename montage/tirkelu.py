"""TANNUR — командаға тіркелу (постер бойынша моушн-дизайн видео, 1080×1920, ~35 с, дауыссыз).

Постердегі өнімдер қиылып алынған (rembg: isnet / birefnet): pack.png (Smooth Skin), jar.png, cap_b.png, mini_b.png,
halal.png (ҚМДБ белгісі постерден). Түстер постерге сай: кілегей + алтын + қоңыр, акция сахнасы — шарап түсті.
Сюжет: халал әрі табиғи → өнімдер подиумда → 4 артықшылық → ЖАСАРУ НАБОР мега акция (32 000 ₸ сыйлыққа)
→ командаға қосылу 30 000 ₸ → 5 пайда → «Командаға қосылыңыз!». Жайлы анимация, діріл/жыпылықтау жоқ.
Қолдануы: python3 tirkelu.py <media_dir> <out.mp4>   ONLY=2.0,8.0 — тест кадрлар
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music as M  # noqa: E402
from tannur_invite import (CREAM, F_BLACK, F_XB, WHITE, WINE, ease, ease_back, ease_io, emoji, logo,  # noqa: E402
                           md_bg, put)

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
F_SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
F_ITAL = os.path.join(HERE, "gfx", "PlayfairDisplay-Italic.ttf")
GOLD_L, GOLD, GOLD_D = (236, 206, 150), (196, 150, 80), (140, 96, 40)
BROWN = (78, 44, 24)
XF = 0.4
SCENES = [(0.0, 4.6, "cream"), (4.6, 10.0, "cream"), (10.0, 16.0, "cream"), (16.0, 21.6, "wine"),
          (21.6, 27.0, "cream"), (27.0, 31.6, "cream"), (31.6, 35.5, "wine")]
TOTAL = 35.5


# ------------------------------------------------------------------ графика көмекшілері
def grad_fill(mask, top, bot):
    w, h = mask.size
    g = np.linspace(0, 1, h)[:, None, None]
    arr = np.array(top, np.float32) * (1 - g) + np.array(bot, np.float32) * g
    im = Image.fromarray(np.repeat(arr, w, 1).astype(np.uint8)).convert("RGBA")
    im.putalpha(mask)
    return im


def gtext(txt, size, font=F_SERIF, top=GOLD_L, bot=GOLD_D, shadow=0.35):
    """Алтын градиентті мәтін + жұмсақ көлеңке."""
    f = ImageFont.truetype(font, size)
    l, t, r, b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), txt, font=f)
    p = 20
    m = Image.new("L", (r - l + 2 * p, b - t + 2 * p), 0)
    ImageDraw.Draw(m).text((p - l, p - t), txt, font=f, fill=255)
    out = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", m.size, (60, 30, 10, 255))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * shadow)))
        out.alpha_composite(sh, (0, 4))
    out.alpha_composite(grad_fill(m, top, bot))
    return out


def ptext(txt, size, fg, font=F_SERIF):
    f = ImageFont.truetype(font, size)
    l, t, r, b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), txt, font=f)
    im = Image.new("RGBA", (r - l + 12, b - t + 12), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((6 - l, 6 - t), txt, font=f, fill=fg + (255,))
    return im


def gold_pill(txt, size, font=F_SERIF, fg=BROWN, padx=50, pady=22, emo=None):
    f = ImageFont.truetype(font, size)
    l, t, r, b = ImageDraw.Draw(Image.new("L", (1, 1))).textbbox((0, 0), txt, font=f)
    e = emoji(emo, int(size * 1.0)) if emo else None
    ew = e.width + 18 if e else 0
    w, h = r - l + 2 * padx + ew, b - t + 2 * pady
    m = Image.new("L", (w + 40, h + 40), 0)
    ImageDraw.Draw(m).rounded_rectangle((20, 20, 20 + w, 20 + h), h // 2, fill=255)
    out = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", m.size, (60, 30, 10, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.4)))
    out.alpha_composite(sh, (0, 8))
    out.alpha_composite(grad_fill(m, GOLD_L, GOLD))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((22, 22, 18 + w, 18 + h), h // 2 - 2, outline=(255, 240, 210, 200), width=3)
    d.text((20 + padx - l, 20 + pady - t), txt, font=f, fill=fg + (255,))
    if e:
        out.alpha_composite(e, (20 + w - padx - e.width + 6, 20 + (h - e.height) // 2))
    return out


def icon(ch, d=150):
    """Алтын шеңбердегі белгі (постердегі белгілер сияқты)."""
    im = Image.new("RGBA", (d + 20, d + 20), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.ellipse((10, 10, 10 + d, 10 + d), fill=(255, 250, 242, 255), outline=GOLD + (255,), width=5)
    e = emoji(ch, int(d * 0.5))
    im.alpha_composite(e, ((im.width - e.width) // 2, (im.height - e.height) // 2))
    return im


def divider(w=520):
    im = Image.new("RGBA", (w, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.line((0, 20, w / 2 - 40, 20), fill=GOLD + (255,), width=3)
    d.line((w / 2 + 40, 20, w, 20), fill=GOLD + (255,), width=3)
    d.regular_polygon((w / 2, 20, 14), 4, fill=GOLD + (255,))
    return im


def cut(name, width):
    im = Image.open(os.path.join(SRC, name)).convert("RGBA")
    return im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)


def shadowed(im, blur=18, k=0.35, dy=16):
    out = Image.new("RGBA", (im.width + 80, im.height + 80), (0, 0, 0, 0))
    sh = Image.new("RGBA", im.size, (70, 40, 15, 255))
    sh.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    out.alpha_composite(sh, (40, 40 + dy))
    out = out.filter(ImageFilter.GaussianBlur(blur))
    out.alpha_composite(im, (40, 40))
    return out


def podium(w, h, top_h):
    """Ақ цилиндр подиум."""
    im = Image.new("RGBA", (w, h + top_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    g = np.linspace(0, 1, w)
    col = (248 - 30 * np.abs(g - 0.35) ** 1.2).astype(np.uint8)
    body = Image.fromarray(np.repeat(np.stack([col, col - 4, col - 10], -1)[None], h, 0)).convert("RGBA")
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rectangle((0, top_h // 2, w, h + top_h // 2), fill=255)
    ImageDraw.Draw(m).ellipse((0, h, w, h + top_h), fill=255)
    bm = Image.new("RGBA", im.size, (0, 0, 0, 0))
    bm.paste(body, (0, top_h // 2))
    im.paste(bm, (0, 0), m)
    d.ellipse((0, 0, w, top_h), fill=(253, 250, 245, 255), outline=(232, 224, 212, 255), width=2)
    return im


def sparkles(cv, t, n=22, seed=3, col=GOLD_L, a=1.0):
    """Баяу қалқыған алтын ұшқындар (жыпылықтаусыз, тек жұмсақ тыныс)."""
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(cv, "RGBA")
    for _ in range(n):
        x, y, r, sp, ph = rng.uniform(40, W - 40), rng.uniform(0, H), rng.uniform(3, 8), rng.uniform(12, 30), \
            rng.uniform(0, 6.28)
        yy = (y - sp * t) % H
        al = int(a * 150 * (0.6 + 0.4 * math.sin(t * 0.9 + ph)))
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=col + (al,))


def appear(u, d=0.5):
    return min(1.0, max(0.0, u) / 0.25), 0.85 + 0.15 * ease_back(u / d)


BGY, BGX = np.mgrid[0:H:4, 0:W:4].astype(np.float32)


def bg_gold(t):
    """Постердегідей кілегей-алтын фон: баяу жылжитын жұмсақ жарық дақтар."""
    c0, c1 = np.array((251, 244, 234), np.float32), np.array((238, 222, 200), np.float32)
    g = (BGY / H)[..., None]
    a = c0 * (1 - g) + c1 * g
    for i, (bx, by, r, sp, col) in enumerate(((0.15, 0.2, 520, 0.1, (255, 252, 246)),
                                               (0.9, 0.65, 600, 0.08, (234, 212, 172)),
                                               (0.45, 0.95, 480, 0.12, (246, 232, 210)))):
        cx = W * bx + 90 * math.sin(t * sp * 6 + i)
        cy = H * by + 70 * math.cos(t * sp * 5 + i)
        m = np.exp(-(((BGX - cx) ** 2 + (BGY - cy) ** 2) / (2 * r * r)))[..., None] * 0.6
        a = a * (1 - m) + np.array(col, np.float32) * m
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


# ------------------------------------------------------------------ сахналар
class S1:
    """Логотип + «ХАЛАЛ ӘРІ ТАБИҒИ ӨНІМДЕРІМЕН» + ҚМДБ белгісі."""

    def __init__(self):
        self.lg = logo("wine", 430)
        self.a = gtext("TANNUR COSMETICS", 64, top=(120, 80, 40), bot=BROWN, shadow=0)
        self.b = gtext("ХАЛАЛ ӘРІ ТАБИҒИ", 88, top=(110, 66, 30), bot=(60, 32, 14))
        self.c = gtext("ӨНІМДЕРІМЕН", 92, top=GOLD, bot=GOLD_D)
        self.dv = divider()
        self.halal = Image.open(os.path.join(SRC, "halal.png")).convert("RGBA").resize((420, 420), Image.LANCZOS)
        self.halal = shadowed(self.halal, 14, 0.4)

    def draw(self, cv, u):
        put(cv, self.lg, 540, 300 + 20 * (1 - ease(u / 0.8)), min(1, u / 0.6))
        for i, (im, y) in enumerate(((self.a, 560), (self.b, 680), (self.c, 800))):
            q = u - 0.35 - 0.3 * i
            if q > 0:
                put(cv, im, 540, y + 30 * (1 - ease(q / 0.6)), min(1, q / 0.4))
        q = u - 1.3
        if q > 0:
            put(cv, self.dv, 540, 900, min(1, q / 0.4), 0.5 + 0.5 * ease(q / 0.6))
        q = u - 1.6
        if q > 0:
            a, s = appear(q, 0.6)
            put(cv, self.halal, 540, 1330, a, s * (1 + 0.015 * math.sin(q * 1.3)), -4 + 4 * ease(q / 0.8))


class S2:
    """Өнімдер подиумға жұмсақ келеді + «жүзіңіз нұрлансын, әрі табыс табыңыз!»."""

    def __init__(self):
        self.p1 = podium(700, 170, 130)
        self.p2 = podium(420, 260, 100)
        self.pack = shadowed(cut("pack.png", 480))
        self.jar = shadowed(cut("jar.png", 400))
        self.cap = shadowed(cut("cap_b.png", 240))
        self.mini = shadowed(cut("mini_b.png", 200))
        self.l1 = ptext("жүзіңіз нұрлансын,", 92, BROWN, F_ITAL)
        self.l2 = ptext("әрі табыс табыңыз!", 92, BROWN, F_ITAL)
        self.line = Image.new("RGBA", (640, 30), (0, 0, 0, 0))
        ImageDraw.Draw(self.line).arc((0, -60, 640, 26), 20, 160, fill=GOLD + (255,), width=4)

    def draw(self, cv, u):
        put(cv, self.l1, 540, 330 + 25 * (1 - ease(u / 0.6)), min(1, u / 0.4))
        q = u - 0.4
        if q > 0:
            put(cv, self.l2, 560, 450 + 25 * (1 - ease(q / 0.6)), min(1, q / 0.4))
        q = u - 0.9
        if q > 0:
            put(cv, self.line, 540, 540, min(1, q / 0.3), 0.3 + 0.7 * ease(q / 0.7))
        put(cv, self.p1, 450, 1420, min(1, u / 0.5))
        put(cv, self.p2, 800, 1450, min(1, u / 0.5))
        fl = 6 * math.sin(u * 1.2)
        for im, x, y, t0, dx, dy in ((self.pack, 380, 1040, 0.5, -260, 0), (self.jar, 810, 1040, 0.9, 260, 0),
                                     (self.cap, 600, 1320, 1.4, 0, -200), (self.mini, 860, 1330, 1.8, 0, -200)):
            q = u - t0
            if q > 0:
                k = ease(q / 0.8)
                put(cv, im, x + dx * (1 - k), y + dy * (1 - k) + (fl if im is self.pack else 0), min(1, q / 0.35))


class S3:
    """Неге TANNUR? — 4 артықшылық."""
    ITEMS = [("🌿", "ТАБИҒИ ҚҰРАМ", "химикатсыз"), ("💧", "ХАЛАЛ", "сапа кепілдігі"),
             ("✨", "СҰЛУЛЫҚ ЖӘНЕ", "сенімділік"), ("💰", "ТАБЫС ӘРІ", "еркіндік")]

    def __init__(self):
        self.title = gtext("НЕГЕ TANNUR?", 100, top=(110, 66, 30), bot=(60, 32, 14))
        self.dv = divider(440)
        self.rows = []
        for ch, a, b in self.ITEMS:
            r = Image.new("RGBA", (860, 210), (0, 0, 0, 0))
            d = ImageDraw.Draw(r)
            d.rounded_rectangle((0, 10, 859, 200), 100, fill=(255, 251, 245, 235), outline=GOLD_L + (255,), width=3)
            r.alpha_composite(icon(ch, 160), (10, 15))
            d.text((210, 70), a, font=ImageFont.truetype(F_SERIF, 60), fill=BROWN, anchor="lm")
            d.text((210, 140), b, font=ImageFont.truetype(F_ITAL, 52), fill=GOLD_D, anchor="lm")
            self.rows.append(r)

    def draw(self, cv, u):
        put(cv, self.title, 540, 300 + 25 * (1 - ease(u / 0.6)), min(1, u / 0.4))
        put(cv, self.dv, 540, 400, min(1, u / 0.5))
        for i, r in enumerate(self.rows):
            q = u - 0.6 - 0.8 * i
            if q > 0:
                put(cv, r, 540 - 120 * (1 - ease(q / 0.6)), 620 + i * 260, min(1, q / 0.35))


class S4:
    """ЖАСАРУ НАБОР · Мега акция · 32 000 ₸ сыйлыққа."""

    def __init__(self):
        self.t1 = gtext("ЖАСАРУ НАБОР", 118)
        self.pill = gold_pill("Мега акция", 84, F_ITAL, emo="✨")
        self.pack = shadowed(cut("pack.png", 360), 22, 0.5)
        self.jar = shadowed(cut("jar.png", 300), 22, 0.5)
        self.cap = shadowed(cut("cap_b.png", 170), 18, 0.5)
        self.mini = shadowed(cut("mini_b.png", 150), 18, 0.5)
        self.l1 = ptext("Жасару наборы", 76, CREAM)
        self.price = gtext("32 000 ₸", 120, F_BLACK)
        st = Image.new("RGBA", (700, 190), (0, 0, 0, 0))
        d = ImageDraw.Draw(st)
        d.rounded_rectangle((0, 0, 699, 189), 40, fill=WHITE + (255,))
        d.rounded_rectangle((12, 12, 687, 177), 32, outline=(176, 30, 86, 255), width=5)
        e = emoji("🎁", 96)
        d.text((300, 97), "СЫЙЛЫҚҚА!", font=ImageFont.truetype(F_BLACK, 74), fill=(176, 30, 86), anchor="mm")
        st.alpha_composite(e, (565, 47))
        self.stamp = st

    def draw(self, cv, u):
        sparkles(cv, u, 26, 5)
        put(cv, self.t1, 540, 300 + 25 * (1 - ease(u / 0.6)), min(1, u / 0.4))
        q = u - 0.4
        if q > 0:
            a, s = appear(q)
            put(cv, self.pill, 540, 440, a, s)
        fl = 6 * math.sin(u * 1.1)
        for im, x, y, t0 in ((self.pack, 380, 820, 0.7), (self.jar, 720, 800, 0.9), (self.cap, 520, 1030, 1.1),
                             (self.mini, 820, 1040, 1.25)):
            q = u - t0
            if q > 0:
                put(cv, im, x, y + 40 * (1 - ease(q / 0.7)) + fl, min(1, q / 0.35))
        q = u - 1.7
        if q > 0:
            put(cv, self.l1, 540, 1260 + 20 * (1 - ease(q / 0.5)), min(1, q / 0.35))
        q = u - 2.0
        if q > 0:
            put(cv, self.price, 540, 1400 + 20 * (1 - ease(q / 0.5)), min(1, q / 0.35))
        q = u - 2.7
        if q > 0:
            a, s = appear(q, 0.55)
            put(cv, self.stamp, 540, 1620, a, 0.6 + 0.4 * ease_back(q / 0.55), -4 * ease(q / 0.55))


class S5:
    """Командаға қосылу үшін — 30 000 ₸ (санауыш) + набор сыйлыққа."""

    def __init__(self):
        self.ic = icon("👥", 200)
        self.t1 = gtext("КОМАНДАҒА", 104, top=(110, 66, 30), bot=(60, 32, 14))
        self.t2 = gtext("ҚОСЫЛУ ҮШІН", 104, top=(110, 66, 30), bot=(60, 32, 14))
        self.f = ImageFont.truetype(F_SERIF, 150)
        self.plus = ptext("+ Жасару наборы (32 000 ₸)", 54, BROWN, F_XB)
        self.gift = gold_pill("сыйлыққа!", 70, F_ITAL, emo="🎁")

    def draw(self, cv, u):
        a, s = appear(u, 0.6)
        put(cv, self.ic, 540, 420, a, s)
        for i, (im, y) in enumerate(((self.t1, 650), (self.t2, 770))):
            q = u - 0.3 - 0.25 * i
            if q > 0:
                put(cv, im, 540, y + 25 * (1 - ease(q / 0.6)), min(1, q / 0.4))
        q = u - 1.0
        if q > 0:
            v = int(round(30000 * ease_io(q / 1.4) / 500) * 500)
            txt = f"{v:,}".replace(",", " ") + " ТГ"
            pill = Image.new("RGBA", (860, 260), (0, 0, 0, 0))
            m = Image.new("L", pill.size, 0)
            ImageDraw.Draw(m).rounded_rectangle((20, 20, 840, 240), 110, fill=255)
            sh = Image.new("RGBA", pill.size, (60, 30, 10, 255))
            sh.putalpha(m.filter(ImageFilter.GaussianBlur(12)).point(lambda x: int(x * 0.4)))
            pill.alpha_composite(sh, (0, 10))
            pill.alpha_composite(grad_fill(m, GOLD_L, GOLD))
            ImageDraw.Draw(pill).text((430, 130), txt, font=self.f, fill=BROWN, anchor="mm")
            a, s = appear(q, 0.6)
            put(cv, pill, 540, 1050, a, s)
        q = u - 2.8
        if q > 0:
            put(cv, self.plus, 540, 1290 + 20 * (1 - ease(q / 0.5)), min(1, q / 0.35))
        q = u - 3.2
        if q > 0:
            a, s = appear(q, 0.55)
            put(cv, self.gift, 540, 1430, a, s)
            sparkles(cv, q, 14, 9, GOLD, min(1, q / 0.6))


class S6:
    """Командада сізді күтеді: 5 пайда."""
    ITEMS = [("🎁", "Табиғи", "өнімдер"), ("🤝", "Пайдалы", "болу"), ("💰", "Табыс", "табу"),
             ("📈", "Өзіңді", "дамыту"), ("🌍", "Еркіндік", "пен уақыт")]
    POS = [(200, 900), (540, 900), (880, 900), (370, 1380), (710, 1380)]

    def __init__(self):
        self.title = gtext("БІЗБЕН БІРГЕ:", 100, top=(110, 66, 30), bot=(60, 32, 14))
        self.dv = divider(440)
        self.cells = []
        for ch, a, b in self.ITEMS:
            c = Image.new("RGBA", (320, 400), (0, 0, 0, 0))
            c.alpha_composite(icon(ch, 210), (45, 0))
            d = ImageDraw.Draw(c)
            d.text((160, 280), a, font=ImageFont.truetype(F_SERIF, 56), fill=BROWN, anchor="mm")
            d.text((160, 345), b, font=ImageFont.truetype(F_ITAL, 50), fill=GOLD_D, anchor="mm")
            self.cells.append(c)

    def draw(self, cv, u):
        put(cv, self.title, 540, 400 + 25 * (1 - ease(u / 0.6)), min(1, u / 0.4))
        put(cv, self.dv, 540, 500, min(1, u / 0.5))
        for i, (c, (x, y)) in enumerate(zip(self.cells, self.POS)):
            q = u - 0.5 - 0.45 * i
            if q > 0:
                a, s = appear(q, 0.55)
                put(cv, c, x, y + 30 * (1 - ease(q / 0.6)), a, s)


class S7:
    def __init__(self):
        self.lg = logo("white", 560)
        self.l1 = ptext("Командаға қосылыңыз!", 92, CREAM, F_ITAL)
        self.pill = gold_pill("Тіркелу үшін бізге жазыңыз", 52, F_XB, emo="💌")

    def draw(self, cv, u):
        sparkles(cv, u, 30, 11)
        put(cv, self.lg, 540, 760, min(1, u / 0.5), 0.92 + 0.08 * ease(u / 0.8))
        q = u - 0.4
        if q > 0:
            put(cv, self.l1, 540, 1080 + 25 * (1 - ease(q / 0.6)), min(1, q / 0.4))
        q = u - 0.9
        if q > 0:
            a, s = appear(q, 0.55)
            put(cv, self.pill, 540, 1260, a, s)


# ------------------------------------------------------------------ рендер
def main():
    scenes = [S1(), S2(), S3(), S4(), S5(), S6(), S7()]

    def scene_img(i, t):
        a, b, kind = SCENES[i]
        cv = (bg_gold(t) if kind == "cream" else md_bg(kind, t)).resize((W, H), Image.BILINEAR)
        if kind == "cream":
            sparkles(cv, t, 16, 1, GOLD_L, 0.8)
        scenes[i].draw(cv, t - a)
        return np.asarray(cv.convert("RGB")).astype(np.float32)

    def compose(t):
        i = max(k for k, s in enumerate(SCENES) if s[0] <= t)
        fr = scene_img(i, t)
        a = SCENES[i][0]
        if i > 0 and t - a < XF:                         # алдыңғы сахнадан жұмсақ ауысу
            k = ease_io((t - a) / XF)
            fr = scene_img(i - 1, t) * (1 - k) + fr * k
        g = min(1.0, t / 0.4) * min(1.0, (TOTAL - t) / 0.6)
        return (fr * g).clip(0, 255).astype(np.uint8)

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            Image.fromarray(compose(float(s))).save(OUT.replace(".mp4", f"_{s}.png"))
        print("done")
        return

    mw, sw = OUT.replace(".mp4", "_mus.wav"), OUT.replace(".mp4", "_sfx.wav")
    M.make_music(TOTAL, cuts=[], drop_at=SCENES[3][0], click_at=TOTAL + 5, sparkles=[], out_wav=mw,
                 music_end=TOTAL - 0.4, sfx_gain=0.3)
    buf = np.zeros(int((TOTAL + 0.5) * M.SR))
    for sc in SCENES[1:]:
        M.add(buf, M.whoosh(0.4, 0.06), sc[0] - 0.25)
    for tm in (1.6, 4.6 + 0.5, 4.6 + 0.9, 4.6 + 1.4, 4.6 + 1.8, 16.0 + 2.7, 21.6 + 3.2, 31.6 + 0.9):
        M.add(buf, M.click(0.14), tm)
    for i in range(4):
        M.add(buf, M.click(0.12), 10.0 + 0.6 + 0.8 * i)
    for i in range(5):
        M.add(buf, M.click(0.12), 27.0 + 0.5 + 0.45 * i)
    for tm in (1.7, 16.4, 21.6 + 2.4, 31.8):
        M.add(buf, M.sparkle(0.06), tm)
    pcm = (np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16)
    with wave.open(sw, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", mw, "-i", sw, "-filter_complex",
                            "[1:a]volume=0.7[m];[2:a]volume=0.8[s];[m][s]amix=inputs=2:normalize=0,"
                            f"afade=t=out:st={TOTAL - 0.8}:d=0.8[a]", "-map", "0:v", "-map", "[a]",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                           stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        enc.stdin.write(compose(fi / FPS).tobytes())
    enc.stdin.close()
    enc.wait()
    for f in (mw, sw):
        os.remove(f)
    print("done")


if __name__ == "__main__":
    main()

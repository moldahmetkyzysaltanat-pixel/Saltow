"""TANNUR — серіктестерге шақыру (2-нұсқа): жайлы, «гармониялы» монтаж + моушн дизайн (1080×1920).

Клиент ескертулері бойынша:
• аппарат (HD Scalp & Skin Analyzer) тек ол туралы айтылған кезде ғана көрсетіледі;
• діріл / жыпылықтау жоқ — видео бір қалыпты, графика жұмсақ ease-анимациямен;
• дауыстағы паузалар алынып, 1.12× тездетілген (vo_fast.wav, ffmpeg silenceremove + atempo);
• видео жоқ жерлерде — таза моушн дизайн (күнтізбе, сағат, кофе, 5 000 ₸ санағыш, логотип).
Қағаз-стикер стилі (ақ жиек) бірінші нұсқадан сақталған.
Қолдануы: python3 tannur_invite.py <media_dir> <out.mp4>
          (c1..c8.mov, n2.mp4, money.jpg, p_prep/p_even/p_dewy/p_spray.jpg, vo_fast.wav)   ONLY=1.0,9.0 — тест кадрлар
"""
import math
import os
import random
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music as M  # noqa: E402

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
VO = 0.3
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK, F_XB, F_BOLD = FD + "InterDisplay-Black.otf", FD + "InterDisplay-ExtraBold.otf", FD + "InterDisplay-Bold.otf"
F_HAND = os.path.join(HERE, "gfx", "Caveat.ttf")
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
RASP = (176, 30, 86)
RASP_L = (236, 92, 146)
WINE = (110, 26, 52)
CREAM = (250, 242, 232)
WHITE = (255, 255, 255)


K = 1.12 / 1.22                 # сөз уақыттары 1.12× нұсқадан алынған; дауыс енді 1.22×


def T(a):
    """Озвучка уақыты (1.12× нұсқа бойынша) → видео уақыты."""
    return a * K + VO


# (басы, соңы, түрі, параметрлер) — түрі: md (моушн дизайн фоны), clip, img
SCENES = [
    (0.0, T(2.20), "md", "wine"),
    (T(2.20), T(6.40), "md", "cream"),
    (T(6.40), T(8.60), "clip", ("n2.mp4", 8.2, 13.4)),
    (T(8.60), T(12.36), "img", "money.jpg"),
    (T(12.36), T(14.62), "imgs", ("p_prep.jpg", "p_even.jpg", "p_dewy.jpg", "p_spray.jpg")),
    (T(14.62), T(16.80), "clip", ("c1.mov", 9.5, 15.5)),
    (T(16.80), T(19.70), "clip", ("c2.mov", 0.0, 9.0)),
    (T(19.70), T(22.55), "clip", ("c3.mov", 9.0, 18.0)),
    (T(22.55), T(26.00), "clip", ("c8.mov", 2.0, 14.0)),
    (T(26.00), T(32.95), "md", "cream"),
    (T(32.95), T(35.9) + 2.2, "md", "wine"),
]
TOTAL = T(35.9) + 2.2
XF = 0.25                      # сахналар арасындағы жұмсақ ауысу


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease_back(t, s=1.6):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


def with_alpha(im, k):
    if k >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    return im


def put(cv, im, x, y, alpha=1.0, scale=1.0, rot=0.0):
    if alpha <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.05:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    cv.alpha_composite(with_alpha(im, alpha), (int(round(x - im.width / 2)), int(round(y - im.height / 2))))


def emoji(ch, size):
    f = ImageFont.truetype(F_EMOJI, 109)
    im = Image.new("RGBA", (180, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    s = size / im.height
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


def paper(im, border=12, shadow=0.45):
    """Қағаз стикер: ақ жиек + жұмсақ көлеңке."""
    p = border + 24
    a = Image.new("L", (im.width + 2 * p, im.height + 2 * p), 0)
    a.paste(im.getchannel("A"), (p, p))
    edge = a.filter(ImageFilter.MaxFilter(2 * border + 1)).filter(ImageFilter.GaussianBlur(1.2))
    out = Image.new("RGBA", a.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", a.size, (40, 12, 22, 255))
    sh.putalpha(edge.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * shadow)))
    out.alpha_composite(sh, (5, 10))
    wb = Image.new("RGBA", a.size, CREAM + (255,))
    wb.putalpha(edge)
    out.alpha_composite(wb)
    out.alpha_composite(im, (p, p))
    return out


def label(txt, size, bg, fg, font=F_BLACK, padx=34, pady=18, r=18, emo=None):
    f = ImageFont.truetype(font, size)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, rr, b = d.textbbox((0, 0), txt, font=f)
    e = emoji(emo, int(size * 1.1)) if emo else None
    ew = e.width + 16 if e else 0
    w, h = rr - l + 2 * padx + ew, b - t + 2 * pady
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, w - 1, h - 1), r, fill=bg + (255,))
    dd.text((padx - l, pady - t), txt, font=f, fill=fg + (255,))
    if e:
        im.alpha_composite(e, (w - padx - e.width + 4, (h - e.height) // 2))
    return im


def text(txt, size, fg, font=F_BLACK):
    f = ImageFont.truetype(font, size)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, rr, b = d.textbbox((0, 0), txt, font=f)
    im = Image.new("RGBA", (rr - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), txt, font=f, fill=fg + (255,))
    return im


def logo(kind, width):
    lg = Image.open(os.path.join(HERE, "gfx", f"tannur_logo_{kind}.png"))
    return lg.resize((width, int(lg.height * width / lg.width)), Image.LANCZOS)


class Sticker:
    """Жұмсақ «поп» (ease-back), сосын тыныш тұрады; соңында жұмсақ сөнеді."""

    def __init__(self, im, t0, t1, x, y, rot=0.0, side=0, float_amp=4):
        self.im, self.t0, self.t1, self.x, self.y, self.rot, self.side = im, t0, t1, x, y, rot, side
        self.fa = float_amp

    def draw(self, cv, t):
        if not (self.t0 <= t < self.t1 + 0.25):
            return
        u = t - self.t0
        k = ease_back(u / 0.45)
        out = ease((t - self.t1) / 0.25)
        x = self.x + self.side * 120 * (1 - ease(u / 0.45))
        y = self.y + self.fa * math.sin(u * 1.6)
        put(cv, self.im, x, y, min(1, u / 0.15) * (1 - out), max(0.01, 0.6 + 0.4 * k) * (1 - 0.1 * out),
            self.rot * ease(u / 0.45))


# ------------------------------------------------------------------ моушн-дизайн фондары
def md_bg(kind, t):
    """Тыныш фон: градиент + баяу жылжитын жұмсақ дақтар (жыпылықтаусыз)."""
    if kind == "wine":
        c0, c1, blob = np.array(WINE, np.float32), np.array((70, 14, 32), np.float32), np.array(RASP, np.float32)
    else:
        c0, c1, blob = np.array(CREAM, np.float32), np.array((240, 222, 205), np.float32), np.array((247, 200, 214),
                                                                                                     np.float32)
    yy, xx = BG_GRID
    g = (yy / H)[..., None]
    a = c0 * (1 - g) + c1 * g
    for i, (bx, by, r, sp) in enumerate(((0.2, 0.25, 520, 0.11), (0.85, 0.7, 600, 0.08), (0.5, 0.95, 480, 0.13))):
        cx = W * bx + 90 * math.sin(t * sp * 6 + i)
        cy = H * by + 70 * math.cos(t * sp * 5 + i)
        m = np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))[..., None] * 0.45
        a = a * (1 - m) + blob * m
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")


BG_GRID = tuple(np.mgrid[0:H:4, 0:W:4].astype(np.float32))   # фон 1/4 ажыратымдылықта есептеледі


# ------------------------------------------------------------------ моушн сахналар
class Greeting:
    def __init__(self):
        self.lg = logo("white", 620)
        self.l1 = text("Құрметті", 96, CREAM, F_HAND)
        self.l2 = text("серіктестеріміз!", 104, WHITE)

    def draw(self, cv, t):
        a, b = 0.0, T(2.2) + 0.2
        if t > b:
            return
        u = t - 0.1
        rays = ImageDraw.Draw(cv, "RGBA")
        for i in range(14):                         # баяу айналатын сәулелер
            ang = i * math.pi / 7 + t * 0.15
            r0, r1 = 300, 300 + 160 * ease(u / 0.8)
            rays.line([(540 + r0 * math.cos(ang), 640 + r0 * math.sin(ang)),
                       (540 + r1 * math.cos(ang), 640 + r1 * math.sin(ang))], fill=(255, 255, 255, 30), width=10)
        put(cv, self.lg, 540, 640, min(1, u / 0.3), 0.85 + 0.15 * ease_back(u / 0.6))
        u2 = t - T(0.0)
        put(cv, self.l1, 540, 1180 + 20 * (1 - ease(u2 / 0.4)), min(1, u2 / 0.3))
        u3 = t - T(1.26)
        if u3 > 0:
            put(cv, self.l2, 540, 1310 + 30 * (1 - ease(u3 / 0.4)), min(1, u3 / 0.25), 0.9 + 0.1 * ease_back(u3 / 0.4))


class DateCard:
    def __init__(self):
        c = Image.new("RGBA", (560, 600), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, 559, 599), 44, fill=WHITE + (255,))
        d.rounded_rectangle((0, 0, 559, 150), 44, fill=RASP + (255,))
        d.rectangle((0, 100, 559, 150), fill=RASP + (255,))
        for x in (140, 420):
            d.rounded_rectangle((x - 16, -30, x + 16, 40), 14, fill=WINE + (255,))
        d.text((280, 90), "КҮНІ", font=ImageFont.truetype(F_BLACK, 56), fill=WHITE + (255,), anchor="mm")
        d.text((280, 360), "18", font=ImageFont.truetype(F_BLACK, 290), fill=WINE + (255,), anchor="mm")
        d.text((280, 540), "-і", font=ImageFont.truetype(F_XB, 60), fill=RASP + (255,), anchor="mm")
        self.card = paper(c, 10)
        self.inv = paper(label("таңғы асқа шақырамыз", 60, WINE, WHITE, F_XB, emo="☕"))
        self.fc = ImageFont.truetype(F_BLACK, 92)

    def clock(self, t, k):
        sz = 300
        im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((6, 6, sz - 6, sz - 6), fill=WHITE + (255,), outline=RASP + (255,), width=14)
        for i in range(12):
            a = i * math.pi / 6
            d.line([(150 + 112 * math.cos(a), 150 + 112 * math.sin(a)), (150 + 126 * math.cos(a),
                                                                            150 + 126 * math.sin(a))],
                   fill=WINE + (255,), width=6)
        # тілдер 9:00-ге қарай жұмсақ айналады
        hr = -math.pi / 2 + (9 / 12) * 2 * math.pi + (1 - k) * 2.5
        mn = -math.pi / 2 + (1 - k) * 12
        d.line([(150, 150), (150 + 70 * math.cos(hr), 150 + 70 * math.sin(hr))], fill=WINE + (255,), width=14)
        d.line([(150, 150), (150 + 105 * math.cos(mn), 150 + 105 * math.sin(mn))], fill=RASP + (255,), width=9)
        d.ellipse((136, 136, 164, 164), fill=WINE + (255,))
        return paper(im, 8)

    def draw(self, cv, t):
        a, b = T(2.2), T(6.4)
        if not (a - 0.1 <= t < b + 0.2):
            return
        u = t - T(2.74)
        if u > -0.3:
            put(cv, self.card, 540, 620 - 160 * (1 - ease(u / 0.5)), min(1, (u + 0.3) / 0.3), 1.0,
                -4 * ease(u / 0.6))
        u = t - T(3.64)
        if u > 0:
            k = ease_io(u / 1.0)
            put(cv, self.clock(t, k), 330, 1090, min(1, u / 0.2), 0.7 + 0.3 * ease_back(u / 0.5))
            put(cv, paper(text("09:00", 120, WINE)), 730, 1090, min(1, (u - 0.15) / 0.25),
                0.8 + 0.2 * ease_back((u - 0.15) / 0.5))
        u = t - T(4.52)
        if u > 0:
            put(cv, self.inv, 540, 1400 + 40 * (1 - ease(u / 0.45)), min(1, u / 0.2))
            d = ImageDraw.Draw(cv, "RGBA")       # кофе буы — баяу толқын
            for j in range(3):
                x0 = 860 + j * 26
                pts = [(x0 + 10 * math.sin(v / 14 + t * 3 + j), 1340 - v) for v in range(0, int(90 * ease(u / 0.6)), 6)]
                if len(pts) > 1:
                    d.line(pts, fill=(255, 255, 255, 170), width=6)


class Breakfast:
    def __init__(self):
        self.title = paper(label("ТАҢҒЫ АС", 120, RASP, WHITE, r=26))
        self.sub = paper(label("өз есебіңізден", 66, WHITE, WINE, F_XB))
        self.croi, self.cof = emoji("🥐", 190), emoji("☕", 180)
        self.fnum = ImageFont.truetype(F_BLACK, 210)
        self.bring = paper(label("ала келсеңіз болды", 54, WINE, WHITE, F_XB, emo="👛"))

    def draw(self, cv, t):
        a, b = T(26.0), T(32.95)
        if not (a - 0.1 <= t < b + 0.2):
            return
        u = t - a
        put(cv, self.title, 540, 420 - 80 * (1 - ease(u / 0.5)), min(1, u / 0.25), 0.9 + 0.1 * ease_back(u / 0.5), -2)
        put(cv, self.croi, 240, 640 + 12 * math.sin(u * 1.8), min(1, (u - 0.2) / 0.3), max(0.01, ease_back((u - 0.2)
                                                                                                             / 0.5)),
            -10 + 4 * math.sin(u * 1.3))
        put(cv, self.cof, 840, 640 + 12 * math.cos(u * 1.8), min(1, (u - 0.35) / 0.3),
            max(0.01, ease_back((u - 0.35) / 0.5)), 8)
        u2 = t - T(26.94)
        if u2 > 0:
            put(cv, self.sub, 540, 860, min(1, u2 / 0.25), 0.85 + 0.15 * ease_back(u2 / 0.45))
        u3 = t - T(29.96)
        if u3 > 0:
            v = int(round(5500 * ease_io(u3 / 0.9) / 50) * 50)
            s = f"{v:,}".replace(",", " ") + " ₸"
            im = text(s, 200, WINE)
            put(cv, paper(im, 12), 540, 1130, min(1, u3 / 0.2), 0.85 + 0.15 * ease_back(u3 / 0.5))
        u4 = t - T(30.68)
        if u4 > 0:
            put(cv, self.bring, 540, 1380 + 40 * (1 - ease(u4 / 0.45)), min(1, u4 / 0.2))


class Final:
    def __init__(self):
        self.mk = paper(label("МАСТЕР-КЛАСС", 100, WHITE, WINE, r=24))
        st = Image.new("RGBA", (560, 230), (0, 0, 0, 0))
        d = ImageDraw.Draw(st)
        d.rounded_rectangle((6, 6, 553, 223), 36, outline=RASP_L + (255,), width=14, fill=RASP + (255,))
        d.text((280, 115), "ТЕГІН", font=ImageFont.truetype(F_BLACK, 140), fill=WHITE + (255,), anchor="mm")
        self.stamp = paper(st, 10)
        self.wait = text("Сізді күтеміз!", 130, CREAM, F_HAND)
        self.heart = emoji("💜", 110)
        self.lg = logo("white", 520)
        rnd = random.Random(5)
        self.conf = [(rnd.uniform(60, 1020), rnd.uniform(-200, 0), rnd.uniform(120, 220), rnd.uniform(0, 6),
                      rnd.choice([RASP_L, CREAM, (255, 200, 120)])) for _ in range(40)]

    def draw(self, cv, t):
        a = T(32.95)
        if t < a - 0.1:
            return
        u = t - a
        d = ImageDraw.Draw(cv, "RGBA")
        for x, y0, sp, ph, col in self.conf:              # баяу түсетін конфетти
            y = y0 + sp * u
            if 0 < y < H:
                xx = x + 30 * math.sin(u * 1.5 + ph)
                ang = u * 2 + ph
                dx, dy = 14 * math.cos(ang), 7 * math.sin(ang)
                d.polygon([(xx - dx, y - dy), (xx + dy, y - dx), (xx + dx, y + dy), (xx - dy, y + dx)],
                          fill=col + (int(220 * min(1, u / 0.4)),))
        put(cv, self.mk, 540, 470 - 60 * (1 - ease(u / 0.45)), min(1, u / 0.25), 0.9 + 0.1 * ease_back(u / 0.45), -2)
        u2 = t - T(33.88)
        if u2 > 0:
            put(cv, self.stamp, 540, 700, min(1, u2 / 0.15), 1.6 - 0.6 * ease(u2 / 0.35), 4 * ease(u2 / 0.35))
        u3 = t - T(34.74)
        if u3 > 0:
            put(cv, self.wait, 500, 1010 + 30 * (1 - ease(u3 / 0.45)), min(1, u3 / 0.3))
            put(cv, self.heart, 930, 1010 + 8 * math.sin(u3 * 3), min(1, u3 / 0.3), max(0.01, ease_back(u3 / 0.5, 2.4)))
        u4 = t - T(35.4)
        if u4 > 0:
            put(cv, self.lg, 540, 1390, min(1, u4 / 0.4), 0.9 + 0.1 * ease(u4 / 0.6))


def video_overlays():
    """Видео сахналарының үстіндегі стикерлер (жұмсақ, тыныш)."""
    S = []
    # Таннұрмен табыс
    S += [Sticker(paper(label("Таннұрмен", 76, WHITE, WINE, F_XB)), T(7.24), T(12.25), 540, 260, -2, -1),
          Sticker(paper(label("200–500", 150, RASP, WHITE, r=26)), T(8.68), T(12.3), 540, 420, -2),
          Sticker(paper(label("мың ₸", 92, WHITE, RASP, r=22)), T(10.38), T(12.3), 760, 585, 3, 1),
          Sticker(paper(label("таза маржа", 66, WINE, WHITE, F_XB, emo="💰")), T(11.46), T(12.3), 540, 1600, -2, -1),
          Sticker(paper(label("табыс табу жолын бөлісеміз", 50, WHITE, WINE, F_XB)), T(12.40), T(14.6), 540, 200,
                  1)]
    # Аппарат
    stamp = Image.new("RGBA", (760, 300), (0, 0, 0, 0))
    ds = ImageDraw.Draw(stamp)
    ds.rounded_rectangle((6, 6, 753, 293), 34, outline=RASP + (255,), width=14, fill=(255, 255, 255, 240))
    ds.text((380, 105), "ТЕГІН", font=ImageFont.truetype(F_BLACK, 110), fill=RASP + (255,), anchor="mm")
    ds.text((380, 220), "ДИАГНОСТИКА", font=ImageFont.truetype(F_BLACK, 76), fill=WINE + (255,), anchor="mm")
    S += [Sticker(paper(label("ОСЫ АППАРАТПЕН", 72, WHITE, WINE)), T(14.70), T(19.6), 540, 330, -2, -1),
          Sticker(paper(label("шаш құрылымын көресіз", 56, RASP, WHITE, F_XB, emo="🔍")), T(16.88), T(20.4), 540, 480,
                  2, 1),
          Sticker(paper(stamp, 8), T(20.46), T(26.0), 540, 430, -4),
          Sticker(paper(label("+ бет терісі де", 64, RASP, WHITE, F_XB, emo="✨")), T(22.96), T(26.0), 560, 670, 3, 1)]
    return S


# ------------------------------------------------------------------ видео көздері
class ClipReader:
    def __init__(self, name, a, b, dur):
        speed = (b - a) / dur
        vf = (f"trim=start={a}:end={b},setpts=(PTS-STARTPTS)/{speed:.4f},fps={FPS},"
              f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},unsharp=5:5:0.5")
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{SRC}/{name}", "-an", "-vf", vf, "-f", "rawvideo",
                                   "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        raw = self.p.stdout.read(W * H * 3)
        if len(raw) == W * H * 3:
            self.last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        return self.last


class Collage:
    """Өнім суреттері: кремді фонда 2×2 коллаж, карточкалар кезекпен жұмсақ шығады."""
    POS = [(300, 640, -4), (790, 600, 3), (300, 1290, 3), (790, 1260, -3)]

    def __init__(self, files, a, b):
        self.a, self.b = a, b
        self.cards = []
        for f in files:
            im = Image.open(f"{SRC}/{f}").convert("RGB")
            s = min(470 / im.width, 640 / im.height)
            c = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            m = Image.new("L", c.size, 0)
            ImageDraw.Draw(m).rounded_rectangle((0, 0, c.width - 1, c.height - 1), 28, fill=255)
            c = c.convert("RGBA")
            c.putalpha(m)
            self.cards.append(paper(c, 9, 0.5))

    def frame(self, t):
        cv = md_bg("cream", t).resize((W, H), Image.BILINEAR)
        u = t - self.a
        for i, (card, (x, y, rot)) in enumerate(zip(self.cards, self.POS)):
            q = u - 0.1 - i * 0.22
            if q <= 0:
                continue
            k = ease(q / 0.45)
            put(cv, card, x, y + 90 * (1 - k), min(1, q / 0.2), (0.85 + 0.15 * ease_back(q / 0.45)) * (1 + 0.012 * u),
                rot * k)
        return np.asarray(cv.convert("RGB"))


class KenBurns:
    """Бір сурет: баяу жақындау."""

    def __init__(self, f, a, b):
        im = Image.open(f"{SRC}/{f}").convert("RGB")
        s = max(W / im.width, H / im.height) * 1.12
        self.im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        self.a, self.b = a, b

    def frame(self, t):
        k = ease_io((t - self.a) / (self.b - self.a))
        z = 1.0 + 0.10 * k
        cw, ch = self.im.width / 1.12 / z * 1.0, self.im.height / 1.12 / z
        cw, ch = min(cw, self.im.width), min(ch, self.im.height)
        x0 = (self.im.width - cw) / 2
        y0 = (self.im.height - ch) * (0.55 - 0.1 * k)
        return np.asarray(self.im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch)))


def sfx_track(path, els):
    buf = np.zeros(int((TOTAL + 0.5) * M.SR))
    for e in els:
        if isinstance(e, Sticker):
            M.add(buf, M.click(0.16), e.t0)
    for tm in (T(2.74), T(3.64), T(20.46), T(29.96), T(33.88)):
        M.add(buf, M.click(0.24), tm)
        M.add(buf, M.sparkle(0.05), tm + 0.03)
    for s in SCENES[1:]:
        M.add(buf, M.whoosh(0.4, 0.07), s[0] - 0.25)
    M.add(buf, M.sparkle(0.07), T(35.4))
    pcm = (np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())


def main():
    md_scenes = {0: Greeting(), 1: DateCard(), 9: Breakfast(), 10: Final()}
    stickers = video_overlays()
    yy = np.linspace(0, 1, H)[:, None, None]
    vgrad = (1 - 0.30 * np.clip((0.30 - yy) / 0.30, 0, 1)).astype(np.float32)
    readers, carousels = {}, {}

    def scene_frame(si, t):
        a, b, kind, arg = SCENES[si]
        if kind == "md":
            cv = md_bg(arg, t).resize((W, H), Image.BILINEAR)
            md_scenes[si].draw(cv, t)
            return np.asarray(cv.convert("RGB"))
        if kind in ("imgs", "img"):
            if si not in carousels:
                carousels[si] = Collage(arg, a, b) if kind == "imgs" else KenBurns(arg, a, b)
            return carousels[si].frame(t)
        if si not in readers:
            readers[si] = ClipReader(arg[0], arg[1], arg[2], b - a + XF + 0.1)
        fr = readers[si].next().astype(np.float32) / 255
        fr = (0.5 + (fr - 0.5) * 1.04) * vgrad
        return (fr.clip(0, 1) * 255).astype(np.uint8)

    def compose(t):
        si = max(i for i, s in enumerate(SCENES) if s[0] <= t) if t >= 0 else 0
        fr = scene_frame(si, t).astype(np.float32)
        # жұмсақ ауысу: алдыңғы сахнаның соңғы кадры бірте-бірте сөнеді
        a = SCENES[si][0]
        if si > 0 and t - a < XF and prev.get("fr") is not None and prev.get("si") == si - 1:
            k = ease_io((t - a) / XF)
            fr = prev["fr"] * (1 - k) + fr * k
        else:
            prev["fr"], prev["si"] = None, None
        if si + 1 < len(SCENES) and SCENES[si + 1][0] - t <= 1 / FPS + 1e-6:
            prev["fr"], prev["si"] = fr.copy(), si
        cv = Image.fromarray(fr.clip(0, 255).astype(np.uint8)).convert("RGBA")
        for s in stickers:
            s.draw(cv, t)
        g = min(1.0, t / 0.3) * min(1.0, (TOTAL - t) / 0.4)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * g).astype(np.uint8)

    prev = {}
    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            t = float(s)
            si = max(i for i, sc in enumerate(SCENES) if sc[0] <= t)
            if SCENES[si][2] == "clip":      # тест: клипті сол уақытқа дейін айналдыру
                readers.pop(si, None)
                rd = ClipReader(SCENES[si][3][0], SCENES[si][3][1], SCENES[si][3][2],
                                SCENES[si][1] - SCENES[si][0] + XF + 0.1)
                for _ in range(int((t - SCENES[si][0]) * FPS) + 1):
                    rd.next()
                readers[si] = rd
                readers[si].next = (lambda r=rd: r.last)
            Image.fromarray(compose(t)).save(OUT.replace(".mp4", f"_{s}.png"))
            readers.clear()
        print("done")
        return

    mw, sw = OUT.replace(".mp4", "_mus.wav"), OUT.replace(".mp4", "_sfx.wav")
    M.make_music(TOTAL, cuts=[], drop_at=T(32.95), click_at=TOTAL + 5, sparkles=[], out_wav=mw,
                 music_end=TOTAL - 0.5, sfx_gain=0.3)
    sfx_track(sw, stickers)
    vo_end = T(35.9)
    duck = f"volume='if(lt(t,{VO - 0.1}),0.5,if(lt(t,{vo_end}),0.14,0.45))':eval=frame"
    af = (f"[1:a]adelay={int(VO * 1000)}|{int(VO * 1000)},volume=1.15[v];[2:a]{duck}[m];[3:a]volume=0.8[s];"
          f"[v][m][s]amix=inputs=3:duration=longest:normalize=0,afade=t=out:st={TOTAL - 0.7}:d=0.7[a]")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", f"{SRC}/vo_fast.wav", "-i", mw, "-i", sw,
                            "-filter_complex", af, "-map", "0:v", "-map", "[a]",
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

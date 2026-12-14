"""TANNUR 9-A — шаш күтімі, TikTok рилсі (1080×1920).

• бастапқы видеоға жазылған ақ жазу (Майлы шаш / Шешім / Результат) кадрдан өшіріледі (inpaint);
• орнына — 3 қадамдық трекер (малиновый белсенді таблетка);
• TikTok-стиль субтитр: малиновый мәтін + ақ контур, сөзбе-сөз «поп»;
• клиенттің логотипі (gfx/tannur_logo_*.png) — интро-поп, тұрақты белгі, соңғы карточка;
• дыбыс — бастапқы видеодағы музыка.
Қолдануы: python3 tannur_tt.py <src.mp4> <out.mp4>    ONLY=1.0,3.0 — тест кадрлар
"""
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
SRC_END = 11.27                 # бастапқы видео осы жерде бітеді
TOTAL = 13.0
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK, F_XB, F_BOLD, F_SEMI = (FD + "InterDisplay-Black.otf", FD + "InterDisplay-ExtraBold.otf",
                                 FD + "InterDisplay-Bold.otf", FD + "InterDisplay-SemiBold.otf")
WINE = (110, 26, 52)            # логотип түсі
RASP = (176, 30, 86)            # малиновый — субтитр, белсенді элементтер
RASP_L = (236, 92, 146)
CREAM = (238, 228, 214)

STEPS = [("Майлы шаш", 0.0), ("Шешім", 1.7), ("Результат", 7.1)]
CAPTIONS = [  # (басы, соңы, мәтін) — кадр ауысуларына сай
    (0.15, 1.65, "Шашым тез майланатын еді…"),
    (1.75, 2.45, "Шешімін таптым!"),
    (2.55, 3.35, "TANNUR 9-A шампуні"),
    (3.45, 5.25, "Көбігі мол, жұмсақ тазартады"),
    (5.38, 6.15, "Соңынан — 9-A күтімі"),
    (6.25, 7.02, "Жақсылап шаямыз"),
    (7.25, 11.1, "Нәтижесі — таза әрі жеңіл шаш"),
]
CHIPS = [("Таза", 8.0), ("Жеңіл", 8.45), ("Жылтыр", 8.9)]   # нәтиже белгілері


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.8):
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


def put(cv, im, x, y, alpha=1.0, blur=0.0, scale=1.0, rot=0.0):
    if alpha <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        w, h = im.size
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        im = im.resize((nw, nh), Image.BICUBIC)
        x, y = x + (w - nw) / 2, y + (h - nh) / 2
    if abs(rot) > 0.05:
        w, h = im.size
        im = im.rotate(rot, Image.BICUBIC, expand=True)
        x, y = x - (im.width - w) / 2, y - (im.height - h) / 2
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


def glass(cv, box, r, k, tint=0.16, active=0.0):
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    if k <= 0.01 or w < 4:
        return
    a = np.asarray(cv.crop((x0, y0, x1, y1)).convert("RGB").filter(ImageFilter.GaussianBlur(24))).astype(np.float32)
    a = a * 0.70 + 255 * tint
    if active > 0:
        a = a * (1 - 0.92 * active) + np.array(RASP, np.float32) * 0.92 * active
    pane = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    pane.putalpha(rounded(w, h, r).point(lambda v: int(v * k)))
    cv.alpha_composite(pane, (x0, y0))
    bd = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(bd).rounded_rectangle((1, 1, w - 2, h - 2), r, outline=(255, 255, 255, int(150 * k)), width=2)
    cv.alpha_composite(bd, (x0, y0))


def text_sprite(txt, f, fill=(255, 255, 255), pad=24, stroke=0, stroke_fill=(255, 255, 255), shadow=0.0):
    asc, desc = f.getmetrics()
    w = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f)) + 2 * pad + 4
    size = (w, asc + desc + 2 * pad)
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    if shadow:
        m = Image.new("L", size, 0)
        ImageDraw.Draw(m).text((pad, pad + 6), txt, font=f, fill=255, stroke_width=stroke)
        sh = Image.new("RGBA", size, (40, 0, 16, 255))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * shadow)))
        im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    d.text((pad, pad), txt, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=stroke_fill + (255,))
    return im


# ------------------------------------------------------------------ бастапқы жазуды өшіру
def remove_burned_text(fr):
    """Ақ жазу аймағында (y≈360–440) ақ пикселдерді табып, OpenCV inpaint-пен өшіру."""
    y0, y1, x0, x1 = 330, 470, 250, 830
    roi = fr[y0:y1, x0:x1]
    m = (roi.min(2) > 228).astype(np.uint8) * 255
    # эмодзи (Результат😍) — сары/қызыл дөңгелек: жазудың оң жағындағы қанық пикселдер
    hsv = cv2.cvtColor(roi, cv2.COLOR_RGB2HSV)
    emo = ((hsv[..., 1] > 120) & (hsv[..., 2] > 120)).astype(np.uint8) * 255
    m = cv2.dilate(np.maximum(m, emo), np.ones((7, 7), np.uint8))
    if m.sum() == 0:
        return fr
    out = fr.copy()
    out[y0:y1, x0:x1] = cv2.inpaint(np.ascontiguousarray(roi), m, 9, cv2.INPAINT_TELEA)
    return out


# ------------------------------------------------------------------ графика
class LogoFX:
    def __init__(self):
        self.wine = Image.open(os.path.join(HERE, "gfx", "tannur_logo_wine.png"))
        self.white = Image.open(os.path.join(HERE, "gfx", "tannur_logo_white.png"))
        self.split = int(self.wine.height * 0.44)      # сәулелер / мәтін шекарасы

    def anim(self, src, w, t):
        """t 0..1: сәулелер ортадан ашылады, әріптер солдан оңға blur-wipe."""
        s = w / src.width
        im = src.resize((int(src.width * s), int(src.height * s)), Image.LANCZOS)
        sp = int(self.split * s)
        out = Image.new("RGBA", im.size, (0, 0, 0, 0))
        rays, txt = im.crop((0, 0, im.width, sp)), im.crop((0, sp, im.width, im.height))
        # сәулелер — радиал маска (ортаңғы төменгі нүктеден бұрышпен ашылады)
        q = ease((t - 0.0) / 0.45)
        if q > 0:
            m = Image.new("L", rays.size, 0)
            cx, cy = rays.width / 2, rays.height * 1.05
            ang = 92 * q
            ImageDraw.Draw(m).pieslice((cx - 2000, cy - 2000, cx + 2000, cy + 2000), 270 - ang, 270 + ang, fill=255)
            rays = rays.copy()
            rays.putalpha(Image.fromarray(np.minimum(np.asarray(rays.getchannel("A")), np.asarray(m))))
            put(out, rays, 0, (1 - q) * 20, q)
        q = ease((t - 0.25) / 0.55)
        if q > 0:
            m = Image.new("L", txt.size, 0)
            xr = txt.width * q
            ImageDraw.Draw(m).rectangle((0, 0, xr, txt.height), fill=255)
            m = m.filter(ImageFilter.GaussianBlur(18))
            txt = txt.copy()
            txt.putalpha(Image.fromarray((np.asarray(txt.getchannel("A")).astype(np.float32) *
                                          np.asarray(m) / 255).astype(np.uint8)))
            out.alpha_composite(txt, (0, sp))
        return out


class Tracker:
    """Жоғарыда 3 қадам: Майлы шаш → Шешім → Результат. Белсендісі малиновый, жарқырайды."""
    Y, PH = 352, 92

    def __init__(self):
        f = ImageFont.truetype(F_BOLD, 40)
        self.spr = [text_sprite(s, f, pad=0) for s, _ in STEPS]
        gap = 22
        self.ws = [s.width + 64 for s in self.spr]
        tot = sum(self.ws) + gap * (len(self.ws) - 1)
        x = (W - tot) / 2
        self.xs = []
        for w in self.ws:
            self.xs.append(x)
            x += w + gap

    def draw(self, cv, t):
        k = ease((t - 0.05) / 0.4)
        out = ease((SRC_END - t) / 0.3)
        for i, ((_, ts), sp, x, w) in enumerate(zip(STEPS, self.spr, self.xs, self.ws)):
            ki = ease_back((t - 0.05 - i * 0.08) / 0.45) * out
            if ki <= 0.01:
                continue
            nxt = STEPS[i + 1][1] if i + 1 < len(STEPS) else 99
            act = ease((t - ts) / 0.25) * (1 - ease((t - nxt) / 0.25))
            sc = 0.92 + 0.08 * min(ki, 1.1) + 0.06 * act
            bw, bh = w * sc, self.PH * sc
            bx, by = x + (w - bw) / 2, self.Y + (self.PH - bh) / 2
            if act > 0.05:
                g = Image.new("RGBA", (int(bw) + 120, int(bh) + 120), (0, 0, 0, 0))
                ImageDraw.Draw(g).rounded_rectangle((60, 60, 60 + bw, 60 + bh), bh / 2, fill=RASP + (int(170 * act),))
                cv.alpha_composite(g.filter(ImageFilter.GaussianBlur(20)), (int(bx - 60), int(by - 60)))
            glass(cv, (bx, by, bx + bw, by + bh), int(bh / 2), min(k, 1) * out, tint=0.45, active=act)
            col_k = 0.65 + 0.35 * act
            s = sp if act > 0.5 else text_sprite(STEPS[i][0], ImageFont.truetype(F_BOLD, 40), fill=WINE, pad=0)
            put(cv, s, bx + (bw - s.width) / 2, by + (bh - s.height) / 2 - 3, min(ki, 1) * col_k if act <= 0.5 else
                min(ki, 1), 0, sc)
        # қадамдар арасындағы жебе-нүктелер
        d = ImageDraw.Draw(cv, "RGBA")
        for i in range(len(STEPS) - 1):
            xa = self.xs[i] + self.ws[i] + 11
            d.ellipse((xa - 5, self.Y + self.PH / 2 - 5, xa + 5, self.Y + self.PH / 2 + 5),
                      fill=(255, 255, 255, int(220 * k * out)))


class Captions:
    """TikTok-стиль: малиновый мәтін + қалың ақ контур, сөз-сөзімен «поп» (scale 1.3→1)."""
    SIZE, LH, MAXW, Y = 74, 92, W * 0.84, 1150

    def __init__(self):
        self.f = ImageFont.truetype(F_BLACK, self.SIZE)
        self.items = []
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        sp = d0.textlength(" ", font=self.f)
        for a, b, txt in CAPTIONS:
            ws = txt.split()
            lines, cur, cw = [], [], 0
            for w in ws:
                ww = d0.textlength(w, font=self.f) + 16
                if cur and cw + sp + ww > self.MAXW:
                    lines.append((cur, cw))
                    cur, cw = [], 0
                cur.append((w, ww))
                cw += (sp if cw else 0) + ww
            lines.append((cur, cw))
            n = len(ws)
            span = min(0.12 * n + 0.1, (b - a) * 0.6)
            spr, i = [], 0
            for li, (ln, lw) in enumerate(lines):
                x = (W - lw) / 2
                for w, ww in ln:
                    im = text_sprite(w, self.f, fill=RASP, pad=26, stroke=8, stroke_fill=(255, 255, 255), shadow=0.55)
                    spr.append((a + span * i / max(n, 1), im, x - 26, li * self.LH - 26))
                    x += ww + sp
                    i += 1
            self.items.append((a, b, spr))

    def draw(self, cv, t):
        for a, b, spr in self.items:
            if not (a - 0.02 <= t <= b + 0.12):
                continue
            out = ease((b + 0.12 - t) / 0.14)
            for tw, im, x, y in spr:
                k = (t - tw) / 0.22
                if k <= 0:
                    continue
                sc = 1.32 - 0.32 * ease_back(k, 2.2)
                put(cv, im, x, self.Y + y, min(ease(k * 1.6), 1) * out, 0, sc)


class Sticker:
    """Өнім белгісі: «9-A» — бөтелкенің жанында қисық стикер, bounce-пен шығады."""

    def __init__(self):
        self.f = ImageFont.truetype(F_BLACK, 64)
        self.f2 = ImageFont.truetype(F_BOLD, 30)

    def card(self, big, small):
        a = text_sprite(big, self.f, pad=0)
        b = text_sprite(small, self.f2, fill=(255, 236, 244), pad=0)
        w, h = max(a.width, b.width) + 64, a.height + b.height + 46
        im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0))
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((20, 28, 20 + w, 28 + h), 28, fill=(40, 0, 16, 120))
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((20, 20, 20 + w, 20 + h), 28, fill=RASP + (255,), outline=(255, 255, 255, 255), width=5)
        im.alpha_composite(a, (20 + (w - a.width) // 2, 36))
        im.alpha_composite(b, (20 + (w - b.width) // 2, 40 + a.height + 8))
        return im

    def draw(self, cv, t):
        for big, small, a, b, x, y, rot in (("9-A", "шампунь", 2.6, 3.35, 640, 600, -8),
                                            ("9-A", "күтім", 5.42, 6.15, 640, 640, 7)):
            if a <= t <= b:
                k = ease_back((t - a) / 0.35, 2.4)
                out = ease((b - t) / 0.15)
                c = self.card(big, small)
                put(cv, c, x, y, min(1, ease((t - a) / 0.15)) * out, 0, 0.4 + 0.6 * k, rot * (2 - k))


class Chips:
    """Нәтиже: «✓ Таза / Жеңіл / Жылтыр» — оң жақтан ұшып шығады."""

    def __init__(self):
        self.f = ImageFont.truetype(F_XB, 44)

    def draw(self, cv, t):
        out = ease((SRC_END - t) / 0.3)
        for i, (txt, ta) in enumerate(CHIPS):
            k = ease_back((t - ta) / 0.45)
            if k <= 0.01:
                continue
            sp = text_sprite(txt, self.f, fill=WINE, pad=0)
            h = 92
            w = sp.width + h + 40
            x = 70 + (1 - min(k, 1)) * -260
            y = 620 + i * (h + 22)
            kk = min(ease((t - ta) / 0.25), 1) * out
            glass(cv, (x, y, x + w, y + h), h // 2, kk, tint=0.55)
            d = ImageDraw.Draw(cv, "RGBA")
            cx, cy = x + h / 2, y + h / 2
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30), fill=RASP + (int(255 * kk),))
            d.line([(cx - 13, cy + 1), (cx - 3, cy + 11), (cx + 15, cy - 11)], fill=(255, 255, 255, int(255 * kk)),
                   width=6, joint="curve")
            put(cv, sp, x + h + 8, y + (h - sp.height) / 2 - 4, kk)


class Sparkles:
    """Нәтиже сәтіндегі жұлдызшалар (ақ + малиновый)."""

    def __init__(self, seed=4):
        r = np.random.default_rng(seed)
        self.p = [(r.uniform(0.15, 0.85) * W, r.uniform(0.25, 0.6) * H, r.uniform(0, 1.2), r.uniform(18, 38))
                  for _ in range(14)]

    def draw(self, cv, t):
        lt = t - 7.15
        if lt < 0 or lt > 2.4:
            return
        d = ImageDraw.Draw(cv, "RGBA")
        for x, y, ph, s in self.p:
            q = (lt - ph * 0.5) / 0.7
            if not 0 < q < 1:
                continue
            a = math.sin(math.pi * q)
            r = s * a
            col = (255, 255, 255, int(230 * a)) if s > 26 else RASP_L + (int(230 * a),)
            d.polygon([(x, y - r), (x + r * 0.22, y - r * 0.22), (x + r, y), (x + r * 0.22, y + r * 0.22),
                       (x, y + r), (x - r * 0.22, y + r * 0.22), (x - r, y), (x - r * 0.22, y - r * 0.22)], fill=col)


# ------------------------------------------------------------------ рендер
_GR = None


def finish(fr):
    """Жеңіл грейд: сәл жылы, контраст, жоғарғы/төменгі жұмсақ күңгірттеу (TikTok UI үшін)."""
    global _GR
    if _GR is None:
        yy = np.linspace(0, 1, H)[:, None, None]
        _GR = ((1 - 0.30 * np.clip((0.16 - yy) / 0.16, 0, 1)) * (1 - 0.30 * np.clip((yy - 0.72) / 0.28, 0, 1))
               ).astype(np.float32)
    a = fr.astype(np.float32) / 255
    a = 0.5 + (a - 0.5) * 1.06
    a = a * np.array([1.03, 1.0, 0.98], np.float32)
    return Image.fromarray((np.clip(a * _GR, 0, 1) * 255).astype(np.uint8)).convert("RGBA")


def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-an", "-vf",
                          f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.5,fps={FPS}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    sz = W * H * 3
    last = None
    while True:
        raw = p.stdout.read(sz)
        if len(raw) < sz:
            break
        last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        yield last
    while True:
        yield last


def main():
    logo = LogoFX()
    tracker, caps, sticker, chips, spark = Tracker(), Captions(), Sticker(), Chips(), Sparkles()
    small = logo.anim(logo.white, 250, 1.0)
    end_last = {}

    def compose(fr, t):
        if t >= SRC_END:      # соңғы карточка — кремді фон + логотип
            if "bg" not in end_last:
                end_last["bg"] = np.asarray(finish(fr).convert("RGB").filter(ImageFilter.GaussianBlur(28))
                                            ).astype(np.float32)
            q = ease((t - SRC_END) / 0.35)
            a = end_last["bg"] * (1 - q * 0.8) + np.array(CREAM, np.float32) * q * 0.8
            cv = Image.fromarray(a.astype(np.uint8)).convert("RGBA")
            lt = (t - SRC_END - 0.1) / 1.0
            spr = logo.anim(logo.wine, 760, min(lt, 1.0))
            put(cv, spr, (W - spr.width) / 2, H * 0.43 - spr.height / 2, 1.0, 0, 0.96 + 0.04 * ease(lt))
            k = ease((t - SRC_END - 0.9) / 0.4)
            if k > 0:
                d = ImageDraw.Draw(cv, "RGBA")
                lw = 300 * k
                d.rounded_rectangle((W / 2 - lw / 2, H * 0.43 + 250, W / 2 + lw / 2, H * 0.43 + 256), 3,
                                    fill=RASP + (255,))
            return np.asarray(cv.convert("RGB")).astype(np.float32) * ease((TOTAL - t) / 0.35)
        fr = remove_burned_text(fr)
        cv = finish(fr)
        if t >= 7.1 and t < 7.3:     # нәтижеге ауысқанда — жеңіл ақ жарқыл
            q = 1 - (t - 7.1) / 0.2
            cv = Image.blend(cv, Image.new("RGBA", cv.size, (255, 255, 255, 255)), 0.35 * q)
        # логотип — жоғарыда, поп-анимация
        lt = (t - 0.0) / 0.8
        spr = logo.anim(logo.white, 250, min(lt, 1.0)) if lt < 1 else small
        sh = Image.new("RGBA", spr.size, (40, 0, 16, 0))
        sh.putalpha(spr.getchannel("A").filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.45)))
        put(cv, sh, (W - spr.width) / 2, 175, 1.0)
        put(cv, spr, (W - spr.width) / 2, 175, 1.0)
        tracker.draw(cv, t)
        spark.draw(cv, t)
        sticker.draw(cv, t)
        chips.draw(cv, t)
        caps.draw(cv, t)
        return np.asarray(cv.convert("RGB")).astype(np.float32)

    only = os.environ.get("ONLY")
    want = {int(float(s) * FPS): s for s in only.split(",")} if only else None
    n = int(TOTAL * FPS)
    enc = None
    if not want:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", SRC, "-map", "0:v", "-map", "1:a",
                                "-af", f"afade=t=out:st={SRC_END - 0.4}:d=1.6,apad",
                                "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                               stdin=subprocess.PIPE)
    for fi, fr in zip(range(n), frames()):
        t = fi / FPS
        if want is not None:
            if fi in want:
                Image.fromarray(compose(fr, t).astype(np.uint8)).save(OUT.replace(".mp4", f"_{want[fi]}.png"))
            continue
        enc.stdin.write(compose(fr, t).astype(np.uint8).tobytes())
    if enc:
        enc.stdin.close()
        enc.wait()
    print("done")


if __name__ == "__main__":
    main()

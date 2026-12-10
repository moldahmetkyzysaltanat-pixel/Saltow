"""Cafeteria × Ferrero Rocher — безендіру/монтаж процесі, озвучкамен Reels.

Стиль: docs/style/MOTION_STYLE.md (Inter Display, Royal Violet #7C3AED), бірақ жазулар шағын әрі ұқыпты:
кадрдың үстіне үлкен мәтін жоқ — тек төменде синхронды субтитр, кішкене белгілер, фокус-рамка.
Кадрлар план түріне қарай кезектеседі: жалпы → орта → ірі → деталь.

Қолдануы:
  python3 cafeteria.py <sdr_dir> <gfx_dir> <out.mp4>    (sdr_dir — HLG→SDR 1080×1920 30fps клиптер + vo_*.wav)
  ONLY=1.0,5.2 python3 cafeteria.py ...                  — тек тест кадрлар (PNG)
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402
from render import F_BLACK, F_BOLD, F_SEMI, FPS, GFX, H, OUT, SRC, W, ease, ease_back, font, kenburns, place  # noqa
from music import make_music  # noqa: E402

ACC, ACC_L = (124, 58, 237), (167, 139, 250)
XF = 5                      # crossfade кадрлары
PRE = 0.45                  # озвучкаға дейінгі кіріспе
SR = 48000

# ------------------------------------------------------------------ озвучка: екі клиптен, кідірістер қысқартылған
# (клип, басы, соңы, [кесілетін аралықтар])
VO = [("IMG_8156", 0.35, 16.15, [(5.53, 5.95), (8.65, 9.91), (11.33, 11.85)]),
      ("IMG_8149", 0.35, 10.95, [(6.65, 6.91), (8.55, 9.05)])]
VO_GAP = 0.40
WORDS = {  # Whisper large-v3 сөз басталуы (клиптің өз уақытында)
    "IMG_8156": [("Всем", 0.46), ("добрый", 0.88), ("вечер.", 1.32), ("Сегодня", 1.62), ("работаем", 1.84),
                 ("над", 2.60), ("оформлением", 2.90), ("кафетерии.", 4.16), ("В", 6.10), ("процессе", 6.18),
                 ("монтажа", 6.44), ("устанавливаем", 6.88), ("золотую", 7.56), ("ленту,", 7.96),
                 ("декоративный", 10.06), ("домик", 10.72), ("и", 11.22), ("вывеску,", 12.00), ("которая", 12.58),
                 ("станет", 12.88), ("частью", 13.40), ("общего", 14.08), ("дизайна", 14.96), ("заведения.", 15.44)],
    "IMG_8149": [("Также", 0.46), ("устанавливаем", 1.00), ("декоративный", 1.80), ("домик,", 2.42),
                 ("продумываем", 3.18), ("каждую", 4.82), ("деталь,", 5.32), ("форму,", 5.76), ("отделку,", 7.06),
                 ("освещение", 7.58), ("и", 9.05), ("общий", 9.24), ("внешний", 9.74), ("вид.", 10.40)],
}
ACCENT = {"золотую", "ленту,", "декоративный", "домик", "домик,", "вывеску,", "деталь,", "форму,", "отделку,",
          "освещение"}


def vo_map():
    """Клип уақыты → жаңа уақыт функциялары және жалпы ұзақтық."""
    maps, t = {}, PRE
    for name, a, b, cuts in VO:
        def f(x, a=a, cuts=cuts, base=t):
            return base + (x - a) - sum(min(e, x) - s for s, e in cuts if x > s)
        maps[name] = f
        t = f(b) + VO_GAP
    return maps, t - VO_GAP


MAP, VO_END = vo_map()
WT = [(w, MAP[n](tm)) for n in ("IMG_8156", "IMG_8149") for w, tm in WORDS[n]]   # сөз → жаңа уақыт


def at(word, k=1):
    """k-шы рет кездескен сөздің жаңа уақыты."""
    c = 0
    for w, tm in WT:
        if w.strip(".,") == word:
            c += 1
            if c == k:
                return tm
    raise KeyError(word)


END0 = VO_END + 0.35                  # соңғы карточка
TOTAL = END0 + 3.4

# ------------------------------------------------------------------ кадрлар (план түрі)
# (клип, src басы, кадр басталатын сәт, z0, z1, (cx,cy)0, (cx,cy)1, план, фокус-рамка (cx,cy,w,h) | None)
SHOTS = [
    ("IMG_8140", 0.30, 0.0, 1.00, 1.06, (0.50, 0.50), (0.50, 0.48), "ЖАЛПЫ", None),
    ("IMG_8139", 0.30, at("Сегодня") - 0.05, 1.08, 1.00, (0.50, 0.50), (0.50, 0.50), "ОРТА", None),
    ("IMG_8146", 1.30, at("оформлением"), 1.05, 1.12, (0.45, 0.62), (0.45, 0.60), "ОРТА", None),
    ("IMG_8158", 2.40, at("кафетерии"), 1.12, 1.02, (0.50, 0.45), (0.50, 0.40), "ЖАЛПЫ", None),
    ("IMG_8143", 0.40, at("В") - 0.15, 1.25, 1.35, (0.45, 0.55), (0.45, 0.55), "ДЕТАЛЬ", (0.46, 0.47, 0.3, 0.14)),
    ("IMG_8147", 0.20, at("устанавливаем"), 1.30, 1.45, (0.50, 0.38), (0.50, 0.36), "ІРІ", (0.5, 0.36, 0.7, 0.14)),
    ("IMG_8144", 0.20, at("декоративный"), 1.00, 1.08, (0.50, 0.45), (0.50, 0.45), "ОРТА", None),
    ("IMG_8139", 1.60, at("вывеску") - 0.12, 1.55, 1.70, (0.48, 0.50), (0.48, 0.50), "ІРІ", (0.48, 0.5, 0.62, 0.1)),
    ("IMG_8142", 0.30, at("которая"), 1.00, 1.08, (0.50, 0.50), (0.48, 0.48), "ЖАЛПЫ", None),
    ("IMG_8156", 12.6, at("общего"), 1.06, 1.00, (0.50, 0.48), (0.50, 0.48), "ЖАЛПЫ", None),
    ("IMG_8149", 0.30, at("Также"), 1.00, 1.06, (0.50, 0.50), (0.50, 0.48), "ЖАЛПЫ", None),
    ("IMG_8145", 0.10, at("продумываем"), 1.25, 1.35, (0.50, 0.58), (0.50, 0.58), "ІРІ", None),
    ("IMG_8149", 7.60, at("форму"), 2.10, 2.25, (0.62, 0.27), (0.62, 0.28), "ДЕТАЛЬ", (0.47, 0.32, 0.26, 0.12)),
    ("IMG_8149", 8.60, at("отделку"), 1.70, 1.85, (0.45, 0.70), (0.47, 0.70), "ДЕТАЛЬ", (0.46, 0.7, 0.6, 0.14)),
    ("IMG_8158", 0.30, at("освещение"), 1.30, 1.15, (0.35, 0.72), (0.40, 0.68), "ДЕТАЛЬ", (0.3, 0.78, 0.3, 0.14)),
    ("IMG_8149", 11.0, at("общий") - 0.2, 1.00, 1.05, (0.50, 0.50), (0.52, 0.48), "ЖАЛПЫ", None),
]
END_SRC = ("IMG_8138", 0.3)

# субтитр бөліктері (сөйлем-бөлік, соңғы сөзден кейін қанша сақталады)
CAP_SPLIT = ["вечер.", "кафетерии.", "монтажа", "ленту,", "вывеску,", "заведения.", "домик,", "деталь,", "освещение", "вид."]


# ------------------------------------------------------------------ графика (шағын, ұқыпты)
def tl(txt, size, path=F_SEMI, fill=(255, 255, 255), tracking=0, shadow=True):
    return R.text_layer(txt, font(path, size), fill=fill, shadow=shadow, tracking=tracking)


class Captions:
    """Төменгі синхронды субтитр: сөз айтылғанда шығады, акцент-сөздер — violet."""

    def __init__(self, y=1600, size=48):
        self.y, self.lines = y, []
        cur = []
        for w, tm in WT:
            cur.append((w, tm))
            if w in CAP_SPLIT:
                self.lines.append(cur)
                cur = []
        if cur:
            self.lines.append(cur)
        f = font(F_SEMI, size)
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        sp = d0.textlength(" ", font=f)
        self.items = []
        for li, line in enumerate(self.lines):
            t0 = line[0][1] - 0.08
            nxt = self.lines[li + 1][0][1] - 0.1 if li + 1 < len(self.lines) else END0
            t1 = min(nxt, line[-1][1] + 2.2)
            ws = [(w, d0.textlength(w, font=f)) for w, _ in line]
            # 2 жолға бөлу (ені 0.84W-дан асса)
            rows, cur, cw = [], [], 0
            for (w, ww), (_, tm) in zip(ws, line):
                if cur and cw + sp + ww > W * 0.84:
                    rows.append(cur)
                    cur, cw = [], 0
                cur.append((w, ww, tm))
                cw += (sp if len(cur) > 1 else 0) + ww
            rows.append(cur)
            lay = []
            lh = size * 1.25
            for ri, row in enumerate(rows):
                tot = sum(ww for _, ww, _ in row) + sp * (len(row) - 1)
                x = W / 2 - tot / 2
                for w, ww, tm in row:
                    col = ACC_L if w in ACCENT else (255, 255, 255)
                    lay.append((tl(w, size, F_SEMI, col), x + ww / 2, y - (len(rows) - 1) * lh / 2 + ri * lh, tm))
                    x += ww + sp
            self.items.append((t0, t1, lay))

    def draw(self, cv, t):
        for t0, t1, lay in self.items:
            if not t0 <= t <= t1:
                continue
            o = ease((t1 - t) / 0.2)
            for im, cx, cy, tm in lay:
                i = ease((t - tm + 0.05) / 0.22)
                a = min(i, o)
                if a > 0.01:
                    place(cv, im, cx, cy, opacity=a, blur=(1 - a) * 6, dy=(1 - i) * 10)


class TopTag:
    """Жоғарғы-сол: шағын таблетка «CAFETERIA × FERRERO ROCHER» + жанында «LIVE» нүкте."""

    def __init__(self, t0, t1):
        self.t0, self.t1 = t0, t1
        self.txt = tl("CAFETERIA × FERRERO ROCHER", 24, F_BOLD, tracking=3, shadow=False)
        self.sub = tl("оформление · монтаж", 24, F_SEMI, (220, 214, 240), shadow=True)

    def draw(self, cv, t):
        if not self.t0 <= t <= self.t1:
            return
        k = min(ease((t - self.t0) / 0.5), ease((self.t1 - t) / 0.4))
        if k <= 0.01:
            return
        w = self.txt.width - 80 + 70
        x0, y0, h = 64, 120, 54
        dx = (1 - k) * -30
        d = ImageDraw.Draw(cv, "RGBA")
        R.frosted(cv, (x0 + dx, y0, x0 + w + dx, y0 + h), h // 2, k, tint=0.05)
        blink = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(t * 5))
        d.ellipse((x0 + 22 + dx, y0 + h / 2 - 7, x0 + 36 + dx, y0 + h / 2 + 7), fill=ACC_L + (int(255 * k * blink),))
        place(cv, self.txt, x0 + 48 + self.txt.width / 2 - 40 + dx, y0 + h / 2 + 1, opacity=k)
        place(cv, self.sub, x0 + 12 + self.sub.width / 2 - 40 + dx, y0 + h + 30, opacity=k * 0.9)


class ShotLabel:
    """Оң-жоғары: кішкене план атауы (камера интерфейсі сияқты) — «ДЕТАЛЬ», «ЖАЛПЫ»..."""

    def __init__(self, segs):
        self.segs = [(a, b, tl(lbl, 22, F_BOLD, tracking=4)) for a, b, lbl in segs]

    def draw(self, cv, t):
        for a, b, lay in self.segs:
            if a <= t <= b:
                k = min(ease((t - a - 0.1) / 0.3), ease((b - t) / 0.2))
                x = W - 70 - lay.width / 2 + 40
                place(cv, lay, x, 147, opacity=k * 0.9, blur=(1 - k) * 4)
                d = ImageDraw.Draw(cv, "RGBA")
                rx = x - lay.width / 2 + 40 - 22
                d.ellipse((rx - 6, 141, rx + 6, 153), outline=ACC_L + (int(230 * k),), width=2)


class Focus:
    """Деталь кадрларда фокус-рамка (бұрыштар) + кішкене таблетка-белгі."""

    def __init__(self, t0, t1, box, label=None):
        self.t0, self.t1, self.box = t0, t1, box
        self.label = tl(label, 26, F_BOLD, shadow=False) if label else None

    def draw(self, cv, t):
        if not self.t0 <= t <= self.t1:
            return
        k = min(ease((t - self.t0 - 0.15) / 0.4), ease((self.t1 - t) / 0.25))
        if k <= 0.01:
            return
        cx, cy, bw, bh = self.box
        s = 1.25 - 0.25 * ease_back((t - self.t0 - 0.15) / 0.5)
        hw, hh = bw * W / 2 * s, bh * H / 2 * s
        x0, y0, x1, y1 = cx * W - hw, cy * H - hh, cx * W + hw, cy * H + hh
        L = min(hw, hh) * 0.35
        d = ImageDraw.Draw(cv, "RGBA")
        col = (255, 255, 255, int(230 * k))
        for (px, py, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            d.line([(px, py + sy * L), (px, py), (px + sx * L, py)], fill=col, width=4, joint="curve")
        d.ellipse((cx * W - 5, cy * H - 5, cx * W + 5, cy * H + 5), fill=ACC_L + (int(220 * k),))
        if self.label:
            lw = self.label.width - 80 + 44
            lx, ly = x0, y0 - 54
            d.rounded_rectangle((lx, ly, lx + lw, ly + 40), radius=20, fill=ACC + (int(230 * k),))
            place(cv, self.label, lx + lw / 2, ly + 21, opacity=k)


class Checklist:
    """«форму, отделку, освещение» — сол-төменде кішкене тізім, әр пункт айтылғанда белгіленеді."""

    def __init__(self, items, t1, y=1330):
        self.items = [(tl(txt, 32, F_SEMI), tm) for txt, tm in items]
        self.t1, self.y = t1, y

    def draw(self, cv, t):
        t0 = self.items[0][1] - 0.2
        if not t0 <= t <= self.t1:
            return
        o = ease((self.t1 - t) / 0.3)
        d = ImageDraw.Draw(cv, "RGBA")
        n = len(self.items)
        bx0, by0 = 64, self.y - 40
        bh = 30 + n * 62
        k0 = min(ease((t - t0) / 0.35), o)
        R.frosted(cv, (bx0, by0, bx0 + 360, by0 + bh), 26, k0, tint=0.04)
        for i, (lay, tm) in enumerate(self.items):
            k = min(ease((t - tm) / 0.3), o)
            if k <= 0.01:
                continue
            y = by0 + 46 + i * 62
            cx = bx0 + 42
            d.ellipse((cx - 16, y - 16, cx + 16, y + 16), fill=ACC + (int(255 * k),))
            p = ease((t - tm - 0.1) / 0.25)
            if p > 0:
                pts = [(cx - 8, y), (cx - 2, y + 7), (cx + 9, y - 7)]
                if p < 0.5:
                    pts = [pts[0], (pts[0][0] + (pts[1][0] - pts[0][0]) * p * 2, pts[0][1] + (pts[1][1] - pts[0][1]) * p * 2)]
                else:
                    q = (p - 0.5) * 2
                    pts = [pts[0], pts[1], (pts[1][0] + (pts[2][0] - pts[1][0]) * q, pts[1][1] + (pts[2][1] - pts[1][1]) * q)]
                d.line(pts, fill=(255, 255, 255, int(255 * k)), width=4, joint="curve")
            place(cv, lay, cx + 34 + lay.width / 2 - 40 + (1 - k) * 16, y + 1, opacity=k)


class Progress:
    def __init__(self, t1):
        self.t1 = t1

    def draw(self, cv, t):
        if t >= self.t1:
            return
        k = min(1, ease(t / 0.5), ease((self.t1 - t) / 0.3))
        d = ImageDraw.Draw(cv, "RGBA")
        x = 64 + (W - 128) * min(t / self.t1, 1)
        d.rounded_rectangle((64, 1745, W - 64, 1749), radius=2, fill=(255, 255, 255, int(60 * k)))
        d.rounded_rectangle((64, 1745, max(x, 68), 1749), radius=2, fill=ACC_L + (int(240 * k),))


class EndCard:
    def __init__(self, t0):
        self.t0 = t0
        im = Image.open(f"{GFX}/logo_white.png").convert("RGBA")
        lw = 420
        self.logo = im.resize((lw, int(im.height * lw / im.width)), Image.LANCZOS)
        self.l1 = tl("CAFETERIA × FERRERO ROCHER", 34, F_BOLD, tracking=4)
        self.l2 = tl("Оформление заведений под ключ", 36, F_SEMI, (225, 220, 245))
        self.l3 = tl("Пишите в директ", 32, F_BOLD, shadow=False)

    def draw(self, cv, t):
        lt = t - self.t0
        if lt < 0:
            return
        place(cv, self.logo, W / 2, 800, opacity=ease(lt / 0.6), scale=1.05 - 0.05 * ease(lt / 0.6),
              blur=(1 - ease(lt / 0.6)) * 12)
        k = ease((lt - 0.4) / 0.5)
        d = ImageDraw.Draw(cv, "RGBA")
        ln = 180 * k
        d.rounded_rectangle((W / 2 - ln, 958, W / 2 + ln, 961), radius=2, fill=ACC_L + (int(230 * k),))
        place(cv, self.l1, W / 2, 1020, opacity=k, dy=(1 - k) * 12)
        k2 = ease((lt - 0.7) / 0.5)
        place(cv, self.l2, W / 2, 1085, opacity=k2, dy=(1 - k2) * 12)
        k3 = ease_back((lt - 1.1) / 0.45)
        if lt > 1.1:
            pw = self.l3.width - 80 + 70
            sc = 0.85 + 0.15 * k3
            hw, hh = pw / 2 * sc, 34 * sc
            d.rounded_rectangle((W / 2 - hw, 1200 - hh, W / 2 + hw, 1200 + hh), radius=int(hh),
                                fill=ACC + (int(240 * min(1, k3)),), outline=ACC_L + (int(200 * min(1, k3)),), width=2)
            place(cv, self.l3, W / 2, 1201, opacity=min(1, k3), scale=sc)


# ------------------------------------------------------------------ кадр өңдеу
_GR = None


def grain(fi):
    global _GR
    if _GR is None:
        r = np.random.default_rng(5)
        _GR = [np.asarray(Image.fromarray(r.normal(128, 40, (H // 2, W // 2)).clip(0, 255).astype(np.uint8))
                          .resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] - 128 for _ in range(6)]
    return _GR[fi % 6]


def grade(img):
    a = np.asarray(img).astype(np.float32) / 255
    a = np.where(a > 0.84, 0.84 + (a - 0.84) * 0.55, a)
    a = 0.5 + (a - 0.5) * 1.08
    lum = a.mean(2, keepdims=True)
    a = lum + (a - lum) * 1.04
    sh = np.clip(0.4 - lum, 0, 0.4) / 0.4
    a = a + sh * np.array([0.012, -0.01, 0.03], np.float32)        # көлеңкеде жеңіл violet
    a = a * R.vignette()
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    a = a * (1 - 0.45 * np.clip((yy - 0.72) / 0.28, 0, 1) ** 1.5)  # субтитр оқылуы үшін төменгі градиент
    return np.clip(a * 255, 0, 255)


def load(name, start, dur):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", f"{SRC}/{name}.mp4",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return [np.frombuffer(raw, np.uint8, W * H * 3, i * W * H * 3).reshape(H, W, 3) for i in range(n)]


def main():
    starts = [s[2] for s in SHOTS] + [END0]
    durs = [starts[i + 1] - starts[i] for i in range(len(SHOTS))]
    segs = [(starts[i], starts[i + 1], SHOTS[i][7]) for i in range(len(SHOTS))]
    for i, d in enumerate(durs):
        print(f"{SHOTS[i][0]} {SHOTS[i][7]:7s} {starts[i]:6.2f}  {d:4.2f}s", flush=True)
    end_fr = load(*END_SRC, TOTAL - END0 + 0.5)

    ov = [
        TopTag(0.3, END0),
        ShotLabel(segs),
        Captions(),
        Checklist([("Каждая деталь", at("деталь")), ("Форма", at("форму")), ("Отделка", at("отделку")),
                   ("Освещение", at("освещение"))], at("общий") - 0.1),
        Progress(END0),
        EndCard(END0 + 0.15),
    ]
    for i, sh in enumerate(SHOTS):
        if sh[8]:
            lbl = {"IMG_8147": "Золотая лента", "IMG_8139": "Вывеска"}.get(sh[0])
            ov.insert(0, Focus(starts[i], starts[i + 1], sh[8], lbl))

    XS = XF / FPS
    total_n = int(round(TOTAL * FPS))
    cache = {}

    def frame(fi):
        t = fi / FPS
        layers = []
        for ci, sh in enumerate(SHOTS):
            a, b = starts[ci], starts[ci + 1] + XS
            if not a <= t < b:
                if t >= b:
                    cache.pop(ci, None)
                continue
            if ci not in cache:
                cache[ci] = load(sh[0], sh[1], b - a + 0.2)
            fr = cache[ci]
            lf = min(int((t - a) * FPS), len(fr) - 1)
            p = (t - a) / (b - a)
            pe = p * p * (3 - 2 * p)
            z = sh[3] + (sh[4] - sh[3]) * pe
            cx = sh[5][0] + (sh[6][0] - sh[5][0]) * pe
            cy = sh[5][1] + (sh[6][1] - sh[5][1]) * pe
            if ci:
                z *= 1 + 0.045 * (1 - ease((t - a) / 0.45))       # кесуде жеңіл «punch-in»
            al = min(1.0, (t - a) / XS) if ci else 1.0
            layers.append((grade(kenburns(fr[lf], z, cx, cy)), al))
        if t >= END0:
            lt = t - END0
            lf = min(int(lt * FPS), len(end_fr) - 1)
            k = ease(lt / 0.7)
            small = Image.fromarray(end_fr[lf]).resize((W // 4, H // 4), Image.BILINEAR)
            small = small.filter(ImageFilter.GaussianBlur(1 + 7 * k))
            bg = np.asarray(small.resize((W, H), Image.BICUBIC)).astype(np.float32) * (1 - 0.62 * k)
            bg = bg + np.array(ACC, np.float32) * 0.10 * k
            layers.append((bg, min(1.0, lt / 0.4)))
        img = layers[0][0]
        for im, al in layers[1:]:
            img = img * (1 - al) + im * al
        img = np.clip(img + grain(fi) * 0.06, 0, 255).astype(np.uint8)
        cv = Image.fromarray(img).convert("RGBA")
        for o in ov:
            o.draw(cv, t)
        if t < 0.25:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - t / 0.25)))))
        if t > TOTAL - 0.5:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * ease((t - TOTAL + 0.5) / 0.5)))))
        return np.asarray(cv.convert("RGB"))

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            cache.clear()
            Image.fromarray(frame(int(float(s) * FPS))).save(OUT.replace(".mp4", f"_{s}.png"))
        return

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-pix_fmt", "yuv420p", OUT + ".video.mp4"], stdin=subprocess.PIPE)
    for fi in range(total_n):
        enc.stdin.write(frame(fi).tobytes())
        if fi % 150 == 0:
            print(f"{fi}/{total_n}", flush=True)
    enc.stdin.close()
    enc.wait()

    # ---- дыбыс: озвучка жинау (кідірістер қысқартылған)
    pieces = [np.zeros(int(PRE * SR))]
    fd = int(0.012 * SR)
    for vi, (name, a, b, cuts) in enumerate(VO):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{SRC}/{name}.wav", "-f", "f32le", "-ac", "1",
                              "-ar", str(SR), "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32)
        prev = a
        for s, e in cuts + [(b, b)]:
            seg = x[int(prev * SR):int(s * SR)].copy()
            r = np.linspace(0, 1, fd)
            seg[:fd] *= r
            seg[-fd:] *= r[::-1]
            pieces.append(seg)
            prev = e
        if vi + 1 < len(VO):
            pieces.append(np.zeros(int(VO_GAP * SR)))
    vo = np.concatenate(pieces)
    vo_wav = OUT + ".vo.wav"
    with wave.open(vo_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((np.clip(vo, -1, 1) * 32767).astype(np.int16).tobytes())
    mus = OUT + ".music.wav"
    make_music(TOTAL, cuts=starts[1:-1], drop_at=END0, click_at=TOTAL + 1, music_end=END0, sfx_gain=0.5,
               sparkles=[at("деталь"), at("форму"), at("отделку"), at("освещение")], out_wav=mus)
    filt = ("[1:a]aresample=48000,highpass=f=90,lowpass=f=12000,afftdn=nr=14:nf=-40,"
            "acompressor=threshold=-22dB:ratio=3:attack=5:release=120,loudnorm=I=-15:TP=-1.5:LRA=7,"
            "aresample=48000,aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[vo][sc0];[sc0]apad[sc];"
            "[2:a]aresample=48000,aformat=sample_rates=48000:channel_layouts=stereo,volume=0.5[mu];"
            "[mu][sc]sidechaincompress=threshold=0.03:ratio=7:attack=20:release=350[duck];"
            "[vo][duck]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95,"
            f"aresample=48000,apad,atrim=0:{TOTAL}[aout]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT + ".video.mp4", "-i", vo_wav, "-i", mus,
                    "-filter_complex", filt, "-map", "0:v", "-map", "[aout]", "-c:v", "libx264", "-b:v", "11M",
                    "-maxrate", "14M", "-bufsize", "20M", "-preset", "medium", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-ar", "48000", "-b:a", "256k", "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                   check=True)
    for f in (OUT + ".video.mp4", vo_wav, mus):
        os.remove(f)
    print("done", TOTAL)


if __name__ == "__main__":
    main()

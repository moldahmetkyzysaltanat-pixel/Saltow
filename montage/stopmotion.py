"""TANNUR — серіктестерге шақыру: HD Scalp & Skin Analyzer, СТОП-МОУШН монтаж (1080×1920).

Стоп-моушн тәсілі:
• видео секундына 10 «кадрмен» жүреді (әр кадр 3 рет қайталанады), әр қадамда кадр сәл
  ығысып/бұрылып, жарығы жыпылықтайды — қолмен түсірілгендей;
• жазулар — қағаздан қиылған стикерлер (ақ жиек, көлеңке), кезең-кезеңімен «секіріп» шығады;
• қолмен салынған «қайнайтын» сызықтар (әр қадамда жаңа сызылады), жұлдызшалар;
• қағаз түйіршігі + виньетка; соңында Tannur логотипі.
Дыбыс: озвучка (vo.m4a) + music.py фоны (дауыс кезінде басылады) + әр стикерге «тық».
Қолдануы: python3 stopmotion.py <media_dir> <out.mp4>   (c1..c8.mov, photo.jpg, vo.m4a)
          ONLY=1.0,9.0 — тест кадрлар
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
STEP = 3                      # стоп-моушн: әр сурет 3 кадр (10 fps)
VO = 0.3                      # озвучка басталуы
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK, F_XB = FD + "InterDisplay-Black.otf", FD + "InterDisplay-ExtraBold.otf"
F_HAND = os.path.join(HERE, "gfx", "Caveat.ttf")
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
RASP = (176, 30, 86)
RASP_L = (236, 92, 146)
WINE = (110, 26, 52)
CREAM = (250, 242, 232)
WHITE = (255, 255, 255)

# (шығыс басы, шығыс соңы, клип, клип басы, клип соңы) — клиптің бөлігі сол уақытқа сығылады
SEGS = [
    (0.0, 3.6, "c1", 0.0, 9.0),
    (3.6, 8.1, "c1", 9.0, 27.0),
    (8.1, 12.9, "c3", 0.0, 28.0),
    (12.9, 17.5, "c4", 0.0, 17.0),
    (17.5, 21.6, "c2", 0.0, 14.0),
    (21.6, 24.9, "c2", 14.0, 31.0),
    (24.9, 27.4, "c5", 0.0, 16.0),
    (27.4, 32.6, "c6", 0.0, 22.0),
    (32.6, 36.3, "c7", 0.0, 15.0),
    (36.3, 40.5, "c8", 0.0, 18.0),
    (40.5, 46.2, "photo", 0, 0),
]
TOTAL = 46.2


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def q(t):
    """Стоп-моушн уақыты — қадамға дейін дөңгелектеу."""
    return math.floor(t * FPS / STEP) * STEP / FPS


def rnd_for(*key):
    return random.Random(hash(key) & 0xFFFFFFFF)


def emoji(ch, size):
    f = ImageFont.truetype(F_EMOJI, 109)
    im = Image.new("RGBA", (180, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    s = size / im.height
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


def paper(im, border=12, shadow=0.5):
    """Қағаз стикер: ақ жиек (альфаны кеңейту) + жұмсақ көлеңке + түйіршік."""
    p = border + 24
    a = Image.new("L", (im.width + 2 * p, im.height + 2 * p), 0)
    a.paste(im.getchannel("A"), (p, p))
    edge = a.filter(ImageFilter.MaxFilter(2 * border + 1)).filter(ImageFilter.GaussianBlur(1.2))
    out = Image.new("RGBA", a.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", a.size, (40, 20, 25, 255))
    sh.putalpha(edge.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * shadow)))
    out.alpha_composite(sh, (6, 10))
    wb = Image.new("RGBA", a.size, CREAM + (255,))
    wb.putalpha(edge)
    out.alpha_composite(wb)
    out.alpha_composite(im, (p, p))
    g = np.random.default_rng(len(im.tobytes()) % 997).normal(0, 7, (a.size[1], a.size[0], 1))
    arr = np.asarray(out).astype(np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + g, 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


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


def word(txt, size, fg, font=F_BLACK):
    """Фонсыз сөз (қағаз жиегі paper() арқылы)."""
    f = ImageFont.truetype(font, size)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, rr, b = d.textbbox((0, 0), txt, font=f)
    im = Image.new("RGBA", (rr - l + 8, b - t + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - t), txt, font=f, fill=fg + (255,))
    return im


def put(cv, im, x, y, scale=1.0, rot=0.0):
    if abs(scale - 1) > 0.002:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if abs(rot) > 0.05:
        im = im.rotate(rot, Image.BICUBIC, expand=True)
    cv.alpha_composite(im, (int(round(x - im.width / 2)), int(round(y - im.height / 2))))


class Sticker:
    """Стоп-моушн стикер: 3 қадаммен шығады (кіші → үлкен → қалыпты), әр қадамда сәл дірілдейді."""

    def __init__(self, im, t0, t1, x, y, rot=0.0, key=0, from_side=0):
        self.im, self.t0, self.t1, self.x, self.y, self.rot, self.key = im, t0, t1, x, y, rot, key
        self.side = from_side

    def draw(self, cv, t):
        if not (self.t0 <= t < self.t1):
            return
        tq = q(t)
        n = int(round((tq - q(self.t0)) * FPS / STEP))        # қанша қадам өтті
        m = int(round((q(self.t1) - tq) * FPS / STEP))        # шығуға дейін
        sc = {0: 0.55, 1: 1.12}.get(n, 1.0)
        if m <= 1:
            sc = 0.6 if m == 0 else 1.06
        r = rnd_for(self.key, n)
        dx, dy, dr = r.uniform(-4, 4), r.uniform(-4, 4), r.uniform(-1.2, 1.2)
        x = self.x
        if self.side and n < 2:
            x += self.side * (300 if n == 0 else 80)
        put(cv, self.im, x + dx, self.y + dy, sc, self.rot + dr)


class Boil:
    """Қолмен салынған «қайнайтын» сызық — әр қадамда сәл басқаша сызылады."""

    def __init__(self, kind, t0, t1, box, col=RASP_L, width=9, key=0):
        self.kind, self.t0, self.t1, self.box, self.col, self.w, self.key = kind, t0, t1, box, col, width, key

    def draw(self, cv, t):
        if not (self.t0 <= t < self.t1):
            return
        n = int(round((q(t) - q(self.t0)) * FPS / STEP))
        r = rnd_for(self.key, n)
        x0, y0, x1, y1 = self.box
        d = ImageDraw.Draw(cv, "RGBA")
        grow = min(1.0, (n + 1) / 4)              # 4 қадамда сызылып бітеді
        if self.kind == "under":
            pts = []
            k = int(30 * grow) + 2
            for i in range(k):
                u = i / 29
                pts.append((x0 + (x1 - x0) * u + r.uniform(-2, 2), y0 + 10 * math.sin(u * 7 + n) + r.uniform(-3, 3)))
            d.line(pts, fill=self.col + (255,), width=self.w, joint="curve")
        elif self.kind == "circle":
            cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
            pts = []
            k = int(64 * grow * 1.08) + 2
            for i in range(k):
                a = -2.2 + i / 64 * 2 * math.pi
                j = 1 + r.uniform(-0.03, 0.03) + 0.04 * i / 64
                pts.append((cx + rx * j * math.cos(a), cy + ry * j * math.sin(a)))
            d.line(pts, fill=self.col + (255,), width=self.w, joint="curve")
        elif self.kind == "star":
            cx, cy, s = x0, y0, x1
            for i in range(4):
                a = i * math.pi / 4 + r.uniform(-0.12, 0.12)
                L = s * (1 if i % 2 == 0 else 0.6) * (0.9 + 0.2 * r.random())
                d.line([(cx - L * math.cos(a), cy - L * math.sin(a)), (cx + L * math.cos(a), cy + L * math.sin(a))],
                       fill=self.col + (255,), width=self.w)
        elif self.kind == "arrow":
            pts = [(x0 + r.uniform(-3, 3), y0 + r.uniform(-3, 3))]
            for i in range(1, 13):
                u = i / 12 * grow
                pts.append((x0 + (x1 - x0) * u + 40 * math.sin(u * math.pi) + r.uniform(-3, 3),
                            y0 + (y1 - y0) * u + r.uniform(-3, 3)))
            d.line(pts, fill=self.col + (255,), width=self.w, joint="curve")
            if grow >= 1:
                ex, ey = pts[-1]
                ang = math.atan2(pts[-1][1] - pts[-3][1], pts[-1][0] - pts[-3][0])
                for s in (-0.55, 0.55):
                    d.line([(ex, ey), (ex - 40 * math.cos(ang + s), ey - 40 * math.sin(ang + s))],
                           fill=self.col + (255,), width=self.w)


def build():
    T = lambda a: a + VO  # noqa: E731  — озвучка уақыты → видео уақыты
    els = []
    # 1. Құрметті серіктестер
    els += [Sticker(paper(label("ҚҰРМЕТТІ", 70, WHITE, WINE, r=14)), 0.2, 3.5, 540, 330, -4, 1),
            Sticker(paper(label("ТАННҰР", 120, RASP, WHITE, r=20)), 0.6, 3.5, 540, 470, 2, 2),
            Sticker(paper(label("серіктестеріміз!", 66, WHITE, WINE, F_XB, r=14)), T(1.52), 3.5, 560, 615, -2, 3),
            Boil("star", 0.8, 3.5, (210, 300, 40, 0), RASP_L, 8, 4),
            Boil("star", 1.2, 3.5, (960, 720, 32, 0), WHITE, 7, 5)]
    # 2. Күн, уақыт, таңғы ас
    big = Image.new("RGBA", (520, 330), (0, 0, 0, 0))
    db = ImageDraw.Draw(big)
    db.rounded_rectangle((0, 0, 519, 329), 30, fill=RASP + (255,))
    fd = ImageFont.truetype(F_BLACK, 200)
    db.text((260, 150), "18", font=fd, fill=WHITE + (255,), anchor="mm")
    db.text((260, 290), "-і күні", font=ImageFont.truetype(F_XB, 52), fill=(255, 220, 235, 255), anchor="mm")
    els += [Sticker(paper(big), T(3.12), 8.0, 540, 420, -3, 10, -1),
            Sticker(paper(label("сағат 09:00", 74, WHITE, WINE, emo="⏰")), T(4.20), 8.0, 560, 680, 2, 11, 1),
            Sticker(paper(label("таңғы асқа шақырамыз", 56, WINE, WHITE, F_XB, emo="☕")), T(5.18), 8.0, 540,
                    830, -1.5, 12),
            Boil("under", T(6.6), 8.0, (230, 905, 850, 905), RASP_L, 9, 13)]
    # 3. 200–500 мың таза маржа
    els += [Sticker(paper(label("200–500", 150, RASP, WHITE, r=26)), T(10.38), 17.4, 540, 420, -3, 20),
            Sticker(paper(label("мың ₸", 96, RASP, WHITE, r=20)), T(12.40), 17.4, 700, 600, 4, 21, 1),
            Sticker(paper(label("таза маржа", 66, WHITE, WINE, F_XB, emo="💰")), T(13.66), 17.4, 470, 760, -2, 22,
                    -1),
            Sticker(paper(label("қалай табыс табуға болады?", 50, WINE, WHITE, F_XB)), T(14.62), 17.4, 540, 900,
                    1, 23),
            Boil("star", T(10.6), 17.4, (150, 330, 40, 0), RASP_L, 8, 24),
            Boil("star", T(11.0), 17.4, (950, 520, 30, 0), WHITE, 7, 25)]
    # 4. Аппарат + шаш құрылымы
    els += [Sticker(paper(label("ОСЫ АППАРАТПЕН", 70, WHITE, WINE)), T(17.24), 21.5, 540, 330, -2, 30, -1),
            Sticker(paper(label("шаш құрылымын", 64, RASP, WHITE, F_XB, emo="🔍")), T(19.68), 24.8, 540, 470, 2,
                    31, 1),
            Sticker(paper(label("көресіз", 64, WHITE, WINE, F_XB)), T(23.16), 24.8, 700, 600, -3, 32),
            Boil("arrow", T(20.4), 24.8, (300, 560, 420, 820), WHITE, 9, 33)]
    # 5. ТЕГІН ДИАГНОСТИКА — мөр
    stamp = Image.new("RGBA", (760, 300), (0, 0, 0, 0))
    ds = ImageDraw.Draw(stamp)
    ds.rounded_rectangle((6, 6, 753, 293), 34, outline=RASP + (255,), width=14, fill=(255, 255, 255, 235))
    ds.text((380, 105), "ТЕГІН", font=ImageFont.truetype(F_BLACK, 110), fill=RASP + (255,), anchor="mm")
    ds.text((380, 220), "ДИАГНОСТИКА", font=ImageFont.truetype(F_BLACK, 76), fill=WINE + (255,), anchor="mm")
    els += [Sticker(paper(stamp, 8), T(23.94), 32.5, 540, 430, -6, 40)]
    # 6. Бет терісі
    els += [Sticker(paper(label("+ бет терісі де", 66, RASP, WHITE, F_XB, emo="✨")), T(27.22), 32.5, 540, 660, 3,
                    41, 1),
            Boil("circle", T(29.8), 32.5, (60, 225, 1020, 835), RASP_L, 8, 42)]
    # 7. Таңғы ас өз есебіңізден, 5000 ₸
    els += [Sticker(paper(label("ТАҢҒЫ АС", 92, WHITE, WINE, emo="🥐")), T(32.5), 40.4, 540, 340, -3, 50, -1),
            Sticker(paper(label("өз есебіңізден", 60, WINE, WHITE, F_XB)), T(33.66), 40.4, 600, 500, 2, 51),
            Sticker(paper(word("5 000 ₸", 150, RASP)), T(36.82), 40.4, 540, 690, -2, 52),
            Boil("under", T(37.3), 40.4, (300, 790, 800, 790), WHITE, 9, 53)]
    # 8. Мастер-класс тегін, сізді күтеміз
    els += [Sticker(paper(label("МАСТЕР-КЛАСС", 88, RASP, WHITE)), T(40.68), TOTAL, 540, 320, -3, 60, -1),
            Sticker(paper(label("ТЕГІН!", 120, WHITE, RASP)), T(41.2), TOTAL, 540, 480, 3, 61, 1),
            Sticker(paper(label("Сізді күтеміз!", 96, WINE, WHITE, F_HAND, r=20, emo="💜")), T(42.56), TOTAL, 540,
                    1500, -2, 62),
            Boil("star", T(41.3), TOTAL, (180, 470, 44, 0), RASP_L, 9, 63),
            Boil("star", T(41.6), TOTAL, (980, 230, 34, 0), WHITE, 8, 64)]
    lg = Image.open(os.path.join(HERE, "gfx", "tannur_logo_wine.png"))
    lg = lg.resize((460, int(lg.height * 460 / lg.width)), Image.LANCZOS)
    els += [Sticker(paper(lg, 16), T(43.3), TOTAL, 540, 1210, 2, 70)]
    return els


# ------------------------------------------------------------------ видео кадрлары
def load_clip(name, a, b, n):
    """Клиптің [a, b] бөлігінен n сурет (стоп-моушн қадамдары)."""
    ts = np.linspace(a, b, n, endpoint=False)
    out = []
    for t in ts:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", f"{SRC}/{name}.mov", "-frames:v", "1",
                            "-vf", f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.6", "-f", "rawvideo", "-pix_fmt",
                            "rgb24", "-"], capture_output=True)
        out.append(np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3))
    return out


def photo_frames(n):
    ph = Image.open(f"{SRC}/photo.jpg").convert("RGB")
    s = max(W / ph.width, H / ph.height)
    ph = ph.resize((int(ph.width * s) + 2, int(ph.height * s) + 2), Image.LANCZOS)
    out = []
    for i in range(n):
        z = 1.0 + 0.10 * i / max(1, n - 1)            # баяу жақындау (қадаммен)
        cw, ch = W / z, H / z
        x0, y0 = (ph.width - cw) / 2, (ph.height - ch) * 0.35
        out.append(np.asarray(ph.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))))
    return out


def main():
    els = build()
    grain = np.random.default_rng(1).normal(0, 1, (4, H // 2, W // 2)).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    vig = (1 - 0.32 * (((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2) ** 1.2).clip(0.55, 1)
    vig = vig.astype(np.float32)[..., None]

    only = os.environ.get("ONLY")
    want = sorted(float(s) for s in only.split(",")) if only else None
    cache = {}

    def seg_frame(t):
        for si, (a, b, name, ca, cb) in enumerate(SEGS):
            if a <= t < b or si == len(SEGS) - 1:
                n = max(1, int(round((b - a) * FPS / STEP)))
                if si not in cache:
                    if want is not None:
                        cache.clear()
                    cache[si] = photo_frames(n) if name == "photo" else load_clip(name, ca, cb, n)
                k = min(n - 1, int((t - a) * FPS / STEP))
                return cache[si][k], si, k
        raise ValueError(t)

    def compose(t):
        fr, si, k = seg_frame(t)
        stepi = int(t * FPS / STEP)
        r = rnd_for("cam", stepi)
        dx, dy, rot = r.uniform(-7, 7), r.uniform(-7, 7), r.uniform(-0.5, 0.5)
        im = Image.fromarray(fr).rotate(rot, Image.BICUBIC, translate=(dx, dy), fillcolor=(20, 14, 16))
        im = im.resize((W, H), Image.BICUBIC, box=(14, 25, W - 14, H - 25))   # шет жиектерін жасыру
        a = np.asarray(im).astype(np.float32)
        flick = 1 + r.uniform(-0.035, 0.035)
        a = (128 + (a - 128) * 1.06) * flick
        a = a * np.array([1.03, 1.0, 0.97], np.float32)                     # сәл жылы, «плёнка»
        g = np.asarray(Image.fromarray(((grain[stepi % 4] * 40) + 128).clip(0, 255).astype(np.uint8)
                                       ).resize((W, H), Image.BILINEAR)).astype(np.float32) - 128
        a = (a + g[..., None] * 0.18) * vig
        # кадр ауысқанда — 1 қадам ақ жарқыл
        if k == 0 and si > 0:
            a = a * 0.55 + 255 * 0.45
        cv = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
        for e in els:
            e.draw(cv, t)
        f = min(1.0, t / 0.2) * min(1.0, (TOTAL - t) / 0.3)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * f).astype(np.uint8)

    if want is not None:
        for t in want:
            Image.fromarray(compose(t)).save(OUT.replace(".mp4", f"_{t}.png"))
        print("done")
        return

    # дыбыс: озвучка + музыка + стикер «тық»
    mw = OUT.replace(".mp4", "_mus.wav")
    starts = [s[0] for s in SEGS[1:]]
    M.make_music(TOTAL, cuts=[], drop_at=TOTAL - 3.0, click_at=TOTAL + 5, sparkles=[], out_wav=mw,
                 music_end=TOTAL - 3.0, sfx_gain=0.3)
    sw = OUT.replace(".mp4", "_sfx.wav")
    buf = np.zeros(int((TOTAL + 0.5) * M.SR))
    for e in els:
        if isinstance(e, Sticker):
            M.add(buf, M.click(0.28), q(e.t0))
    for s in starts:
        M.add(buf, M.click(0.18), s)
    pcm = (np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16)
    with wave.open(sw, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())
    vo_end = 43.5 + VO
    duck = (f"volume='if(lt(t,{VO - 0.2}),0.55,if(lt(t,{vo_end}),0.16,0.55))':eval=frame")
    af = (f"[1:a]adelay={int(VO * 1000)}|{int(VO * 1000)},volume=1.15[v];[2:a]{duck}[m];[3:a]volume=0.8[s];"
          f"[v][m][s]amix=inputs=3:duration=longest:normalize=0,afade=t=out:st={TOTAL - 0.6}:d=0.6[a]")
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", f"{SRC}/vo.m4a", "-i", mw, "-i", sw,
                            "-filter_complex", af, "-map", "0:v", "-map", "[a]",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                           stdin=subprocess.PIPE)
    last = None
    for fi in range(int(TOTAL * FPS)):
        t = fi / FPS
        if fi % STEP == 0 or last is None:        # стоп-моушн: суретті тек қадамда жаңарту
            last = compose(t).tobytes()
        enc.stdin.write(last)
    enc.stdin.close()
    enc.wait()
    for f in (mw, sw):
        os.remove(f)
    print("done")


if __name__ == "__main__":
    main()

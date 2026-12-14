"""TANNUR — крем-маска (папайя) рилсі: бар видеоға моушн дизайн (1080×1920, 55 с).

Видеода өз субтитрі бар (төменгі жақта, y≈1500), сондықтан барлық графика жоғарғы бөлікте:
• 8–13 с: «КРЕМ ДЛЯ ГЛУБОКОГО ОЧИЩЕНИЯ ПОР» карточкасы + TANNUR логотипі + «экстракт папайи»;
• 13–19 с: «нежная консистенция», «лопаточка в комплекте» белгілері;
• 19–31 с: «КАК ПРИМЕНЯТЬ» 4 қадамдық трекер + 20 секундтық таймер-сақина;
• 31–37 с: «СОВЕТ» карточкасы; 37–46 с: «домашний уход», «гладкая / бархатистая»;
• 49–51 с: жүрекшелер; 51.6 с-тан: CTA «ПИШИ В ДИРЕКТ 📩» + логотип;
• жоғарыда прогресс-жолақ, кілт сәттерде punch-in, SFX (music.py).
Түстер — Таннұр брендінің малиновый палитрасы.
Қолдануы: python3 krem.py <src.mp4> <out.mp4>     ONLY=9.0,23.0 — тест кадрлар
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
TOTAL = 55.5
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK, F_XB, F_BOLD = FD + "InterDisplay-Black.otf", FD + "InterDisplay-ExtraBold.otf", FD + "InterDisplay-Bold.otf"
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
RASP = (176, 30, 86)
RASP_L = (236, 92, 146)
WINE = (110, 26, 52)
WHITE = (255, 255, 255)

PUNCH = [0.0, 7.94, 11.12, 24.8, 44.76, 51.58]
STEPS = [("Очистить кожу", 19.28), ("Нанести крем", 20.90), ("Массаж", 21.96), ("Смыть водой", 28.92)]
STEPS_END = 31.2
TIMER = (24.8, 28.8)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.8):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


def win(t, a, b, fi=0.3, fo=0.3):
    """Элементтің көріну коэффициенті: [a, b] аралығында, кіру/шығу анимациясымен."""
    return min(ease((t - a) / fi), ease((b - t) / fo))


def with_alpha(im, k):
    if k >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    return im


def put(cv, im, x, y, alpha=1.0, scale=1.0, rot=0.0):
    """(x, y) — спрайт ортасы."""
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


def drop_shadow(im, r=14, a=0.45, dy=8, col=(30, 4, 14)):
    p = 2 * r
    out = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0))
    m = Image.new("L", out.size, 0)
    m.paste(im.getchannel("A"), (p, p + dy))
    sh = Image.new("RGBA", out.size, col + (255,))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a)))
    out.alpha_composite(sh)
    out.alpha_composite(im, (p, p))
    return out


def pill(txt, size, bg, fg, emo=None, font=F_BLACK, padx=34, pady=22, r=None):
    """Таблетка-белгі: мәтін (+ сол жақта эмодзи)."""
    f = ImageFont.truetype(font, size)
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    l, t, rr, b = d.textbbox((0, 0), txt, font=f)
    e = emoji(emo, int(size * 1.15)) if emo else None
    ew = e.width + 14 if e else 0
    w, h = rr - l + 2 * padx + ew, int(size * 1.0) + 2 * pady
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    dd.rounded_rectangle((0, 0, w - 1, h - 1), r if r is not None else h // 2, fill=bg + (255,))
    if e:
        im.alpha_composite(e, (padx - 6, (h - e.height) // 2))
    dd.text((padx + ew - l, (h - (b - t)) // 2 - t), txt, font=f, fill=fg + (255,))
    return drop_shadow(im)


def logo_white(width):
    lg = Image.open(os.path.join(HERE, "gfx", "tannur_logo_white.png"))
    return drop_shadow(lg.resize((width, int(lg.height * width / lg.width)), Image.LANCZOS), 12, 0.55, 5)


# ------------------------------------------------------------------ элементтер
class Product:
    """7.94–13.3: өнім карточкасы."""

    def __init__(self):
        self.l1 = pill("КРЕМ ДЛЯ ГЛУБОКОГО", 64, RASP, WHITE, r=24)
        self.l2 = pill("ОЧИЩЕНИЯ ПОР", 64, WHITE, WINE, r=24)
        self.logo = logo_white(380)
        self.pap = pill("с экстрактом папайи", 46, WHITE, WINE, "🧡", F_XB)

    def draw(self, cv, t):
        a, b = 7.94, 13.3
        if not (a - 0.1 < t < b + 0.4):
            return
        out = ease((t - b) / 0.35)
        for sp, t0, y, rot in ((self.l1, a, 345, -2), (self.l2, a + 0.18, 445, 1.5)):
            u = t - t0
            if u > 0:
                put(cv, sp, W / 2 + (-1 if rot < 0 else 1) * 60 * (1 - ease(u / 0.4)) + out * 0, y,
                    min(1, u / 0.12) * (1 - out), max(0.01, ease_back(u / 0.4, 2.0)) * (1 - 0.15 * out), rot)
        u = t - 11.12
        if u > 0:
            put(cv, self.logo, W / 2, 175, min(1, u / 0.2) * (1 - out), 0.8 + 0.2 * ease_back(u / 0.45, 1.8))
        u = t - 11.80
        if u > 0:
            put(cv, self.pap, W / 2, 565, min(1, u / 0.12) * (1 - out), max(0.01, ease_back(u / 0.35, 2.4)))


class Chips:
    """Жеке белгілер: (мәтін, эмодзи, басы, соңы, x, y, фон, мәтін түсі, бұрыш)."""
    ITEMS = [
        ("нежная консистенция", "✨", 14.52, 16.4, 540, 330, WHITE, WINE, -2),
        ("лопаточка в комплекте", "✅", 17.54, 19.15, 540, 330, RASP, WHITE, 2),
        ("домашний уход", "🏠", 38.10, 41.45, 540, 330, WHITE, WINE, -2),
        ("чистая и ухоженная кожа", "💧", 40.18, 41.45, 540, 440, RASP, WHITE, 1.5),
        ("гладкая", "✨", 44.76, 46.45, 540, 330, RASP, WHITE, -3),
        ("бархатистая", "🍑", 45.72, 46.45, 540, 440, WHITE, WINE, 2),
        ("в восторге!", "😍", 49.66, 51.45, 540, 330, RASP, WHITE, -2),
    ]

    def __init__(self):
        self.sp = [pill(i[0], 52, i[6], i[7], i[1], F_XB) for i in self.ITEMS]

    def draw(self, cv, t):
        for sp, (_, _, a, b, x, y, _, _, rot) in zip(self.sp, self.ITEMS):
            k = win(t, a, b, 0.12, 0.25)
            if k <= 0:
                continue
            u = t - a
            put(cv, sp, x, y - 10 * math.sin(u * 2.2), k, max(0.01, ease_back(u / 0.35, 2.4)), rot)


class Steps:
    """19.3–31.2: «КАК ПРИМЕНЯТЬ» — 4 қадам."""

    def __init__(self):
        self.title = pill("КАК ПРИМЕНЯТЬ", 50, WHITE, WINE, None, F_BLACK, r=22)
        self.fn = ImageFont.truetype(F_BLACK, 44)
        self.labels = [pill(s, 54, RASP, WHITE, None, F_XB) for s, _ in STEPS]

    def draw(self, cv, t):
        a = STEPS[0][1] - 0.2
        k = win(t, a, STEPS_END, 0.35, 0.35)
        if k <= 0:
            return
        put(cv, self.title, W / 2, 190 - (1 - k) * 30, k)
        # нүктелер мен сызық
        n = len(STEPS)
        xs = [W / 2 + (i - (n - 1) / 2) * 190 for i in range(n)]
        y = 320
        active = max([i for i, (_, s) in enumerate(STEPS) if t >= s] or [0])
        ov = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        d.rounded_rectangle((xs[0], y - 5, xs[-1], y + 5), 5, fill=(255, 255, 255, 150))
        px = xs[0] + (xs[-1] - xs[0]) * min(1, max(0, (active + ease(min(1, (t - STEPS[active][1]) / 0.4)) - 1)
                                                    ) / (n - 1)) if t >= STEPS[0][1] else xs[0]
        d.rounded_rectangle((xs[0], y - 5, max(xs[0] + 10, px), y + 5), 5, fill=RASP_L + (255,))
        for i, (x, (_, s)) in enumerate(zip(xs, STEPS)):
            on = t >= s
            q = ease_back((t - s) / 0.35, 2.6) if on else 0
            r = 34 + 8 * q * (1 if i == active else 0.5)
            d.ellipse((x - r, y - r, x + r, y + r), fill=(RASP if on else WHITE) + (255,),
                      outline=(255, 255, 255, 255), width=5)
            d.text((x, y + 1), str(i + 1), font=self.fn, fill=(WHITE if on else WINE) + (255,), anchor="mm")
        cv.alpha_composite(with_alpha(ov, k))
        # белсенді қадам атауы
        s = STEPS[active][1]
        u = t - s
        if t >= STEPS[0][1]:
            sp = self.labels[active]
            put(cv, sp, W / 2, 445, k * min(1, u / 0.1), max(0.01, ease_back(u / 0.3, 2.4)))


class Timer:
    """24.8–28.8: «≈20 сек» — айналатын сақина."""

    def __init__(self):
        self.f1 = ImageFont.truetype(F_BLACK, 70)
        self.f2 = ImageFont.truetype(F_XB, 30)

    def draw(self, cv, t):
        a, b = TIMER
        k = win(t, a, b, 0.3, 0.3)
        if k <= 0:
            return
        sz = 230
        im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((8, 8, sz - 8, sz - 8), fill=(255, 255, 255, 235))
        prog = min(1, (t - a) / (b - a - 0.3))
        d.arc((16, 16, sz - 16, sz - 16), -90, -90 + 360 * prog, fill=RASP + (255,), width=16)
        sec = int(round(20 * prog))
        d.text((sz / 2, sz / 2 - 10), f"{sec}", font=self.f1, fill=WINE + (255,), anchor="mm")
        d.text((sz / 2, sz / 2 + 44), "сек", font=self.f2, fill=RASP + (255,), anchor="mm")
        put(cv, drop_shadow(im), 880, 640, k, 0.7 + 0.3 * ease_back((t - a) / 0.4, 2.0))


class Tip:
    """31.4–36.9: кеңес карточкасы."""

    def __init__(self):
        fh = ImageFont.truetype(F_BLACK, 44)
        fb = ImageFont.truetype(F_XB, 50)
        w, h = 900, 250
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), 36, fill=(255, 255, 255, 240))
        d.rounded_rectangle((28, 26, 268, 86), 30, fill=RASP + (255,))
        e = emoji("💡", 46)
        im.alpha_composite(e, (44, 56 - e.height // 2))
        d.text((44 + e.width + 10, 56), "СОВЕТ", font=fh, fill=WHITE + (255,), anchor="lm")
        d.text((34, 118), "сначала — аппаратная", font=fb, fill=WINE + (255,))
        d.text((34, 176), "чистка лица", font=fb, fill=WINE + (255,))
        self.card = drop_shadow(im, 18, 0.45, 10)
        self.ok = pill("я так и сделала", 44, RASP, WHITE, "👌", F_XB)

    def draw(self, cv, t):
        a, b = 31.38, 36.85
        k = win(t, a, b, 0.35, 0.3)
        if k <= 0:
            return
        put(cv, self.card, W / 2 - (1 - ease((t - a) / 0.45)) * 200, 320, k)
        u = t - 35.3
        if u > 0:
            put(cv, self.ok, W / 2 + 180, 480, k * min(1, u / 0.1), max(0.01, ease_back(u / 0.35, 2.4)), -3)


class Hearts:
    def __init__(self, t0=49.6):
        self.t0 = t0
        rnd = random.Random(3)
        self.ims = [emoji(c, 90) for c in "🤍💗🩷"]
        self.ps = [dict(i=rnd.randrange(3), dt=rnd.uniform(0, 1.0), x=rnd.uniform(120, 960),
                        vy=rnd.uniform(380, 560), sc=rnd.uniform(0.6, 1.1), ph=rnd.uniform(0, 6)) for _ in range(16)]

    def draw(self, cv, t):
        for p in self.ps:
            u = t - self.t0 - p["dt"]
            if 0 < u < 2.2:
                a = min(1, u / 0.15) * ease((2.2 - u) / 0.6)
                put(cv, self.ims[p["i"]], p["x"] + 30 * math.sin(u * 3 + p["ph"]), 1250 - p["vy"] * u, a,
                    p["sc"] * (0.5 + 0.5 * ease_back(u / 0.3, 2.5)), 15 * math.sin(u * 4 + p["ph"]))


class Intro:
    """0–2.7: «НАХОДКА» белгісі (видеодағы хукқа қосымша)."""

    def __init__(self):
        self.badge = pill("моя находка", 50, RASP, WHITE, "💎", F_XB)

    def draw(self, cv, t):
        k = win(t, 0.25, 7.6, 0.3, 0.3)
        if k > 0:
            u = t - 0.25
            put(cv, self.badge, W / 2, 230 + 8 * math.sin(t * 2.5), k, max(0.01, ease_back(u / 0.4, 2.4)),
                -3 + 2 * math.sin(t * 1.7))


class Ending:
    def __init__(self):
        self.logo = logo_white(420)
        self.q = pill("Хотите такой же крем?", 52, WHITE, WINE, None, F_XB)
        self.cta = pill("ПИШИТЕ В ДИРЕКТ", 64, RASP, WHITE, "📩", F_BLACK)

    def draw(self, cv, t):
        u = t - 51.58
        if u < 0:
            return
        put(cv, self.logo, W / 2, 190, min(1, u / 0.3), 0.8 + 0.2 * ease_back(u / 0.5, 1.6))
        if u > 0.1:
            put(cv, self.q, W / 2, 370, min(1, (u - 0.1) / 0.1), max(0.01, ease_back((u - 0.1) / 0.35, 2.4)))
        q = t - 52.84
        if q > 0:
            put(cv, self.cta, W / 2, 510 + 6 * math.sin(q * 6), min(1, q / 0.1),
                max(0.01, ease_back(q / 0.35, 2.4)) * (1 + 0.03 * math.sin(q * 7)), -2)


def progress(cv, t):
    d = ImageDraw.Draw(cv, "RGBA")
    d.rounded_rectangle((40, 54, W - 40, 64), 5, fill=(255, 255, 255, 70))
    d.rounded_rectangle((40, 54, 40 + (W - 80) * min(1, t / TOTAL), 64), 5, fill=RASP_L + (255,))


def punch(t):
    z = 0.0
    for p in PUNCH:
        u = t - p
        if 0 <= u < 1.2:
            z = max(z, 0.06 * math.exp(-u * 3.2) * min(1, u / 0.06))
    return 1 + z


def frames():
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-an", "-vf",
                          f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.45,fps={FPS}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    sz, last = W * H * 3, None
    while True:
        raw = p.stdout.read(sz)
        if len(raw) < sz:
            break
        last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        yield last
    while True:
        yield last


def sfx_track(path):
    n = int((TOTAL + 0.5) * M.SR)
    buf = np.zeros(n)
    M.add(buf, M.sparkle(0.06), 0.3)
    for tm in (7.94, 31.38, 51.58):
        M.add(buf, M.whoosh(0.45, 0.16), tm - 0.25)
    pops = [8.12, 11.12, 11.8, 14.52, 17.54, 38.1, 40.18, 44.76, 45.72, 49.66, 52.84, 35.3]
    pops += [s for _, s in STEPS]
    for tm in pops:
        M.add(buf, M.click(0.2), tm)
    for tm in (11.12, 44.76, 49.7, 52.9):
        M.add(buf, M.sparkle(0.06), tm + 0.05)
    st = np.stack([buf, buf], 1)
    pcm = (np.clip(st, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())


def main():
    els = [Intro(), Product(), Chips(), Steps(), Timer(), Tip(), Hearts(), Ending()]
    yy = np.linspace(0, 1, H)[:, None, None]
    grad = (1 - 0.40 * np.clip((0.30 - yy) / 0.30, 0, 1)).astype(np.float32)   # графика оқылуы үшін жоғарғы көлеңке

    def compose(fr, t):
        z = punch(t)
        im = Image.fromarray(fr)
        if z > 1.002:
            cw, ch = W / z, H / z
            im = im.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) * 0.4, (W + cw) / 2,
                                                       (H - ch) * 0.4 + ch))
        a = np.asarray(im).astype(np.float32) / 255
        a = (0.5 + (a - 0.5) * 1.04) * grad
        cv = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
        progress(cv, t)
        for e in els:
            e.draw(cv, t)
        g = ease(t / 0.15) * ease((TOTAL - t) / 0.25)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * g).astype(np.uint8)

    only = os.environ.get("ONLY")
    want = {int(float(s) * FPS): s for s in only.split(",")} if only else None
    n = int(TOTAL * FPS)
    enc = None
    if not want:
        sw = OUT.replace(".mp4", "_sfx.wav")
        sfx_track(sw)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", SRC, "-i", sw, "-filter_complex",
                                "[2:a]volume=0.7[s];[1:a][s]amix=inputs=2:duration=first:normalize=0,"
                                f"afade=t=out:st={TOTAL - 0.3}:d=0.3[a]", "-map", "0:v", "-map", "[a]",
                                "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                               stdin=subprocess.PIPE)
    for fi, fr in zip(range(n), frames()):
        t = fi / FPS
        if want is not None:
            if fi in want:
                Image.fromarray(compose(fr, t)).save(OUT.replace(".mp4", f"_{want[fi]}.png"))
            if fi >= max(want):
                break
            continue
        enc.stdin.write(compose(fr, t).tobytes())
    if enc:
        enc.stdin.close()
        enc.wait()
        os.remove(OUT.replace(".mp4", "_sfx.wav"))
    print("done")


if __name__ == "__main__":
    main()

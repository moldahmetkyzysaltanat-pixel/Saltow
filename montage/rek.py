"""TANNUR — шынайы пікір рилсі, «рекке» арналған монтаж (1080×1920, 59 с).

• 0–2.6 с: хук — «ҚЫМБАТ БРЕНДКЕ АРТЫҚ ТӨЛЕП ЖҮРМІЗ БЕ? 🤔» (поп + shake);
• TikTok-стиль субтитр: 2–4 сөздік бөліктер, ақ мәтін + қара контур, кілт сөздер малиновый «таблеткада»;
• кілт сәттерде эмодзи-стикерлер, кадрдың «punch-in» жақындауы;
• 36.6–39.5 с: «Bobbi Brown ≈ Таннұр» салыстыру карточкасы;
• жоғарыда прогресс-жолақ (retention), соңында CTA «Комментке жаз 👇» + Tannur логотипі;
• дыбыс: бастапқы дауыс + SFX (whoosh, pop, sparkle — music.py).
Қолдануы: python3 rek.py <src.mp4> <out.mp4>     ONLY=1.0,20.0 — тест кадрлар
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

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
TOTAL = 59.3
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK, F_XB = FD + "InterDisplay-Black.otf", FD + "InterDisplay-ExtraBold.otf"
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
RASP = (176, 30, 86)
RASP_L = (236, 92, 146)
WINE = (110, 26, 52)
CAP_Y = 880                       # субтитр ортасы (стикер-адамнан жоғары)

# (басы, мәтін) — *сөз* малиновый таблеткада; соңы — келесі бөліктің басы немесе END
CAPS = [
    (0.00, "Достар,"), (0.50, "бүгін Ару Абирова"), (1.68, "жарнамалап жүрген"), (2.38, "*Таннұр* бренді"),
    (3.42, "туралы бөліскім"), (3.92, "келіп тұр сіздермен"), (4.52, None),
    (4.74, "Басында ойладым:"), (5.74, "бұл, наверное,"), (6.48, "*распиаренный*"), (6.94, "какой-то бренд"),
    (7.46, None),
    (8.14, "Мен көңілімде:"), (9.18, "мүмкін аса"), (9.68, "шықпайтын шығар деп,"), (10.38, "сонда да"),
    (10.68, "тапсырыс беріп"), (11.44, "көрдім шампунін"), (12.04, None),
    (12.18, "Шампуні"), (13.10, "*қымбат* шампуньдардан"), (14.14, "ешқандай"), (15.04, "қалыспайды!"),
    (15.38, None),
    (16.16, "Оны жуғаннан кейін"), (17.14, "мен байқадым:"), (17.70, None),
    (18.34, "шашым"), (18.78, "*кератиннен* шыққан сияқты,"), (20.20, "*салоннан* шыққан сияқты,"),
    (21.08, "күшті жылтырайды!"), (22.28, None),
    (22.64, "Одан кейін"), (23.32, "бүкіл косметикасына"), (23.98, "тапсырыс беріп көрдім."), (24.80, None),
    (25.04, "Особенно"), (25.48, "*тональный крем*"), (25.96, "мне очень понравился"), (26.60, None),
    (26.70, "Он как будто"), (27.60, "*перекрывает*"), (28.30, "все несовершенства кожи,"), (29.34, None),
    (29.86, "как *Estée Lauder*,"), (30.90, "маған қатты ұнады."), (31.90, None),
    (32.24, "И ещё крем."), (33.34, "Кремі, иісі,"), (35.30, "тоже текстурасы —"),
    (36.60, "бәрі *Bobbi Brown*-ға ұқсайды"), (37.44, "а *Bobbi Brown* кремі"), (38.56, "өте *қымбат*!"),
    (39.52, None),
    (39.74, "Сол маған"), (40.48, "қатты ұнап қалды,"), (40.98, "мен ойлап қалдым:"), (41.54, None),
    (41.60, "мүмкін біз"), (42.20, "сондай *танымал* брендтерге"), (44.08, None),
    (44.72, "просто за имя,"), (45.64, "наверное,"), (45.90, "*переплачиваем*"), (46.56, "потому что"),
    (46.98, "*Таннұр* брендінің"), (48.18, "өнімдері"), (48.70, None),
    (49.66, "ешқандай да"), (50.10, "кем болмады!"), (50.90, "Оған мен өзім"), (51.36, "таң қалдым."),
    (51.82, None),
    (52.16, "Кеңес бермеймін,"), (53.42, "ол туралы"), (53.96, "айтпаймын да..."), (55.16, "*Таннұр* бренді,"),
    (56.12, "мен ойлаймын,"), (56.88, "это *находка*"), (57.92, "на сегодняшний день!"), (58.80, None),
]
POPS = [  # (уақыт, эмодзи, x, y) — кілт сәттердегі стикерлер
    (6.48, "🤔", 820, 700), (13.10, "💸", 830, 690), (18.78, "✨", 200, 700), (21.08, "🔥", 840, 700),
    (25.48, "😍", 210, 700), (29.86, "💄", 840, 690), (45.90, "🤯", 830, 700), (50.10, "👏", 220, 700),
    (51.36, "😳", 840, 690), (56.98, "💎", 830, 690),
]
PUNCH = [0.0, 6.48, 13.10, 18.78, 21.08, 25.48, 38.56, 45.90, 50.10, 56.98]   # кадр жақындауы
CMP = (36.6, 39.6)                # салыстыру карточкасы
CTA = 56.9


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.8):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


def with_alpha(im, k):
    if k >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    return im


def put(cv, im, x, y, alpha=1.0, scale=1.0, rot=0.0):
    """(x, y) — спрайттың ортасы."""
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


def drop_shadow(im, r=12, a=0.5, dy=8, col=(20, 4, 12)):
    p = 2 * r
    out = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0))
    m = Image.new("L", out.size, 0)
    m.paste(im.getchannel("A"), (p, p + dy))
    sh = Image.new("RGBA", out.size, col + (255,))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a)))
    out.alpha_composite(sh)
    out.alpha_composite(im, (p, p))
    return out


def caption_sprite(txt, f, maxw=960):
    """Бір субтитр бөлігі: ақ мәтін + қара контур; *сөз* — малиновый таблетка."""
    segs, hi = [], False
    for part in txt.split("*"):
        if part:
            segs.append((part, hi))
        hi = not hi
    d = ImageDraw.Draw(Image.new("L", (1, 1)))
    asc, desc = f.getmetrics()
    st = 9
    pw, ph = 26, 10
    widths = [d.textlength(s, font=f) + (2 * pw if h else 0) for s, h in segs]
    w = int(sum(widths)) + 2 * st + 20
    h = asc + desc + 2 * ph + 2 * st + 10
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dd = ImageDraw.Draw(im)
    x = st + 10
    for (s, hl), sw in zip(segs, widths):
        if hl:
            dd.rounded_rectangle((x, st, x + sw, h - st - 6), 22, fill=RASP + (255,))
            dd.text((x + pw, st + ph), s, font=f, fill=(255, 255, 255, 255))
        else:
            dd.text((x, st + ph), s, font=f, fill=(255, 255, 255, 255), stroke_width=st,
                    stroke_fill=(15, 8, 12, 255))
        x += sw
    if im.width > maxw:
        k = maxw / im.width
        im = im.resize((maxw, int(im.height * k)), Image.LANCZOS)
    return drop_shadow(im, 10, 0.45, 6)


class Captions:
    def __init__(self):
        f = ImageFont.truetype(F_BLACK, 84)
        self.items = []
        for i, (t, txt) in enumerate(CAPS):
            if txt is None:
                continue
            end = CAPS[i + 1][0] if i + 1 < len(CAPS) else TOTAL
            self.items.append((t, end, caption_sprite(txt, f)))

    def draw(self, cv, t):
        for st, en, sp in self.items:
            if st <= t < en + 0.08:
                q = (t - st) / 0.16
                k = ease_back(q, 2.6)
                a = min(1, q * 2) * (1 - max(0, (t - en) / 0.08))
                put(cv, sp, W / 2, CAP_Y + (1 - ease(q)) * 22, a, 0.78 + 0.22 * k)


class Hook:
    def __init__(self):
        f1 = ImageFont.truetype(F_BLACK, 104)
        f2 = ImageFont.truetype(F_BLACK, 92)
        self.l1 = self.pill("ҚЫМБАТ БРЕНДКЕ", f1, RASP, (255, 255, 255))
        self.l2 = self.pill("АРТЫҚ ТӨЛЕП ЖҮРМІЗ БЕ?", f2, (255, 255, 255), WINE)
        self.e = emoji("🤔", 130)

    @staticmethod
    def pill(txt, f, bg, fg):
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        l, t, r, b = d.textbbox((0, 0), txt, font=f)
        w, h = r - l + 70, b - t + 50
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dd = ImageDraw.Draw(im)
        dd.rounded_rectangle((0, 0, w - 1, h - 1), 26, fill=bg + (255,))
        dd.text((35 - l, 25 - t), txt, font=f, fill=fg + (255,))
        if im.width > 1000:
            im = im.resize((1000, int(im.height * 1000 / im.width)), Image.LANCZOS)
        return drop_shadow(im, 16, 0.5, 10)

    def draw(self, cv, t):
        end = 2.7
        if t > end + 0.3:
            return
        out = ease((t - end) / 0.3)
        k1 = ease_back(t / 0.3, 2.4)
        sh = 7 * math.sin(t * 60) * math.exp(-t * 6)
        put(cv, self.l1, W / 2 + sh, 470, min(1, t / 0.1) * (1 - out), max(0.01, k1) * (1 - 0.2 * out), -2.5)
        q = t - 0.25
        if q > 0:
            k2 = ease_back(q / 0.3, 2.4)
            put(cv, self.l2, W / 2 - sh, 610, min(1, q / 0.1) * (1 - out), max(0.01, k2) * (1 - 0.2 * out), 1.5)
        q = t - 0.6
        if q > 0:
            put(cv, self.e, 900, 380, min(1, q / 0.1) * (1 - out), max(0.01, ease_back(q / 0.35, 2.6)),
                12 * math.sin(t * 5))


class Pops:
    def __init__(self):
        self.ims = {c: emoji(c, 150) for _, c, _, _ in POPS}

    def draw(self, cv, t):
        for tm, c, x, y in POPS:
            u = t - tm
            if 0 <= u < 1.6:
                k = ease_back(u / 0.32, 2.8)
                a = min(1, u / 0.08) * ease((1.6 - u) / 0.3)
                put(cv, self.ims[c], x, y - 30 * ease(u / 1.6), a, max(0.01, k), 14 * math.sin(u * 7) * math.exp(-u))


class Compare:
    """«Bobbi Brown ≈ Таннұр» — салыстыру карточкасы."""

    def __init__(self):
        fb = ImageFont.truetype(F_BLACK, 54)
        fs = ImageFont.truetype(F_XB, 40)
        w, h = 940, 300
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), 40, fill=(255, 255, 255, 245))
        d.rounded_rectangle((w // 2 + 10, 14, w - 14, h - 14), 30, fill=RASP + (255,))
        for x0, x1, name, sub, col, sc in ((14, w // 2 - 10, "Bobbi Brown", "өте қымбат", WINE, (120, 100, 110)),
                                           (w // 2 + 10, w - 14, "Таннұр", "сапасы сондай", (255, 255, 255),
                                            (255, 220, 235))):
            cx = (x0 + x1) / 2
            tw = d.textlength(name, font=fb)
            d.text((cx - tw / 2, 70), name, font=fb, fill=col + (255,))
            sw = d.textlength(sub, font=fs)
            d.text((cx - sw / 2, 160), sub, font=fs, fill=sc + (255,))
        self.card = drop_shadow(im, 20, 0.5, 12)
        self.e1, self.e2 = emoji("💸", 86), emoji("💜", 86)
        self.eq = Image.new("RGBA", (110, 110), (0, 0, 0, 0))
        dq = ImageDraw.Draw(self.eq)
        dq.ellipse((0, 0, 109, 109), fill=(255, 255, 255, 255), outline=RASP + (255,), width=6)
        fq = ImageFont.truetype(F_BLACK, 70)
        dq.text((55, 52), "≈", font=fq, fill=RASP + (255,), anchor="mm")

    def draw(self, cv, t):
        a0, a1 = CMP
        if not (a0 <= t < a1 + 0.3):
            return
        u = t - a0
        out = ease((t - a1) / 0.3)
        k = ease_back(u / 0.4, 1.6)
        y = 470 + (1 - ease(u / 0.4)) * -80
        put(cv, self.card, W / 2, y, min(1, u / 0.12) * (1 - out), 0.85 + 0.15 * k)
        q = u - 0.35
        if q > 0:
            put(cv, self.eq, W / 2, y, min(1, q / 0.1) * (1 - out), max(0.01, ease_back(q / 0.3, 3)))
        q = u - 0.95
        if q > 0:
            put(cv, self.e1, W / 2 - 400, y - 150, (1 - out), max(0.01, ease_back(q / 0.3, 3)), -12)
        q = u - 1.25
        if q > 0:
            put(cv, self.e2, W / 2 + 400, y - 150, (1 - out), max(0.01, ease_back(q / 0.3, 3)), 12)


class Ending:
    def __init__(self):
        f = ImageFont.truetype(F_BLACK, 66)
        self.cta = Hook.pill("Сен қолданып көрдің бе?", f, (255, 255, 255), WINE)
        self.cta2 = Hook.pill("КОММЕНТКЕ ЖАЗ", ImageFont.truetype(F_BLACK, 70), RASP, (255, 255, 255))
        self.arrow = emoji("👇", 110)
        lg = Image.open(os.path.join(HERE, "gfx", "tannur_logo_white.png"))
        self.logo = drop_shadow(lg.resize((420, int(lg.height * 420 / lg.width)), Image.LANCZOS), 14, 0.55, 6)

    def draw(self, cv, t):
        u = t - CTA
        if u < 0:
            return
        put(cv, self.logo, W / 2, 330, min(1, u / 0.3), 0.8 + 0.2 * ease_back(u / 0.5, 1.6))
        q = u - 0.25
        if q > 0:
            put(cv, self.cta, W / 2, 560, min(1, q / 0.1), max(0.01, ease_back(q / 0.3, 2.4)))
        q = u - 0.5
        if q > 0:
            put(cv, self.cta2, W / 2, 690, min(1, q / 0.1), max(0.01, ease_back(q / 0.3, 2.4)), -2)
            put(cv, self.arrow, W / 2 + self.cta2.width / 2 + 10, 690 + 14 * math.sin(q * 8), min(1, q / 0.1),
                max(0.01, ease_back(q / 0.3, 2.4)))


def progress(cv, t):
    d = ImageDraw.Draw(cv, "RGBA")
    d.rounded_rectangle((40, 54, W - 40, 64), 5, fill=(255, 255, 255, 70))
    d.rounded_rectangle((40, 54, 40 + (W - 80) * min(1, t / TOTAL), 64), 5, fill=RASP_L + (255,))


def punch(t):
    z = 0.0
    for p in PUNCH:
        u = t - p
        if 0 <= u < 1.2:
            z = max(z, 0.07 * math.exp(-u * 3.2) * min(1, u / 0.06))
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
    M.add(buf, M.whoosh(0.5, 0.22), 0.0)
    M.add(buf, M.impact(0.30), 0.02)
    M.add(buf, M.click(0.25), 0.27)
    for tm, *_ in POPS:
        M.add(buf, M.click(0.22), tm)
        M.add(buf, M.sparkle(0.04), tm + 0.03)
    M.add(buf, M.whoosh(0.45, 0.18), CMP[0] - 0.2)
    M.add(buf, M.sparkle(0.07), CMP[0] + 0.4)
    M.add(buf, M.whoosh(0.45, 0.16), CTA - 0.15)
    M.add(buf, M.sparkle(0.07), CTA + 0.3)
    st = np.stack([buf, buf], 1)
    pcm = (np.clip(st, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())


def main():
    caps, hook, pops, cmp_, end = Captions(), Hook(), Pops(), Compare(), Ending()
    yy = np.linspace(0, 1, H)[:, None, None]
    grad = ((1 - 0.35 * np.clip((0.10 - yy) / 0.10, 0, 1))).astype(np.float32)

    def compose(fr, t):
        z = punch(t)
        im = Image.fromarray(fr)
        if z > 1.002:
            cw, ch = W / z, H / z
            im = im.resize((W, H), Image.BICUBIC, box=((W - cw) / 2, (H - ch) * 0.4, (W + cw) / 2,
                                                       (H - ch) * 0.4 + ch))
        a = np.asarray(im).astype(np.float32) / 255
        a = (0.5 + (a - 0.5) * 1.05) * grad
        dim = 0.35 * ease((t - CTA) / 0.4)
        a = a * (1 - dim)
        cv = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
        progress(cv, t)
        hook.draw(cv, t)
        cmp_.draw(cv, t)
        pops.draw(cv, t)
        caps.draw(cv, t)
        end.draw(cv, t)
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
                                "[1:a]volume=1.0[v];[2:a]volume=0.7[s];[v][s]amix=inputs=2:duration=first:normalize=0,"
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

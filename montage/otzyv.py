"""TANNUR — «Кері байланыс» рилсі (1080×1920): өнім видеосы + клиент пікірлері (чат-хабарламалар).

Скриншоттағы ақ хабарламалар (bubble1-3.png) чаттағыдай «жазып жатыр…» нүктелерінен кейін кезекпен шығады,
«3 күн» сөздері малиновый маркермен белгіленеді, астында — ақ жазулар (кері байланыс, @аккаунттар, тақырып).
Қолдануы: python3 otzyv.py <media_dir> <out.mp4>    (media_dir: src.mp4, bubble1-3.png, heart.png)
          ONLY=2.0,9.0 — тест кадрлар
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
SPEED = 0.53
TOTAL = 15.0
FD = "/usr/share/fonts/opentype/inter/"
F_BOLD = FD + "InterDisplay-Bold.otf"
F_PLAY = os.path.join(HERE, "gfx", "PlayfairDisplay-Italic.ttf")
F_VIBES = os.path.join(HERE, "gfx", "GreatVibes.ttf")
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
RASP = (176, 30, 86)
MARK = (255, 168, 205)          # маркер (multiply)

BUBBLES = [  # (файл, «жазып жатыр» басы, хабарлама шығуы)
    ("bubble1.png", 1.2, 1.8),
    ("bubble2.png", 3.9, 4.4),
    ("bubble3.png", 5.4, 6.0),
]
MARKS = [  # bubble3 ішіндегі маркер (x0, y0, x1, y1 — bubble3 координатасы), уақыт
    ((306, 128, 680, 174), 7.3),
    ((206, 234, 642, 280), 8.0),
]
BW = 960                         # хабарлама ені (экранда)
BX, BY0, GAP = (W - BW) // 2, 300, 20


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.7):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


def with_alpha(im, k):
    if k >= 0.999:
        return im
    im = im.copy()
    im.putalpha(im.getchannel("A").point(lambda v: int(v * k)))
    return im


def put(cv, im, x, y, alpha=1.0, blur=0.0, scale=1.0, origin=None):
    """origin — масштабтау нүктесі (спрайт ішіндегі үлесі), әдепкі — ортасы."""
    if alpha <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        w, h = im.size
        ox, oy = origin or (0.5, 0.5)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        im = im.resize((nw, nh), Image.BICUBIC)
        x, y = x + (w - nw) * ox, y + (h - nh) * oy
    if blur > 0.4:
        p = int(blur * 3)
        big = Image.new("RGBA", (im.width + 2 * p, im.height + 2 * p), (0, 0, 0, 0))
        big.paste(im, (p, p))
        im, x, y = big.filter(ImageFilter.GaussianBlur(blur)), x - p, y - p
    cv.alpha_composite(with_alpha(im, alpha), (int(round(x)), int(round(y))))


def text_sprite(txt, f, fill=(255, 255, 255), pad=30, shadow=0.6):
    asc, desc = f.getmetrics()
    w = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f)) + 2 * pad + 8
    m = Image.new("L", (w, asc + desc + 2 * pad), 0)
    ImageDraw.Draw(m).text((pad, pad), txt, font=f, fill=255)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", m.size, (20, 6, 14, 255))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * shadow)))
        im.alpha_composite(sh)
    fg = Image.new("RGBA", m.size, fill + (255,))
    fg.putalpha(m)
    im.alpha_composite(fg)
    return im


def emoji(ch, size):
    f = ImageFont.truetype(F_EMOJI, 109)
    im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 10), ch, font=f, embedded_color=True)
    im = im.crop(im.getbbox())
    s = size / im.height
    return im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)


def shadowed(im, r=18, a=0.35, dy=10):
    out = Image.new("RGBA", (im.width + 2 * r * 2, im.height + 2 * r * 2), (0, 0, 0, 0))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 0))
    m = Image.new("L", out.size, 0)
    m.paste(im.getchannel("A"), (2 * r, 2 * r + dy))
    sh = Image.new("RGBA", out.size, (25, 5, 15, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a)))
    out.alpha_composite(sh)
    out.alpha_composite(im, (2 * r, 2 * r))
    return out, 2 * r


class Chat:
    def __init__(self):
        self.items = []
        y = BY0
        for i, (fn, tt, ts) in enumerate(BUBBLES):
            b = Image.open(f"{SRC}/{fn}").convert("RGBA")
            if i == 2:   # төменгі сол бұрыштағы жүрек стикерінің қалдығын тазарту
                a = np.asarray(b.getchannel("A")).copy()
                a[336:, :90] = 0
                b.putalpha(Image.fromarray(a))
            s = BW / b.width if i != 1 else BW / 867   # бәрі бір масштабта (ең кең хабарлама бойынша)
            b = b.resize((int(b.width * s), int(b.height * s)), Image.LANCZOS)
            self.items.append([b, tt, ts, y, s])
            y += b.height + GAP
        self.end_y = y
        self.heart = Image.open(f"{SRC}/heart.png").convert("RGBA")

    def marked(self, b, s, t):
        """bubble3 + маркер (multiply — мәтін қара күйінде қалады)."""
        out = b
        for (x0, y0, x1, y1), tm in MARKS:
            q = ease((t - tm) / 0.45)
            if q <= 0:
                continue
            if out is b:
                out = b.copy()
            ov = Image.new("RGB", out.size, (255, 255, 255))
            ImageDraw.Draw(ov).rounded_rectangle((x0 * s, y0 * s + 4, (x0 + (x1 - x0) * q) * s, y1 * s - 2), 10,
                                                 fill=MARK)
            rgb = Image.fromarray((np.asarray(out.convert("RGB")).astype(np.float32) *
                                   np.asarray(ov).astype(np.float32) / 255).astype(np.uint8))
            rgb.putalpha(out.getchannel("A"))
            out = rgb
        return out

    def typing(self, cv, x, y, t, k):
        w, h = 150, 84
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), 28, fill=(255, 255, 255, 255))
        for i in range(3):
            ph = (t * 3.2 - i * 0.28) % 1.0
            a = 0.35 + 0.65 * max(0, math.sin(ph * math.pi))
            cy = h / 2 - 6 * max(0, math.sin(ph * math.pi))
            cx = 42 + i * 33
            d.ellipse((cx - 10, cy - 10, cx + 10, cy + 10), fill=(140, 140, 150, int(255 * a)))
        sp, o = shadowed(im)
        put(cv, sp, x - o, y - o, k, 0, 0.6 + 0.4 * ease_back(k), (0.1, 0.5))

    def draw(self, cv, t, fade=1.0):
        for i, (b, tt, ts, y, s) in enumerate(self.items):
            if t >= tt and t < ts:      # «жазып жатыр…»
                k = ease((t - tt) / 0.2) * ease((ts - t) / 0.1)
                self.typing(cv, BX, y, t, k)
            if t >= ts:
                k = ease_back((t - ts) / 0.42, 1.5)
                bb = self.marked(b, s, t) if i == 2 else b
                sp, o = shadowed(bb)
                put(cv, sp, BX - o, y - o + (1 - min(ease((t - ts) / 0.35), 1)) * 30,
                    min(ease((t - ts) / 0.2), 1) * fade, 0, 0.82 + 0.18 * k, (0.06, 1.0))
        # жүрек стикері
        tk = 8.7
        if t >= tk:
            k = ease_back((t - tk) / 0.45, 2.4)
            wob = 6 * math.sin((t - tk) * 5) * math.exp(-(t - tk) * 1.5)
            hs = self.heart.resize((int(self.heart.width * 1.3), int(self.heart.height * 1.3)), Image.LANCZOS)
            hs = hs.rotate(wob, Image.BICUBIC, expand=True)
            put(cv, hs, BX + 20, self.end_y - 6, min(1, (t - tk) / 0.15) * fade, 0, max(k, 0.01))


class Texts:
    def __init__(self, chat_end):
        fp = ImageFont.truetype(F_PLAY, 96)
        fp.set_variation_by_axes([500])
        self.head = text_sprite("Кері байланыс", fp, shadow=0.55)
        self.e_star = emoji("💫", 80)
        fv = ImageFont.truetype(F_VIBES, 76)
        self.h1 = text_sprite("@tannur_halal_cosmetics", fv, shadow=0.6, pad=24)
        self.h2 = text_sprite("@saltowymm", fv, shadow=0.6, pad=24)
        fb = ImageFont.truetype(F_BOLD, 92)
        self.t1 = text_sprite("Таннұр өнімдеріне", fb, shadow=0.65)
        self.t2 = text_sprite("шынайы лебіздер", fb, shadow=0.65)
        self.e_love = emoji("😍", 104)
        self.hy = chat_end + 40

    def draw(self, cv, t, fade=1.0):
        # тақырып
        k = ease((t - 0.15) / 0.55)
        if k > 0:
            x = (W - self.head.width - self.e_star.width + 10) / 2
            put(cv, self.head, x, 120 + (1 - k) * 20, k * fade, (1 - k) * 12)
            ke = ease_back((t - 0.6) / 0.5, 2.2)
            if ke > 0:
                put(cv, self.e_star, x + self.head.width - 20, 160, min(1, (t - 0.6) / 0.15) * fade, 0,
                    max(ke, 0.01), (0.5, 0.5))
        # аккаунттар — оң жақта, сызылып шығатын асты сызықпен
        for i, (sp, tm) in enumerate(((self.h1, 9.3), (self.h2, 9.65))):
            q = ease((t - tm) / 0.5)
            if q <= 0:
                continue
            x = W - 70 - sp.width + 24 if i == 0 else W - 70 - (self.h1.width - 48) / 2 - sp.width / 2 - 24 + 24
            y = self.hy + i * 92
            put(cv, sp, x, y + (1 - q) * 14, q * fade, (1 - q) * 6)
            d = ImageDraw.Draw(cv, "RGBA")
            ul = (sp.width - 48) * ease((t - tm - 0.25) / 0.5)
            d.line([(x + 24, y + sp.height - 30), (x + 24 + ul, y + sp.height - 30)], fill=(255, 255, 255,
                                                                                            int(230 * fade)), width=3)
        # негізгі жазу
        ty = 1340
        for i, (sp, tm) in enumerate(((self.t1, 10.2), (self.t2, 10.45))):
            q = ease((t - tm) / 0.45)
            if q > 0:
                put(cv, sp, (W - sp.width) / 2, ty + i * 112 + (1 - q) * 26, q * fade, (1 - q) * 14, 1.05 - 0.05 * q)
        ke = ease_back((t - 11.0) / 0.5, 2.4)
        if ke > 0:
            put(cv, self.e_love, (W - self.e_love.width) / 2, ty + 250, min(1, (t - 11.0) / 0.15) * fade, 0,
                max(ke, 0.01))


def frames():
    vf = f"setpts=PTS/{SPEED},minterpolate=fps={FPS}:mi_mode=blend,scale={W}:{H}:flags=lanczos,unsharp=5:5:0.5"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{SRC}/src.mp4", "-an", "-vf", vf, "-f", "rawvideo",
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


def main():
    chat = Chat()
    texts = Texts(chat.end_y)
    logo = Image.open(os.path.join(HERE, "gfx", "tannur_logo_white.png"))
    logo = logo.resize((620, int(logo.height * 620 / logo.width)), Image.LANCZOS)
    yy = np.linspace(0, 1, H)[:, None, None]

    def compose(fr, t):
        # фон: 0.8 с-тан бастап күңгірттеледі (оқылуы үшін), соңында логотип үшін одан әрі
        dim = 0.42 * ease((t - 0.6) / 0.8) + 0.2 * ease((t - 13.0) / 0.5)
        grad = 1 - 0.18 * np.clip((0.12 - yy) / 0.12, 0, 1)
        a = fr.astype(np.float32) * (1 - dim) * grad
        cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
        fade = 1 - ease((t - 13.0) / 0.45)
        if fade > 0.01:
            chat.draw(cv, t, fade)
            texts.draw(cv, t, fade)
        k = ease((t - 13.25) / 0.5)
        if k > 0:
            put(cv, logo, (W - logo.width) / 2, H * 0.45 - logo.height / 2, k, (1 - k) * 12, 0.94 + 0.06 * k)
        out = np.asarray(cv.convert("RGB")).astype(np.float32)
        return out * min(ease(t / 0.25), ease((TOTAL - t) / 0.35))

    only = os.environ.get("ONLY")
    want = {int(float(s) * FPS): s for s in only.split(",")} if only else None
    enc = None
    if not want:
        # музыка: бастапқы 8 с екі рет, жұмсақ қосылып (acrossfade), соңы басылады
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", f"{SRC}/src.mp4", "-i", f"{SRC}/src.mp4",
                                "-filter_complex", f"[1:a][2:a]acrossfade=d=0.8[m];[m]afade=t=out:st={TOTAL - 1.2}:d=1.2[a]",
                                "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL),
                                "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for fi, fr in zip(range(int(TOTAL * FPS)), frames()):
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

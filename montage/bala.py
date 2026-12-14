"""«Не болды мынау?» — тік рилс (1080×1920), дыбыссыз, MOTION_STYLE (Inter Display, Royal Violet).

Қолдануы: python3 bala.py <src.mp4> <out.mp4>      ONLY=3.0,10.5 — тест кадрлар
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 24
SPEED = 0.66                      # 8 с → ~12 с, жазуды оқып үлгеру үшін
TOTAL = round(8.0 / SPEED - 0.15, 2)
FD = "/usr/share/fonts/opentype/inter/"
F_BLACK, F_BOLD, F_SEMI = FD + "InterDisplay-Black.otf", FD + "InterDisplay-Bold.otf", FD + "InterDisplay-SemiBold.otf"
ACC, ACC_L, GLOW = (124, 58, 237), (167, 139, 250), (139, 92, 246)

LINES = [  # (негізгі мәтін, екпін бөлік, шығу уақыты)
    ("Тұңғышым", "12 жас", 0.45),
    ("Екіншім", "10 жас", 1.85),
    ("Ұлым", "7 жас", 3.25),
    ("Қолымдағы", "2 жас", 4.65),
    ("Бесіктегі", "ішімдегі балам", 6.05),
    ("Ішімдегі", "1,5 ай", 7.45),
]
T_OUT = 9.0          # тізім кетеді
T_BIG = 9.15         # «Не болды мынау?»


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.6):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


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
    w, h = x1 - x0, y1 - y0
    if k <= 0.01 or w < 4:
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


def text_sprite(txt, f, fill=(255, 255, 255), pad=24, shadow=0.0):
    asc, desc = f.getmetrics()
    w = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f)) + 2 * pad + 4
    m = Image.new("L", (w, asc + desc + 2 * pad), 0)
    ImageDraw.Draw(m).text((pad, pad), txt, font=f, fill=255)
    im = Image.new("RGBA", m.size, (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", m.size, (0, 0, 0, 255))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * shadow)))
        im.alpha_composite(sh)
    fg = Image.new("RGBA", m.size, fill + (255,))
    fg.putalpha(m)
    im.alpha_composite(fg)
    return im


def grad_sprite(txt, f, pad=60, tracking=-0.03):
    """Үлкен кілт сөз: #A78BFA→#7C3AED градиент, glow, жұмсақ көлеңке."""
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
    g = np.clip((gy - pad / h - 0.05) / (1 - 2 * pad / h), 0, 1)[..., None]
    col = (np.array(ACC_L, np.float32) * (1 - g) + np.array(ACC, np.float32) * g) * np.ones((1, w, 1))
    fg = Image.fromarray(col.astype(np.uint8)).convert("RGBA")
    fg.putalpha(m)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sh = Image.new("RGBA", (w, h), (10, 4, 24, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(16)).point(lambda v: int(v * 0.6)))
    im.alpha_composite(sh)
    gl = Image.new("RGBA", (w, h), GLOW + (255,))
    gl.putalpha(m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: int(v * 0.5)))
    im.alpha_composite(gl)
    im.alpha_composite(fg)
    return im, pad


class Stack:
    """Нөмірленген шыны карточкалар — кезекпен шығады, жаңасы күлгін «белсенді»."""
    X, Y0, PH, GAP, PW = 70, 1010, 100, 18, W - 140

    def __init__(self):
        self.fa = font_semi = ImageFont.truetype(F_SEMI, 50)
        self.fb = ImageFont.truetype(F_BOLD, 52)
        self.fn = ImageFont.truetype(F_BOLD, 36)
        self.spr = []
        for i, (a, b, _) in enumerate(LINES):
            self.spr.append((text_sprite(a, font_semi), text_sprite(b, self.fb, fill=(255, 255, 255)),
                             text_sprite(str(i + 1), self.fn)))

    def draw(self, cv, t):
        out = ease((T_OUT + 0.35 - t) / 0.35)
        if out <= 0:
            return
        for i, ((_, _, ti), (sa, sb, sn)) in enumerate(zip(LINES, self.spr)):
            if t < ti:
                continue
            k = ease((t - ti) / 0.4)
            kb = ease_back((t - ti) / 0.5)
            nxt = LINES[i + 1][2] if i + 1 < len(LINES) else T_OUT
            act = ease((t - ti) / 0.25) * (1 - ease((t - nxt) / 0.35))
            kk = k * out
            y = self.Y0 + i * (self.PH + self.GAP) + (1 - k) * 26
            x = self.X - (1 - k) * 30
            sc = 0.94 + 0.06 * kb + 0.02 * act
            w = self.PW * sc
            box = (x + (self.PW - w) / 2, y, x + (self.PW + w) / 2, y + self.PH)
            if act > 0.05:
                g = Image.new("RGBA", (int(w) + 140, self.PH + 140), (0, 0, 0, 0))
                ImageDraw.Draw(g).rounded_rectangle((70, 70, 70 + w, 70 + self.PH), self.PH // 2,
                                                    fill=GLOW + (int(140 * act * kk),))
                cv.alpha_composite(g.filter(ImageFilter.GaussianBlur(24)), (int(box[0] - 70), int(box[1] - 70)))
            glass(cv, box, self.PH // 2, kk, active=act * 0.85)
            d = ImageDraw.Draw(cv, "RGBA")
            cx, cy = box[0] + 52, y + self.PH / 2
            d.ellipse((cx - 30, cy - 30, cx + 30, cy + 30),
                      fill=(255, 255, 255, int(255 * kk)) if act > 0.5 else ACC + (int(255 * kk),))
            num = sn if act <= 0.5 else text_sprite(str(i + 1), self.fn, fill=ACC)
            put(cv, num, cx - num.width / 2, cy - num.height / 2 - 2, kk)
            tx = box[0] + 104
            put(cv, sa, tx - 24, cy - sa.height / 2 - 2, kk, (1 - k) * 6)
            bx = box[2] - 36 - (sb.width - 48)
            put(cv, sb, bx - 24, cy - sb.height / 2 - 2, kk * ease((t - ti - 0.15) / 0.35), (1 - k) * 6)
        # жоғарыда шағын «есептегіш» — неше бала саналды
        n = sum(1 for _, _, ti in LINES if t >= ti)


class Big:
    def __init__(self):
        f = ImageFont.truetype(F_BLACK, 150)
        self.l1, self.p = grad_sprite("НЕ БОЛДЫ", f)
        self.l2, _ = grad_sprite("МЫНАУ?", ImageFont.truetype(F_BLACK, 190))

    def draw(self, cv, t):
        if t < T_BIG:
            return
        k1 = ease((t - T_BIG) / 0.4)
        k2 = ease((t - T_BIG - 0.3) / 0.4)
        end = ease((TOTAL - t) / 0.4)
        sh = 0.0
        if 0 < t - T_BIG - 0.3 < 0.45:      # «МЫНАУ?» — жеңіл шайқалу
            sh = 7 * np.sin((t - T_BIG) * 60) * (1 - (t - T_BIG - 0.3) / 0.45)
        cy = 1240
        for im, k, y in ((self.l1, k1, cy - 150), (self.l2, k2, cy + 20)):
            if k <= 0:
                continue
            put(cv, im, (W - im.width) / 2 + (sh if im is self.l2 else 0), y - self.p, k * end, (1 - k) * 18,
                1.06 - 0.06 * k)


_SCR = None


def compose(fr, t, gfx):
    global _SCR
    if _SCR is None:   # төменгі жартысына жұмсақ күңгірттеу — жазу оқылуы үшін
        yy = np.linspace(0, 1, H)[:, None, None]
        _SCR = (1 - 0.42 * np.clip((yy - 0.45) / 0.55, 0, 1) ** 1.2).astype(np.float32)
    dim = 1.0
    if t > T_OUT:  # соңғы сөзде фон сәл күңгірттеледі
        dim = 1 - 0.25 * ease((t - T_OUT) / 0.5)
    a = fr.astype(np.float32) * (_SCR * dim)
    cv = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")
    for g in gfx:
        g.draw(cv, t)
    k = min(ease(t / 0.4), ease((TOTAL - t) / 0.5))
    out = np.asarray(cv.convert("RGB")).astype(np.float32) * k
    return out.astype(np.uint8)


def frames():
    vf = f"setpts=PTS/{SPEED},minterpolate=fps={FPS}:mi_mode=blend,scale={W}:{H}"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-"], stdout=subprocess.PIPE)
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
    gfx = [Stack(), Big()]
    only = os.environ.get("ONLY")
    n = int(TOTAL * FPS)
    want = {int(float(s) * FPS): s for s in only.split(",")} if only else None
    enc = None
    if not want:
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                                "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for fi, fr in zip(range(n), frames()):
        if want is not None:
            if fi in want:
                Image.fromarray(compose(fr, fi / FPS, gfx)).save(OUT.replace(".mp4", f"_{want[fi]}.png"))
            continue
        enc.stdin.write(compose(fr, fi / FPS, gfx).tobytes())
    if enc:
        enc.stdin.close()
        enc.wait()
    print("done", TOTAL)


if __name__ == "__main__":
    main()

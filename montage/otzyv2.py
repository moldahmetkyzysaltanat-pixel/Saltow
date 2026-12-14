"""TANNUR — 2-кері байланыс рилсі (1080×1920): шаш күтімі видеосы + клиент пікірі + қазақша озвучка.

• бастапқы видеодағы орысша дауыс пен жоғарыдағы субтитр, «Night Routine» жазуы алынып тасталады
  (видео 3.9 с-тан басталады, жоғарғы жолақ кадрдан кесіледі);
• скриншоттағы ақ хабарлама (bubble.png) өз қаріпімен, эмодзиімен «жазып жатыр…» нүктелерінен кейін шығады;
• озвучка (otzyv2_tts.py → vo/) оқып жатқан жол малиновый маркермен белгіленеді (караоке);
• «деп 👍👍👍🔥» кезінде эмодзилер ұшып шығады; соңында — ақ Tannur логотипі;
• фондық музыка — music.py (өзіміздің синтез), дауыс кезінде басылып тұрады.
Қолдануы: python3 otzyv2.py <media_dir> <out.mp4>   (media_dir: src.mp4, bubble.png, vo/)
          ONLY=2.0,9.0 — тест кадрлар
"""
import json
import math
import os
import random
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.signal import resample_poly

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from music import make_music  # noqa: E402

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
SS = 3.9                          # бастапқы видео осы жерден («Night Routine» жазуынан кейін)
SRC_LEN = 22.3
CROP = "crop=630:1120:45:160"     # жоғарғы субтитр жолағын кесу (9:16 сақталады)
FD = "/usr/share/fonts/opentype/inter/"
F_PLAY = os.path.join(HERE, "gfx", "PlayfairDisplay-Italic.ttf")
F_EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
MARK = (255, 160, 200)            # белсенді жол маркері (multiply)
MARK_DONE = (255, 226, 238)       # оқылып болған жол

BW = 900
BX, BY = (W - BW) // 2, 1010
VO0 = 1.35                        # озвучка басталуы
GAPS = [0.22, 0.32, 0.06]         # сөйлемдер арасындағы үзіліс
TOK = [  # озвучка мәтінінің сөздері (vo/NN.wav ретімен)
    "Шампуньмен бальзамға отзыв жазбасам ұят болады енді".split(),
    "Прям күшті ғо".split(),
    "Қызым вообще шашын жуған сайын тамсанып сипалап отырады ғо".split(),
    "как кератин жасатқандай шелковистый деп".split(),
]
LINES = [  # хабарламадағы жол: (x0, y0, x1, y1 — bubble.png координатасы), [(сөйлем, сөз басы, сөз соңы)]
    ((12, 19, 568, 67), [(0, 0, 2)]),
    ((12, 76, 668, 124), [(0, 2, 6)]),
    ((12, 138, 553, 196), [(0, 6, 7), (1, 0, 3)]),
    ((12, 212, 696, 264), [(2, 0, 4)]),
    ((12, 270, 611, 313), [(2, 4, 7)]),
    ((12, 335, 561, 379), [(2, 7, 9), (3, 0, 2)]),
    ((12, 385, 650, 434), [(3, 2, 4)]),
    ((12, 443, 388, 509), [(3, 4, 5)]),
]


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


def put(cv, im, x, y, alpha=1.0, scale=1.0, origin=None, rot=0.0):
    if alpha <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        w, h = im.size
        ox, oy = origin or (0.5, 0.5)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        im = im.resize((nw, nh), Image.BICUBIC)
        x, y = x + (w - nw) * ox, y + (h - nh) * oy
    if abs(rot) > 0.05:
        w, h = im.size
        im = im.rotate(rot, Image.BICUBIC, expand=True)
        x, y = x - (im.width - w) / 2, y - (im.height - h) / 2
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


def shadowed(im, r=18, a=0.38, dy=10):
    out = Image.new("RGBA", (im.width + 4 * r, im.height + 4 * r), (0, 0, 0, 0))
    m = Image.new("L", out.size, 0)
    m.paste(im.getchannel("A"), (2 * r, 2 * r + dy))
    sh = Image.new("RGBA", out.size, (25, 5, 15, 255))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a)))
    out.alpha_composite(sh)
    out.alpha_composite(im, (2 * r, 2 * r))
    return out, 2 * r


# ------------------------------------------------------------------ озвучка
def build_voice():
    """vo/NN.wav → бір жол; әр сөздің (басы, соңы) уақыты — жолдарды белгілеу үшін."""
    info = json.load(open(f"{SRC}/vo/vo.json"))
    t, parts, words = VO0, [], []
    for i, d in enumerate(info):
        a, sr = sf.read(f"{SRC}/vo/{i:02d}.wav")
        parts.append((t, a))
        toks, ww = TOK[i], d["words"]
        if len(ww) == len(toks):
            tw = [(t + s, t + e) for _, s, e in ww]
        else:   # Whisper сөздерді басқаша бөлсе — әріп санына қарай үлестіру
            s0 = ww[0][1] if ww else 0.05
            e0 = ww[-1][2] if ww else d["dur"] - 0.05
            lens = np.array([len(x) + 1 for x in toks], float)
            c = np.concatenate([[0], np.cumsum(lens)]) / lens.sum()
            tw = [(t + s0 + (e0 - s0) * c[k], t + s0 + (e0 - s0) * c[k + 1]) for k in range(len(toks))]
        words.append(tw)
        t += d["dur"] + (GAPS[i] if i < len(GAPS) else 0)
    end = parts[-1][0] + len(parts[-1][1]) / sr
    return parts, sr, words, end


# ------------------------------------------------------------------ хабарлама
class Bubble:
    def __init__(self, words):
        b = Image.open(f"{SRC}/bubble.png").convert("RGBA")
        self.s = BW / b.width
        self.b = b.resize((BW, int(b.height * self.s)), Image.LANCZOS)
        self.rgb = np.asarray(self.b.convert("RGB")).astype(np.float32)
        self.h = self.b.height
        self.lines = []
        for box, refs in LINES:
            st = min(words[si][a][0] for si, a, _ in refs)
            en = max(words[si][b - 1][1] for si, _, b in refs)
            self.lines.append((box, st - 0.05, en))
        self.t_dep = self.lines[-1][1]
        self.t_in = VO0 - 0.55

    def marked(self, t):
        ov = Image.new("RGB", self.b.size, (255, 255, 255))
        d = ImageDraw.Draw(ov)
        s = self.s
        any_ = False
        for (x0, y0, x1, y1), st, en in self.lines:
            if t < st:
                continue
            any_ = True
            q = min(1.0, (t - st) / max(0.3, en - st))
            done = ease((t - en - 0.15) / 0.5)
            col = tuple(int(MARK[c] * (1 - done) + MARK_DONE[c] * done) for c in range(3))
            d.rounded_rectangle((x0 * s, y0 * s + 3, (x0 + (x1 - x0) * q) * s, y1 * s - 3), 12, fill=col)
        if not any_:
            return self.b
        rgb = Image.fromarray((self.rgb * np.asarray(ov).astype(np.float32) / 255).astype(np.uint8))
        rgb.putalpha(self.b.getchannel("A"))
        return rgb

    def typing(self, cv, t, k):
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
        put(cv, sp, BX - o, BY - o, k, 0.6 + 0.4 * ease_back(k), (0.1, 0.5))

    def draw(self, cv, t, fade=1.0):
        t0 = 0.35
        if t0 <= t < self.t_in:
            self.typing(cv, t, ease((t - t0) / 0.2) * ease((self.t_in - t) / 0.1) * fade)
        if t >= self.t_in:
            k = ease_back((t - self.t_in) / 0.45, 1.5)
            sp, o = shadowed(self.marked(t))
            put(cv, sp, BX - o, BY - o + (1 - ease((t - self.t_in) / 0.35)) * 30,
                min(ease((t - self.t_in) / 0.2), 1) * fade, 0.82 + 0.18 * k, (0.06, 0.0))


class Burst:
    """«деп 👍👍👍🔥» — хабарламаның артынан эмодзилер жоғары ұшып шығады."""

    def __init__(self, t0):
        self.t0 = t0
        rnd = random.Random(7)
        self.ims = {c: emoji(c, 96) for c in "👍🔥"}
        self.ps = []
        for i in range(14):
            self.ps.append(dict(c="🔥" if i % 4 == 3 else "👍", dt=i * 0.07 + rnd.uniform(0, 0.05),
                                x=BX + 60 + rnd.uniform(0, 460), vx=rnd.uniform(-60, 60),
                                vy=rnd.uniform(420, 640), sc=rnd.uniform(0.6, 1.05), rot=rnd.uniform(-25, 25)))

    def draw(self, cv, t, fade=1.0):
        for p in self.ps:
            u = t - self.t0 - p["dt"]
            if u <= 0 or u > 1.9:
                continue
            x = p["x"] + p["vx"] * u
            y = BY + 30 - p["vy"] * u + 140 * u * u
            a = min(1, u / 0.12) * ease((1.9 - u) / 0.6) * fade
            im = self.ims[p["c"]]
            put(cv, im, x, y, a, p["sc"] * (0.4 + 0.6 * ease_back(u / 0.35, 2.2)), None,
                p["rot"] + 12 * math.sin(u * 6))


# ------------------------------------------------------------------ видео
def frames(speed):
    vf = f"{CROP},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.45"
    if speed < 0.999:
        vf = f"setpts=PTS/{speed},minterpolate=fps={FPS}:mi_mode=blend," + vf
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(SS), "-i", f"{SRC}/src.mp4", "-an", "-vf", vf,
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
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
    parts, sr, words, vo_end = build_voice()
    TE = vo_end + 0.9                  # логотип шығатын сәт
    TOTAL = TE + 2.6
    speed = min(1.0, (SRC_LEN - SS - 0.1) / TOTAL)
    print(f"vo_end={vo_end:.2f} total={TOTAL:.2f} speed={speed:.3f}")

    bub = Bubble(words)
    burst = Burst(bub.t_dep + 0.1)
    fp = ImageFont.truetype(F_PLAY, 86)
    fp.set_variation_by_axes([500])
    head = text_sprite("Кері байланыс", fp, shadow=0.6)
    star = emoji("💫", 70)
    logo = Image.open(os.path.join(HERE, "gfx", "tannur_logo_white.png"))
    logo = logo.resize((640, int(logo.height * 640 / logo.width)), Image.LANCZOS)
    lsh = Image.new("RGBA", logo.size, (30, 4, 14, 0))
    lsh.putalpha(logo.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * 0.5)))
    yy = np.linspace(0, 1, H)[:, None, None]
    grad = ((1 - 0.25 * np.clip((0.12 - yy) / 0.12, 0, 1)) *
            (1 - 0.45 * np.clip((yy - 0.45) / 0.55, 0, 1))).astype(np.float32)

    def compose(fr, t):
        out = ease((t - TE) / 0.5)
        dim = 0.12 + 0.12 * ease((t - 0.4) / 0.8) + 0.3 * out
        a = fr.astype(np.float32) / 255
        a = (0.5 + (a - 0.5) * 1.05) * np.array([1.03, 1.0, 0.99], np.float32)
        a = a * (1 - dim) * (grad * (1 - out * 0.6) + out * 0.6)
        cv = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).convert("RGBA")
        fade = 1 - out
        if out > 0.01:
            cv = Image.fromarray(np.asarray(cv.convert("RGB").filter(ImageFilter.GaussianBlur(14 * out)))
                                 ).convert("RGBA")
        # тақырып
        k = ease((t - 0.15) / 0.55) * fade
        hx = (W - head.width - star.width + 14) / 2
        hy = BY - 150
        if k > 0:
            put(cv, head, hx, hy + (1 - k) * 18, k)
            ke = ease_back((t - 0.55) / 0.5, 2.2)
            if ke > 0:
                put(cv, star, hx + head.width - 22, hy + 36, min(1, (t - 0.55) / 0.15) * fade,
                    max(ke, 0.01), (0.5, 0.5), 8 * math.sin(t * 2.2))
        burst.draw(cv, t, fade)      # хабарламаның артынан жоғары ұшады
        bub.draw(cv, t, fade)
        # соңы — логотип
        lt = (t - TE - 0.2) / 0.7
        if lt > 0:
            k = ease_back(lt, 1.6)
            al = min(1, lt * 2.5) * ease((TOTAL - t) / 0.4)
            ly = (H - logo.height) / 2 - 40
            put(cv, lsh, (W - logo.width) / 2, ly + 10, al, 0.85 + 0.15 * k)
            put(cv, logo, (W - logo.width) / 2, ly, al, 0.85 + 0.15 * k)
        g = ease(t / 0.35) * ease((TOTAL - t) / 0.35)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * g).astype(np.uint8)

    only = os.environ.get("ONLY")
    want = {int(float(s) * FPS): s for s in only.split(",")} if only else None
    n = int(TOTAL * FPS)
    enc = None
    if not want:
        # дыбыс: озвучка + музыка (дауыс кезінде тынышырақ)
        vo = np.zeros(int((TOTAL + 0.1) * sr))
        for st, a in parts:
            i = int(st * sr)
            vo[i:i + len(a)] += a
        mw = OUT.replace(".mp4", "_music.wav")
        make_music(TOTAL, cuts=[], drop_at=TE, click_at=TOTAL + 5, music_end=TE, sfx_gain=0.5,
                   sparkles=[bub.t_dep + 0.15, bub.t_dep + 0.5], out_wav=mw)
        mu, msr = sf.read(mw)
        mu = resample_poly(mu, sr // 1000, msr // 100 // 10) if msr != sr else mu
        tt = np.arange(len(mu)) / sr
        duck = 0.16 + 0.26 * np.clip((VO0 - 0.4 - tt) / 0.4, 0, 1) + 0.30 * np.clip((tt - vo_end - 0.2) / 0.5, 0, 1)
        m = len(vo)
        mu = np.pad(mu, ((0, max(0, m - len(mu))), (0, 0)))[:m]
        duck = np.pad(duck, (0, max(0, m - len(duck))), mode="edge")[:m]
        mix = mu * duck[:, None] + vo[:, None] * 0.95
        mix = np.tanh(mix * 1.05) / np.tanh(1.05)
        aw = OUT.replace(".mp4", "_mix.wav")
        sf.write(aw, mix.astype(np.float32), sr)
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", aw, "-map", "0:v", "-map", "1:a",
                                "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                               stdin=subprocess.PIPE)
    for fi, fr in zip(range(n), frames(speed)):
        t = fi / FPS
        if want is not None:
            if fi in want:
                Image.fromarray(compose(fr, t)).save(OUT.replace(".mp4", f"_{want[fi]}.png"))
                if len(want) and fi >= max(want):
                    break
            continue
        enc.stdin.write(compose(fr, t).tobytes())
    if enc:
        enc.stdin.close()
        enc.wait()
        for f in (OUT.replace(".mp4", "_music.wav"), OUT.replace(".mp4", "_mix.wav")):
            os.remove(f)
    print("done")


if __name__ == "__main__":
    main()

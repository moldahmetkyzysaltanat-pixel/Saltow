"""«Құлыншақ» тобы — 2 Reels видео (стиль: docs/style/MOTION_STYLE.md, Royal Violet).

  cover — 10 сек обложка: мекеме атауы, «Менің туған жерім», топ атауы жазылып
          жатқандай (typewriter) шығады, артында Қазақстан табиғаты.
  poem  — баланың өлеңі: видео + моушн дизайн, субтитр тек төменгі жақта.

Қолдануы:
  python3 kulynshak.py cover <img_dir> <out.mp4>
  python3 kulynshak.py poem  <in.mov>  <out.mp4>
"""
import math
import os
import subprocess
import sys

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 48000
FONT_DIR = "/usr/share/fonts/opentype/inter/"
F_BLACK = FONT_DIR + "InterDisplay-Black.otf"
F_BOLD = FONT_DIR + "InterDisplay-Bold.otf"
F_SEMI = FONT_DIR + "InterDisplay-SemiBold.otf"
F_MED = FONT_DIR + "InterDisplay-Medium.otf"
ACC, ACC_L, ACC_D, GLOW, BG_D = (124, 58, 237), (167, 139, 250), (76, 29, 149), (139, 92, 246), (11, 10, 18)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease_back(t, s=1.5):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


def font(p, s):
    return ImageFont.truetype(p, s)


def place(cv, lay, cx, cy, op=1.0, scale=1.0, blur=0.0):
    if op <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.BICUBIC)
    if blur > 0.4:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    if op < 1:
        lay = lay.copy()
        lay.putalpha(lay.split()[3].point(lambda v: int(v * op)))
    cv.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def text_mask(txt, f, tracking=0.0, pad=50):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    ws = [d0.textlength(c, font=f) for c in txt]
    tw = int(sum(ws) + tracking * max(0, len(txt) - 1)) + 4
    asc, desc = f.getmetrics()
    m = Image.new("L", (tw + pad * 2, asc + desc + pad * 2), 0)
    d = ImageDraw.Draw(m)
    x = pad
    for c, w in zip(txt, ws):
        d.text((x, pad), c, font=f, fill=255)
        x += w + tracking
    return m


def styled(m, kind="white", glow=True):
    """Маскадан қабат: white — ақ; grad — violet градиент; + glow / көлеңке."""
    if kind == "grad":
        g = np.linspace(0, 1, m.height)[:, None, None]
        col = np.array(ACC_L, np.float32) * (1 - g) + np.array(ACC, np.float32) * g
        lay = Image.fromarray(np.repeat(col, m.width, axis=1).astype(np.uint8)).convert("RGBA")
    else:
        lay = Image.new("RGBA", m.size, (255, 255, 255, 255))
    lay.putalpha(m)
    out = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", m.size, (0, 0, 0, 0))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.55)))
    out.alpha_composite(sh)
    if glow:
        gl = Image.new("RGBA", m.size, GLOW + (0,))
        gl.putalpha(m.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * (0.55 if kind == "grad" else 0.3))))
        out.alpha_composite(gl)
    out.alpha_composite(lay)
    return out


_SPARK = None


def sparkle(cv, x, y, t, t0, size=1.0, dur=1.1):
    global _SPARK
    p = (t - t0) / dur
    if not 0 < p < 1:
        return
    if _SPARK is None:
        S = 160
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c, L, w = S / 2, S * 0.42, S * 0.07
        d.polygon([(c, c - L), (c + w, c - w), (c + L, c), (c + w, c + w), (c, c + L), (c - w, c + w), (c - L, c),
                   (c - w, c - w)], fill=(255, 255, 255, 255))
        gl = im.filter(ImageFilter.GaussianBlur(10))
        _SPARK = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        _SPARK.alpha_composite(gl)
        _SPARK.alpha_composite(gl)
        _SPARK.alpha_composite(im)
    k = math.sin(p * math.pi) ** 1.5
    place(cv, _SPARK.rotate(p * 90, resample=Image.BICUBIC), x, y, k, max(0.05, k * size))


def frosted(cv, box, r, op, tint=0.10, dark=0.55):
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
    w, h = x1 - x0, y1 - y0
    if w < 4 or h < 4 or op <= 0.01:
        return
    reg = cv.crop((x0, y0, x1, y1)).convert("RGB")
    small = reg.resize((max(1, w // 4), max(1, h // 4)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(6))
    a = np.asarray(small.resize((w, h), Image.BICUBIC)).astype(np.float32)
    a = (a * (1 - tint) + 255 * tint) * dark + np.array(ACC_D, np.float32) * 0.12
    gl = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=int(255 * op))
    gl.putalpha(m)
    cv.alpha_composite(gl, (x0, y0))
    ImageDraw.Draw(cv, "RGBA").rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=r,
                                                 outline=(255, 255, 255, int(90 * op)), width=2)


def cover_fit(img, w, h, z=1.0, fx=0.5, fy=0.5):
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih) * z
    cw, ch = w / s, h / s
    x0, y0 = (iw - cw) * fx, (ih - ch) * fy
    M = np.array([[s, 0, -x0 * s], [0, s, -y0 * s]], np.float32)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


# ====================================================================== typewriter
class Typed:
    """Жазылып жатқандай мәтін: әріп-әріппен (blur-pop), жыпылықтайтын курсор."""

    def __init__(self, txt, t0, cps, cy, f, kind="white", t_out=None, caret=True):
        self.txt, self.t0, self.cps, self.cy, self.kind = txt, t0, cps, cy, kind
        self.t_out, self.caret = t_out, caret
        self.f = f
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        self.ws = [d0.textlength(c, font=f) for c in txt]
        self.tot = sum(self.ws)
        # әр әріп жеке қабат (кейін пайда болу анимациясы үшін)
        self.chars = []
        x = W / 2 - self.tot / 2
        for c, w in zip(txt, self.ws):
            if c != " ":
                self.chars.append((styled(text_mask(c, f), kind), x + w / 2))
            else:
                self.chars.append((None, x + w / 2))
            x += w
        asc, desc = f.getmetrics()
        self.ch_h = asc

    def times(self):
        return [self.t0 + i / self.cps for i in range(len(self.txt))]

    def t_end(self):
        return self.t0 + len(self.txt) / self.cps

    def draw(self, cv, t):
        if t < self.t0 - 0.4:
            return
        o = 1.0 if self.t_out is None else ease((self.t_out - t) / 0.4)
        if o <= 0.01:
            return
        n_vis = 0
        for i, ((lay, cx), ti) in enumerate(zip(self.chars, self.times())):
            if t < ti:
                break
            n_vis = i + 1
            if lay is None:
                continue
            k = ease((t - ti) / 0.12)
            place(cv, lay, cx, self.cy, min(k, o), 1.25 - 0.25 * ease_back((t - ti) / 0.18), (1 - k) * 6)
        if self.caret and o > 0.01:
            xs = W / 2 - self.tot / 2 + sum(self.ws[:n_vis])
            until = self.t_end() + (self.caret if isinstance(self.caret, float) else 0.3)
            typing = self.t0 - 0.15 <= t <= until
            if typing and (t < self.t_end() or int(t * 2.4) % 2 == 0):
                d = ImageDraw.Draw(cv, "RGBA")
                hh = self.ch_h * 0.95
                d.rounded_rectangle((xs + 4, self.cy - hh / 2, xs + 10, self.cy + hh / 2), radius=3,
                                    fill=ACC_L + (int(255 * o),))


# ====================================================================== музыка / SFX
def pluck_music(total, seed=1, gain=0.8):
    rng = np.random.default_rng(seed)
    n = int(total * SR)
    out = np.zeros((n, 2))
    beat = 60 / 84
    prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])]
    pent = [0, 3, 5, 7, 10, 12, 15]

    def hz(m):
        return 440 * 2 ** ((m - 69) / 12)

    cache = {}

    def pluck(f, dur, amp):
        N = int(SR / f)
        buf = rng.uniform(-1, 1, N)
        L = int(dur * SR)
        y = np.zeros(L)
        for i in range(L):
            y[i] = buf[i % N]
            buf[i % N] = 0.5 * (buf[i % N] + buf[(i + 1) % N]) * 0.996
        return y * amp

    t, bar = 0.0, 0
    while t < total:
        root, ch = prog[bar % 4]
        L = int(4 * beat * SR)
        tt = np.arange(L) / SR
        pad = sum(np.sin(2 * np.pi * hz(m + 12 + dt) * tt) for m in ch for dt in (-0.08, 0.08))
        pad = pad * np.minimum(1, tt / 0.6) * np.minimum(1, (4 * beat - tt) / 0.6) * 0.02
        s0 = int(t * SR)
        e = min(n, s0 + L)
        out[s0:e] += pad[:e - s0, None]
        bl = np.sin(2 * np.pi * hz(root - 12) * tt) * np.exp(-tt * 1.1) * 0.12
        out[s0:e] += bl[:e - s0, None]
        for k in range(8):
            if rng.random() < 0.85:
                note = 57 + pent[(k * 2 + bar) % len(pent)] if k % 2 == 0 else ch[k % 3] + 12
                key = (note, k % 2)
                if key not in cache:
                    cache[key] = pluck(hz(note), 1.3, 0.16 if k % 2 == 0 else 0.11)
                y = cache[key]
                p0 = int((t + k * beat / 2) * SR)
                if p0 < n:
                    e2 = min(n, p0 + len(y))
                    pan = 0.35 if k % 2 else 0.65
                    out[p0:e2, 0] += y[:e2 - p0] * (1 - pan) * 2
                    out[p0:e2, 1] += y[:e2 - p0] * pan * 2
        t += 4 * beat
        bar += 1
    for d, g in ((0.113, 0.3), (0.229, 0.22), (0.371, 0.15)):
        k = int(d * SR)
        out[k:, 0] += out[:-k, 1] * g
        out[k:, 1] += out[:-k, 0] * g
    fade = np.minimum(1, np.arange(n) / SR / 0.8) * np.minimum(1, (n - np.arange(n)) / SR / 1.5)
    out *= fade[:, None]
    return (out / np.abs(out).max() * gain).astype(np.float32)


def add_click(buf, t, amp=0.22, seed=0):
    rng = np.random.default_rng(seed)
    L = int(0.03 * SR)
    tt = np.arange(L) / SR
    y = rng.normal(0, 1, L) * np.exp(-tt * 260) + np.sin(2 * np.pi * 2300 * tt) * np.exp(-tt * 400) * 0.6
    y = np.convolve(y, np.ones(4) / 4, "same") * amp
    s = int(t * SR)
    e = min(len(buf), s + L)
    if s < len(buf):
        buf[s:e] += y[:e - s, None]


def add_whoosh(buf, t, dur=0.6, amp=0.25):
    t = max(0.0, t)
    rng = np.random.default_rng(int(t * 100))
    L = int(dur * SR)
    tt = np.arange(L) / SR
    nz = rng.normal(0, 1, L)
    nz = np.convolve(nz, np.ones(40) / 40, "same")
    env = np.sin(np.pi * tt / dur) ** 2
    y = nz * env * amp * 3
    s = int(t * SR)
    e = min(len(buf), s + L)
    if 0 <= s < len(buf):
        buf[s:e] += y[:e - s, None]


def add_chime(buf, t, amp=0.18):
    L = int(1.6 * SR)
    tt = np.arange(L) / SR
    y = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt * d) for f, d in ((1318.5, 3), (1975.5, 4), (2637, 5))) * amp / 2
    s = int(t * SR)
    e = min(len(buf), s + L)
    if s < len(buf):
        buf[s:e] += y[:e - s, None]


def grade(f, fi, vig):
    f = f.astype(np.float32) / 255
    f = f / (1 + 0.15 * f)
    f = (f - 0.5) * 1.06 + 0.5 + 0.01
    f *= vig
    f += np.random.default_rng(fi).normal(0, 0.010, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
    return np.clip(f * 255 * 1.1, 0, 255).astype(np.uint8)


def vignette(strength=0.3):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    return (1 - strength * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)


def encode(frames_fn, nf, audio, out, total):
    tmp = out + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                          "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(nf):
        p.stdin.write(frames_fn(fi).tobytes())
    p.stdin.close()
    p.wait()
    sf.write(out + ".a.wav", audio, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp, "-i", out + ".a.wav", "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-b:v", "11M", "-maxrate", "14M", "-bufsize", "20M", "-preset", "medium",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-ar", str(SR), "-t", str(total),
                    "-movflags", "+faststart", out], check=True)
    os.remove(tmp)
    os.remove(out + ".a.wav")


# ====================================================================== 1) обложка
def cover(img_dir, out):
    total = 10.0
    nf = int(total * FPS)
    names = ["Kolsay_lake.jpg", "Rakhmanovskie_Klyuchi.jpg", "steppe.jpg"]
    imgs = [np.asarray(Image.open(os.path.join(img_dir, n)).convert("RGB")) for n in names]
    cuts = [0.0, 3.6, 7.0, total]
    ys = np.linspace(0, 1, H)[:, None, None]
    tint = (np.array(ACC_D, np.float32) * (1 - ys) * 0.55 + np.array(BG_D, np.float32) * ys * 0.9)

    lines = [
        Typed("Алматы қаласы Әуезов ауданы", 0.55, 26, 640, font(F_SEMI, 46)),
        Typed("«№ 62 бөбекжай-балабақшасы» КМҚК", 1.85, 26, 720, font(F_BOLD, 50)),
    ]
    # «МЕНІҢ ТУҒАН ЖЕРІМ» — үлкен, екі жол
    lines += [Typed("«МЕНІҢ", 3.55, 14, 905, font(F_BLACK, 132), "grad"),
              Typed("ТУҒАН ЖЕРІМ»", 4.1, 14, 1060, font(F_BLACK, 132), "grad")]
    # ең ұзын жолды кадрға сыйғызу
    for ln in lines:
        if ln.tot > W * 0.78:
            s = W * 0.78 / ln.tot
            ln.__init__(ln.txt, ln.t0, ln.cps, ln.cy, font(ln.f.path, int(ln.f.size * s)), ln.kind, ln.t_out, ln.caret)
    group = Typed("Ортаңғы топ «Құлыншақ»", 6.0, 22, 1290, font(F_BOLD, 52), caret=9.0)
    t_group = group.t_end()
    vig = vignette(0.35)

    def card_k(t):
        return min(ease((t - 0.15) / 0.5), ease((total - 0.2 - t) / 0.5))

    def frame(fi):
        t = fi / FPS
        k = sum(1 for c in cuts[1:-1] if t >= c)
        a, b = cuts[k], cuts[k + 1]
        p = (t - a) / (b - a)
        bg = cover_fit(imgs[k], W, H, 1.12 - 0.08 * p, 0.5 + 0.06 * (p - 0.5) * (1 if k % 2 else -1), 0.5)
        if k > 0 and t - a < 0.35:  # crossfade
            pa = (t - cuts[k - 1]) / (a - cuts[k - 1])
            prev = cover_fit(imgs[k - 1], W, H, 1.12 - 0.08 * pa, 0.5, 0.5)
            q = ease_io((t - a) / 0.35)
            bg = (prev.astype(np.float32) * (1 - q) + bg * q).astype(np.uint8)
        f = bg.astype(np.float32) * 0.62 + tint * 0.5
        fr = grade(f.clip(0, 255), fi, vig)
        cv = Image.fromarray(fr).convert("RGBA")
        ck = card_k(t)
        # glass-карточка
        if ck > 0.01:
            i = ease_back((t - 0.15) / 0.6, 1.2)
            dy = (1 - i) * -120
            frosted(cv, (70, 520 + dy, W - 70, 1400 + dy), 56, ck)
            d = ImageDraw.Draw(cv, "RGBA")
            d.rounded_rectangle((W / 2 - 80, 548 + dy, W / 2 + 80, 584 + dy), radius=18,
                                fill=(255, 255, 255, int(230 * ck)))
            # бөлгіш сызық
            g = ease((t - 3.25) / 0.5) * ck
            if g > 0.01:
                half = 300 * g
                d.rounded_rectangle((W / 2 - half, 800, W / 2 + half, 804), radius=2, fill=ACC_L + (int(200 * g),))
        fade_out = ease((total - 0.15 - t) / 0.45)
        for ln in lines:
            ln.t_out = total - 0.05
            ln.draw(cv, t)
        # топ атауы — violet таблетка ішінде
        pk = min(ease((t - 5.75) / 0.35), fade_out)
        if pk > 0.01:
            w = group.tot + 120
            sc = 0.85 + 0.15 * ease_back((t - 5.75) / 0.4)
            d = ImageDraw.Draw(cv, "RGBA")
            hw, hh = w / 2 * sc, 58 * sc
            d.rounded_rectangle((W / 2 - hw, 1290 - hh, W / 2 + hw, 1290 + hh), radius=int(hh),
                                fill=ACC + (int(235 * pk),))
            d.rounded_rectangle((W / 2 - hw, 1290 - hh, W / 2 + hw, 1290 + hh), radius=int(hh),
                                outline=ACC_L + (int(200 * pk),), width=3)
        group.t_out = total - 0.05
        group.draw(cv, t)
        # жарқылдар
        sparkle(cv, 160, 880, t, 4.9, 0.8)
        sparkle(cv, 935, 1150, t, 5.3, 0.6)
        sparkle(cv, W / 2 + group.tot / 2 + 90, 1240, t, t_group + 0.1, 0.55)
        sparkle(cv, 210, 1330, t, t_group + 0.4, 0.45)
        # соңы — қараю
        if t > total - 0.5:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * ease((t - total + 0.5) / 0.5)))))
        if t < 0.3:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - t / 0.3)))))
        return np.asarray(cv.convert("RGB"))

    # дыбыс: музыка + пернетақта шертуі + whoosh/chime
    audio = pluck_music(total, seed=3, gain=0.5)
    for ln in lines + [group]:
        for i, (c, ti) in enumerate(zip(ln.txt, ln.times())):
            if c != " ":
                add_click(audio, ti, 0.16 if ln.kind == "white" else 0.22, seed=i)
    for tt in (0.1, 3.55, 7.0):
        add_whoosh(audio, tt - 0.25, 0.6, 0.12)
    add_chime(audio, 3.55 + 0.1)
    add_chime(audio, t_group + 0.05, 0.12)
    audio = np.clip(audio, -0.98, 0.98)
    encode(frame, nf, audio, out, total)


# ====================================================================== 2) өлең
POEM = [("Отан — ата-анаң,", 0.00, 1.95), ("Отан — досың, бауырың,", 2.10, 4.45),
        ("Отан — үлкен Астанаң,", 4.52, 6.55), ("Отан — ауданың, ауылың.", 6.62, 9.45)]
# сөздердің басталуы (Whisper large-v3)
WORDS = [[0.0, 1.06], [2.14, 3.0, 3.62], [4.56, 5.4, 5.7], [6.68, 7.56, 8.3]]


def poem(src, out):
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                           capture_output=True, text=True).stdout
    total = round(float(probe), 2)
    nf = int(total * FPS)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    w0, h0 = 576, 1024
    vid = np.frombuffer(raw, np.uint8).reshape(-1, h0, w0, 3)
    vig = vignette(0.32)
    f_sub = font(F_BOLD, 62)
    f_key = font(F_BLACK, 66)
    # субтитр сөздері: «Отан» — violet градиент, қалғаны ақ
    sub_items = []
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    for li, (line, t0, t1) in enumerate(POEM):
        toks = line.split()
        lays, ws = [], []
        for tk in toks:
            is_key = tk.startswith("Отан")
            f = f_key if is_key else f_sub
            lays.append(styled(text_mask(tk, f), "grad" if is_key else "white", glow=is_key))
            ws.append(d0.textlength(tk, font=f))
        sp = d0.textlength(" ", font=f_sub)
        tot = sum(ws) + sp * (len(ws) - 1)
        x = W / 2 - tot / 2
        items = []
        wt = WORDS[li] + [None] * (len(toks) - len(WORDS[li]))
        # «—» сызықшасы өз алдына токен: уақытын алдыңғы сөзден аламыз
        times, j = [], 0
        for tk in toks:
            if tk == "—":
                times.append(times[-1] + 0.25 if times else t0)
            else:
                times.append(wt[j] if j < len(wt) and wt[j] is not None else (times[-1] + 0.4))
                j += 1
        for lay, wv, tt in zip(lays, ws, times):
            items.append((lay, x + wv / 2, tt))
            x += wv + sp
        sub_items.append((items, t0, t1))
    # камера: әр жолда басқа план (орта → жақын → орта → жақын)
    shots = [(0.0, 1.00, 1.06, 0.40), (2.05, 1.18, 1.24, 0.34), (4.5, 1.05, 1.10, 0.42), (6.6, 1.28, 1.36, 0.33)]
    tag = styled(text_mask("Ортаңғы топ «Құлыншақ»", font(F_SEMI, 34)), "white", glow=False)
    title = styled(text_mask("МЕНІҢ ТУҒАН ЖЕРІМ", font(F_BLACK, 44), tracking=2), "grad")
    shade = np.clip((np.linspace(0, 1, H) - 0.58) / 0.42, 0, 1) ** 1.25 * 200
    shade_lay = Image.new("RGBA", (W, H), (8, 4, 20, 0))
    shade_lay.putalpha(Image.fromarray(np.repeat(shade[:, None], W, axis=1).astype(np.uint8)))

    def cam(t):
        k = sum(1 for s in shots[1:] if t >= s[0])
        s0, z0, z1, fy = shots[k]
        e = shots[k + 1][0] if k + 1 < len(shots) else total
        p = ease_io((t - s0) / (e - s0))
        return z0 + (z1 - z0) * p, fy, k, t - s0

    def frame(fi):
        t = fi / FPS
        src = vid[min(fi, len(vid) - 1)]
        z, fy, k, dt = cam(t)
        # кадр ауысқанда қысқа «punch-in» (zoom-blur)
        punch = (1 - ease(dt / 0.25)) * 0.05 if k > 0 else 0
        fr = cover_fit(src, W, H, z + punch, 0.5, fy)
        fr = cv2.addWeighted(fr, 1.3, cv2.GaussianBlur(fr, (0, 0), 2.0), -0.3, 0)  # 576 → 1080 айқындық
        fr = grade(fr.astype(np.float32) * 0.98, fi, vig)
        if k > 0 and dt < 0.12:  # ақ жарқыл (flash) ауысуда
            fr = np.clip(fr.astype(np.float32) + 90 * (1 - dt / 0.12), 0, 255).astype(np.uint8)
        cv = Image.fromarray(fr).convert("RGBA")
        cv.alpha_composite(shade_lay)
        # төменгі жақ: тақырып + топ белгісі (кішкене), сосын субтитр
        k1 = min(ease((t - 0.2) / 0.5), ease((total - 0.1 - t) / 0.4))
        place(cv, title, W / 2, 1440 + (1 - k1) * 20, k1, 1.0, (1 - k1) * 8)
        d = ImageDraw.Draw(cv, "RGBA")
        g = ease((t - 0.5) / 0.5) * k1
        if g > 0.01:
            d.rounded_rectangle((W / 2 - 130 * g, 1478, W / 2 + 130 * g, 1482), radius=2, fill=ACC_L + (int(220 * g),))
        for items, t0, t1 in sub_items:
            if not (t0 - 0.2 <= t <= t1 + 0.3):
                continue
            o = ease((t1 + 0.3 - t) / 0.25)
            for lay, cx, ts in items:
                i = ease((t - ts) / 0.22)
                a = min(i, o)
                if a > 0.01:
                    place(cv, lay, cx, 1590 + (1 - i) * 16, a, 1.0 + 0.12 * (1 - ease_back((t - ts) / 0.3)),
                          (1 - a) * 9)
        # прогресс — 4 нүкте (қай жол)
        cur = sum(1 for _, t0, _ in POEM if t >= t0 - 0.1)
        for j in range(4):
            x = W / 2 - 54 + j * 36
            on = j < cur
            r = 7 if on else 5
            d.ellipse((x - r, 1700 - r, x + r, 1700 + r), fill=(ACC_L + (int(255 * k1),)) if on
                      else (255, 255, 255, int(90 * k1)))
        place(cv, tag, W / 2, 1770, k1 * 0.9)
        # жарқылдар «Отан» сөзінде
        for li, (items, t0, t1) in enumerate(sub_items):
            lay, cx, ts = items[0]
            sparkle(cv, cx - lay.width / 2 + 30, 1555, t, ts + 0.15, 0.45)
        if t < 0.25:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - t / 0.25)))))
        if t > total - 0.35:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * ease((t - total + 0.35) / 0.35)))))
        return np.asarray(cv.convert("RGB"))

    # дыбыс: баланың дауысы (тазаланып, қаттылығы теңестіріліп) + жұмсақ музыка
    tmpv = out + ".vo.wav"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af",
                    "highpass=f=90,afftdn=nf=-25,acompressor=threshold=0.1:ratio=3:attack=10:release=150,"
                    "loudnorm=I=-15:TP=-1.5:LRA=7,aresample=48000", "-ac", "2", "-ar", "48000", tmpv], check=True)
    vo, _ = sf.read(tmpv, dtype="float32")
    os.remove(tmpv)
    n = int(total * SR)
    vo = np.pad(vo, ((0, max(0, n - len(vo))), (0, 0)))[:n]
    mu = pluck_music(total, seed=5, gain=0.5)
    env = np.abs(vo).max(axis=1)
    env = np.convolve(env, np.ones(int(0.25 * SR)) / (0.25 * SR), "same")
    duck = 1 - 0.65 * np.clip(env / (env.max() * 0.25 + 1e-6), 0, 1)
    mix = vo + mu * 0.35 * duck[:, None]
    for _, t0, _ in POEM[1:]:
        add_whoosh(mix, t0 - 0.3, 0.5, 0.05)
    mix = np.clip(mix, -0.98, 0.98).astype(np.float32)
    encode(frame, nf, mix, out, total)


if __name__ == "__main__":
    mode, a, o = sys.argv[1:4]
    cover(a, o) if mode == "cover" else poem(a, o)

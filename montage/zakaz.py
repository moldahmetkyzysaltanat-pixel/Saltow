"""TANNUR — тапсырыстар жиналуда (IMG_6617): паузасы кесілген, 1.12× жылдам, музыкасыз моушн монтаж.

Дауыс тазартылады, сөзге сай стикерлер: «Бүгін — соңғы күн!», «1 тапсырыс», «оптом тапсырыс»,
«шампуньдер · жасару наборы · спрей», «күн суықта ең керек зат» (баяу жауған қар).
Қолдануы: python3 zakaz.py <media_dir> <out.mp4>   (v.mp4, ../mp/rnn/std.rnnn)  ONLY=2.0 — тест
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music as M  # noqa: E402  (тек SFX; музыка алынды)
from tannur_invite import (CREAM, F_BLACK, F_HAND, F_XB, RASP, RASP_L, WHITE, WINE, Sticker, ease,  # noqa: E402
                           ease_back, emoji, label, logo, md_bg, paper, put, text)

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 30
SRC_LEN = 31.6
END = 2.8
SPD = 1.12                        # дауыс пен видео 1.12× жылдамырақ
SEGS = [(0.4, 4.1), (4.1, 8.9), (11.3, 12.4), (12.8, 15.5), (16.8, 22.6), (23.7, 27.3), (28.0, 29.1)]   # сөйлеу бөліктері (whisper)
LEAD, TAIL = 1.5, 0.35            # басындағы «АКЦИЯ» үшін, соңғы сөзден кейін
MAXGAP, PAD = 0.22, 0.06          # 0.22 с-тан ұзын паузалар қысқартылады
CLIP = TOTAL = HOOK_END = 0.0     # keep_intervals() есептейді
KEEP = []
RNN = os.environ.get("RNN", os.path.join(SRC, "..", "mp", "rnn", "std.rnnn"))
DENOISE = ("highpass=f=90,lowpass=f=11000,arnndn=m={m}:mix=0.9,afftdn=nr=10:nf=-40,"
           "equalizer=f=3200:t=q:w=1.2:g=3,equalizer=f=250:t=q:w=1:g=-2,dynaudnorm=f=200:g=11:p=0.9,"
           "alimiter=limit=0.95")


def keep_intervals(vo):
    """Сөз бар жерлерді қалдырып, ұзын паузаларды кеседі → бастапқы уақыт аралықтары."""
    global CLIP, TOTAL, HOOK_END
    a, sr = sf.read(vo)
    f = int(0.01 * sr)
    n = len(a) // f
    db = 20 * np.log10(np.sqrt((a[:n * f].reshape(n, f) ** 2).mean(1)) + 1e-9)
    tt = np.arange(n) * 0.01
    inseg = np.zeros(n, bool)
    for x, y in SEGS:
        inseg |= (tt >= x - 0.05) & (tt <= y + 0.05)
    sp = (db > -35) & inseg
    runs, i = [], 0
    while i < n:
        if sp[i]:
            j = i
            while j < n and sp[j]:
                j += 1
            runs.append([tt[i], tt[j - 1] + 0.01])
            i = j
        else:
            i += 1
    runs = [r for r in runs if r[1] - r[0] >= 0.04]
    merged = [runs[0]]
    for r in runs[1:]:
        if r[0] - merged[-1][1] <= MAXGAP:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    out = [[max(0, x - PAD), y + PAD] for x, y in merged]
    out[0][0] = max(0.0, out[0][0] - LEAD)
    out[-1][1] = min(SRC_LEN, out[-1][1] + TAIL)
    KEEP[:] = [(x, y) for x, y in out]
    CLIP = sum(y - x for x, y in KEEP) / SPD
    TOTAL = CLIP + END
    HOOK_END = omap(4.1) - 0.05


def omap(t):
    """Бастапқы уақыт → жаңа уақыт (кесілген жер келесі бөлікке жабысады)."""
    acc = 0.0
    for x, y in KEEP:
        if t < x:
            return acc / SPD
        if t <= y:
            return (acc + t - x) / SPD
        acc += y - x
    return acc / SPD


def imap(tn):
    """Жаңа уақыт → бастапқы уақыт."""
    c = tn * SPD
    for x, y in KEEP:
        if c <= y - x:
            return x + c
        c -= y - x
    return KEEP[-1][1]


def grad_top():
    a = np.zeros((H, W, 4), np.uint8)
    y = np.arange(H, dtype=np.float32)
    k = np.clip(1 - y / 620, 0, 1) ** 1.6 * 150 + np.clip((y - 1500) / 420, 0, 1) ** 1.6 * 120
    a[..., 0], a[..., 1], a[..., 2] = 40, 8, 22
    a[..., 3] = k[:, None].astype(np.uint8)
    return Image.fromarray(a, "RGBA")


class Hook:
    """Басы: «Бүгін — соңғы күн!»."""

    def __init__(self):
        self.t1 = paper(label("БҮГІН — СОҢҒЫ КҮН!", 80, RASP, WHITE, r=30))
        self.t2 = paper(label("акциямен үлгеріп қалыңыз", 58, WHITE, WINE, F_XB, r=26, emo="⏳"))

    def draw(self, cv, t):
        if t > HOOK_END:
            return
        out = ease((t - HOOK_END + 0.35) / 0.35)
        k = ease_back(t / 0.5)
        put(cv, self.t1, 540, 330, min(1, t / 0.2) * (1 - out), 0.6 + 0.4 * k, -2 * ease(t / 0.5))
        q = t - 0.45
        if q > 0:
            put(cv, self.t2, 540, 500 + 25 * (1 - ease(q / 0.5)), min(1, q / 0.35) * (1 - out))


class Snow:
    """«Күн суықта» кезінде баяу жауған жұмсақ қар + ❄️ белгісі (жыпылықтаусыз)."""

    def __init__(self):
        rng = np.random.default_rng(7)
        self.fl = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(5, 13), rng.uniform(40, 90),
                    rng.uniform(0, 6.28)) for _ in range(70)]
        self.e = emoji("❄️", 130)
        self.t0, self.t1 = 23.7, 27.4

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1 + 0.5):
            return
        u = t - self.t0
        a = ease(u / 0.5) * (1 - ease((t - self.t1) / 0.5))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        for x, y, r, v, ph in self.fl:
            yy = (y + v * u) % H
            xx = x + 18 * math.sin(u * 0.8 + ph)
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(255, 255, 255, int(170 * a)))
        from PIL import ImageFilter
        cv.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2)))
        put(cv, self.e, 860, 470, a, 0.7 + 0.3 * ease_back(u / 0.5), 10 * math.sin(u * 0.9))


class EndCard:
    def __init__(self):
        self.lg = logo("white", 560)
        self.l1 = text("Тапсырыстарыңыз жиналуда!", 96, CREAM, F_HAND)
        self.l2 = paper(label("Бүгін — соңғы күн", 62, WHITE, WINE, F_BLACK, r=26, emo="⏳"))

    def draw(self, cv, t):
        u = t - CLIP
        put(cv, self.lg, 540, 760, min(1, u / 0.4), 0.9 + 0.1 * ease(u / 0.6))
        q = u - 0.35
        if q > 0:
            put(cv, self.l1, 540, 1080 + 30 * (1 - ease(q / 0.5)), min(1, q / 0.4))
        q = u - 0.7
        if q > 0:
            put(cv, self.l2, 540, 1260, min(1, q / 0.2), 0.6 + 0.4 * ease_back(q / 0.45))


def stickers():
    P = lambda *a, **k: paper(label(*a, **k))  # noqa: E731
    return [
        Sticker(P("Таннұрдың түрлі өнімдері", 64, WHITE, WINE, F_BLACK, r=26, emo="✨"), 4.1, 8.9, 540, 300, -2, -1),
        Sticker(P("1 тапсырыс", 78, WHITE, WINE, F_BLACK, r=28, emo="📦"), 11.35, 12.8, 540, 300, -2, -1),
        Sticker(P("Тағы бір —", 64, WHITE, WINE, F_XB, r=26), 12.85, 15.5, 470, 300, 2, 1),
        Sticker(P("оптом тапсырыс", 76, RASP, WHITE, F_BLACK, r=28, emo="📦"), 14.6, 15.5 + 1.2, 580, 445, -2, -1),
        Sticker(P("Шампуньдер", 64, WHITE, WINE, F_BLACK, r=26), 16.9, 22.6, 330, 290, -3, -1),
        Sticker(P("Жасару наборы", 64, RASP, WHITE, F_BLACK, r=26), 17.7, 22.6, 680, 420, 2, 1),
        Sticker(P("Спрей", 70, WINE, WHITE, F_BLACK, r=26, emo="💦"), 19.8, 22.6, 380, 550, -2, -1),
        Sticker(P("Біздің спрей — күшті!", 60, WHITE, RASP, F_BLACK, r=26, emo="💪"), 21.0, 22.6 + 0.8, 540, 1690, -1),
        Sticker(P("Күн суықта", 72, WHITE, WINE, F_BLACK, r=28), 23.8, 27.4, 470, 300, -2, -1),
        Sticker(P("ең керек зат!", 72, RASP, WHITE, F_BLACK, r=28), 25.7, 27.4, 560, 445, 2, 1),
        Sticker(P("Тағы бір тапсырыс", 66, WHITE, WINE, F_BLACK, r=26, emo="📦"), 28.05, 29.6, 540, 300, -2, -1),
    ]


class Reader:
    def __init__(self, start=0.0):
        vf = f"fps=60,scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},unsharp=5:5:0.4"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", f"{SRC}/v.mp4", "-an",
                                   "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None
        self.idx = int(round(start * 60)) - 1

    def at(self, t):
        want = int(round(t * 60))
        while self.idx < want or self.last is None:
            if self.next() is None:
                break
            self.idx += 1
        return self.last

    def next(self):
        raw = self.p.stdout.read(W * H * 3)
        if len(raw) == W * H * 3:
            self.last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        return self.last


def main():
    vo = OUT.replace(".mp4", "_vo.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{SRC}/v.mp4", "-vn", "-af", DENOISE.format(m=RNN),
                    "-ar", "48000", "-ac", "1", vo], check=True)
    keep_intervals(vo)
    print(f"{len(KEEP)} бөлік, {SRC_LEN:.1f} → {CLIP:.1f} с")
    hook, dl, end, st, gr = Hook(), Snow(), EndCard(), stickers(), grad_top()
    dl.t0, dl.t1 = omap(dl.t0), omap(dl.t1)
    for x in st:
        x.t0, x.t1 = omap(x.t0), omap(x.t1)
    state = {}

    def compose(t, rd):
        if t < CLIP:
            fr = rd.at(imap(t))
            state["last"] = fr
            f = fr.astype(np.float32) / 255
            f = (0.5 + (f - 0.5) * 1.05).clip(0, 1) * 255
            cv = Image.fromarray(f.astype(np.uint8)).convert("RGBA")
            ga = min(1.0, t / 0.6)
            g = gr if ga >= 1 else Image.fromarray((np.asarray(gr) * [1, 1, 1, ga]).astype(np.uint8), "RGBA")
            cv.alpha_composite(g)
            hook.draw(cv, t)
            dl.draw(cv, t)
            for s in st:
                s.draw(cv, t)
        else:
            cv = md_bg("wine", t).resize((W, H), Image.BILINEAR)
            u = t - CLIP
            if u < 0.4:  # соңғы кадрдан жұмсақ ауысу
                last = Image.fromarray(state["last"]).convert("RGBA")
                cv = Image.blend(last, cv, ease(u / 0.4))
            end.draw(cv, t)
        g = min(1.0, t / 0.3) * min(1.0, (TOTAL - t) / 0.5)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * g).astype(np.uint8)

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            t = float(s)
            to = imap(min(t, CLIP - 0.05))
            rd = Reader(to)
            fr = rd.next()
            state["last"] = fr
            rd.at = lambda _t, f=fr: f
            Image.fromarray(compose(t, rd)).save(OUT.replace(".mp4", f"_{s}.png"))
        os.remove(vo)
        print("done")
        return

    # дауыс: сөз бөліктерін 8 мс жұмсақ жиекпен жалғау (паузалар кесілген)
    a, sr = sf.read(vo)
    fd = int(0.008 * sr)
    ramp = np.linspace(0, 1, fd)
    parts = []
    for x, y in KEEP:
        p = a[int(x * sr):int(y * sr)].copy()
        p[:fd] *= ramp
        p[-fd:] *= ramp[::-1]
        parts.append(p)
    vc = OUT.replace(".mp4", "_vc.wav")
    sf.write(vc, np.concatenate(parts), sr)
    sw = OUT.replace(".mp4", "_sfx.wav")
    buf = np.zeros(int((TOTAL + 0.5) * M.SR))
    M.add(buf, M.sparkle(0.07), 0.15)
    M.add(buf, M.sparkle(0.05), dl.t0)
    for s in st:
        M.add(buf, M.click(0.12), s.t0)
    M.add(buf, M.sparkle(0.06), CLIP + 0.3)
    pcm = (np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16)
    with wave.open(sw, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", vc, "-i", sw, "-filter_complex",
                            f"[1:a]atempo={SPD},afade=t=out:st={CLIP - 0.3}:d=0.3[v];[2:a]volume=0.5[s];"
                            f"[v][s]amix=inputs=2:duration=longest:normalize=0,afade=t=out:st={TOTAL - 0.7}:d=0.7[a]",
                            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL),
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    rd = Reader()
    for fi in range(int(TOTAL * FPS)):
        enc.stdin.write(compose(fi / FPS, rd).tobytes())
    enc.stdin.close()
    enc.wait()
    for f in (vo, vc, sw):
        os.remove(f)
    print("done")


if __name__ == "__main__":
    main()

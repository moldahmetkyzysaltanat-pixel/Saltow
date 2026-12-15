"""TANNUR — акция наборлары (IMG_6587): тыныш моушн-дизайн монтаж, 1080×1920.

Дауыс тазартылады (RNNoise + afftdn + EQ), сөзге сай стикерлер:
  3.1 «5 этап набор — екеуін аласыз, біреуі сыйлыққа»; 8.1 «жасару наборы + пор крем сыйлыққа»;
  20.7 «акция 17-сіне дейін»; 26.7 «курьермен жібереміз»; 31.4 «таңертеңнен бері көп кетті».
Баға (9 090 / 9 900?) дауыстан анық естілмегендіктен жазылмаған.
Қолдануы: python3 akciya.py <media_dir> <out.mp4>   (v.mp4, ../mp/rnn/std.rnnn)  ONLY=2.0 — тест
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
SRC_LEN = 42.0
END = 2.8
SPD = 1.12                        # дауыс пен видео 1.12× жылдамырақ
SEGS = [(3.0, 8.05), (8.1, 17.95), (20.6, 29.3), (31.3, 41.25)]   # сөйлеу бөліктері (whisper)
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
    HOOK_END = omap(3.05) - 0.1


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
    """0–3 с: «АКЦИЯ» тақтасы мен жұмсақ сыйлық белгісі."""

    def __init__(self):
        self.t1 = paper(label("АКЦИЯ", 150, RASP, WHITE, r=34, emo="🎁"))
        self.t2 = paper(label("Таннұрдан ерекше ұсыныс", 58, WHITE, WINE, F_XB, r=26))

    def draw(self, cv, t):
        if t > HOOK_END:
            return
        out = ease((t - HOOK_END + 0.35) / 0.35)
        k = ease_back(t / 0.5)
        put(cv, self.t1, 540, 330, min(1, t / 0.2) * (1 - out), 0.6 + 0.4 * k, -2 * ease(t / 0.5))
        q = t - 0.45
        if q > 0:
            put(cv, self.t2, 540, 500 + 25 * (1 - ease(q / 0.5)), min(1, q / 0.35) * (1 - out))


class Deadline:
    """20.7–26.4 с: күнтізбе парағы «17-сіне дейін» + жұмсақ толатын сақина."""

    def __init__(self):
        c = Image.new("RGBA", (420, 440), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, 419, 439), 40, fill=WHITE + (255,))
        d.rounded_rectangle((0, 0, 419, 120), 40, fill=RASP + (255,))
        d.rectangle((0, 70, 419, 120), fill=RASP + (255,))
        d.text((210, 62), "АКЦИЯ", font=ImageFont.truetype(F_BLACK, 58), fill=WHITE, anchor="mm")
        d.text((210, 260), "17", font=ImageFont.truetype(F_BLACK, 190), fill=WINE, anchor="mm")
        d.text((210, 385), "-сіне дейін", font=ImageFont.truetype(F_XB, 50), fill=RASP, anchor="mm")
        self.card = paper(c)
        self.e = emoji("⏳", 120)
        self.t0, self.t1 = 20.7, 26.4

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1 + 0.4):
            return
        u = t - self.t0
        a = min(1, u / 0.2) * (1 - ease((t - self.t1) / 0.4))
        put(cv, self.card, 540, 470, a, 0.6 + 0.4 * ease_back(u / 0.5), 3 * ease(u / 0.5))
        q = u - 0.4
        if q > 0:
            put(cv, self.e, 800, 300, a * min(1, q / 0.3), 0.7 + 0.3 * ease_back(q / 0.45),
                -8 + 8 * math.sin(q * 1.4))


class EndCard:
    def __init__(self):
        self.lg = logo("white", 560)
        self.l1 = text("Үлгеріп қалыңыз!", 108, CREAM, F_HAND)
        self.l2 = paper(label("Акция 17-сіне дейін", 62, WHITE, WINE, F_BLACK, r=26, emo="🎁"))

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
        Sticker(P("5 этап набор", 78, WHITE, WINE, F_BLACK, r=28, emo="✨"), 3.1, 7.9, 540, 300, -2, -1),
        Sticker(P("екеуін аласыз —", 62, RASP, WHITE, F_XB, r=26), 4.4, 7.9, 470, 445, 2, 1),
        Sticker(P("біреуі сыйлыққа!", 70, WINE, WHITE, F_BLACK, r=26, emo="🎁"), 5.6, 7.9, 590, 580, -2, -1),
        Sticker(P("Жасару наборы", 78, WHITE, WINE, F_BLACK, r=28, emo="💜"), 8.8, 12.9, 540, 300, 2, 1),
        Sticker(P("+ пор крем", 70, RASP, WHITE, F_BLACK, r=26), 11.5, 12.9, 450, 450, -2, -1),
        Sticker(P("сыйлыққа", 66, WINE, WHITE, F_XB, r=26, emo="🎁"), 12.1, 12.9 + 1.6, 660, 590, 2, 1),
        Sticker(P("Таңдау — сізде", 70, WHITE, WINE, F_BLACK, r=28, emo="🛍"), 14.4, 18.2, 540, 320, -2, -1),
        Sticker(P("Клиенттерге курьермен", 64, WHITE, WINE, F_BLACK, r=26), 26.7, 30.4, 540, 300, -2, -1),
        Sticker(P("жібереміз", 66, RASP, WHITE, F_BLACK, r=26, emo="🚚"), 27.9, 30.4, 600, 440, 2, 1),
        Sticker(P("Таңертеңнен бері", 66, WHITE, WINE, F_BLACK, r=26), 31.4, 41.4, 540, 300, -2, -1),
        Sticker(P("көп кетті!", 76, RASP, WHITE, F_BLACK, r=26, emo="🔥"), 32.6, 41.4, 600, 445, 2, 1),
        Sticker(P("Сұраныс көп — үлгеріңіз", 54, WINE, WHITE, F_XB, r=24), 37.8, 41.4, 540, 1690, -1),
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
    hook, dl, end, st, gr = Hook(), Deadline(), EndCard(), stickers(), grad_top()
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
    M.add(buf, M.whoosh(0.4, 0.08), dl.t0 - 0.15)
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

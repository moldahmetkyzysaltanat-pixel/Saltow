"""TANNUR — шампунь отзывы (дауыстық хабарлама) видеоға қойылған: моушн-дизайн монтаж, 1080×1920.

Видеоның өз дыбысы алынады; орнына клиенттің аудио-отзывы (шуы аздап тазартылады).
Отзыв екені көрініп тұрады: «ОТЗЫВ · клиентіміздің пікірі» белгісі, төменде дауыстық хабарлама карточкасы
(толқын формасы дауыспен бірге толады), сөзге сай цитата «Жудым — күшті екен!» + ⭐⭐⭐⭐⭐, соңында логотип.
Видеодағы «Майлы шаш / Шешім / Результат» жазулары жоғарыда — біздің графика олармен қабаттаспайды.
Қолдануы: python3 otzyv3.py <media_dir> <out.mp4>   (v.mp4, a.m4a, ../mp/rnn/std.rnnn)  ONLY=2.0 — тест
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
import music as M  # noqa: E402
from tannur_invite import (CREAM, F_BLACK, F_HAND, F_XB, RASP, RASP_L, WHITE, WINE, Sticker, ease,  # noqa: E402
                           ease_back, emoji, label, logo, md_bg, paper, put, text)

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 30
CLIP = 11.33
END = 2.6
TOTAL = CLIP + END
VO_AT = 0.35
RNN = os.environ.get("RNN", os.path.join(SRC, "..", "mp", "rnn", "std.rnnn"))
CLEAN = ("highpass=f=90,lowpass=f=12000,arnndn=m={m}:mix=0.6,equalizer=f=3200:t=q:w=1.2:g=2,"
         "dynaudnorm=f=200:g=11:p=0.9,alimiter=limit=0.95")


class Badge:
    """«ОТЗЫВ» белгісі — бүкіл клип бойы тыныш тұрады."""

    def __init__(self):
        self.b = paper(label("ОТЗЫВ", 64, WINE, WHITE, F_BLACK, r=26, emo="💬"))
        self.s = paper(label("клиентіміздің пікірі", 44, WHITE, WINE, F_XB, r=22))

    def draw(self, cv, t):
        if t > CLIP + 0.3:
            return
        a = min(1, t / 0.3) * (1 - ease((t - CLIP + 0.1) / 0.4))
        put(cv, self.b, 230, 150, a, 0.7 + 0.3 * ease_back(t / 0.45), -3 * ease(t / 0.45))
        q = t - 0.35
        if q > 0:
            put(cv, self.s, 300, 258, a * min(1, q / 0.3), 0.8 + 0.2 * ease_back(q / 0.45), 2 * ease(q / 0.45))


class Voice:
    """Дауыстық хабарлама карточкасы: аватар, ойнату белгісі, толатын толқын, уақыт."""

    def __init__(self, env, dur):
        self.env, self.dur = env, dur
        self.cw, self.ch = 900, 190
        self.av = emoji("👩", 84)
        self.fs = ImageFont.truetype(F_XB, 34)
        self.fn = ImageFont.truetype(F_BLACK, 36)

    def card(self, p):
        c = Image.new("RGBA", (self.cw, self.ch), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        d.rounded_rectangle((0, 0, self.cw - 1, self.ch - 1), 60, fill=WHITE + (250,))
        d.ellipse((24, 35, 144, 155), fill=(250, 226, 236, 255))
        c.alpha_composite(self.av, (84 - self.av.width // 2, 95 - self.av.height // 2))
        d.text((170, 30), "Клиент", font=self.fn, fill=WINE, anchor="lt")
        d.text((330, 34), "· дауыстық отзыв", font=self.fs, fill=(170, 120, 140), anchor="lt")
        # ойнату / тоқтату белгісі
        cx, cy = 200, 120
        d.ellipse((cx - 32, cy - 32, cx + 32, cy + 32), fill=RASP + (255,))
        if p < 1:
            d.rectangle((cx - 11, cy - 13, cx - 4, cy + 13), fill=WHITE)
            d.rectangle((cx + 4, cy - 13, cx + 11, cy + 13), fill=WHITE)
        else:
            d.polygon([(cx - 9, cy - 15), (cx - 9, cy + 15), (cx + 15, cy)], fill=WHITE)
        n = len(self.env)
        x0, x1 = 255, 760
        for i, v in enumerate(self.env):
            x = x0 + (x1 - x0) * i / (n - 1)
            hh = 6 + 40 * v
            col = RASP if i / (n - 1) <= p else (226, 205, 214)
            d.rounded_rectangle((x - 3.5, cy - hh, x + 3.5, cy + hh), 3, fill=col + (255,))
        sec = int(self.dur * min(p, 1) + 0.5) if p > 0 else 0
        d.text((870, cy), f"0:{sec:02d}", font=self.fs, fill=(150, 110, 125), anchor="rm")
        return c

    def draw(self, cv, t):
        if t > CLIP + 0.3:
            return
        p = min(1.0, max(0.0, (t - VO_AT) / self.dur))
        a = min(1, t / 0.4) * (1 - ease((t - CLIP + 0.1) / 0.4))
        put(cv, paper(self.card(p), 8, 0.35), 540, 1700 + 50 * (1 - ease(t / 0.6)), a)


def stickers():
    P = lambda *a, **k: paper(label(*a, **k))  # noqa: E731
    return [
        Sticker(P("«Жудым —", 70, WHITE, WINE, F_BLACK, r=28), VO_AT + 0.05, 5.0, 480, 1200, -2, -1),
        Sticker(P("күшті екен!»", 76, RASP, WHITE, F_BLACK, r=28, emo="😍"), VO_AT + 1.75, 5.0, 600, 1345, 2, 1),
        Sticker(paper(stars()), VO_AT + 3.3, 7.0, 540, 1480, 0, 0),
        Sticker(P("Tannur өнімі", 64, WHITE, WINE, F_BLACK, r=26, emo="🧴"), 5.35, 6.7, 540, 1250, -2, -1),
        Sticker(P("Нәтиже", 72, WINE, WHITE, F_BLACK, r=28, emo="✨"), 7.1, CLIP - 0.2, 540, 1300, -2, -1),
    ]


def stars():
    e = emoji("⭐", 74)
    im = Image.new("RGBA", (5 * (e.width + 10) + 40, e.height + 36), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 40, fill=WHITE + (255,))
    for i in range(5):
        im.alpha_composite(e, (20 + i * (e.width + 10), 18))
    return im


class EndCard:
    def __init__(self):
        self.lg = logo("white", 560)
        self.l1 = text("Пікіріңізге рахмет!", 104, CREAM, F_HAND)
        self.l2 = paper(label("Tannur — шашыңызға күш", 56, WHITE, WINE, F_BLACK, r=26, emo="💜"))

    def draw(self, cv, t):
        u = t - CLIP
        put(cv, self.lg, 540, 760, min(1, u / 0.4), 0.9 + 0.1 * ease(u / 0.6))
        q = u - 0.35
        if q > 0:
            put(cv, self.l1, 540, 1080 + 30 * (1 - ease(q / 0.5)), min(1, q / 0.4))
        q = u - 0.7
        if q > 0:
            put(cv, self.l2, 540, 1250, min(1, q / 0.2), 0.6 + 0.4 * ease_back(q / 0.45))


class Reader:
    def __init__(self, start=0.0):
        vf = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},unsharp=5:5:0.5"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", f"{SRC}/v.mp4", "-an",
                                   "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        raw = self.p.stdout.read(W * H * 3)
        if len(raw) == W * H * 3:
            self.last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        return self.last


def main():
    vo = OUT.replace(".mp4", "_vo.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{SRC}/a.m4a", "-af", CLEAN.format(m=RNN),
                    "-ar", "48000", "-ac", "1", vo], check=True)
    a, sr = sf.read(vo)
    dur = len(a) / sr
    n = 56
    seg = np.array_split(np.abs(a), n)
    env = np.array([np.sqrt((s ** 2).mean()) for s in seg])
    env = (env / env.max()) ** 0.7
    badge, voice, end, st = Badge(), Voice(env, dur), EndCard(), stickers()
    yy = np.linspace(0, 1, H)[:, None, None]
    vgrad = (1 - 0.35 * np.clip((yy - 0.62) / 0.38, 0, 1)).astype(np.float32)   # төменгі жақ сәл күңгірт
    state = {}

    def compose(t, rd):
        if t < CLIP:
            fr = rd.next()
            state["last"] = fr
            f = (fr.astype(np.float32) * vgrad).clip(0, 255).astype(np.uint8)
            cv = Image.fromarray(f).convert("RGBA")
            badge.draw(cv, t)
            for s in st:
                s.draw(cv, t)
            voice.draw(cv, t)
        else:
            cv = md_bg("wine", t).resize((W, H), Image.BILINEAR)
            u = t - CLIP
            if u < 0.4:
                cv = Image.blend(Image.fromarray(state["last"]).convert("RGBA"), cv, ease(u / 0.4))
            end.draw(cv, t)
        g = min(1.0, t / 0.25) * min(1.0, (TOTAL - t) / 0.5)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * g).astype(np.uint8)

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            t = float(s)
            rd = Reader(min(t, CLIP - 0.1))
            fr = rd.next()
            state["last"] = fr
            rd.next = lambda f=fr: f
            Image.fromarray(compose(t, rd)).save(OUT.replace(".mp4", f"_{s}.png"))
        os.remove(vo)
        print("done")
        return

    sw = OUT.replace(".mp4", "_sfx.wav")
    buf = np.zeros(int((TOTAL + 0.5) * M.SR))
    for s in st:
        M.add(buf, M.click(0.10), s.t0)
    M.add(buf, M.sparkle(0.05), VO_AT + 3.3)
    M.add(buf, M.sparkle(0.06), CLIP + 0.3)
    pcm = (np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16)
    with wave.open(sw, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())
    ms = int(VO_AT * 1000)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", vo, "-i", sw, "-filter_complex",
                            f"[1:a]adelay={ms}|{ms},volume=1.0[v];[2:a]volume=0.5[s];"
                            f"[v][s]amix=inputs=2:duration=longest:normalize=0,afade=t=out:st={TOTAL - 0.6}:d=0.6[a]",
                            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "19",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL),
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    rd = Reader()
    for fi in range(int(TOTAL * FPS)):
        enc.stdin.write(compose(fi / FPS, rd).tobytes())
    enc.stdin.close()
    enc.wait()
    for f in (vo, sw):
        os.remove(f)
    print("done")


if __name__ == "__main__":
    main()

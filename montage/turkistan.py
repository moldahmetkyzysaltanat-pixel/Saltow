"""TANNUR — «Түркістанға жіберген өнімдерімізді алып жатыр қыздарымыз»: видеоға моушн дизайн (1080×1920).

• бастапқы дауыс сақталады (сатушы Velvet Hydration Spray туралы айтады);
• қораптағы телефон нөмірі бұлдыратылады (0–1.85 с, кадр бойынша қозғалатын аймақ);
• тақырып + сөзге сай стикерлер: жаңа түсім, спрей атауы, 300 мл, қасиеттері, мекенжай, «Сізді күтеміз»;
• жайлы анимация (діріл/жыпылықтаусыз), көмекші функциялар tannur_invite.py-дан.
Қолдануы: python3 turkistan.py <media_dir> <out.mp4>   (src.mov)   ONLY=2.0,9.0 — тест кадрлар
"""
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music as M  # noqa: E402
from tannur_invite import (CREAM, F_BLACK, F_HAND, F_XB, RASP, WHITE, WINE, Sticker, ease, label, logo,  # noqa: E402
                           paper, put, text)

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 30
TOTAL = 36.0
SX = W / 478                                   # бастапқы видео 478×850
# телефон нөмірі: (уақыт, x0, y0, x1, y1 — бастапқы видео координатасы)
PHONE = [(0.0, 236, 580, 464, 630), (0.4, 242, 544, 462, 584), (0.8, 214, 556, 434, 600),
         (1.2, 190, 560, 416, 610), (1.6, 20, 565, 420, 695), (1.85, 10, 590, 425, 745)]
PHONE_END = 1.95


def phone_box(t):
    if t > PHONE_END:
        return None
    for (t0, *a), (t1, *b) in zip(PHONE, PHONE[1:]):
        if t0 <= t <= t1:
            k = (t - t0) / (t1 - t0)
            return [(p + (q - p) * k) * SX for p, q in zip(a, b)]
    return [v * SX for v in PHONE[-1][1:]]


def blur_phone(im, t):
    bx = phone_box(t)
    if not bx:
        return im
    pad = 40
    x0, y0, x1, y1 = int(bx[0] - pad), int(bx[1] - pad), int(bx[2] + pad), int(bx[3] + pad)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    reg = im.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(22))
    m = Image.new("L", reg.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, reg.width - 1, reg.height - 1), 30, fill=255)
    im.paste(reg, (x0, y0), m.filter(ImageFilter.GaussianBlur(8)))
    return im


def overlays():
    w = lambda s, sz=56, e=None: paper(label(s, sz, WHITE, WINE, F_XB, r=26, emo=e))  # noqa: E731
    r = lambda s, sz=56, e=None: paper(label(s, sz, RASP, WHITE, F_XB, r=26, emo=e))  # noqa: E731
    title1 = paper(label("Түркістанға жіберген", 70, WINE, WHITE, F_BLACK, r=24))
    title2 = paper(label("өнімдерімізді", 70, WHITE, WINE, F_BLACK, r=24))
    title3 = paper(label("алып жатыр қыздарымыз", 66, RASP, WHITE, F_BLACK, r=24, emo="📦"))
    ml = Image.new("RGBA", (250, 250), (0, 0, 0, 0))
    d = ImageDraw.Draw(ml)
    d.ellipse((0, 0, 249, 249), fill=RASP + (255,))
    d.ellipse((12, 12, 237, 237), outline=CREAM + (255,), width=4)
    d.text((125, 112), "300", font=ImageFont.truetype(F_BLACK, 96), fill=WHITE + (255,), anchor="mm")
    d.text((125, 182), "мл", font=ImageFont.truetype(F_XB, 46), fill=CREAM + (255,), anchor="mm")
    spray = Image.new("RGBA", (640, 190), (0, 0, 0, 0))
    ds = ImageDraw.Draw(spray)
    ds.rounded_rectangle((0, 0, 639, 189), 30, fill=WHITE + (245,))
    ds.text((320, 62), "VELVET HYDRATION", font=ImageFont.truetype(F_BLACK, 52), fill=WINE + (255,), anchor="mm")
    ds.text((320, 132), "SPRAY", font=ImageFont.truetype(F_BLACK, 60), fill=RASP + (255,), anchor="mm")
    return [
        Sticker(title1, 0.3, 7.3, 540, 250, -2, -1),
        Sticker(title2, 0.55, 7.3, 540, 385, 1.5, 1),
        Sticker(title3, 0.8, 7.3, 540, 520, -1.5, -1),
        Sticker(w("Түркістан", 54, "📍"), 1.3, 7.3, 800, 1620, 3, 1),
        Sticker(r("Жаңа түсім", 58, "✨"), 2.2, 7.3, 300, 1480, -3, -1),
        Sticker(paper(spray, 10), 7.6, 14.5, 540, 280, -1.5, -1),
        Sticker(paper(ml, 10), 12.02, 19.4, 860, 470, 6),
        Sticker(w("бетке шашасыз", 54), 14.68, 24.6, 540, 1250, -2, -1),
        Sticker(r("ылғалдандырады", 56, "💧"), 16.16, 24.6, 540, 1395, 2, 1),
        Sticker(w("жылтыратады", 56, "✨"), 17.66, 24.6, 540, 1540, -2, -1),
        Sticker(r("нәрлендіреді", 56, "🌿"), 19.6, 24.6, 540, 1685, 2, 1),
        Sticker(w("суық күндерге таптырмас", 52, "❄️"), 21.5, 24.6, 540, 300, -2),
        Sticker(w("Әмір сауда үйі", 62, "📍"), 25.5, 30.9, 540, 300, -2, -1),
        Sticker(r("2-қабат", 70), 27.22, 30.9, 540, 450, 2, 1),
    ]


class Ending:
    def __init__(self):
        self.wait = paper(text("Сізді күтеміз!", 120, WINE, F_HAND), 14)
        self.lg = paper(logo("wine", 460), 14)

    def draw(self, cv, t):
        u = t - 31.1
        if u < 0:
            return
        put(cv, self.wait, 540, 330 + 40 * (1 - ease(u / 0.5)), min(1, u / 0.35))
        q = u - 0.5
        if q > 0:
            put(cv, self.lg, 540, 560, min(1, q / 0.4), 0.9 + 0.1 * ease(q / 0.5))


def frames():
    vf = f"scale={W}:{H}:flags=lanczos,unsharp=5:5:0.5,fps={FPS}"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", f"{SRC}/src.mov", "-an", "-vf", vf, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    last = None
    while True:
        raw = p.stdout.read(W * H * 3)
        if len(raw) < W * H * 3:
            break
        last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        yield last
    while True:
        yield last


def main():
    st = overlays()
    end = Ending()
    yy = np.linspace(0, 1, H)[:, None, None]
    grad = ((1 - 0.30 * np.clip((0.32 - yy) / 0.32, 0, 1)) * (1 - 0.25 * np.clip((yy - 0.7) / 0.3, 0, 1))
            ).astype(np.float32)

    def compose(fr, t):
        im = blur_phone(Image.fromarray(fr), t)
        a = np.asarray(im).astype(np.float32) / 255
        a = (0.5 + (a - 0.5) * 1.05) * np.array([1.02, 1.0, 0.99], np.float32) * grad
        cv = Image.fromarray((a.clip(0, 1) * 255).astype(np.uint8)).convert("RGBA")
        for s in st:
            s.draw(cv, t)
        end.draw(cv, t)
        g = min(1.0, t / 0.3) * min(1.0, (TOTAL - t) / 0.5)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * g).astype(np.uint8)

    only = os.environ.get("ONLY")
    want = {int(float(s) * FPS): s for s in only.split(",")} if only else None
    enc = None
    if not want:
        sw = OUT.replace(".mp4", "_sfx.wav")
        buf = np.zeros(int((TOTAL + 0.5) * M.SR))
        for s in st:
            M.add(buf, M.click(0.12), s.t0)
        M.add(buf, M.sparkle(0.05), 31.1)
        pcm = (np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16)
        with wave.open(sw, "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(M.SR)
            wf.writeframes(pcm.tobytes())
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                                "-r", str(FPS), "-i", "-", "-i", f"{SRC}/src.mov", "-i", sw, "-filter_complex",
                                "[1:a]volume=1.1[v];[2:a]volume=0.7[s];[v][s]amix=inputs=2:duration=first:normalize=0,"
                                f"afade=t=out:st={TOTAL - 0.5}:d=0.5[a]", "-map", "0:v", "-map", "[a]",
                                "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                                "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                               stdin=subprocess.PIPE)
    for fi, fr in zip(range(int(TOTAL * FPS)), frames()):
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

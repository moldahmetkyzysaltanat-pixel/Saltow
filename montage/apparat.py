"""TANNUR — HD Scalp & Skin Analyzer: аппараттың құндылығын ашатын видео (1080×1920, ~29 с, дауыссыз).

Сюжет (клиенттің постеріндегі мәтін бойынша): мәселе → сұрақтар → «асықпаңыз, алдымен себебін анықтаңыз»
→ аппарат (ашылады, бас терісіне қойылады, экранда шаш) → «ТЕКСЕРУ — ТЕГІН!» + логотип.
Жайлы монтаж: діріл/жыпылықтау жоқ, жұмсақ ease-анимация, сахналар арасы жұмсақ ауысу.
Көмекші функциялар tannur_invite.py-дан алынады. Дыбыс — music.py фоны + жеңіл SFX.
Қолдануы: python3 apparat.py <media_dir> <out.mp4>   (c1..c3.mov, photo.jpg)   ONLY=2.0,8.0 — тест кадрлар
"""
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music as M  # noqa: E402
from tannur_invite import (CREAM, F_BLACK, F_HAND, F_XB, WHITE, WINE, ClipReader, KenBurns,  # noqa: E402
                           Sticker, ease, ease_back, ease_io, emoji, label, logo, md_bg, paper, put, text)

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 30
GOLD = (196, 150, 80)
BROWN = (78, 44, 24)
XF = 0.3

SCENES = [  # (басы, соңы, түрі, параметр)
    (0.0, 3.6, "clip", ("c3.mov", 2.0, 5.6)),
    (3.6, 10.4, "md", "cream"),
    (10.4, 13.4, "md", "wine"),
    (13.4, 17.4, "clip", ("c1.mov", 0.5, 6.5)),
    (17.4, 22.4, "clip", ("c2.mov", 2.0, 12.0)),
    (22.4, 25.4, "clip", ("c2.mov", 23.5, 29.5)),
    (25.4, 29.6, "img", "photo.jpg"),
]
TOTAL = 29.6
QUESTIONS = [
    ("💇‍♀️", "Шаш түбімен түсіп жатыр ма,", "әлде ортасынан үзіле ме?"),
    ("😟", "Шашыңыздың сиреуі", "байқала ма?"),
    ("🐢", "Өсуі өте баяу ма?", None),
    ("💊", "Дәрумен ішсеңіз де,", "нәтиже жоқ па?"),
]


def card(emo, l1, l2):
    w, h = 940, 190
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 40, fill=WHITE + (245,))
    d.ellipse((24, 22, 170, 168), fill=(250, 238, 224, 255), outline=GOLD + (255,), width=5)
    e = emoji(emo, 80)
    im.alpha_composite(e, (97 - e.width // 2, 95 - e.height // 2))
    f = ImageFont.truetype(F_XB, 48)
    if l2:
        d.text((200, 58), l1, font=f, fill=BROWN + (255,), anchor="lm")
        d.text((200, 128), l2, font=f, fill=BROWN + (255,), anchor="lm")
    else:
        d.text((200, 95), l1, font=f, fill=BROWN + (255,), anchor="lm")
    return paper(im, 6, 0.35)


class Hook:
    def __init__(self):
        self.l1 = text("ШАШЫҢЫЗ", 150, CREAM)
        self.l2 = text("КӨП ТҮСЕ МЕ?", 130, (240, 205, 140))
        self.lg = logo("white", 330)

    def draw(self, cv, t):
        if t > 3.9:
            return
        out = ease((t - 3.4) / 0.4)
        put(cv, self.lg, 540, 260, min(1, t / 0.5) * (1 - out))
        u = t - 0.3
        if u > 0:
            put(cv, self.l1, 540, 820 + 40 * (1 - ease(u / 0.6)), min(1, u / 0.4) * (1 - out))
        u = t - 0.8
        if u > 0:
            put(cv, self.l2, 540, 990 + 40 * (1 - ease(u / 0.6)), min(1, u / 0.4) * (1 - out),
                0.94 + 0.06 * ease(u / 0.6))
            d = ImageDraw.Draw(cv, "RGBA")
            lw = 380 * ease((u - 0.3) / 0.6) * (1 - out)
            d.rounded_rectangle((540 - lw, 1100, 540 + lw, 1107), 3, fill=GOLD + (255,))


class Questions:
    def __init__(self):
        self.head = paper(label("Шашыңыздың жағдайына алаңдайсыз ба?", 42, GOLD, WHITE, F_XB, r=30))
        self.cards = [card(*q) for q in QUESTIONS]

    def draw(self, cv, t):
        a, b = 3.6, 10.4
        if not (a <= t < b + 0.2):
            return
        u = t - a
        put(cv, self.head, 540, 330 + 30 * (1 - ease(u / 0.5)), min(1, u / 0.3))
        for i, c in enumerate(self.cards):
            q = u - 0.6 - i * 1.45
            if q > 0:
                k = ease(q / 0.5)
                put(cv, c, 540 + 160 * (1 - k) * (1 if i % 2 else -1), 560 + i * 250, min(1, q / 0.3))


class Warning:
    def __init__(self):
        self.ic = emoji("⚠️", 170)
        self.lines = [text(s, 84, WHITE) for s in ("Кез келген өнімді", "бірден қолдануға", "асықпаңыз!")]
        self.sub = paper(label("Алдымен мәселенің себебін анықтаңыз", 48, CREAM, WINE, F_XB, r=28))

    def draw(self, cv, t):
        a = 10.4
        if not (a <= t < 13.6):
            return
        u = t - a
        put(cv, self.ic, 540, 520, min(1, u / 0.3), max(0.01, ease_back(u / 0.5, 2.0)))
        for i, l in enumerate(self.lines):
            q = u - 0.3 - i * 0.18
            if q > 0:
                put(cv, l, 540, 760 + i * 115 + 30 * (1 - ease(q / 0.5)), min(1, q / 0.35))
        q = u - 1.3
        if q > 0:
            put(cv, self.sub, 540, 1170 + 30 * (1 - ease(q / 0.5)), min(1, q / 0.35))


class Ending:
    def __init__(self):
        b = Image.new("RGBA", (860, 330), (0, 0, 0, 0))
        d = ImageDraw.Draw(b)
        d.rounded_rectangle((0, 0, 859, 329), 46, fill=WINE + (255,))
        d.rounded_rectangle((14, 14, 845, 315), 36, outline=GOLD + (255,), width=5)
        d.text((430, 105), "ТЕКСЕРУ —", font=ImageFont.truetype(F_BLACK, 92), fill=CREAM + (255,), anchor="mm")
        d.text((430, 225), "ТЕГІН!", font=ImageFont.truetype(F_BLACK, 130), fill=(240, 205, 140, 255), anchor="mm")
        self.badge = paper(b, 10)
        self.gift = emoji("🎁", 150)
        self.l1 = text("Дұрыс күтім —", 92, WHITE, F_HAND)
        self.l2 = text("дұрыс анықтаудан басталады", 80, WHITE, F_HAND)
        self.fl = emoji("🌸", 70)
        self.lg = logo("white", 420)

    def draw(self, cv, t):
        a = 25.4
        if t < a:
            return
        u = t - a
        put(cv, self.badge, 540, 560 + 60 * (1 - ease(u / 0.5)), min(1, u / 0.3), 0.92 + 0.08 * ease_back(u / 0.5))
        q = u - 0.4
        if q > 0:
            put(cv, self.gift, 880, 400 + 6 * math.sin(q * 2.5), min(1, q / 0.3), max(0.01, ease_back(q / 0.5, 2.2)),
                8)
        q = u - 1.0
        if q > 0:
            put(cv, self.l1, 540, 960 + 25 * (1 - ease(q / 0.5)), min(1, q / 0.4))
            put(cv, self.l2, 490, 1070 + 25 * (1 - ease(q / 0.5)), min(1, (q - 0.15) / 0.4))
            put(cv, self.fl, 965, 1070, min(1, (q - 0.3) / 0.3), max(0.01, ease_back((q - 0.3) / 0.5)))
        q = u - 1.8
        if q > 0:
            put(cv, self.lg, 540, 1420, min(1, q / 0.5), 0.92 + 0.08 * ease(q / 0.6))


def overlays():
    gold = lambda s, sz=58, e=None: paper(label(s, sz, GOLD, WHITE, F_XB, r=26, emo=e))  # noqa: E731
    white = lambda s, sz=58, e=None: paper(label(s, sz, WHITE, BROWN, F_XB, r=26, emo=e))  # noqa: E731
    return [
        Sticker(white("Арнайы аппарат", 64), 13.7, 17.3, 540, 300, -1.5, -1),
        Sticker(gold("HD Scalp & Skin Analyzer", 54), 14.2, 17.3, 540, 440, 1.5, 1),
        Sticker(white("бас терісі", 60, "🔍"), 17.8, 22.3, 360, 330, -2, -1),
        Sticker(gold("шаш түбі", 60), 18.5, 22.3, 720, 470, 2, 1),
        Sticker(white("шаштың құрылымы", 58), 19.3, 22.3, 470, 610, -1.5, -1),
        Sticker(paper(label("Мәселенің себебін көресіз", 56, WINE, WHITE, F_XB, r=26)), 22.6, 25.3, 540, 300, -1.5),
        Sticker(white("✓  дұрыс күтім таңдайсыз", 50), 23.3, 25.3, 540, 450, 1.5, 1),
        Sticker(white("✓  артық шығын жоқ", 50), 23.9, 25.3, 540, 580, -1.5, -1),
    ]


def main():
    md = {1: Questions(), 2: Warning()}
    hook, end = Hook(), Ending()
    stickers = overlays()
    yy = np.linspace(0, 1, H)[:, None, None]
    vgrad = (1 - 0.35 * np.clip((0.35 - yy) / 0.35, 0, 1)).astype(np.float32)
    srcs, prev = {}, {}

    def scene_frame(si, t):
        a, b, kind, arg = SCENES[si]
        if kind == "md":
            cv = md_bg(arg, t).resize((W, H), Image.BILINEAR)
            md[si].draw(cv, t)
            return np.asarray(cv.convert("RGB")).astype(np.float32)
        if kind == "img":
            if si not in srcs:
                srcs[si] = KenBurns(arg, a, b)
            fr = srcs[si].frame(t).astype(np.float32)
            return fr * (1 - 0.45 * ease((t - a) / 0.6))          # мәтін оқылуы үшін күңгірттеу
        if si not in srcs:
            srcs[si] = ClipReader(arg[0], arg[1], arg[2], b - a + XF + 0.1)
        fr = srcs[si].next().astype(np.float32) / 255
        fr = (0.5 + (fr - 0.5) * 1.04) * vgrad
        if si == 0:                                                 # хук — қараңғырақ, жазу оқылсын
            fr = fr * 0.6
        return fr.clip(0, 1) * 255

    def compose(t):
        si = max(i for i, s in enumerate(SCENES) if s[0] <= t)
        fr = scene_frame(si, t)
        a = SCENES[si][0]
        if si > 0 and t - a < XF and prev.get("si") == si - 1:
            k = ease_io((t - a) / XF)
            fr = prev["fr"] * (1 - k) + fr * k
        if si + 1 < len(SCENES) and SCENES[si + 1][0] - t <= 1 / FPS + 1e-6:
            prev["fr"], prev["si"] = fr.copy(), si
        cv = Image.fromarray(fr.clip(0, 255).astype(np.uint8)).convert("RGBA")
        hook.draw(cv, t)
        for s in stickers:
            s.draw(cv, t)
        end.draw(cv, t)
        g = min(1.0, t / 0.4) * min(1.0, (TOTAL - t) / 0.5)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * g).astype(np.uint8)

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            t = float(s)
            si = max(i for i, sc in enumerate(SCENES) if sc[0] <= t)
            srcs.clear()
            if SCENES[si][2] == "clip":
                a, b, _, arg = SCENES[si]
                rd = ClipReader(arg[0], arg[1], arg[2], b - a + XF + 0.1)
                for _ in range(int((t - a) * FPS) + 1):
                    rd.next()
                rd.next = (lambda r=rd: r.last)
                srcs[si] = rd
            Image.fromarray(compose(t)).save(OUT.replace(".mp4", f"_{s}.png"))
        print("done")
        return

    mw, sw = OUT.replace(".mp4", "_mus.wav"), OUT.replace(".mp4", "_sfx.wav")
    M.make_music(TOTAL, cuts=[], drop_at=25.4, click_at=TOTAL + 5, sparkles=[], out_wav=mw, music_end=TOTAL - 0.4,
                 sfx_gain=0.3)
    buf = np.zeros(int((TOTAL + 0.5) * M.SR))
    for s in stickers:
        M.add(buf, M.click(0.14), s.t0)
    for i in range(4):
        M.add(buf, M.click(0.16), 3.6 + 0.6 + i * 1.45)
    for tm in (0.8, 10.4, 25.4):
        M.add(buf, M.sparkle(0.06), tm)
    for sc in SCENES[1:]:
        M.add(buf, M.whoosh(0.4, 0.06), sc[0] - 0.25)
    pcm = (np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16)
    with wave.open(sw, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", mw, "-i", sw, "-filter_complex",
                            "[1:a]volume=0.75[m];[2:a]volume=0.8[s];[m][s]amix=inputs=2:normalize=0,"
                            f"afade=t=out:st={TOTAL - 0.8}:d=0.8[a]", "-map", "0:v", "-map", "[a]",
                            "-c:v", "libx264", "-preset", "slow", "-crf", "19", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                           stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        enc.stdin.write(compose(fi / FPS).tobytes())
    enc.stdin.close()
    enc.wait()
    for f in (mw, sw):
        os.remove(f)
    print("done")


if __name__ == "__main__":
    main()

"""TANNUR — сәлемдемелер жөнелтілуі: дауысы тазартылған, картасы бар моушн монтаж (1080×1920).

• дауыс: ffmpeg highpass + arnndn (RNNoise, std.rnnn) + afftdn + EQ + dynaudnorm — шу басылып, сөз анық;
• бланкілердегі клиенттердің аты-жөні, мекенжайы, телефоны — автоматты бұлдыратылады
  (көк/сұрғылт қалам сиясының жіңішке сызықтары ізделеді; жуан логотип әріптері тиілмейді; маска уақыт бойынша тегістеледі);
• карта ТЕК қала аты айтылғанда: «Қарағандыға» (2 рет) → Қарағанды, «Ресей, Қазанға» → Қазан;
• сөзге сай стикерлер, соңында QazPost қораптары + логотип; фонда жеңіл музыка.
Қолдануы: python3 otpravka.py <media_dir> <out.mp4>   (v1.mp4, v2.mov, v3.mov, rnn/std.rnnn)  ONLY=2.0 — тест
"""
import json
import math
import os
import subprocess
import sys
import wave

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import music as M  # noqa: E402
from tannur_invite import (CREAM, F_BLACK, F_HAND, F_XB, RASP, RASP_L, WHITE, WINE, Sticker, ease,  # noqa: E402
                           ease_back, ease_io, label, logo, md_bg, paper, put, text)

SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
SCENES = [  # (басы, соңы, файл, клип басы)
    (0.0, 14.0, "v1.mp4", 0.0),
    (14.0, 16.45, "v2.mov", 0.0),
    (16.45, 18.5, "v3.mov", 0.0),
    (18.5, 20.6, None, 0.0),
]
TOTAL = 20.6
VO_END = 14.1
DENOISE = ("highpass=f=90,lowpass=f=11000,arnndn=m={m}:mix=0.9,afftdn=nr=10:nf=-40,"
           "equalizer=f=3200:t=q:w=1.2:g=3,equalizer=f=250:t=q:w=1:g=-2,dynaudnorm=f=200:g=11:p=0.9,"
           "alimiter=limit=0.95")
CITIES = {"Қарағанды": (73.10, 49.80), "Қазан": (49.12, 55.79)}
MAPS = [(0.85, 3.35, "Қарағанды", None), (4.95, 7.15, "Қарағанды", None), (10.0, 12.0, "Қазан", "Ресей")]


# ------------------------------------------------------------------ құпиялылық: бланкілерді бұлдырату
def priv_mask(fr):
    f = fr.astype(np.int16)
    r, g, b = f[..., 0], f[..., 1], f[..., 2]
    blue = ((b - r > 45) & (b - g > 20) & (b > 90)).astype(np.uint8) * 255
    thick = cv2.morphologyEx(blue, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
    thick = cv2.dilate(thick, np.ones((5, 5), np.uint8))
    thin = cv2.subtract(blue, thick)
    lum = (0.3 * r + 0.59 * g + 0.11 * b).astype(np.float32)
    loc = cv2.blur(lum, (41, 41))
    pen = cv2.subtract(((b - r > 10) & (lum < 175) & (loc > 165)).astype(np.uint8) * 255, thick)
    dens = cv2.boxFilter((cv2.max(thin, pen) > 0).astype(np.float32), -1, (61, 61))
    m = (dens > 0.01).astype(np.uint8) * 255
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (61, 61)))


class Privacy:
    def __init__(self):
        self.prev = None

    def __call__(self, fr, reset=False):
        m = priv_mask(fr).astype(np.float32) / 255
        if self.prev is not None and not reset:
            m = np.maximum(m, self.prev * 0.88)          # аймақ кенет жоғалмайды (жыпылықтамау)
        self.prev = m
        a = cv2.GaussianBlur(m, (0, 0), 8)[..., None]
        if a.max() < 0.01:
            return fr
        bl = cv2.GaussianBlur(fr, (0, 0), 20)
        return (fr * (1 - a) + bl * a).astype(np.uint8)


V3_KEYS = [(0.0, 60, 820, 1040, 1150), (1.0, 20, 820, 940, 1130), (2.1, 0, 810, 900, 1110)]


def rect_blur(fr, u):
    """v3: қораптағы қолмен толтырылған жапсырма мен артындағы қағаздар (камера баяу жылжиды)."""
    for (t0, *r0), (t1, *r1) in zip(V3_KEYS, V3_KEYS[1:]):
        if t0 <= u <= t1 or (t1 == V3_KEYS[-1][0] and u > t1):
            k = min(1.0, (u - t0) / (t1 - t0))
            x0, y0, x1, y1 = [int(p + (q - p) * k) for p, q in zip(r0, r1)]
            break
    m = np.zeros(fr.shape[:2], np.float32)
    cv2.rectangle(m, (x0, y0), (x1, y1), 1.0, -1)
    if u > 1.5:
        cv2.rectangle(m, (960, 1180), (1080, 1330), 1.0, -1)
    a = cv2.GaussianBlur(m, (0, 0), 14)[..., None]
    bl = cv2.GaussianBlur(fr, (0, 0), 22)
    return (fr * (1 - a) + bl * a).astype(np.uint8)


# ------------------------------------------------------------------ карта
COS = math.cos(math.radians(50))


class MapCard:
    BW, BH = 860, 560

    def __init__(self):
        geo = json.load(open(os.path.join(HERE, "gfx", "kz_region.json")))
        self.c, self.s = (63.0, 50.6), 26.0
        kz = geo.pop("KAZ")
        rus = geo.pop("RUS")
        SS = 2
        lay = Image.new("RGBA", (self.BW * SS, self.BH * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle((0, 0, self.BW * SS - 1, self.BH * SS - 1), 44 * SS, fill=CREAM + (250,))

        def P(ring):
            return [(x * SS, y * SS) for x, y in (self.proj(lo, la) for lo, la in ring)]
        for v in geo.values():
            for ring in v:
                d.polygon(P(ring), fill=(232, 220, 208, 255), outline=(205, 188, 174, 255))
        for ring in rus:
            d.polygon(P(ring), fill=(226, 212, 200, 255), outline=(196, 176, 162, 255))
        for ring in kz:
            d.polygon(P(ring), fill=(246, 196, 214, 255))
        for ring in kz:
            d.line(P(ring), fill=RASP + (255,), width=4 * SS, joint="curve")
        m = Image.new("L", lay.size, 0)
        ImageDraw.Draw(m).rounded_rectangle((0, 0, lay.width - 1, lay.height - 1), 44 * SS, fill=255)
        lay.putalpha(Image.fromarray(np.minimum(np.asarray(lay.getchannel("A")), np.asarray(m))))
        fk = ImageFont.truetype(F_XB, 30 * SS)
        x, y = self.proj(63.0, 45.6)
        d.text((x * SS, y * SS), "ҚАЗАҚСТАН", font=fk, fill=RASP + (130,), anchor="mm")
        x, y = self.proj(58.0, 56.2)
        d.text((x * SS, y * SS), "РЕСЕЙ", font=fk, fill=(150, 120, 110, 150), anchor="mm")
        self.base = paper(lay.resize((self.BW, self.BH), Image.LANCZOS), 8, 0.45)
        self.pad = (self.base.width - self.BW) // 2
        self.fl = ImageFont.truetype(F_BLACK, 46)
        self.fs = ImageFont.truetype(F_XB, 30)

    def proj(self, lon, lat):
        return self.BW / 2 + (lon - self.c[0]) * COS * self.s, self.BH / 2 - (lat - self.c[1]) * self.s

    def draw(self, cv, t):
        for a, b, city, country in MAPS:
            if not (a <= t <= b + 0.3):
                continue
            k = ease((t - a) / 0.4) * (1 - ease((t - b) / 0.3))
            card = self.base.copy()
            d = ImageDraw.Draw(card, "RGBA")
            x, y = self.proj(*CITIES[city])
            x, y = x + self.pad, y + self.pad
            lt = t - a - 0.25
            if lt > 0:
                for ph in (0.0, 0.8):                       # жұмсақ толқын
                    w = ((lt + ph) % 1.6) / 1.6
                    r = 12 + 50 * w
                    d.ellipse((x - r, y - r, x + r, y + r), outline=RASP + (int(160 * (1 - w)),), width=4)
                sc = ease_back(lt / 0.45, 2.0)
                # пин
                r = 22 * sc
                d.ellipse((x - r, y - 2.6 * r, x + r, y - 0.6 * r), fill=RASP + (255,), outline=WHITE + (255,),
                          width=4)
                d.polygon([(x - r * 0.75, y - 1.25 * r), (x + r * 0.75, y - 1.25 * r), (x, y)], fill=RASP + (255,))
                d.ellipse((x - r * 0.38, y - 1.98 * r, x + r * 0.38, y - 1.22 * r), fill=WHITE + (255,))
                kl = ease((lt - 0.2) / 0.4)
                if kl > 0:
                    name = city + (f" · {country}" if country else "")
                    tw = d.textlength(name, font=self.fl)
                    lx = min(max(x - tw / 2 - 24, 30), card.width - tw - 78)
                    ly = y + 22 + 10 * (1 - kl)
                    d.rounded_rectangle((lx, ly, lx + tw + 48, ly + 74), 30, fill=WINE + (int(255 * kl),))
                    d.text((lx + 24, ly + 37), name, font=self.fl, fill=WHITE + (int(255 * kl),), anchor="lm")
            put(cv, card, W / 2, 400 - 40 * (1 - ease((t - a) / 0.4)), k, 0.94 + 0.06 * ease((t - a) / 0.4))


# ------------------------------------------------------------------ видео
class Reader:
    def __init__(self, name, start):
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},unsharp=5:5:0.4"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", f"{SRC}/{name}", "-an", "-vf", vf,
                                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        raw = self.p.stdout.read(W * H * 3)
        if len(raw) == W * H * 3:
            self.last = np.frombuffer(raw, np.uint8).reshape(H, W, 3)
        return self.last


def stickers():
    return [
        Sticker(paper(label("Сәлемдемелер жолда", 66, WINE, WHITE, F_BLACK, r=26, emo="📦")), 0.2, 0.85, 540, 330,
                -2, -1),
        Sticker(paper(label("жасару", 60, WHITE, WINE, F_XB, r=26, emo="✨")), 2.46, 4.9, 300, 1520, -3, -1),
        Sticker(paper(label("шампунь бокс", 60, RASP, WHITE, F_XB, r=26)), 3.30, 4.9, 640, 1660, 2, 1),
        Sticker(paper(label("шампунь", 60, RASP, WHITE, F_XB, r=26)), 8.86, 9.95, 540, 1620, -2),
        Sticker(paper(label("Сәлемдемелеріңізді", 64, WHITE, WINE, F_BLACK, r=26)), 12.2, 16.3, 540, 330, -2, -1),
        Sticker(paper(label("осылай жіберіп береміз", 60, RASP, WHITE, F_BLACK, r=26, emo="📦")), 12.9, 16.3, 540,
                475, 2, 1),
        Sticker(paper(label("Қазақстан бойынша және Ресейге", 50, WHITE, WINE, F_XB, r=26, emo="🚚")), 16.5, 18.4,
                540, 330, -1.5),
    ]


class EndCard:
    def __init__(self):
        self.lg = logo("white", 560)
        self.l = text("Сәлемдемеңіз жолда!", 104, CREAM, F_HAND)

    def draw(self, cv, t):
        a = SCENES[3][0]
        u = t - a
        put(cv, self.lg, 540, 820, min(1, u / 0.4), 0.9 + 0.1 * ease(u / 0.6))
        q = u - 0.4
        if q > 0:
            put(cv, self.l, 540, 1150 + 30 * (1 - ease(q / 0.5)), min(1, q / 0.4))


def main():
    mp, st, end = MapCard(), stickers(), EndCard()
    priv = Privacy()
    readers, prev = {}, {}
    XF = 0.3

    def scene_frame(si, t):
        a, b, name, cs = SCENES[si]
        if name is None:
            cv = md_bg("wine", t).resize((W, H), Image.BILINEAR)
            end.draw(cv, t)
            return np.asarray(cv.convert("RGB")).astype(np.float32)
        first = si not in readers
        if first:
            readers[si] = Reader(name, cs)
        fr = readers[si].next()
        if name == "v1.mp4":
            fr = priv(fr, reset=first)
        elif name == "v3.mov":
            fr = rect_blur(fr, t - a)
        a32 = fr.astype(np.float32) / 255
        return (0.5 + (a32 - 0.5) * 1.05).clip(0, 1) * 255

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
        mp.draw(cv, t)
        for s in st:
            s.draw(cv, t)
        g = min(1.0, t / 0.3) * min(1.0, (TOTAL - t) / 0.5)
        return (np.asarray(cv.convert("RGB")).astype(np.float32) * g).astype(np.uint8)

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            t = float(s)
            si = max(i for i, sc in enumerate(SCENES) if sc[0] <= t)
            readers.clear()
            if SCENES[si][2]:
                rd = Reader(SCENES[si][2], SCENES[si][3] + (t - SCENES[si][0]))
                rd.next()
                rd.next = (lambda r=rd: r.last)
                readers[si] = rd
            Image.fromarray(compose(t)).save(OUT.replace(".mp4", f"_{s}.png"))
        print("done")
        return

    vo = OUT.replace(".mp4", "_vo.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{SRC}/v1.mp4", "-vn", "-af",
                    DENOISE.format(m=f"{SRC}/rnn/std.rnnn") + f",afade=t=out:st={VO_END - 0.4}:d=0.4",
                    "-t", str(VO_END), "-ar", "48000", "-ac", "1", vo], check=True)
    mw, sw = OUT.replace(".mp4", "_mus.wav"), OUT.replace(".mp4", "_sfx.wav")
    M.make_music(TOTAL, cuts=[], drop_at=SCENES[3][0], click_at=TOTAL + 5, sparkles=[], out_wav=mw,
                 music_end=TOTAL - 0.3, sfx_gain=0.3)
    buf = np.zeros(int((TOTAL + 0.5) * M.SR))
    for a, *_ in MAPS:
        M.add(buf, M.whoosh(0.4, 0.08), a - 0.15)
        M.add(buf, M.click(0.2), a + 0.25)
    for s in st:
        M.add(buf, M.click(0.12), s.t0)
    M.add(buf, M.sparkle(0.06), SCENES[3][0] + 0.2)
    pcm = (np.clip(np.stack([buf, buf], 1), -1, 1) * 32767).astype(np.int16)
    with wave.open(sw, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(M.SR)
        w.writeframes(pcm.tobytes())
    duck = f"volume='if(lt(t,{VO_END}),0.13,0.5)':eval=frame"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", vo, "-i", mw, "-i", sw, "-filter_complex",
                            f"[1:a]volume=1.0[v];[2:a]{duck}[m];[3:a]volume=0.7[s];"
                            f"[v][m][s]amix=inputs=3:duration=longest:normalize=0,afade=t=out:st={TOTAL - 0.7}:d=0.7[a]",
                            "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "19",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", str(TOTAL),
                            "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for fi in range(int(TOTAL * FPS)):
        enc.stdin.write(compose(fi / FPS).tobytes())
    enc.stdin.close()
    enc.wait()
    for f in (vo, mw, sw):
        os.remove(f)
    print("done")


if __name__ == "__main__":
    main()

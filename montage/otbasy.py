"""«Менің туған жерім» — отбасылық фото/видеодан Reels монтаж (стиль: docs/style/MOTION_STYLE.md, Royal Violet).

Сценарий (тараулар, жазулар, фото реті) — otbasy_story.json ішінде; жаңа фото қосу үшін
сол файлға жол қосып, қайта рендерлеу жеткілікті.

Қолдануы:
  python3 otbasy.py <story.json> <media_dir> <out.mp4>
  ONLY=3.0,12.5 python3 otbasy.py ... — тек тест кадрлар (PNG)
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

sys.path.insert(0, os.path.dirname(__file__))
from kulynshak import (ACC, ACC_D, ACC_L, BG_D, F_BLACK, F_BOLD, F_SEMI, FPS, GLOW, H, W, Typed, add_chime,  # noqa: E402
                       add_click, add_whoosh, cover_fit, ease, ease_back, ease_io, encode, font, frosted, grade,
                       place, pluck_music, sparkle, styled, text_mask, vignette)

T_VIDEO_MAX = 6.0
D_PHOTO, D_CHAPTER, D_OUTRO, TR = 2.2, 3.3, 5.6, 0.36


# ====================================================================== медиа
class Photo:
    def __init__(self, path, fx=0.5, idx=0, z=1.0, fy=0.42):
        im = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        s = max(W / im.width, H / im.height) * 1.2
        if s < 1:
            im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
        self.img = np.asarray(im)
        self.fx, self.z0, self.fy = fx, z, fy
        self.dir = 1 if idx % 2 == 0 else -1
        self.dur = None

    def frame(self, p):
        """p — 0..1 сегмент ішінде (шетінен шығуы мүмкін — ауысу үшін)."""
        p = min(max(p, -0.3), 1.3)
        z = self.z0 * 1.03 + 0.09 * (p if self.dir > 0 else 1 - p)
        fx = min(max(self.fx + 0.05 * (p - 0.5) * self.dir, 0), 1)
        return cover_fit(self.img, W, H, z, fx, self.fy)


class Clip:
    def __init__(self, path):
        pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                            capture_output=True, text=True).stdout
        self.dur = min(float(pr), T_VIDEO_MAX)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-t", str(self.dur), "-vf", "fps=30,scale=-2:1280",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                             "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split(",")
        w0, h0 = int(pr[0]), int(pr[1])
        if w0 > h0:  # телефон видеосы — бұрылыс (rotation) метадерегі бар
            w0, h0 = h0, w0
        h = 1280
        w = int(round(w0 * h / h0 / 2) * 2)
        n = len(raw) // (w * h * 3)
        self.frames = np.frombuffer(raw[:n * w * h * 3], np.uint8).reshape(n, h, w, 3)
        self.fx = 0.5

    def frame(self, p):
        i = int(min(max(p, 0), 0.999) * len(self.frames))
        return cover_fit(self.frames[i], W, H, 1.04 + 0.04 * p, 0.5, 0.5)


# ====================================================================== графика
def bottom_shade():
    y = np.linspace(0, 1, H)[:, None, None]
    k = np.clip((y - 0.62) / 0.38, 0, 1) ** 1.4 * 0.78 + np.clip((0.14 - y) / 0.14, 0, 1) ** 1.6 * 0.45
    return (1 - k).astype(np.float32)


def pill(d, cx, cy, w, h, op, fill=ACC, outline=ACC_L):
    d.rounded_rectangle((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), radius=int(h / 2),
                        fill=fill + (int(235 * op),), outline=outline + (int(200 * op),), width=3)


def fit_font(path, size, txt, maxw):
    f = font(path, size)
    tw = ImageDraw.Draw(Image.new("L", (1, 1))).textlength(txt, font=f)
    return font(path, int(size * min(1, maxw / tw)))


class Caption:
    """Төменгі жазу: frosted таблетка + сөзбе-сөз шығу."""

    def __init__(self, txt):
        self.f = fit_font(F_BOLD, 60, txt, W * 0.74)
        self.words = txt.split(" ")
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        sp = d0.textlength(" ", font=self.f)
        self.lays, x = [], 0
        for w in self.words:
            lay = styled(text_mask(w, self.f, pad=40), "white", glow=False)
            ww = d0.textlength(w, font=self.f)
            self.lays.append((lay, x + ww / 2))
            x += ww + sp
        self.tot = x - sp

    def draw(self, cv, lt, dur, cy=1650):
        kin = ease((lt - 0.15) / 0.45)
        kout = ease((dur - lt - 0.05) / 0.3)
        k = min(kin, kout)
        if k <= 0.01:
            return
        dy = (1 - kin) * 50
        w = self.tot + 110
        frosted(cv, (W / 2 - w / 2, cy - 62 + dy, W / 2 + w / 2, cy + 62 + dy), 62, k, tint=0.06, dark=0.5)
        d = ImageDraw.Draw(cv, "RGBA")
        # violet нүкте-индикатор
        d.ellipse((W / 2 - w / 2 + 22, cy - 7 + dy, W / 2 - w / 2 + 36, cy + 7 + dy), fill=ACC_L + (int(255 * k),))
        x0 = W / 2 - self.tot / 2 + 10
        for i, (lay, cx) in enumerate(self.lays):
            kw = ease((lt - 0.25 - i * 0.09) / 0.3)
            place(cv, lay, x0 + cx, cy + dy + (1 - kw) * 26, min(kw, kout), 1.0, (1 - kw) * 4)


class ChapterTitle:
    """Тарау атауы: үлкен violet сөз жазылып шығады, үстінде шағын атау-таблетка."""

    def __init__(self, name, sub, num, t0):
        self.t0 = t0
        self.word = Typed(name, t0 + 0.25, 13, 1290, fit_font(F_BLACK, 190, name, W * 0.8), "grad", caret=False)
        self.word.t_out = t0 + 2.55
        self.sub = styled(text_mask(f"{num:02d} · {sub}", font(F_SEMI, 40), tracking=2, pad=30), "white", False)
        self.sub_w = self.sub.width - 60

    def draw(self, cv, t):
        lt = t - self.t0
        if not -0.1 < lt < 3.1:
            return
        k = min(ease(lt / 0.35), ease((2.75 - lt) / 0.35))
        if k > 0.01:
            # ортада жұмсақ қараю — жазу оқылуы үшін
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse((-200, 1010, W + 200, 1570), fill=BG_D + (int(160 * k),))
            cv.alpha_composite(sh.filter(ImageFilter.GaussianBlur(80)))
            d = ImageDraw.Draw(cv, "RGBA")
            sc = 0.8 + 0.2 * ease_back(lt / 0.4)
            pill(d, W / 2, 1145, (self.sub_w + 70) * sc, 70 * sc, k)
            place(cv, self.sub, W / 2, 1145, k, sc)
            ln = 260 * ease((lt - 0.9) / 0.5) * k
            if ln > 2:
                d.rounded_rectangle((W / 2 - ln, 1405, W / 2 + ln, 1410), radius=2, fill=ACC_L + (int(220 * k),))
        self.word.draw(cv, t)
        sparkle(cv, 170, 1230, t, self.t0 + 0.9, 0.75)
        sparkle(cv, 905, 1370, t, self.t0 + 1.25, 0.55)


def progress(cv, t, segs, t_end):
    """Жоғарыда stories-сияқты сегментті прогресс-жолақ."""
    n = len(segs)
    x0, x1, y, gap = 60, W - 60, 92, 8
    sw = (x1 - x0 - gap * (n - 1)) / n
    d = ImageDraw.Draw(cv, "RGBA")
    op = min(ease((t - 0.3) / 0.5), ease((t_end - t) / 0.4))
    if op <= 0.01:
        return
    for i, (a, b) in enumerate(segs):
        xa = x0 + i * (sw + gap)
        d.rounded_rectangle((xa, y, xa + sw, y + 7), radius=3, fill=(255, 255, 255, int(70 * op)))
        p = min(max((t - a) / (b - a), 0), 1)
        if p > 0:
            d.rounded_rectangle((xa, y, xa + max(7, sw * p), y + 7), radius=3, fill=(255, 255, 255, int(235 * op)))


# ====================================================================== монтаж
def build(story_path, media, out):
    st = json.load(open(story_path))
    items, chapters, t = [], [], 0.0
    for ci, ch in enumerate(st["chapters"]):
        for ii, it in enumerate(ch["items"]):
            path = os.path.join(media, it["src"])
            m = Clip(path) if it["src"].lower().endswith((".mov", ".mp4")) else Photo(path, it.get("fx", 0.5), len(items),
                                                                                    it.get("z", 1.0), it.get("fy", 0.42))
            first_photo = isinstance(m, Photo) and not any(isinstance(x["m"], Photo) and x["ch"] == ci for x in items)
            dur = m.dur if isinstance(m, Clip) else (D_CHAPTER if first_photo else D_PHOTO)
            items.append(dict(m=m, a=t, b=t + dur, cap=Caption(it["cap"]), ch=ci, title=first_photo,
                              kind=len(items) % 3))
            if first_photo:
                chapters.append(ChapterTitle(ch["name"], ch["sub"], ci + 1, t))
            t += dur
    t_outro = t
    total = t_outro + D_OUTRO
    nf = int(total * FPS)
    print(f"items={len(items)} total={total:.1f}s", flush=True)

    # бірінші элемент видео болса — үстінде басты атау
    intro = [Typed(st["title"][0], 0.5, 12, 860, font(F_BLACK, 150), "grad", caret=False),
             Typed(st["title"][1], 1.0, 14, 1020, fit_font(F_BLACK, 150, st["title"][1], W * 0.84), "grad")]
    t_intro_out = min(items[0]["b"] - 0.6, 4.4)
    for ln in intro:
        ln.t_out = t_intro_out
    grp_lay = styled(text_mask(st["group"], font(F_BOLD, 46), pad=30), "white", False)
    tag_lay = styled(text_mask("«Құлыншақ»", font(F_BOLD, 34), pad=24), "white", False)

    # соңғы коллаж — әр тараудан бір фото
    picks = []
    for ci in range(len(st["chapters"])):
        ph = [x for x in items if x["ch"] == ci and isinstance(x["m"], Photo)]
        if ph:
            picks.append(ph[len(ph) // 2]["m"])
    picks = picks[:4]
    cards = []
    for i, m in enumerate(picks):
        im = Image.fromarray(cover_fit(m.img, 420, 540, 1.0, m.fx, 0.42)).convert("RGBA")
        c = Image.new("RGBA", (460, 580), (255, 255, 255, 255))
        c.alpha_composite(im, (20, 20))
        mk = Image.new("L", c.size, 0)
        ImageDraw.Draw(mk).rounded_rectangle((0, 0, c.width - 1, c.height - 1), radius=28, fill=255)
        c.putalpha(mk)
        shd = Image.new("RGBA", (c.width + 80, c.height + 80), (0, 0, 0, 0))
        shd.paste((0, 0, 0, 150), (40, 50, 40 + c.width, 50 + c.height), mk)
        shd = shd.filter(ImageFilter.GaussianBlur(18))
        shd.alpha_composite(c, (40, 40))
        cards.append(shd)
    card_pos = [(300, 560, -8), (780, 520, 7), (290, 1010, 6), (790, 1060, -6)]
    outro = [Typed(st["outro"][0], t_outro + 1.6, 16, 1395, font(F_BLACK, 96), "white", caret=False),
             Typed(st["outro"][1], t_outro + 2.4, 16, 1510, fit_font(F_BLACK, 110, st["outro"][1], W * 0.84), "grad",
                   caret=1.4)]

    shade = bottom_shade()
    vig = vignette(0.32)
    yy = np.linspace(0, 1, H)[:, None, None]
    outro_bg = (np.array(ACC_D, np.float32) * (1 - yy) * 0.9 + np.array(BG_D, np.float32) * (0.4 + 0.6 * yy))
    segs = [(x["a"], x["b"]) for x in items]

    def raw(i, tt):
        x = items[i]
        return x["m"].frame((tt - x["a"]) / (x["b"] - x["a"])).astype(np.float32)

    def background(t):
        i = max(0, min(len(items) - 1, sum(1 for x in items if t >= x["a"]) - 1))
        x = items[i]
        # ауысулар: шекарада TR ұзақтығында
        if i + 1 < len(items) and t > x["b"] - TR / 2:
            j, q = i + 1, (t - (x["b"] - TR / 2)) / TR
        elif i > 0 and t < x["a"] + TR / 2:
            j, i, q = i, i - 1, (t - (x["a"] - TR / 2)) / TR
        else:
            return raw(i, t), 0.0
        A, B = raw(i, t), raw(j, t)
        kind = items[j]["kind"]
        e = ease_io(q)
        if kind == 0:  # whip-pan: көлденең сырғу + motion blur
            off = int(e * W)
            fr = np.empty_like(A)
            fr[:, :W - off] = A[:, off:]
            fr[:, W - off:] = B[:, :off]
            k = int(1 + 90 * math.sin(math.pi * q))
            fr = cv2.blur(fr, (k, 1))
            return fr, 0.0
        if kind == 1:  # zoom punch + ақ жарқыл
            src, s = (A, 1 + 0.25 * e) if q < 0.5 else (B, 1.25 - 0.25 * e)
            M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, s)
            fr = cv2.warpAffine(src, M, (W, H), borderMode=cv2.BORDER_REFLECT)
            k = int(1 + 20 * math.sin(math.pi * q))
            fr = cv2.blur(fr, (k, k))
            return fr, math.sin(math.pi * q) ** 2 * 0.85
        # жұмсақ light-leak dissolve (violet)
        fr = A * (1 - e) + B * e
        leak = math.sin(math.pi * q)
        fr = fr + np.array(GLOW, np.float32) * leak * 0.35 * yy[::-1]
        return fr, 0.0

    def frame(fi):
        t = fi / FPS
        if t < t_outro + 0.6:
            bg, flash = background(t)
            if t < 5.0:  # интро атауы кезінде қараңғырақ
                bg = bg * (1 - 0.32 * min(ease(t / 0.6), ease((t_intro_out + 0.3 - t) / 0.5)))
            f = bg * shade
            if t > t_outro:  # коллажға ауысу
                q = ease_io((t - t_outro) / 0.6)
                f = f * (1 - q) + outro_bg * q
            if flash:
                f = f + (255 - f) * flash
        else:
            f = outro_bg.repeat(W, 1)
        fr = grade(np.clip(f, 0, 255), fi, vig)
        cv = Image.fromarray(fr).convert("RGBA")

        # --- интро
        ik = min(ease(t / 0.5), ease((t_intro_out + 0.3 - t) / 0.4))
        if ik > 0.01:
            sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sh).ellipse((-250, 700, W + 250, 1300), fill=BG_D + (int(170 * ik),))
            cv.alpha_composite(sh.filter(ImageFilter.GaussianBlur(90)))
        for ln in intro:
            ln.draw(cv, t)
        gk = min(ease((t - 2.4) / 0.4), ease((t_intro_out + 0.35 - t) / 0.4))
        if gk > 0.01:
            sc = 0.85 + 0.15 * ease_back((t - 2.4) / 0.45)
            pill(ImageDraw.Draw(cv, "RGBA"), W / 2, 1170, (grp_lay.width - 60 + 80) * sc, 96 * sc, gk)
            place(cv, grp_lay, W / 2, 1170, gk, sc)
        sparkle(cv, 175, 790, t, 1.3, 0.8)
        sparkle(cv, 915, 1090, t, 2.2, 0.6)

        # --- тарау атаулары, жазулар
        for c in chapters:
            c.draw(cv, t)
        for x in items:
            if x["a"] - 0.1 < t < x["b"] and not (x is items[0] and isinstance(x["m"], Clip) and t < t_intro_out + 0.3):
                lt = t - x["a"]
                if x is items[0] and isinstance(x["m"], Clip):
                    lt = t - (t_intro_out + 0.3)
                    x["cap"].draw(cv, lt, x["b"] - t_intro_out - 0.3)
                else:
                    x["cap"].draw(cv, lt - (1.6 if x["title"] else 0), x["b"] - x["a"] - (1.6 if x["title"] else 0))

        # --- жоғарғы бөлік: прогресс + топ белгісі
        if t < t_outro + 0.3:
            progress(cv, t, segs, t_outro + 0.3)
            tk = min(ease((t - 4.6) / 0.4), ease((t_outro + 0.2 - t) / 0.4))
            if tk > 0.01:
                d = ImageDraw.Draw(cv, "RGBA")
                tw = tag_lay.width - 48
                d.rounded_rectangle((60, 128, 60 + tw + 64, 188), radius=30, fill=ACC + (int(220 * tk),))
                d.ellipse((78, 151, 92, 165), fill=(255, 255, 255, int(255 * tk)))
                place(cv, tag_lay, 60 + 32 + tw / 2 + 10, 158, tk)

        # --- финал: фото-коллаж + жазу
        if t > t_outro:
            lt = t - t_outro
            for i, (card, (cx, cy, rot)) in enumerate(zip(cards, card_pos)):
                k = ease_back((lt - 0.35 - i * 0.18) / 0.55, 1.3)
                if k <= 0.01:
                    continue
                drift = math.sin((lt + i) * 1.3) * 6
                r = card.rotate(rot * k + drift * 0.15, resample=Image.BICUBIC, expand=True)
                place(cv, r, cx, cy + drift + (1 - k) * 160, min(1, k * 1.4), 0.55 + 0.45 * k * 0.93)
            for ln in outro:
                ln.draw(cv, t)
            gk2 = ease((lt - 3.6) / 0.4)
            if gk2 > 0.01:
                sc = 0.85 + 0.15 * ease_back((lt - 3.6) / 0.45)
                pill(ImageDraw.Draw(cv, "RGBA"), W / 2, 1680, (grp_lay.width + 20) * sc, 96 * sc, gk2)
                place(cv, grp_lay, W / 2, 1680, gk2, sc)
            sparkle(cv, 150, 1330, t, t_outro + 2.2, 0.7)
            sparkle(cv, 940, 1460, t, t_outro + 3.0, 0.6)
            sparkle(cv, 540, 300, t, t_outro + 1.2, 0.5)

        if t < 0.3:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - t / 0.3)))))
        if t > total - 0.6:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * ease((t - total + 0.6) / 0.6)))))
        return np.asarray(cv.convert("RGB"))

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            Image.fromarray(frame(int(float(s) * FPS))).save(out.replace(".mp4", f"_{s}.png"))
        return

    # --- дыбыс
    audio = pluck_music(total, seed=5, gain=0.55)
    for x in items[1:]:
        add_whoosh(audio, x["a"] - 0.3, 0.6, 0.14 if x["kind"] == 0 else 0.09)
    for c in chapters:
        add_chime(audio, c.t0 + 0.3, 0.14)
        for i, ti in enumerate(c.word.times()):
            add_click(audio, ti, 0.14, seed=i)
    for ln in intro + outro:
        for i, (ch, ti) in enumerate(zip(ln.txt, ln.times())):
            if ch != " ":
                add_click(audio, ti, 0.15, seed=i)
    add_chime(audio, t_outro + 3.7, 0.16)
    audio = np.clip(audio, -0.98, 0.98)
    encode(frame, nf, audio, out, total)


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2], sys.argv[3])

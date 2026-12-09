"""ADecor.kz — Del Papa × Nutella пряник үйі, Instagram Reels монтажы.

Стиль: docs/style/MOTION_STYLE.md (шрифт + моушн), бірақ графика ақ-қара.
Қолдануы: python3 render.py <src_dir> <gfx_dir> <out.mp4>
"""
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, GFX, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
W, H, FPS = 1080, 1920, 30
FONT_DIR = "/usr/share/fonts/opentype/inter/"
F_BLACK = FONT_DIR + "InterDisplay-Black.otf"
F_BOLD = FONT_DIR + "InterDisplay-Bold.otf"
F_SEMI = FONT_DIR + "InterDisplay-SemiBold.otf"
XF = 6  # crossfade frames between shots

# ---------------------------------------------------------------- shots
# file, start, dur, zoom_from, zoom_to, (cx0,cy0)->(cx1,cy1), shot type
SHOTS = [
    ("IMG_4849.mov", 0.0, 2.7, 1.00, 1.10, (0.5, 0.42), (0.5, 0.42)),   # жалпы — hook
    ("IMG_4869.mov", 1.6, 2.0, 1.00, 1.06, (0.5, 0.45), (0.5, 0.42)),   # орта — фасад
    ("IMG_4838.mov", 0.4, 1.8, 1.30, 1.42, (0.55, 0.30), (0.55, 0.32)), # деталь — жарық
    ("IMG_4850.mov", 0.3, 1.9, 1.10, 1.00, (0.45, 0.50), (0.45, 0.50)), # ірі — пряник адам
    ("IMG_4853.mov", 2.3, 2.0, 1.00, 1.06, (0.5, 0.5), (0.5, 0.5)),     # деталь — сыйлық, шырша
    ("IMG_4857.mov", 0.6, 1.8, 1.16, 1.04, (0.5, 0.45), (0.5, 0.45)),   # орта — өрнек
    ("IMG_4843.mov", 0.1, 1.8, 1.00, 1.10, (0.45, 0.50), (0.42, 0.50)), # орта — сақтап қой
    ("IMG_4840.mov", 1.4, 3.2, 1.12, 1.00, (0.45, 0.48), (0.55, 0.48)), # жалпы — финал
]
END_SRC = ("IMG_4840.mov", 4.6, 1.2)  # соңғы карточка фоны
END_DUR = 3.2


def load_frames(name, start, dur):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(dur), "-i", f"{SRC}/{name}",
           "-vf", f"fps={FPS},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return [np.frombuffer(raw, np.uint8, W * H * 3, i * W * H * 3).reshape(H, W, 3) for i in range(n)]


def ease(t):  # easeOutCubic
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_back(t, s=1.4):
    t = min(max(t, 0.0), 1.0) - 1
    return t * t * ((s + 1) * t + s) + 1


def kenburns(frame, z, cx, cy):
    im = Image.fromarray(frame)
    cw, ch = W / z, H / z
    x0 = min(max(cx * W - cw / 2, 0), W - cw)
    y0 = min(max(cy * H - ch / 2, 0), H - ch)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


_VIG = None


def vignette():
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = ((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2
        _VIG = (1 - 0.35 * np.clip(d, 0, 1))[..., None].astype(np.float32)
    return _VIG


def grade_fast(im):
    a = np.asarray(im).astype(np.float32) / 255
    a = np.where(a > 0.85, 0.85 + (a - 0.85) * 0.7, a)
    a = 0.5 + (a - 0.5) * 1.06
    lum = a.mean(2, keepdims=True)
    a = lum + (a - lum) * 0.92
    a = a * vignette()
    return np.clip(a * 255, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- graphics
def font(path, size):
    return ImageFont.truetype(path, size)


def text_layer(txt, fnt, fill=(255, 255, 255), shadow=True, tracking=0):
    """Мәтінді RGBA қабат ретінде (көлеңкесімен) салу."""
    d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    widths = [d0.textlength(c, font=fnt) for c in txt]
    tw = int(sum(widths) + tracking * (len(txt) - 1)) + 4
    asc, desc = fnt.getmetrics()
    th = asc + desc
    pad = 40
    lay = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x = pad
    for c, w in zip(txt, widths):
        d.text((x, pad), c, font=fnt, fill=fill + (255,))
        x += w + tracking
    if shadow:
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        alpha = lay.split()[3].filter(ImageFilter.GaussianBlur(14))
        sh.putalpha(alpha.point(lambda v: int(v * 0.55)))
        sh.alpha_composite(lay)
        lay = sh
    return lay


def place(canvas, lay, cx, cy, opacity=1.0, scale=1.0, blur=0.0, dy=0):
    if opacity <= 0.01:
        return
    if scale != 1.0:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.BICUBIC)
    if blur > 0.3:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    if opacity < 1:
        a = lay.split()[3].point(lambda v: int(v * opacity))
        lay = lay.copy()
        lay.putalpha(a)
    canvas.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2 + dy)))


class Keyword:
    """Үлкен кілт сөз: blur-in + scale 108→100%, соңында blur-out."""

    def __init__(self, txt, t0, t1, y=430, size=150):
        f = font(F_BLACK, size)
        lay = text_layer(txt, f, tracking=-size * 0.03)
        if lay.width > W * 0.92:  # енге сыйғызу
            lay = lay.resize((int(W * 0.92), int(lay.height * W * 0.92 / lay.width)), Image.LANCZOS)
        self.lay, self.t0, self.t1, self.y = lay, t0, t1, y

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        i = ease((t - self.t0) / 0.4)
        o = ease((self.t1 - t) / 0.3)
        k = min(i, o)
        place(cv, self.lay, W / 2, self.y, opacity=k, scale=1.08 - 0.08 * i, blur=(1 - k) * 22)


class Subtitle:
    """Сөзбе-сөз субтитр (blur + opacity)."""

    def __init__(self, txt, t0, t1, y=1240, size=58, step=0.11, font_path=F_BOLD):
        self.f = font(font_path, size)
        self.t0, self.t1, self.y, self.step = t0, t1, y, step
        words = txt.split()
        d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        space = d0.textlength(" ", font=self.f)
        # жолдарға бөлу
        lines, cur, cw = [], [], 0
        for w in words:
            ww = d0.textlength(w, font=self.f)
            if cur and cw + space + ww > W * 0.80:
                lines.append(cur)
                cur, cw = [], 0
            cur.append((w, ww))
            cw += (space if len(cur) > 1 else 0) + ww
        lines.append(cur)
        lh = size * 1.22
        self.items = []
        y0 = y - (len(lines) - 1) * lh / 2
        for li, line in enumerate(lines):
            tot = sum(ww for _, ww in line) + space * (len(line) - 1)
            x = W / 2 - tot / 2
            for w, ww in line:
                self.items.append((text_layer(w, self.f), x + ww / 2, y0 + li * lh))
                x += ww + space

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        o = ease((self.t1 - t) / 0.25)
        for k, (lay, cx, cy) in enumerate(self.items):
            i = ease((t - self.t0 - k * self.step) / 0.22)
            a = min(i, o)
            if a > 0:
                place(cv, lay, cx, cy, opacity=a, blur=(1 - a) * 9, dy=(1 - i) * 14)


class Pill:
    """Ақ таблетка-белгі (қара мәтін)."""

    def __init__(self, txt, t0, t1, y, size=44, inverted=False):
        f = font(F_BOLD, size)
        d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        tw = d0.textlength(txt, font=f)
        ph, pw = int(size * 2.0), int(tw + size * 1.6)
        lay = Image.new("RGBA", (pw + 60, ph + 60), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        bg, fg = ((255, 255, 255, 240), (0, 0, 0, 255)) if not inverted else ((0, 0, 0, 200), (255, 255, 255, 255))
        d.rounded_rectangle((30, 30, 30 + pw, 30 + ph), radius=ph // 2, fill=bg)
        if inverted:
            d.rounded_rectangle((30, 30, 30 + pw, 30 + ph), radius=ph // 2, outline=(255, 255, 255, 120), width=2)
        asc, desc = f.getmetrics()
        d.text((30 + (pw - tw) / 2, 30 + (ph - asc - desc) / 2 + 2), txt, font=f, fill=fg)
        self.lay, self.t0, self.t1, self.y = lay, t0, t1, y

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        i = ease_back((t - self.t0) / 0.35)
        o = ease((self.t1 - t) / 0.25)
        k = min(ease((t - self.t0) / 0.25), o)
        place(cv, self.lay, W / 2, self.y, opacity=k, scale=0.85 + 0.15 * i, blur=(1 - k) * 10)


class Logo:
    def __init__(self, path, width, t0, t1, y, opacity=1.0):
        im = Image.open(path).convert("RGBA")
        self.lay = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
        self.t0, self.t1, self.y, self.op = t0, t1, y, opacity

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        i = ease((t - self.t0) / 0.5)
        o = ease((self.t1 - t) / 0.3)
        k = min(i, o)
        place(cv, self.lay, W / 2, self.y, opacity=k * self.op, scale=1.06 - 0.06 * i, blur=(1 - k) * 16)


class Progress:
    """Жұқа ақ прогресс сызығы — көрерменді соңына дейін ұстайды."""

    def __init__(self, t1):
        self.t1 = t1

    def draw(self, cv, t):
        if t >= self.t1:
            return
        d = ImageDraw.Draw(cv)
        x = int(80 + (W - 160) * min(t / self.t1, 1))
        d.rounded_rectangle((80, 1560, W - 80, 1566), radius=3, fill=(255, 255, 255, 50))
        d.rounded_rectangle((80, 1560, max(x, 86), 1566), radius=3, fill=(255, 255, 255, 220))


class EndCard:
    """Соңы: логотип + «Парақшаға тіркел» + батырма, курсор басады."""

    def __init__(self, t0):
        self.t0 = t0
        self.logo = Logo(f"{GFX}/logo_white.png", 760, t0 + 0.1, 99, 700)
        self.title = Subtitle("Парақшаға тіркел", t0 + 0.6, 99, y=960, size=92, step=0.14, font_path=F_BLACK)
        self.sub = Subtitle("Жаңа жобаларды жіберіп алма", t0 + 1.0, 99, y=1060, size=46, step=0.07,
                            font_path=F_SEMI)
        f = font(F_BLACK, 50)
        self.btn = {}
        for state, (bg, fg) in {"off": ((255, 255, 255, 255), (0, 0, 0, 255)),
                                "on": ((0, 0, 0, 255), (255, 255, 255, 255))}.items():
            txt = "+  Тіркелу" if state == "off" else "✓  Тіркелдің"
            d0 = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
            tw = d0.textlength(txt, font=f)
            pw, ph = int(tw + 130), 120
            lay = Image.new("RGBA", (pw + 80, ph + 80), (0, 0, 0, 0))
            d = ImageDraw.Draw(lay)
            glow = Image.new("RGBA", lay.size, (0, 0, 0, 0))
            ImageDraw.Draw(glow).rounded_rectangle((40, 40, 40 + pw, 40 + ph), radius=60, fill=(255, 255, 255, 90))
            lay.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
            d.rounded_rectangle((40, 40, 40 + pw, 40 + ph), radius=60, fill=bg,
                                outline=(255, 255, 255, 255), width=3)
            asc, desc = f.getmetrics()
            d.text((40 + (pw - tw) / 2, 40 + (ph - asc - desc) / 2 + 2), txt, font=f, fill=fg)
            self.btn[state] = lay
        # курсор
        c = Image.new("RGBA", (90, 110), (0, 0, 0, 0))
        dc = ImageDraw.Draw(c)
        pts = [(10, 6), (10, 86), (30, 68), (44, 100), (58, 94), (44, 62), (72, 62)]
        dc.polygon(pts, fill=(255, 255, 255, 255), outline=(0, 0, 0, 255))
        dc.line(pts + [pts[0]], fill=(0, 0, 0, 255), width=4)
        self.cursor = c

    def draw(self, cv, t):
        if t < self.t0:
            return
        lt = t - self.t0
        self.logo.draw(cv, t)
        self.title.draw(cv, t)
        self.sub.draw(cv, t)
        bt = lt - 1.3
        if bt > 0:
            click = 2.15
            state = "on" if lt > click else "off"
            i = ease_back(bt / 0.4)
            sc = 0.8 + 0.2 * i
            if click < lt < click + 0.3:  # басу сәтіндегі «серпіліс»
                p = (lt - click) / 0.3
                sc *= 1 - 0.08 * np.sin(p * np.pi)
            place(cv, self.btn[state], W / 2, 1230, opacity=ease(bt / 0.25), scale=sc, blur=max(0, 1 - bt / 0.25) * 10)
            # курсор оңнан-төменнен келеді
            ct = ease((lt - 1.6) / 0.5)
            if lt > 1.6:
                cx = W / 2 + 120 + (1 - ct) * 260
                cy = 1250 + (1 - ct) * 300
                csc = 0.85 if click < lt < click + 0.15 else 1.0
                place(cv, self.cursor, cx + 45, cy + 55, opacity=ct, scale=csc)


# ---------------------------------------------------------------- timeline
def build():
    clips = []
    starts = []
    t = 0.0
    for s in SHOTS:
        n = int(round(s[2] * FPS))
        starts.append(t)
        clips.append((s, n))
        t += n / FPS - XF / FPS
    end_start = t
    end_fr = load_frames(*END_SRC)
    total = end_start + END_DUR
    return clips, starts, end_fr, end_start, total


def main():
    clips, starts, end_fr, end_start, total = build()
    s = starts
    ov = [
        # 1 — HOOK: бұл не?
        Logo(f"{GFX}/logo_white.png", 300, 0.0, end_start - 0.1, 175, opacity=0.85),
        Pill("Бұл не?", 0.05, s[1] + 0.1, 330, size=56),
        Keyword("ПРЯНИК ҮЙІ", 0.35, s[1] + 0.15, y=470, size=170),
        Subtitle("Del Papa × Nutella үшін жаңажылдық инсталляция", 0.7, s[1] + 0.15),
        # 2 — орта: фасад
        Subtitle("Бренд үшін арнайы жасалған қысқы үй", s[1] + 0.15, s[2] + 0.1),
        # 3 — деталь: жарық
        Keyword("ЖАРЫҚ", s[2] + 0.1, s[3] + 0.1, y=470),
        Subtitle("Жылы гирлянда мен жарқыраған терезелер", s[2] + 0.2, s[3] + 0.1),
        # 4 — ірі: пряник адам
        Keyword("ДЕТАЛЬ", s[3] + 0.1, s[4] + 0.1, y=470),
        Subtitle("Әр бөлшегі ойластырылған", s[3] + 0.2, s[4] + 0.1),
        # 5 — деталь: сыйлық, кәмпит, шырша
        Subtitle("Кәмпит, сыйлық, шырша — бәрі бір стильде", s[4] + 0.15, s[5] + 0.1),
        # 6 — орта: өрнек
        Subtitle("Қысқы өрнек пен кәмпит-бағаналар", s[5] + 0.15, s[6] + 0.1),
        # 7 — орта: сақта / жібер (охват үшін)
        Pill("Сақтап қой", s[6] + 0.1, s[7] + 0.1, 330, size=56),
        Subtitle("Жаңа жылға идея іздеген досыңа жібер", s[6] + 0.2, s[7] + 0.1),
        # 8 — жалпы: финал
        Keyword("ЖАҢА ЖЫЛ", s[7] + 0.1, end_start + 0.1, y=470, size=170),
        Subtitle("Мерекелік атмосфераны бірге жасайық", s[7] + 0.3, end_start + 0.1),
        Progress(end_start),
        EndCard(end_start),
    ]

    # дыбыс: әр кадрдың өз амбиенті, жұмсақ crossfade (Instagram-да трендтік музыка қосуға болады)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT + ".video.mp4"]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    n_total = int(round(total * FPS))
    end_bg_cache = {}
    cache = {}
    for fi in range(n_total):
        t = fi / FPS
        # фон кадры
        frame = None
        if t < end_start + XF / FPS:
            layers = []
            for ci, ((shot, nfr), st) in enumerate(zip(clips, starts)):
                lf = fi - int(round(st * FPS))
                if lf >= nfr and ci in cache:
                    del cache[ci]
                if 0 <= lf < nfr:
                    if ci not in cache:
                        cache[ci] = load_frames(shot[0], shot[1], shot[2] + 0.2)
                    fr = cache[ci]
                    lf = min(lf, len(fr) - 1)
                    p = lf / max(nfr - 1, 1)
                    pe = p * p * (3 - 2 * p)
                    z = shot[3] + (shot[4] - shot[3]) * pe
                    cx = shot[5][0] + (shot[6][0] - shot[5][0]) * pe
                    cy = shot[5][1] + (shot[6][1] - shot[5][1]) * pe
                    a = min(1.0, (lf + 1) / XF) if st > 0 else 1.0
                    layers.append((kenburns(fr[lf], z, cx, cy), a))
            if layers:
                frame = np.asarray(layers[0][0]).astype(np.float32)
                for im, a in layers[1:]:
                    frame = frame * (1 - a) + np.asarray(im).astype(np.float32) * a
                frame = grade_fast(Image.fromarray(frame.astype(np.uint8)))
        if t >= end_start:
            lf = min(fi - int(round(end_start * FPS)), len(end_fr) - 1)
            lt = t - end_start
            k = ease(lt / 0.6)
            if lf not in end_bg_cache:
                small = Image.fromarray(end_fr[max(lf, 0)]).resize((W // 4, H // 4), Image.BILINEAR)
                end_bg_cache[lf] = small
            small = end_bg_cache[lf].filter(ImageFilter.GaussianBlur(2 + 8 * k))
            bg = np.asarray(small.resize((W, H), Image.BICUBIC)).astype(np.float32)
            bg = bg.mean(2, keepdims=True) * k + bg * (1 - k)  # ақ-қараға өту
            bg = bg * (1 - 0.72 * k)
            bg = np.clip(bg, 0, 255).astype(np.uint8)
            if frame is not None and lt < XF / FPS * 2:
                a = lt / (XF / FPS * 2)
                bg = (frame * (1 - a) + bg * a).astype(np.uint8)
            frame = bg
        cv = Image.fromarray(frame).convert("RGBA")
        for o in ov:
            o.draw(cv, t)
        enc.stdin.write(np.asarray(cv.convert("RGB")).tobytes())
        if fi % 60 == 0:
            print(f"{fi}/{n_total}", flush=True)
    enc.stdin.close()
    enc.wait()

    # ---- дыбыс
    parts, filt = [], []
    for (shot, nfr), st in zip(clips, starts):
        parts += ["-ss", str(shot[1]), "-t", str(nfr / FPS), "-i", f"{SRC}/{shot[0]}"]
    parts += ["-ss", str(END_SRC[1]), "-t", str(END_DUR + 0.5), "-i", f"{SRC}/{END_SRC[0]}"]
    n = len(clips) + 1
    for k in range(n):
        filt.append(f"[{k + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.55[a{k}]")
    chain = "[a0]"
    for k in range(1, n):
        filt.append(f"{chain}[a{k}]acrossfade=d={XF / FPS}:c1=tri:c2=tri[x{k}]")
        chain = f"[x{k}]"
    filt.append(f"{chain}apad,atrim=0:{total},afade=t=in:d=0.3,afade=t=out:st={total - 0.8}:d=0.8[aout]")
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", OUT + ".video.mp4"] + parts + [
        "-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[aout]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", str(total), "-movflags", "+faststart", OUT]
    subprocess.run(cmd, check=True)
    print("done", total)


if __name__ == "__main__":
    main()

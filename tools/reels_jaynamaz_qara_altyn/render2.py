"""Reels #2 — Kaaba-motif black/gold prayer mat. Reuses helpers from build/render.py.
usage (run from scratchpad dir): render2.py OUT.mp4 [t_start t_end]"""
import sys, subprocess, math, json
sys.path.insert(0, "build")
import numpy as np, cv2
from PIL import Image, ImageDraw
import render as R
from render import (W, H, LIME, WHITE, RED, font, ease_out, ease_io, back_out, lerp, text_img, glow, place,
                    pop_state, select_box, pill, fmt, confetti, chevron, arrow_down, warp, grade, GLOW_BG)

U = "/root/.claude/uploads/fab92d7f-bb86-5aff-9f79-f7a3de782fe4/"
SRC = {
    "wide": U + "c2dcc00d-IMG_4938.mov",      # full mat, 30p
    "push": U + "d0ba924d-IMG_4936.mov",      # push-in to Kaaba motif, 30p
    "motif": U + "92f4f262-IMG_4934.mov",     # close-up motif, 60p
    "dots": U + "7f44b8a8-IMG_4933.mov",      # detail gold dots, 60p
    "flip": U + "c62a0f17-IMG_4937.mov",      # landscape, flip / thickness, 30p
    "stock": U + "ace6c937-4258180464977374938.mp4",  # door -> Kaaba, 24p (AI stock)
}
FPS = 30
VO_END = 29.05
TOTAL = 32.5

# speed=(start,end) source-seconds per output-second; dfps = decode fps
SHOTS = [
    dict(t0=0.00, t1=2.45, src="stock", ss=0.0, speed=(1.5, 1.0), z=(1.16, 1.22), c=((.47, .47), (.47, .46)), dfps=30),
    dict(t0=2.45, t1=4.15, src="stock", ss=3.4, z=(1.18, 1.32), c=((.47, .45), (.5, .42)), dfps=30, tout="zoom"),
    dict(t0=4.15, t1=6.14, src="motif", ss=0.0, speed=(0.5, 0.5), z=(1.05, 1.15), c=((.5, .5), (.5, .5)), dfps=60, tin="zoom"),
    dict(t0=6.14, t1=7.76, src="wide", ss=0.3, z=(1.0, 1.07), c=((.5, .5), (.5, .48))),
    dict(t0=7.76, t1=12.36, src="push", ss=0.0, speed=(1.0, 1.0), z=(1.0, 1.1), c=((.5, .5), (.5, .42)), track=(0.5, 0.29)),
    dict(t0=12.36, t1=14.92, src="dots", ss=0.0, speed=(0.8, 0.8), z=(1.05, 1.18), c=((.5, .5), (.48, .5)), dfps=60),
    dict(t0=14.92, t1=15.80, src="motif", ss=1.2, speed=(0.6, 0.6), z=(1.35, 1.55), c=((.5, .5), (.5, .5)), dfps=60, tin="zoom"),
    dict(t0=15.80, t1=18.24, src="wide", ss=0.6, z=(1.0, 1.04), c=((.5, .48), (.5, .48))),
    dict(t0=18.24, t1=21.32, src="flip", ss=0.3, z=(1.0, 1.1), c=((.56, .5), (.56, .52)), tout="zoom"),
    dict(t0=21.32, t1=26.66, src="push", ss=3.0, speed=(0.6, 0.6), z=(1.2, 1.3), c=((.5, .4), (.5, .38)), bg=True, tin="zoom"),
    dict(t0=26.66, t1=VO_END, src="wide", ss=0.0, z=(1.1, 1.15), c=((.5, .45), (.5, .45)), bg=True),
    dict(t0=VO_END, t1=TOTAL, src="stock", ss=4.6, speed=(0.8, 0.8), z=(1.16, 1.3), c=((.47, .44), (.47, .42)), dark=0.45, tin="zoom", dfps=30),
]


def decode(shot):
    p = SRC[shot["src"]]
    dfps = shot.get("dfps", 30)
    sp = shot.get("speed", (1.0, 1.0))
    need = (shot["t1"] - shot["t0"]) * max(sp) + 0.4
    vf = f"fps={dfps}"
    if shot["src"] == "stock":
        vf += ",scale=1080:1920:flags=lanczos,unsharp=5:5:0.7"
    cmd = ["ffmpeg", "-v", "error", "-ss", str(shot["ss"]), "-t", f"{need:.2f}", "-i", p, "-vf", vf,
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                            "-show_entries", "stream_side_data=rotation", "-of", "json", p], capture_output=True, text=True).stdout
    j = json.loads(probe)["streams"][0]
    w, h = j["width"], j["height"]
    rot = 0
    for sd in j.get("side_data_list", []):
        rot = sd.get("rotation", 0)
    if abs(rot) == 90:
        w, h = h, w
    if shot["src"] == "stock":
        w, h = 1080, 1920
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fs = w * h * 3
    return [np.frombuffer(raw[i:i + fs], np.uint8).reshape(h, w, 3) for i in range(0, len(raw) - fs + 1, fs)], dfps


def shot_frame(shot, frames, dfps, lt, dur):
    z0, z1 = shot["z"]; c0, c1 = shot["c"]
    x = lt / dur
    z = lerp(z0, z1, x); cx = lerp(c0[0], c1[0], x); cy = lerp(c0[1], c1[1], x)
    extra, blur = 1.0, 0
    if shot.get("tin") == "zoom" and lt < 0.22:
        q = 1 - ease_out(lt / 0.22); extra += 0.18 * q; blur = int(40 * q)
    if shot.get("tout") == "zoom" and dur - lt < 0.16:
        q = ease_io(1 - (dur - lt) / 0.16); extra += 0.2 * q; blur = max(blur, int(40 * q))
    sp0, sp1 = shot.get("speed", (1.0, 1.0))
    n = 40; st = sum(lerp(sp0, sp1, ease_out(i / n * lt / dur)) for i in range(n)) / n * lt
    idx = min(len(frames) - 1, int(st * dfps))
    src = frames[idx]
    f, M = warp(src, z, cx, cy, extra)
    if blur > 1:
        k = blur | 1; f = cv2.GaussianBlur(f, (k, k), 0)
    if shot.get("bg"):
        small = cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), 6)
        f = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
        f = (f.astype(np.float32) * 0.32 + GLOW_BG).clip(0, 255).astype(np.uint8)
    if shot.get("dark"):
        f = (f.astype(np.float32) * (1 - shot["dark"] * min(1, lt / 0.4))).astype(np.uint8)
    return f, M, idx


# ---------------------------------------------------------------- subtitles
SUBS = [
    (0.00, 0.82, [("Меккеге", 0), ("барып,", 0)]),
    (0.82, 1.98, [("Қағбаны", 1), ("сағынып", 0), ("жүрген", 0)]),
    (1.98, 2.46, [("жандар,", 0)]),
    (2.46, 3.48, [("Қағбаны", 1), ("еске", 0)]),
    (3.48, 4.18, [("салатын,", 0)]),
    (4.18, 5.28, [("қара", 1), ("түсті,", 0)]),
    (5.28, 6.14, [("алтын", 1), ("түсті", 0)]),
    (6.14, 7.00, [("жайнамаздар", 0), ("бар", 0), ("ма", 0)]),
    (7.00, 7.76, [("деген", 0), ("жандарға,", 0)]),
    (7.76, 8.62, [("біз", 0), ("осы", 0), ("үлгіні", 1)]),
    (8.62, 9.45, [("ұсынамыз", 0)]),
    (9.50, 10.14, [("Бұл", 0), ("жерде", 0)]),
    (10.14, 11.30, [("однотонный", 1), ("қара,", 1)]),
    (11.30, 12.36, [("қарап", 0), ("тұрғаныңыздай,", 0)]),
    (12.36, 13.66, [("және", 0), ("де", 0), ("элементтері", 0)]),
    (13.66, 14.90, [("алтын", 1), ("түсті,", 0), ("сары.", 0)]),
    (14.92, 15.80, [("Прям", 0), ("золотой.", 1)]),
    (15.80, 16.64, [("Размері", 0), ("бізде", 0)]),
    (16.64, 18.20, [("бұл", 0), ("жерде", 0), ("стандарт", 1), ("жүреді.", 0)]),
    (18.24, 19.86, [("Қалыңдығы", 0), ("өте", 0), ("қалың,", 1)]),
    (19.86, 20.50, [("сапалы,", 1)]),
    (20.50, 22.08, [("көріп", 0), ("тұрғаныңыздай,", 0)]),
    (22.08, 23.40, [("бұл", 0), ("жайнамаздарды", 0), ("біз", 0)]),
    (23.40, 24.74, [("9", 1), ("жарымнан", 1), ("сатқанбыз.", 0)]),
    (24.76, 25.48, [("Қазір", 0), ("тек", 0), ("қана", 0)]),
    (25.48, 26.64, [("7", 1), ("жарым", 1), ("мың", 1), ("теңге,", 1)]),
    (26.66, 27.40, [("10", 1), ("данасын", 0)]),
    (27.40, 28.34, [("75", 1), ("мың", 1), ("теңгеге", 1)]),
    (28.34, 29.10, [("алып", 0), ("кетесіз.", 0)]),
]
WORDS = json.load(open("v2/words_clean.json"))


def word_times(s, e, n):
    st = [w[0] for w in WORDS if s - 0.05 <= w[0] < e - 0.05]
    if len(st) != n:
        st = [s + (e - s) * i / n * 0.8 for i in range(n)]
    return st


SUB_WT = [word_times(s, e, len(ws)) for s, e, ws in SUBS]
FSUB = font("xb", 64)
SUB_Y = 1395


def draw_subs(ov, t):
    act = [i for i, (s, e, _) in enumerate(SUBS) if s - 0.04 <= t < e + 0.1]
    for i in act[-1:]:
        (s, e, ws), wt = SUBS[i], SUB_WT[i]
        imgs = [text_img(w, FSUB, LIME if hl else WHITE) for w, hl in ws]
        space = 16 - 60
        total = sum(im.width for im in imgs) + space * (len(imgs) - 1)
        x = W / 2 - total / 2
        for im, st in zip(imgs, wt):
            if t >= st - 0.04:
                q = (t - (st - 0.04)) / 0.16
                sc = lerp(0.82, 1.0, back_out(q)) if q < 1 else 1
                place(ov, im, x + im.width / 2, SUB_Y + 14 * (1 - ease_out(q)), sc, ease_out(q * 1.5))
            x += im.width + space


# ---------------------------------------------------------------- graphics
F_HOOK = font("black", 112)
F_SMALL = font("b", 46)
F_MED = font("sb", 50)
F_PRICE = font("black", 128)
TRACK = {}
_thumb = None


def thumb():
    global _thumb
    if _thumb is None:
        p = Image.open("v2/f4936.png").convert("RGB")
        w, h = p.size
        p = p.crop((int(0.0 * w), int(0.07 * h), int(1.0 * w), int(0.88 * h))).resize((150, 236), Image.LANCZOS)
        m = Image.new("L", p.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, p.width - 1, p.height - 1], 14, fill=255)
        t = Image.new("RGBA", (p.width + 10, p.height + 10), (0, 0, 0, 0))
        pr = p.convert("RGBA"); pr.putalpha(m); t.alpha_composite(pr, (5, 5))
        ImageDraw.Draw(t).rounded_rectangle([2, 2, t.width - 3, t.height - 3], 16, outline=LIME + (255,), width=4)
        _thumb = t
    return _thumb


def chip(label, swatch):
    k = ("chip", label, swatch)
    if k in R._cache:
        return R._cache[k]
    f = font("b", 46)
    bb = f.getbbox(label)
    w = bb[2] - bb[0] + 130; h = 92
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w - 3, h - 3], 46, fill=(14, 14, 14, 235), outline=(255, 255, 255, 70), width=2)
    d.ellipse([22, 20, 74, 72], fill=swatch + (255,), outline=(255, 255, 255, 160), width=3)
    d.text((94 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), label, font=f, fill=WHITE)
    R._cache[k] = im
    return im


def boxed(ov, d, txt, cx, cy, t_in, t_out, size=112):
    s, a = pop_state(_T[0], t_in, t_out)
    im = text_img(txt, font("black", size))
    place(ov, im, cx, cy, s, a)
    if a > 0:
        select_box(ov, d, cx, cy, (im.width - 60) * s + 56, (im.height - 60) * s + 40, (_T[0] - t_in - 0.05) / 0.35, a)


_T = [0.0]


def graphics(ov, t):
    _T[0] = t
    d = ImageDraw.Draw(ov)

    # HOOK 0 - 4.1
    if t < 4.15:
        to = 4.1
        s, a = pop_state(t, 0.4, to)
        place(ov, text_img("Меккеге барғандар", F_SMALL, LIME), W / 2, 360, s, a)
        boxed(ov, d, "ҚАҒБАНЫ", W / 2, 480, 0.05, to, 124)
        s2, a2 = pop_state(t, 1.0, to)
        place(ov, glow(pill("САҒЫНДЫҢЫЗ БА?", font("black", 70)), 20, 0.5, key="sag"), W / 2, 630, s2, a2)
        confetti(d, t, min(1, t * 3) * (1 - ease_io((t - 3.9) / 0.2)))

    # colour chips 4.18 - 6.1
    if 4.15 <= t < 6.16:
        to = 6.1
        s, a = pop_state(t, 4.2, to)
        place(ov, chip("қара", (12, 12, 12)), W / 2 - 170, 470, s, a)
        s2, a2 = pop_state(t, 5.3, to)
        place(ov, chip("алтын", (214, 182, 92)), W / 2 + 170, 470, s2, a2)
        s3, a3 = pop_state(t, 4.3, to)
        place(ov, text_img("түстері", F_SMALL, LIME), W / 2, 370, s3, a3)
        confetti(d, t, a)

    # tracking label on motif 7.85 - 12.3
    if 7.8 <= t < 12.36 and t in TRACK:
        px, py = TRACK[t]
        to = 12.3
        s, a = pop_state(t, 7.85, to)
        col = LIME + (int(255 * a),)
        r = 20 + 5 * math.sin(t * 7)
        d.ellipse([px - r, py - r, px + r, py + r], outline=col, width=4)
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=col)
        lx, ly = W / 2, 300
        prog = ease_out((t - 7.9) / 0.35)
        ex, ey = lerp(px, lx, prog), lerp(py - r, ly + 62, prog)
        d.line([(px, py - r), (ex, ey)], fill=col, width=4)
        if prog > 0.6:
            im = text_img("ОСЫ ҮЛГІ", font("black", 92))
            s2, a2 = pop_state(t, 8.1, to)
            place(ov, im, lx, ly, s2, a2 * a)
            select_box(ov, d, lx, ly, (im.width - 60) * s2 + 50, (im.height - 60) * s2 + 36, (t - 8.15) / 0.3, a2 * a)
        if t > 10.1:
            s3, a3 = pop_state(t, 10.15, to)
            place(ov, chip("однотонный қара", (12, 12, 12)), W / 2, 1180, s3, a3)

    # gold dots detail 12.4 - 14.9 : arrows to the dots
    if 12.36 <= t < 14.95:
        to = 14.9
        s, a = pop_state(t, 13.6, to)
        place(ov, text_img("алтын түсті", F_SMALL, LIME), W / 2, 330, s, a)
        boxed(ov, d, "ЭЛЕМЕНТТЕР", W / 2, 440, 12.85, to, 96)
        for i, (tx, ty) in enumerate([(380, 820), (700, 900)]):
            p = ease_out((t - 13.0 - i * 0.18) / 0.4)
            if p > 0:
                sx, sy = W / 2 + (i * 2 - 1) * 60, 520
                ex, ey = lerp(sx, tx, p), lerp(sy, ty, p)
                col = LIME + (int(255 * a if t > 13.6 else 255 * min(1, p * 2)),)
                d.line([(sx, sy), (ex, ey)], fill=col, width=5)
                ang = math.atan2(ey - sy, ex - sx)
                for da in (2.6, -2.6):
                    d.line([(ex, ey), (ex + 26 * math.cos(ang + da), ey + 26 * math.sin(ang + da))], fill=col, width=5)
        confetti(d, t, 1 - ease_io((t - 14.7) / 0.2))

    # "Прям золотой" 14.92 - 15.8
    if 14.92 <= t < 15.82:
        s, a = pop_state(t, 14.95, 15.78, dur=0.24)
        place(ov, text_img("ПРЯМ", font("black", 120)), W / 2, 420, s, a)
        s2, a2 = pop_state(t, 15.15, 15.78, dur=0.24)
        place(ov, glow(pill("ЗОЛОТОЙ", font("black", 120)), 28, 0.6, key="zol"), W / 2, 570, s2 * (1 + 0.03 * math.sin(t * 14)), a2)

    # standard size 15.8 - 18.2 : dimension lines
    if 15.8 <= t < 18.24:
        to = 18.2
        k = 1 - ease_io((t - 18.0) / 0.2)
        col = LIME + (int(255 * k),)
        p1 = ease_out((t - 15.9) / 0.6)
        if p1 > 0:  # horizontal (width) near top edge
            y = 300; x0, x1 = 90, 990; xm = W / 2
            d.line([(xm - (xm - x0) * p1, y), (xm + (x1 - xm) * p1, y)], fill=col, width=5)
            if p1 > 0.95:
                for xx, sg in ((x0, 1), (x1, -1)):
                    d.line([(xx, y), (xx + sg * 22, y - 16)], fill=col, width=5)
                    d.line([(xx, y), (xx + sg * 22, y + 16)], fill=col, width=5)
                    d.line([(xx, y - 24), (xx, y + 24)], fill=col, width=4)
        p2 = ease_out((t - 16.2) / 0.6)
        if p2 > 0:  # vertical (length) along right edge
            x = 985; y0, y1 = 360, 1240; ym = (y0 + y1) / 2
            d.line([(x, ym - (ym - y0) * p2), (x, ym + (y1 - ym) * p2)], fill=col, width=5)
            if p2 > 0.95:
                for yy, sg in ((y0, 1), (y1, -1)):
                    d.line([(x, yy), (x - 16, yy + sg * 22)], fill=col, width=5)
                    d.line([(x, yy), (x + 16, yy + sg * 22)], fill=col, width=5)
                    d.line([(x - 24, yy), (x + 24, yy)], fill=col, width=4)
        s, a = pop_state(t, 15.85, to)
        place(ov, text_img("өлшемі", F_SMALL, LIME), W / 2, 420, s, a)
        boxed(ov, d, "СТАНДАРТ", W / 2, 530, 16.9, to, 112)
        confetti(d, t, k)

    # thickness 18.24 - 21.3
    if 18.24 <= t < 21.32:
        to = 21.2
        s, a = pop_state(t, 18.3, to)
        place(ov, text_img("қалыңдығы", F_SMALL, LIME), W / 2, 360, s, a)
        boxed(ov, d, "ӨТЕ ҚАЛЫҢ", W / 2, 475, 19.1, to, 112)
        s2, a2 = pop_state(t, 19.9, to)
        place(ov, glow(pill("САПАЛЫ", font("black", 72)), 20, 0.5, key="sap"), W / 2 + 200, 625, s2, a2, rot=-6)
        confetti(d, t, a)

    # price 21.32 - 26.66
    if 21.32 <= t < 26.7:
        k = 1 - ease_io((t - 26.5) / 0.18)
        s1, a1 = pop_state(t, 22.2, 26.66)
        place(ov, text_img("бұрын", F_SMALL), W / 2, 450, s1, a1 * 0.85)
        old = text_img(fmt(9500), F_PRICE)
        dim = 1 - 0.55 * ease_out((t - 24.3) / 0.3)
        place(ov, old, W / 2, 570, s1, a1 * dim)
        if t > 24.3:
            p = ease_out((t - 24.3) / 0.28); hw = (old.width - 80) / 2
            d.line([(W / 2 - hw, 580), (W / 2 - hw + 2 * hw * p, 560)], fill=RED + (int(255 * a1 * k),), width=12)
        arrow_down(d, W / 2, 680, 800, (t - 24.7) / 0.4, LIME + (int(255 * k),))
        s3, a3 = pop_state(t, 24.76, 26.66)
        place(ov, text_img("қазір", F_SMALL, LIME), W / 2 - 230, 740, s3, a3)
        if t >= 25.48:
            val = 9500 - 2000 * ease_out((t - 25.48) / 0.45)
            val = round(val / 100) * 100
            s4, a4 = pop_state(t, 25.48, 26.66, dur=0.32)
            place(ov, glow(pill(fmt(val), font("black", 132)), 26, 0.6, key=f"q{val}"), W / 2, 930, s4, a4)
            s5, a5 = pop_state(t, 26.0, 26.66)
            place(ov, pill("−21%", font("black", 60), red=True), W / 2 + 330, 830, s5, a5, rot=8)
        confetti(d, t, k)

    # 10 pcs 26.66 - 29.05
    if 26.66 <= t < VO_END + 0.05:
        k = 1 - ease_io((t - VO_END + 0.2) / 0.2)
        s0, a0 = pop_state(t, 26.68, VO_END)
        place(ov, text_img("10 данасын", F_SMALL, LIME), W / 2, 330, s0, a0)
        th = thumb()
        for i in range(10):
            r, c = divmod(i, 5)
            s, a = pop_state(t, 26.72 + i * 0.07, VO_END, dur=0.24)
            place(ov, th, W / 2 + (c - 2) * 185, 560 + r * 270, s, a * k)
        s2, a2 = pop_state(t, 27.4, VO_END, dur=0.3)
        place(ov, glow(pill("= " + fmt(75000), font("black", 104)), 24, 0.6, key="p75"), W / 2, 1075, s2, a2)
        confetti(d, t, k)

    # CTA
    if t >= VO_END + 0.05:
        t0 = VO_END + 0.08
        s1, a1 = pop_state(t, t0)
        place(ov, text_img("тапсырыс беру үшін", F_SMALL, LIME), W / 2, 560, s1, a1)
        boxed(ov, d, "DIRECT-ке", W / 2, 680, t0 + 0.12, None, 112)
        s2, a2 = pop_state(t, t0 + 0.45)
        place(ov, pill("«ЖАЙНАМАЗ» деп жазыңыз", font("black", 54)), W / 2, 830, s2, a2)
        s3, a3 = pop_state(t, t0 + 0.8)
        place(ov, text_img("Сақтап қойыңыз — керек болады", F_MED), W / 2, 960, s3, a3 * 0.9)
        if t > t0 + 1.0:
            for i in range(3):
                ph = ((t - t0 - 1.0) * 1.6 - i * 0.22) % 1.0
                al = math.sin(ph * math.pi) * min(1, (t - t0 - 1.0) * 3)
                chevron(d, W / 2, 1090 + i * 62, 52, LIME + (int(255 * al),))
        confetti(d, t, min(1, (t - t0) * 3))


def main():
    out = sys.argv[1]
    ta = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    tb = float(sys.argv[3]) if len(sys.argv) > 3 else TOTAL
    nfr = int(round(TOTAL * FPS))
    f0, f1 = int(round(ta * FPS)), min(nfr, int(round(tb * FPS)))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-ss", f"{ta}", "-t", f"{(f1 - f0) / FPS}", "-i", "v2/mix.wav",
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
           "-level", "4.2", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for shot in SHOTS:
        a, b = int(round(shot["t0"] * FPS)), int(round(shot["t1"] * FPS))
        if b <= f0 or a >= f1:
            continue
        frames, dfps = decode(shot)
        dur = shot["t1"] - shot["t0"]
        tr = shot.get("track"); prev = None; pt = None; last = -1
        for fi in range(a, b):
            lt = (fi - a) / FPS
            t = fi / FPS
            f, M, idx = shot_frame(shot, frames, dfps, lt, dur)
            if tr is not None:
                sp = frames[idx]
                g = cv2.cvtColor(cv2.resize(sp, (sp.shape[1] // 2, sp.shape[0] // 2)), cv2.COLOR_RGB2GRAY)
                if pt is None:
                    pt = np.float32([[[tr[0] * g.shape[1], tr[1] * g.shape[0]]]])
                elif idx != last:
                    nxt, st_, _ = cv2.calcOpticalFlowPyrLK(prev, g, pt, None, winSize=(41, 41), maxLevel=3)
                    if st_[0][0] == 1:
                        pt = 0.5 * pt + 0.5 * nxt
                prev = g; last = idx
                sx, sy = pt[0, 0, 0] * 2, pt[0, 0, 1] * 2
                TRACK[t] = (M[0, 0] * sx + M[0, 2], M[1, 1] * sy + M[1, 2])
            if fi < f0 or fi >= f1:
                continue
            f = grade(f)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            graphics(ov, t)
            if t < VO_END + 0.1:
                draw_subs(ov, t)
            o = np.asarray(ov, dtype=np.float32)
            al = o[..., 3:4] / 255.0
            f = (f.astype(np.float32) * (1 - al) + o[..., :3] * al).astype(np.uint8)
            enc.stdin.write(f.tobytes())
        del frames
    enc.stdin.close(); enc.wait()
    print("done", out)


if __name__ == "__main__":
    main()

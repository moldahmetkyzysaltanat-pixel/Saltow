"""Reels renderer: shots + camera moves + motion graphics + subtitles -> MP4.
usage: render.py OUT.mp4 [t_start t_end]   (range for previews)"""
import sys, subprocess, math, json
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

U = "/root/.claude/uploads/fab92d7f-bb86-5aff-9f79-f7a3de782fe4/"
SRC = {
    "fringe": U + "26efafd2-IMG_4240.mov",
    "back": U + "9c0c1925-IMG_4241.mov",
    "pan": U + "e54312cb-IMG_4242.mov",
    "kaaba": U + "154dfa9d-4582408743073417150.mp4",
    "photo": U + "4bf255d6-image.jpg",
}
W, H, FPS = 1080, 1920, 24
TOTAL = 26.0
LIME = (223, 255, 58)
WHITE = (255, 255, 255)
RED = (235, 72, 77)
FD = "/usr/share/fonts/opentype/inter/"


def font(w, size):
    return ImageFont.truetype(FD + {"black": "Inter-Black.otf", "xb": "Inter-ExtraBold.otf",
                                    "b": "Inter-Bold.otf", "sb": "Inter-SemiBold.otf",
                                    "m": "Inter-Medium.otf"}[w], size)


def ease_out(x):
    x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3


def ease_io(x):
    x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)


def back_out(x):
    x = min(max(x, 0.0), 1.0); c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def lerp(a, b, x):
    return a + (b - a) * x


# ---------------------------------------------------------------- shots
# cam: z0,z1 zoom (1 = cover), c0,c1 normalized centre, e: easing name
SHOTS = [
    dict(t0=0.00, t1=1.25, src="kaaba", ss=2.0, z=(1.12, 1.28), c=((.5, .47), (.5, .45)), tout="zoom", sharpen=True),
    dict(t0=1.25, t1=3.05, src="photo", z=(3.0, 1.06), c=((.49, .52), (.49, .555)), e="out", tin="zoom"),
    dict(t0=3.05, t1=4.95, src="kaaba", ss=7.5, z=(1.0, 1.1), c=((.5, .5), (.5, .48)), sharpen=True),
    dict(t0=4.95, t1=6.62, src="pan", ss=0.2, z=(1.04, 1.12), c=((.5, .5), (.5, .5)), speed=(1.7, 1.0)),
    dict(t0=6.62, t1=8.48, src="photo", z=(1.07, 1.3), c=((.49, .56), (.49, .5)), e="io"),
    dict(t0=8.48, t1=10.38, src="fringe", ss=0.3, z=(1.0, 1.12), c=((.5, .5), (.5, .52)), track=(0.52, 0.56)),
    dict(t0=10.38, t1=11.75, src="back", ss=0.4, z=(1.1, 1.22), c=((.5, .5), (.52, .5))),
    dict(t0=11.75, t1=13.25, src="pan", ss=3.4, z=(1.55, 1.7), c=((.5, .45), (.5, .5)), dec=(1620, 2880)),
    dict(t0=13.25, t1=15.95, src="photo", z=(2.1, 2.45), c=((.5, .40), (.5, .43)), e="io", tout="zoom"),
    dict(t0=15.95, t1=19.30, src="pan", ss=1.0, z=(1.15, 1.25), c=((.5, .5), (.5, .55)), bg=True, tin="zoom"),
    dict(t0=19.30, t1=21.36, src="photo", z=(1.1, 1.2), c=((.49, .55), (.49, .55)), bg=True),
    dict(t0=21.36, t1=22.55, src="fringe", ss=2.6, z=(1.15, 1.25), c=((.5, .5), (.5, .5)), tout="zoom"),
    dict(t0=22.55, t1=TOTAL, src="kaaba", ss=11.0, z=(1.0, 1.12), c=((.5, .48), (.5, .47)), dark=0.5, tin="zoom", sharpen=True),
]

_photo = None


def photo():
    global _photo
    if _photo is None:
        im = Image.open(SRC["photo"]).convert("RGB")
        _photo = np.array(im)
    return _photo


def decode(shot, nframes):
    if shot["src"] == "photo":
        return None
    sw, sh = shot.get("dec", (1215, 2160))
    sp = shot.get("speed", (1.0, 1.0))
    need = (shot["t1"] - shot["t0"]) * max(sp) + 0.5
    vf = f"fps={FPS},scale={sw}:{sh}:flags=lanczos"
    if shot.get("sharpen"):
        vf += ",unsharp=5:5:0.8"
    cmd = ["ffmpeg", "-v", "error", "-ss", str(shot["ss"]), "-t", f"{need:.2f}", "-i", SRC[shot["src"]],
           "-vf", vf, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fs = sw * sh * 3
    return [np.frombuffer(raw[i:i + fs], np.uint8).reshape(sh, sw, 3) for i in range(0, len(raw) - fs + 1, fs)]


def warp(img, z, cx, cy, extra=1.0):
    sh, sw = img.shape[:2]
    s = max(W / sw, H / sh) * z * extra
    hw, hh = W / (2 * s), H / (2 * s)
    px = min(max(cx * sw, hw), sw - hw)
    py = min(max(cy * sh, hh), sh - hh)
    M = np.float32([[s, 0, W / 2 - s * px], [0, s, H / 2 - s * py]])
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR if s >= 1 else cv2.INTER_AREA,
                          borderMode=cv2.BORDER_REFLECT), M


# grade: gentle S-curve, a touch warm, vignette
_x = np.arange(256) / 255.0
_s = _x + 0.10 * np.sin(2 * np.pi * (_x - 0.5)) * -0.5 * 0 + 0.06 * (_x - 0.5) * (1 - abs(2 * _x - 1)) * 2
_curve = np.clip(_x + 0.35 * (_x - 0.5) * (1 - np.abs(2 * _x - 1)) * 0.5, 0, 1)
LUT = np.stack([np.clip(_curve * 1.015, 0, 1), _curve, np.clip(_curve * 0.975, 0, 1)], 1)
LUT = (LUT * 255).astype(np.uint8).reshape(256, 1, 3)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
_r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
VIG = (1 - 0.28 * np.clip(_r, 0, 1) ** 2.2)[..., None].astype(np.float32)


_top = np.clip(1 - (yy - 150) / 800, 0, 1) ** 1.6 * 0.5
_bot = np.exp(-((yy - 1400) / 210) ** 2) * 0.42
SCRIM = (VIG[..., 0] * (1 - np.maximum(_top, _bot)))[..., None].astype(np.float32)


def grade(f):
    f = cv2.LUT(f, LUT)
    return (f.astype(np.float32) * SCRIM).astype(np.uint8)


# ---------------------------------------------------------------- graphics helpers
_cache = {}


def text_img(txt, f, fill=WHITE, shadow=True, stroke=0, key=None):
    k = key or (txt, f.path, f.size, fill, shadow, stroke)
    if k in _cache:
        return _cache[k]
    bb = f.getbbox(txt, stroke_width=stroke)
    pad = 30
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.text((pad - bb[0], pad - bb[1]), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        a = im.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.75))
        sh.putalpha(a)
        sh2 = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sh2.paste(sh, (0, 4))
        im = Image.alpha_composite(sh2, im)
    _cache[k] = im
    return im


def glow(im, r=16, a=0.55, key=None):
    k = ("glow", key or id(im), r, a)
    if k in _cache:
        return _cache[k]
    pad = r * 2
    base = Image.new("RGBA", (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    base.alpha_composite(im, (pad, pad))
    al = base.split()[3].filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * a))
    g = Image.new("RGBA", base.size, LIME + (0,)); g.putalpha(al)
    out = Image.alpha_composite(g, base)
    _cache[k] = out
    return out


def place(ov, im, cx, cy, scale=1.0, alpha=1.0, rot=0):
    if alpha <= 0.01 or scale <= 0.01:
        return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 0.999:
        a = im.split()[3].point(lambda v: int(v * alpha))
        im = im.copy(); im.putalpha(a)
    ov.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def pop_state(t, t_in, t_out=None, dur=0.28, out_dur=0.2):
    """returns (scale, alpha) for a back-out pop in and fade out"""
    if t < t_in:
        return 0, 0
    x = (t - t_in) / dur
    s = lerp(0.6, 1.0, back_out(x)) if x < 1 else 1.0
    a = ease_out(x * 1.6)
    if t_out is not None and t > t_out - out_dur:
        y = ease_io((t - (t_out - out_dur)) / out_dur)
        a *= 1 - y; s *= 1 - 0.08 * y
    return s, a


def select_box(ov, d, cx, cy, w, h, prog, alpha=1.0, color=LIME):
    """Figma-like selection rectangle with corner handles; prog draws it in."""
    if prog <= 0 or alpha <= 0:
        return
    col = color + (int(255 * alpha),)
    x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    p = ease_out(prog)
    hw = w / 2 * p
    d.line([(cx - hw, y0), (cx + hw, y0)], fill=col, width=4)
    d.line([(cx - hw, y1), (cx + hw, y1)], fill=col, width=4)
    vh = h / 2 * ease_out((prog - 0.3) / 0.7)
    if vh > 0:
        d.line([(x0, cy - vh), (x0, cy + vh)], fill=col, width=4)
        d.line([(x1, cy - vh), (x1, cy + vh)], fill=col, width=4)
    if prog > 0.6:
        hs = 9 * ease_out((prog - 0.6) / 0.4)
        for (x, y) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            d.rectangle([x - hs, y - hs, x + hs, y + hs], fill=col)


def rounded(d, box, r, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, r, fill=fill, outline=outline, width=width)


# pixel confetti (style signature)
_rng = np.random.default_rng(3)
CONF = [(int(_rng.uniform(60, W - 60)), int(_rng.uniform(160, 1250)), int(_rng.choice([8, 10, 12])),
         _rng.uniform(0, 3), _rng.uniform(0.7, 1.6)) for _ in range(9)]


def confetti(d, t, k=1.0):
    for (x, y, s, ph, sp) in CONF:
        v = (math.sin(t * sp * 3 + ph * 3) + 1) / 2
        if v > 0.45:
            a = int(255 * k * min(1, (v - 0.45) * 4))
            d.rectangle([x, y, x + s, y + s], fill=LIME + (a,))


def chevron(d, cx, cy, w, col, width=7):
    d.line([(cx - w, cy - w * 0.55), (cx, cy + w * 0.45), (cx + w, cy - w * 0.55)], fill=col, width=width, joint="curve")


def arrow_down(d, cx, y0, y1, prog, col):
    if prog <= 0:
        return
    ye = lerp(y0, y1, ease_out(prog))
    d.line([(cx, y0), (cx, ye)], fill=col, width=5)
    if prog > 0.7:
        d.line([(cx - 16, ye - 18), (cx, ye), (cx + 16, ye - 18)], fill=col, width=5, joint="curve")


# ---------------------------------------------------------------- subtitles
SUBS = [  # (start, end, [(word, highlight)])
    (3.08, 4.06, [("Бізде", 0), ("Меккені", 1)]),
    (4.06, 4.94, [("сағынып", 0), ("келген", 0)]),
    (4.94, 6.60, [("жандар", 0), ("өте", 0), ("көп", 0), ("келеді", 0)]),
    (6.64, 7.56, [("Сол", 0), ("кісілерге", 0)]),
    (7.56, 8.48, [("біз", 0), ("ұсынамыз", 0)]),
    (8.48, 9.60, [("Кілемше", 1), ("жайнамаздар", 0)]),
    (9.60, 10.40, [("бұл", 0), ("жайнамаздар", 0)]),
    (10.42, 11.54, [("Бұл", 0), ("жайнамаздың", 0), ("бізде", 0)]),
    (11.54, 12.42, [("тек", 0), ("қана", 0), ("алтауы", 1)]),
    (12.42, 13.24, [("ғана", 0), ("қалды", 0)]),
    (13.26, 13.90, [("Сол", 0), ("себепті", 0)]),
    (13.90, 14.92, [("бұл", 0), ("жайнамазға", 0)]),
    (14.92, 15.96, [("жеңілдік", 1), ("жүріп", 0), ("жатыр", 0)]),
    (16.00, 17.02, [("15", 0), ("мың", 0), ("теңгеден", 0)]),
    (17.02, 17.48, [("сатылған", 0)]),
    (17.48, 18.24, [("қазір", 0), ("тек", 0), ("қана", 0)]),
    (18.24, 19.30, [("10", 1), ("мың", 1), ("теңге", 1)]),
    (19.30, 20.64, [("Алтауын", 0), ("бірден", 0)]),
    (20.64, 21.36, [("60", 1), ("мың", 1), ("теңгеге", 1)]),
    (21.36, 22.60, [("алып", 0), ("кетсеңіз", 0), ("болады", 0)]),
]
WORDS = json.load(open("words_clean.json"))
SUB_Y = 1395
FSUB = font("xb", 66)


def word_times(s, e, n):
    # use whisper word starts falling in [s,e) when count matches, else spread evenly
    st = [w[0] for w in WORDS if s - 0.05 <= w[0] < e - 0.05]
    if len(st) != n:
        st = [s + (e - s) * i / n * 0.8 for i in range(n)]
    return st


SUB_WT = [word_times(s, e, len(ws)) for s, e, ws in SUBS]


def draw_subs(ov, t):
    act = [i for i, (s, e, _) in enumerate(SUBS) if s - 0.04 <= t < e + 0.1]
    for i in act[-1:]:
        (s, e, ws), wt = SUBS[i], SUB_WT[i]
        imgs = [text_img(w, FSUB, LIME if hl else WHITE) for w, hl in ws]
        space = 18 - 60  # images carry 30px padding each side
        total = sum(i.width for i in imgs) + space * (len(imgs) - 1)
        x = W / 2 - total / 2
        for im, st in zip(imgs, wt):
            if t >= st - 0.04:
                x_ = (t - (st - 0.04)) / 0.16
                sc = lerp(0.82, 1.0, back_out(x_)) if x_ < 1 else 1
                a = ease_out(x_ * 1.5)
                dy = 14 * (1 - ease_out(x_))
                place(ov, im, x + im.width / 2, SUB_Y + dy, sc, a)
            x += im.width + space


# ---------------------------------------------------------------- scene graphics
F_HOOK = font("black", 112)
F_SMALL = font("b", 46)
F_MED = font("sb", 52)
F_BIG = font("black", 150)
F_PRICE = font("black", 128)
F_CARD = font("b", 40)

_thumb = None


def thumb():
    global _thumb
    if _thumb is None:
        p = Image.open(SRC["photo"]).convert("RGB")
        w, h = p.size
        p = p.crop((int(0.01 * w), int(0.115 * h), int(0.975 * w), int(0.975 * h))).resize((210, 330), Image.LANCZOS)
        m = Image.new("L", p.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, p.width - 1, p.height - 1], 18, fill=255)
        t = Image.new("RGBA", (p.width + 12, p.height + 12), (0, 0, 0, 0))
        pr = p.convert("RGBA"); pr.putalpha(m)
        t.alpha_composite(pr, (6, 6))
        ImageDraw.Draw(t).rounded_rectangle([3, 3, t.width - 4, t.height - 4], 20, outline=LIME + (255,), width=4)
        _thumb = t
    return _thumb


def fmt(n):
    return f"{int(round(n)):,}".replace(",", " ") + " ₸"


TRACK = {}  # frame time -> output point (for tracking label)


def graphics(ov, t):
    d = ImageDraw.Draw(ov)

    # ---------- HOOK 0 - 3.05
    if t < 3.1:
        tout = 3.05
        s, a = pop_state(t, 0.06, tout)
        im = text_img("ҚАҒБА ЕСІГІ", F_HOOK)
        cy = 470
        place(ov, im, W / 2, cy, s, a)
        if a > 0:
            select_box(ov, d, W / 2, cy, (im.width - 60) * s + 56, (im.height - 60) * s + 40, (t - 0.12) / 0.35, a)
        s2, a2 = pop_state(t, 0.55, tout)
        place(ov, text_img("бейнесіндегі", F_SMALL, LIME), W / 2, cy - 118, s2, a2)
        s3, a3 = pop_state(t, 2.25, tout)
        place(ov, glow(pill("ЖАЙНАМАЗ", font("black", 80)), 20, 0.5, key="jn"), W / 2, cy + 150, s3, a3)
        confetti(d, t, min(1, t * 3) * (1 - ease_io((t - 2.85) / 0.2)))

    # ---------- Kilemshe tracking label 8.55 - 10.35
    if 8.55 <= t < 10.4 and t in TRACK:
        px, py = TRACK[t]
        s, a = pop_state(t, 8.6, 10.38)
        col = LIME + (int(255 * a),)
        r = 16 + 4 * math.sin(t * 8)
        d.ellipse([px - r, py - r, px + r, py + r], outline=col, width=4)
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=col)
        lx, ly = W / 2 + 40, 520
        prog = ease_out((t - 8.65) / 0.3)
        ex, ey = lerp(px, lx, prog), lerp(py - r, ly + 70, prog)
        d.line([(px, py - r), (ex, ey)], fill=col, width=4)
        if prog > 0.6:
            im = text_img("КІЛЕМШЕ", font("black", 96))
            s2, a2 = pop_state(t, 8.82, 10.38)
            place(ov, im, lx, ly, s2, a2 * a)
            select_box(ov, d, lx, ly, (im.width - 60) * s2 + 50, (im.height - 60) * s2 + 36, (t - 8.85) / 0.3, a2 * a)
            s3, a3 = pop_state(t, 9.05, 10.38)
            place(ov, text_img("шашақты жиегімен", F_SMALL, LIME), lx, ly - 105, s3, a3)

    # ---------- stock card 10.9 - 13.2
    if 10.9 <= t < 13.3:
        s, a = pop_state(t, 10.95, 13.22)
        card = Image.new("RGBA", (700, 300), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        rounded(cd, [6, 6, 693, 293], 34, fill=(14, 14, 14, 240), outline=(255, 255, 255, 60), width=2)
        cd.text((48, 40), "Қоймада қалды", font=F_CARD, fill=(255, 255, 255, 200))
        cd.text((560, 44), "дана", font=font("m", 34), fill=(255, 255, 255, 120))
        n = 12 - 6 * ease_out((t - 11.55) / 0.6)
        n = int(round(n)) if t > 11.55 else 12
        cd.text((48, 98), f"{n}", font=font("black", 120), fill=LIME + (255,))
        # bar
        rounded(cd, [48, 240, 652, 258], 9, fill=(255, 255, 255, 40))
        fr = n / 24
        rounded(cd, [48, 240, 48 + 604 * fr, 258], 9, fill=LIME + (255,))
        # badge
        if t > 12.45:
            bs = back_out((t - 12.45) / 0.25)
            b = pill("СОҢҒЫ 6", font("black", 46), red=True)
            card.alpha_composite(b.resize((int(b.width * bs) or 1, int(b.height * bs) or 1)),
                                 (int(470 - b.width * bs / 2), int(150 - b.height * bs / 2)))
        place(ov, glow(card, 22, 0.25, key=f"card{n}{int(t>12.45)}{int(min(1,(t-12.45)/0.25)*10)}"), W / 2, 520, s, a)
        confetti(d, t, a)

    # ---------- discount 13.3 - 15.95
    if 13.25 <= t < 16.0:
        s1, a1 = pop_state(t, 13.3, 15.9)
        place(ov, text_img("сол себепті", F_SMALL, LIME), W / 2, 380, s1, a1)
        s, a = pop_state(t, 14.9, 15.9, dur=0.3)
        im = text_img("ЖЕҢІЛДІК", F_HOOK)
        place(ov, im, W / 2, 500, s, a)
        if a > 0:
            select_box(ov, d, W / 2, 500, (im.width - 60) * s + 56, (im.height - 60) * s + 40, (t - 14.95) / 0.3, a)
        s2, a2 = pop_state(t, 15.25, 15.9)
        place(ov, pill("−33%", font("black", 70)), W / 2 + 270, 610, s2, a2, rot=-8)
        confetti(d, t, a1)

    # ---------- price scene 15.95 - 19.30
    if 15.95 <= t < 19.32:
        k = 1 - ease_io((t - 19.12) / 0.2)
        s1, a1 = pop_state(t, 16.0, 19.3)
        place(ov, text_img("бұрын", F_SMALL, (255, 255, 255)), W / 2, 450, s1, a1 * 0.8)
        old = text_img(fmt(15000), F_PRICE, WHITE)
        dim = 1 - 0.55 * ease_out((t - 17.05) / 0.3)
        place(ov, old, W / 2, 570, s1, a1 * dim)
        if t > 17.02:
            p = ease_out((t - 17.02) / 0.28)
            hw = (old.width - 80) / 2
            d.line([(W / 2 - hw, 580), (W / 2 - hw + 2 * hw * p, 560)], fill=RED + (int(255 * a1 * k),), width=12)
        arrow_down(d, W / 2, 680, 800, (t - 17.5) / 0.45, LIME + (int(255 * k),))
        s3, a3 = pop_state(t, 17.55, 19.3)
        place(ov, text_img("қазір", F_SMALL, LIME), W / 2 - 230, 740, s3, a3)
        if t >= 18.2:
            val = 15000 - 5000 * ease_out((t - 18.2) / 0.45)
            val = round(val / 100) * 100
            s4, a4 = pop_state(t, 18.2, 19.3, dur=0.32)
            place(ov, glow(pill(fmt(val), font("black", 132)), 26, 0.6, key=f"p{val}"), W / 2, 930, s4 * (1 + 0.04 * math.sin(max(0, t - 18.7) * 6)), a4)
        confetti(d, t, k)

    # ---------- six pieces 19.30 - 21.36
    if 19.3 <= t < 21.4:
        k = 1 - ease_io((t - 21.2) / 0.16)
        s0, a0 = pop_state(t, 19.32, 21.36)
        place(ov, text_img("алтауын бірден", F_SMALL, LIME), W / 2, 300, s0, a0)
        th = thumb()
        for i in range(6):
            r, c = divmod(i, 3)
            s, a = pop_state(t, 19.38 + i * 0.12, 21.36, dur=0.26)
            place(ov, th, W / 2 + (c - 1) * 250, 560 + r * 365, s, a * k)
        s2, a2 = pop_state(t, 20.62, 21.36, dur=0.3)
        place(ov, glow(pill("= " + fmt(60000), font("black", 104)), 24, 0.6, key="p60"), W / 2, 1180, s2, a2)
        confetti(d, t, k)

    # ---------- CTA 22.55 - end
    if t >= 22.6:
        s1, a1 = pop_state(t, 22.62)
        place(ov, text_img("тапсырыс беру үшін", F_SMALL, LIME), W / 2, 560, s1, a1)
        s, a = pop_state(t, 22.75, dur=0.32)
        im = text_img("DIRECT-ке", F_HOOK)
        place(ov, im, W / 2, 680, s, a)
        select_box(ov, d, W / 2, 680, (im.width - 60) * s + 56, (im.height - 60) * s + 40, (t - 22.8) / 0.35, a)
        s2, a2 = pop_state(t, 23.05)
        place(ov, pill("«ЖАЙНАМАЗ» деп жазыңыз", font("black", 54)), W / 2, 830, s2, a2)
        s3, a3 = pop_state(t, 23.4)
        place(ov, text_img("6 данасы ғана қалды", F_MED, WHITE), W / 2, 960, s3, a3 * 0.9)
        if t > 23.6:
            for i in range(3):
                ph = ((t - 23.6) * 1.6 - i * 0.22) % 1.0
                al = math.sin(ph * math.pi) * min(1, (t - 23.6) * 3)
                chevron(d, W / 2, 1090 + i * 62, 52, LIME + (int(255 * al),))
        confetti(d, t, min(1, (t - 22.6) * 3))


_pill = {}


def pill(txt, f, red=False):
    k = (txt, f.size, red)
    if k in _pill:
        return _pill[k]
    bb = f.getbbox(txt)
    px, py = int(f.size * 0.42), int(f.size * 0.22)
    w, h = bb[2] - bb[0] + px * 2, bb[3] - bb[1] + py * 2
    im = Image.new("RGBA", (w + 8, h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, w + 3, h + 3], int(h * 0.28), fill=(RED if red else LIME) + (255,))
    d.text((4 + px - bb[0], 4 + py - bb[1]), txt, font=f, fill=WHITE if red else (12, 12, 12))
    _pill[k] = im
    return im


# ---------------------------------------------------------------- main loop
def shot_frame(shot, frames, lt, dur):
    z0, z1 = shot["z"]; c0, c1 = shot["c"]
    e = {"out": ease_out, "io": ease_io}.get(shot.get("e"), lambda x: x)
    x = e(lt / dur)
    z = lerp(z0, z1, x); cx = lerp(c0[0], c1[0], x); cy = lerp(c0[1], c1[1], x)
    extra, blur = 1.0, 0
    tin_d, tout_d = 0.22, 0.16
    if shot.get("tin") == "zoom" and lt < tin_d:
        q = 1 - ease_out(lt / tin_d); extra += 0.18 * q; blur = int(40 * q)
    if shot.get("tout") == "zoom" and dur - lt < tout_d:
        q = ease_io(1 - (dur - lt) / tout_d); extra += 0.2 * q; blur = max(blur, int(40 * q))
    if frames is None:
        src = photo()
    else:
        sp0, sp1 = shot.get("speed", (1.0, 1.0))
        # integrate speed ramp (ease from sp0 to sp1)
        n = 40; st = sum(lerp(sp0, sp1, ease_out(i / n * lt / dur)) for i in range(n)) / n * lt
        idx = min(len(frames) - 1, int(st * FPS))
        src = frames[idx]
    f, M = warp(src, z, cx, cy, extra)
    if blur > 1:
        k = blur | 1
        f = cv2.GaussianBlur(f, (k, k), 0)
    if shot.get("bg"):
        small = cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), 6)
        f = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)
        f = (f.astype(np.float32) * 0.30 + GLOW_BG).clip(0, 255).astype(np.uint8)
    if shot.get("dark"):
        f = (f.astype(np.float32) * (1 - shot["dark"] * min(1, lt / 0.4))).astype(np.uint8)
    return f, M


_g = np.exp(-(((xx - W / 2) / 420) ** 2 + ((yy - 800) / 520) ** 2))
GLOW_BG = (_g[..., None] * np.array(LIME, np.float32) * 0.10).astype(np.float32)


def main():
    out = sys.argv[1]
    ta = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    tb = float(sys.argv[3]) if len(sys.argv) > 3 else TOTAL
    nfr = int(round(TOTAL * FPS))
    f0, f1 = int(round(ta * FPS)), min(nfr, int(round(tb * FPS)))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-ss", f"{ta}", "-t", f"{(f1 - f0) / FPS}", "-i", "build/mix.wav",
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
           "-level", "4.2", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for shot in SHOTS:
        a, b = int(round(shot["t0"] * FPS)), int(round(shot["t1"] * FPS))
        if b <= f0 or a >= f1:
            continue
        frames = decode(shot, b - a)
        dur = shot["t1"] - shot["t0"]
        tr = shot.get("track"); prev = None; pt = None
        for fi in range(a, b):
            lt = (fi - a) / FPS
            f, M = shot_frame(shot, frames, lt, dur)
            t = fi / FPS
            if tr is not None:
                # track a point on the source frames (optical flow) and map to output
                sp = frames[min(len(frames) - 1, int(lt * FPS))]
                g = cv2.cvtColor(cv2.resize(sp, (sp.shape[1] // 2, sp.shape[0] // 2)), cv2.COLOR_RGB2GRAY)
                if pt is None:
                    pt = np.float32([[[tr[0] * g.shape[1], tr[1] * g.shape[0]]]])
                else:
                    nxt, st_, _ = cv2.calcOpticalFlowPyrLK(prev, g, pt, None, winSize=(41, 41), maxLevel=3)
                    if st_[0][0] == 1:
                        pt = 0.6 * pt + 0.4 * nxt  # smooth
                prev = g
                sx, sy = pt[0, 0, 0] * 2, pt[0, 0, 1] * 2
                TRACK[t] = (M[0, 0] * sx + M[0, 2], M[1, 1] * sy + M[1, 2])
            if fi < f0 or fi >= f1:
                continue
            f = grade(f)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            graphics(ov, t)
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

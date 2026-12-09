"""«Менің туған жерім» — анасы мен қызының диалогы (9:16, Reels).

Бір статикалық 3D-мультфильм суретінен «тірі» сахна жасалады (puppet.py):
ауыз дауысқа сай қозғалады, көз жыпылықтайды, бас пен иық тербеледі.
Артындағы теледидарда сөз болып жатқан жер көрінеді.
Стиль: docs/style/MOTION_STYLE.md (Inter Display Black, blur-in, Royal Violet).

Қолдануы: python3 tuganjer.py <assets_dir> <out.mp4>
  assets_dir/base.jpg — кейіпкерлер суреті
  assets_dir/img/     — табиғат/қала суреттері (+ scenes.py иллюстрациялары)
  assets_dir/vo/      — диалог дауыстары (NN_g.wav / NN_m.wav, 48 kHz) + lines.json
"""
import json
import math
import os
import subprocess
import sys

import cv2
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from puppet import Character, _align, blink_track, envelope, noise1d, smooth, viseme_track  # noqa: E402

A, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1080, 1920, 30
XS = 0.22  # кадр ауысуы (crossfade), сек
SR = 48000

FONT_DIR = "/usr/share/fonts/opentype/inter/"
F_BLACK = FONT_DIR + "InterDisplay-Black.otf"
F_BOLD = FONT_DIR + "InterDisplay-Bold.otf"
F_SEMI = FONT_DIR + "InterDisplay-SemiBold.otf"
F_MED = FONT_DIR + "InterDisplay-Medium.otf"

# Royal Violet палитрасы
ACC = (124, 58, 237)
ACC_L = (167, 139, 250)
ACC_D = (76, 29, 149)
GLOW = (139, 92, 246)
BG_D = (11, 10, 18)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease_back(t, s=1.4):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


# ====================================================================== ассеттер
def prep_mask(img):
    """Теледидар экранындағы (жалау) пикселдер → 0, адамдар → 1."""
    a = img.astype(np.float32)
    h, w, _ = a.shape
    X0, Y0, X1, Y1 = SCREEN
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    blue = (b > r + 60) & (g > r + 25)
    yel = (r > 185) & (g > 145) & (b < 110) & (r - b > 110)
    rect = np.zeros((h, w), np.uint8)
    rect[Y0:Y1, X0:X1] = 1
    flag = (blue | yel).astype(np.uint8) & rect
    flag = cv2.morphologyEx(flag, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    nf, lf, sf, _ = cv2.connectedComponentsWithStats(flag, 4)
    flag = (lf == 1 + np.argmax(sf[1:, 4])).astype(np.uint8)
    people = (rect & (1 - flag)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(people, 8)
    keep = np.zeros_like(people)
    for i in range(1, n):
        if st[i, 4] > 4000:
            keep[lab == i] = 1
    people = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # беттер — әрқашан алдыңғы план (терідегі сары жылтыр жалауға ұқсамасын)
    face = np.zeros((h, w), np.uint8)
    cv2.ellipse(face, (362, 1300), (125, 150), 0, 0, 360, 1, -1)
    cv2.ellipse(face, (1095, 1265), (118, 190), 0, 0, 360, 1, -1)
    people = people | (face & rect)
    # адам ішіндегі «тесіктер» (терідегі сары жылтырды жалау деп қалған) — толтыру
    nh, lh, sh, _ = cv2.connectedComponentsWithStats((rect & (1 - people)).astype(np.uint8), 4)
    biggest = 1 + np.argmax(sh[1:, 4])
    for i in range(1, nh):
        if i != biggest:
            comp = lh == i
            if blue[comp].mean() < 0.3:
                people[comp] = 1
    # шекарадағы жартылай мөлдір пикселдер (шаш, үкі): көк фоннан ажырату
    dil = cv2.dilate(people, np.ones((25, 25), np.uint8))
    ero = cv2.erode(people, np.ones((11, 11), np.uint8))
    screen_bg = (rect == 1) & (people == 0)
    near = cv2.dilate(screen_bg.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    band = (dil > 0) & (ero == 0) & (rect == 1) & near & (face == 0)
    bg = np.array([20, 175, 215], np.float32)
    a_dist = np.clip((np.linalg.norm(a - bg, axis=2) - 50) / 120, 0, 1)
    a_blue = np.clip(1 - (b - r + 5) / 110, 0, 1)
    alpha = people.astype(np.float32)
    alpha[band] = np.minimum(a_dist, a_blue)[band]
    wing = np.zeros((h, w), bool)
    wing[900:1130, 880:1008] = True
    alpha[wing & (r > 140) & (g > 110) & (b < 105) & (r - b > 80)] = 0
    # шеттегі түс — ішкі (таза) пикселдерден тарату (normalized convolution)
    m = ero.astype(np.float32)
    num = cv2.GaussianBlur(a * m[..., None], (0, 0), 7)
    den = cv2.GaussianBlur(m, (0, 0), 7)[..., None]
    ext = num / np.maximum(den, 1e-4)
    kk = np.clip(den * 3, 0, 1)
    out = a.copy()
    mix = ext * kk + a * (1 - kk)
    out[band] = mix[band]
    # анасының шашындағы жалаудың сары қалдықтарын шашпен толтыру (inpaint)
    yel2 = (r > 150) & (g > 120) & (b < 130) & (r - b > 70) & (g - b > 50)
    fix = np.zeros((h, w), np.uint8)
    fix[900:1130, 880:1020] = 1
    fix = (fix.astype(bool) & yel2 & (people == 1)).astype(np.uint8)
    fix = cv2.dilate(fix, np.ones((5, 5), np.uint8))
    out = cv2.inpaint(np.clip(out, 0, 255).astype(np.uint8), fix, 6, cv2.INPAINT_TELEA).astype(np.float32)
    alpha[fix > 0] = np.maximum(alpha[fix > 0], 0.9)
    alpha = cv2.GaussianBlur(alpha, (3, 3), 0)
    alpha[Y1 - 4:Y1] = alpha[Y1 - 5]
    alpha[:, X0:X0 + 3] = alpha[:, X0 + 3:X0 + 4]
    alpha[:, X1 - 4:X1] = alpha[:, X1 - 5:X1 - 4]
    alpha[rect == 0] = 1
    return np.clip(out, 0, 255).astype(np.uint8), alpha.astype(np.float32)


SCREEN = (61, 577, 1378, 1359)
BASE0 = np.asarray(Image.open(os.path.join(A, "base.jpg")).convert("RGB"))
BH, BW = BASE0.shape[:2]
BASE, ALPHA = prep_mask(BASE0)

GIRL = Character(mouth=(364, 1372), mouth_hw=46, jaw_h=70, eyes=[(289, 1288, 34, 17), (426, 1284, 27, 17)],
                 head_c=(368, 1160), head_r=(175, 305), pivot=(362, 1500), body_x=(20, 560),
                 shoulder_y=1520, seat_y=1980, gap_max=16, smile=7)
MOM = Character(mouth=(1088, 1352), mouth_hw=58, jaw_h=85, eyes=[(1009, 1201, 35, 21), (1182, 1201, 42, 21)],
                head_c=(1120, 1170), head_r=(205, 290), pivot=(1100, 1530), body_x=(650, 1438),
                shoulder_y=1580, seat_y=2400, gap_max=18, smile=3)


def load_img(name):
    return np.asarray(Image.open(os.path.join(A, "img", name)).convert("RGB"))


IMG = {k: load_img(v) for k, v in {
    "altai": "Rakhmanovskie_Klyuchi.jpg", "kolsai": "Kolsai_lakes.jpg", "kolsai2": "Kolsay_lake.jpg",
    "kolsai3": "Kolsai.jpg", "burabay": "Okzhetpes.jpg", "steppe": "steppe.jpg", "astana": "astana.jpg",
    "almaty": "Medeo.jpg", "turkistan": "Mausoleum_of_Khoja_Ahmed_Yasawi.jpg"}.items()}


def cover(img, w, h, z=1.0, fx=0.5, fy=0.5):
    """img-ті (w,h) кадрын толтыратындай масштабтап, z-ке жақындатып қиып алу."""
    ih, iw = img.shape[:2]
    s = max(w / iw, h / ih) * z
    cw, ch = w / s, h / s
    x0 = (iw - cw) * fx
    y0 = (ih - ch) * fy
    M = np.array([[s, 0, -x0 * s], [0, s, -y0 * s]], np.float32)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)


# ====================================================================== дауыс + уақыт
LINES = json.load(open(os.path.join(A, "vo", "lines.json")))
VO = []
CAP = ["Қазақстанда осындай әдемі жерлер көп пе?", "Әрине, қызым!",
       "Биік тауларымыз, мөлдір көлдеріміз, жасыл ормандарымыз бен шексіз даламыз бар.",
       "Онымен бірге әдемі қалаларымыз да бар.", "Астана — әсем елордамыз,", "Алматы — сұлу шаһарымыз,",
       "Түркістан — тарихымыздың алтын бесігі.", "Әр қаланың өз ерекшелігі бар.",
       "Анашым, мен өз туған жерімді жақсы көремін!", "Туған жеріңді сүю — Отанды сүюден басталады, құлыным."]

for L in LINES:
    x, sr = sf.read(os.path.join(A, "vo", f"{L['i']:02d}_{L['who']}.wav"), dtype="float32")
    assert sr == SR
    VO.append(x)

# сөйлем басталатын уақыттар — дауыс ұзақтығынан есептеледі
STARTS, t = [], 10.0
for k, (L, x) in enumerate(zip(LINES, VO)):
    STARTS.append(round(t, 2))
    nxt = LINES[k + 1]["who"] if k + 1 < len(LINES) else None
    t += len(x) / SR + (0.32 if nxt == L["who"] else 0.5)
ENDS = [s0 + len(x) / SR for s0, x in zip(STARTS, VO)]
END = ENDS[-1] + 0.7          # соңғы карточка басталады
TOTAL = round(END + 4.2, 2)
NF = int(TOTAL * FPS)


def word_t(i, j):
    """i-сөйлемнің j-сөзінің басталу уақыты (видеодағы)."""
    al = _align(LINES[i]["text"], LINES[i].get("words", []), len(VO[i]) / SR)
    return STARTS[i] + al[j][1]


T_KOL = word_t(2, 2) - 0.12    # «мөлдір»
T_ORM = word_t(2, 4) - 0.1     # «жасыл»
T_DALA = word_t(2, 7) - 0.12   # «шексіз»
T_LOVE = word_t(8, 5)          # «жақсы»
print("STARTS", STARTS, "TOTAL", TOTAL, flush=True)

ENV = {"g": np.zeros(NF), "m": np.zeros(NF)}
OPEN = {"g": np.zeros(NF), "m": np.zeros(NF)}
ROUND = {"g": np.zeros(NF), "m": np.zeros(NF)}
SPEAK = {"g": np.zeros(NF), "m": np.zeros(NF)}
for L, x, t0 in zip(LINES, VO, STARTS):
    e = envelope(x, SR, FPS, NF, t0)
    ENV[L["who"]] = np.maximum(ENV[L["who"]], e)
    o, r = viseme_track(L["text"], L.get("words", []), x, SR, FPS, NF, t0)
    OPEN[L["who"]] = np.maximum(OPEN[L["who"]], o)
    ROUND[L["who"]] = np.maximum(ROUND[L["who"]], r)
    f0, f1 = int(t0 * FPS), int((t0 + len(x) / SR) * FPS)
    SPEAK[L["who"]][f0:f1 + 6] = 1
for k in SPEAK:  # «сөйлеп тұр» күйі — жұмсақ ауысу
    SPEAK[k] = np.convolve(SPEAK[k], np.ones(12) / 12, mode="same")

BLINK = {"g": blink_track(NF, FPS, 11, 2.8), "m": blink_track(NF, FPS, 23, 3.6)}
NOISE = {k: (noise1d(NF, FPS, s), noise1d(NF, FPS, s + 1), noise1d(NF, FPS, s + 2, (0.9, 1.7, 2.3)))
         for k, s in (("g", 3), ("m", 7))}


# ====================================================================== тірі сахна
def tv_schedule():
    return [(0, "kolsai"), (STARTS[2] + 0.35, "altai"), (T_KOL, "kolsai2"), (T_ORM, "burabay"),
            (T_DALA, "steppe"), (STARTS[3] + 0.6, "astana"), (STARTS[5], "almaty"), (STARTS[6], "turkistan"),
            (STARTS[7] + 1.2, "kolsai3"), (STARTS[8], "kolsai"), (STARTS[9] + 1.2, "altai")]


TVS = tv_schedule()
SW, SH = SCREEN[2] - SCREEN[0], SCREEN[3] - SCREEN[1]
TV_CACHE = {}


def tv_frame(name, t, t0):
    z = 1.10 - 0.08 * ease_io((t - t0) / 6.0)
    key = (name, round(z, 3))
    if key not in TV_CACHE:
        if len(TV_CACHE) > 40:
            TV_CACHE.clear()
        TV_CACHE[key] = cover(IMG[name], SW, SH, z).astype(np.float32)
    return TV_CACHE[key]


_GLARE = None


def glare():
    global _GLARE
    if _GLARE is None:
        yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
        d = (xx / SW * 0.8 - yy / SH * 0.6)
        g = np.clip(1 - np.abs(d - 0.15) * 4, 0, 1) ** 2 * 18 + 6
        _GLARE = g[..., None]
    return _GLARE


def tv_content(t):
    cur = 0
    for i, (ts, _) in enumerate(TVS):
        if t >= ts:
            cur = i
    name, t0 = TVS[cur][1], TVS[cur][0]
    img = tv_frame(name, t, t0)
    k = (t - t0) / 0.45
    if cur > 0 and k < 1:
        prev = tv_frame(TVS[cur - 1][1], t, TVS[cur - 1][0])
        k = ease_io(k)
        img = prev * (1 - k) + img * k
    # экран — сәл ашық, жылтыры бар
    return np.clip(img * 0.96 + glare(), 0, 255)


def pose(who, fi, t):
    n1, n2, n3 = (v[fi] for v in NOISE[who])
    sp = SPEAK[who][fi]
    other = SPEAK["m" if who == "g" else "g"][fi]
    env = ENV[who][fi]
    sign = 1 if who == "g" else -1                         # бір-біріне қарай
    theta = 0.012 * n1 + sign * 0.018 * other + 0.010 * sp * n3 + sign * 0.006
    tx = 4 * n2 + sign * 5 * other
    ty = -3.5 * env * sp + 2 * n3 * sp                     # сөйлегенде басын изейді
    lift = 3.2 * math.sin(2 * math.pi * t / (3.3 if who == "g" else 4.1) + (0 if who == "g" else 1.3))
    gaze = sign * 5.5 * other + 1.5 * n2
    return theta, tx, ty, lift, gaze


def room_full(fi, t):
    img = BASE.copy()
    al = ALPHA.copy()
    for who, C in (("g", GIRL), ("m", MOM)):
        theta, tx, ty, lift, gaze = pose(who, fi, t)
        C.mouth_open(img, OPEN[who][fi], ROUND[who][fi])
        C.eye_lids(img, BLINK[who][fi], gaze=gaze)
        C.apply_body(img, al, theta, tx, ty, lift)
    X0, Y0, X1, Y1 = SCREEN
    tv = tv_content(t)
    a = al[Y0:Y1, X0:X1, None]
    img[Y0:Y1, X0:X1] = np.clip(img[Y0:Y1, X0:X1].astype(np.float32) * a + tv * (1 - a), 0, 255).astype(np.uint8)
    return img


def camera_crop(img, cx, cy, zoom):
    cw = BW / zoom
    ch = cw * H / W
    if ch > BH:
        ch = BH
        cw = ch * W / H
    cx = min(max(cx, cw / 2), BW - cw / 2)
    cy = min(max(cy, ch / 2), BH - ch / 2)
    s = W / cw
    M = np.array([[s, 0, -(cx - cw / 2) * s], [0, s, -(cy - ch / 2) * s]], np.float32)
    out = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    if s > 1.25:  # жақын планда сәл айқындық
        bl = cv2.GaussianBlur(out, (0, 0), 1.6)
        out = cv2.addWeighted(out, 1.35, bl, -0.35, 0)
    return out


# ====================================================================== монтаж
# ("room", t0, t1, (cx,cy,zoom) басы, (cx,cy,zoom) соңы)  |  ("still", t0, t1, img, z0, z1, (fx0,fy0), (fx1,fy1))
WIDE = (719, 1300, 1.0)
TWO = (730, 1330, 1.32)
G_MED = (390, 1320, 1.85)
G_CU = (372, 1300, 2.35)
M_MED = (1060, 1370, 1.75)
M_CU = (1095, 1290, 2.25)

S, E = STARTS, ENDS
SEG = [
    ("still", 0.0, 3.3, "altai", 1.18, 1.05, (0.35, 0.5), (0.6, 0.5)),
    ("still", 3.3, 5.1, "kolsai", 1.0, 1.10, (0.5, 0.35), (0.5, 0.55)),
    ("still", 5.1, 6.9, "burabay", 1.12, 1.02, (0.7, 0.5), (0.4, 0.5)),
    ("still", 6.9, 8.7, "steppe", 1.0, 1.08, (0.45, 0.6), (0.55, 0.62)),
    ("room", 8.7, S[0], (719, 1250, 1.0), (719, 1300, 1.12)),
    ("room", S[0], E[0] + 0.2, G_MED, (385, 1310, 2.0)),
    ("room", E[0] + 0.2, T_KOL - 0.05, M_MED, (1075, 1340, 1.9)),
    ("still", T_KOL - 0.05, T_ORM - 0.05, "kolsai2", 1.15, 1.03, (0.5, 0.6), (0.5, 0.45)),
    ("room", T_ORM - 0.05, T_DALA - 0.05, (719, 1300, 1.08), TWO),
    ("still", T_DALA - 0.05, E[2] + 0.2, "steppe", 1.12, 1.0, (0.5, 0.7), (0.5, 0.55)),
    ("room", E[2] + 0.2, S[4] - 0.1, M_CU, (1092, 1300, 2.45)),
    ("still", S[4] - 0.1, S[5] - 0.1, "astana", 1.0, 1.12, (0.5, 0.45), (0.5, 0.3)),
    ("still", S[5] - 0.1, S[6] - 0.1, "almaty", 1.12, 1.0, (0.3, 0.5), (0.6, 0.5)),
    ("still", S[6] - 0.1, E[6] + 0.2, "turkistan", 1.0, 1.1, (0.45, 0.5), (0.6, 0.45)),
    ("room", E[6] + 0.2, S[8] - 0.15, TWO, (735, 1330, 1.45)),
    ("room", S[8] - 0.15, S[9] - 0.15, G_CU, (370, 1300, 2.55)),
    ("room", S[9] - 0.15, END, (1000, 1330, 1.55), (719, 1290, 1.0)),
    ("end", END, TOTAL),
]


def seg_frame(sg, fi, t):
    kind, t0, t1 = sg[0], sg[1], sg[2]
    p = ease_io((t - t0) / (t1 - t0))
    if kind == "room":
        a, b = sg[3], sg[4]
        cx, cy, z = (a[i] + (b[i] - a[i]) * p for i in range(3))
        return camera_crop(room_full(fi, t), cx, cy, z)
    if kind == "still":
        _, _, _, name, z0, z1, f0, f1 = sg
        return cover(IMG[name], W, H, z0 + (z1 - z0) * p, f0[0] + (f1[0] - f0[0]) * p, f0[1] + (f1[1] - f0[1]) * p)
    return end_bg(t - t0)


_END = None


def end_bg(te):
    global _END
    if _END is None:
        bg = cover(IMG["kolsai"], W, H, 1.06).astype(np.float32)
        bg = cv2.GaussianBlur(bg, (0, 0), 16)
        ys = np.linspace(0, 1, H)[:, None, None]
        tint = np.array(ACC_D, np.float32) * (1 - ys) + np.array(BG_D, np.float32) * ys
        _END = np.clip(bg * 0.35 + tint * 0.65, 0, 255)
    return _END.astype(np.uint8)


# ====================================================================== графика
def font(p, s):
    return ImageFont.truetype(p, s)


def grad_text(txt, f, top=ACC_L, bot=ACC, tracking=0.0, glow=True, stroke=None):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    ws = [d0.textlength(c, font=f) for c in txt]
    tw = int(sum(ws) + tracking * (len(txt) - 1)) + 4
    asc, desc = f.getmetrics()
    pad = 50
    m = Image.new("L", (tw + pad * 2, asc + desc + pad * 2), 0)
    d = ImageDraw.Draw(m)
    x = pad
    for c, w in zip(txt, ws):
        d.text((x, pad), c, font=f, fill=255)
        x += w + tracking
    hh = m.height
    g = np.linspace(0, 1, hh)[:, None, None]
    col = np.array(top, np.float32) * (1 - g) + np.array(bot, np.float32) * g
    rgb = np.repeat(col, m.width, axis=1).astype(np.uint8)
    lay = Image.fromarray(rgb).convert("RGBA")
    lay.putalpha(m)
    if glow:
        gl = Image.new("RGBA", lay.size, GLOW + (0,))
        gl.putalpha(m.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.55)))
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.35)))
        out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        out.alpha_composite(sh)
        out.alpha_composite(gl)
        out.alpha_composite(lay)
        lay = out
    return lay


def white_text(txt, f, fill=(255, 255, 255), shadow=0.6):
    d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
    tw = int(d0.textlength(txt, font=f)) + 4
    asc, desc = f.getmetrics()
    pad = 30
    lay = Image.new("RGBA", (tw + pad * 2, asc + desc + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((pad, pad), txt, font=f, fill=fill + (255,))
    if shadow:
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        sh.putalpha(lay.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * shadow)))
        sh.alpha_composite(lay)
        lay = sh
    return lay


def place(cv, lay, cx, cy, op=1.0, scale=1.0, blur=0.0):
    if op <= 0.01:
        return
    if abs(scale - 1) > 0.002:
        lay = lay.resize((max(1, int(lay.width * scale)), max(1, int(lay.height * scale))), Image.BICUBIC)
    if blur > 0.4:
        lay = lay.filter(ImageFilter.GaussianBlur(blur))
    if op < 1:
        lay = lay.copy()
        lay.putalpha(lay.split()[3].point(lambda v: int(v * op)))
    cv.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


_SPARK = None


def sparkle(cv, x, y, t, t0, size=1.0, dur=1.1, col=(255, 255, 255)):
    global _SPARK
    p = (t - t0) / dur
    if not 0 < p < 1:
        return
    if _SPARK is None:
        S = 160
        im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c, L, w = S / 2, S * 0.42, S * 0.07
        d.polygon([(c, c - L), (c + w, c - w), (c + L, c), (c + w, c + w), (c, c + L), (c - w, c + w), (c - L, c),
                   (c - w, c - w)], fill=(255, 255, 255, 255))
        gl = im.filter(ImageFilter.GaussianBlur(10))
        _SPARK = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        _SPARK.alpha_composite(gl)
        _SPARK.alpha_composite(gl)
        _SPARK.alpha_composite(im)
    k = math.sin(p * math.pi) ** 1.5
    place(cv, _SPARK.rotate(p * 90, resample=Image.BICUBIC), x, y, k, max(0.05, k * size))


class Keyword:
    """Үлкен сөз: әріп-әріппен blur-in, violet градиент + glow, астынан сызық."""

    def __init__(self, txt, t0, t1, y, size=170, sparkle_on=True, maxw=0.88):
        while True:
            f = font(F_BLACK, size)
            tr = -size * 0.03
            d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
            ws = [d0.textlength(c, font=f) for c in txt]
            tot = sum(ws) + tr * (len(txt) - 1)
            if tot <= W * maxw or size < 50:
                break
            size = int(size * 0.95)
        self.chars = []
        x = W / 2 - tot / 2
        for c, w in zip(txt, ws):
            if c != " ":
                self.chars.append((grad_text(c, f), x + w / 2))
            x += w + tr
        self.tot, self.size, self.t0, self.t1, self.y, self.sp = tot, size, t0, t1, y, sparkle_on

    def draw(self, cv, t):
        if not self.t0 <= t <= self.t1:
            return
        o = ease((self.t1 - t) / 0.3)
        for k, (lay, cx) in enumerate(self.chars):
            i = ease((t - self.t0 - k * 0.035) / 0.42)
            a = min(i, o)
            if a > 0.01:
                place(cv, lay, cx, self.y + (1 - i) * 50, a, 1.05 - 0.05 * i, (1 - a) * 14)
        g = ease((t - self.t0 - 0.3) / 0.45) * o
        if g > 0.01:
            half = self.tot * 0.18 * g
            yl = self.y + self.size * 0.62
            ImageDraw.Draw(cv, "RGBA").rounded_rectangle((W / 2 - half, yl, W / 2 + half, yl + 7), radius=3,
                                                         fill=ACC_L + (int(240 * o),))
        if self.sp:
            sparkle(cv, W / 2 - self.tot / 2 - 10, self.y - self.size * 0.55, t, self.t0 + 0.35, 0.75)
            sparkle(cv, W / 2 + self.tot / 2 + 5, self.y + self.size * 0.3, t, self.t0 + 0.6, 0.5)


class Label:
    """Жер атауы: glass-таблетка, сол жағында violet нүкте/белгі, blur + back-out."""

    def __init__(self, txt, t0, t1, y, size=46, sub=None):
        f = font(F_BOLD, size)
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        tw = d0.textlength(txt, font=f)
        ph = int(size * 2.0)
        pw = int(tw + size * 2.6)
        lay = Image.new("RGBA", (pw + 60, ph + 60), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        d.rounded_rectangle((30, 30, 30 + pw, 30 + ph), radius=ph // 2, fill=(15, 10, 30, 150),
                            outline=(255, 255, 255, 90), width=2)
        cx, cy = 30 + size * 0.95, 30 + ph / 2
        r = size * 0.36
        d.ellipse((cx - r * 1.7, cy - r * 1.7, cx + r * 1.7, cy + r * 1.7), fill=ACC + (110,))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ACC_L + (255,))
        asc, desc = f.getmetrics()
        d.text((30 + size * 1.8, 30 + (ph - asc - desc) / 2 + 2), txt, font=f, fill=(255, 255, 255, 255))
        self.lay, self.t0, self.t1, self.y = lay, t0, t1, y
        self.sub = white_text(sub, font(F_MED, 36), (230, 225, 255), 0.7) if sub else None

    def draw(self, cv, t):
        if not self.t0 <= t <= self.t1:
            return
        i = ease_back((t - self.t0) / 0.4)
        o = ease((self.t1 - t) / 0.25)
        k = min(ease((t - self.t0) / 0.25), o)
        place(cv, self.lay, W / 2, self.y + (1 - i) * 30, k, 0.86 + 0.14 * i, (1 - k) * 10)
        if self.sub is not None:
            k2 = min(ease((t - self.t0 - 0.25) / 0.3), o)
            place(cv, self.sub, W / 2, self.y + 92 + (1 - k2) * 16, k2, 1.0, (1 - k2) * 8)


class Caption:
    """Сөзбе-сөз субтитр + сөйлеушінің белгісі (Қызы / Анасы)."""

    def __init__(self, who, txt, t0, dur, y=1600, size=54):
        self.f = font(F_BOLD, size)
        words = txt.split()
        weights = [len(w) + 2 for w in words]
        tot = sum(weights)
        acc, self.wt = 0, []
        for wgt in weights:
            self.wt.append(t0 + dur * 0.92 * acc / tot)
            acc += wgt
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        space = d0.textlength(" ", font=self.f)
        lines, cur, cw = [], [], 0
        for w in words:
            ww = d0.textlength(w, font=self.f)
            if cur and cw + space + ww > W * 0.82:
                lines.append(cur)
                cur, cw = [], 0
            cur.append((w, ww))
            cw += (space if len(cur) > 1 else 0) + ww
        lines.append(cur)
        lh = size * 1.25
        self.items = []
        y0 = y - (len(lines) - 1) * lh / 2
        for li, line in enumerate(lines):
            tw = sum(ww for _, ww in line) + space * (len(line) - 1)
            x = W / 2 - tw / 2
            for w, ww in line:
                self.items.append((white_text(w, self.f), x + ww / 2, y0 + li * lh))
                x += ww + space
        self.tag = Label("Қызы" if who == "g" else "Анасы", t0 - 0.1, t0 + dur + 0.35,
                         y0 - lh / 2 - 62, size=30)
        self.t0, self.t1 = t0 - 0.1, t0 + dur + 0.35
        self.y0, self.lines, self.lh = y0, len(lines), lh

    def draw(self, cv, t):
        if not self.t0 <= t <= self.t1:
            return
        o = ease((self.t1 - t) / 0.25)
        # артындағы жұмсақ қараю — оқуға жеңіл
        k0 = min(ease((t - self.t0) / 0.3), o)
        self.tag.draw(cv, t)
        for (lay, cx, cy), ts in zip(self.items, self.wt):
            i = ease((t - ts) / 0.22)
            a = min(i, o)
            if a > 0.01:
                place(cv, lay, cx, cy + (1 - i) * 14, a, 1.0, (1 - a) * 9)
        _ = k0


class Shade:
    """Төменгі жақты қараңғылау (субтитр оқылуы үшін)."""

    def __init__(self):
        g = np.clip((np.linspace(0, 1, H) - 0.62) / 0.38, 0, 1) ** 1.3 * 175
        a = np.repeat(g[:, None], W, axis=1).astype(np.uint8)
        self.lay = Image.new("RGBA", (W, H), (8, 4, 18, 0))
        self.lay.putalpha(Image.fromarray(a))

    def draw(self, cv, t):
        if 9.6 < t < END + 0.2:
            cv.alpha_composite(self.lay)


class Hearts:
    """«жақсы көремін» — жүрекшелер қалқып шығады."""

    def __init__(self, t0, t1, x, y):
        rng = np.random.default_rng(4)
        self.items = [(t0 + i * 0.28, x + rng.uniform(-170, 170), y + rng.uniform(-40, 40), rng.uniform(0.6, 1.1))
                      for i in range(int((t1 - t0) / 0.28))]
        S = 120
        m = Image.new("L", (S, S), 0)
        d = ImageDraw.Draw(m)
        d.ellipse((10, 18, 62, 70), fill=255)
        d.ellipse((58, 18, 110, 70), fill=255)
        d.polygon([(14, 54), (106, 54), (60, 108)], fill=255)
        lay = Image.new("RGBA", (S, S), ACC_L + (0,))
        lay.putalpha(m)
        gl = Image.new("RGBA", (S, S), GLOW + (0,))
        gl.putalpha(m.filter(ImageFilter.GaussianBlur(9)))
        self.heart = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        self.heart.alpha_composite(gl)
        self.heart.alpha_composite(lay)

    def draw(self, cv, t):
        for t0, x, y, s in self.items:
            p = (t - t0) / 1.6
            if 0 < p < 1:
                a = math.sin(p * math.pi)
                place(cv, self.heart, x + math.sin(p * 6) * 18, y - p * 260, a * 0.9, s * (0.6 + 0.4 * ease(p * 3)))


class EndCard:
    def __init__(self, t0):
        self.t0 = t0
        self.k1 = Keyword("МЕНІҢ", t0 + 0.15, TOTAL, 700, size=120, sparkle_on=False)
        self.k2 = Keyword("ТУҒАН ЖЕРІМ", t0 + 0.4, TOTAL, 860, size=170)
        f = font(F_SEMI, 44)
        self.q = [white_text("«Туған жеріңді сүю —", f, (240, 236, 255)),
                  white_text("Отанды сүюден басталады»", f, (240, 236, 255))]
        self.like = Label("Бөлісіңіз · Сақтап қойыңыз", t0 + 1.6, TOTAL, 1500, size=40)

    def draw(self, cv, t):
        if t < self.t0:
            return
        self.k1.draw(cv, t)
        self.k2.draw(cv, t)
        for i, lay in enumerate(self.q):
            k = ease((t - self.t0 - 1.0 - i * 0.18) / 0.45)
            place(cv, lay, W / 2, 1110 + i * 64 + (1 - k) * 18, k, 1.0, (1 - k) * 10)
        self.like.draw(cv, t)


class Fade:
    def __init__(self, t0, t1, dur=0.6):
        self.t0, self.t1, self.d = t0, t1, dur

    def draw(self, cv, t):
        a = max(1 - ease((t - self.t0) / self.d), ease((t - (self.t1 - self.d)) / self.d))
        if a > 0.01:
            cv.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * a))))


def build_overlays():
    ov = [Shade()]
    # кіріспе: тақырып + жер атаулары
    ov += [Label("Алтай таулары", 0.5, 3.2, 1500),
           Label("Көлсай көлдері", 3.45, 5.0, 1500),
           Label("Бурабай", 5.25, 6.8, 1500),
           Label("Кең дала", 7.05, 8.6, 1500)]
    # диалог ішіндегі кесінділер
    ov += [Label("Мөлдір көлдер", T_KOL + 0.15, T_ORM - 0.1, 420),
           Label("Шексіз дала", T_DALA + 0.2, E[2] + 0.15, 420),
           Keyword("АСТАНА", S[4] + 0.05, S[5] - 0.15, 520, size=190),
           Label("әсем елордамыз", S[4] + 0.6, S[5] - 0.15, 700, size=40),
           Keyword("АЛМАТЫ", S[5] + 0.02, S[6] - 0.15, 520, size=190),
           Label("сұлу шаһарымыз", S[5] + 0.45, S[6] - 0.15, 700, size=40),
           Keyword("ТҮРКІСТАН", S[6] + 0.02, E[6] + 0.15, 520, size=190),
           Label("тарихымыздың алтын бесігі", S[6] + 0.6, E[6] + 0.15, 700, size=40),
           Hearts(T_LOVE - 0.1, E[8] + 0.6, 380, 780)]
    for L, x, t0, txt in zip(LINES, VO, STARTS, CAP):
        ov.append(Caption(L["who"], txt, t0, len(x) / SR))
    ov += [EndCard(END), Fade(0, TOTAL, 0.5)]
    return ov


# ====================================================================== түс
_VIG = None


def finish(fr, fi):
    global _VIG
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
        _VIG = (1 - 0.28 * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None].astype(np.float32)
    f = fr.astype(np.float32) / 255
    f = f / (1 + 0.18 * f)                       # жарықты жұмсарту
    f = (f - 0.5) * 1.06 + 0.5 + 0.015
    f[..., 0] *= 1.02
    f *= _VIG
    rng = np.random.default_rng(fi)
    f += rng.normal(0, 0.012, (H // 2, W // 2, 1)).repeat(2, 0).repeat(2, 1)
    return np.clip(f * 255 * 1.12, 0, 255).astype(np.uint8)


# ====================================================================== музыка
def music(total):
    """Жұмсақ домбыра-тәрізді шертпе (Karplus-Strong) + pad, Am–F–C–G, 76 BPM."""
    rng = np.random.default_rng(1)
    n = int(total * SR)
    out = np.zeros((n, 2))
    bpm = 76
    beat = 60 / bpm
    prog = [(57, [57, 60, 64]), (53, [53, 57, 60]), (48, [48, 52, 55]), (55, [55, 59, 62])]

    def hz(m):
        return 440 * 2 ** ((m - 69) / 12)

    def pluck(f, dur, amp):
        N = int(SR / f)
        buf = rng.uniform(-1, 1, N)
        L = int(dur * SR)
        y = np.zeros(L)
        for i in range(L):
            y[i] = buf[i % N]
            buf[i % N] = 0.5 * (buf[i % N] + buf[(i + 1) % N]) * 0.996
        return y * amp

    # тембрді кэштеу
    cache = {}
    t = 0.0
    bar = 0
    pent = [0, 3, 5, 7, 10, 12, 15]
    while t < total:
        root, ch = prog[bar % 4]
        # pad
        L = int(4 * beat * SR)
        tt = np.arange(L) / SR
        pad = np.zeros(L)
        for m in ch:
            for det in (-0.08, 0.08):
                pad += np.sin(2 * np.pi * hz(m + 12 + det) * tt) * 0.5 + 0.25 * np.sin(2 * np.pi * hz(m + 24 + det) * tt)
        env = np.minimum(1, tt / 0.8) * np.minimum(1, (4 * beat - tt) / 0.8)
        pad = pad * env * 0.018
        s0 = int(t * SR)
        e = min(n, s0 + L)
        out[s0:e, 0] += pad[:e - s0]
        out[s0:e, 1] += pad[:e - s0]
        # бас
        bl = np.sin(2 * np.pi * hz(root - 12) * tt) * np.exp(-tt * 1.1) * 0.12
        out[s0:e, 0] += bl[:e - s0]
        out[s0:e, 1] += bl[:e - s0]
        # шертпе — 8-ліктер, пентатоника
        for k in range(8):
            if t > 1.0 and rng.random() < 0.85:
                note = 57 + pent[(k * 2 + bar) % len(pent)] if k % 2 == 0 else ch[k % 3] + 12
                if (note, k % 2) not in cache:
                    cache[(note, k % 2)] = pluck(hz(note), 1.4, 0.16 if k % 2 == 0 else 0.11)
                y = cache[(note, k % 2)]
                p0 = int((t + k * beat / 2) * SR)
                e2 = min(n, p0 + len(y))
                if p0 < n:
                    pan = 0.35 if k % 2 else 0.65
                    out[p0:e2, 0] += y[:e2 - p0] * (1 - pan) * 2
                    out[p0:e2, 1] += y[:e2 - p0] * pan * 2
        t += 4 * beat
        bar += 1
    # жұмсақ ревёрб (кешіктірілген көшірмелер)
    for d, g in ((0.113, 0.3), (0.229, 0.22), (0.371, 0.15), (0.53, 0.1)):
        k = int(d * SR)
        out[k:, 0] += out[:-k, 1] * g
        out[k:, 1] += out[:-k, 0] * g
    fade = np.minimum(1, np.arange(n) / SR / 1.5) * np.minimum(1, (n - np.arange(n)) / SR / 2.5)
    out *= fade[:, None]
    return (out / np.abs(out).max() * 0.8).astype(np.float32)


# ====================================================================== рендер
def main():
    ov = build_overlays()
    tmp_v = OUT + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                          "-pix_fmt", "yuv420p", tmp_v], stdin=subprocess.PIPE)
    only = os.environ.get("ONLY")  # тест: "t1,t2,..." — тек сол кадрлар PNG болып сақталады
    frames = range(NF) if not only else [int(float(x) * FPS) for x in only.split(",")]
    for fi in frames:
        t = fi / FPS
        act = [(sg, 1.0) for sg in SEG if sg[1] - XS / 2 <= t < sg[2] + XS / 2]
        if len(act) == 2:
            k = ease_io((t - (act[1][0][1] - XS / 2)) / XS)
            fr = seg_frame(act[0][0], fi, t).astype(np.float32) * (1 - k) + seg_frame(act[1][0], fi, t) * k
            fr = fr.astype(np.uint8)
        else:
            fr = seg_frame(act[0][0], fi, t)
        fr = finish(fr, fi)
        cv = Image.fromarray(fr).convert("RGBA")
        for o in ov:
            o.draw(cv, t)
        rgb = np.asarray(cv.convert("RGB"))
        if only:
            Image.fromarray(rgb).save(f"{OUT}.{t:05.2f}.png")
        else:
            p.stdin.write(rgb.tobytes())
        if fi % 150 == 0:
            print("frame", fi, "/", NF, flush=True)
    p.stdin.close()
    p.wait()
    if only:
        return
    # ---- дыбыс
    n = int(TOTAL * SR)
    vo = np.zeros(n, np.float32)
    for x, t0 in zip(VO, STARTS):
        s = int(t0 * SR)
        vo[s:s + len(x)] += x[:n - s]
    sf.write(OUT + ".vo.wav", vo, SR)
    sf.write(OUT + ".mu.wav", music(TOTAL), SR)
    flt = (f"[1:a]aformat=sample_rates={SR}:channel_layouts=mono,highpass=f=80,"
           "equalizer=f=3200:t=q:w=1.2:g=3,acompressor=threshold=0.12:ratio=3:attack=8:release=120,"
           "aecho=0.8:0.5:35|61:0.12|0.07,loudnorm=I=-15:TP=-1.5:LRA=7,"
           f"aresample={SR},aformat=sample_rates={SR}:channel_layouts=stereo,asplit=2[vo][sc0];"
           "[sc0]apad[sc];"
           f"[2:a]aresample={SR},aformat=sample_rates={SR}:channel_layouts=stereo,volume=0.42[mu];"
           "[mu][sc]sidechaincompress=threshold=0.03:ratio=5:attack=30:release=450[duck];"
           f"[vo][duck]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95,aresample={SR},"
           f"apad,atrim=0:{TOTAL}[aout]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_v, "-i", OUT + ".vo.wav", "-i", OUT + ".mu.wav",
                    "-filter_complex", flt, "-map", "0:v", "-map", "[aout]", "-c:v", "libx264", "-b:v", "11M",
                    "-maxrate", "14M", "-bufsize", "20M", "-preset", "medium", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "256k", "-ar", str(SR), "-t", str(TOTAL), "-movflags", "+faststart", OUT],
                   check=True)
    for f in (tmp_v, OUT + ".vo.wav", OUT + ".mu.wav"):
        os.remove(f)
    print("done", OUT)


if __name__ == "__main__":
    main()

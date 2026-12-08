"""Reels #8 — namaz voiceover over the SECDEM mat footage; calm edit with soft dissolves, straight subs.
run from scratchpad dir: render8.py OUT.mp4 [ta tb]"""
import sys, subprocess, math, json
sys.path.insert(0, "build")
import numpy as np, cv2
from PIL import Image, ImageDraw
from render import (W, H, LIME, WHITE, font, ease_out, ease_io, back_out, lerp, text_img, glow, place, pop_state,
                    select_box, pill, confetti, chevron, warp)

U = "/root/.claude/uploads/fab92d7f-bb86-5aff-9f79-f7a3de782fe4/"
E = "v8/dl/"
FPS = 30
VO_END = 62.80
TOTAL = 66.30
XF = 0.40  # soft cross-dissolve between shots (calm, easy on the eyes)
# best stable windows of the SECDEM footage; one story: bag -> unzip -> roll -> unroll -> details -> whole mat
S = lambda t0, t1, src, ss, sp, z=(1.0, 1.05), c=((.5, .5), (.5, .5)): dict(t0=t0, t1=t1, src=src, ss=ss, speed=sp, z=z, c=c)
PH = "v8/e3.jpg"  # still photo of the whole mat (bright, clean) — used for wide / medium framings
# shot sizes alternate W(ide) -> M(edium) -> C(lose) so details never run back-to-back
SHOTS = [
    S(0.00, 2.94, E + "e4.bin", 0.0, 1.0, (1.0, 1.04)),                     # W whole mat (hook)
    S(2.94, 6.50, E + "e1.bin", 46.0, 0.75),                                # M embossed arch
    S(6.50, 8.80, E + "e1.bin", 8.6, 0.8),                                  # W gold SECDEM bag
    S(8.80, 11.60, E + "e2.bin", 0.0, 0.8),                                 # C silver trim
    S(11.60, 14.96, E + "e4.bin", 3.0, 0.75, (1.05, 1.0)),                  # W whole mat
    S(14.96, 17.68, E + "e1.bin", 39.5, 0.75),                              # M unrolling
    S(17.68, 19.94, E + "e1.bin", 68.0, 0.75),                              # C soft pile
    S(19.94, 22.48, PH, 0, 0, (1.0, 1.05)),                                 # W photo
    S(22.48, 25.84, E + "e1.bin", 49.0, 0.75),                              # M arch
    S(25.84, 30.08, E + "e1.bin", 77.0, 0.7),                               # C thickness in hand
    S(30.08, 34.44, E + "e1.bin", 21.0, 0.7),                               # W mat out of the bag
    S(34.44, 37.92, PH, 0, 0, (1.7, 1.75), ((.5, .40), (.5, .37))),        # M arch from photo
    S(37.92, 42.60, E + "e2.bin", 4.0, 0.6),                                # C trim
    S(42.60, 45.28, PH, 0, 0, (1.15, 1.15), ((.5, .38), (.5, .62))),       # W photo, slow tilt down
    S(45.28, 48.96, E + "e1.bin", 70.2, 0.7),                               # C pile
    S(48.96, 52.28, E + "e1.bin", 42.0, 0.75),                              # M unrolled emboss
    S(52.28, 56.58, E + "e1.bin", 62.0, 0.6),                               # C non-slip backing
    S(56.58, 60.70, E + "e1.bin", 51.6, 0.45),                              # M arch
    S(60.70, VO_END, PH, 0, 0, (1.6, 1.0), ((.5, .45), (.5, .5))),         # W reveal of the whole mat
    dict(S(VO_END, TOTAL, PH, 0, 0, (1.0, 1.04)), dark=0.5),               # CTA
]
_photo = None


def decode(sh, extra=0.0):
    global _photo
    if sh["src"] == PH:
        if _photo is None:
            _photo = np.array(Image.open(PH).convert("RGB").resize((1620, 2880), Image.LANCZOS))
        return [_photo]
    need = (sh["t1"] - sh["t0"] + extra) * sh["speed"] + 0.1
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{sh['ss']:.3f}", "-t", f"{need:.3f}", "-i", sh["src"],
           "-vf", "scale=1216:2160:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fs = 1216 * 2160 * 3
    return [np.frombuffer(raw[i:i + fs], np.uint8).reshape(2160, 1216, 3) for i in range(0, len(raw) - fs + 1, fs)]


def shot_frame(sh, frames, lt):
    dur = sh["t1"] - sh["t0"]
    z = lerp(*sh["z"], ease_io(min(1.0, lt / dur)))
    idx = min(len(frames) - 1, int(round(lt * sh["speed"] * 60)))
    x = ease_io(min(1.0, lt / dur)); (c0x, c0y), (c1x, c1y) = sh["c"]
    f, _ = warp(frames[idx], z, lerp(c0x, c1x, x), lerp(c0y, c1y, x))
    if sh.get("dark"):
        k = sh["dark"] * ease_out(min(1, lt / 0.5))
        f = (f.astype(np.float32) * (1 - k)).astype(np.uint8)
    return f


SUBS = [
    (0.00, 1.20, "Шынымен де намаз* оқымаған"),
    (1.12, 2.90, "адам жазасы* өте ауыр*"),
    (2.94, 4.72, "Аллаһ Құранда тозаққа*"),
    (4.72, 6.46, "түсіп кеткен адамдарға қояды сұрақты"),
    (6.50, 8.70, "«Мә сәләкәкум фи сақар»", True),
    (8.80, 10.44, "сендерді осы тозаққа*"),
    (10.44, 11.55, "түсірген не нәрсе деген?"),
    (11.60, 12.58, "Айтатын нәрсесі:"),
    (12.58, 14.80, "«Қәлу ләм нәку минәл мусаллин»", True),
    (14.96, 16.80, "Шіркін, біз намаз* оқымайтын едік"),
    (16.80, 17.68, "қой деп айтады дейді"),
    (17.68, 19.14, "Намаз* оқымайтын едік"),
    (19.14, 19.94, "қой деп айтады дейді"),
    (19.94, 22.10, "Бұл өте бір қорқынышты* аят*"),
    (22.48, 24.28, "Өте бір адамның"),
    (24.28, 25.70, "жүрегіне қорқыныш* ұялады"),
    (25.84, 28.04, "Тағы бір аятта жаңағындай"),
    (28.04, 29.80, "бір адамдар келеді дейді ертең"),
    (30.08, 32.15, "Намаздарын* тастап қояды да олар"),
    (32.20, 34.44, "сөйтіп тозақпен* бірге кезігеді дейді"),
    (34.44, 35.85, "Намазды тастап қою —"),
    (35.92, 37.92, "тозақпен* бірге кезігу деген сөз"),
    (37.92, 40.02, "Тіпті намазды тастап қою емес,"),
    (40.02, 42.10, "қаза* қылуыңыздың жазасы"),
    (43.28, 44.90, "жеңіл емес!*"),
    (45.28, 46.40, "Аллаһ Тағала Құранда:"),
    (48.96, 50.54, "Сондай намазхандарға"),
    (50.54, 52.20, "уайл* тозағы болсын дейді"),
    (52.28, 53.80, "Қандай намазхандарға?"),
    (53.90, 56.50, "«Әлләзинә һум ән соләәтихим сәәһун»", True),
    (56.58, 58.75, "Намаздарына немқұрайлы* қарап"),
    (58.82, 60.66, "қаза* қылатын адамдарға деп"),
    (60.70, VO_END, "Құранда осындай үгіт* келіп тұр"),
]
FSUB = font("xb", 64)
SUB_Y = 1440
MAXW = 900


SUBL = []
_SP = FSUB.getlength(" ")
_ASC, _DESC = FSUB.getmetrics()


def line_img(words):
    """words: [(text, lime)] drawn on ONE common baseline so the line is perfectly straight"""
    from PIL import ImageFilter
    lw = sum(FSUB.getlength(w) for w, _ in words) + _SP * (len(words) - 1)
    pad = 24
    im = Image.new("RGBA", (int(lw) + pad * 2, _ASC + _DESC + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im); x = pad
    for w, hl in words:
        d.text((x, pad + _ASC), w, font=FSUB, fill=LIME if hl else WHITE, anchor="ls")
        x += FSUB.getlength(w) + _SP
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sh.putalpha(im.split()[3].filter(ImageFilter.GaussianBlur(6)).point(lambda v: int(v * 0.6)))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, 3)); out.alpha_composite(im)
    return out, lw


for row in SUBS:
    s_, e_, txt = row[:3]; ar = len(row) > 3
    ws = [(w.rstrip("*"), ar or w.endswith("*")) for w in txt.split()]
    lines, cur, cw = [], [], 0
    for w in ws:
        wl = FSUB.getlength(w[0])
        if cur and cw + _SP + wl > MAXW:
            lines.append(cur); cur, cw = [], 0
        cw = cw + (_SP if cur else 0) + wl; cur.append(w)
    lines.append(cur)
    if len(lines) == 2:  # balance the two lines (no lonely last word)
        L = lambda ws_: sum(FSUB.getlength(w) for w, _ in ws_) + _SP * (len(ws_) - 1)
        k = min(range(1, len(ws)), key=lambda k: max(L(ws[:k]), L(ws[k:])))
        lines = [ws[:k], ws[k:]]
    SUBL.append((s_, e_, [line_img(l) for l in lines]))


def sub_card(w, h):
    im = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, im.width - 1, im.height - 1], 28, fill=(17, 17, 17, 205),
                                         outline=(255, 255, 255, 40), width=2)
    return im


def draw_subs(ov, t):
    act = [i for i, r in enumerate(SUBL) if r[0] - 0.04 <= t < r[1] + 0.12]
    if not act:
        return
    s, e, lines = SUBL[act[-1]]
    lh = 82
    nxt = any(r[0] - 0.04 <= t + 0.25 and r[0] > s for r in SUBL)
    a = min(1, (t - s + 0.04) / 0.1) * (1 if (t < e or nxt) else 1 - min(1, (t - e) / 0.12))
    cw = max(w for _, w in lines) + 72; chh = lh * len(lines) + 40
    place(ov, sub_card(cw, chh), W / 2, SUB_Y, 1.0, a)
    y0 = SUB_Y - (len(lines) - 1) * lh / 2
    for li, (im, _) in enumerate(lines):
        place(ov, im, W / 2, y0 + li * lh + 4, 1.0, a)


# ------------------------------------------------------------------ headline graphics
_T = [0.0]
FS = font("b", 50)
_chips = {}


def chip(txt, f=None, fill=LIME):
    """small context word on a dark UI card so it reads on bright mats"""
    f = f or FS
    k = (txt, f.size, fill)
    if k not in _chips:
        bb = f.getbbox(txt); w = bb[2] - bb[0] + 64; h = bb[3] - bb[1] + 34
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([1, 1, w - 2, h - 2], 22, fill=(17, 17, 17, 215), outline=(255, 255, 255, 50), width=2)
        d.text((32 - bb[0], 17 - bb[1]), txt, font=f, fill=fill)
        _chips[k] = im
    return _chips[k]


def boxed(ov, d, txt, cx, cy, t_in, t_out, size):
    s, a = pop_state(_T[0], t_in, t_out)
    im = text_img(txt, font("black", size))
    place(ov, im, cx, cy, s, a)
    if a > 0:
        select_box(ov, d, cx, cy, (im.width - 60) * s + 56, (im.height - 60) * s + 40, (_T[0] - t_in - 0.05) / 0.35, a)


TOP = np.zeros((H, 1, 1), np.float32)
TOP[:900, 0, 0] = (1 - np.linspace(0, 1, 900)) ** 1.3 * 0.72  # soft dark top for legibility (not a colour grade)


def ayah(ov, t, txt, t_in, t_out, y=420):
    s, a = pop_state(t, t_in, t_out)
    place(ov, glow(pill(txt, font("black", 52)), 20, 0.5, key="ay" + txt), W / 2, y, s, a)
    return a


def headline(ov, t):
    """returns how much top darkening is needed"""
    d = ImageDraw.Draw(ov)
    k = 0.0
    if t < 3.3:  # HOOK title from frame 0, removed once the first sentence ends
        to = 3.2
        s, a = pop_state(t, -0.2, to, dur=0.25)
        place(ov, chip("намаз оқымаған адамның"), W / 2, 330, s, a)
        boxed(ov, d, "ЖАЗАСЫ", W / 2, 455, -0.25, to, 150)
        s2, a2 = pop_state(t, 0.45, to)
        place(ov, glow(pill("ӨТЕ АУЫР", font("black", 80)), 22, 0.5, key="auyr"), W / 2, 625, s2, a2)
        confetti(d, t, min(1, (t + .3) * 3) * (1 - ease_io((t - 2.95) / .25)))
        k = 1 - ease_io((t - 3.0) / .3)
    return k


def cta(ov, t):
    d = ImageDraw.Draw(ov)
    t0 = VO_END + 0.05
    s, a = pop_state(t, t0, dur=0.22)
    place(ov, chip("қалың, жұмсақ жайнамаз"), W / 2, 330, s, a)
    s0, a0 = pop_state(t, t0 + 0.2, dur=0.22)
    place(ov, chip("тапсырыс үшін", font("b", 46), WHITE), W / 2, 470, s0, a0)
    boxed(ov, d, "DIRECT-ке", W / 2, 585, t0 + 0.28, None, 116)
    s2, a2 = pop_state(t, t0 + 0.6, dur=0.22)
    place(ov, glow(pill("«ЖАЙНАМАЗ» деп жазыңыз", font("black", 58)), 20, 0.5, key="ctaj"), W / 2, 745, s2, a2)
    s3, a3 = pop_state(t, t0 + 1.0, dur=0.24)
    place(ov, text_img("Жақыныңызға жіберіңіз · Жазылыңыз", font("sb", 46)), W / 2, 940, s3, a3 * 0.95)
    if t > t0 + 1.2:
        for i in range(3):
            ph = ((t - t0 - 1.2) * 1.6 - i * 0.22) % 1.0
            al = math.sin(ph * math.pi) * min(1, (t - t0 - 1.2) * 3)
            chevron(d, W / 2, 1060 + i * 55, 48, LIME + (int(255 * al),))
    confetti(d, t, min(1, (t - t0) * 4))


def main():
    out = sys.argv[1]
    ta = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    tb = float(sys.argv[3]) if len(sys.argv) > 3 else TOTAL
    nfr = int(round(TOTAL * FPS)); f0, f1 = int(round(ta * FPS)), min(nfr, int(round(tb * FPS)))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-ss", f"{ta}", "-t", f"{(f1 - f0) / FPS}", "-i", "v6/vo.wav", "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev = None
    for si, sh in enumerate(SHOTS):
        a, b = int(round(sh["t0"] * FPS)), int(round(sh["t1"] * FPS))
        if b <= f0 or a >= f1:
            prev = None
            continue
        if prev is None and si > 0 and a > f0:
            ps = SHOTS[si - 1]; prev = (ps, decode(ps, XF))
        frames = decode(sh, XF if si < len(SHOTS) - 1 else 0)
        for fi in range(max(a, f0), min(b, f1)):
            t = fi / FPS; _T[0] = t
            f = shot_frame(sh, frames, t - sh["t0"])  # natural colours, no grade
            if prev is not None and t - sh["t0"] < XF:
                ps, pf = prev
                g = prev_f = shot_frame(ps, pf, t - ps["t0"])
                k = ease_io((t - sh["t0"]) / XF)
                f = cv2.addWeighted(prev_f, 1 - k, f, k, 0)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            if t < VO_END:
                k = headline(ov, t)
                draw_subs(ov, t)
                if k > 0:
                    f = (f.astype(np.float32) * (1 - TOP * k)).astype(np.uint8)
            else:
                cta(ov, t)
            o = np.asarray(ov, dtype=np.float32); al = o[..., 3:4] / 255.0
            enc.stdin.write((f.astype(np.float32) * (1 - al) + o[..., :3] * al).astype(np.uint8).tobytes())
        prev = (sh, frames)
    enc.stdin.close(); enc.wait()
    print("done", out)


if __name__ == "__main__":
    main()

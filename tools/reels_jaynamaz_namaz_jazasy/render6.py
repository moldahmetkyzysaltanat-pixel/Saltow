"""Reels #6 — voiceover about the punishment for abandoning prayer, over prayer-mat footage, word-synced Kazakh subs.
run from scratchpad dir: render6.py OUT.mp4 [ta tb]"""
import sys, subprocess, math, json
sys.path.insert(0, "build")
import numpy as np, cv2
from PIL import Image, ImageDraw
from render import (W, H, LIME, WHITE, font, ease_out, ease_io, back_out, lerp, text_img, glow, place, pop_state,
                    select_box, pill, confetti, chevron, warp)

U = "/root/.claude/uploads/fab92d7f-bb86-5aff-9f79-f7a3de782fe4/"
FPS = 30
VO_END = 62.80
TOTAL = 66.30
D = "v6/dl/"
CLIPS = [  # (file, usable duration) — grouped per mat, each mat starts on its opening shot
    (U + "c04307d7-IMG_5444.mov", 3.25), (U + "0e03e1ad-IMG_5445.mov", 4.62),   # cream / gold floral arch
    (D + "d1.bin", 2.12), (D + "d6.bin", 5.40),                                  # multicolour damask
    (U + "7485be54-IMG_5453.mov", 3.78), (U + "97652235-IMG_5454.mov", 4.10),   # white / navy lattice
    (D + "d2.bin", 3.92), (D + "d4.bin", 5.02),                                  # pink-gold lattice
    (D + "d3.bin", 4.74), (D + "d5.bin", 5.17),                                  # green weave
    (U + "58baba6c-IMG_5456.mov", 4.12), (U + "4ce9c70e-IMG_5457.mov", 3.95),   # mauve moroccan
]
# cuts on phrase boundaries
CUTS = [0, 2.94, 4.72, 6.50, 8.80, 10.44,
        11.60, 12.64, 14.96, 16.26, 17.68, 18.88, 19.94, 21.06,
        22.48, 24.28, 25.84, 26.76, 28.04, 30.08, 31.22,
        32.20, 33.36, 34.44, 35.92, 37.92, 39.22, 40.02, 41.30, 42.60, 44.04,
        45.28, 46.90, 48.96, 50.54, 52.28,
        53.90, 55.20, 56.58, 57.58, 58.82, 59.88, 60.70, 61.60, VO_END]


def _groups():
    """pick clip boundaries among CUTS so every clip plays at as even a speed as possible (DP)"""
    import math as _m
    n, m = len(CLIPS), len(CUTS) - 1
    mean = sum(d for _, d in CLIPS) / VO_END
    INF = float("inf")
    best = [[INF] * (m + 1) for _ in range(n + 1)]; arg = [[0] * (m + 1) for _ in range(n + 1)]
    best[0][0] = 0
    for i in range(1, n + 1):
        for j in range(i, m + 1):
            for k in range(i - 1, j):
                if best[i - 1][k] == INF:
                    continue
                dur = CUTS[j] - CUTS[k]
                if j - k > 4 or dur < 1.4:
                    continue
                c = best[i - 1][k] + (_m.log(CLIPS[i - 1][1] / dur / mean)) ** 2 * 10 + (j - k - 2.2) ** 2 * 0.05
                if c < best[i][j]:
                    best[i][j], arg[i][j] = c, k
    ends, j = [], m
    for i in range(n, 0, -1):
        ends.append(CUTS[j]); j = arg[i][j]
    return ends[::-1]


GROUP_END = _groups()
# per-shot framing: (zoom from, zoom to, centre from, centre to) — wide / detail / medium alternate
LOOKS = [
    (1.00, 1.10, (.5, .55), (.5, .45)),
    (1.45, 1.55, (.45, .40), (.55, .42)),
    (1.15, 1.05, (.5, .5), (.5, .5)),
    (1.60, 1.70, (.55, .60), (.45, .55)),
    (1.05, 1.18, (.5, .45), (.5, .52)),
    (1.35, 1.45, (.40, .50), (.60, .50)),
]


def build_shots():
    shots, gi, g0, k = [], 0, 0.0, 0
    for a, b in zip(CUTS[:-1], CUTS[1:]):
        if a >= GROUP_END[gi] - 1e-6:
            g0 = GROUP_END[gi]; gi += 1
        f, dur = CLIPS[gi]
        speed = dur / (GROUP_END[gi] - g0)
        z0, z1, c0, c1 = LOOKS[k % len(LOOKS)] if a > 0 else (1.0, 1.12, (.5, .5), (.5, .44))
        shots.append(dict(t0=a, t1=b, src=f, ss=(a - g0) * speed, speed=speed, z=(z0, z1), c=(c0, c1),
                          tin=a > 0 and a == g0))
        k += 1
    # end card: blurred last mat behind the CTA
    shots.append(dict(t0=VO_END, t1=TOTAL, src=CLIPS[0][0], ss=0.3, speed=0.3, z=(1.1, 1.15),
                      c=((.5, .5), (.5, .5)), bg=True))
    return shots


SHOTS = build_shots()


def decode(sh):
    need = (sh["t1"] - sh["t0"]) * sh["speed"] + 0.1
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{sh['ss']:.3f}", "-t", f"{need:.3f}", "-i", sh["src"],
           "-vf", "scale=1216:2160:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fs = 1216 * 2160 * 3
    return [np.frombuffer(raw[i:i + fs], np.uint8).reshape(2160, 1216, 3) for i in range(0, len(raw) - fs + 1, fs)]


def shot_frame(sh, frames, lt):
    dur = sh["t1"] - sh["t0"]; x = ease_io(lt / dur)
    z = lerp(*sh["z"], x); cx = lerp(sh["c"][0][0], sh["c"][1][0], x); cy = lerp(sh["c"][0][1], sh["c"][1][1], x)
    extra, blur = 1.0, 0
    if sh.get("tin") and lt < 0.22:  # new mat: quick zoom-in entry
        q = 1 - ease_out(lt / 0.22); extra += 0.16 * q; blur = int(30 * q)
    p = lt * sh["speed"] * 60  # source is 60 fps
    i0 = min(len(frames) - 1, int(p)); i1 = min(len(frames) - 1, i0 + 1); fr = p - int(p)
    img = frames[i0] if fr < 0.05 or i0 == i1 else cv2.addWeighted(frames[i0], 1 - fr, frames[i1], fr, 0)
    f, _ = warp(img, z, cx, cy, extra)
    if blur > 1:
        f = cv2.GaussianBlur(f, (blur | 1, blur | 1), 0)
    if sh.get("bg"):
        small = cv2.GaussianBlur(cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA), (0, 0), 6)
        f = cv2.resize(small, (W, H))
        k = ease_out(lt / 0.35)
        f = (f.astype(np.float32) * lerp(1.0, 0.28, k)).clip(0, 255).astype(np.uint8)
    return f


# ------------------------------------------------------------------ subtitles
# corrected text (spelling from the reference captions); '*' = lime keyword; ar=True: Arabic recitation (lime)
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
WORDS = json.load(open("v6/w.json"))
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
    place(ov, chip("намазды берік ұстаңыз"), W / 2, 330, s, a)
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
           "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for sh in SHOTS:
        a, b = int(round(sh["t0"] * FPS)), int(round(sh["t1"] * FPS))
        if b <= f0 or a >= f1:
            continue
        frames = decode(sh)
        for fi in range(max(a, f0), min(b, f1)):
            t = fi / FPS; _T[0] = t
            f = shot_frame(sh, frames, t - sh["t0"])  # natural colours, no grade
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
        del frames
    enc.stdin.close(); enc.wait()
    print("done", out)


if __name__ == "__main__":
    main()

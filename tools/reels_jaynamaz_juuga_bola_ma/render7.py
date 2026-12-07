"""Reels #7 — 'can a prayer mat be washed?' voiceover over the same mat footage; calm edit, straight subs.
run from scratchpad dir: render7.py OUT.mp4 [ta tb]"""
import sys, subprocess, math, json
sys.path.insert(0, "build")
import numpy as np, cv2
from PIL import Image, ImageDraw
from render import (W, H, LIME, WHITE, font, ease_out, ease_io, back_out, lerp, text_img, glow, place, pop_state,
                    select_box, pill, confetti, chevron, warp)

U = "/root/.claude/uploads/fab92d7f-bb86-5aff-9f79-f7a3de782fe4/"
D = "v6/dl/"
FPS = 30
VO_END = 17.45
TOTAL = 21.0
# calm edit: one mat per phrase group (~3 s), each from its opening frame, real-time speed, gentle 4% push only
SHOTS = [
    dict(t0=0.00, t1=3.09, src=U + "c04307d7-IMG_5444.mov", cx=(.5, .5)),
    dict(t0=3.09, t1=6.29, src=D + "d1.bin", cx=(.5, .5)),
    dict(t0=6.29, t1=9.65, src=U + "7485be54-IMG_5453.mov", cx=(.5, .5)),
    dict(t0=9.65, t1=12.67, src=D + "d2.bin", cx=(.5, .5)),
    dict(t0=12.67, t1=15.13, src=D + "d3.bin", cx=(.5, .5)),
    dict(t0=15.13, t1=VO_END, src=U + "58baba6c-IMG_5456.mov", cx=(.5, .5)),
    dict(t0=VO_END, t1=TOTAL, src=D + "d5.bin", bg=True),
]
DURS = {"IMG_5444": 3.25, "d1.bin": 2.12, "IMG_5453": 3.78, "d2.bin": 3.92, "d3.bin": 4.74, "IMG_5456": 4.12, "d5.bin": 5.17}
for sh in SHOTS:
    avail = next(v for k, v in DURS.items() if k in sh["src"])
    sh["ss"] = 0.0
    sh["speed"] = min(1.0, (avail - 0.05) / (sh["t1"] - sh["t0"]))


def decode(sh):
    need = (sh["t1"] - sh["t0"]) * sh["speed"] + 0.1
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{sh['ss']:.3f}", "-t", f"{need:.3f}", "-i", sh["src"],
           "-vf", "scale=1216:2160:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fs = 1216 * 2160 * 3
    return [np.frombuffer(raw[i:i + fs], np.uint8).reshape(2160, 1216, 3) for i in range(0, len(raw) - fs + 1, fs)]


def shot_frame(sh, frames, lt):
    dur = sh["t1"] - sh["t0"]
    z = lerp(1.0, 1.04, ease_io(lt / dur))
    idx = min(len(frames) - 1, int(round(lt * sh["speed"] * 60)))
    f, _ = warp(frames[idx], z, 0.5, 0.5)
    if sh.get("bg"):
        small = cv2.GaussianBlur(cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA), (0, 0), 6)
        f = cv2.resize(small, (W, H))
        k = ease_out(lt / 0.5)
        f = (f.astype(np.float32) * lerp(1.0, 0.28, k)).clip(0, 255).astype(np.uint8)
    return f


SUBS = [
    (0.00, 1.95, "Жайнамазды жууға* бола ма? — дейді"),
    (2.11, 3.01, "Әлбетте, жуасың!*"),
    (3.09, 4.63, "А, сауабы* кетіп қала ма?"),
    (4.69, 6.25, "Сауап* жайнамаздың үстінде,"),
    (6.29, 7.93, "астында, қалталарына жазылмайды"),
    (8.11, 9.61, "Сауапты Құдай* береді"),
    (9.65, 11.57, "Жайнамазың неғұрлым тап-таза* болғаны,"),
    (11.61, 12.61, "иіс шықпауы* керек"),
    (12.67, 14.11, "Кейбіреулер иіс шығып тұрса да,"),
    (14.13, 15.10, "басын қойып жатады"),
    (15.13, VO_END, "Өзіне де жағымсыз* — иісі шығып, ескіріп кетсе"),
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
    d = ImageDraw.Draw(ov)
    k = 0.0
    if t < 2.25:  # HOOK title from frame 0, removed when the question is answered
        to = 2.1
        s, a = pop_state(t, -0.2, to, dur=0.25)
        place(ov, chip("жайнамазды"), W / 2, 330, s, a)
        boxed(ov, d, "ЖУУҒА", W / 2, 455, -0.25, to, 150)
        s2, a2 = pop_state(t, 0.3, to)
        place(ov, glow(pill("БОЛА МА?", font("black", 80)), 22, 0.5, key="bola"), W / 2, 625, s2, a2)
        confetti(d, t, min(1, (t + .3) * 3) * (1 - ease_io((t - 1.9) / .2)))
        k = 1 - ease_io((t - 1.95) / .3)
    return k


def cta(ov, t):
    d = ImageDraw.Draw(ov)
    t0 = VO_END + 0.05
    s, a = pop_state(t, t0, dur=0.22)
    place(ov, chip("жаңа жайнамаз керек пе?"), W / 2, 330, s, a)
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
           "-i", "-", "-ss", f"{ta}", "-t", f"{(f1 - f0) / FPS}", "-i", "v7/vo.wav", "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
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

"""Emotional 10-phrase reel: one shot per clip, soft dissolves, premium minimal typography."""
import math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, "/tmp/claude-0/-home-user-Saltow/ff4d6f8e-eeda-5c24-9b8f-32a0a8602af8/scratchpad/p7/work")
import build7c as M
B, N = M.B, M.N
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B.G = os.path.join(P, "g")
B.CLIPFPS.update({f"c{i}": 60 for i in range(1, 11)}); B.CLIPFPS["c3"] = 30
W, H, FPS = 1080, 1920, 30
clamp, eo, eio = B.clamp, B.eo, B.eio
FD = "/home/user/Saltow/video_editor/fonts"
SERIF = os.path.join(FD, "CormorantGaramond-SemiBoldItalic.ttf"); SANS = os.path.join(FD, "Montserrat-SemiBold.ttf")

L = 2.7          # each shot
FINAL = 4.6      # last shot (with pause)
TEXTS = ["Өзіңді жоғалтқанда", "Тығырыққа тірелгенде", "Қуанғанда", "Мұңайғанда", "Шүкір еткенде",
         "Сабыр іздегенде", "Ризық күткенде", "Нығметке бөленгенде", "Сынаққа түскенде", "Жеңіске жеткенде"]
# (clip, s0, speed, z0, z1, pan_x)   one shot per video, ordered by emotion
PLAN = [("c1", 2.4, .75, 1.10, 1.02, -40),   # lost: cold lattice, slow drift
        ("c2", 3.0, .80, 1.00, 1.08, 0),     # dead end: arch closes in (push-in)
        ("c5", 1.4, .75, 1.04, 1.12, 30),    # joy: bright violet ornament
        ("c3", 1.0, .85, 1.08, 1.02, 0),     # sadness: muted rose, slow pull-back
        ("c6", 1.8, .75, 1.02, 1.09, 0),     # gratitude: warm mihrab
        ("c4", 9.6, .80, 1.06, 1.12, -20),   # patience: calm floral detail
        ("c8", 0.3, .80, 1.00, 1.05, 0),     # awaiting provision: arch revealed
        ("c7", 0.7, .80, 1.00, 1.06, 0),     # blessings: rich green full mat
        ("c10", 0.5, .80, 1.04, 1.10, 0),    # trial: hand turns the mat over
        ("c9", 0.2, .40, 1.00, 1.10, 0)]     # victory: full navy arch, slow-mo, long hold
SHOTS = []
t = 0.0
for i, (c, s0, sp, z0, z1, px) in enumerate(PLAN):
    d = FINAL if i == 9 else L
    SHOTS.append(dict(clip=c, a=t, b=t + d, s0=s0, speed=sp, z=(z0, z1), pan=(px, 0), ramp=None)); t += d
TOTAL = t                                     # 28.9 s
XF = .6                                       # soft cross-dissolve

def text_sprite(i):
    """small number + thin line + italic phrase, white, very soft shadow."""
    f = ImageFont.truetype(SERIF, 104); fs = ImageFont.truetype(SANS, 34)
    phrase = TEXTS[i]
    bb = f.getbbox(phrase); tw = bb[2] - bb[0]
    w = max(tw + 120, 500); h = 260
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    num = f"{i + 1:02d}"
    d.text((w / 2, 40), "  ".join(num), font=fs, fill=(255, 255, 255, 215), anchor="mm")
    d.line([(w / 2 - 34, 74), (w / 2 + 34, 74)], fill=(255, 255, 255, 170), width=2)
    d.text((w / 2, 160), phrase, font=f, fill=(255, 255, 255, 255), anchor="mm")
    sh = Image.new("RGBA", im.size, (0, 0, 0, 255)); sh.putalpha(im.split()[3].point(lambda v: v * 210 // 255))
    sh = sh.filter(ImageFilter.GaussianBlur(18))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, 4)); out.alpha_composite(im)
    return out

def reveal(fr, s, cx, cy, k_in, k_out):
    """slow reveal: fade + rise + de-blur; fade out at the end."""
    if k_in <= 0 or k_out <= 0: return
    a = eio(k_in) * eio(k_out)
    blur = (1 - eo(k_in)) * 10
    rgb, al = s.rgb, s.a
    if blur > .5:
        rgb = cv2.GaussianBlur(rgb, (0, 0), blur); al = cv2.GaussianBlur(al[..., 0], (0, 0), blur)[..., None]
    x0, y0 = int(cx - s.w / 2), int(cy - s.h / 2 + 24 * (1 - eo(k_in)))
    fx0, fy0, fx1, fy1 = max(0, x0), max(0, y0), min(W, x0 + s.w), min(H, y0 + s.h)
    sa = al[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0] * a
    fr[fy0:fy1, fx0:fx1] = fr[fy0:fy1, fx0:fx1] * (1 - sa) + rgb[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0] * sa

def main(out):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "15",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * .7)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2)
    vig = (1 - .38 * np.clip(r - .3, 0, 1) ** 1.4)[..., None]                    # soft cinematic vignette
    band = (1 - .52 * np.exp(-((yy - 1300) / 300) ** 2))[..., None]              # gentle darkening behind text
    sprs = [M.Spr(text_sprite(i)) for i in range(10)]
    cta = M.Spr(N.shadow(N.pad(_cta()), 10, 120))
    rd = {}
    for n in range(int(round(TOTAL * FPS))):
        te = n / FPS
        act = [i for i, sh in enumerate(SHOTS) if sh["a"] - (XF / 2 if i else 0) <= te < sh["b"] + (XF / 2 if i < 9 else 0)]
        fs = {}
        for i in act:
            if i not in rd: rd[i] = B.Reader(SHOTS[i]["clip"], B.src_time(SHOTS[i], te - SHOTS[i]["a"]) - .05)
            fs[i] = B.frame_of(SHOTS[i], te, rd[i])
        for i in list(rd):
            if i not in act: rd.pop(i).close()
        if len(act) == 1: fr = fs[act[0]]
        else:
            i, j = act[0], act[1]
            x = clamp((te - (SHOTS[i]["b"] - XF / 2)) / XF)
            m = eio(x)
            fr = fs[i] * (1 - m) + fs[j] * m
            if i == 1:          # into "joy": a soft lift of light
                fr = fr + 40 * math.sin(math.pi * x)
        fr = fr * vig * band
        if te > TOTAL - 1.9:   # final: footage settles into soft dark, text stays bright
            fr *= 1 - .55 * eio((te - (TOTAL - 1.9)) / 1.9)
        # text of the current shot
        for i, sh in enumerate(SHOTS):
            if sh["a"] - .05 <= te < sh["b"]:
                d = te - sh["a"]; dur = sh["b"] - sh["a"]
                k_in = clamp((d - .15) / .9)
                k_out = 1.0 if i == 9 else clamp((sh["b"] - .35 - te) / .45)
                reveal(fr, sprs[i], W / 2, 1300, k_in, k_out)
        if te > TOTAL - 1.4:   # quiet save/share line after the final pause
            reveal(fr, cta, W / 2, 1460, clamp((te - (TOTAL - 1.4)) / .6), 1.0)
        if te < .3: fr *= eo(te / .3)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait()

def _cta():
    f = ImageFont.truetype(SANS, 32)
    t = "сақтап қойыңыз  ·  жақыныңызға жіберіңіз"
    w = int(f.getlength(t)) + 40
    im = Image.new("RGBA", (w, 60), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((w / 2, 30), t, font=f, fill=(255, 255, 255, 200), anchor="mm")
    return im

if __name__ == "__main__":
    print("total", TOTAL)
    main(sys.argv[1])

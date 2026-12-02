"""Safi products box for Kyzylorda: one continuous shot + separate voiceover. HOOK -> STS -> CTA.
Voiceover kept whole; only breaths, noise and long pauses removed (CUTS, frame-synced).
NEON LIME look with karaoke subtitles; footage reused with new crops / zooms for rhythm."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, "/tmp/claude-0/-home-user-Saltow/ff4d6f8e-eeda-5c24-9b8f-32a0a8602af8/scratchpad/p13/work")
import build13n as R                      # NEON helpers: neon_block, pop_in, sub_sprite
M, B, N = R.M, R.B, R.N
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B.G = os.path.join(P, "g")
B.CLIPFPS.update({"v1": 60})
W, H, FPS = 1080, 1920, 30
clamp, eo, eio, eexpo, back = B.clamp, B.eo, B.eio, B.eexpo, M.back
blit, spr, fadeio, ln = M.blit, M.spr, M.fadeio, M.ln
LIME = N.LIME
neon_block, pop_in = R.neon_block, R.pop_in

TOTAL = 13.6                                   # voice ends 12.12, +1.5 s CTA
CUTS = [(0.00, 1.20), (4.66, 5.62)]            # silence before speech · long pause
def in_cut(t): return any(a <= t < b for a, b in CUTS)
def out_t(te): return te - sum(min(max(te - a, 0), b - a) for a, b in CUTS)

# one continuous box shot -> jump cuts by framing (voice recorded separately): (a, b, z0, z1, dx, dy)
SHOTS = [
    (1.20, 2.30, 1.08, 1.00, 0, 0),        # HOOK: whole box of Safi products
    (2.30, 3.68, 1.12, 1.18, 0, -60),      # box + hand  "Қызылордаға кетіп жатыр"
    (3.68, 6.48, 1.48, 1.52, 210, 440),    # CLOSE: tall bottles  "мына жерде Шейланың"
    (6.48, 7.94, 1.32, 1.36, -27, 80),     # CLOSE: middle rows  "үлкен және кішкентай"
    (7.94, 8.72, 1.18, 1.22, 40, 160),     # MEDIUM  "размерлері"
    (8.72, 10.28, 1.40, 1.44, 200, -120),  # CLOSE: shampoo rows  "семейный шампуньдар"
    (10.28, 12.12, 1.42, 1.48, -120, -400),# DETAIL: Safi toothpaste  "зубной пасталарымыз"
    (12.12, TOTAL, 1.00, 1.06, 0, 0),      # WIDE + CTA
]
PUNCH = [(3.68, 4.10), (10.76, 12.12)]

class VR:
    def __init__(self, sh, t0):
        self.sh = sh; self.r = B.Reader("v1", max(0.0, out_t(t0) + .3 - .05))
    def frame(self, te):
        a, b, z0, z1, dx, dy = self.sh
        f = self.r.at(out_t(te) + .3).astype(np.float32)
        p = eio(clamp((te - a) / (b - a)))
        return B.xform(f, z0 + (z1 - z0) * p, dx, dy)
    def close(self): self.r.close()

WORDS = [("Сафи", 1.28), ("өнімдері,", 1.46), ("міне,", 2.06), ("Қызылордаға", 2.34), ("кетіп", 2.94), ("жатыр.", 3.24),
         ("Мына", 3.66), ("жерде", 3.80), ("Шейланың", 5.68), ("үлкен", 6.48), ("және", 7.06),
         ("кішкентай", 7.32), ("размерлері,", 7.94), ("семейный", 8.72), ("шампуньдар", 9.20), ("және", 9.84),
         ("зубная", 10.20), ("пасталарымыз.", 10.76)]
SUB_END = 12.15
PAGES, _cur = [], []
for w_, t_ in WORDS:
    if _cur and (len(_cur) == 3 or sum(len(x[0]) for x in _cur) + len(w_) > 17 or w_[0].isupper() and _cur[-1][0][-1] in ".!,:"):
        PAGES.append(_cur); _cur = []
    _cur.append((w_, t_))
PAGES.append(_cur)

import inspect
from PIL import Image, ImageDraw, ImageFont
_src = inspect.getsource(R.sub_sprite).replace('sp = f.getlength(" ")', 'sp = f.getlength(" ") * 1.9')
_g = dict(R.__dict__); exec(_src, _g); sub_sprite = _g["sub_sprite"]

def subtitles(fr, te):
    for pi, pg in enumerate(PAGES):
        a = pg[0][1]; b = PAGES[pi + 1][0][1] if pi + 1 < len(PAGES) else SUB_END
        if a <= te < b:
            act = max(k for k, (_, t_) in enumerate(pg) if te >= t_)
            blit(fr, spr(("s18", pi, act), lambda: sub_sprite(pg, act)), W / 2, 1420, 1.0 + .03 * (1 - eo((te - pg[act][1]) / .15)), 1)

def motion(fr, te):
    a = fadeio(te, 1.20, 3.60, fin=.01)
    if a:
        d = te - 1.20
        blit(fr, spr("h0", lambda: N.label("Сафи өнімдері", 48)), W / 2, 420, 1, a)
        blit(fr, spr("h1", lambda: N.big_text("ҚЫЗЫЛОРДАҒА", 124, LIME, edge=False, max_w=860)), W / 2, 560, .9 + .1 * back(d / .3), a)
        blit(fr, spr("h2", lambda: N.big_text("кетіп жатыр", 78, (255, 255, 255), edge=True, max_w=820)), W / 2, 690, 1, a * clamp((d - .12) / .15))
    a = fadeio(te, 6.48, 8.70)
    if a:
        blit(fr, spr("t1", lambda: N.tag("ҮЛКЕН", size=58)), W / 2 - 170, 560, back((te - 6.48) / .35), a)
        if te >= 7.32: blit(fr, spr("t2", lambda: N.tag("КІШКЕНТАЙ", size=58)), W / 2 + 150, 680, back((te - 7.32) / .35), a)
    a = fadeio(te, 8.72, 10.24)
    if a: blit(fr, spr("t3", lambda: N.headline("шампунь", label="семейный", size=112)), W / 2, 600, .85 + .15 * back((te - 8.72) / .38), a)
    a = fadeio(te, 10.20, 12.10)
    if a: blit(fr, spr("t4", lambda: N.headline("зубная паста", label="Safi", size=100)), W / 2, 600, .85 + .15 * back((te - 10.20) / .38), a)
    if te >= 12.12:
        d = te - 12.12
        fr *= 1 - .5 * eio(d / .35)
        blit(fr, spr("e0", lambda: N.label("Сафи өнімдері · оптом", 46)), W / 2, 460, 1, clamp(d / .15))
        blit(fr, spr("e3", lambda: N.follow_cta(line="Жазылыңыз", sub="тапсырыс үшін директке жазыңыз")), W / 2, 760, .9 * (.92 + .08 * back((d - .15) / .35)), clamp((d - .15) / .12))

def main(out):
    import subprocess
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * .7)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2)
    grade = ((1 - .30 * np.clip(r - .3, 0, 1) ** 1.4) * (1 - .30 * np.exp(-((yy - 1420) / 200) ** 2))
             * (1 - .22 * np.exp(-((yy - 600) / 330) ** 2)))[..., None]       # light darkening behind graphics (white mats)
    rd = {}
    for n in range(int(round(TOTAL * FPS))):
        te = n / FPS
        if in_cut(te): continue
        act = [i for i, sh in enumerate(SHOTS) if sh[0] <= te < sh[1]]
        if not act: act = [min(range(len(SHOTS)), key=lambda i: abs(SHOTS[i][0] - te))]
        fs = {}
        for i in act:
            if i not in rd: rd[i] = VR(SHOTS[i], te)
            fs[i] = rd[i].frame(te)
        for i in list(rd):
            if i not in act: rd.pop(i).close()
        if len(act) == 1: fr = fs[act[0]]
        else:
            i, j = act[0], act[1]
            kind, dur = TRANS[SHOTS[i][3]]
            fr = B.transition(kind, clamp((te - (SHOTS[i][3] - dur / 2)) / dur), fs[i], fs[j])
        for p0, p1 in PUNCH:
            if p0 <= te < p1:
                z = 1 + .07 * eo((te - p0) / .22)
                fr = cv2.warpAffine(fr, cv2.getRotationMatrix2D((W / 2, H * .45), 0, z), (W, H), borderMode=cv2.BORDER_REFLECT)
        fr = fr * grade
        motion(fr, te)
        subtitles(fr, te)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait()

if __name__ == "__main__":
    main(sys.argv[1])

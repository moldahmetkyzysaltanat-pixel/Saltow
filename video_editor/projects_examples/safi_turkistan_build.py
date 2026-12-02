"""Safi products loading for Türkistan: one continuous 4K shot with its own sound. HOOK -> STS -> CTA.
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

TOTAL = 16.3                                   # speech ends 14.70, +1.6 s CTA
CUTS = [(0.00, 0.90), (7.60, 8.06), (10.42, 11.06)]
def in_cut(t): return any(a <= t < b for a, b in CUTS)

# one synced clip -> jump cuts by framing: (a, b, z0, z1, dx, dy)   source time == timeline time (speech in sync)
SHOTS = [
    (0.90, 2.46, 1.14, 1.06, -20, -130),   # HOOK: pallet of Safi boxes + worker
    (2.46, 4.10, 1.32, 1.36, 150, -250),   # CLOSE: worker taping labels  "Түркістан қаласына"
    (4.10, 6.12, 1.18, 1.24, -120, -100),  # DETAIL: Safi labels  "37 қорап жиналды"
    (6.12, 7.60, 1.00, 1.05, 0, 0),        # WIDE: container + pallet  "Ал, қараңыз, қазір"
    (8.06, 9.52, 1.28, 1.30, 160, -60),    # CLOSE: worker  "отправкаға жібереміз"
    (9.52, 12.20, 1.06, 1.14, 0, -80),     # slow push  "жігіттер жаңбыр болса да"
    (12.20, 14.44, 1.36, 1.40, 0, 80),     # DETAIL: hands on the labels  "жаңбырға қарамай еңбектеніп"
    (14.44, TOTAL, 1.00, 1.06, 0, 0),      # WIDE + CTA
]
PUNCH = [(3.82, 4.10), (13.48, 14.44)]

class VR:
    def __init__(self, sh, t0):
        self.sh = sh; self.r = B.Reader("v1", max(0.0, t0 - .05))
    def frame(self, te):
        a, b, z0, z1, dx, dy = self.sh
        f = self.r.at(te).astype(np.float32)
        p = eio(clamp((te - a) / (b - a)))
        return B.xform(f, z0 + (z1 - z0) * p, dx, dy)
    def close(self): self.r.close()

WORDS = [("Сафи", 1.00), ("өнімдері", 1.70), ("енді", 2.30), ("Түркістан", 2.46), ("қаласына,", 3.00), ("міне,", 3.50),
         ("37", 3.82), ("қорап", 4.10), ("жиналды.", 4.70), ("Ал,", 6.12), ("қараңыз,", 6.54), ("қазір", 7.14),
         ("отправкаға", 8.06), ("жібереміз.", 8.94), ("Жігіттер", 9.52), ("жаңбыр", 10.08), ("болса да,", 11.06),
         ("жаңбырға", 12.20), ("қарамай", 13.06), ("еңбектеніп", 13.48), ("жатыр.", 14.16)]
SUB_END = 14.75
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
            blit(fr, spr(("s17", pi, act), lambda: sub_sprite(pg, act)), W / 2, 1420, 1.0 + .03 * (1 - eo((te - pg[act][1]) / .15)), 1)

def motion(fr, te):
    # HOOK (from the first frame)
    a = fadeio(te, 0.90, 2.40, fin=.01)
    if a:
        d = te - .90
        blit(fr, spr("h0", lambda: N.label("Сафи өнімдері", 48)), W / 2, 420, 1, a)
        blit(fr, spr("h1", lambda: N.big_text("ТҮРКІСТАНҒА", 128, LIME, edge=False, max_w=860)), W / 2, 560, .9 + .1 * back(d / .3), a)
        blit(fr, spr("h2", lambda: N.big_text("жолға дайын", 76, (255, 255, 255), edge=True, max_w=820)), W / 2, 690, 1, a * clamp((d - .12) / .15))
    a = fadeio(te, 3.82, 6.08)
    if a:
        blit(fr, spr("q0", lambda: N.label("Түркістан қаласына", 46)), W / 2, 420, 1, a)
        blit(fr, spr("q1", lambda: N.big_text("37 ҚОРАП", 150, LIME, edge=False)), W / 2, 570, .9 + .1 * back((te - 3.82) / .35), a)
        if te >= 4.70: blit(fr, spr("q2", lambda: N.tag("ЖИНАЛДЫ ✓".replace(" ✓", ""), size=54)), W / 2, 720, back((te - 4.70) / .35), a)
    a = fadeio(te, 8.06, 9.50)
    if a: blit(fr, spr("o1", lambda: N.headline("отправка", label="қазір", accent="!", size=112)), W / 2, 600, .85 + .15 * back((te - 8.06) / .38), a)
    pop_in(fr, "rain", lambda: neon_block("жаңбырға қарамай", "еңбектеніп жатыр", LIME), W / 2, 640, te, 12.20, 14.40)
    if te >= 14.70:
        d = te - 14.70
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

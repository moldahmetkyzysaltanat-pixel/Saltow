"""How to fold a prayer mat: WRONG (red X) vs RIGHT (check). No voice: the music and texts come from the
reference reel (v1) and its accents (3.80, 5.30 = X hits, 12.90 = check) drive the cut. One shot (v2), re-timed.
NEON LIME look; the on-screen texts act as subtitles."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, "/tmp/claude-0/-home-user-Saltow/ff4d6f8e-eeda-5c24-9b8f-32a0a8602af8/scratchpad/p13/work")
import build13n as R
M, B, N = R.M, R.B, R.N
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B.G = os.path.join(P, "g")
B.CLIPFPS.update({"v2": 30})
W, H, FPS = 1080, 1920, 30
clamp, eo, eio, back = B.clamp, B.eo, B.eio, M.back
blit, spr, fadeio = M.blit, M.spr, M.fadeio
LIME, RED = N.LIME, N.RED
neon_block, pop_in = R.neon_block, R.pop_in

TOTAL = 15.25                          # = length of the reference music
X1, X2, OK = 3.80, 5.30, 12.90         # music accents
# (out_a, out_b, src_a, src_b, z0, z1, dx, dy)
SHOTS = [
    (0.00, 1.30, 0.00, 1.30, 1.16, 1.08, 0, -40),     # HOOK: pink mat lands (motion from frame 1)
    (1.30, 3.80, 1.80, 4.40, 1.00, 1.07, 0, 0),       # folding it in half (the wrong way)
    (3.80, 5.30, 4.40, 6.60, 1.30, 1.36, 60, 60),     # X #1 - close on the folded mat
    (5.30, 6.80, 6.60, 9.20, 1.06, 1.00, 0, 0),       # X #2 - second fold, mat removed
    (6.80, 8.80, 9.40, 12.00, 1.12, 1.04, 0, 0),      # RIGHT: cream mat spread
    (8.80, 10.90, 12.00, 14.80, 1.26, 1.32, 0, -60),  # folding with the pattern inside (close)
    (10.90, 12.90, 14.80, 17.50, 1.04, 1.10, 0, 0),   # folding finished
    (12.90, TOTAL, 17.50, 19.90, 1.12, 1.18, -40, 40),  # result + CTA
]
PUNCH = [(X1, X1 + .4), (X2, X2 + .4), (OK, OK + .4)]

class VR:
    def __init__(self, sh):
        self.sh = sh; self.r = B.Reader("v2", max(0.0, sh[2] - .05))
    def frame(self, te):
        a, b, s0, s1, z0, z1, dx, dy = self.sh
        p = clamp((te - a) / (b - a))
        f = self.r.at(min(s0 + (s1 - s0) * p, 19.88)).astype(np.float32)
        return B.xform(f, z0 + (z1 - z0) * eio(p), dx, dy)
    def close(self): self.r.close()

from PIL import Image
def glow_icon(kind, size, color=None):
    im = N._icon(kind, size, color) if color else N._icon(kind, size)
    return N.shadow(N.glow(N.pad(im), color=color or LIME, radius=22, strength=.6), 20, 170)

def motion(fr, te):
    # HOOK - text from the first frame (as in the reference reel)
    a = fadeio(te, 0.0, 3.55, fin=.01)
    if a:
        blit(fr, spr("h0", lambda: N.label("Білесіз бе,", 60)), W / 2, 430, 1, a)
        blit(fr, spr("h1", lambda: N.big_text("жайнамазды", 92, (255, 255, 255), edge=True, max_w=840)), W / 2, 545, .9 + .1 * back(te / .3), a)
        blit(fr, spr("h2", lambda: N.big_text("қалай дұрыс", 92, (255, 255, 255), edge=True, max_w=840)), W / 2, 650, .9 + .1 * back((te - .1) / .3), a * clamp((te - .1) / .12))
        blit(fr, spr("h3", lambda: N.big_text("БҮКТЕУ КЕРЕК?", 118, LIME, edge=False, max_w=860)), W / 2, 785, .85 + .15 * back((te - .2) / .32), a * clamp((te - .2) / .12))
    # WRONG
    for t0, key in ((X1, "x1"), (X2, "x2")):
        if t0 <= te < t0 + 1.05:
            d = te - t0
            blit(fr, spr("bigx", lambda: glow_icon("bigx", 380, RED)), W / 2, 760, .6 + .4 * back(d / .28), clamp(d / .06) * (1 - clamp((d - .9) / .15)))
    a = fadeio(te, X1, 6.70)
    if a: blit(fr, spr("wr", lambda: N.tag("ДҰРЫС ЕМЕС", color="red", size=62)), W / 2, 450, back((te - X1) / .3), a)
    # RIGHT
    a = fadeio(te, 6.80, OK - .1)
    if a:
        blit(fr, spr("ok", lambda: N.tag("ДҰРЫС", size=62)), W / 2, 450, back((te - 6.80) / .3), a)
        st = 1 if te < 8.8 else 2 if te < 10.9 else 3
        s0 = (6.80, 8.80, 10.90)[st - 1]
        blit(fr, spr(("st", st), lambda: N.label(f"қадам {st} / 3", 54)), W / 2, 560, .9 + .1 * back((te - s0) / .3), a * clamp((te - s0) / .12))
    if te >= OK:
        d = te - OK
        blit(fr, spr("chk", lambda: glow_icon("check", 230)), W / 2, 520, .5 + .5 * back(d / .3), clamp(d / .06))
        blit(fr, spr("okb", lambda: N.big_text("МІНЕ, ОСЫЛАЙ!", 104, LIME, edge=False, max_w=840)), W / 2, 720, .85 + .15 * back((d - .12) / .3), clamp((d - .12) / .12))
    if te >= 13.75:
        d = te - 13.75
        blit(fr, spr("cta", lambda: N.follow_cta(line="Жазылыңыз", sub="сақтап қойыңыз · досыңызға жіберіңіз")), W / 2, 1180,
             .9 * (.92 + .08 * back(d / .35)), clamp(d / .12))

def main(out):
    import subprocess
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * .7)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2)
    grade = ((1 - .30 * np.clip(r - .3, 0, 1) ** 1.4) * (1 - .26 * np.exp(-((yy - 620) / 300) ** 2)))[..., None]
    cur, rd = None, None
    for n in range(int(round(TOTAL * FPS))):
        te = n / FPS
        i = max(k for k, sh in enumerate(SHOTS) if sh[0] <= te + 1e-6)
        if i != cur:
            if rd: rd.close()
            cur, rd = i, VR(SHOTS[i])
        fr = rd.frame(te)
        for p0, p1 in PUNCH:
            if p0 <= te < p1:
                z = 1 + .06 * (1 - eo((te - p0) / (p1 - p0)))
                fr = cv2.warpAffine(fr, cv2.getRotationMatrix2D((W / 2, H * .45), 0, z), (W, H), borderMode=cv2.BORDER_REFLECT)
        if te >= 13.75: fr = fr * (1 - .35 * eio((te - 13.75) / .3))
        fr = fr * grade
        motion(fr, te)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    rd.close(); enc.stdin.close(); enc.wait()

if __name__ == "__main__":
    main(sys.argv[1])

"""Thin satin + thick fringed prayer mats (two product lines). HOOK -> STS -> CTA.
Voiceover kept whole; only breaths, noise and long pauses removed (CUTS, frame-synced).
NEON LIME look with karaoke subtitles; footage reused with new crops / zooms for rhythm."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, "/tmp/claude-0/-home-user-Saltow/ff4d6f8e-eeda-5c24-9b8f-32a0a8602af8/scratchpad/p13/work")
import build13n as R                      # NEON helpers: neon_block, pop_in, sub_sprite
M, B, N = R.M, R.B, R.N
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B.G = os.path.join(P, "g")
B.CLIPFPS.update({f"v{i}": 60 for i in range(1, 16)}); B.CLIPFPS.update({"v4": 30000 / 1001, "v5": 30000 / 1001, "v6": 30000 / 1001})
W, H, FPS = 1080, 1920, 30
clamp, eo, eio, eexpo, back = B.clamp, B.eo, B.eio, B.eexpo, M.back
blit, spr, fadeio, ln = M.blit, M.spr, M.fadeio, M.ln
LIME = N.LIME
neon_block, pop_in = R.neon_block, R.pop_in

TOTAL = 56.9                                   # voice ends 55.28, +1.6 s CTA
CUTS = [(0.00, 0.76), (6.41, 6.73), (12.41, 12.97), (32.80, 33.36), (36.92, 37.36), (37.64, 38.94), (42.12, 42.82),
        (43.66, 44.96), (48.08, 48.64), (49.56, 50.24), (51.52, 52.44), (53.72, 54.02)]
def in_cut(t): return any(a <= t < b for a, b in CUTS)

# THICK (fringe): v1 blue · v2 light brown · v3 green · v4 boxes stack · v5 hand holds thick mats
# THIN (satin):   v6 fan of thin mats · v7/v9 pink flowers · v8/v11 light brown · v10/v12 blue · v13/v14 peach · v15 pink
# (kind, clip, a, b, s0, speed, z0, z1, dx, dy)
SHOTS = [
    ("v", "v6", 0.76, 2.66, 0.30, .80, 1.12, 1.02, 0, 0),     # HOOK: fan of thin mats
    ("v", "v13", 2.66, 4.36, 1.80, .80, 1.02, 1.10, 0, 0),    # THIN peach satin  "нәп-нәзік"
    ("v", "v12", 4.36, 5.10, 0.20, 1.0, 1.10, 1.16, 0, 0),    # thin satin  "жұқа"
    ("v", "v1", 5.10, 6.62, 0.30, .80, 1.00, 1.08, 0, 0),     # thick fringe  "қалыңдау"
    ("v", "v6", 6.62, 8.46, 2.50, .80, 1.16, 1.22, 0, 40),    # fan again (new crop)  "төрт түсі бар"
    ("v", "v12", 8.46, 9.10, 1.20, 1.0, 1.00, 1.05, 0, 0),    # BLUE
    ("v", "v11", 9.10, 10.26, 0.30, .90, 1.00, 1.06, 0, 0),   # LIGHT BROWN
    ("v", "v15", 10.26, 11.24, 0.30, .90, 1.00, 1.06, 0, 0),  # PINK
    ("v", "v14", 11.24, 13.10, 0.30, .80, 1.00, 1.08, 0, 0),  # PEACH
    ("v", "v9", 13.10, 14.50, 0.20, .80, 1.04, 1.12, 0, 0),   # thin detail
    ("v", "v7", 14.50, 16.38, 0.20, .80, 1.10, 1.02, 0, 0),   # thin detail  "алып кеткенге ыңғайлы"
    ("v", "v4", 16.38, 18.50, 0.50, .80, 1.00, 1.06, 0, 0),   # thick stack in boxes  "үш түсі бар"
    ("v", "v1", 18.50, 19.06, 3.00, 1.0, 1.10, 1.14, 0, 0),   # BLUE thick
    ("v", "v2", 19.06, 20.24, 0.50, .90, 1.00, 1.06, 0, 0),   # LIGHT BROWN thick
    ("v", "v3", 20.24, 21.22, 0.30, .90, 1.00, 1.06, 0, 0),   # GREEN thick
    ("v", "v5", 21.22, 22.62, 3.00, .80, 1.04, 1.10, 0, 0),   # hand + thick  "қалың жүреді"
    ("v", "v3", 22.62, 24.60, 4.00, .70, 1.14, 1.22, 0, -40), # green detail  "сапасы керемет"
    ("v", "v14", 24.60, 26.72, 2.60, .80, 1.06, 1.00, 0, 0),  # THIN peach  "бағасына ... жұқа"
    ("v", "v6", 26.72, 29.56, 4.20, .60, 1.02, 1.10, 0, 0),   # fan  "мега акция"
    ("v", "v8", 29.56, 31.66, 0.30, .90, 1.00, 1.06, 0, 0),   # thin  old price
    ("v", "v10", 31.66, 34.90, 0.20, .80, 1.00, 1.08, 0, 0),  # thin blue  800 ₸
    ("v", "v13", 34.90, 36.80, 0.20, .80, 1.08, 1.02, 0, 0),  # thin peach  10 дана
    ("v", "v5", 36.80, 40.10, 5.00, .80, 1.00, 1.08, 0, 0),   # thick in hand  "қалыңдау жайнамаз"
    ("v", "v2", 40.10, 42.66, 2.20, .80, 1.10, 1.16, 40, 0),  # thick brown  old price 9 500
    ("v", "v1", 42.66, 45.94, 4.50, .70, 1.02, 1.10, 0, 0),   # thick blue  7 500
    ("v", "v3", 45.94, 48.64, 2.00, .80, 1.06, 1.00, 0, 0),   # thick green  75 000
    ("v", "v4", 48.64, 51.52, 7.00, .80, 1.00, 1.08, 0, 0),   # boxes  "өте керемет ұсыныс"
    ("v", "v15", 51.52, 53.72, 2.00, .80, 1.10, 1.16, 0, 0),  # pink  "түстерін таңдап"
    ("v", "v6", 53.72, TOTAL, 0.40, .45, 1.02, 1.10, 0, 0),   # fan -> loops into the hook
]
TRANS = {2.66: ("whip_l", .26), 13.10: ("zoom", .30), 16.38: ("whip_r", .26), 24.60: ("dissolve", .32),
         29.56: ("slide_up", .30), 36.80: ("zoom", .30), 45.94: ("dissolve", .30)}
PUNCH = [(3.08, 4.36), (11.26, 12.41), (23.44, 24.60), (28.32, 29.56), (33.96, 34.90), (47.12, 48.08), (54.72, 55.30)]

class VR:
    def __init__(self, sh, t0):
        self.sh = sh; self.r = B.Reader(sh[1], max(0.0, sh[4] + (t0 - sh[2]) * sh[5] - .05))
    def frame(self, te):
        _, clip, a, b, s0, sp, z0, z1, dx, dy = self.sh
        f = self.r.at(max(0.0, s0 + (te - a) * sp)).astype(np.float32)
        p = eio(clamp((te - a) / (b - a)))
        return B.xform(f, z0 + (z1 - z0) * p, dx, dy)
    def close(self): self.r.close()

WORDS = [("Ханшайымдарымыздың", 0.84), ("көңілін", 1.60), ("алған", 1.88), ("сондай", 2.12), ("нәп-нәзік", 2.66),
         ("жайнамаздарымыз", 3.40), ("бар.", 4.18), ("Біреуі", 4.38), ("жұқа,", 4.62), ("екіншісі", 5.10),
         ("қалыңдау.", 5.80), ("Жұқаның", 6.68), ("бізде", 7.28), ("төрт түсі", 7.54), ("бар:", 8.30),
         ("көгілдір,", 8.48), ("ашық қоңыр,", 9.12), ("розовый", 10.28), ("және", 11.00), ("персик түстес.", 11.26),
         ("Бұл", 13.00), ("жұқа", 13.34), ("жайнамаздарды", 13.50), ("сіз", 14.26), ("өзіңізбен", 14.54),
         ("алып", 14.98), ("кеткенге", 15.20), ("өте", 15.58), ("ыңғайлы.", 15.88), ("Ал", 16.38), ("қалың", 16.84),
         ("жайнамаздың", 17.16), ("үш", 17.82), ("түсі", 18.02), ("бар:", 18.22), ("көгілдір,", 18.56),
         ("ашық қоңыр", 19.10), ("және", 20.06), ("жасыл", 20.28), ("түстер.", 20.74), ("Бұл", 21.24),
         ("қалың", 21.76), ("жүреді,", 22.18), ("сапасы", 22.62), ("да", 23.28), ("өте", 23.44), ("керемет.", 23.66),
         ("Ал", 24.64), ("енді", 25.20), ("бағасына", 25.52), ("келетін", 25.88), ("болсақ,", 26.26), ("жұқа", 26.72),
         ("жайнамаздарға", 27.28), ("мега", 28.32), ("акция", 28.88), ("болып жатыр.", 29.10),
         ("Екі жарымнан,", 29.58), ("үш жарымнан", 30.10), ("сатылған", 30.48), ("жайнамаздар", 30.88),
         ("олар.", 31.40), ("Қазіргі", 31.68), ("таңда", 32.30), ("бар", 32.66), ("болғаны", 33.40), ("800", 33.96),
         ("теңге,", 34.46), ("он", 34.92), ("данасын", 35.00), ("8 000", 35.46), ("теңгеге", 36.02), ("алып", 36.38),
         ("кетесіз.", 36.54), ("Ал", 37.38), ("қалыңдау", 38.96), ("жайнамаз,", 39.46), ("олар", 40.12),
         ("бізде", 40.36), ("тоғыз жарымнан", 40.70), ("сатылған.", 41.50), ("Қазіргі", 42.86), ("таңда", 43.16),
         ("жеті жарымнан", 44.96), ("алып", 45.58), ("кетесіз,", 45.94), ("он", 46.44), ("данасын", 46.64),
         ("75 000", 47.12), ("теңге.", 47.54), ("Өте", 48.64), ("керемет", 48.90), ("ұсыныс", 50.26),
         ("сіздерге,", 50.58), ("келіп", 51.14), ("түстерін", 52.44), ("таңдап", 53.28), ("алып", 54.02),
         ("кетсеңіз", 54.20), ("болады.", 54.72)]
SUB_END = 55.35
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
            blit(fr, spr(("s15", pi, act), lambda: sub_sprite(pg, act)), W / 2, 1420, 1.0 + .03 * (1 - eo((te - pg[act][1]) / .15)), 1)

THIN = [("көгілдір", 8.48, (172, 200, 226)), ("ашық қоңыр", 9.12, (206, 182, 150)), ("розовый", 10.28, (228, 172, 182)), ("персик", 11.26, (242, 192, 160))]
THICK = [("көгілдір", 18.56, (165, 200, 215)), ("ашық қоңыр", 19.10, (200, 180, 150)), ("жасыл", 20.28, (148, 172, 138))]

def dots(fr, te, cols, a, t_end, key):
    for j, (nm, t0, col) in enumerate(cols):
        x = W / 2 + (j - (len(cols) - 1) / 2) * 170; d = te - t0
        if d < 0: cv2.circle(fr, (int(x), 470), 36, (235, 235, 235), 2, cv2.LINE_AA); continue
        nxt = cols[j + 1][1] if j + 1 < len(cols) else t_end
        active = t0 <= te < nxt
        r = int((46 if active else 36) * (.6 + .4 * back(d / .3)))
        cv2.circle(fr, (int(x), 470), r + 5, (255, 255, 255), -1, cv2.LINE_AA)
        cv2.circle(fr, (int(x), 470), r, col[::-1], -1, cv2.LINE_AA)
        if active: blit(fr, spr((key, nm), lambda nm=nm: N.tag(nm.upper(), size=48)), W / 2, 610, back(d / .3), a)

def counter(v0, v1, te, t0, step=100):
    p = eexpo(clamp((te - t0) / .6)) if te >= t0 else 0; p = 1 if p > .96 else p
    return f"{int(round((v0 + (v1 - v0) * p) / step) * step):,}".replace(",", " ") + " ₸"

def motion(fr, te):
    # HOOK (from the first frame)
    a = fadeio(te, 0.76, 2.60, fin=.01)
    if a:
        d = te - .76
        blit(fr, spr("h0", lambda: N.label("жұқа · қалыңдау", 46)), W / 2, 420, 1, a)
        blit(fr, spr("h1", lambda: N.big_text("НӘП-НӘЗІК", 140, LIME, edge=False, max_w=820)), W / 2, 560, .9 + .1 * back(d / .3), a)
        blit(fr, spr("h2", lambda: N.big_text("жайнамаздар", 80, (255, 255, 255), edge=True, max_w=820)), W / 2, 690, 1, a * clamp((d - .12) / .15))
        blit(fr, spr("h3", lambda: N.tag("800 ₸-ден", size=58)), W / 2, 830, back((d - .35) / .35), a * clamp((d - .35) / .1))
    # two product lines
    a = fadeio(te, 4.62, 6.60)
    if a:
        blit(fr, spr("p1", lambda: N.tag("1 · ЖҰҚА", size=60)), W / 2, 560, back((te - 4.62) / .35), a)
        if te >= 5.80: blit(fr, spr("p2", lambda: N.tag("2 · ҚАЛЫҢДАУ", size=60)), W / 2, 690, back((te - 5.80) / .35), a)
    # thin: 4 colours
    a = fadeio(te, 6.74, 12.40)
    if a:
        blit(fr, spr("l4", lambda: N.label("жұқа · 4 түс", 46)), W / 2, 340, 1, a)
        dots(fr, te, THIN, a, 12.41, "tn")
    pop_in(fr, "easy", lambda: neon_block("алып кеткенге", "өте ыңғайлы", LIME), W / 2, 700, te, 14.98, 16.34)
    # thick: 3 colours
    a = fadeio(te, 16.84, 21.20)
    if a:
        blit(fr, spr("l3", lambda: N.label("қалың · 3 түс", 46)), W / 2, 340, 1, a)
        dots(fr, te, THICK, a, 21.2, "tk")
    a = fadeio(te, 21.76, 23.40)
    if a: blit(fr, spr("qal", lambda: N.tag("ҚАЛЫҢ", size=60)), W / 2, 620, back((te - 21.76) / .35), a)
    pop_in(fr, "qual", lambda: neon_block("сапасы да", "өте керемет", LIME), W / 2, 700, te, 23.44, 24.56)
    # price — thin
    a = fadeio(te, 28.32, 29.50)
    if a: blit(fr, spr("mega", lambda: N.headline("мега акция", label="жұқа жайнамаздарға", accent="!", size=104)), W / 2, 640, .85 + .15 * back((te - 28.32) / .38), a)
    a = fadeio(te, 29.58, 33.90)
    if a:
        blit(fr, spr("lbo", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old1", lambda: N.stat_card("Жұқа", "· бұрын", "2 500–3 500 ₸", "play")), W / 2, 520 + 50 * (1 - eo((te - 29.58) / .4)), 1, a)
        if te >= 32.30:
            ln(fr, (W / 2 - 140, 545), (W / 2 + 330, 528), eo((te - 32.30) / .35), 8, a, (232, 52, 66))
            blit(fr, spr("disc", lambda: N.tag("ЖЕҢІЛДІК", size=50)), W / 2, 720, back((te - 32.30) / .35), a)
    a = fadeio(te, 33.96, 34.88)
    if a:
        blit(fr, spr("lbn", lambda: N.label("бар болғаны", 46)), W / 2, 330, 1, a)
        txt = counter(3500, 800, te, 33.96)
        blit(fr, spr(("n1", txt), lambda: N.wallet_card("жұқа", "KZT", txt, cross=False)), W / 2, 560, 1, a)
        if te >= 34.46: blit(fr, spr("one", lambda: N.tag("1 ДАНА", size=52)), W / 2, 810, back((te - 34.46) / .35), a)
    a = fadeio(te, 34.92, 36.84)
    if a:
        blit(fr, spr("opt", lambda: N.label("оптом", 46)), W / 2, 330, 1, a)
        blit(fr, spr("s10a", lambda: N.stat_card("Жұқа", "· 800 ₸", "10 дана", "play")), W / 2, 520 + 50 * (1 - eo((te - 34.92) / .4)), 1, a)
        if te >= 35.46:
            txt = counter(0, 8000, te, 35.46, 100)
            blit(fr, spr(("w8", txt), lambda: N.big_text(txt, 150, LIME, edge=False)), W / 2, 790, .9 + .1 * back((te - 35.46) / .35), a * clamp((te - 35.46) / .1))
    # price — thick
    a = fadeio(te, 38.96, 40.66)
    if a: blit(fr, spr("thk", lambda: N.headline("қалыңдау", label="ал", size=120)), W / 2, 620, .85 + .15 * back((te - 38.96) / .38), a)
    a = fadeio(te, 40.70, 44.94)
    if a:
        blit(fr, spr("lbo2", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old2", lambda: N.stat_card("Қалың", "· бұрын", "9 500 ₸", "play")), W / 2, 520 + 50 * (1 - eo((te - 40.70) / .4)), 1, a)
        if te >= 42.86:
            ln(fr, (W / 2 - 140, 545), (W / 2 + 260, 528), eo((te - 42.86) / .35), 8, a, (232, 52, 66))
            blit(fr, spr("disc2", lambda: N.tag("ЖЕҢІЛДІК", size=50)), W / 2, 720, back((te - 42.86) / .35), a)
    a = fadeio(te, 44.96, 46.40)
    if a:
        blit(fr, spr("lbn2", lambda: N.label("қазір", 46)), W / 2, 330, 1, a)
        txt = counter(9500, 7500, te, 44.96)
        blit(fr, spr(("n2", txt), lambda: N.wallet_card("қалың", "KZT", txt, cross=False)), W / 2, 560, 1, a)
        if te >= 45.58: blit(fr, spr("one2", lambda: N.tag("1 ДАНА", size=52)), W / 2, 810, back((te - 45.58) / .35), a)
    a = fadeio(te, 46.44, 48.06)
    if a:
        blit(fr, spr("opt2", lambda: N.label("оптом", 46)), W / 2, 330, 1, a)
        blit(fr, spr("s10b", lambda: N.stat_card("Қалың", "· 7 500 ₸", "10 дана", "play")), W / 2, 520 + 50 * (1 - eo((te - 46.44) / .4)), 1, a)
        if te >= 47.12:
            txt = counter(0, 75000, te, 47.12, 500)
            blit(fr, spr(("w75", txt), lambda: N.big_text(txt, 150, LIME, edge=False)), W / 2, 790, .9 + .1 * back((te - 47.12) / .35), a * clamp((te - 47.12) / .1))
    pop_in(fr, "offer", lambda: neon_block("өте керемет", "ұсыныс", LIME), W / 2, 700, te, 48.66, 51.10)
    pop_in(fr, "pick", lambda: neon_block("келіп", "түсін таңдаңыз"), W / 2, 700, te, 52.46, 55.20)
    # CTA end card
    if te >= 55.30:
        d = te - 55.30
        fr *= 1 - .55 * eio(d / .35)
        blit(fr, spr("e0", lambda: N.label("нәп-нәзік жайнамаздар", 46)), W / 2, 400, 1, clamp(d / .15))
        blit(fr, spr("e1", lambda: N.tag("ЖҰҚА · 800 ₸", size=60)), W / 2, 540, back(d / .3), clamp(d / .1))
        blit(fr, spr("e2", lambda: N.tag("ҚАЛЫҢ · 7 500 ₸", size=60)), W / 2, 670, back((d - .12) / .3), clamp((d - .12) / .1))
        blit(fr, spr("e3", lambda: N.follow_cta(line="Жазылыңыз", sub="келіп таңдаңыз · директке жазыңыз")), W / 2, 960, .9 * (.92 + .08 * back((d - .3) / .35)), clamp((d - .3) / .12))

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
        act = [i for i, sh in enumerate(SHOTS)
               if sh[2] - TRANS.get(sh[2], ("cut", 0))[1] / 2 <= te < sh[3] + TRANS.get(sh[3], ("cut", 0))[1] / 2]
        if not act: act = [min(range(len(SHOTS)), key=lambda i: abs(SHOTS[i][2] - te))]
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

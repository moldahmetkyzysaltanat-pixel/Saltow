"""Thin satin + thick fringed prayer mats, NEW voiceover with updated prices (p16). HOOK -> STS -> CTA.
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

TOTAL = 58.1                                   # voice ends 56.45, +1.6 s CTA
CUTS = [(0.00, 0.56), (9.86, 10.28), (17.46, 18.74), (21.60, 22.00), (24.56, 25.28), (27.04, 27.60), (29.32, 30.36),
        (35.80, 36.48), (40.66, 41.40), (44.60, 45.50), (47.50, 48.86), (52.46, 53.62)]
def in_cut(t): return any(a <= t < b for a, b in CUTS)

# THICK (fringe): v1 blue · v2 light brown · v3 light green · v4 boxes stack · v5 hand holds thick mats
# THIN (satin):   v6 fan · v7/v9 pink flowers · v8/v11 light brown · v10/v12 blue · v13/v14 light pink · v15 pink
# (kind, clip, a, b, s0, speed, z0, z1, dx, dy)
SHOTS = [
    ("v", "v6", 0.56, 2.38, 0.30, .80, 1.12, 1.02, 0, 0),     # HOOK: fan of thin mats
    ("v", "v13", 2.38, 4.08, 1.80, .80, 1.02, 1.10, 0, 0),    # THIN  "нәп-нәзік жайнамаздарымыз"
    ("v", "v12", 4.08, 4.68, 0.20, 1.0, 1.10, 1.16, 0, 0),    # THIN  "бірі жұқа"
    ("v", "v1", 4.68, 5.92, 0.30, .80, 1.00, 1.08, 0, 0),     # THICK "екіншісі қалыңдау"
    ("v", "v6", 5.92, 7.82, 2.50, .80, 1.16, 1.22, 0, 40),    # THIN fan  "төрт түрі бар"
    ("v", "v11", 7.82, 8.62, 0.30, .90, 1.00, 1.05, 0, 0),    # light brown
    ("v", "v15", 8.62, 9.24, 0.30, .90, 1.00, 1.05, 0, 0),    # pink
    ("v", "v12", 9.24, 10.46, 1.20, 1.0, 1.00, 1.05, 0, 0),   # blue
    ("v", "v14", 10.46, 12.40, 0.30, .80, 1.00, 1.08, 0, 0),  # light pink
    ("v", "v9", 12.40, 14.80, 0.20, .80, 1.04, 1.12, 0, 0),   # THIN detail  "өзіңізбен бірге"
    ("v", "v7", 14.80, 17.46, 0.20, .70, 1.10, 1.02, 0, 0),   # THIN detail  "алып кетуге ыңғайлы"
    ("v", "v4", 18.74, 20.76, 0.50, .80, 1.00, 1.06, 0, 0),   # THICK boxes  "үш түрі бар"
    ("v", "v1", 20.76, 22.00, 3.00, 1.0, 1.10, 1.14, 0, 0),   # blue thick
    ("v", "v2", 22.00, 22.92, 0.50, .90, 1.00, 1.06, 0, 0),   # light brown thick
    ("v", "v3", 22.92, 24.56, 0.30, .90, 1.00, 1.06, 0, 0),   # light green thick
    ("v", "v5", 25.28, 27.04, 3.00, .80, 1.04, 1.10, 0, 0),   # THICK in hand  "өте жылы, әдемі"
    ("v", "v3", 27.60, 29.32, 4.00, .70, 1.14, 1.22, 0, -40), # THICK detail  "ыңғайлы"
    ("v", "v14", 30.36, 32.14, 2.60, .80, 1.06, 1.00, 0, 0),  # THIN  "бағаларына ... жұқа"
    ("v", "v6", 32.14, 34.64, 4.20, .60, 1.02, 1.10, 0, 0),   # THIN fan  "мега акция"
    ("v", "v8", 34.64, 35.80, 0.30, .90, 1.00, 1.06, 0, 0),   # THIN  old price
    ("v", "v10", 36.48, 38.42, 0.20, .80, 1.00, 1.08, 0, 0),  # THIN blue  1 000 ₸
    ("v", "v13", 38.42, 40.66, 0.20, .70, 1.08, 1.02, 0, 0),  # THIN  10 дана
    ("v", "v5", 41.40, 43.56, 5.00, .80, 1.00, 1.08, 0, 0),   # THICK in hand  "ал қалың"
    ("v", "v2", 43.56, 44.60, 2.20, .80, 1.10, 1.16, 40, 0),  # THICK  old price
    ("v", "v1", 45.50, 47.50, 4.50, .70, 1.02, 1.10, 0, 0),   # THICK blue  "қазіргі бағасы"
    ("v", "v2", 48.86, 50.18, 3.60, .80, 1.12, 1.04, 0, 0),   # THICK  7 500
    ("v", "v3", 50.18, 52.46, 2.00, .80, 1.06, 1.00, 0, 0),   # THICK  75 000
    ("v", "v4", 53.62, 55.44, 7.00, .80, 1.00, 1.08, 0, 0),   # boxes  "өте керемет ұсыныс"
    ("v", "v6", 55.44, TOTAL, 0.40, .45, 1.02, 1.10, 0, 0),   # fan -> loops into the hook
]
TRANS = {2.38: ("whip_l", .26), 12.40: ("zoom", .30), 32.14: ("dissolve", .30), 34.64: ("slide_up", .30),
         38.42: ("zoom", .30), 43.56: ("dissolve", .30), 50.18: ("dissolve", .30)}
PUNCH = [(2.88, 4.08), (16.40, 17.46), (23.58, 24.56), (33.46, 34.64), (37.08, 38.42), (39.80, 40.66), (51.20, 52.46), (55.88, 56.50)]

class VR:
    def __init__(self, sh, t0):
        self.sh = sh; self.r = B.Reader(sh[1], max(0.0, sh[4] + (t0 - sh[2]) * sh[5] - .05))
    def frame(self, te):
        _, clip, a, b, s0, sp, z0, z1, dx, dy = self.sh
        f = self.r.at(max(0.0, s0 + (te - a) * sp)).astype(np.float32)
        p = eio(clamp((te - a) / (b - a)))
        return B.xform(f, z0 + (z1 - z0) * p, dx, dy)
    def close(self): self.r.close()

WORDS = [("Ханшайымдарымыздың", 0.64), ("көңілін", 1.36), ("алған", 1.56), ("осындай", 1.82), ("нәп-нәзік", 2.38),
         ("жайнамаздарымыз", 2.88), ("бар.", 3.86), ("Бірі", 4.08), ("жұқа,", 4.26), ("екіншісі", 4.68),
         ("қалыңдау.", 5.34), ("Жұқа", 5.92), ("жайнамаздың", 6.52), ("төрт түрі", 7.16), ("бар:", 7.62),
         ("ашық қоңыр,", 7.82), ("қызғылт,", 8.62), ("көгілдір", 9.24), ("және", 10.30), ("ашық", 10.46),
         ("қызғылт", 11.14), ("түстері.", 11.66), ("Бұл", 12.48), ("жұқа", 12.84), ("жайнамаздарды", 13.02),
         ("өзіңізбен", 13.76), ("бірге,", 14.38), ("қалаған", 14.80), ("жерге", 15.24), ("алып", 15.70),
         ("кетуге", 15.96), ("өте", 16.40), ("ыңғайлы.", 16.72), ("Ал", 18.76), ("қалың", 18.98),
         ("жайнамаздың", 19.30), ("үш түрі", 19.94), ("бар:", 20.54), ("көгілдір,", 20.76), ("ашық қоңыр", 22.00),
         ("және", 22.76), ("ашық жасыл", 22.92), ("түстері.", 24.06), ("Бұл", 25.30), ("жайнамаздар", 25.44),
         ("өте", 26.08), ("жылы,", 26.28), ("әдемі", 26.88), ("және", 27.62), ("ыңғайлы.", 28.38),
         ("Бағаларына", 30.38), ("келетін", 30.84), ("болсақ,", 31.30), ("қазір", 31.74), ("жұқа", 32.14),
         ("жайнамаздарға", 32.66), ("мега", 33.46), ("акция", 33.82), ("болып жатыр,", 34.12), ("жарымнан", 34.64),
         ("сатылған.", 35.08), ("Қазіргі таңда", 36.50), ("мың", 37.08), ("теңгеге", 37.36), ("аласыз,", 37.78),
         ("10", 38.42), ("данасы", 38.50), ("бар", 39.10), ("болғаны", 39.40), ("10 мың", 39.80), ("теңге.", 40.20),
         ("Ал", 41.46), ("қалың", 41.60), ("жайнамаздарды", 41.88), ("біз", 42.66), ("тоғыз жарымнан", 42.98),
         ("сатқан", 43.56), ("болатынбыз.", 43.94), ("Қазіргі", 45.52), ("бағасы", 45.88), ("қазіргі таңда", 46.40),
         ("бар", 47.26), ("болғаны", 48.88), ("7 жарым", 49.32), ("теңге.", 49.70), ("10", 50.18), ("данасы", 50.74),
         ("75 мың", 51.20), ("теңге.", 51.80), ("Өте", 53.64), ("керемет", 53.80), ("ұсыныс,", 54.28),
         ("алып", 54.82), ("үлгеріп", 55.44), ("қалыңыз!", 55.88)]
SUB_END = 56.55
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
            blit(fr, spr(("s16", pi, act), lambda: sub_sprite(pg, act)), W / 2, 1420, 1.0 + .03 * (1 - eo((te - pg[act][1]) / .15)), 1)

THIN = [("ашық қоңыр", 7.82, (206, 182, 150)), ("қызғылт", 8.62, (226, 160, 175)), ("көгілдір", 9.24, (172, 200, 226)), ("ашық қызғылт", 10.46, (240, 202, 196))]
THICK = [("көгілдір", 20.76, (165, 200, 215)), ("ашық қоңыр", 22.00, (200, 180, 150)), ("ашық жасыл", 22.92, (172, 196, 160))]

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
    a = fadeio(te, 0.56, 2.34, fin=.01)
    if a:
        d = te - .56
        blit(fr, spr("h0", lambda: N.label("жұқа · қалыңдау", 46)), W / 2, 420, 1, a)
        blit(fr, spr("h1", lambda: N.big_text("НӘП-НӘЗІК", 140, LIME, edge=False, max_w=820)), W / 2, 560, .9 + .1 * back(d / .3), a)
        blit(fr, spr("h2", lambda: N.big_text("жайнамаздар", 80, (255, 255, 255), edge=True, max_w=820)), W / 2, 690, 1, a * clamp((d - .12) / .15))
        blit(fr, spr("h3", lambda: N.tag("1 000 ₸-ден", size=58)), W / 2, 830, back((d - .35) / .35), a * clamp((d - .35) / .1))
    a = fadeio(te, 4.26, 5.90)
    if a:
        blit(fr, spr("p1", lambda: N.tag("1 · ЖҰҚА", size=60)), W / 2, 560, back((te - 4.26) / .35), a)
        if te >= 5.34: blit(fr, spr("p2", lambda: N.tag("2 · ҚАЛЫҢДАУ", size=60)), W / 2, 690, back((te - 5.34) / .35), a)
    a = fadeio(te, 5.96, 12.36)
    if a:
        blit(fr, spr("l4", lambda: N.label("жұқа · 4 түс", 46)), W / 2, 340, 1, a)
        dots(fr, te, THIN, a, 12.4, "tn")
    pop_in(fr, "easy", lambda: neon_block("қалаған жерге", "алып кетуге ыңғайлы", LIME), W / 2, 700, te, 15.24, 17.40)
    a = fadeio(te, 18.98, 24.52)
    if a:
        blit(fr, spr("l3", lambda: N.label("қалың · 3 түс", 46)), W / 2, 340, 1, a)
        dots(fr, te, THICK, a, 24.56, "tk")
    a = fadeio(te, 26.28, 29.28)
    if a:
        for j, (txt, t0) in enumerate((("өте жылы", 26.28), ("әдемі", 26.88), ("ыңғайлы", 28.38))):
            if te >= t0:
                blit(fr, spr(("ck", j), lambda txt=txt: N.check_row(txt, True)), W / 2 + 80 * (1 - eo((te - t0) / .3)), 520 + j * 110, 1, a * clamp((te - t0) / .12))
    # price — thin
    a = fadeio(te, 33.46, 34.60)
    if a: blit(fr, spr("mega", lambda: N.headline("мега акция", label="жұқа жайнамаздарға", accent="!", size=104)), W / 2, 640, .85 + .15 * back((te - 33.46) / .38), a)
    a = fadeio(te, 34.64, 37.04)
    if a:
        blit(fr, spr("lbo", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old1", lambda: N.stat_card("Жұқа", "· бұрын", "3 500 ₸", "play")), W / 2, 520 + 50 * (1 - eo((te - 34.64) / .4)), 1, a)
        if te >= 36.50:
            ln(fr, (W / 2 - 140, 545), (W / 2 + 260, 528), eo((te - 36.50) / .35), 8, a, (232, 52, 66))
            blit(fr, spr("disc", lambda: N.tag("ЖЕҢІЛДІК", size=50)), W / 2, 720, back((te - 36.50) / .35), a)
    a = fadeio(te, 37.08, 38.40)
    if a:
        blit(fr, spr("lbn", lambda: N.label("қазір", 46)), W / 2, 330, 1, a)
        txt = counter(3500, 1000, te, 37.08)
        blit(fr, spr(("n1", txt), lambda: N.wallet_card("жұқа", "KZT", txt, cross=False)), W / 2, 560, 1, a)
        if te >= 37.78: blit(fr, spr("one", lambda: N.tag("1 ДАНА", size=52)), W / 2, 810, back((te - 37.78) / .35), a)
    a = fadeio(te, 38.42, 40.62)
    if a:
        blit(fr, spr("opt", lambda: N.label("оптом", 46)), W / 2, 330, 1, a)
        blit(fr, spr("s10a", lambda: N.stat_card("Жұқа", "· 1 000 ₸", "10 дана", "play")), W / 2, 520 + 50 * (1 - eo((te - 38.42) / .4)), 1, a)
        if te >= 39.80:
            txt = counter(0, 10000, te, 39.80, 100)
            blit(fr, spr(("w10", txt), lambda: N.big_text(txt, 150, LIME, edge=False)), W / 2, 790, .9 + .1 * back((te - 39.80) / .35), a * clamp((te - 39.80) / .1))
    # price — thick
    a = fadeio(te, 41.60, 42.94)
    if a: blit(fr, spr("thk", lambda: N.headline("қалың", label="ал", size=130)), W / 2, 620, .85 + .15 * back((te - 41.60) / .38), a)
    a = fadeio(te, 42.98, 46.38)
    if a:
        blit(fr, spr("lbo2", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old2", lambda: N.stat_card("Қалың", "· бұрын", "9 500 ₸", "play")), W / 2, 520 + 50 * (1 - eo((te - 42.98) / .4)), 1, a)
        if te >= 45.52:
            ln(fr, (W / 2 - 140, 545), (W / 2 + 260, 528), eo((te - 45.52) / .35), 8, a, (232, 52, 66))
            blit(fr, spr("disc2", lambda: N.tag("ЖЕҢІЛДІК", size=50)), W / 2, 720, back((te - 45.52) / .35), a)
    a = fadeio(te, 46.40, 50.14)
    if a:
        blit(fr, spr("lbn2", lambda: N.label("бар болғаны", 46)), W / 2, 330, 1, a)
        txt = counter(9500, 7500, te, 49.32)
        blit(fr, spr(("n2", txt), lambda: N.wallet_card("қалың", "KZT", txt, cross=False)), W / 2, 560, 1, a)
        if te >= 49.70: blit(fr, spr("one2", lambda: N.tag("1 ДАНА", size=52)), W / 2, 810, back((te - 49.70) / .35), a)
    a = fadeio(te, 50.18, 52.42)
    if a:
        blit(fr, spr("opt2", lambda: N.label("оптом", 46)), W / 2, 330, 1, a)
        blit(fr, spr("s10b", lambda: N.stat_card("Қалың", "· 7 500 ₸", "10 дана", "play")), W / 2, 520 + 50 * (1 - eo((te - 50.18) / .4)), 1, a)
        if te >= 51.20:
            txt = counter(0, 75000, te, 51.20, 500)
            blit(fr, spr(("w75", txt), lambda: N.big_text(txt, 150, LIME, edge=False)), W / 2, 790, .9 + .1 * back((te - 51.20) / .35), a * clamp((te - 51.20) / .1))
    pop_in(fr, "offer", lambda: neon_block("өте керемет", "ұсыныс", LIME), W / 2, 700, te, 53.66, 54.80)
    pop_in(fr, "hurry", lambda: neon_block("алып", "үлгеріп қалыңыз!", LIME), W / 2, 700, te, 54.82, 56.45)
    # CTA end card
    if te >= 56.50:
        d = te - 56.50
        fr *= 1 - .55 * eio(d / .35)
        blit(fr, spr("e0", lambda: N.label("нәп-нәзік жайнамаздар", 46)), W / 2, 400, 1, clamp(d / .15))
        blit(fr, spr("e1", lambda: N.tag("ЖҰҚА · 1 000 ₸", size=60)), W / 2, 540, back(d / .3), clamp(d / .1))
        blit(fr, spr("e2", lambda: N.tag("ҚАЛЫҢ · 7 500 ₸", size=60)), W / 2, 670, back((d - .12) / .3), clamp((d - .12) / .1))
        blit(fr, spr("e3", lambda: N.follow_cta(line="Жазылыңыз", sub="алып үлгеріңіз · директке жазыңыз")), W / 2, 960, .9 * (.92 + .08 * back((d - .3) / .35)), clamp((d - .3) / .12))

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

"""Embossed velvet prayer mats (white / rose / bordo, leather back). HOOK -> STS -> CTA.
Voiceover kept whole; only breaths, noises and long pauses removed (CUTS, frame-synced).
NEON LIME look (user's favourite) with karaoke subtitles; footage reused with new crops for rhythm."""
import os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, "/tmp/claude-0/-home-user-Saltow/ff4d6f8e-eeda-5c24-9b8f-32a0a8602af8/scratchpad/p13/work")
import build13n as R                      # NEON helpers from the Rauda reel: neon_block, pop_in, sub_sprite
M, B, N, GX = R.M, R.B, R.N, R.GX
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B.G = os.path.join(P, "g")
B.CLIPFPS.update({f"v{i}": 60 for i in range(1, 5)})
W, H, FPS = 1080, 1920, 30
clamp, eo, eio, eexpo, back = B.clamp, B.eo, B.eio, B.eexpo, M.back
blit, spr, fadeio, ln = M.blit, M.spr, M.fadeio, M.ln
LIME = N.LIME
neon_block, pop_in = R.neon_block, R.pop_in

TOTAL = 37.4                                   # voice ends 35.8, +1.6 s CTA
CUTS = [(0.00, 1.00), (6.06, 6.52), (7.26, 8.22), (13.50, 14.26), (22.38, 23.22), (24.80, 25.30), (33.12, 33.38)]
def in_cut(t): return any(a <= t < b for a, b in CUTS)

# v1 white (border detail) · v2 rose · v3 bordo · v4: bordo 0-1.5, flip 1.5-2.1, rose 2-6, white 6-7.6, leather back 7.8-11.3
# (kind, clip, a, b, s0, speed, z0, z1, dx, dy)   dx/dy = crop offset (px) for reused footage
SHOTS = [
    ("v", "v4", 1.00, 2.75, 1.00, .60, 1.14, 1.04, 0, 0),      # HOOK: hand flips the white mat over bordo
    ("v", "v1", 2.75, 4.70, 0.20, .80, 1.04, 1.12, 0, 0),      # DETAIL white border  "өте нәзік"
    ("v", "v2", 4.70, 7.26, 0.10, .70, 1.06, 1.16, 0, 0),      # CLOSE rose velvet   "жұп-жұмсақ жайнамаз"
    ("v", "v4", 8.22, 9.38, 6.20, .80, 1.10, 1.04, 0, 0),      # MEDIUM white embossing  "баспа"
    ("v", "v3", 9.38, 11.94, 0.20, .80, 1.00, 1.06, 0, 0),     # MEDIUM bordo — size lines
    ("v", "v4", 11.94, 14.26, 7.90, .80, 1.04, 1.10, 0, 0),    # REVEAL leather back  "арты кожалы"
    ("v", "v4", 14.26, 16.62, 9.80, .60, 1.18, 1.26, -60, 40), # CLOSE leather + fringe  "суға, асфальтқа"
    ("v", "v4", 16.62, 17.56, 3.00, 1.0, 1.22, 1.30, 80, 0),   # quick rose detail (new crop)
    ("v", "v4", 17.56, 19.18, 0.20, .80, 1.00, 1.06, 0, 0),    # bordo  "түстерінен бізде"
    ("v", "v3", 19.18, 20.04, 2.20, .90, 1.16, 1.22, 0, -60),  # BORDO  "бордовый"
    ("v", "v2", 20.04, 21.00, 1.00, .90, 1.00, 1.06, 0, 0),    # ROSE   "розовый"
    ("v", "v1", 21.00, 22.38, 1.60, .90, 1.00, 1.06, 0, 0),    # WHITE  "ақ түрі"
    ("v", "v4", 23.22, 25.30, 3.20, .50, 1.02, 1.12, 0, 0),    # slow-mo rose  "қараңызшы қандай әдемі"
    ("v", "v3", 25.30, 27.62, 2.50, .70, 1.10, 1.02, 0, 0),    # bordo  old price
    ("v", "v1", 27.62, 29.46, 0.25, .80, 1.20, 1.10, 60, 0),   # white detail  "жеңілдікпен"
    ("v", "v4", 29.46, 31.78, 2.10, .80, 1.04, 1.12, 0, 0),    # rose  6 000 ₸
    ("v", "v2", 31.78, 34.08, 0.20, .90, 1.14, 1.04, 0, 0),    # rose close  10 дана
    ("v", "v4", 34.08, TOTAL, 0.20, .42, 1.00, 1.08, 0, 0),    # bordo -> loops into the hook flip
]
TRANS = {2.75: ("whip_l", .26), 9.38: ("dissolve", .30), 11.94: ("zoom", .30), 17.56: ("whip_r", .26),
         27.62: ("dissolve", .30), 31.78: ("zoom", .30), 34.08: ("dissolve", .35)}
PUNCH = [(5.10, 7.26), (15.30, 16.62), (24.30, 24.80), (30.64, 31.78), (33.38, 34.08)]

class VR:
    def __init__(self, sh, t0):
        self.sh = sh; self.r = B.Reader(sh[1], max(0.0, sh[4] + (t0 - sh[2]) * sh[5] - .05))
    def frame(self, te):
        _, clip, a, b, s0, sp, z0, z1, dx, dy = self.sh
        f = self.r.at(max(0.0, s0 + (te - a) * sp)).astype(np.float32)
        p = eio(clamp((te - a) / (b - a)))
        return B.xform(f, z0 + (z1 - z0) * p, dx, dy)
    def close(self): self.r.close()

# ---- subtitles (spoken words, original timeline)
WORDS = [("Кезекті", 1.08), ("өте", 1.64), ("әдемі,", 2.10), ("өте", 3.16), ("нәзік,", 3.70), ("сондай", 4.70),
         ("жұп-жұмсақ", 5.10), ("жайнамаз.", 5.96), ("Түркиялық", 8.28), ("баспа,", 8.76), ("өлшемі", 9.38),
         ("120×80,", 10.50), ("арты", 11.94), ("кожалы,", 12.72), ("суға,", 14.30), ("асфальтқа", 14.72),
         ("өте", 15.30), ("таптырмас", 15.72), ("жайнамаздар.", 16.62), ("Бұл", 17.56), ("жерде", 17.86),
         ("түстерінен", 18.18), ("бізде", 18.86), ("бордовый", 19.18), ("бар,", 19.70), ("розовый", 20.04),
         ("бар,", 20.70), ("және", 21.00), ("ақ түрі де", 21.36), ("бар.", 22.08), ("Қараңызшы,", 23.38),
         ("қандай", 23.72), ("әдемі!", 24.30), ("Бұл", 25.36), ("жайнамаздар", 25.48), ("бізде", 26.00),
         ("тоғыз", 26.28), ("жарымнан", 26.60), ("сатылған,", 27.06), ("қазіргі", 27.62), ("таңда", 28.02),
         ("жеңілдікпен", 28.36), ("бар", 29.46), ("болғаны", 30.12), ("6 000", 30.64), ("теңге.", 31.20),
         ("Он", 32.00), ("данасын", 32.40), ("60 000", 33.40), ("теңге", 33.58), ("алып", 34.08), ("кетесіз!", 34.80)]
SUB_END = 35.95
PAGES, _cur = [], []
for w_, t_ in WORDS:
    if _cur and (len(_cur) == 3 or sum(len(x[0]) for x in _cur) + len(w_) > 17 or w_[0].isupper() and _cur[-1][0][-1] in ".!,"):
        PAGES.append(_cur); _cur = []
    _cur.append((w_, t_))
PAGES.append(_cur)

def subtitles(fr, te):
    for pi, pg in enumerate(PAGES):
        a = pg[0][1]; b = PAGES[pi + 1][0][1] if pi + 1 < len(PAGES) else SUB_END
        if a <= te < b:
            act = max(k for k, (_, t_) in enumerate(pg) if te >= t_)
            blit(fr, spr(("s14", pi, act), lambda: R.sub_sprite(pg, act)), W / 2, 1420, 1.0 + .03 * (1 - eo((te - pg[act][1]) / .15)), 1)

COL = [("бордо", 19.18, (150, 22, 44)), ("розовый", 20.04, (226, 196, 186)), ("ақ", 21.36, (242, 242, 238))]

def motion(fr, te):
    # HOOK (visible from the first frame)
    a = fadeio(te, 1.0, 2.70, fin=.01)
    if a:
        d = te - 1.0
        blit(fr, spr("h0", lambda: N.label("өте әдемі · өте нәзік", 46)), W / 2, 420, 1, a)
        blit(fr, spr("h1", lambda: N.big_text("ЖҰП-ЖҰМСАҚ", 132, LIME, edge=False, max_w=820)), W / 2, 560, .9 + .1 * back(d / .3), a)
        blit(fr, spr("h2", lambda: N.big_text("жайнамаз", 84, (255, 255, 255), edge=True, max_w=820)), W / 2, 690, 1, a * clamp((d - .12) / .15))
        blit(fr, spr("h3", lambda: N.tag("6 000 ₸", size=58)), W / 2, 830, back((d - .35) / .35), a * clamp((d - .35) / .1))
    # Story: soft & delicate
    pop_in(fr, "n1", lambda: neon_block("өте", "нәзік"), W / 2, 700, te, 3.70, 4.65)
    a = fadeio(te, 5.10, 7.20)
    if a: blit(fr, spr("n2", lambda: N.tag("ЖҰП-ЖҰМСАҚ", size=54)), W / 2, 640, back((te - 5.10) / .35), a)
    a = fadeio(te, 8.76, 9.34)
    if a: blit(fr, spr("n3", lambda: N.tag("БАСПА ӨРНЕК", size=50)), W / 2, 640, back((te - 8.76) / .35), a)
    # Topic: size 120 × 80 with dimension lines
    a = fadeio(te, 9.45, 11.90)
    if a:
        k = eo((te - 9.45) / .6)
        ln(fr, (110, 1240), (110, 1240 - 1000 * k), 1, 4, a)
        ln(fr, (150, 1270), (150 + 760 * k, 1270), 1, 4, a)
        blit(fr, spr("sz0", lambda: N.label("өлшемі", 48)), W / 2, 560, 1, a)
        if te >= 10.50:
            blit(fr, spr("sz1", lambda: N.big_text("120 × 80", 150, LIME, edge=False)), W / 2, 700, .9 + .1 * back((te - 10.50) / .35), a * clamp((te - 10.5) / .1))
            blit(fr, spr("sz2", lambda: N.tag("СМ", size=44)), W / 2, 840, back((te - 10.7) / .3), a * clamp((te - 10.7) / .1))
    # leather back
    a = fadeio(te, 12.72, 14.20)
    if a: blit(fr, spr("lb", lambda: N.tag("АРТЫ КОЖАЛЫ", size=56)), W / 2, 600, back((te - 12.72) / .35), a)
    # water / asphalt checklist -> "таптырмас"
    a = fadeio(te, 14.30, 16.58)
    if a:
        for j, (txt, t0) in enumerate((("суға", 14.30), ("асфальтқа", 14.72))):
            if te >= t0:
                blit(fr, spr(("ck", j), lambda txt=txt: N.check_row(txt, True)), W / 2 + 80 * (1 - eo((te - t0) / .3)), 520 + j * 110, 1, a * clamp((te - t0) / .12))
        if te >= 15.72:
            blit(fr, spr("tm", lambda: N.headline("таптырмас", accent="!", size=110)), W / 2, 860, .85 + .15 * back((te - 15.72) / .38), a)
    # Topic: colours
    a = fadeio(te, 17.60, 22.36)
    if a:
        blit(fr, spr("lc", lambda: N.label("түстері", 46)), W / 2, 340, 1, a)
        for j, (nm, t0, col) in enumerate(COL):
            x = W / 2 + (j - 1) * 190; d = te - t0
            if d < 0: cv2.circle(fr, (int(x), 470), 38, (230, 230, 230), 2, cv2.LINE_AA); continue
            nxt = COL[j + 1][1] if j + 1 < len(COL) else 22.4
            active = t0 <= te < nxt
            r = int((48 if active else 38) * (.6 + .4 * back(d / .3)))
            cv2.circle(fr, (int(x), 470), r + 5, (255, 255, 255) if j < 2 else (30, 30, 30), -1, cv2.LINE_AA)
            cv2.circle(fr, (int(x), 470), r, col[::-1], -1, cv2.LINE_AA)
            if active: blit(fr, spr(("cn", nm), lambda nm=nm: N.tag(nm.upper(), size=48)), W / 2, 610, back(d / .3), a)
    pop_in(fr, "beau", lambda: neon_block("қараңызшы", "қандай әдемі", LIME), W / 2, 700, te, 23.40, 24.80)
    # Solution: price
    a = fadeio(te, 26.28, 29.40)
    if a:
        blit(fr, spr("lbo", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old", lambda: N.stat_card("Жайнамаз", "· бұрын", "9 500 ₸", "play")), W / 2, 520 + 50 * (1 - eo((te - 26.28) / .4)), 1, a)
        if te >= 28.36:
            ln(fr, (W / 2 - 140, 545), (W / 2 + 260, 528), eo((te - 28.36) / .35), 8, a, (232, 52, 66))
            blit(fr, spr("disc", lambda: N.tag("ЖЕҢІЛДІК", size=50)), W / 2, 720, back((te - 28.36) / .35), a)
    a = fadeio(te, 29.46, 31.74)
    if a:
        blit(fr, spr("lbn", lambda: N.label("бар болғаны", 46)), W / 2, 330, 1, a)
        p = eexpo(clamp((te - 30.64) / .6)) if te >= 30.64 else 0; p = 1 if p > .96 else p
        txt = f"{int(round((9500 + (6000 - 9500) * p) / 100) * 100):,}".replace(",", " ") + " ₸"
        blit(fr, spr(("np", txt), lambda: N.wallet_card("1 жайнамаз", "KZT", txt, cross=False)), W / 2, 560 + 50 * (1 - eo((te - 29.46) / .4)), 1, a)
        if te >= 31.20: blit(fr, spr("one", lambda: N.tag("1 ДАНА", size=52)), W / 2, 810, back((te - 31.2) / .35), a)
    a = fadeio(te, 32.00, 34.04)
    if a:
        blit(fr, spr("opt", lambda: N.label("оптом", 46)), W / 2, 330, 1, a)
        blit(fr, spr("s10", lambda: N.stat_card("Жайнамаз", "· 6 000 ₸", "10 дана", "play")), W / 2, 520 + 50 * (1 - eo((te - 32.0) / .4)), 1, a)
        if te >= 33.40:
            p = eexpo((te - 33.40) / .5); p = 1 if p > .96 else p
            txt = f"{int(round(60000 * p / 1000) * 1000):,}".replace(",", " ") + " ₸"
            blit(fr, spr(("w60", txt), lambda: N.big_text(txt, 150, LIME, edge=False)), W / 2, 790, .9 + .1 * back((te - 33.4) / .35), a * clamp((te - 33.4) / .1))
    pop_in(fr, "take", lambda: neon_block("алып", "кетесіз!", LIME), W / 2, 700, te, 34.10, 35.70)
    # CTA end card
    if te >= 35.80:
        d = te - 35.80
        fr *= 1 - .55 * eio(d / .35)
        blit(fr, spr("e0", lambda: N.label("жұп-жұмсақ жайнамаз", 46)), W / 2, 420, 1, clamp(d / .15))
        blit(fr, spr("e1", lambda: N.big_text("6 000 ₸", 170, LIME, edge=False)), W / 2, 570, .9 + .1 * back(d / .35), clamp(d / .12))
        blit(fr, spr("e2", lambda: N.tag("10 ДАНА — 60 000 ₸", size=48)), W / 2, 730, back((d - .15) / .3), clamp((d - .15) / .1))
        blit(fr, spr("e3", lambda: N.follow_cta(line="Жазылыңыз", sub="тапсырыс · опт — директке жазыңыз")), W / 2, 1010, .9 * (.92 + .08 * back((d - .3) / .35)), clamp((d - .3) / .12))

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

"""Kids' prayer mats reel. Full voiceover (26.94 s). NEON style with refreshed motion design:
colour dots, location tag, kinetic equation on a dark interlude, 6-tile collage, natural CTA."""
import math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, "/tmp/claude-0/-home-user-Saltow/ff4d6f8e-eeda-5c24-9b8f-32a0a8602af8/scratchpad/p7/work")
import build7c as M
B, N = M.B, M.N
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B.G = os.path.join(P, "g")
B.CLIPFPS.update({"v1": 60, "v2": 60, "v3": 60, "v4": 60, "v5": 60, "v6": 30})
W, H, FPS = 1080, 1920, 30
TOTAL = 26.94
CUTS = [(0.30, 0.95), (5.66, 6.46), (14.26, 14.54), (17.16, 17.44), (18.20, 18.48), (20.94, 21.24), (21.86, 22.62)]
def in_cut(t): return any(a <= t < b for a, b in CUTS)
clamp, eo, eio, eexpo, back = B.clamp, B.eo, B.eio, B.eexpo, M.back
blit, spr, fadeio, ln, T = M.blit, M.spr, M.fadeio, M.ln, M.T
WHITE, CREAM, LIME = M.WHITE, M.CREAM, N.LIME

SHOTS = [
    ("v", "v6", 0.00, 3.88, 0.3, .75, 1.00, 1.08),   # MEDIUM: hand holds a fan of kids' mats (hook)
    ("v", "v2", 3.88, 6.60, 0.2, .85, 1.04, 1.10),   # DETAIL: orange mat with Kaaba
    ("v", "v1", 6.60, 9.88, 0.2, .85, 1.02, 1.08),   # MEDIUM: navy ornate  "түрлі-түрлі"
    ("v", "v4", 9.88, 11.82, 1.5, 1.0, 1.06, 1.12),  # CLOSE: black-gold, Kaaba appears  "келіп-көріп"
    ("v", "v3", 11.82, 14.24, 0.4, .9, 1.02, 1.08),  # MEDIUM: brown  "екі жарымнан"
    ("v", "v5", 14.24, 17.30, 0.3, .85, 1.08, 1.02), # MEDIUM: orange  "мың теңге ғана"
    ("v", "v5", 17.30, 20.90, 2.9, .30, 1.10, 1.14), # (under the dark interlude)
    ("v", "v6", 20.90, TOTAL, 9.6, .45, 1.00, 1.06), # (under the collage + CTA)
]
TRANS = {3.88: ("dissolve", .30), 9.88: ("zoom", .30), 11.82: ("slide_up", .32), 14.24: ("dissolve", .30)}

M.CAPS[:] = [
    (1.20, 3.86, [[T("Баланы намазға", 1.20, size=64, w=900)], [T("кішкентай кезінен", 2.18, "serif", 92, color=CREAM)],
                  [T("баулыған", 3.16, size=58, w=800)]]),
    (3.88, 5.62, [[T("жөн екенін", 3.88, "serif", 96, color=LIME)], [T("тамам білесіздер.", 4.48, size=58, w=800)]]),
    (6.12, 9.86, [[T("Балаларға арналған", 6.12, size=58, w=800)], [T("түрлі-түрлі", 7.74, "serif", 104, color=LIME)],
                  [T("жайнамаздарымыз бар.", 8.70, size=56, w=800)]]),
    (9.88, 11.80, [[T("Келіп-көріп", 9.88, size=72, w=900)], [T("алсаңыздар болады.", 10.68, "serif", 88, color=CREAM)]]),
    (11.82, 14.22, [[T("Бұл жайнамаздарды біз", 11.82, size=52, w=800)], [T("екі жарымнан", 12.84, "serif", 96, color=CREAM)],
                    [T("сатқан болатынбыз.", 13.34, size=56, w=800)]]),
    (14.24, 17.20, [[T("қазір жеңілдікпен", 14.24, "serif", 92, color=LIME)], [T("мың теңге", 16.18, size=96, w=900)],
                    [T("ғана!", 16.76, "serif", 96, color=CREAM)]]),
    (17.22, 20.86, [[T("Он данасын", 17.22, size=64, w=900)], [T("бар болғаны", 18.06, "serif", 88, color=CREAM)],
                    [T("он мың теңгеге аласыз.", 19.06, size=56, w=800)]]),
    (20.88, 25.60, [[T("Түрлері, түстері", 20.88, "serif", 96, color=CREAM)], [T("өте көп,", 23.22, size=80, w=900)],
                    [T("таңдап ала бересіз.", 24.06, size=56, w=800)]]),
]

DOTS = [(6.6, (40, 40, 110)), (7.0, (215, 140, 30)), (7.4, (70, 50, 40)), (7.8, (25, 25, 25)), (8.2, (230, 175, 40))]
def interlude(fr, te, a0=17.22, a1=20.88):
    if a0 - .2 <= te < a1 + .25:
        k = min(eio((te - a0 + .2) / .35), eio((a1 + .25 - te) / .35))
        fr[:] = fr * (1 - k) + N.interlude_bg(W, H, te) * k

TILES = [("v6", 1.0), ("v2", 1.0), ("v1", .6), ("v4", 2.0), ("v3", .8), ("v5", 1.2)]
_tile_frames = {}
def tile(clip, t0):
    if clip not in _tile_frames:
        r = B.Reader(clip, t0); f = r.at(t0 + .1); r.close()
        _tile_frames[clip] = cv2.resize(f, (300, 400), interpolation=cv2.INTER_AREA).astype(np.float32)
    return _tile_frames[clip]
def collage(fr, te, a0=20.88, a1=25.2):
    """6 tiles (one per video) pop into a 2×3 grid with lime frames — 'түрлері, түстері өте көп'."""
    if not (a0 <= te < TOTAL): return
    k_bg = eio((te - a0) / .4)
    fr[:] = fr * (1 - .7 * k_bg)
    out = 1 - eio((te - a1) / .4) if te > a1 else 1
    for j, (c, t0) in enumerate(TILES):
        d = te - (a0 + .1 + j * .2)
        if d < 0: continue
        cx = W / 2 + (j % 3 - 1) * 330; cy = 560 + (j // 3) * 440
        s = .7 + .3 * back(d / .4); a = clamp(d / .15) * out
        img = tile(c, t0)
        h, w = int(400 * s), int(300 * s)
        im = cv2.resize(img, (w, h))
        x0, y0 = int(cx - w / 2), int(cy - h / 2)
        reg = fr[y0:y0 + h, x0:x0 + w]
        fr[y0:y0 + h, x0:x0 + w] = reg * (1 - a) + im * a
        cv2.rectangle(fr, (x0, y0), (x0 + w, y0 + h), N.LIME[::-1], 4, cv2.LINE_AA)

def motion(fr, te):
    # HOOK (0–1.5 s, voice starts at 1.2 s)
    a = fadeio(te, 0.0, 1.85, fin=.08)
    if a:
        blit(fr, spr("h0", lambda: N.label("балаңыздың алғашқы", 50)), W / 2, 500, 1, a)
        blit(fr, spr("h1", lambda: N.headline("жайнамазы", size=108)), W / 2, 670, .9 + .1 * back(te / .35), a)
        blit(fr, spr("h2", lambda: N.tag("1 000 ₸", size=60)), W / 2, 860, back((te - .25) / .35), a * clamp((te - .25) / .12))
    # "жөн екенін" — soft check
    a = fadeio(te, 3.9, 6.0)
    if a: blit(fr, spr("q", lambda: N.check_row("ерте баулу — жөн", True)), W / 2 + (1 - eo((te - 3.9) / .3)) * -60, 520, 1, a)
    # "түрлі-түрлі": colour dots pop one by one
    a = fadeio(te, 6.6, 9.8)
    if a:
        blit(fr, spr("lbd", lambda: N.label("түрлі-түрлі түс", 46)), W / 2, 330, 1, a)
        for j, (t0, col) in enumerate(DOTS):
            dd = te - t0
            if dd < 0: continue
            x = W / 2 + (j - 2) * 120
            r = int(40 * (.6 + .4 * back(dd / .35)))
            cv2.circle(fr, (int(x), 450), r + 5, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(fr, (int(x), 450), r, col[::-1], -1, cv2.LINE_AA)
    # "келіп-көріп": location tag
    a = fadeio(te, 9.9, 11.8)
    if a:
        blit(fr, spr("loc", lambda: N.stat_card("Дүкенге", "· қош келдіңіз", "келіп көріңіз", "play")), W / 2,
             500 + 60 * (1 - eo((te - 9.9) / .45)), .9, a)
    # old price 2 500 (struck on "жеңілдікпен")
    a = fadeio(te, 12.84, 16.1)
    if a:
        blit(fr, spr("lbo", lambda: N.label("бұрынғы баға", 46)), W / 2, 330, 1, a)
        blit(fr, spr("s25", lambda: N.stat_card("Жайнамаз", "· бұрын", "2 500 ₸", "play")), W / 2, 520 + 60 * (1 - eo((te - 12.84) / .45)), 1, a)
        if te >= 15.2:
            ln(fr, (W / 2 - 160, 545), (W / 2 + 260, 530), eo((te - 15.2) / .35), 8, a, (232, 52, 66))
            blit(fr, spr("disc", lambda: N.tag("ЖЕҢІЛДІК", size=50)), W / 2, 720, back((te - 15.2) / .35), a)
    # new price wallet 2 500 -> 1 000
    a = fadeio(te, 16.18, 17.2)
    if a:
        p = eexpo((te - 16.18) / .55); p = 1 if p > .96 else p
        v = int(round((2500 + (1000 - 2500) * p) / 100) * 100); txt = f"{v:,}".replace(",", " ") + " ₸"
        blit(fr, spr(("w", txt), lambda: N.wallet_card("қазір", "KZT", txt, cross=False)), W / 2, 560, .96 + .04 * eo((te - 16.18) / .4), a)
        blit(fr, spr("one", lambda: N.tag("1 ДАНА", size=54)), W / 2, 820, back((te - 16.5) / .35), a * clamp((te - 16.5) / .1))
    # kinetic equation on the dark interlude: 10 × 1 000 ₸ = 10 000 ₸
    a = fadeio(te, 17.3, 20.8)
    if a:
        toks = [("10 дана", 17.3, N.WHITE, 100), ("×", 18.06, N.LIME, 110), ("1 000 ₸", 18.4, N.WHITE, 100), ("=", 19.06, N.LIME, 110)]
        ys = [420, 560, 690, 820]
        for (tx, t0, col, sz), y in zip(toks, ys):
            dd = te - t0
            if dd < 0: continue
            blit(fr, spr(("eq", tx), lambda tx=tx, col=col, sz=sz: N.big_text(tx, sz, col, edge=False)), W / 2 + 60 * (1 - eo(dd / .3)), y, 1, a * clamp(dd / .15))
        if te >= 19.44:
            p = eexpo((te - 19.44) / .6); p = 1 if p > .96 else p
            txt = f"{int(round(10000 * p / 500) * 500):,}".replace(",", " ") + " ₸"
            blit(fr, spr(("tot", txt), lambda: N.big_text(txt, 170, LIME, edge=False)), W / 2, 1000, .9 + .1 * back((te - 19.44) / .4), a * clamp((te - 19.44) / .12))
    # natural CTA on the collage
    if te >= 25.2:
        d = te - 25.2
        blit(fr, spr("cta1", lambda: N.label("балаңыздың алғашқы жайнамазы", 48)), W / 2, 760, 1, clamp(d / .2))
        blit(fr, spr("cta2", lambda: N.headline("сақтап қойыңыз", size=96)), W / 2, 900, .9 + .1 * back(d / .4), clamp(d / .15))
        blit(fr, spr("cta3", lambda: N.follow_cta(sub="жақыныңызға жіберіңіз")), W / 2, 1150, .96 + .04 * eo((d - .3) / .4), clamp((d - .3) / .15))

def main(out):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    yy = np.linspace(0, 1, H)[:, None, None].astype(np.float32)
    grade = (1 - .5 * np.clip((yy - .55) / .30, 0, 1) ** 1.1) * (1 - .15 * np.clip((.12 - yy) / .12, 0, 1))
    rd = {}
    for n in range(int(round(TOTAL * FPS))):
        te = n / FPS
        act = [i for i, sh in enumerate(SHOTS)
               if sh[2] - TRANS.get(sh[2], ("cut", 0))[1] / 2 <= te < sh[3] + TRANS.get(sh[3], ("cut", 0))[1] / 2]
        fs = {}
        for i in act:
            if i not in rd: rd[i] = M.VR(SHOTS[i], te)
            fs[i] = rd[i].frame(te)
        for i in list(rd):
            if i not in act: rd.pop(i).close()
        if len(act) == 1: fr = fs[act[0]]
        else:
            i, j = act[0], act[1]
            kind, dur = TRANS.get(SHOTS[i][3], ("dissolve", .3))
            fr = B.transition(kind, clamp((te - (SHOTS[i][3] - dur / 2)) / dur), fs[i], fs[j])
        fr = fr * grade
        interlude(fr, te)
        collage(fr, te)
        motion(fr, te)
        M.captions(fr, te)
        if te > TOTAL - .25: fr *= clamp((TOTAL - te) / .25)
        if in_cut(te): continue            # removed hesitation / breath: drop these frames (audio cut identically)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait()

if __name__ == "__main__":
    main(sys.argv[1])

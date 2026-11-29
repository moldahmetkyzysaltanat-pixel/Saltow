"""RAUDA prayer mat ad. Voiceover kept whole (one long pause shortened). Colours on screen match the
colour being spoken. Elegant italic copy + light NEON accents; sales CTA card at the end."""
import math, os, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, "/tmp/claude-0/-home-user-Saltow/ff4d6f8e-eeda-5c24-9b8f-32a0a8602af8/scratchpad/p7/work")
sys.path.insert(0, "/home/user/Saltow/video_editor")
import build7c as M
from vedit import gfx as GX
B, N = M.B, M.N
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B.G = os.path.join(P, "g")
B.CLIPFPS.update({f"v{i}": 60 for i in range(1, 10)})
W, H, FPS = 1080, 1920, 30
VOICE = 26.62
TOTAL = 28.6                      # +2 s so the sales card can be read
CUTS = [(11.10, 12.00)]           # long pause before "Размері"
def in_cut(t): return any(a <= t < b for a, b in CUTS)
clamp, eo, eio, eexpo, back = B.clamp, B.eo, B.eio, B.eexpo, M.back
blit, spr, fadeio, ln = M.blit, M.spr, M.fadeio, M.ln
FD = "/home/user/Saltow/video_editor/fonts"
SERIF = os.path.join(FD, "CormorantGaramond-SemiBoldItalic.ttf")
SEMI = os.path.join(FD, "Montserrat-SemiBold.ttf"); XB = os.path.join(FD, "Montserrat-ExtraBold.ttf")
LIME = N.LIME

# colours: v4/v6 bordo · v3/v7 green · v2/v8 grey · v1/v9 navy · v5 stack
SHOTS = [
    ("v", "v5", 0.00, 2.20, 0.2, .75, 1.00, 1.07),   # HOOK: stack of three colours (medium)
    ("v", "v6", 2.20, 4.60, 0.3, .8, 1.04, 1.10),    # DETAIL: bordo pattern, mat turned  "түрік баспасы"
    ("v", "v4", 4.60, 6.15, 1.0, .9, 1.06, 1.12),    # BORDO full  ("бордосы" 5.84)
    ("v", "v3", 6.15, 6.95, 1.2, 1.0, 1.08, 1.12),   # GREEN full  ("жасыл" 6.18)
    ("v", "v2", 6.95, 8.35, 1.4, 1.0, 1.06, 1.10),   # GREY full   ("сұр" 7.00)
    ("v", "v1", 8.35, 9.42, 1.2, 1.0, 1.06, 1.10),   # NAVY full   ("көк" 8.40)
    ("v", "v9", 9.42, 11.92, 0.2, .7, 1.02, 1.10),   # DETAIL navy fold  "қараңыз қандай әдемі"
    ("v", "v2", 11.92, 13.58, 2.6, .9, 1.00, 1.04),  # FULL grey mat — standard size
    ("v", "v8", 13.58, 17.12, 0.3, .8, 1.04, 1.10),  # DETAIL grey texture  "4–4 500-ден сатқан"
    ("v", "v3", 17.12, 20.36, 2.0, .7, 1.02, 1.08),  # FULL green  "қазір 2 500"
    ("v", "v7", 20.36, 23.50, 0.3, .85, 1.04, 1.10), # DETAIL green flip  "10 данасын 25 000, саудаңыз"
    ("v", "v1", 23.50, TOTAL, 0.3, .55, 1.00, 1.08), # FULL navy — gift + sales card
]
TRANS = {2.20: ("dissolve", .30), 9.42: ("dissolve", .35), 11.92: ("dissolve", .30), 13.58: ("slide_up", .32),
         17.12: ("dissolve", .30), 20.36: ("dissolve", .30), 23.50: ("dissolve", .40)}

def elegant(text, size=92):
    f = ImageFont.truetype(SERIF, size); bb = f.getbbox(text)
    im = Image.new("RGBA", (bb[2] - bb[0] + 80, int(size * 1.5) + 40), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((40 - bb[0], 20 + size * .08), text, font=f, fill=(255, 255, 255, 255))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 255)); sh.putalpha(im.split()[3].point(lambda v: v * 210 // 255))
    sh = sh.filter(ImageFilter.GaussianBlur(16))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0)); out.alpha_composite(sh, (0, 5)); out.alpha_composite(im)
    return out

def copy_block(lines, size=92):
    ims = [elegant(l, size) for l in lines]
    w = max(i.width for i in ims); h = sum(i.height for i in ims) - 30 * (len(ims) - 1)
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0)); y = 0
    for i in ims: out.alpha_composite(i, ((w - i.width) // 2, y)); y += i.height - 30
    return out

def soft_in(fr, key, fn, cx, cy, te, a0, a1):
    """fade + rise + de-blur reveal, fade out at a1."""
    if not (a0 <= te < a1 + .3): return
    s = spr(key, fn)
    k = clamp((te - a0) / .7); ko = 1 - eio((te - a1) / .3) if te > a1 else 1
    if k <= 0 or ko <= 0: return
    # soft frosted backdrop (feathered, no hard box) so the italic reads on busy patterns
    q = 4; m = np.zeros((H // q, W // q), np.float32)
    bw, bh = s.w + 120, s.h + 60
    m[max(0, int((cy - bh / 2) / q)):int((cy + bh / 2) / q), max(0, int((cx - bw / 2) / q)):int((cx + bw / 2) / q)] = 1
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 60 / q), (W, H))[..., None] * .9 * eio(k) * ko
    y0b, y1b = max(0, int(cy - bh / 2 - 200)), min(H, int(cy + bh / 2 + 200))
    reg = fr[y0b:y1b]; mm = m[y0b:y1b]
    fr[y0b:y1b] = reg * (1 - mm) + cv2.GaussianBlur(reg, (0, 0), 16) * .35 * mm
    rgb, al = s.rgb, s.a; bl = (1 - eo(k)) * 9
    if bl > .5: rgb = cv2.GaussianBlur(rgb, (0, 0), bl); al = cv2.GaussianBlur(al[..., 0], (0, 0), bl)[..., None]
    x0, y0 = int(cx - s.w / 2), int(cy - s.h / 2 + 22 * (1 - eo(k)))
    fx0, fy0, fx1, fy1 = max(0, x0), max(0, y0), min(W, x0 + s.w), min(H, y0 + s.h)
    a = al[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0] * eio(k) * ko
    fr[fy0:fy1, fx0:fx1] = fr[fy0:fy1, fx0:fx1] * (1 - a) + rgb[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0] * a

COL = [("бордо", 5.84, (120, 20, 34), 4.60), ("жасыл", 6.18, (120, 128, 70), 6.15), ("сұр", 7.00, (128, 130, 135), 6.95), ("көк", 8.40, (28, 32, 80), 8.35)]

def icon_img(kind, size):
    return GX.icon(kind, size, (255, 255, 255, 255))

def sales_card():
    w, h = 960, 760
    im = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 40, 40 + w, 40 + h], radius=44, fill=(18, 18, 20, 238), outline=(70, 70, 70), width=2)
    fs = ImageFont.truetype(SERIF, 64); f1 = ImageFont.truetype(XB, 66); f2 = ImageFont.truetype(SEMI, 38); f3 = ImageFont.truetype(XB, 60)
    d.text((40 + w / 2, 125), "Рауда жайнамазы —", font=fs, fill=(255, 255, 255), anchor="mm")
    d.text((40 + w / 2, 200), "құлшылық бұрышыңызға ерекше сән", font=ImageFont.truetype(SERIF, 50), fill=(235, 235, 235), anchor="mm")
    d.line([(40 + w / 2 - 60, 262), (40 + w / 2 + 60, 262)], fill=LIME, width=3)
    d.text((40 + w / 2, 335), "ZAMZAM GROUP", font=f1, fill=LIME, anchor="mm")
    d.text((40 + w / 2, 410), "Оптовый және бөлшек сауда бар", font=f2, fill=(255, 255, 255), anchor="mm")
    pin = icon_img("pin", 44); im.alpha_composite(pin, (140, 470))
    d.text((200, 492), "Алматы  |  Қазақстан бойынша жеткізу", font=f2, fill=(220, 220, 220), anchor="lm")
    # phone pill
    d.rounded_rectangle([140, 570, 40 + w - 100, 690], radius=30, fill=LIME)
    px, py = 200, 630
    d.rounded_rectangle([px - 22, py - 36, px + 22, py + 36], radius=8, outline=(17, 17, 17), width=5)
    d.ellipse([px - 4, py + 22, px + 4, py + 30], fill=(17, 17, 17))
    d.text((40 + w / 2 + 30, 630), "8 708 755 2785", font=f3, fill=(17, 17, 17), anchor="mm")
    return N.shadow(N.glow(im, radius=18, strength=.35), 26, 180)

def motion(fr, te):
    # HOOK (from frame 1)
    soft_in(fr, "hook", lambda: copy_block(["Рауда сұлулығы", "енді жайнамазыңда…"], 100), W / 2, 720, te, 0.05, 2.05)
    a = fadeio(te, 0.0, 2.05, fin=.1)
    if a: blit(fr, spr("hk0", lambda: N.label("ХИТ · RAUDA", 46)), W / 2, 500, 1, a)
    # 1 · design + Turkish print
    soft_in(fr, "t1", lambda: copy_block(["Рауда үлгісіндегі", "ерекше дизайн"], 96), W / 2, 1300, te, 2.35, 4.45)
    a = fadeio(te, 3.28, 4.45)
    if a: blit(fr, spr("tr", lambda: N.tag("ТҮРІК БАСПАСЫ", size=46)), W / 2, 1520, back((te - 3.28) / .35), a)
    # colours: dot lights up exactly when the colour is said; footage shows that colour
    a = fadeio(te, 4.70, 9.40)
    if a:
        blit(fr, spr("lc", lambda: N.label("түстері", 46)), W / 2, 330, 1, a)
        for j, (nm, t0, col, _) in enumerate(COL):
            d = te - t0
            x = W / 2 + (j - 1.5) * 170
            if d < 0:
                cv2.circle(fr, (int(x), 460), 34, (230, 230, 230), 2, cv2.LINE_AA); continue
            nxt = COL[j + 1][1] if j + 1 < len(COL) else 9.4
            active = t0 <= te < nxt
            r = int((44 if active else 34) * (.6 + .4 * back(d / .3)))
            cv2.circle(fr, (int(x), 460), r + 5, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(fr, (int(x), 460), r, col[::-1], -1, cv2.LINE_AA)
            if active: blit(fr, spr(("cn", nm), lambda nm=nm: N.tag(nm.upper(), size=46)), W / 2, 590, back(d / .3), a)
    # 2 · beauty
    soft_in(fr, "t2", lambda: copy_block(["Әр өрнегінде", "әсемдік"], 104), W / 2, 1300, te, 9.6, 11.85)
    # standard size: minimal dimension lines around the whole mat
    a = fadeio(te, 12.0, 13.5)
    if a:
        k = eo((te - 12.0) / .6)
        ln(fr, (120, 1700), (120, 1700 - 1450 * k), 1, 3, a); ln(fr, (120, 250), (120 + 0 * k, 250), 1, 3, 0)
        ln(fr, (150, 1760), (150 + 780 * k, 1760), 1, 3, a)
        blit(fr, spr("std", lambda: N.tag("СТАНДАРТ ӨЛШЕМ", size=48)), W / 2, 330, back((te - 12.2) / .35), a)
    # 3 · soft texture copy, then old price
    soft_in(fr, "t3", lambda: copy_block(["Жұмсақ әрі", "көркем көрініс"], 96), W / 2, 1300, te, 13.7, 15.4)
    a = fadeio(te, 15.10, 17.10)
    if a:
        blit(fr, spr("lbo", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old", lambda: N.stat_card("Рауда", "· бұрын", "4 000–4 500 ₸", "play")), W / 2, 520 + 50 * (1 - eo((te - 15.1) / .4)), 1, a)
    # new price
    a = fadeio(te, 17.84, 20.30)
    if a:
        blit(fr, spr("lbo2", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old", lambda: N.stat_card("Рауда", "· бұрын", "4 000–4 500 ₸", "play")), W / 2, 520, 1, a)
        ln(fr, (W / 2 - 140, 545), (W / 2 + 330, 528), eo((te - 17.84) / .35), 8, a, (232, 52, 66))
        blit(fr, spr("disc", lambda: N.tag("ЖЕҢІЛДІК", size=48)), W / 2, 715, back((te - 17.84) / .35), a)
        if te >= 18.86:
            p = eexpo((te - 18.86) / .6); p = 1 if p > .96 else p
            txt = f"{int(round((4500 + (2500 - 4500) * p) / 100) * 100):,}".replace(",", " ") + " ₸"
            blit(fr, spr(("np", txt), lambda: N.big_text(txt, 170, LIME, edge=False)), W / 2, 900, .9 + .1 * back((te - 18.86) / .4), a * clamp((te - 18.86) / .12))
    # wholesale
    a = fadeio(te, 19.66, 23.40)
    if a and te >= 20.30:
        blit(fr, spr("opt", lambda: N.label("оптом", 46)), W / 2, 330, 1, a)
        blit(fr, spr("s10", lambda: N.stat_card("Рауда", "· 2 500 ₸", "10 дана", "play")), W / 2, 520 + 50 * (1 - eo((te - 20.3) / .4)), 1, a)
        if te >= 20.66:
            p = eexpo((te - 20.66) / .6); p = 1 if p > .96 else p
            txt = f"{int(round(25000 * p / 500) * 500):,}".replace(",", " ") + " ₸"
            blit(fr, spr(("w25", txt), lambda: N.wallet_card("барлығы", "KZT", txt, cross=False)), W / 2, 870, 1, a * clamp((te - 20.66) / .12))
        if te >= 21.78:
            blit(fr, spr("sauda", lambda: N.tag("САУДАҢЫЗДЫ ЖАСАЙ БЕРІҢІЗ", size=42)), W / 2, 1120, back((te - 21.78) / .35), a)
    # 4 · 5 · emotional close
    soft_in(fr, "t4", lambda: copy_block(["Құлшылық бұрышыңа", "ерекше сән"], 92), W / 2, 1250, te, 23.6, 25.0)
    soft_in(fr, "t5", lambda: copy_block(["Өзіңе және жақындарыңа", "тамаша сыйлық"], 86), W / 2, 1250, te, 25.1, 26.0)
    # sales CTA card
    if te >= 26.3:
        d = te - 26.3
        fr *= 1 - .5 * eio(d / .5)
        blit(fr, spr("sc", sales_card), W / 2, 960, .95 + .05 * eo(d / .45), clamp(d / .25))

def main(out):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * .7)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2)
    grade = ((1 - .32 * np.clip(r - .3, 0, 1) ** 1.4) * (1 - .38 * np.exp(-((yy - 1300) / 300) ** 2)))[..., None]
    rd = {}
    for n in range(int(round(TOTAL * FPS))):
        te = n / FPS
        if in_cut(te): continue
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
        motion(fr, te)
        if te < .2: fr *= eo(te / .2)
        if te > TOTAL - .3: fr *= clamp((TOTAL - te) / .3)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait()

if __name__ == "__main__":
    main(sys.argv[1])

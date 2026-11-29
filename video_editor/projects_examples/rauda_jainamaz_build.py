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
TOTAL = 29.4                      # sales card + follow CTA readable
CUTS = [(11.10, 12.00), (15.40, 15.78)]   # long pause before "Размері" · filler "тоже" before "төрт жарым"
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

def neon_block(lab, big, col=None):
    """NEON LIME: small lime label over a big white Montserrat Black line (dark edge)."""
    a = N.label(lab, 50); b = N.big_text(big.upper(), 118, col or (255, 255, 255), edge=True, max_w=820)
    w = max(a.width, b.width); out = Image.new("RGBA", (w, a.height + b.height - 70), (0, 0, 0, 0))
    out.alpha_composite(a, ((w - a.width) // 2, 0)); out.alpha_composite(b, ((w - b.width) // 2, a.height - 70))
    return out

def pop_in(fr, key, fn, cx, cy, te, a0, a1):
    if not (a0 <= te < a1 + .2): return
    d = te - a0; ko = 1 - eio((te - a1) / .2) if te > a1 else 1
    blit(fr, spr(key, fn), cx, cy + 40 * (1 - eo(d / .3)), .86 + .14 * back(d / .35), clamp(d / .12) * ko)

# ---- NEON karaoke subtitles: 3 words per page, spoken word lime + slightly bigger
WORDS = [("Хит", .76), ("болған", 1.50), ("Рауда", 1.96), ("жайнамаздарымыз,", 2.22), ("тоже", 3.64), ("баспа,", 4.02),
         ("түстерінен", 4.52), ("бордосы,", 5.64), ("жасыл,", 6.18), ("сұр", 6.95), ("және", 7.94), ("көк", 8.40),
         ("түсі", 8.88), ("бар.", 9.04), ("Қараңыз,", 9.42), ("қандай", 10.06), ("әдемі!", 10.40),
         ("Размері", 12.31), ("стандарт", 12.70), ("жүреді.", 13.14), ("Бұл", 13.60), ("жайнамаздарымызды", 13.90),
         ("біз", 14.74), ("4 жарымнан", 15.80), ("сатқан", 16.20), ("болатынбыз.", 16.58), ("Қазіргі", 17.12),
         ("таңда", 17.48), ("жеңілдікпен", 17.78), ("2 500", 18.86), ("теңге,", 19.24), ("10", 19.66),
         ("данасын", 19.94), ("25 000", 20.36), ("теңгеге", 20.66), ("алып,", 21.32), ("саудаңызды", 21.78),
         ("жасай", 22.70), ("бересіз!", 22.98)]
SUB_END = 23.75
PAGES = []
_cur = []
for i, (w_, t_) in enumerate(WORDS):
    if _cur and (len(_cur) == 3 or sum(len(x[0]) for x in _cur) + len(w_) > 17 or w_[0].isupper() and _cur[-1][0][-1] in ".!,"):
        PAGES.append(_cur); _cur = []
    _cur.append((w_, t_))
PAGES.append(_cur)
SUBF = os.path.join(FD, "Montserrat-Black.ttf")

def sub_sprite(page, act):
    words = [w_.upper() for w_, _ in page]
    size = 80
    while True:
        f = ImageFont.truetype(SUBF, size)
        sp = f.getlength(" "); ws = [f.getlength(x) for x in words]
        lines, cur, cw = [], [], 0
        for k, x in enumerate(ws):
            if cur and cw + sp + x > 800: lines.append(cur); cur, cw = [], 0
            cw = cw + (sp if cur else 0) + x; cur.append(k)
        lines.append(cur)
        if max(ws) <= 800 or size < 50: break
        size -= 4
    lh = int(size * 1.18); Wd = 880; Ht = lh * len(lines) + 60
    im = Image.new("RGBA", (Wd, Ht), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for li, ln_ in enumerate(lines):
        tw = sum(ws[k] for k in ln_) + sp * (len(ln_) - 1); x = (Wd - tw) / 2; y = 30 + li * lh + lh / 2
        for k in ln_:
            if k == act:
                fa = ImageFont.truetype(SUBF, int(size * 1.08))
                d.text((x + ws[k] / 2, y), words[k], font=fa, fill=LIME, anchor="mm", stroke_width=6, stroke_fill=(12, 12, 12))
            else:
                d.text((x + ws[k] / 2, y), words[k], font=f, fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(12, 12, 12))
            x += ws[k] + sp
    return N.shadow(im, 12, 170, (0, 4))

def subtitles(fr, te):
    for pi, pg in enumerate(PAGES):
        a = pg[0][1]; b = PAGES[pi + 1][0][1] if pi + 1 < len(PAGES) else SUB_END
        if a <= te < b:
            act = max(k for k, (_, t_) in enumerate(pg) if te >= t_)
            blit(fr, spr(("sub", pi, act), lambda: sub_sprite(pg, act)), W / 2, 1420, 1.0 + .03 * (1 - eo((te - pg[act][1]) / .15)), 1)

PUNCH = [(15.10, 17.12), (18.86, 20.36), (21.78, 23.5), (25.10, 26.3)]   # quick punch-ins (retention)

def motion(fr, te):
    # HOOK (from frame 1)
    a = fadeio(te, 0.0, 2.10, fin=.01)
    if a:
        blit(fr, spr("hk0", lambda: N.label("ХИТ · RAUDA", 46)), W / 2, 420, 1, a)
        blit(fr, spr("hk1", lambda: N.big_text("РАУДА СҰЛУЛЫҒЫ", 112, LIME, edge=False, max_w=820)), W / 2, 560, .92 + .08 * back(te / .3), a)
        blit(fr, spr("hk2", lambda: N.big_text("енді жайнамазыңда…", 70, (255, 255, 255), edge=True, max_w=820)), W / 2, 680, 1, a * clamp((te - .15) / .15))
        blit(fr, spr("hk3", lambda: N.tag("2 500 ₸", size=56)), W / 2, 820, back((te - .35) / .35), a * clamp((te - .35) / .1))
    # 1 · design + Turkish print
    pop_in(fr, "t1", lambda: neon_block("Рауда үлгісіндегі", "ерекше дизайн"), W / 2, 760, te, 2.30, 4.45)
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
    pop_in(fr, "t2", lambda: neon_block("әр өрнегінде", "әсемдік", LIME), W / 2, 760, te, 9.5, 11.85)
    # standard size: minimal dimension lines around the whole mat
    a = fadeio(te, 12.0, 13.5)
    if a:
        k = eo((te - 12.0) / .6)
        ln(fr, (120, 1700), (120, 1700 - 1450 * k), 1, 3, a); ln(fr, (120, 250), (120 + 0 * k, 250), 1, 3, 0)
        ln(fr, (150, 1760), (150 + 780 * k, 1760), 1, 3, a)
        blit(fr, spr("std", lambda: N.tag("СТАНДАРТ ӨЛШЕМ", size=48)), W / 2, 330, back((te - 12.2) / .35), a)
    # 3 · soft texture copy, then old price
    pop_in(fr, "t3", lambda: neon_block("жұмсақ әрі", "көркем көрініс"), W / 2, 820, te, 13.65, 15.0)
    a = fadeio(te, 15.10, 17.10)
    if a:
        blit(fr, spr("lbo", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old", lambda: N.stat_card("Рауда", "· бұрын", "4 500 ₸", "play")), W / 2, 520 + 50 * (1 - eo((te - 15.1) / .4)), 1, a)
    # new price
    a = fadeio(te, 17.84, 20.30)
    if a:
        blit(fr, spr("lbo2", lambda: N.label("бұрынғы баға", 44)), W / 2, 330, 1, a)
        blit(fr, spr("old", lambda: N.stat_card("Рауда", "· бұрын", "4 500 ₸", "play")), W / 2, 520, 1, a)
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
    pop_in(fr, "t4", lambda: neon_block("құлшылық бұрышыңа", "ерекше сән"), W / 2, 900, te, 23.6, 25.0)
    pop_in(fr, "t5", lambda: neon_block("өзіңе және жақындарыңа", "тамаша сыйлық", LIME), W / 2, 900, te, 25.1, 26.15)
    # sales CTA card + follow CTA
    if te >= 26.3:
        d = te - 26.3
        fr *= 1 - .55 * eio(d / .4)
        blit(fr, spr("sc", sales_card), W / 2, 800, .82 + .04 * eo(d / .45), clamp(d / .25))
        if d >= .7:
            blit(fr, spr("fc", lambda: N.follow_cta(sub="сақтап қой · досыңа жібер")), W / 2, 1335, .78 * (.9 + .1 * back((d - .7) / .35)), clamp((d - .7) / .15))

def main(out):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * .7)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2)
    grade = ((1 - .32 * np.clip(r - .3, 0, 1) ** 1.4) * (1 - .30 * np.exp(-((yy - 1420) / 200) ** 2)))[..., None]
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

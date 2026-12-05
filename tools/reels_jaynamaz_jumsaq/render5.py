"""Reels #5 — soft embossed prayer mats, 8 colours, nasheed from reference, Kazakh text.
run from scratchpad dir: render5.py OUT.mp4 [ta tb]"""
import sys, subprocess, math
sys.path.insert(0, "build")
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter
from render import (W, H, LIME, WHITE, font, ease_out, ease_io, back_out, lerp, text_img, glow, place, pop_state,
                    select_box, pill, confetti, chevron, grade, warp, GLOW_BG)

FPS = 24
TOTAL = 24.1
DRV = "v5/dl/drive.bin"
P2, P3, CTA = 5.36, 11.06, 18.5   # nasheed phrase starts / CTA

# src seconds in the Drive video; only hand-free windows are used
SHOTS = [
    # every shot starts on the reveal: the hand flips the previous mat away and the next one opens
    dict(t0=0.00, t1=2.40, src=DRV, ss=22.75, speed=1.0, z=(1.0, 1.08), c=((.5, .5), (.48, .47))),          # teal
    dict(t0=2.40, t1=P2, src=DRV, ss=3.55, speed=1.0, z=(1.0, 1.08), c=((.5, .5), (.5, .5))),               # ivory
    dict(t0=P2, t1=7.60, src=DRV, ss=6.65, speed=1.0, z=(1.0, 1.08), c=((.5, .5), (.53, .53))),             # rose
    dict(t0=7.60, t1=9.30, src=DRV, ss=0.05, speed=1.15, z=(1.0, 1.08), c=((.5, .5), (.52, .52))),          # beige
    dict(t0=9.30, t1=P3, src=DRV, ss=9.25, speed=1.0, z=(1.0, 1.08), c=((.5, .5), (.5, .47))),              # terracotta
    dict(t0=P3, t1=12.90, src=DRV, ss=12.15, speed=1.0, z=(1.0, 1.08), c=((.5, .5), (.52, .5))),            # lilac
    dict(t0=12.90, t1=14.70, src=DRV, ss=14.75, speed=1.0, z=(1.0, 1.08), c=((.5, .5), (.52, .52))),        # mustard
    dict(t0=14.70, t1=16.50, src="v5/flip72.mp4", ss=0.1, speed=0.55, dfps=72, z=(1.0, 1.04), c=((.5, .5), (.5, .5))),  # peach reveal, slow-mo
    dict(t0=16.50, t1=CTA, src=DRV, ss=19.05, speed=1.0, z=(1.04, 1.12), c=((.5, .5), (.5, .46))),          # peach (continues)
    dict(t0=CTA, t1=TOTAL, src=DRV, ss=4.4, speed=0.4, z=(1.2, 1.25), c=((.5, .5), (.5, .5)), bg=True, tin=True),
]


def decode(sh):
    dfps = sh.get("dfps", 24)
    need = (sh["t1"] - sh["t0"]) * sh["speed"] + 0.3
    cmd = ["ffmpeg", "-v", "error", "-ss", str(sh["ss"]), "-t", f"{need:.2f}", "-i", sh["src"],
           "-vf", f"fps={dfps},scale=1216:2160:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fs = 1216 * 2160 * 3
    return [np.frombuffer(raw[i:i + fs], np.uint8).reshape(2160, 1216, 3) for i in range(0, len(raw) - fs + 1, fs)], dfps


def shot_frame(sh, frames, dfps, lt):
    dur = sh["t1"] - sh["t0"]; x = ease_io(lt / dur)
    z = lerp(*sh["z"], x); cx = lerp(sh["c"][0][0], sh["c"][1][0], x); cy = lerp(sh["c"][0][1], sh["c"][1][1], x)
    extra, blur = 1.0, 0
    if sh.get("tin") and lt < 0.22:
        q = 1 - ease_out(lt / 0.22); extra += 0.18 * q; blur = int(36 * q)
    idx = min(len(frames) - 1, int(lt * sh["speed"] * dfps))
    f, _ = warp(frames[idx], z, cx, cy, extra)
    if blur > 1:
        f = cv2.GaussianBlur(f, (blur | 1, blur | 1), 0)
    if sh.get("bg"):
        small = cv2.GaussianBlur(cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA), (0, 0), 6)
        f = cv2.resize(small, (W, H))
        k = ease_out(lt / 0.3)
        f = (f.astype(np.float32) * lerp(1.0, 0.3, k) + GLOW_BG * k).clip(0, 255).astype(np.uint8)
    return f


_sw = None


def swatches():
    global _sw
    if _sw is None:
        _sw = []
        for i in range(1, 9):
            p = Image.open(f"v5/sw{i}.png").convert("RGB").crop((420, 1080, 1180, 1840)).resize((200, 200), Image.LANCZOS)
            mk = Image.new("L", p.size, 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, 199, 199], 26, fill=255)
            pad = 22
            t = Image.new("RGBA", (200 + pad * 2, 200 + pad * 2), (0, 0, 0, 0))
            sh = Image.new("L", t.size, 0); sh.paste(mk, (pad, pad + 8))
            shadow = Image.new("RGBA", t.size, (0, 0, 0, 255)); shadow.putalpha(sh.filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * .7)))
            t.alpha_composite(shadow)
            pr = p.convert("RGBA"); pr.putalpha(mk); t.alpha_composite(pr, (pad, pad))
            ImageDraw.Draw(t).rounded_rectangle([pad - 3, pad - 3, pad + 202, pad + 202], 29, outline=LIME + (255,), width=4)
            _sw.append(t)
    return _sw


ITEMS = [("Сапалы", 11.45), ("Көркем", 12.95), ("Жұмсақ", 14.75), ("Түрлі түсті", 16.55)]


def checklist(t):
    w, rh = 640, 104
    im = Image.new("RGBA", (w, 40 + rh * len(ITEMS)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w - 3, im.height - 3], 34, fill=(14, 14, 14, 232), outline=(255, 255, 255, 60), width=2)
    f = font("xb", 54)
    for i, (txt, ti) in enumerate(ITEMS):
        y = 20 + i * rh
        d.rounded_rectangle([40, y + 18, w - 40, y + rh - 14], 22, fill=(255, 255, 255, 18))
        if t >= ti:
            q = ease_out((t - ti) / 0.25)
            bx, by = 64, y + 30
            d.rounded_rectangle([bx, by, bx + 50, by + 50], 12, fill=LIME + (255,))
            if q > 0.3:  # check mark draws in
                p1, p2, p3 = (bx + 11, by + 26), (bx + 22, by + 38), (bx + 40, by + 14)
                k = min(1, (q - 0.3) / 0.7)
                if k < 0.4:
                    d.line([p1, (lerp(p1[0], p2[0], k / .4), lerp(p1[1], p2[1], k / .4))], fill=(12, 12, 12), width=7)
                else:
                    kk = (k - .4) / .6
                    d.line([p1, p2, (lerp(p2[0], p3[0], kk), lerp(p2[1], p3[1], kk))], fill=(12, 12, 12), width=7, joint="curve")
            bb = f.getbbox(txt)
            d.text((140 + 30 * (1 - q), y + rh / 2 - (bb[3] + bb[1]) / 2 + 2), txt, font=f, fill=(255, 255, 255, int(255 * q)))
        else:
            d.rounded_rectangle([64, y + 30, 114, y + 80], 12, outline=(255, 255, 255, 90), width=3)
    return im


_T = [0.0]


def boxed(ov, d, txt, cx, cy, t_in, t_out, size):
    s, a = pop_state(_T[0], t_in, t_out)
    im = text_img(txt, font("black", size))
    place(ov, im, cx, cy, s, a)
    if a > 0:
        select_box(ov, d, cx, cy, (im.width - 60) * s + 56, (im.height - 60) * s + 40, (_T[0] - t_in - 0.05) / 0.35, a)


def graphics(ov, t):
    _T[0] = t
    d = ImageDraw.Draw(ov)
    FS = font("b", 48)
    if t < P2:  # "Дарить подарки — это Сунна"
        to = P2 - 0.08
        s, a = pop_state(t, -0.2, to, dur=0.25)
        place(ov, text_img("сыйлық беру —", FS, LIME), W / 2, 400, s, a)
        boxed(ov, d, "СҮННЕТ", W / 2, 525, -0.25, to, 150)
        confetti(d, t, min(1, (t + .3) * 3) * (1 - ease_io((t - P2 + .3) / .2)))
    elif t < P3:  # "Порадуйте себя и своих близких шикарным мягким жайнамазом"
        to = P3 - 0.08
        s, a = pop_state(t, P2 + 0.05, to)
        place(ov, text_img("өзіңізді де, жақындарыңызды да", FS, LIME), W / 2, 400, s, a)
        boxed(ov, d, "ҚУАНТЫҢЫЗ", W / 2, 525, P2 + 0.12, to, 116)
        s2, a2 = pop_state(t, P2 + 0.7, to)
        place(ov, glow(pill("жұмсақ жайнамазбен", font("black", 66)), 22, 0.5, key="jum"), W / 2, 680, s2, a2)
        confetti(d, t, a)
    elif t < CTA:  # "Преимущества наших жайнамазов"
        to = CTA - 0.08
        s, a = pop_state(t, P3 + 0.05, to)
        place(ov, text_img("жайнамаздарымыздың", FS, LIME), W / 2, 360, s, a)
        boxed(ov, d, "АРТЫҚШЫЛЫҒЫ", W / 2, 470, P3 + 0.12, to, 96)
        s2, a2 = pop_state(t, P3 + 0.3, to)
        place(ov, glow(checklist(t), 22, 0.22, key=f"cl{int(t*24)}"), W / 2, 820, s2, a2)
        confetti(d, t, a)
    else:  # CTA
        s, a = pop_state(t, CTA + 0.02, dur=0.22)
        place(ov, text_img("түсін таңдаңыз", FS, LIME), W / 2, 300, s, a)
        sw = swatches()
        for i in range(8):
            r, c = divmod(i, 4)
            s1, a1 = pop_state(t, CTA + 0.1 + i * 0.1, dur=0.24)
            place(ov, sw[i], W / 2 + (c - 1.5) * 238, 465 + r * 232, s1, a1, rot=(-3, 2, -2, 3, 2, -3, 3, -2)[i])
        t1 = CTA + 1.1
        s2, a2 = pop_state(t, t1, dur=0.22)
        place(ov, text_img("тапсырыс үшін", FS, LIME), W / 2, 880, s2, a2)
        boxed(ov, d, "DIRECT-ке", W / 2, 990, t1 + 0.08, None, 112)
        s3, a3 = pop_state(t, t1 + 0.4, dur=0.24)
        place(ov, glow(pill("«ЖАЙНАМАЗ» деп жазыңыз", font("black", 56)), 20, 0.5, key="ctaj"), W / 2, 1135, s3, a3)
        s4, a4 = pop_state(t, t1 + 0.8, dur=0.24)
        place(ov, text_img("Жақыныңызға жіберіңіз · Жазылыңыз", font("sb", 46)), W / 2, 1250, s4, a4 * 0.95)
        if t > t1 + 1.0:
            for i in range(3):
                ph = ((t - t1 - 1.0) * 1.6 - i * 0.22) % 1.0
                al = math.sin(ph * math.pi) * min(1, (t - t1 - 1.0) * 3)
                chevron(d, W / 2, 1345 + i * 50, 46, LIME + (int(255 * al),))
        confetti(d, t, min(1, (t - CTA) * 4))


def main():
    out = sys.argv[1]
    ta = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    tb = float(sys.argv[3]) if len(sys.argv) > 3 else TOTAL
    nfr = int(round(TOTAL * FPS)); f0, f1 = int(round(ta * FPS)), min(nfr, int(round(tb * FPS)))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-ss", f"{ta}", "-t", f"{(f1 - f0) / FPS}", "-i", "v5/music.wav", "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for sh in SHOTS:
        a, b = int(round(sh["t0"] * FPS)), int(round(sh["t1"] * FPS))
        if b <= f0 or a >= f1:
            continue
        frames, dfps = decode(sh)
        for fi in range(max(a, f0), min(b, f1)):
            t = fi / FPS
            f = shot_frame(sh, frames, dfps, t - sh["t0"])  # no colour filters: natural footage
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            graphics(ov, t)
            o = np.asarray(ov, dtype=np.float32); al = o[..., 3:4] / 255.0
            enc.stdin.write((f.astype(np.float32) * (1 - al) + o[..., :3] * al).astype(np.uint8).tobytes())
        del frames
    enc.stdin.close(); enc.wait()
    print("done", out)


if __name__ == "__main__":
    main()

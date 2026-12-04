"""Reels #4 — 'a gift whose reward never stops' — 5 prayer mats cut on the beat. Music from reference.
run from scratchpad dir: render4.py OUT.mp4"""
import sys, subprocess, math
sys.path.insert(0, "build")
import numpy as np, cv2
from PIL import Image, ImageDraw
from render import (W, H, LIME, WHITE, font, ease_out, ease_io, back_out, lerp, text_img, glow, place, pop_state,
                    select_box, pill, confetti, chevron, grade, GLOW_BG)

FPS = 30
TOTAL = 10.0
CTA = 7.32
MATS = [np.array(Image.open(f"v4/mat{i}.png").convert("RGB")) for i in range(1, 6)]

# cuts on musical accents
SHOTS = [
    dict(t0=0.00, t1=2.00, m=0, z=(1.0, 1.1), c=((.5, .52), (.5, .48))),
    dict(t0=2.00, t1=3.34, m=1, z=(1.04, 1.14), c=((.48, .5), (.52, .46)), rot=4),
    dict(t0=3.34, t1=4.36, m=2, z=(1.25, 1.35), c=((.5, .35), (.5, .38)), rot=-4),
    dict(t0=4.36, t1=5.92, m=3, z=(1.1, 1.0), c=((.5, .45), (.5, .5)), rot=5),
    dict(t0=5.92, t1=CTA, m=4, z=(1.02, 1.12), c=((.5, .5), (.5, .44)), rot=-4),
    dict(t0=CTA, t1=TOTAL, m=0, z=(1.15, 1.2), c=((.5, .5), (.5, .5)), bg=True),
]


def cam(img, z, cx, cy, ang):
    sh, sw = img.shape[:2]
    s = max(W / sw, H / sh) * z
    hw, hh = W / (2 * s), H / (2 * s)
    px = min(max(cx * sw, hw), sw - hw); py = min(max(cy * sh, hh), sh - hh)
    M = cv2.getRotationMatrix2D((px, py), ang, s)
    M[0, 2] += W / 2 - px; M[1, 2] += H / 2 - py
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def frame_for(shot, lt):
    dur = shot["t1"] - shot["t0"]
    x = lt / dur
    z = lerp(*shot["z"], ease_io(x))
    cx = lerp(shot["c"][0][0], shot["c"][1][0], ease_io(x)); cy = lerp(shot["c"][0][1], shot["c"][1][1], ease_io(x))
    ang, blur = 0.0, 0
    # "lay down" entry like the reference: drops in from bigger + rotated, settles in 0.25s
    if lt < 0.25 and "rot" in shot:
        q = 1 - ease_out(lt / 0.25)
        z *= 1 + 0.28 * q; ang = shot["rot"] * q; blur = int(36 * q)
    f = cam(MATS[shot["m"]], z, cx, cy, ang)
    if blur > 1:
        f = cv2.GaussianBlur(f, (blur | 1, blur | 1), 0)
    if lt < 0.06 and "rot" in shot and shot["t0"] > 0:  # tiny flash on the hit
        f = np.clip(f.astype(np.float32) * 1.25 + 20, 0, 255).astype(np.uint8)
    if shot.get("bg"):
        small = cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA)
        small = cv2.GaussianBlur(small, (0, 0), 6)
        f = cv2.resize(small, (W, H))
        k = ease_out(lt / 0.3)
        f = (f.astype(np.float32) * lerp(1.0, 0.3, k) + GLOW_BG * k).clip(0, 255).astype(np.uint8)
    return f


_thumbs = None


def thumbs():
    global _thumbs
    if _thumbs is None:
        from PIL import ImageFilter
        _thumbs = []
        for i in range(1, 6):  # mats cut out of the product photos, perspective-corrected
            p = Image.open(f"v4/cut/r{i}.png").convert("RGB").resize((240, 387), Image.LANCZOS)
            mk = Image.new("L", p.size, 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, p.width - 1, p.height - 1], 16, fill=255)
            pad = 26
            t = Image.new("RGBA", (p.width + pad * 2, p.height + pad * 2), (0, 0, 0, 0))
            sh = Image.new("L", t.size, 0); sh.paste(mk, (pad, pad + 10))
            sh = sh.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.7))
            shadow = Image.new("RGBA", t.size, (0, 0, 0, 255)); shadow.putalpha(sh)
            t.alpha_composite(shadow)
            pr = p.convert("RGBA"); pr.putalpha(mk); t.alpha_composite(pr, (pad, pad))
            ImageDraw.Draw(t).rounded_rectangle([pad - 3, pad - 3, pad + p.width + 2, pad + p.height + 2], 19, outline=LIME + (255,), width=4)
            _thumbs.append(t)
    return _thumbs


def counter_chip(n):
    f = font("b", 40)
    txt = f"үлгі {n} / 5"
    bb = f.getbbox(txt); w = bb[2] - bb[0] + 64; h = 76
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 2, w - 3, h - 3], 38, fill=(14, 14, 14, 225), outline=LIME + (200,), width=3)
    d.text((32 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), txt, font=f, fill=WHITE)
    return im


def graphics(ov, t):
    d = ImageDraw.Draw(ov)
    F_SMALL = font("b", 48)
    # persistent message (translated from the reference), visible from frame 0
    if t < CTA:
        to = CTA - 0.05
        s, a = pop_state(t, -0.2, to, dur=0.25)
        place(ov, text_img("о дүниеге аттанғаннан кейін де", F_SMALL, LIME), W / 2, 370, s, a)
        im = text_img("САУАБЫ", font("black", 132))
        s1, a1 = pop_state(t, -0.25, to, dur=0.25)
        place(ov, im, W / 2, 490, s1, a1)
        select_box(ov, d, W / 2, 490, (im.width - 60) * s1 + 56, (im.height - 60) * s1 + 40, (t + 0.3) / 0.35, a1)
        s2, a2 = pop_state(t, 0.3, to)
        place(ov, glow(pill("ҮЗІЛМЕЙТІН СЫЙЛЫҚ", font("black", 70)), 22, 0.5, key="syi"), W / 2, 650, s2, a2)
        # mat counter — pops on every cut
        for i, sh in enumerate(SHOTS[:5]):
            if sh["t0"] <= t < sh["t1"]:
                sc, al = pop_state(t, sh["t0"] + 0.12, sh["t1"] + 0.01, dur=0.22, out_dur=0.08)
                place(ov, counter_chip(i + 1), W / 2, 1330, sc, al)
        confetti(d, t, min(1, (t + 0.3) * 3) * (1 - ease_io((t - CTA + 0.25) / 0.2)))
        return

    # CTA: all 5 designs + sale / share / follow
    s0, a0 = pop_state(t, CTA + 0.02, dur=0.22)
    place(ov, text_img("5 түрлі үлгі бар", F_SMALL, LIME), W / 2, 300, s0, a0)
    th = thumbs()
    pos = [(W / 2 - 270, 560), (W / 2, 560), (W / 2 + 270, 560), (W / 2 - 135, 900), (W / 2 + 135, 900)]
    pos = [(W / 2 - 330, 525), (W / 2, 525), (W / 2 + 330, 525), (W / 2 - 165, 880), (W / 2 + 165, 880)]
    for i, (x, y) in enumerate(pos):
        s, a = pop_state(t, CTA + 0.06 + i * 0.17, dur=0.24)
        place(ov, th[i], x, y, s * 0.9, a, rot=(-4, 3, -2, 4, -3)[i])
    t1 = CTA + 1.0
    s1, a1 = pop_state(t, t1, dur=0.22)
    place(ov, text_img("тапсырыс үшін", F_SMALL, LIME), W / 2, 1090, s1, a1)
    im = text_img("DIRECT-ке", font("black", 104))
    s2, a2 = pop_state(t, t1 + 0.08, dur=0.24)
    place(ov, im, W / 2, 1195, s2, a2)
    select_box(ov, d, W / 2, 1195, (im.width - 60) * s2 + 56, (im.height - 60) * s2 + 40, (t - t1 - 0.12) / 0.35, a2)
    s3, a3 = pop_state(t, t1 + 0.35, dur=0.24)
    place(ov, glow(pill("«ЖАЙНАМАЗ» деп жазыңыз", font("black", 54)), 20, 0.5, key="ctaj"), W / 2, 1335, s3, a3)
    s4, a4 = pop_state(t, t1 + 0.7, dur=0.24)
    place(ov, text_img("Жақыныңызға жіберіңіз · Жазылыңыз", font("sb", 44)), W / 2, 1450, s4, a4 * 0.95)
    confetti(d, t, min(1, (t - CTA) * 4))


def main():
    out = sys.argv[1]
    nfr = int(round(TOTAL * FPS))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", "v4/music.wav", "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level", "4.2", "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fi in range(nfr):
        t = fi / FPS
        sh = next(s for s in SHOTS if s["t0"] <= t < s["t1"] + 1e-6)
        f = grade(frame_for(sh, t - sh["t0"]))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        graphics(ov, t)
        o = np.asarray(ov, dtype=np.float32); al = o[..., 3:4] / 255.0
        f = (f.astype(np.float32) * (1 - al) + o[..., :3] * al).astype(np.uint8)
        enc.stdin.write(f.tobytes())
    enc.stdin.close(); enc.wait()
    print("done", out)


if __name__ == "__main__":
    main()

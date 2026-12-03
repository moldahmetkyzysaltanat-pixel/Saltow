"""Reels #3 — trend 'who do you call when you're sad?' -> prayer mat. Music from reference video.
run from scratchpad dir: render3.py OUT.mp4 [ta tb]"""
import sys, subprocess, math
sys.path.insert(0, "build"); sys.path.insert(0, "v2")
import numpy as np, cv2
from PIL import Image, ImageDraw
import render as R
import render2 as R2
from render import (W, H, LIME, WHITE, font, ease_out, ease_io, lerp, text_img, glow, place, pop_state,
                    select_box, pill, confetti, chevron, grade)

U = "/root/.claude/uploads/fab92d7f-bb86-5aff-9f79-f7a3de782fe4/"
REF = U + "09a8c175-2432497428241157175.mp4"
FPS = 30
TOTAL = 10.5
DROP = 5.26

SHOTS = [
    dict(t0=0.00, t1=2.70, src="v3/air150.mp4", ss=0.0, dfps=150, speed=(0.38, 0.38), z=(1.0, 1.08), c=((.5, .5), (.5, .5)), size=(1080, 1920)),
    dict(t0=2.70, t1=DROP, src="v3/air150.mp4", ss=1.03, dfps=150, speed=(0.36, 0.36), z=(1.32, 1.5), c=((.56, .42), (.58, .4)), size=(1080, 1920), ramp_dark=0.4),
    dict(t0=DROP, t1=7.60, src="v3/dl/drive.bin", ss=0.0, dfps=30, speed=(1.4, 0.7), z=(1.0, 1.06), c=((.5, .5), (.5, .48)), size=(1215, 2160), tin="zoom"),
    dict(t0=7.60, t1=8.60, src="v3/dl/drive.bin", ss=4.4, dfps=30, speed=(0.6, 0.6), z=(1.9, 2.05), c=((.56, .3), (.56, .31)), size=(1215, 2160), tin="zoom"),
    dict(t0=8.60, t1=TOTAL, src="v3/dl/drive.bin", ss=5.6, dfps=30, speed=(0.8, 0.8), z=(1.15, 1.02), c=((.5, .5), (.5, .5)), size=(1215, 2160), dark=0.45, e="out", tin="zoom"),
]


def decode(shot):
    sw, sh = shot["size"]
    sp = shot.get("speed", (1, 1))
    need = (shot["t1"] - shot["t0"]) * max(sp) + 0.3
    cmd = ["ffmpeg", "-v", "error", "-ss", str(shot["ss"]), "-t", f"{need:.2f}", "-i", shot["src"],
           "-vf", f"fps={shot['dfps']},scale={sw}:{sh}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    fs = sw * sh * 3
    return [np.frombuffer(raw[i:i + fs], np.uint8).reshape(sh, sw, 3) for i in range(0, len(raw) - fs + 1, fs)]


_T = [0.0]


def boxed(ov, d, txt, cx, cy, t_in, t_out, size=112):
    s, a = pop_state(_T[0], t_in, t_out)
    im = text_img(txt, font("black", size))
    place(ov, im, cx, cy, s, a)
    if a > 0:
        select_box(ov, d, cx, cy, (im.width - 60) * s + 56, (im.height - 60) * s + 40, (_T[0] - t_in - 0.05) / 0.35, a)
    return im


def graphics(ov, t):
    _T[0] = t
    d = ImageDraw.Draw(ov)
    F_SMALL = font("b", 48)

    # HOOK: visible from the very first frame
    if t < DROP:
        to = DROP - 0.08
        s, a = pop_state(t, -0.2, to, dur=0.25)
        place(ov, text_img("мұңайғанда", F_SMALL, LIME), W / 2, 400, s, a)
        boxed(ov, d, "КІМГЕ", W / 2, 520, -0.25, to, 140)
        s2, a2 = pop_state(t, 0.35, to)
        place(ov, glow(pill("ХАБАРЛАСАСЫҢ?", font("black", 76)), 22, 0.5, key="hab"), W / 2, 690, s2, a2)
        confetti(d, t, min(1, (t + 0.3) * 3) * (1 - ease_io((t - 4.9) / 0.3)))

    # DROP: answer
    if DROP <= t < 7.6:
        to = 7.55
        s, a = pop_state(t, DROP + 0.05, to)
        place(ov, text_img("ал Аллаға", F_SMALL, LIME), W / 2, 400, s, a)
        boxed(ov, d, "ХАБАРЛАСТЫҢ", W / 2, 520, DROP + 0.12, to, 86)
        s2, a2 = pop_state(t, DROP + 0.45, to)
        place(ov, glow(pill("БА?", font("black", 90)), 22, 0.5, key="ba"), W / 2, 670, s2 * (1 + 0.03 * math.sin(t * 9)), a2)
        confetti(d, t, a)

    # product detail
    if 7.6 <= t < 8.6:
        to = 8.56
        s, a = pop_state(t, 7.62, to, dur=0.22)
        place(ov, text_img("алтын өрнекті", F_SMALL, LIME), W / 2, 400, s, a)
        boxed(ov, d, "ЖАЙНАМАЗ", W / 2, 520, 7.68, to, 120)

    # CTA: sale + share + follow
    if t >= 8.6:
        t0 = 8.62
        s1, a1 = pop_state(t, t0, dur=0.22)
        place(ov, text_img("тапсырыс беру үшін", F_SMALL, LIME), W / 2, 500, s1, a1)
        boxed(ov, d, "DIRECT-ке", W / 2, 620, t0 + 0.08, None, 116)
        s2, a2 = pop_state(t, t0 + 0.3, dur=0.24)
        place(ov, glow(pill("«ЖАЙНАМАЗ» деп жазыңыз", font("black", 56)), 20, 0.5, key="ctaj"), W / 2, 775, s2, a2)
        s3, a3 = pop_state(t, t0 + 0.6, dur=0.24)
        place(ov, text_img("Жақыныңызға жіберіңіз · Жазылыңыз", font("sb", 46)), W / 2, 900, s3, a3 * 0.95)
        if t > t0 + 0.7:
            for i in range(3):
                ph = ((t - t0 - 0.7) * 1.8 - i * 0.22) % 1.0
                al = math.sin(ph * math.pi) * min(1, (t - t0 - 0.7) * 4)
                chevron(d, W / 2, 1030 + i * 60, 50, LIME + (int(255 * al),))
        confetti(d, t, min(1, (t - t0) * 4))


def main():
    out = sys.argv[1]
    ta = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
    tb = float(sys.argv[3]) if len(sys.argv) > 3 else TOTAL
    nfr = int(round(TOTAL * FPS))
    f0, f1 = int(round(ta * FPS)), min(nfr, int(round(tb * FPS)))
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-ss", f"{ta}", "-t", f"{(f1 - f0) / FPS}", "-i", "v3/music.wav",
           "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high",
           "-level", "4.2", "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
           "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", "-shortest", out]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for shot in SHOTS:
        a, b = int(round(shot["t0"] * FPS)), int(round(shot["t1"] * FPS))
        if b <= f0 or a >= f1:
            continue
        frames = decode(shot)
        dur = shot["t1"] - shot["t0"]
        e = {"out": ease_out}.get(shot.get("e"))
        for fi in range(max(a, f0), min(b, f1)):
            lt = (fi - a) / FPS
            t = fi / FPS
            sh = dict(shot)
            if e:  # eased camera: remap progress
                x = e(lt / dur); sh["z"] = (lerp(*shot["z"], x),) * 2
            f, M, idx = R2.shot_frame(sh, frames, shot["dfps"], lt, dur)
            if shot.get("ramp_dark"):
                k = shot["ramp_dark"] * ease_io(lt / dur)
                f = (f.astype(np.float32) * (1 - k)).astype(np.uint8)
            f = grade(f)
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            graphics(ov, t)
            o = np.asarray(ov, dtype=np.float32)
            al = o[..., 3:4] / 255.0
            f = (f.astype(np.float32) * (1 - al) + o[..., :3] * al).astype(np.uint8)
            enc.stdin.write(f.tobytes())
        del frames
    enc.stdin.close(); enc.wait()
    print("done", out)


if __name__ == "__main__":
    main()

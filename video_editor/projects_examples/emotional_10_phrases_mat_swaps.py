"""10 phrases synced to the 10 mat swaps of one continuous clip. NEON style + growth rules."""
import math, os, subprocess, sys
import numpy as np, cv2
sys.path.insert(0, "/tmp/claude-0/-home-user-Saltow/ff4d6f8e-eeda-5c24-9b8f-32a0a8602af8/scratchpad/p10/work")
import build10n as T10            # NEON text block (text_sprite), helpers M, N
M, N = T10.M, T10.N
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
SRC_LEN = 20.06
HOLD = 2.4                                    # final pause after the last mat settles
TOTAL = SRC_LEN + HOLD
# phrase i changes at the middle of each mat swap
CHANGE = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.05, 14.1, 16.0, 18.1, TOTAL]
SWAPS = [(1.6, 2.4), (3.7, 4.3), (5.6, 6.4), (7.7, 8.3), (9.6, 10.4), (11.7, 12.3), (13.85, 14.4), (15.7, 16.3), (17.85, 18.4)]
clamp, eo, eio = T10.clamp, T10.eo, T10.eio

def main(out):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
                            "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709",
                            "-colorspace", "bt709", out], stdin=subprocess.PIPE)
    rd = subprocess.Popen(["ffmpeg", "-v", "error", "-i", os.path.join(P, "src.mov"), "-vf",
                           "scale=1080:1920,fps=30,eq=contrast=1.03:saturation=1.03", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"],
                          stdout=subprocess.PIPE, bufsize=10 ** 8)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * .7)) ** 2 + ((yy - H / 2) / (H * .7)) ** 2)
    vig = (1 - .38 * np.clip(r - .3, 0, 1) ** 1.4)[..., None]
    band = (1 - .38 * np.exp(-((yy - 1250) / 320) ** 2))[..., None]
    sprs = [M.Spr(T10.text_sprite(i)) for i in range(10)]
    hook = M.Spr(N.label("өмірдің 10 сәтінде · жайнамазға орал", 44))
    cta = M.Spr(N.follow_cta(sub="сақтап қойыңыз · жақыныңызға жіберіңіз"))
    last = None
    for n in range(int(round(TOTAL * FPS))):
        te = n / FPS
        if te < SRC_LEN:
            b = rd.stdout.read(W * H * 3)
            if len(b) == W * H * 3: last = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        fr = last.astype(np.float32)
        # slow push during the final hold (no freeze feeling)
        if te > SRC_LEN - 1.0:
            z = 1 + .06 * eio((te - (SRC_LEN - 1.0)) / (HOLD + 1.0))
            fr = cv2.warpAffine(fr, cv2.getRotationMatrix2D((W / 2, H / 2), 0, z), (W, H), borderMode=cv2.BORDER_REFLECT)
        fr = fr * vig * band
        if te > TOTAL - 1.9: fr *= 1 - .5 * eio((te - (TOTAL - 1.9)) / 1.9)
        # hook line (visible from frame 1)
        if te < 4.0: M.blit(fr, hook, W / 2, 380, 1, clamp(te / .15) * clamp((4.0 - te) / .4))
        # progress dots
        cur = max(i for i in range(10) if te >= CHANGE[i])
        if .1 < te < TOTAL - 1.6:
            for j in range(10):
                x = W / 2 + (j - 4.5) * 46; y = 300
                if j < cur: cv2.circle(fr, (int(x), y), 9, N.LIME[::-1], -1, cv2.LINE_AA)
                elif j == cur: cv2.circle(fr, (int(x), y), 14, N.LIME[::-1], -1, cv2.LINE_AA)
                else: cv2.circle(fr, (int(x), y), 9, (235, 235, 235), 2, cv2.LINE_AA)
        # phrase for the current mat: quick reveal at the swap, fades just before the next swap
        for i in range(10):
            a0, a1 = CHANGE[i], CHANGE[i + 1]
            if a0 <= te < a1:
                k_in = clamp((te - a0 - (0.05 if i == 0 else 0.0)) / .45)
                k_out = 1.0 if i == 9 else clamp((a1 - te) / .25)
                T10.reveal(fr, sprs[i], W / 2, 1180, k_in, k_out)
        if te > TOTAL - 1.5:
            d = te - (TOTAL - 1.5)
            M.blit(fr, cta, W / 2, 1480, .96 + .04 * eo(d / .4), clamp(d / .25))
        if te < .2: fr *= eo(te / .2)
        enc.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); rd.kill()

if __name__ == "__main__":
    print("total", TOTAL)
    main(sys.argv[1])

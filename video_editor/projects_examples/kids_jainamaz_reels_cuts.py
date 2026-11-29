import sys, numpy as np, wave
sys.path.insert(0, "/home/user/Saltow/video_editor")
from vedit import audio as A
SR = A.SR
CUTS = [(0.30, 0.95), (5.66, 6.46), (14.26, 14.54), (17.16, 17.44), (18.20, 18.48), (20.94, 21.24), (21.86, 22.62)]
def cut(x, xf):
    keep, cur = [], 0.0
    for a, b in CUTS: keep.append((cur, a)); cur = b
    keep.append((cur, len(x) / SR))
    out = []
    f = int(xf * SR)
    for k, (a, b) in enumerate(keep):
        seg = x[int(round(a * 30) / 30 * SR):int(round(b * 30) / 30 * SR)].copy()   # frame-aligned like the video
        if k > 0: seg[:f] *= np.linspace(0, 1, f)
        if k < len(keep) - 1: seg[-f:] *= np.linspace(1, 0, f)
        out.append(seg)
    return np.concatenate(out)
v = cut(A.read_wav("voice_p.wav"), .012); m = cut(A.read_wav("music.wav"), .05); s = cut(A.read_wav("sfx.wav"), .01)
A.write_wav("voice_c.wav", v); A.write_wav("music_c.wav", m); A.write_wav("sfx_c.wav", s)
print("len", len(v) / SR)

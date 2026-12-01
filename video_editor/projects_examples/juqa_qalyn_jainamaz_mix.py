import sys, subprocess, numpy as np
sys.path.insert(0, "/home/user/Saltow/video_editor")
from vedit import audio as A
SR = A.SR; TOTAL = 56.9; CUTS = [(0.00, 0.76), (6.41, 6.73), (12.41, 12.97), (32.80, 33.36), (36.92, 37.36), (37.64, 38.94), (42.12, 42.82), (43.66, 44.96), (48.08, 48.64), (49.56, 50.24), (51.52, 52.44), (53.72, 54.02)]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "voice_raw.wav", "-af",
    "afftdn=nr=8:nf=-50,highpass=f=90,lowshelf=f=250:g=-3,equalizer=f=3000:t=q:w=0.9:g=3,highshelf=f=6000:g=2.5,"
    "acompressor=threshold=-24dB:ratio=2.5:attack=5:release=150:makeup=2", "-ar", str(SR), "-ac", "1", "voice.wav"], check=True)
N = int(TOTAL * SR)
GATE = [(0.0, 0.80), (7.72, 7.92), (12.64, 12.80), (27.56, 27.72), (55.28, TOTAL)]
v = A.read_wav("voice.wav")[:N]; v = np.pad(v, (0, N - len(v)))
for a_, b_ in GATE:
    i0, i1 = int(a_ * SR), min(N, int(b_ * SR)); f = int(.015 * SR)
    g = np.full(i1 - i0, .06, np.float32); g[:f] = np.linspace(1, .06, f); g[-f:] = np.linspace(.06, 1, f)
    if b_ >= TOTAL: g[-f:] = .06
    v[i0:i1] *= g
m = A.read_wav("music_raw.wav")[:N]; m = np.pad(m, (0, N - len(m)))
m *= 10 ** (-29 / 20) / (np.sqrt(np.mean(m ** 2)) + 1e-9)
m = A.duck(v, m, -12)
sfx = np.zeros(N, np.float32)
def put(x, t, g):
    i = int(t * SR); n = min(len(x), N - i); sfx[i:i + n] += x[:n] * g
for t in (2.66, 13.10, 16.38, 29.56, 36.80): put(A.whoosh(.45), t - .22, .14)
for t in (1.10, 4.62, 5.80, 8.48, 9.12, 10.28, 11.26, 14.98, 18.56, 19.10, 20.28, 21.76, 23.44, 28.32, 29.58, 32.30, 34.46, 34.92, 38.96, 40.70, 42.86, 45.58, 46.44, 48.66, 52.46): put(A.pop(), t, .13)
for t in np.arange(33.96, 34.5, .06): put(A.pop()[:int(.03 * SR)], t, .06)
for t in np.arange(44.96, 45.5, .06): put(A.pop()[:int(.03 * SR)], t, .06)
put(A.ding(), 55.4, .28)
def cut(x, xf):
    keep, cur = [], 0.0
    for a, b in CUTS: keep.append((cur, a)); cur = b
    keep.append((cur, len(x) / SR)); keep = [(p, q) for p, q in keep if q - p > .05]; f = int(xf * SR); out = []
    for k, (a, b) in enumerate(keep):
        seg = x[int(round(a * 30) / 30 * SR):int(round(b * 30) / 30 * SR)].copy()
        if k > 0: seg[:f] *= np.linspace(0, 1, f)
        if k < len(keep) - 1: seg[-f:] *= np.linspace(1, 0, f)
        out.append(seg)
    return np.concatenate(out)
A.write_wav("voice_c.wav", cut(v, .012)); A.write_wav("music_c.wav", cut(m, .06)); A.write_wav("sfx_c.wav", cut(sfx, .01))

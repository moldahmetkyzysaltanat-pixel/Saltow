import sys, subprocess, numpy as np
sys.path.insert(0, "/home/user/Saltow/video_editor")
from vedit import audio as A
SR = A.SR; TOTAL = 58.1; CUTS = [(0.00, 0.56), (9.86, 10.28), (17.46, 18.74), (21.60, 22.00), (24.56, 25.28), (27.04, 27.60), (29.32, 30.36), (35.80, 36.48), (40.66, 41.40), (44.60, 45.50), (47.50, 48.86), (52.46, 53.62)]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "voice_raw.wav", "-af",
    "afftdn=nr=8:nf=-50,highpass=f=90,lowshelf=f=250:g=-3,equalizer=f=3000:t=q:w=0.9:g=3,highshelf=f=6000:g=2.5,"
    "acompressor=threshold=-24dB:ratio=2.5:attack=5:release=150:makeup=2", "-ar", str(SR), "-ac", "1", "voice.wav"], check=True)
N = int(TOTAL * SR)
GATE = [(0.0, 0.60), (2.92, 3.04), (6.20, 6.44), (11.08, 11.26), (12.28, 12.46), (56.62, TOTAL)]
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
for t in (2.38, 12.40, 18.74, 32.14, 34.64, 38.42): put(A.whoosh(.45), t - .22, .14)
for t in (0.90, 4.26, 5.34, 7.82, 8.62, 9.24, 10.46, 15.24, 20.76, 22.00, 22.92, 26.28, 26.88, 28.38, 33.46, 34.64, 36.50, 37.78, 38.42, 41.60, 42.98, 45.52, 49.70, 50.18, 53.66, 54.82): put(A.pop(), t, .13)
for t in np.arange(37.08, 37.6, .06): put(A.pop()[:int(.03 * SR)], t, .06)
for t in np.arange(49.32, 49.8, .06): put(A.pop()[:int(.03 * SR)], t, .06)
put(A.ding(), 56.6, .28)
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

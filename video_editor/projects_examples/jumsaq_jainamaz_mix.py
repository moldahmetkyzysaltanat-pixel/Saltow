import sys, subprocess, numpy as np
sys.path.insert(0, "/home/user/Saltow/video_editor")
from vedit import audio as A
SR = A.SR; TOTAL = 37.4; CUTS = [(0.00, 1.00), (6.06, 6.52), (7.26, 8.22), (9.48, 10.64), (13.50, 14.26), (17.52, 17.78), (20.98, 21.22), (22.38, 23.22), (24.80, 25.30), (33.12, 33.38)]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "voice_raw.wav", "-af",
    "afftdn=nr=8:nf=-50,highpass=f=90,lowshelf=f=250:g=-3,equalizer=f=3000:t=q:w=0.9:g=3,highshelf=f=6000:g=2.5,"
    "acompressor=threshold=-24dB:ratio=2.5:attack=5:release=150:makeup=2", "-ar", str(SR), "-ac", "1", "voice.wav"], check=True)
N = int(TOTAL * SR)
GATE = [(0.0, 1.06), (16.64, 16.86), (29.52, 29.80), (31.88, 32.16), (35.80, TOTAL)]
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
for t in (2.75, 11.94, 31.78): put(A.whoosh(.45), t - .22, .14)
for t in (1.35, 3.70, 5.10, 8.76, 10.64, 12.72, 14.30, 14.72, 15.72, 19.18, 20.04, 21.36, 23.40, 26.28, 28.36, 31.20, 32.0, 34.10): put(A.pop(), t, .13)
for t in np.arange(30.64, 31.2, .06): put(A.pop()[:int(.03 * SR)], t, .06)
for t in np.arange(33.40, 33.9, .06): put(A.pop()[:int(.03 * SR)], t, .06)
put(A.ding(), 35.9, .28)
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

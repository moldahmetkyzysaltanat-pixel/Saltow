import sys, subprocess, numpy as np
sys.path.insert(0, "/home/user/Saltow/video_editor")
from vedit import audio as A
SR = A.SR; TOTAL = 29.4; CUTS = [(11.10, 12.00), (15.40, 15.78)]
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "voice_raw.wav", "-af",
    "highpass=f=90,lowshelf=f=250:g=-3,equalizer=f=3000:t=q:w=0.9:g=3,highshelf=f=6000:g=2.5,"
    "acompressor=threshold=-24dB:ratio=2.5:attack=5:release=150:makeup=2", "-ar", str(SR), "-ac", "1", "voice.wav"], check=True)
N = int(TOTAL * SR)
v = A.read_wav("voice.wav")[:N]; v = np.pad(v, (0, N - len(v)))
m = A.read_wav("music_raw.wav")[:N]; m = np.pad(m, (0, N - len(m)))
m *= 10 ** (-29 / 20) / (np.sqrt(np.mean(m ** 2)) + 1e-9)
m = A.duck(v, m, -12)
sfx = np.zeros(N, np.float32)
def put(x, t, g):
    i = int(t * SR); n = min(len(x), N - i); sfx[i:i + n] += x[:n] * g
for t in (2.2, 9.42, 11.92, 13.58, 17.12, 20.36, 23.5): put(A.whoosh(.45), t - .22, .14)
for t in (2.30, 5.84, 6.18, 7.00, 8.40, 9.5, 12.2, 13.65, 15.1, 17.84, 20.3, 21.78, 23.6, 25.1, 27.0): put(A.pop(), t, .13)
for t in np.arange(18.86, 19.4, .06): put(A.pop()[:int(.03 * SR)], t, .06)
for t in np.arange(20.66, 21.2, .06): put(A.pop()[:int(.03 * SR)], t, .06)
put(A.ding(), 26.4, .28)
def cut(x, xf):
    keep, cur = [], 0.0
    for a, b in CUTS: keep.append((cur, a)); cur = b
    keep.append((cur, len(x) / SR)); f = int(xf * SR); out = []
    for k, (a, b) in enumerate(keep):
        seg = x[int(round(a * 30) / 30 * SR):int(round(b * 30) / 30 * SR)].copy()
        if k > 0: seg[:f] *= np.linspace(0, 1, f)
        if k < len(keep) - 1: seg[-f:] *= np.linspace(1, 0, f)
        out.append(seg)
    return np.concatenate(out)
A.write_wav("voice_c.wav", cut(v, .012)); A.write_wav("music_c.wav", cut(m, .06)); A.write_wav("sfx_c.wav", cut(sfx, .01))

"""Mix: cleaned VO + soft ambient pad + subtle SFX -> build/mix.wav (48 kHz stereo)."""
import numpy as np, wave, subprocess

SR = 48000
TOTAL = 26.0
N = int(TOTAL * SR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)


def read_wav(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def db(x):
    return 10 ** (x / 20)


vo = np.zeros(N, np.float32)
v = read_wav("build/vo_clean.wav")
vo[:len(v)] = v

# ---- ambient pad: D minor  i - VI - III - VII, warm and quiet ----
def note(m):
    return 440 * 2 ** ((m - 69) / 12)

chords = [[50, 57, 62, 65], [46, 53, 58, 62], [41, 53, 57, 60], [48, 55, 60, 64]]
pad = np.zeros(N)
seg = 3.25
for i in range(int(np.ceil(TOTAL / seg)) + 1):
    ch = chords[i % 4]
    s0 = i * seg
    a = int(max(0, s0 - 0.6) * SR); b = min(N, int((s0 + seg + 0.8) * SR))
    if a >= N:
        break
    tt = t[a:b] - (s0 - 0.6)
    L = (seg + 1.4)
    env = np.clip(tt / 0.9, 0, 1) * np.clip((L - tt) / 0.9, 0, 1)
    env = env ** 1.5
    sig = np.zeros(b - a)
    for m in ch:
        f = note(m)
        for det in (-0.12, 0.12):
            ff = f * 2 ** (det / 12)
            ph = rng.uniform(0, 6.28)
            sig += np.sin(2 * np.pi * ff * t[a:b] + ph) + 0.25 * np.sin(4 * np.pi * ff * t[a:b] + ph)
    sub = np.sin(2 * np.pi * note(ch[0] - 12) * t[a:b]) * 0.8
    pad[a:b] += (sig / 10 + sub * 0.35) * env
# gentle lowpass via moving average + slow tremolo for "air"
k = 9
pad = np.convolve(pad, np.ones(k) / k, mode="same")
pad *= 1 + 0.08 * np.sin(2 * np.pi * 0.25 * t)
pad = pad / (np.abs(pad).max() + 1e-9)

# sidechain-ish ducking under voice
venv = np.abs(vo)
win = int(0.08 * SR)
venv = np.convolve(venv, np.ones(win) / win, mode="same")
duck = 1 - 0.45 * np.clip(venv / (venv.max() * 0.35), 0, 1)
music = pad * duck * db(-21)
# fade music in/out
music *= np.clip(t / 0.4, 0, 1) * np.clip((TOTAL - t) / 1.2, 0, 1)
# lift music a bit in the CTA (voice is done)
music *= 1 + 0.6 * np.clip((t - 22.6) / 0.6, 0, 1)

# ---- SFX ----
sfx = np.zeros(N)


def add(sig, at, gain_db):
    a = int(at * SR)
    b = min(N, a + len(sig))
    if a < N:
        sfx[a:b] += sig[: b - a] * db(gain_db)


def whoosh(dur=0.45):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    out = np.zeros(n)
    # sweeping one-pole lowpass
    tt = np.arange(n) / n
    cut = 300 + 5000 * np.sin(np.pi * tt) ** 2
    alpha = 1 - np.exp(-2 * np.pi * cut / SR)
    y = 0.0
    for i in range(n):
        y += alpha[i] * (x[i] - y)
        out[i] = y
    env = np.sin(np.pi * tt) ** 2
    out *= env
    return out / (np.abs(out).max() + 1e-9)


def pop(f0=900, f1=420, dur=0.07):
    n = int(dur * SR); tt = np.arange(n) / SR
    f = f0 + (f1 - f0) * tt / dur
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / (dur / 4))
    return s


def tick():
    n = int(0.02 * SR); tt = np.arange(n) / SR
    return np.sin(2 * np.pi * 2400 * tt) * np.exp(-tt / 0.004)


W = whoosh()
for at in (1.12, 15.83, 22.42):
    add(W, at, -20)
for at in (0.08, 10.95, 14.92, 18.24, 20.64, 22.75):
    add(pop(), at, -17)
for i in range(6):
    add(tick(), 19.38 + i * 0.12, -24)
for at in (11.9, 12.0, 12.1):
    add(tick(), at, -26)

mix = vo + music + sfx
st = np.stack([mix, mix], 1)
# tiny stereo width on music/sfx only
st[:, 0] += (music * 0.08)
st[:, 1] -= (music * 0.08)
st /= max(1.0, np.abs(st).max() / 0.95)
pcm = (st * 32767).astype(np.int16)
with wave.open("build/mix_raw.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "build/mix_raw.wav", "-af",
                "loudnorm=I=-14:TP=-1.0:LRA=8,aresample=48000", "-ar", "48000", "build/mix.wav"], check=True)
print("ok")

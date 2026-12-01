"""Original soft piano + pad + felt pulse, chords locked to the shot changes (p15)."""
import sys, numpy as np, wave
SR = 48000; TOTAL = 56.9; N = int(TOTAL * SR)
rng = np.random.default_rng(4)
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def piano(m, dur, vel):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
    tone = sum(a * np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6.28)) * np.exp(-t * (1.6 + k * 1.1))
               for k, a in ((1, 1), (2, .45), (3, .22), (4, .12), (5, .06)))
    att = np.minimum(1, t / .006)
    return (tone * att * vel * .22).astype(np.float32)
def pad(ms, dur, vel):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for m in ms:
        for det in (-.15, .15):
            x += np.sin(2 * np.pi * hz(m) * (1 + det / 100) * t + rng.uniform(0, 6.28)).astype(np.float32)
    env = np.minimum(1, t / .9) * np.minimum(1, (dur - t) / .9)
    return x * env * vel * .018
out = np.zeros(N + SR * 4, np.float32)
def put(x, at):
    i = int(at * SR); out[i:i + len(x)] += x[:len(out) - i]
CH = [[57, 60, 64], [53, 57, 60], [48, 55, 60, 64], [52, 55, 59], [53, 57, 60],
      [52, 55, 60], [50, 53, 57], [53, 57, 60, 65], [55, 60, 62], [48, 55, 60, 64, 67]]  # Am F C Em F C/E Dm F Gsus C
STARTS = [0.76, 6.62, 13.10, 16.38, 24.60, 29.56, 36.88, 42.66, 48.64, 53.72]
L = 2.6
for i, ch in enumerate(CH):
    t0 = STARTS[i]; vel = .45 + .055 * i
    dur = 3.2 if i == 9 else STARTS[i + 1] - t0
    put(piano(ch[0] - 12, 3.5, vel * 1.1), t0)                       # bass
    arp = sorted(ch)[1:] + [ch[1] + 12] if i < 9 else [60, 64, 67, 72, 76]
    steps = list(np.arange(.3, dur - .2, .3))[:24] if i < 9 else [.5, 1.0, 1.5, 2.1, 2.8]
    for k, (st, m) in enumerate(zip(steps, arp + arp)):
        put(piano(m + 12, 2.6, vel * (.75 if k % 2 else .9)), t0 + st)
    if i >= 2: put(pad([m + 12 for m in ch], dur + .8, .6 + .06 * i), t0 - .2)
    if i == 8: put(piano(65 + 12, 2.0, .5), t0 + 1.6)               # suspension before resolution
    if i == 9:
        put(pad([48, 55, 60, 64, 67, 72], 4.4, 1.3), t0)            # swell on "victory"
        put(piano(84, 3.5, .5), t0 + 3.2)                            # last high note in the pause
# soft modern pulse (felt kick + shaker) from the 2nd chord to the end card, 100 bpm
def kick():
    n = int(.25 * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * (48 + 60 * np.exp(-t * 30)) * t) * np.exp(-t * 14) * .5).astype(np.float32)
def shk():
    n = int(.06 * SR); return (rng.standard_normal(n) * np.exp(-np.arange(n) / SR * 60) * .05).astype(np.float32)
bt = 60 / 100
for k, tb in enumerate(np.arange(2.66, 55.4, bt)):
    put(kick() * (.8 if k % 2 == 0 else .45), tb)
    put(shk(), tb + bt / 2)
# simple reverb (FFT convolution with decaying noise)
ir_n = int(2.8 * SR); ir = rng.standard_normal(ir_n).astype(np.float32) * np.exp(-np.arange(ir_n) / SR * 2.4)
ir /= np.sqrt(np.sum(ir ** 2))
L2 = 1 << int(np.ceil(np.log2(len(out) + ir_n)))
wet = np.fft.irfft(np.fft.rfft(out, L2) * np.fft.rfft(ir, L2), L2)[:len(out)].astype(np.float32)
mix = out * .75 + wet * .45
mix = mix[:N]
mix[-int(1.2 * SR):] *= np.linspace(1, 0, int(1.2 * SR)) ** 1.5
mix[:int(.4 * SR)] *= np.linspace(0, 1, int(.4 * SR))
mix /= np.max(np.abs(mix)) + 1e-9; mix *= .8
st = np.stack([mix, np.roll(mix, int(.012 * SR)) * .97], 1)          # light stereo width
w = wave.open("music_raw.wav", "wb"); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((np.clip(st, -1, 1) * 32767).astype(np.int16).tobytes()); w.close()
print("ok", len(mix) / SR)

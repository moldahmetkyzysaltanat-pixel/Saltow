"""Voice (piper, Kazakh) + music bed + timings for every reel.
usage: python3 build_audio.py MODEL.onnx SPEAKER WORKDIR [days...]"""
import json, subprocess, sys, wave, os
import numpy as np

MODEL, SPK, WORK = sys.argv[1], sys.argv[2], sys.argv[3]
ONLY = set(map(int, sys.argv[4:]))
SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
scripts = json.load(open(os.path.join(HERE, 'scripts.json')))
os.makedirs(WORK, exist_ok=True)
rng = np.random.default_rng(7)


def tts(text, path):
    subprocess.run(['piper', '-m', MODEL, '-s', SPK, '--length-scale', '0.95', '--sentence-silence', '0.25', '-f', path],
                   input=text.encode(), check=True, capture_output=True)
    w = wave.open(path)
    sr, n = w.getframerate(), w.getnframes()
    x = np.frombuffer(w.readframes(n), '<i2').astype(np.float32) / 32768
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr)) * sr / SR, np.arange(len(x)), x)
    # trim silence at the ends
    idx = np.where(np.abs(x) > 0.01)[0]
    return x[max(0, idx[0] - 800): idx[-1] + 2000] if len(idx) else x


def tone(f, d, v, kind='sine', att=0.01):
    tt = np.arange(int(d * SR)) / SR
    ph = 2 * np.pi * f * tt
    s = np.sin(ph) if kind == 'sine' else 2 / np.pi * np.arcsin(np.sin(ph))
    env = np.minimum(1, tt / att) * np.exp(np.log(1e-3) * tt / d)
    return s * env * v


def music(total, starts):
    out = np.zeros(int(SR * (total + 2)))
    chords = [[220, 261.6, 329.6], [174.6, 220, 261.6], [130.8, 164.8, 196], [196, 246.9, 293.7]]
    b = 0
    while b * 4 < total:
        c = chords[b % 4]
        i = int(b * 4 * SR)
        for f in c:
            s = tone(f / 2, 4.6, .05, 'sine', 1.2)
            out[i:i + len(s)] += s[:len(out) - i]
        for j in range(8):
            f = c[[0, 1, 2, 1, 2, 1, 0, 2][j]] * 2
            k = int((b * 4 + j * .5) * SR)
            if k >= len(out):
                continue
            s = tone(f, 1.4, .028, 'tri', .005)
            out[k:k + len(s)] += s[:len(out) - k]
        b += 1
    for st in starts[1:]:  # soft whoosh on every cut
        n = int(.5 * SR)
        nz = rng.uniform(-1, 1, n)
        nz = np.convolve(nz, np.ones(30) / 30, 'same')
        env = np.sin(np.linspace(0, np.pi, n)) ** 2
        k = int(max(0, st - .2) * SR)
        out[k:k + n] += (nz * env * .25)[:len(out) - k]
    return out


for sc in scripts:
    d = sc['day']
    if ONLY and d not in ONLY:
        continue
    voices, tm, cur = [], [], 0.0
    for bi, b in enumerate(sc['beats']):
        v = tts(b['say'], f'{WORK}/d{d}_{bi}.wav')
        vd = len(v) / SR
        lead = .3 if bi == 0 else .1
        s = cur
        e = s + lead + vd + (.9 if bi == len(sc['beats']) - 1 else .45)
        tm.append({'s': round(s, 3), 'e': round(e, 3), 'v': round(vd, 3), 'vs': round(s + lead, 3)})
        voices.append((s + lead, v))
        cur = e
    total = cur
    mix = music(total, [m['s'] for m in tm]) * .9
    for st, v in voices:
        k = int(st * SR)
        mix[k:k + len(v)] += v * .95
    mix = mix[:int(total * SR)]
    f = int(.6 * SR)
    mix[-f:] *= np.linspace(1, 0, f)
    mix = mix / max(1e-6, np.abs(mix).max()) * .9
    w = wave.open(f'{WORK}/day{d:02d}.wav', 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes()); w.close()
    json.dump(tm, open(f'{WORK}/day{d:02d}.json', 'w'))
    print(d, round(total, 1))

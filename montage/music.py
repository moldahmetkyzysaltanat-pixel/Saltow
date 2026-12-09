"""Мерекелік фондық музыка + SFX (numpy-мен синтез, лицензиясыз, өзіміздікі).

100 BPM, C – Am – F – G. Қоңырау (glockenspiel) арпеджио, жұмсақ пэд, бас, жеңіл ритм.
Кадр ауысқанда — whoosh, соңғы карточка алдында — riser + impact, батырмада — click.
"""
import wave

import numpy as np

SR = 44100
BPM = 100
BEAT = 60 / BPM

CHORDS = [  # (root midi, chord tones)
    (48, [60, 64, 67, 71]),  # Cmaj7
    (45, [57, 60, 64, 67]),  # Am7
    (41, [53, 57, 60, 64]),  # Fmaj7
    (43, [55, 59, 62, 67]),  # G
]

rng = np.random.default_rng(7)


def mf(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def lowpass(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def highpass(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (cutoff / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X, len(x))


def add(buf, sig, t):
    i = int(t * SR)
    if i >= len(buf) or i + len(sig) <= 0:
        return
    if i < 0:
        sig, i = sig[-i:], 0
    n = min(len(sig), len(buf) - i)
    buf[i:i + n] += sig[:n]


def bell(freq, dur=1.6, amp=0.2):
    t = np.arange(int(dur * SR)) / SR
    parts = [(1, 1.0, 1.6), (2.76, 0.35, 3.5), (5.40, 0.15, 6), (8.93, 0.06, 9)]
    s = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * d) for r, a, d in parts)
    s *= np.minimum(t / 0.003, 1)
    return amp * s


def pad(freqs, dur, amp=0.05):
    t = np.arange(int(dur * SR)) / SR
    s = np.zeros_like(t)
    for f in freqs:
        for det in (-0.12, 0.12):
            ff = f * 2 ** (det / 12)
            s += np.sin(2 * np.pi * ff * t) + 0.25 * np.sin(4 * np.pi * ff * t + 0.3)
    env = np.minimum(t / 0.5, 1) * np.minimum((dur - t) / 0.6, 1)
    return amp * s * np.clip(env, 0, 1) / len(freqs)


def bass(freq, dur, amp=0.22):
    t = np.arange(int(dur * SR)) / SR
    s = np.tanh(1.6 * np.sin(2 * np.pi * freq * t)) * np.exp(-t * 2.2)
    return amp * s * np.minimum(t / 0.005, 1)


def kick(amp=0.35):
    t = np.arange(int(0.35 * SR)) / SR
    f = 45 + 85 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return amp * np.sin(ph) * np.exp(-t * 9)


def hat(amp=0.035, dur=0.05):
    n = rng.standard_normal(int(dur * SR))
    n = np.diff(np.concatenate([[0], n]))
    t = np.arange(len(n)) / SR
    return amp * n * np.exp(-t * 70)


def shaker(amp=0.018):
    n = highpass(rng.standard_normal(int(0.09 * SR)), 6000)
    t = np.arange(len(n)) / SR
    return amp * n * np.sin(np.pi * t / t[-1]) ** 2


def whoosh(dur=0.55, amp=0.16, center=0.6):
    """Шу + жылжымалы фильтр (кесінді-кесінді FFT)."""
    n = rng.standard_normal(int(dur * SR))
    out = np.zeros_like(n)
    hop = 1024
    win = np.hanning(hop * 2)
    for i in range(0, len(n) - hop * 2, hop):
        p = i / len(n)
        cut = 300 + 5000 * np.exp(-((p - center) / 0.25) ** 2)
        out[i:i + hop * 2] += lowpass(n[i:i + hop * 2] * win, cut)
    t = np.arange(len(n)) / SR / dur
    env = np.exp(-((t - center) / 0.28) ** 2)
    return amp * out * env / (np.abs(out).max() + 1e-9)


def riser(dur=1.4, amp=0.12):
    n = rng.standard_normal(int(dur * SR))
    out = np.zeros_like(n)
    hop = 1024
    win = np.hanning(hop * 2)
    for i in range(0, len(n) - hop * 2, hop):
        p = i / len(n)
        out[i:i + hop * 2] += lowpass(n[i:i + hop * 2] * win, 400 + 7000 * p ** 2)
    t = np.arange(len(n)) / SR / dur
    return amp * out / (np.abs(out).max() + 1e-9) * t ** 2


def impact(amp=0.45):
    t = np.arange(int(1.6 * SR)) / SR
    f = 38 + 60 * np.exp(-t * 12)
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.5)
    nz = lowpass(rng.standard_normal(len(t)), 900) * np.exp(-t * 8) * 0.6
    return amp * (s + nz)


def click(amp=0.3):
    t = np.arange(int(0.06 * SR)) / SR
    s = np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 120) + 0.5 * np.sin(2 * np.pi * 900 * t) * np.exp(-t * 80)
    return amp * s


def sparkle(amp=0.06):
    s = np.zeros(int(0.8 * SR))
    for k, m in enumerate([96, 100, 103, 108]):
        add(s, bell(mf(m), 0.6, amp * (1 - k * 0.15)), k * 0.045)
    return s


def make_music(total, cuts, drop_at, click_at, sparkles, out_wav, music_end=None, sfx_gain=1.0):
    music_end = drop_at if music_end is None else music_end
    n = int((total + 0.05) * SR)
    mus = np.zeros(n)
    drums = np.zeros(n)
    sfx = np.zeros(n)
    bar = BEAT * 4
    nbars = int(np.ceil(total / bar)) + 1
    arp = [0, 1, 2, 3, 2, 1, 2, 3]
    for b in range(nbars):
        t0 = b * bar
        if t0 >= music_end:
            break
        root, tones = CHORDS[b % 4]
        add(mus, pad([mf(x) for x in tones], bar + 0.6), t0)
        for k in range(8):  # 8-дік арпеджио
            m = tones[arp[k]] + 12 + (12 if (k == 7 and b % 2) else 0)
            add(mus, bell(mf(m), 1.4, 0.10 if k % 2 else 0.14), t0 + k * BEAT / 2)
        if b >= 1:
            for k in (0, 2):
                add(mus, bass(mf(root), BEAT * 1.8), t0 + k * BEAT)
            add(mus, bass(mf(root + 7), BEAT * 0.9, 0.15), t0 + 3.5 * BEAT)
            for k in range(4):
                add(drums, kick(0.24 if k in (0, 2) else 0.12), t0 + k * BEAT)
                add(drums, hat(), t0 + k * BEAT + BEAT / 2)
            for k in range(16):
                if k % 2:
                    add(drums, shaker(), t0 + k * BEAT / 4)
    # финал: соңғы карточкада ұзақ C аккорды + қоңырау
    add(mus, pad([mf(x) for x in [60, 64, 67, 72]], total - music_end + 0.5, 0.07), music_end)
    for k, m in enumerate([72, 76, 79, 84, 88]):
        add(mus, bell(mf(m), 2.5, 0.12), music_end + 0.15 + k * 0.12)
    add(mus, bass(mf(36), 3.0, 0.25), music_end)

    for c in cuts:
        add(sfx, whoosh(amp=0.16 * sfx_gain), c - 0.33)
    add(sfx, riser(), drop_at - 1.4)
    add(sfx, impact(), drop_at)
    add(sfx, click(), click_at)
    add(sfx, sparkle(0.05), click_at + 0.05)
    for s in sparkles:
        add(sfx, sparkle(), s)

    mix = lowpass(mus, 9000) + drums + sfx
    fade = np.ones(n)
    fo = int(0.9 * SR)
    fade[-fo:] = np.linspace(1, 0, fo)
    mix *= fade
    mix = np.tanh(mix * 1.1) / np.tanh(1.1)
    mix *= 0.89 / (np.abs(mix).max() + 1e-9)
    st = np.stack([mix, mix], 1)
    # жеңіл стерео: қоңырауларды кішкене кешіктіру
    d = int(0.012 * SR)
    st[d:, 1] = 0.85 * st[d:, 1] + 0.15 * mix[:-d]
    pcm = (np.clip(st, -1, 1) * 32767).astype(np.int16)
    with wave.open(out_wav, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())

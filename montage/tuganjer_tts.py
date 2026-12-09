"""«Менің туған жерім» диалогының дауыстары.

Piper TTS, ISSAI KazakhTTS2 моделі (speaches-ai/piper-kk_KZ-issai-high, 6 дауыс):
  анасы — әйел дауысы (speaker 4, ~205 Гц), өзгеріссіз;
  қызы  — әйел дауысы (speaker 3), pyworld арқылы сәл жіңішкертілген (бала дауысы).
Әр сөйлемнің ұзақтығы видеодағы орнына сыятындай length_scale таңдалады.
Қолдануы: python3 tuganjer_tts.py <piper_model.onnx> <assets_dir>
"""
import json
import sys

import numpy as np
import pyworld as pw
import soundfile as sf
from piper import PiperVoice, SynthesisConfig
from scipy.signal import resample_poly

MODEL, A = sys.argv[1], sys.argv[2]
LINES = [
    ("g", "Қазақстанда осындай әдемі жерлер көп пе?", 3.3),
    ("m", "Әрине, қызым!", 1.15),
    ("m", "Биік тауларымыз, мөлдір көлдеріміз, жасыл ормандарымыз бен шексіз даламыз бар.", 7.75),
    ("m", "Онымен бірге әдемі қалаларымыз да бар.", 3.2),
    ("m", "Астана — әсем елордамыз.", 3.2),
    ("m", "Алматы — сұлу шаһарымыз.", 1.75),
    ("m", "Түркістан — тарихымыздың алтын бесігі.", 2.75),
    ("m", "Әр қаланың өз ерекшелігі бар.", 2.8),
    ("g", "Анашым, мен өз туған жерімді жақсы көремін!", 4.0),
    ("m", "Туған жеріңді сүю — Отанды сүюден басталады, құлыным.", 4.3),
]
SPK = {"m": 4, "g": 3}
v = PiperVoice.load(MODEL)


def synth(txt, who, ls):
    cfg = SynthesisConfig(speaker_id=SPK[who], length_scale=ls, noise_scale=0.6, noise_w_scale=0.75)
    ch = list(v.synthesize(txt, syn_config=cfg))
    return np.concatenate([c.audio_float_array for c in ch]), ch[0].sample_rate


def child(x, sr):
    """Әйел дауысын бала дауысына: F0 ×1.38, форманттар ×1.10."""
    x = x.astype(np.float64)
    f0, t = pw.harvest(x, sr, f0_floor=80, f0_ceil=600, frame_period=5)
    sp = pw.cheaptrick(x, f0, t, sr)
    ap = pw.d4c(x, f0, t, sr)
    n = sp.shape[1]
    idx = np.arange(n) / 1.10
    sp2 = np.maximum(np.stack([np.interp(idx, np.arange(n), r) for r in sp]), 1e-12)
    ap2 = np.stack([np.interp(idx, np.arange(n), r) for r in ap])
    return pw.synthesize(f0 * 1.38, sp2, np.clip(ap2, 0, 1), sr, 5)


def trim(z, sr):
    e = np.abs(z) > 0.02 * np.abs(z).max()
    nz = np.where(e)[0]
    return z[max(0, nz[0] - int(0.02 * sr)):nz[-1] + int(0.05 * sr)]


out = []
for i, (who, txt, slot) in enumerate(LINES):
    ls = 1.0
    for _ in range(4):  # ұзақтықты орнына сыйғызу
        y, sr = synth(txt, who, ls)
        d = len(trim(y, sr)) / sr
        target = slot * 0.93
        if abs(d - target) < 0.12:
            break
        ls = float(np.clip(ls * target / d, 0.95, 1.1))
    if who == "g":
        y = child(y, sr)
    y = trim(y, sr)
    z = resample_poly(y, 160, 147)  # 22050 → 24000
    z = resample_poly(z, 2, 1)      # → 48000
    z = z / np.abs(z).max() * 0.85
    sf.write(f"{A}/vo/{i:02d}_{who}.wav", z.astype(np.float32), 48000)
    out.append(dict(i=i, who=who, text=txt, dur=len(z) / 48000, length_scale=round(ls, 3)))
    print(i, who, round(len(z) / 48000, 2), "slot", slot, "ls", round(ls, 2))
json.dump(out, open(f"{A}/vo/lines.json", "w"), ensure_ascii=False, indent=1)

"""Қыздың дауысы — OmniVoice (k2-fsa/OmniVoice, voice design): «female, child, high pitch».

Нағыз кішкентай қыздың жеңіл, нәзік, ерке дауысы (F0 ~330–350 Гц).
Әр сөйлем бірнеше рет генерацияланып, Whisper ең дұрыс танығаны таңдалады.
Қолдануы: python3 tuganjer_tts_girl.py <assets_dir>   (tuganjer_tts.py-дан кейін)
"""
import difflib
import json
import sys

import numpy as np
import soundfile as sf
import torch
from faster_whisper import WhisperModel
from omnivoice import OmniVoice
from scipy.signal import resample_poly

A = sys.argv[1]
INSTRUCT = "female, child, high pitch"
SEEDS = range(1, 9)
SLOT = {0: 3.3, 8: 4.0}

m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
wm = WhisperModel("medium", compute_type="int8")
lines = json.load(open(f"{A}/vo/lines.json"))


def norm(s):
    return "".join(c for c in s.lower() if c.isalpha() or c == " ").split()


for L in lines:
    if L["who"] != "g":
        continue
    best = None
    for seed in SEEDS:
        torch.manual_seed(seed)
        a = m.generate(text=L["text"], language="kk", instruct=INSTRUCT)[0]
        d = len(a) / m.sampling_rate
        x16 = resample_poly(a, 2, 3).astype(np.float32)
        segs, _ = wm.transcribe(x16, language="kk")
        hyp = " ".join(s.text for s in segs)
        score = difflib.SequenceMatcher(None, " ".join(norm(L["text"])), " ".join(norm(hyp))).ratio()
        if d > SLOT[L["i"]]:
            score -= 0.2
        print(L["i"], seed, round(d, 2), round(score, 3), hyp, flush=True)
        if best is None or score > best[0]:
            best = (score, seed, a)
    score, seed, a = best
    e = np.abs(a) > 0.02 * np.abs(a).max()
    nz = np.where(e)[0]
    a = a[max(0, nz[0] - 480):nz[-1] + 1200]
    z = resample_poly(a, 2, 1)  # 24k → 48k
    z = z / np.abs(z).max() * 0.85
    sf.write(f"{A}/vo/{L['i']:02d}_g.wav", z.astype(np.float32), 48000)
    L.update(dur=len(z) / 48000, engine="omnivoice", instruct=INSTRUCT, seed=seed)
    print("chosen", L["i"], seed, round(score, 3), round(L["dur"], 2))
json.dump(lines, open(f"{A}/vo/lines.json", "w"), ensure_ascii=False, indent=1)

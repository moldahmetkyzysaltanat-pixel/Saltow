"""Таннұр — 2-кері байланыс: пікірді оқитын қазақша дауыс (OmniVoice, voice cloning).

Дауыс үлгісі — бұрын жасалған жас әйел дауысы (ref_mom.wav). Әр сөйлем бірнеше seed-пен
жасалып, Whisper ең дұрыс танығаны таңдалады; сөздердің уақыты vo.json-ға жазылады
(хабарламадағы жолдарды дауыспен бірге белгілеу үшін).
Қолдануы: python3 otzyv2_tts.py <ref.wav> <out_dir>
"""
import difflib
import json
import os
import sys

import numpy as np
import soundfile as sf
import torch
from faster_whisper import WhisperModel
from omnivoice import OmniVoice
from scipy.signal import resample_poly

REF, OUT = sys.argv[1], sys.argv[2]
REF_TXT = "Әрине, қызым! Биік тауларымыз, мөлдір көлдеріміз, жасыл ормандарымыз бен шексіз даламыз бар."
LINES = [
    "Шампуньмен бальзамға отзыв жазбасам, ұят болады енді!",
    "Прям күшті ғо!",
    "Қызым вообще шашын жуған сайын, тамсанып, сипалап отырады ғо,",
    "как кератин жасатқандай, шелковистый деп!",
]
SEEDS = range(1, 4)
os.makedirs(OUT, exist_ok=True)

m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
wm = WhisperModel("medium", compute_type="int8")
prompt = m.create_voice_clone_prompt(ref_audio=REF, ref_text=REF_TXT)


def norm(s):
    return " ".join("".join(c for c in s.lower() if c.isalpha() or c == " ").split())


done = {}
if os.path.exists(f"{OUT}/vo.json"):   # бұрын жасалған сөйлемдерді қайталамау
    done = {d["i"]: d for d in json.load(open(f"{OUT}/vo.json"))}
out = []
for i, txt in enumerate(LINES):
    if i in done and done[i]["text"] == txt and os.path.exists(f"{OUT}/{i:02d}.wav"):
        out.append(done[i])
        continue
    best = None
    for seed in SEEDS:
        torch.manual_seed(seed)
        a = m.generate(text=txt, language="kk", voice_clone_prompt=prompt)[0]
        segs, _ = wm.transcribe(resample_poly(a, 2, 3).astype(np.float32), language="kk", word_timestamps=True)
        segs = list(segs)
        hyp = " ".join(s.text for s in segs)
        sc = difflib.SequenceMatcher(None, norm(txt), norm(hyp)).ratio()
        print(i, seed, round(len(a) / 24000, 2), round(sc, 3), hyp, flush=True)
        if best is None or sc > best[0]:
            words = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
            best = (sc, seed, a, words)
    sc, seed, a, words = best
    nz = np.where(np.abs(a) > 0.02 * np.abs(a).max())[0]
    s0 = max(0, nz[0] - 480)
    a = a[s0:nz[-1] + 1200]
    words = [(w, max(0.0, st - s0 / 24000), max(0.0, en - s0 / 24000)) for w, st, en in words]
    z = resample_poly(a, 2, 1)
    z = z / np.abs(z).max() * 0.85
    sf.write(f"{OUT}/{i:02d}.wav", z.astype(np.float32), 48000)
    out.append(dict(i=i, text=txt, dur=len(z) / 48000, seed=seed, score=round(sc, 3), words=words))
    json.dump(out, open(f"{OUT}/vo.json", "w"), ensure_ascii=False, indent=1)
print("done")

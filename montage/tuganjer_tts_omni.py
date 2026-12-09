"""«Менің туған жерім» — шынайы адам дауыстары (OmniVoice, k2-fsa/OmniVoice).

Анасы: voice design «female, young adult, low pitch» арқылы бір рет жасалған
дауыс үлгісі (ref_mom.wav) → барлық сөйлемі сол дауыспен (voice cloning).
Қызы:  «female, child, high pitch» үлгісі (ref_girl48.wav) → клондау.
Әр сөйлем бірнеше seed-пен жасалып, Whisper ең дұрыс танығаны таңдалады;
сөздердің уақыты (lip-sync үшін) lines.json-ға жазылады.
Қолдануы: python3 tuganjer_tts_omni.py <assets_dir>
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
REF = {
    "m": (f"{A}/ref_mom.wav", "Әрине, қызым! Биік тауларымыз, мөлдір көлдеріміз, жасыл ормандарымыз бен шексіз даламыз бар."),
    "g": (f"{A}/ref_girl48.wav", "Қазақстанда осындай әдемі жерлер көп пе?"),
}
LINES = [
    ("g", "Қазақстанда осындай әдемі жерлер көп пе?"),
    ("m", "Әрине, қызым!"),
    ("m", "Биік тауларымыз, мөлдір көлдеріміз, жасыл ормандарымыз бен шексіз даламыз бар."),
    ("m", "Онымен бірге әдемі қалаларымыз да бар."),
    ("m", "Астана, әсем елордамыз."),
    ("m", "Алматы, сұлу шаһарымыз."),
    ("m", "Түркістан, тарихымыздың алтын бесігі."),
    ("m", "Әр қаланың өз ерекшелігі бар."),
    ("g", "Анашым, мен өз туған жерімді жақсы көремін!"),
    ("m", "Туған жеріңді сүю, Отанды сүюден басталады, құлыным."),
]
SEEDS = range(1, 6)

m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
wm = WhisperModel("medium", compute_type="int8")
prompts = {k: m.create_voice_clone_prompt(ref_audio=p, ref_text=t) for k, (p, t) in REF.items()}


def norm(s):
    return " ".join("".join(c for c in s.lower() if c.isalpha() or c == " ").split())


import os  # noqa: E402

done = {}
if os.path.exists(f"{A}/vo/lines.json"):
    done = {d["i"]: d for d in json.load(open(f"{A}/vo/lines.json")) if d.get("engine") == "omnivoice-clone"}
out = []
for i, (who, txt) in enumerate(LINES):
    if i in done and done[i]["text"] == txt:   # бұрын жасалғанын қайталамау
        out.append(done[i])
        continue
    best = None
    for seed in SEEDS:
        torch.manual_seed(seed)
        a = m.generate(text=txt, language="kk", voice_clone_prompt=prompts[who])[0]
        segs, _ = wm.transcribe(resample_poly(a, 2, 3).astype(np.float32), language="kk", word_timestamps=True)
        segs = list(segs)
        hyp = " ".join(s.text for s in segs)
        sc = difflib.SequenceMatcher(None, norm(txt), norm(hyp)).ratio()
        print(i, who, seed, round(len(a) / 24000, 2), round(sc, 3), hyp, flush=True)
        if best is None or sc > best[0]:
            words = [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]
            best = (sc, seed, a, words)
    sc, seed, a, words = best
    e = np.abs(a) > 0.02 * np.abs(a).max()
    nz = np.where(e)[0]
    s0 = max(0, nz[0] - 480)
    a = a[s0:nz[-1] + 1200]
    words = [(w, max(0.0, st - s0 / 24000), max(0.0, en - s0 / 24000)) for w, st, en in words]
    z = resample_poly(a, 2, 1)
    z = z / np.abs(z).max() * 0.85
    sf.write(f"{A}/vo/{i:02d}_{who}.wav", z.astype(np.float32), 48000)
    out.append(dict(i=i, who=who, text=txt, dur=len(z) / 48000, seed=seed, score=round(sc, 3), words=words,
                    engine="omnivoice-clone"))
    print("chosen", i, seed, round(sc, 3), round(len(z) / 48000, 2), flush=True)
    json.dump(out + [d for d in done.values() if d["i"] > i], open(f"{A}/vo/lines.json", "w"),
              ensure_ascii=False, indent=1)

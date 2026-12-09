"""«Менің туған жерім» диалогының дауыстары: MMS-TTS (facebook/mms-tts-kaz) + pyworld
(анасы ~205 Гц, қызы ~290 Гц, форманттар созылады). Қолдануы: cd <assets> && python3 tuganjer_tts.py"""
import torch, numpy as np, json, pyworld as pw, soundfile as sf
from transformers import VitsModel, AutoTokenizer
from scipy.signal import resample_poly
m = VitsModel.from_pretrained("facebook/mms-tts-kaz"); tok = AutoTokenizer.from_pretrained("facebook/mms-tts-kaz")
print("vocab has һ:", "һ" in tok.get_vocab(), "— ұ", "ұ" in tok.get_vocab())
LINES = [
 ("g","Қазақстанда осындай әдемі жерлер көп пе?"),
 ("m","Әрине, қызым!"),
 ("m","Биік тауларымыз, мөлдір көлдеріміз, жасыл ормандарымыз бен шексіз даламыз бар."),
 ("m","Онымен бірге әдемі қалаларымыз да бар."),
 ("m","Астана, әсем елордамыз."),
 ("m","Алматы, сұлу шаһарымыз."),
 ("m","Түркістан, тарихымыздың алтын бесігі."),
 ("m","Әр қаланың өз ерекшелігі бар."),
 ("g","Анашым, мен өз туған жерімді жақсы көремін."),
 ("m","Туған жеріңді сүю, Отанды сүюден басталады, құлыным."),
]
VO = {"m": dict(f0=205, fmt=1.17, rate=0.92), "g": dict(f0=290, fmt=1.32, rate=0.95)}
def convert(x, sr, f0t, a):
    x = x.astype(np.float64)
    f0, t = pw.harvest(x, sr, f0_floor=60, f0_ceil=400, frame_period=5)
    sp = pw.cheaptrick(x, f0, t, sr); ap = pw.d4c(x, f0, t, sr)
    med = np.median(f0[f0>0]); f0n = f0 * (f0t/med)
    # add slight expressive intonation
    n = sp.shape[1]; idx = np.arange(n)/a
    sp2 = np.stack([np.interp(idx, np.arange(n), r) for r in sp]); sp2 = np.maximum(sp2, 1e-12)
    ap2 = np.stack([np.interp(idx, np.arange(n), r) for r in ap])
    return pw.synthesize(f0n, sp2, np.clip(ap2,0,1), sr, 5)
out=[]
for i,(who,txt) in enumerate(LINES):
    v=VO[who]; m.speaking_rate=v["rate"]; torch.manual_seed(7)
    with torch.no_grad(): y = m(**tok(txt, return_tensors="pt")).waveform[0].numpy()
    sr = m.config.sampling_rate
    z = convert(y, sr, v["f0"], v["fmt"])
    z = resample_poly(z, 3, 1)  # 48k
    # trim silence
    e = np.abs(z) > 0.02*np.abs(z).max(); nz=np.where(e)[0]; z = z[max(0,nz[0]-960):nz[-1]+2400]
    z = z/np.abs(z).max()*0.85
    sf.write(f"vo/{i:02d}_{who}.wav", z.astype(np.float32), 48000)
    out.append(dict(i=i, who=who, text=txt, dur=len(z)/48000)); print(i, who, round(len(z)/48000,2), txt)
json.dump(out, open("vo/lines.json","w"), ensure_ascii=False, indent=1)

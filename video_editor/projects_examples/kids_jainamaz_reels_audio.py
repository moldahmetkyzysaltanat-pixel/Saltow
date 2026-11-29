import sys, subprocess, numpy as np, wave
sys.path.insert(0, "/home/user/Saltow/video_editor")
from vedit import audio as A
SR = A.SR
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "voice_raw.wav", "-af",
    "highpass=f=90,lowshelf=f=250:g=-3,equalizer=f=3000:t=q:w=0.9:g=3,highshelf=f=6000:g=2.5,"
    "acompressor=threshold=-24dB:ratio=2.5:attack=5:release=150:makeup=2", "-ar", str(SR), "-ac", "1", "voice.wav"], check=True)
v = A.read_wav("voice.wav"); N = len(v)
m = A.read_wav("music_raw.wav")[:N]; m = np.pad(m, (0, N - len(m)))
m *= 10 ** (-30 / 20) / (np.sqrt(np.mean(m ** 2)) + 1e-9)       # soft bed
m = A.duck(v, m, -12)
sfx = np.zeros(N, np.float32)
def put(x, t, g):
    i = int(t * SR); n = min(len(x), N - i); sfx[i:i + n] += x[:n] * g
put(A.whoosh(.5), 0.0, .3); put(A.pop(), .1, .25)
for t in (3.9, 6.6, 7.0, 7.4, 7.8, 8.2, 9.9, 12.84, 15.2, 16.5, 17.3, 18.06, 18.4, 19.06, 25.2): put(A.pop(), t, .15)
for t in (3.88, 9.88, 11.82, 14.24, 17.1, 20.8): put(A.whoosh(.4), t - .2, .18)
for t in np.arange(16.18, 16.7, .06): put(A.pop()[:int(.03 * SR)], t, .07)
for t in np.arange(19.44, 19.95, .06): put(A.pop()[:int(.03 * SR)], t, .07)
for j in range(6): put(A.pop(), 20.98 + j * .2, .12)
put(A.ding(), 20.0, .25)
A.write_wav("voice_p.wav", v); A.write_wav("music.wav", m); A.write_wav("sfx.wav", sfx)

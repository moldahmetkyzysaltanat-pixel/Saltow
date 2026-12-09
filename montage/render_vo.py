"""ADecor.kz × Del Papa × Nutella — озвучкамен премиум Reels.

Қолдануы: python3 render_vo.py <src_dir> <gfx_dir> <out.mp4>
src_dir ішінде клиптер (IMG_*.mov) және vo.m4a болуы керек.
Кадрлар мен субтитрлер озвучканың сөз-уақыттарына (Whisper) синхрондалған.
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402  (дайын моушн-элементтер)
from render import (F_BLACK, F_SEMI, FPS, GFX, H, OUT, SRC, W, XF, Chips, EndCard, GlassCard,  # noqa: E402
                    IconStack, Keyword, Logo, NeonIris, PhotoCards, Pill, Progress, Slider, Snow, Subtitle,
                    ease, font, kenburns, load_frames, text_layer, place)
from music import make_music  # noqa: E402

XS = XF / FPS

# озвучкадағы «ыы/ээ» мен кідірістер (энергия талдауы, −37 дБ-дан төмен ≥0.2 с, 0.08 с қор қалдырылған)
CUTS = [(0.0, 0.92), (3.66, 3.72), (8.16, 8.44), (9.78, 10.18), (12.04, 12.48), (14.98, 15.66),
        (18.28, 18.84), (21.34, 21.68), (24.96, 25.34), (27.16, 27.74), (30.34, 30.70), (33.58, 33.98),
        (35.32, 35.50), (36.70, 36.98), (39.94, 40.24), (41.26, 41.50), (43.46, 44.16)]


def T(t):
    """Ескі уақыт (озвучканың түпнұсқасы) → жаңа уақыт (кідірістер кесілген)."""
    return t - sum(min(e, t) - s for s, e in CUTS if t > s)


def G(tn):
    """Жаңа уақыт → ескі уақыт (кесілген аралықтарды аттап өтеді)."""
    t = tn
    for s, e in CUTS:
        if t >= s:
            t += e - s
    return t
E0, E1 = 37.0, 40.25        # соңғы «тіркел» карточкасы
TOTAL = 45.6
R.CLICK = 39.6 - E0           # «тіркеліп» сөзінде батырма басылады

# file, src_start, t_in, t_out, z0, z1, c0, c1   — план түрі
SHOTS = [
    ("IMG_4835.mov", 0.2, 0.00, 2.45, 1.00, 1.08, (0.5, 0.45), (0.5, 0.45)),    # жалпы — establishing
    ("IMG_4849.mov", 0.3, 2.45, 5.15, 1.04, 1.14, (0.5, 0.42), (0.5, 0.42)),    # жалпы — үй
    ("IMG_4850.mov", 0.2, 5.15, 7.00, 1.12, 1.00, (0.45, 0.5), (0.45, 0.5)),    # ірі — пряник адам
    ("IMG_4852.mov", 0.2, 7.00, 8.50, 1.00, 1.10, (0.5, 0.45), (0.5, 0.40)),    # деталь — неон шырша
    ("IMG_4838.mov", 0.6, 8.50, 10.25, 1.30, 1.42, (0.55, 0.30), (0.55, 0.32)), # деталь — терезе
    ("IMG_4868.mov", 0.2, 10.25, 12.45, 1.10, 1.00, (0.5, 0.5), (0.5, 0.5)),    # орта — шырша, сыйлық
    ("IMG_4853.mov", 1.9, 12.45, 15.70, 1.00, 1.06, (0.5, 0.5), (0.5, 0.5)),    # деталь — қозғалыс
    ("IMG_4869.mov", 1.3, 15.70, 18.25, 1.00, 1.06, (0.5, 0.45), (0.5, 0.42)),  # орта — фасад
    ("IMG_4857.mov", 0.3, 18.25, 21.70, 1.16, 1.02, (0.5, 0.45), (0.5, 0.45)),  # орта — өрнек
    ("IMG_4841.mov", 0.1, 21.70, 25.40, 1.00, 1.08, (0.5, 0.48), (0.5, 0.45)),  # жалпы — бұрыш
    ("IMG_4864.mov", 1.1, 25.40, 28.60, 1.08, 1.00, (0.5, 0.45), (0.5, 0.45)),  # жалпы — композиция
    ("IMG_4863.mov", 0.3, 28.60, 31.50, 1.00, 1.05, (0.5, 0.45), (0.5, 0.45)),  # орта — шыршалар → белгі
    ("IMG_4840.mov", 1.2, 31.50, 32.85, 1.10, 1.02, (0.45, 0.48), (0.5, 0.48)), # жалпы — үй
    ("IMG_4869.mov", 2.0, 32.85, 37.10, 1.00, 1.12, (0.5, 0.40), (0.5, 0.36)),  # ірі — DEL PAPA белгісі
    ("IMG_4830.mov", 1.0, 40.25, TOTAL, 1.00, 1.08, (0.5, 0.48), (0.5, 0.46)),  # жалпы — ағаш-wipe финал
]
END_SRC = ("IMG_4840.mov", 4.6, 1.2)

# озвучка: (мәтін-бөлігі, [(сөз, уақыт)...], көріну соңы)
CAPS = [
    ([("Del", 0.96), ("Papa", 1.22), ("×", 1.50), ("Nutella", 1.86)], 2.45),
    ([("ерекше", 2.50), ("жаңа", 3.00), ("жылдық", 3.36), ("коллаборация", 3.96)], 5.10),
    ([("Әрбір", 5.20), ("бөлшегі", 5.58), ("—", 6.10), ("қолдан", 6.16), ("жасалған,", 6.52)], 6.95),
    ([("әрбір", 7.00), ("элементі", 7.44), ("—", 8.50), ("ұқыптылықпен", 8.54), ("дайындалған.", 9.22)], 10.20),
    ([("Қарапайым", 10.28), ("минимализмнен", 10.76), ("бастап,", 11.66)], 12.40),
    ([("күрделі", 12.48), ("әрі", 13.12), ("ерекше", 13.42), ("композицияларға", 13.82), ("дейін", 14.72)], 15.70),
    ([("барлығын", 15.76), ("сіздің", 16.26), ("қалауыңызға", 16.62), ("сай", 17.28), ("жасап", 17.52),
      ("береміз.", 17.78)], 18.25),
    ([("Біз", 18.88), ("үшін", 19.10), ("әр", 19.36), ("тапсырыс", 19.66), ("—", 20.20), ("жеке", 20.26),
      ("шығармашылық", 20.46), ("жоба.", 21.06)], 21.70),
    ([("Сондықтан", 21.78), ("сіздің", 22.60), ("идеяңыз", 22.78), ("бен", 23.40), ("қалауыңыз", 23.56),
      ("басты", 24.22), ("орында!", 24.60)], 25.30),
    ([("Жаңа", 25.50), ("жылға,", 25.80), ("мерекелік", 26.02), ("кештерге,", 26.60), ("фотозоналарға", 27.90)], 28.60),
    ([("және", 28.66), ("ерекше", 28.86), ("сыйлықтарға", 29.22), ("арналған", 29.72), ("декорацияларға", 30.80)], 31.50),
    ([("тапсырыс", 31.56), ("қабылдаймыз.", 32.04)], 32.80),
    ([("Бағасын", 32.84), ("білу", 33.26), ("және", 34.08), ("тапсырыс", 34.32), ("беру", 34.84), ("үшін", 35.14),
      ("—", 35.80), ("жекеге", 35.84), ("жазыңыз.", 36.10)], 36.95),
    ([("Алда", 40.34), ("сіздерді", 40.76), ("бұдан", 41.58), ("да", 41.88), ("ерекше", 42.04), ("жұмыстар", 42.44),
      ("күтіп", 42.90), ("тұр!", 43.28)], 44.40),
]


class SyncCaption(Subtitle):
    """Субтитр: әр сөз озвучкада айтылған сәтте шығады."""

    def __init__(self, words, t1, y=1250, size=58):
        super().__init__(" ".join(w for w, _ in words), words[0][1] - 0.05, t1, y=y, size=size)
        self.times = [tm for _, tm in words]

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        o = ease((self.t1 - t) / 0.2)
        for (lay, cx, cy), tm in zip(self.items, self.times):
            i = ease((t - tm + 0.04) / 0.2)
            a = min(i, o)
            if a > 0:
                place(cv, lay, cx, cy, opacity=a, blur=(1 - a) * 8, dy=(1 - i) * 12)


class Chapter:
    """Бөлім белгісі: «01 —— КОЛЛАБОРАЦИЯ» (сол жақ, төмен) — премиум журнал стилі."""

    def __init__(self, num, title, t0, t1, y=1490):
        self.num = text_layer(num, font(F_BLACK, 34), shadow=True)
        self.title = text_layer(title, font(F_SEMI, 28), shadow=True, tracking=6)
        self.t0, self.t1, self.y = t0, t1, y

    def draw(self, cv, t):
        if not (self.t0 <= t <= self.t1):
            return
        o = ease((self.t1 - t) / 0.3)
        i = ease((t - self.t0) / 0.5)
        k = min(i, o)
        x = 80
        place(cv, self.num, x + self.num.width / 2 - 40, self.y, opacity=k, blur=(1 - k) * 6)
        lx = x + self.num.width - 70
        ln = 70 * ease((t - self.t0 - 0.15) / 0.5) * o
        ImageDraw.Draw(cv, "RGBA").line([(lx, self.y + 2), (lx + ln, self.y + 2)], fill=(255, 255, 255, int(200 * k)),
                                        width=2)
        j = min(ease((t - self.t0 - 0.3) / 0.45), o)
        place(cv, self.title, lx + 90 + self.title.width / 2 - 40 - (1 - j) * 20, self.y, opacity=j, blur=(1 - j) * 6)


class EndCardVO(EndCard):
    """Соңғы карточка — мәтіні мен уақыты озвучкаға сай."""

    def __init__(self, t0):
        super().__init__(t0)
        self.top = Subtitle("Бізді жоғалтып алмау үшін", t0 + 0.05, 99, y=520, size=44, step=0.12, font_path=F_SEMI)
        self.title = Subtitle("Парақшамызға тіркеліңіз", 38.45, 99, y=960, size=80, step=0.2, font_path=F_BLACK)
        self.sub = Subtitle("", 99, 99)
        self.btn_at = 39.05 - t0

    def draw(self, cv, t):
        if t < self.t0:
            return
        lt = t - self.t0
        self.top.draw(cv, t)
        self.logo.draw(cv, t)
        self.title.draw(cv, t)
        bt = lt - self.btn_at
        if bt > 0:
            click = R.CLICK
            state = "on" if lt > click else "off"
            sc = 0.8 + 0.2 * R.ease_back(bt / 0.4)
            if click < lt < click + 0.3:
                sc *= 1 - 0.08 * math.sin((lt - click) / 0.3 * math.pi)
            place(cv, self.btn[state], W / 2, 1160, opacity=ease(bt / 0.25), scale=sc,
                  blur=max(0, 1 - bt / 0.25) * 10)
            ct = ease((bt - 0.1) / 0.4)
            if bt > 0.1:
                csc = 0.85 if click < lt < click + 0.15 else 1.0
                place(cv, self.cursor, W / 2 + 165 + (1 - ct) * 260, 1235 + (1 - ct) * 300, opacity=ct, scale=csc)


class Window:
    """Элементті уақыт аралығында ғана көрсетіп, соңында жұмсақ сөндіреді."""

    def __init__(self, obj, t1, fade=0.35):
        self.obj, self.t1, self.fade = obj, t1, fade

    def draw(self, cv, t):
        if t > self.t1:
            return
        if t < self.t1 - self.fade:
            return self.obj.draw(cv, t)
        lay = Image.new("RGBA", cv.size, (0, 0, 0, 0))
        self.obj.draw(lay, t)
        a = ease((self.t1 - t) / self.fade)
        lay.putalpha(lay.split()[3].point(lambda v: int(v * a)))
        cv.alpha_composite(lay)


class Dim:
    """Финалда логотип анық көрінуі үшін фонды жұмсақ қараңғылату."""

    def __init__(self, t0, amount=0.45):
        self.t0, self.amount = t0, amount

    def draw(self, cv, t):
        if t < self.t0:
            return
        a = ease((t - self.t0) / 0.6) * self.amount
        cv.alpha_composite(Image.new("RGBA", cv.size, (0, 0, 0, int(255 * a))))


class Blackout:
    def __init__(self, t0, t1):
        self.t0, self.t1 = t0, t1

    def draw(self, cv, t):
        if t < self.t0:
            return
        a = ease((t - self.t0) / (self.t1 - self.t0))
        cv.alpha_composite(Image.new("RGBA", cv.size, (0, 0, 0, int(255 * a))))


# ---------------------------------------------------------------- кинематографиялық грейд + дән
_GRAIN = None


def grain(fi):
    global _GRAIN
    if _GRAIN is None:
        r = np.random.default_rng(11)
        _GRAIN = [np.asarray(Image.fromarray((r.normal(128, 40, (H // 2, W // 2))).clip(0, 255).astype(np.uint8))
                             .resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] - 128 for _ in range(6)]
    return _GRAIN[fi % 6]


def cine_grade(img):
    a = np.asarray(img).astype(np.float32) / 255
    a = np.where(a > 0.82, 0.82 + (a - 0.82) * 0.6, a)          # highlight roll-off
    a = 0.5 + (a - 0.5) * 1.10                                   # контраст
    lum = a.mean(2, keepdims=True)
    a = lum + (a - lum) * 0.90                                   # сәл десатурация
    sh = np.clip(0.45 - lum, 0, 0.45) / 0.45                      # көлеңкеге салқын реңк
    a = a + sh * np.array([-0.025, 0.005, 0.03], np.float32)
    a = a * R.vignette()
    return np.clip(a * 255, 0, 255)


def end_bg(end_fr, lt, cache):
    lf = min(int(lt * FPS), len(end_fr) - 1)
    k = ease(lt / 0.6)
    if lf not in cache:
        cache[lf] = Image.fromarray(end_fr[max(lf, 0)]).resize((W // 4, H // 4), Image.BILINEAR)
    from PIL import ImageFilter
    small = cache[lf].filter(ImageFilter.GaussianBlur(2 + 8 * k))
    bg = np.asarray(small.resize((W, H), Image.BICUBIC)).astype(np.float32)
    bg = bg.mean(2, keepdims=True) * k + bg * (1 - k)
    return bg * (1 - 0.74 * k)


def main():
    starts = [T(sh[2]) for sh in SHOTS]
    nfrs = [int(round((T(sh[3]) - T(sh[2]) + XS) * FPS)) for sh in SHOTS]
    total_n = T(TOTAL)
    stills = [load_frames(n_, t_, 0.05)[0] for n_, t_ in
              (("IMG_4850.mov", 1.0), ("IMG_4838.mov", 1.5), ("IMG_4852.mov", 1.2))]
    end_fr = load_frames(*END_SRC)

    ov = [
        NeonIris(25.25, hold=0.45, open_=0.55),
        Snow(n=40),
        Logo(f"{GFX}/logo_white.png", 280, 0.0, E0 - 0.1, 175, opacity=0.85),
        # 01 — Del Papa мен Nutella — ерекше жаңа жылдық коллаборация
        GlassCard(0.0, 5.15, (165, 245, 915, 640)),
        Pill("Del Papa × Nutella", 0.15, 5.15, 340, size=50),
        Keyword("DEL PAPA", 0.96, 1.86, y=500, sparkle=False),
        Keyword("NUTELLA", 1.86, 2.48, y=500, sparkle=False),
        Keyword("ЕРЕКШЕ", 2.50, 3.95, size=180, y=500),
        Keyword("КОЛЛАБОРАЦИЯ", 3.96, 5.15, y=500, sparkle=False),
        # 02 — әрбір бөлшегі қолдан жасалған, әрбір элементі ұқыптылықпен дайындалған
        Keyword("ҚОЛДАН", 6.16, 7.0, sparkle=False),
        Keyword("ӘРБІР ЭЛЕМЕНТІ", 7.00, 8.52, sparkle=False),
        Keyword("ҰҚЫПТЫЛЫҚПЕН", 8.54, 10.25),
        # 03 — қарапайым минимализмнен бастап, күрделі әрі ерекше композицияларға дейін
        Slider(10.28, 12.48, 15.65, y=1060, labels=("Қарапайым", "Күрделі")),
        Keyword("МИНИМАЛИЗМНЕН", 10.76, 12.46, sparkle=False),
        Keyword("КҮРДЕЛІ", 12.48, 13.80),
        Keyword("КОМПОЗИЦИЯЛАРҒА", 13.82, 15.70, sparkle=False),
        # 04 — сіздің қалауыңызға… әр тапсырыс — жеке шығармашылық жоба
        IconStack([("Қалауыңыз", "target"), ("Тапсырыс", "pen"), ("Жеке жоба", "star")], 15.75, 21.7,
                  [(16.62, 19.36), (19.66, 20.24), (20.26, 21.7)]),
        Keyword("СІЗДІҢ ҚАЛАУЫҢЫЗҒА", 16.26, 18.25, sparkle=False),
        Keyword("ӘР ТАПСЫРЫС", 19.36, 20.24, sparkle=False),
        Keyword("ЖЕКЕ ЖОБА", 20.26, 21.72),
        # сіздің идеяңыз бен қалауыңыз басты орында
        PhotoCards(stills, 22.0, 25.25, y=860),
        Keyword("ИДЕЯҢЫЗ", 22.78, 23.54, sparkle=False),
        Keyword("ҚАЛАУЫҢЫЗ", 23.56, 24.20, sparkle=False),
        Keyword("БАСТЫ ОРЫНДА", 24.22, 25.30),
        # 05 — жаңа жылға, мерекелік кештерге, фотозоналарға және ерекше сыйлықтарға…
        Chips(["Жаңа жылға", "Мерекелік кештерге", "Фотозоналарға", "Ерекше сыйлықтарға"], 25.5, 32.8, 960,
              size=40, times=[25.50, 26.02, 27.90, 28.86]),
        Keyword("ДЕКОРАЦИЯЛАРҒА", 30.80, 31.54, sparkle=False),
        Keyword("ТАПСЫРЫС", 31.56, 32.02, sparkle=False),
        Keyword("ҚАБЫЛДАЙМЫЗ", 32.04, 32.85),
        # 06 — бағасын білу және тапсырыс беру үшін жекеге жазыңыз
        GlassCard(32.8, E0 + 0.05, (165, 245, 915, 640)),
        Pill("Бағасын білу үшін", 32.84, E0 + 0.05, 340, size=46),
        Keyword("ТАПСЫРЫС БЕРУ", 34.32, 35.82, y=500, sparkle=False),
        Keyword("ЖЕКЕГЕ ЖАЗЫҢЫЗ", 35.84, E0 + 0.05, y=500),
        Chapter("01", "КОЛЛАБОРАЦИЯ", 3.96, 5.15),
        Chapter("02", "ҚОЛДАН ЖАСАЛҒАН", 6.16, 10.25),
        Chapter("03", "КОМПОЗИЦИЯ", 13.82, 15.70),
        Chapter("04", "ЖЕКЕ ЖОБА", 20.26, 25.25),
        Chapter("05", "ТАПСЫРЫС", 31.56, 32.85),
        Chapter("06", "ЖЕКЕГЕ ЖАЗЫҢЫЗ", 35.84, E0),
        Progress(E0),
    ] + [Dim(40.4)] + [SyncCaption(w, t1) for w, t1 in CAPS] + [
        Window(EndCardVO(E0), E1 + 0.1),
        # финал: алда… бұдан да ерекше жұмыстар күтіп тұр
        # финал: «Алда…» + логотип, қараңғыға сөну
        Keyword("АЛДА", 40.34, 42.02, sparkle=False),
        Keyword("ЕРЕКШЕ ЖҰМЫСТАР", 42.04, 44.4),
        Blackout(44.3, 45.4),
        Logo(f"{GFX}/logo_white.png", 560, 40.6, 99, 860),
    ]
    # финал субтитрі Blackout-тан кейін де көрінуі үшін — тізімде ол Blackout алдында тұр (сөнеді)

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart", OUT + ".video.mp4"],
                           stdin=subprocess.PIPE)
    n_total = int(round(total_n * FPS))
    cache, ecache = {}, {}
    for fi in range(n_total):
        tn = fi / FPS
        t = G(tn)  # графика ескі (озвучка) уақытында салынады
        layers = []  # (start, float img, alpha)
        for ci, (sh, nfr, st) in enumerate(zip(SHOTS, nfrs, starts)):
            lf = fi - int(round(st * FPS))  # видео — жаңа уақытта, үзіліссіз
            if lf >= nfr and ci in cache:
                del cache[ci]
            if 0 <= lf < nfr:
                if ci not in cache:
                    cache[ci] = load_frames(sh[0], sh[1], (nfr + 6) / FPS)
                fr = cache[ci]
                p = lf / max(nfr - 1, 1)
                pe = p * p * (3 - 2 * p)
                z = sh[4] + (sh[5] - sh[4]) * pe
                cx = sh[6][0] + (sh[7][0] - sh[6][0]) * pe
                cy = sh[6][1] + (sh[7][1] - sh[6][1]) * pe
                if st > 0:
                    z *= 1 + 0.05 * (1 - ease(lf / FPS / 0.5))
                a = min(1.0, (lf + 1) / XF) if st > 0 else 1.0
                layers.append((st, cine_grade(kenburns(fr[min(lf, len(fr) - 1)], z, cx, cy)), a))
        if E0 <= t < E1 + XS:
            layers.append((T(E0), end_bg(end_fr, t - E0, ecache), min(1.0, (t - E0) / (2 * XS))))
        layers.sort(key=lambda x: x[0])
        frame = layers[0][1]
        for _, im, a in layers[1:]:
            frame = frame * (1 - a) + im * a
        frame = np.clip(frame + grain(fi) * 0.07, 0, 255).astype(np.uint8)
        cv = Image.fromarray(frame).convert("RGBA")
        for o in ov:
            o.draw(cv, t)
        enc.stdin.write(np.asarray(cv.convert("RGB")).tobytes())
        if fi % 90 == 0:
            print(f"{fi}/{n_total}", flush=True)
    enc.stdin.close()
    enc.wait()

    # ---- дыбыс: озвучка (кідірістер кесілген) + музыка (ducking) + SFX
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{SRC}/vo.m4a", "-f", "f32le", "-ac", "2", "-ar", "48000", "-"],
                         capture_output=True, check=True).stdout
    vo = np.frombuffer(raw, np.float32).reshape(-1, 2)
    sr, fd = 48000, int(0.01 * 48000)
    keep, prev = [], 0.0
    for cs, ce in CUTS + [(len(vo) / sr, len(vo) / sr)]:
        if cs > prev:
            seg = vo[int(prev * sr):int(cs * sr)].copy()
            ramp = np.linspace(0, 1, fd)[:, None]
            seg[:fd] *= ramp
            seg[-fd:] *= ramp[::-1]
            keep.append(seg)
        prev = ce
    vo_cut = np.concatenate(keep)
    vo_wav = OUT + ".vo.wav"
    import wave
    with wave.open(vo_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((np.clip(vo_cut, -1, 1) * 32767).astype(np.int16).tobytes())

    wav = OUT + ".music.wav"
    make_music(total_n, cuts=starts[1:], drop_at=T(E0), click_at=T(39.6), music_end=T(40.3), sfx_gain=0.6,
               sparkles=[T(x) for x in (2.5, 8.54, 12.48, 16.62, 19.66, 20.26, 22.1, 25.5, 26.02, 27.9, 28.86,
                                        35.84, 42.04)], out_wav=wav)
    filt = ("[1:a]aformat=sample_rates=48000:channel_layouts=stereo,highpass=f=70,"
            "acompressor=threshold=-20dB:ratio=3:attack=5:release=120,loudnorm=I=-15:TP=-1.5:LRA=7,"
            "aresample=48000,aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[vo][sc0];[sc0]apad[sc];"
            "[2:a]aresample=48000,aformat=sample_rates=48000:channel_layouts=stereo,volume=0.55[mu];"
            "[mu][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[duck];"
            "[vo][duck]amix=inputs=2:normalize=0:duration=longest,alimiter=limit=0.95,"
            f"aresample=48000,apad,atrim=0:{total_n}[aout]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", OUT + ".video.mp4", "-i", vo_wav, "-i", wav,
                    "-filter_complex", filt, "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac",
                    "-ar", "48000", "-b:a", "256k", "-t", str(total_n), "-movflags", "+faststart", OUT], check=True)
    print("done", total_n)


if __name__ == "__main__":
    main()

"""«Алаш аманаты» — деректі видео монтажы (16:9, 1920×1080, 24 fps).

Ережелер (тапсырыс берушіден):
  • озвучка толық (2:39), бірде-бір сөз кесілмейді, фондық музыка жоқ;
  • клиптердің өз дыбысы толық алынып тасталады;
  • кадр үстінде жазу жоқ — тек төменде субтитр;
  • қала аталғанда — Қазақстан картасы, қалалар моушн-дизайнмен (пин, толқын, бағыт);
  • басында/соңында титр-карточка жоқ.
Стиль: docs/style/MOTION_STYLE.md — Inter Display, акцент Royal Violet (картадағы пиндер).

Қолдануы:
  python3 alash.py <clips_dir> <out.mp4>   (clips_dir: c01..c21.mp4, vo.mp4, final.mp4 емес — final.jpg, vo.wav)
  ONLY=13,40 python3 alash.py ...           — тек тест кадрлар
"""
import json
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, OUT = sys.argv[1], sys.argv[2]
W, H, FPS = 1920, 1080, 24
HERE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = "/usr/share/fonts/opentype/inter/"
F_SEMI = FONT_DIR + "InterDisplay-SemiBold.otf"
F_BOLD = FONT_DIR + "InterDisplay-Bold.otf"
ACC, ACC_L = (124, 58, 237), (167, 139, 250)
TOTAL = 159.45

# ------------------------------------------------------------------ субтитр (озвучка мәтіні, уақыты Whisper бойынша)
SUBS = [
    (0.11, 3.15, "Бір ғасыр бұрын қазақ даласында мектеп те,"),
    (3.25, 6.01, "ана тіліндегі оқулық та жоқтың қасы еді."),
    (6.59, 8.99, "Патша үкіметі қазақтың жерін алып,"),
    (8.99, 11.71, "баласын өз тілінде оқытуға жол бермеді."),
    (12.31, 15.43, "1905 жылы Қарқаралы петициясында"),
    (15.43, 17.81, "қазақ тілінде білім беру талабы жазылды."),
    (18.45, 20.59, "Оған мыңдаған адам қол қойды."),
    (21.67, 24.95, "Парта жоқ, тақта жоқ, кітап та жоқ."),
    (24.95, 29.93, "Сабақ киіз үйде, жертөледе, май шам жарығында өтті."),
    (30.29, 32.25, "Білім жолы осылай басталды."),
    (32.83, 38.25, "Ахмет Байтұрсынұлы 1895–1909 жылдары"),
    (38.29, 42.43, "Ақтөбе, Қостанай, Қарқаралы мектептерінде бала оқытты."),
    (42.85, 46.47, "Оның арманы — қазақ баласы ана тілінде сауат ашсын."),
    (47.25, 49.47, "Билік оларды тынымсыз аңдыды."),
    (49.91, 54.39, "1909 жылы Байтұрсынұлы Семей түрмесіне қамалып,"),
    (54.39, 57.33, "кейін туған өлкесінен жер аударылды."),
    (57.91, 61.87, "1911 жылы Міржақып Дулатұлы тұтқындалып,"),
    (61.93, 64.09, "бір жарым жыл түрмеде отырды."),
    (64.89, 68.73, "Айдауда жүрсе де, олар «Қазағым» деп жазуын тоқтатпады."),
    (69.23, 72.45, "Байтұрсынұлы қазақ тіліне лайық төте жазуды жасап,"),
    (73.13, 77.03, "1912 жылы «Оқу құралы» әліппесін шығарды."),
    (77.45, 80.17, "Бұл кітап кейін көп рет қайта басылды."),
    (80.17, 84.23, "Олар орыс және әлем білімін қазақ тіліне аударды."),
    (84.65, 88.27, "Байтұрсынұлы Крылов мысалдарын «Қырық мысал» етіп аударды."),
    (88.67, 93.00, "1914 жылы Дулатұлы қазақ тіліндегі"),
    (93.05, 96.51, "тұңғыш математика оқулығы — «Есеп құралын» жазды."),
    (97.91, 102.67, "1922 жылы Мағжан Жұмабаев «Педагогика» кітабын шығарды."),
    (103.43, 106.50, "Жүсіпбек Аймауытұлы психология оқулығын жазды."),
    (106.53, 110.23, "Қазақ мектебінің ғылыми негізі осылай қаланды."),
    (111.01, 116.95, "1913 жылы 2 ақпанда Орынборда «Қазақ» газеті шықты."),
    (117.22, 119.09, "Оны Байтұрсынұлы басқарды."),
    (119.84, 123.05, "Газет халықты оқуға, білімге шақырды."),
    (123.23, 129.29, "Жер мәселесін жазғаны үшін редактор 1915 жылы қайта тұтқындалды."),
    (129.96, 132.55, "Кеңес үкіметі тұсында да қуғын тоқтамады."),
    (133.19, 138.95, "1937–1938 жылдары Алаш зиялыларының көбі атылды."),
    (139.79, 144.05, "Олардың есімдері 1988 жылдан бастап қана ақталды."),
    (145.15, 147.01, "Бүгінгі ұстаздың қолында бәрі бар:"),
    (147.83, 153.35, "жарық сынып, заманауи құрал, интернет, ана тіліндегі оқулық."),
    (154.01, 158.09, "Алаш арыстары армандаған мектеп бүгін біздің қолымызда."),
]

# ------------------------------------------------------------------ кадрлар: (басы, клип, src уақыты, жылдамдық, z0, z1, (cx,cy)0, (cx,cy)1)
# «MAP:n» — карта сегменті. План түрлері: жалпы → орта → ірі → деталь, мағынаға сай.
SHOTS = [
    (0.00, "c01", 0.3, 1.0, 1.00, 1.06, (0.5, 0.5), (0.5, 0.48)),     # жалпы — дала
    (3.20, "c02", 4.3, 1.0, 1.06, 1.00, (0.5, 0.5), (0.5, 0.5)),      # орта — киіз үй, отбасы
    (6.45, "c03", 0.3, 1.0, 1.00, 1.08, (0.5, 0.5), (0.5, 0.55)),     # орта — патша шенеуніктері, карта
    (9.00, "c04", 0.3, 1.0, 1.00, 1.05, (0.5, 0.5), (0.5, 0.5)),      # жалпы — көш
    (12.20, "vo", 20.0, 1.0, 1.00, 1.04, (0.5, 0.5), (0.5, 0.5)),     # орта — петиция жазылуда
    (13.70, "MAP:1"),                                                  # «Қарқаралы» 14.01
    (16.40, "vo", 100.0, 1.0, 2.20, 2.30, (0.46, 0.74), (0.47, 0.74)),  # деталь — «талабы жазылды»
    (18.10, "c11", 1.0, 1.0, 1.00, 1.08, (0.5, 0.55), (0.42, 0.62)),  # деталь — қол қою (қаламұш)
    (21.55, "c05", 0.0, 0.75, 1.00, 1.05, (0.5, 0.5), (0.5, 0.5)),    # орта — киіз үйдегі сабақ
    (24.90, "c06", 0.0, 1.0, 1.00, 1.04, (0.5, 0.5), (0.5, 0.5)),     # орта — май шам
    (27.40, "c06", 3.4, 1.0, 1.00, 1.06, (0.5, 0.45), (0.5, 0.42)),   # ірі — балалар жүзі
    (30.25, "c01", 4.2, 1.0, 1.08, 1.14, (0.5, 0.5), (0.52, 0.48)),   # жалпы — «білім жолы»
    (32.80, "c08", 0.0, 0.84, 1.00, 1.05, (0.5, 0.5), (0.5, 0.45)),   # орта — Байтұрсынұлы сабақта
    (37.90, "MAP:2"),                                                  # Ақтөбе 38.29 · Қостанай 39.09 · Қарқаралы 40.23
    (42.50, "c07", 0.0, 0.75, 1.00, 1.04, (0.5, 0.5), (0.5, 0.5)),    # орта — тақта, «арманы»
    (47.10, "c09", 0.3, 1.0, 1.00, 1.06, (0.5, 0.5), (0.55, 0.5)),    # орта — терезе, аңду
    (49.80, "c18", 0.2, 1.0, 1.00, 1.06, (0.5, 0.5), (0.5, 0.45)),    # орта — түрме, шам
    (52.50, "MAP:3"),                                                  # «Семей» 52.97
    (55.00, "c04", 4.6, 1.0, 1.25, 1.32, (0.45, 0.55), (0.5, 0.55)),  # орта — жер аудару
    (57.80, "c09", 3.2, 1.0, 1.10, 1.20, (0.55, 0.5), (0.58, 0.5)),   # ірі — тұтқындау
    (61.90, "c10", 0.0, 0.86, 1.00, 1.06, (0.5, 0.5), (0.5, 0.5)),    # орта — камерада жазу
    (64.80, "vo", 60.0, 1.0, 2.20, 2.32, (0.46, 0.74), (0.48, 0.74)), # деталь — жазуын тоқтатпады
    (69.10, "c12", 0.0, 1.0, 1.00, 1.06, (0.5, 0.55), (0.5, 0.55)),   # деталь — төте жазу
    (73.10, "c18", 2.8, 0.72, 1.05, 1.12, (0.5, 0.6), (0.5, 0.62)),   # деталь — «Оқу құралы» кітабы
    (77.30, "c15", 0.2, 1.0, 1.00, 1.05, (0.5, 0.5), (0.5, 0.5)),     # орта — баспа
    (80.20, "c19", 0.0, 1.0, 1.00, 1.05, (0.4, 0.55), (0.38, 0.6)),   # орта — әлем білімі, кітап
    (84.55, "c07", 3.5, 0.58, 1.00, 1.05, (0.5, 0.45), (0.5, 0.42)),  # ірі — Байтұрсынұлы, «Қырық мысал»
    (88.50, "c13", 0.2, 1.0, 1.05, 1.12, (0.5, 0.5), (0.5, 0.48)),    # орта — Дулатұлы жазуда
    (92.80, "ESEP"),                                                   # деталь — есеп жазылған парақ
    (96.60, "vo", 40.0, 1.0, 1.00, 1.05, (0.5, 0.5), (0.5, 0.5)),     # жалпы — кабинет
    (99.90, "vo", 70.0, 1.0, 2.05, 2.20, (0.58, 0.68), (0.58, 0.68)), # деталь — «Педагогика»
    (103.20, "c14", 0.5, 0.85, 1.00, 1.18, (0.5, 0.6), (0.56, 0.78)), # деталь — ми суреттері бар кітап
    (106.60, "c21", 0.2, 0.65, 1.00, 1.05, (0.5, 0.5), (0.5, 0.45)),  # жалпы — Алаш арыстары, кітап
    (110.90, "c15", 3.2, 0.93, 1.06, 1.00, (0.5, 0.5), (0.5, 0.5)),   # орта — баспахана
    (114.00, "MAP:4"),                                                 # «Орынбор» 114.45
    (116.60, "c13", 4.3, 0.55, 1.10, 1.16, (0.5, 0.5), (0.5, 0.5)),   # орта — редактор
    (119.80, "c16", 0.2, 1.0, 1.00, 1.05, (0.5, 0.5), (0.5, 0.5)),    # орта — газет оқу
    (123.20, "c16", 3.6, 0.92, 1.22, 1.28, (0.45, 0.62), (0.45, 0.62)),  # ірі — «Қазақ» газеті
    (125.80, "c03", 4.2, 1.0, 1.20, 1.28, (0.5, 0.5), (0.55, 0.5)),   # орта — билік
    (129.50, "c17", 0.0, 0.6, 1.00, 1.08, (0.5, 0.5), (0.5, 0.55)),   # жалпы — шашылған беттер
    (139.60, "c21", 3.0, 0.6, 1.00, 1.04, (0.5, 0.45), (0.5, 0.45)),  # орта — Алаш арыстары
    (144.60, "c20", 0.0, 0.75, 1.00, 1.04, (0.5, 0.5), (0.5, 0.5)),   # жалпы — бүгінгі сынып
    (147.60, "c20", 2.25, 0.65, 1.08, 1.12, (0.55, 0.55), (0.55, 0.55)),  # орта — робототехника
    (150.60, "c20", 4.2, 0.6, 1.18, 1.24, (0.6, 0.6), (0.6, 0.62)),   # ірі — балалар, құрал
    (153.60, "final", 0.0, 1.0, 1.00, 1.05, (0.5, 0.5), (0.5, 0.48)), # соңғы сурет
]
XF = {"clip": 0, "map": 9}   # клип↔клип — таза кесу; карта — жұмсақ, қысқа dissolve (кадр)

# ------------------------------------------------------------------ карта
CITIES = {"Қарқаралы": (75.47, 49.41), "Ақтөбе": (57.17, 50.28), "Қостанай": (63.62, 53.21),
          "Семей": (80.23, 50.41), "Орынбор": (55.10, 51.77)}
S_FULL = 54.0
MAPS = {  # камера (lon, lat, масштаб) басы→соңы, пиндер (қала, уақыт), бағыт сызығы
    1: dict(cam0=(67.5, 48.4, S_FULL * 0.95), cam1=(71.0, 48.9, S_FULL * 1.35), pins=[("Қарқаралы", 14.0)],
            route=False, draw_border=True),
    2: dict(cam0=(66.5, 49.6, S_FULL * 1.05), cam1=(66.5, 50.2, S_FULL * 1.18),
            pins=[("Ақтөбе", 38.29), ("Қостанай", 39.09), ("Қарқаралы", 40.23)], route=True, draw_border=False),
    3: dict(cam0=(70.0, 48.6, S_FULL * 1.0), cam1=(76.5, 49.8, S_FULL * 1.5), pins=[("Семей", 52.97)],
            route=False, draw_border=False),
    4: dict(cam0=(64.0, 49.0, S_FULL * 1.0), cam1=(59.0, 50.6, S_FULL * 1.4), pins=[("Орынбор", 114.45)],
            route=False, draw_border=False),
}
COS = math.cos(math.radians(48))


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return 1 - (1 - t) ** 3


def ease_io(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ease_back(t, s=1.6):
    t = min(max(t, 0.0), 1.0) - 1
    return 1 + t * t * ((s + 1) * t + s)


class MapView:
    def __init__(self):
        geo = json.load(open(os.path.join(HERE, "gfx", "kz_region.json")))
        self.kz = geo.pop("KAZ")
        self.kz_main = max(self.kz, key=len)
        self.others = [r for v in geo.values() for r in v]
        r = np.random.default_rng(3)
        nz = r.normal(0, 1, (H // 6, W // 6)).astype(np.float32)
        nz = np.asarray(Image.fromarray(((nz * 18) + 128).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
                        ).astype(np.float32)[..., None] - 128
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        vig = 1 - 0.55 * np.clip(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2, 0, 1)
        self.bg = np.clip((np.array([17, 18, 20], np.float32) + nz * 0.35) * vig[..., None], 0, 255)
        self.f_lbl = ImageFont.truetype(F_SEMI, 44)

    @staticmethod
    def proj(lon, lat, cam):
        clon, clat, s = cam
        return W / 2 + (lon - clon) * COS * s, H / 2 - (lat - clat) * s

    def draw(self, n, t, t0, t1):
        m = MAPS[n]
        p = ease_io((t - t0) / (t1 - t0))
        cam = tuple(a + (b - a) * p for a, b in zip(m["cam0"], m["cam1"]))
        SS = 2
        lay = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)

        def P(pts):
            return [(x * SS, y * SS) for x, y in (self.proj(lo, la, cam) for lo, la in pts)]

        # градус торы
        for lon in range(40, 95, 5):
            d.line(P([(lon, 36), (lon, 60)]), fill=(255, 240, 220, 10), width=2)
        for lat in range(35, 62, 5):
            d.line(P([(38, lat), (95, lat)]), fill=(255, 240, 220, 10), width=2)
        for ring in self.others:
            d.polygon(P(ring), fill=(50, 41, 31, 255), outline=(104, 86, 64, 255))
        # Қазақстан — жылы сепия
        for ring in self.kz:
            d.polygon(P(ring), fill=(92, 70, 46, 255))
        lay = lay.resize((W, H), Image.LANCZOS)
        # шекара: алтын сызық + жарқыл (бірінші картада сызылып шығады)
        bl = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        db = ImageDraw.Draw(bl)
        k = ease((t - t0) / 1.1) if m["draw_border"] else 1.0
        for ring in self.kz:
            pts = P(ring)
            if ring is self.kz_main:
                pts = pts[:max(2, int(len(pts) * k))]
            elif k < 1:
                continue
            db.line(pts, fill=(232, 196, 128, 255), width=5, joint="curve")
        bl = bl.resize((W, H), Image.LANCZOS)
        glow = bl.filter(ImageFilter.GaussianBlur(10))
        lay.alpha_composite(glow)
        lay.alpha_composite(bl)
        if m["draw_border"] and k < 1 and k > 0:  # сызу ұшындағы жарық нүкте
            hx, hy = self.proj(*self.kz_main[max(0, int(len(self.kz_main) * k) - 1)], cam)
            sp = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(sp).ellipse((hx - 14, hy - 14, hx + 14, hy + 14), fill=(255, 230, 170, 200))
            lay.alpha_composite(sp.filter(ImageFilter.GaussianBlur(8)))
        d = ImageDraw.Draw(lay, "RGBA")
        # бағыт сызығы (пиндер арасында, үзік)
        if m["route"]:
            pins = m["pins"]
            for (a, ta), (b, tb) in zip(pins, pins[1:]):
                q = ease((t - tb + 0.45) / 0.55)
                if q <= 0:
                    continue
                x0, y0 = self.proj(*CITIES[a], cam)
                x1, y1 = self.proj(*CITIES[b], cam)
                L = math.hypot(x1 - x0, y1 - y0)
                nseg = int(L / 18)
                for i in range(nseg):
                    f0, f1 = i / nseg, (i + 0.55) / nseg
                    if f0 > q:
                        break
                    f1 = min(f1, q)
                    bend = lambda f: (x0 + (x1 - x0) * f - (y1 - y0) * 0.12 * math.sin(math.pi * f),
                                      y0 + (y1 - y0) * f + (x1 - x0) * 0.12 * math.sin(math.pi * f))
                    d.line([bend(f0), bend(f1)], fill=ACC_L + (220,), width=4)
        # пиндер
        for name, tp in m["pins"]:
            lt = t - tp + 0.15
            if lt < 0:
                continue
            x, y = self.proj(*CITIES[name], cam)
            for ph in (0.0, 0.9):  # толқын
                w = ((lt + ph) % 1.8) / 1.8
                r = 14 + 70 * w
                a = int(150 * (1 - w) * min(1, lt / 0.3))
                d.ellipse((x - r, y - r, x + r, y + r), outline=ACC_L + (a,), width=3)
            sc = ease_back(lt / 0.45)
            r = 15 * sc
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(g).ellipse((x - 34, y - 34, x + 34, y + 34), fill=ACC + (int(150 * min(1, lt / 0.3)),))
            lay.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
            d = ImageDraw.Draw(lay, "RGBA")
            d.ellipse((x - r, y - r, x + r, y + r), fill=ACC + (255,), outline=(255, 255, 255, 255), width=4)
            d.ellipse((x - r * 0.3, y - r * 0.3, x + r * 0.3, y + r * 0.3), fill=(255, 255, 255, 255))
            # атау — пиннің оң жағынан сырғып шығады
            kl = ease((lt - 0.2) / 0.45)
            if kl > 0:
                tw = d.textlength(name, font=self.f_lbl)
                lx = x + 34 + (1 - kl) * 24
                ly = y - 30
                tl = Image.new("RGBA", (int(tw) + 60, 110), (0, 0, 0, 0))
                td = ImageDraw.Draw(tl)
                td.text((30, 20), name, font=self.f_lbl, fill=(0, 0, 0, 255))
                sh = tl.filter(ImageFilter.GaussianBlur(8))
                sh.putalpha(sh.split()[3].point(lambda v: int(v * 0.7 * kl)))
                lay.alpha_composite(sh, (int(lx - 30), int(ly - 20)))
                d = ImageDraw.Draw(lay, "RGBA")
                d.text((lx, ly), name, font=self.f_lbl, fill=(250, 238, 214, int(255 * kl)))
                d.line([(lx, ly + 62), (lx + tw * kl, ly + 62)], fill=ACC_L + (int(200 * kl),), width=3)
        base = Image.fromarray(self.bg.astype(np.uint8)).convert("RGBA")
        base.alpha_composite(lay)
        return np.asarray(base.convert("RGB")).astype(np.float32)


class EsepPage:
    """«Есеп құралы» — ескі қағазға қолмен жазылып жатқан арифметика (деталь план)."""

    def __init__(self):
        PW, PH = 2600, 1500
        self.PW, self.PH = PW, PH
        r = np.random.default_rng(14)
        yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
        def lowfreq(sc, amp):
            n = r.normal(0, 1, (PH // sc + 2, PW // sc + 2)).astype(np.float32)
            im = Image.fromarray(((n * 40) + 128).clip(0, 255).astype(np.uint8)).resize((PW, PH), Image.BICUBIC)
            return (np.asarray(im).astype(np.float32) - 128) / 40 * amp
        base = np.array([214, 192, 150], np.float32)
        tone = lowfreq(220, 10) + lowfreq(40, 4) + r.normal(0, 3, (PH, PW)).astype(np.float32)
        edge = np.clip(np.minimum.reduce([xx, yy, PW - xx, PH - yy]) / 260, 0, 1) ** 0.6
        paper = (base[None, None] + tone[..., None]) * (0.72 + 0.28 * edge[..., None])
        paper[..., 2] -= (1 - edge) * 18
        im = Image.fromarray(paper.clip(0, 255).astype(np.uint8)).convert("RGBA")
        d = ImageDraw.Draw(im, "RGBA")
        for y in range(170, PH - 80, 92):            # тетрадь сызықтары
            d.line([(110, y), (PW - 110, y)], fill=(120, 96, 70, 46), width=2)
        d.line([(300, 90), (300, PH - 90)], fill=(150, 70, 60, 60), width=3)   # жиек сызығы
        self.paper = im
        f = ImageFont.truetype(os.path.join(HERE, "gfx", "Caveat.ttf"), 120)
        f.set_variation_by_axes([620])
        fs = ImageFont.truetype(os.path.join(HERE, "gfx", "Caveat.ttf"), 128)
        fs.set_variation_by_axes([620])
        items = [  # (x, y, мәтін, шрифт, басы, соңы)  — уақыт сегмент ішіндегі секунд
            (360, 196, "1)  27 + 15 = 42", f, 0.05, 0.85),
            (360, 380, "2)  64 − 18 = 46", f, 0.75, 1.55),
            (360, 564, "3)  12 × 4 = 48", f, 1.45, 2.15),
            (360, 748, "4)  96 : 8 = 12", f, 2.05, 2.75),
            (1640, 230, "  375", fs, 0.4, 0.9),
            (1640, 380, "+248", fs, 1.0, 1.5),
            (1640, 590, "  623", fs, 2.4, 3.0),
        ]
        self.items = []
        for x, y, txt, ff, a, b in items:
            m = Image.new("L", (PW, PH), 0)
            ImageDraw.Draw(m).text((x, y), txt, font=ff, fill=255)
            bb = m.getbbox()
            self.items.append((m.filter(ImageFilter.GaussianBlur(0.8)), bb, a, b))
        lm = Image.new("L", (PW, PH), 0)
        ImageDraw.Draw(lm).line([(1650, 560), (1990, 548)], fill=255, width=7)
        self.items.append((lm.filter(ImageFilter.GaussianBlur(0.8)), lm.getbbox(), 1.6, 2.2))
        ink = Image.new("RGBA", (PW, PH), (38, 28, 22, 255))
        self.ink = ink
        g = 1 - 0.55 * np.clip(((xx - PW * 0.28) / (PW * 0.9)) ** 2 + ((yy - PH * 0.2) / (PH * 0.9)) ** 2, 0, 1)
        self.light = g[..., None].astype(np.float32)          # шамның жылы жарығы (сол жақ жоғарыдан)

    def draw(self, t, t0, t1):
        lt = t - t0
        im = self.paper.copy()
        mask = Image.new("L", (self.PW, self.PH), 0)
        pen = None
        for m, (x0, y0, x1, y1), a, b in self.items:
            q = (lt - a) / (b - a)
            if q <= 0:
                continue
            q = min(q, 1.0)
            xr = x0 + (x1 - x0) * q
            rev = Image.new("L", (self.PW, self.PH), 0)
            ImageDraw.Draw(rev).rectangle((x0 - 4, y0 - 20, xr, y1 + 20), fill=255)
            mask = Image.composite(m, mask, rev.point(lambda v: 255 if v else 0)) if q < 1 else \
                Image.fromarray(np.maximum(np.asarray(mask), np.asarray(m)))
            if q < 1:
                pen = (xr, (y0 + y1) / 2 + 10)
        im.alpha_composite(Image.composite(self.ink, Image.new("RGBA", im.size, (0, 0, 0, 0)), mask))
        if pen:   # қаламның көлеңкесі — жазу ұшымен жылжиды
            sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
            px, py = pen
            ImageDraw.Draw(sh).line([(px + 10, py + 10), (px + 520, py + 420)], fill=(30, 20, 10, 90), width=34)
            im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(22)))
        p = ease_io(lt / (t1 - t0))
        z = 1.0 + 0.10 * p
        ang = -2.0 + 0.8 * p
        cw, ch = 2400 / z, 1350 / z
        cx, cy = self.PW * (0.47 + 0.03 * p), self.PH * (0.47 + 0.01 * p)
        rot = im.rotate(ang, resample=Image.BICUBIC, center=(cx, cy), fillcolor=(20, 14, 10, 255))
        fr = rot.resize((W, H), Image.BICUBIC, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)).convert("RGB")
        a = np.asarray(fr).astype(np.float32)
        light = np.asarray(Image.fromarray((self.light[..., 0] * 255).astype(np.uint8)).resize(
            (W, H), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))).astype(np.float32)[..., None] / 255
        a = a * light * np.array([1.04, 0.98, 0.88], np.float32)
        return a


# ------------------------------------------------------------------ видео
def load(name, start, dur, speed):
    if name == "final":
        im = Image.open(f"{SRC}/final.jpg").convert("RGB")
        s = max(W / im.width, H / im.height)
        im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
        x0, y0 = (im.width - W) // 2, (im.height - H) // 2
        return [np.asarray(im.crop((x0, y0, x0 + W, y0 + H)))]
    vf = []
    src_dur = dur * speed + 0.2
    if speed < 0.99:
        vf.append(f"setpts=PTS/{speed}")
        vf.append(f"minterpolate=fps={FPS}:mi_mode=blend")
    cmd = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(src_dur), "-i", f"{SRC}/{name}.mp4"]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (W * H * 3)
    return [np.frombuffer(raw, np.uint8, W * H * 3, i * W * H * 3).reshape(H, W, 3) for i in range(n)]


def kenburns(fr, z, cx, cy):
    im = Image.fromarray(fr)
    cw, ch = W / z, H / z
    x0 = min(max(cx * W - cw / 2, 0), W - cw)
    y0 = min(max(cy * H - ch / 2, 0), H - ch)
    return np.asarray(im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))).astype(np.float32)


_VIG = None
_GR = None


def finish(a, fi):
    global _VIG, _GR
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        v = 1 - 0.28 * np.clip(((xx - W / 2) / (W * 0.7)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2, 0, 1)
        b = 1 - 0.42 * np.clip((yy - H * 0.74) / (H * 0.26), 0, 1) ** 1.6   # субтитр үшін төменгі градиент
        _VIG = (v * b)[..., None]
        r = np.random.default_rng(9)
        _GR = [np.asarray(Image.fromarray(r.normal(128, 40, (H // 2, W // 2)).clip(0, 255).astype(np.uint8))
                          .resize((W, H), Image.BILINEAR)).astype(np.float32)[..., None] - 128 for _ in range(6)]
    a = a / 255
    a = np.where(a > 0.86, 0.86 + (a - 0.86) * 0.6, a)
    a = 0.5 + (a - 0.5) * 1.05
    a = a * _VIG * 255 + _GR[fi % 6] * 0.05
    return np.clip(a, 0, 255)


class Subs:
    def __init__(self):
        self.f = ImageFont.truetype(F_SEMI, 46)
        self.cache = {}

    def layer(self, i):
        if i in self.cache:
            return self.cache[i]
        txt = SUBS[i][2]
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        words, lines, cur = txt.split(), [], ""
        for w in words:
            nxt = (cur + " " + w).strip()
            if cur and d0.textlength(nxt, font=self.f) > W * 0.72:
                lines.append(cur)
                cur = w
            else:
                cur = nxt
        lines.append(cur)
        lh = 60
        lay = Image.new("RGBA", (W, lh * len(lines) + 80), (0, 0, 0, 0))
        m = Image.new("L", lay.size, 0)
        dm = ImageDraw.Draw(m)
        for li, ln in enumerate(lines):
            tw = d0.textlength(ln, font=self.f)
            dm.text(((W - tw) / 2, 40 + li * lh), ln, font=self.f, fill=255)
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        sh.putalpha(m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.85)))
        lay.alpha_composite(sh)
        sh2 = Image.new("RGBA", lay.size, (0, 0, 0, 0))
        sh2.putalpha(m.filter(ImageFilter.GaussianBlur(2)).point(lambda v: int(v * 0.6)))
        lay.alpha_composite(sh2)
        fg = Image.new("RGBA", lay.size, (252, 246, 234, 255))
        fg.putalpha(m)
        lay.alpha_composite(fg)
        self.cache[i] = lay
        return lay

    def draw(self, cv, t):
        for i, (a, b, _) in enumerate(SUBS):
            b = min(b + 0.25, SUBS[i + 1][0] - 0.12) if i + 1 < len(SUBS) else b + 0.6
            if a - 0.1 <= t <= b:
                k = min(ease((t - a + 0.1) / 0.15), ease((b - t) / 0.12))
                lay = self.layer(i)
                if k < 1:
                    lay = lay.copy()
                    lay.putalpha(lay.split()[3].point(lambda v: int(v * k)))
                y = (H - 70 if t < 153.6 else H - 200) - lay.height + 40   # соңғы суретте баннерден жоғары
                cv.alpha_composite(lay, (0, int(y + (1 - k) * 6)))


def main():
    starts = [s[0] for s in SHOTS] + [TOTAL]
    mv = MapView()
    esep = EsepPage()
    subs = Subs()
    cache = {}

    def shot_frame(ci, t):
        sh = SHOTS[ci]
        a, b = starts[ci], starts[ci + 1]
        if sh[1].startswith("MAP:"):
            return mv.draw(int(sh[1][4:]), t, a, b)
        if sh[1] == "ESEP":
            return esep.draw(t, a, b)
        if ci not in cache:
            cache[ci] = load(sh[1], sh[2], b - a + 0.6, sh[3])
        fr = cache[ci]
        lf = min(int(round((t - a) * FPS)), len(fr) - 1)
        p = ease_io((t - a) / (b - a))
        z = sh[4] + (sh[5] - sh[4]) * p
        cx = sh[6][0] + (sh[7][0] - sh[6][0]) * p
        cy = sh[6][1] + (sh[7][1] - sh[6][1]) * p
        return kenburns(fr[max(lf, 0)], z, cx, cy)

    def frame(fi):
        t = fi / FPS
        ci = max(i for i in range(len(SHOTS)) if starts[i] <= t)
        for k in list(cache):
            if k < ci - 1:
                del cache[k]
        img = shot_frame(ci, t)
        if ci > 0:
            is_map = SHOTS[ci][1].startswith("MAP") or SHOTS[ci - 1][1].startswith("MAP")
            xf = XF["map" if is_map else "clip"] / FPS
            if t - starts[ci] < xf:   # алдыңғы кадрдан жұмсақ ауысу
                q = ease_io((t - starts[ci]) / xf)
                img = shot_frame(ci - 1, t) * (1 - q) + img * q
        if 129.0 <= t < 140.1:    # репрессия бөлімі — сәл қараңғы, суық (жұмсақ кіріп-шығады)
            g = min(ease_io((t - 129.0) / 0.5), ease_io((140.1 - t) / 0.5))
            lum = img.mean(2, keepdims=True)
            img = img * (1 - g) + (lum + (img - lum) * 0.55) * 0.82 * g
        img = finish(img, fi)
        if t < 0.6:
            img = img * ease(t / 0.6)
        if t > TOTAL - 1.0:
            img = img * ease((TOTAL - t) / 1.0)
        cv = Image.fromarray(img.astype(np.uint8)).convert("RGBA")
        subs.draw(cv, t)
        return np.asarray(cv.convert("RGB"))

    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            cache.clear()
            Image.fromarray(frame(int(float(s) * FPS))).save(OUT.replace(".mp4", f"_{s}.png"))
        return

    n = int(TOTAL * FPS)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                            "-r", str(FPS), "-i", "-", "-i", f"{SRC}/vo.wav",
                            "-af", "highpass=f=60,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=150,"
                                   "loudnorm=I=-16:TP=-1.5:LRA=9,aresample=48000",
                            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "19",
                            "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-ar", "48000", "-t", str(TOTAL), "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    for fi in range(n):
        enc.stdin.write(frame(fi).tobytes())
        if fi % 240 == 0:
            print(f"{fi}/{n}", flush=True)
    enc.stdin.close()
    enc.wait()
    print("done")


if __name__ == "__main__":
    main()

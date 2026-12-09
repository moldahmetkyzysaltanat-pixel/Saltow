"""2.5D «тірі сурет» анимациясы: ауыз (lip-sync), көз жыпылықтау, қарашық,
бас шайқалуы және тыныс алу — бір статикалық 3D-мультфильм суретінен.

Барлық координаттар — бастапқы суреттің (1438×2576) пиксельдері.
"""
import math

import cv2
import numpy as np


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


class Character:
    def __init__(self, mouth, mouth_hw, jaw_h, eyes, head_c, head_r, pivot, body_x, shoulder_y, seat_y,
                 gap_max, smile=0.0, inner_top=(46, 14, 18), inner_bot=(112, 44, 48)):
        self.mouth = mouth            # (cx, cy) — еріндердің түйіскен сызығы
        self.hw = mouth_hw            # ауыздың жарты ені
        self.jaw_h = jaw_h            # иек аймағының биіктігі (ауыз ашылғанда төмен жылжиды)
        self.eyes = eyes              # [(cx, cy, rx, ry)]
        self.head_c, self.head_r = head_c, head_r
        self.pivot = pivot            # мойын — бас айналатын нүкте
        self.body_x = body_x          # (x0, x1)
        self.shoulder_y, self.seat_y = shoulder_y, seat_y
        self.gap_max = gap_max
        self.smile = smile            # ерін сызығының иілуі (бұрыштары жоғары), px
        self.inner_top = np.array(inner_top, np.float32)
        self.inner_bot = np.array(inner_bot, np.float32)
        # ROI — бас + иық
        hx, hy = head_c
        rx, ry = head_r
        self.roi = (int(max(0, min(hx - rx * 1.5, body_x[0]))), int(max(0, hy - ry * 1.45)),
                    int(max(hx + rx * 1.5, body_x[1])), int(seat_y))

    # ------------------------------------------------------------------ ауыз
    def mouth_open(self, img, o, rnd=0.0):
        """o ∈ [0,1] — ашылу, rnd ∈ [0,1] — еріннің дөңгеленуі (о, ө, у, ұ, ү).
        Төменгі ерін мен иек төмен жылжиды, дөңгеленгенде ерін бұрыштары
        ішке тартылады; арасы — жұмсақ ауыз қуысы, үлкен ашылғанда ғана тістер."""
        if o < 0.015 and rnd < 0.05:
            return
        cx, cy = self.mouth
        H = self.jaw_h
        hw = self.hw * (1 - 0.30 * rnd) * (1 - 0.05 * o)
        G = self.gap_max * o * (1 + 0.12 * rnd)
        x0, x1 = int(cx - self.hw * 1.7), int(cx + self.hw * 1.7)
        y0, y1 = int(cy - 30), int(cy + H + 6)
        reg = img[y0:y1, x0:x1].astype(np.float32)
        hh, ww = reg.shape[:2]
        xs = np.arange(ww, dtype=np.float32)[None, :] + x0
        ys = np.arange(hh, dtype=np.float32)[:, None] + y0
        ufull = np.clip((xs - cx) / (self.hw * 1.05), -1.3, 1.3)
        line = cy - self.smile * ufull * ufull        # ерін түйіскен сызық (күлімсіреу)
        dy = ys - line
        # ерінді жиыру (pucker): ерін жолағында көлденең сығу
        lipband = smooth((22 - np.abs(dy - 2)) / 14)
        ux = (xs - cx) / (self.hw * 1.45)
        wx = np.clip(1 - ux * ux, 0, 1)
        squeeze = 1 + 0.30 * rnd * wx * lipband
        src_x = cx + (xs - cx) * squeeze
        u = (xs - cx) / hw
        prof = np.clip(1 - u * u, 0, 1) ** (1.35 - 0.8 * rnd)
        g = G * prof
        gu = 0.38 * g
        src_y = np.where(dy >= 0, line + (dy - g) * H / np.maximum(H - g, 1), ys)
        src_y = np.where(dy >= H, ys, src_y)
        up = (dy < 0) & (dy > -20)
        src_y = np.where(up, ys + gu * (dy + 20) / 20, src_y)
        mx = np.broadcast_to(src_x - x0, (hh, ww)).astype(np.float32)
        my = np.broadcast_to(src_y - y0, (hh, ww)).astype(np.float32)
        warped = cv2.remap(reg, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if G > 0.4:
            top = line - gu
            bot = line + g
            a = smooth((ys - top) / 2.2 + 0.5) * smooth((bot - ys) / 2.2 + 0.5)
            a = a * smooth((1 - np.abs(u)) * 2.5)
            span = np.maximum(bot - top, 1)
            k = np.clip((ys - top) / span, 0, 1)[..., None]
            inner = self.inner_top * (1 - k) + self.inner_bot * k
            # жоғарғы тістер — тек айқын ашылғанда, жұмсақ
            tv = smooth((o - 0.35) / 0.3) * (1 - 0.7 * rnd)
            if tv > 0.01:
                th = np.minimum(span * 0.24, 3.5)
                tm = (smooth((top + th - ys) / 1.6) * smooth((0.62 - np.abs(u)) * 3) * tv * 0.6)[..., None]
                inner = inner * (1 - tm) + np.array([196, 176, 168], np.float32) * tm
            inner = inner * (1 - 0.4 * np.clip(np.abs(u), 0, 1))[..., None]
            a = a[..., None]
            warped = warped * (1 - a) + inner * a
        img[y0:y1, x0:x1] = np.clip(warped, 0, 255).astype(img.dtype)

    # ------------------------------------------------------------------ көз
    def eye_lids(self, img, b, gaze=0.0):
        for (cx, cy, rx, ry) in self.eyes:
            x0, x1 = int(cx - rx * 1.4), int(cx + rx * 1.4)
            y0, y1 = int(cy - ry * 2.2), int(cy + ry * 1.6)
            reg = img[y0:y1, x0:x1].astype(np.float32)
            hh, ww = reg.shape[:2]
            xs = np.arange(ww, dtype=np.float32)[None, :] + x0
            ys = np.arange(hh, dtype=np.float32)[:, None] + y0
            # қарашық (gaze): көз ішінде көлденең жылжу
            if abs(gaze) > 0.05:
                q = ((xs - cx) / (rx * 0.95)) ** 2 + ((ys - cy) / (ry * 0.95)) ** 2
                w = np.clip(1 - q, 0, 1) ** 2
                mx = np.broadcast_to(xs - x0 - gaze * w, (hh, ww)).astype(np.float32)
                my = np.broadcast_to(ys - y0, (hh, ww)).astype(np.float32)
                reg = cv2.remap(reg, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            if b > 0.02:
                # үстіңгі қабақ (тері + кірпік) төмен созылады
                rxx, ryy = rx * 1.08, ry * 1.12
                v = np.clip(1 - ((xs - cx) / rxx) ** 2, 0, 1)
                topb = cy - ryy * np.sqrt(v) - 2
                botb = cy + ryy * np.sqrt(v) * 0.85 + 1
                edge = topb + b * (botb - topb)
                s = ry * 0.75
                tops = topb - s
                inband = (ys >= tops) & (ys <= edge)
                src = np.where(inband, tops + (ys - tops) * s / np.maximum(edge - tops, 1), ys)
                src = np.broadcast_to(src, (hh, ww)).astype(np.float32) - y0
                mxx = np.broadcast_to(xs - x0, (hh, ww)).astype(np.float32)
                warped = cv2.remap(reg, mxx, src, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                inside = smooth((rxx * 1.05 - np.abs(xs - cx)) / (rx * 0.35))
                wgt = np.broadcast_to(inside, (hh, ww))[..., None]
                # жабылған қабақтың сызығы
                line = np.clip(1.8 - np.abs(ys - edge) * 0.8, 0, 1) * smooth((rxx - np.abs(xs - cx)) / 4) * smooth((b - 0.45) / 0.4)
                warped = warped * (1 - 0.55 * line[..., None]) + np.array([40, 26, 24], np.float32) * 0.55 * line[..., None]
                reg = reg * (1 - wgt) + warped * wgt
            img[y0:y1, x0:x1] = np.clip(reg, 0, 255).astype(img.dtype)

    # ------------------------------------------------------------------ бас + дене
    def body_maps(self, theta, tx, ty, lift):
        """Бас айналуы (θ, рад), ығысу (tx,ty) және иықтың көтерілуі (lift)
        үшін ROI ішіндегі кері карта (map_x, map_y)."""
        x0, y0, x1, y1 = self.roi
        xs = np.arange(x0, x1, dtype=np.float32)[None, :]
        ys = np.arange(y0, y1, dtype=np.float32)[:, None]
        hx, hy = self.head_c
        rx, ry = self.head_r
        q = np.sqrt(((xs - hx) / rx) ** 2 + ((ys - hy) / ry) ** 2)
        wh = smooth((1.38 - q) / 0.38)
        px, py = self.pivot
        wh = wh * smooth((py + 40 - ys) / 80)
        th = theta * wh
        c, s = np.cos(-th), np.sin(-th)
        dx, dy = xs - px, ys - py
        sx = px + c * dx - s * dy - tx * wh
        sy = py + s * dx + c * dy - ty * wh
        # тыныс: иық көтеріледі, отырғышқа қарай азаяды
        bx0, bx1 = self.body_x
        gx = smooth((xs - bx0) / 50) * smooth((bx1 - xs) / 50)
        sh = self.shoulder_y
        prof = np.where(ys < sh, wh, smooth((self.seat_y - ys) / (self.seat_y - sh)))
        wb = np.maximum(prof * gx, wh)
        sy = sy + lift * wb
        return (sx - x0).astype(np.float32), (sy - y0).astype(np.float32)

    def apply_body(self, img, alpha, theta, tx, ty, lift):
        x0, y0, x1, y1 = self.roi
        mx, my = self.body_maps(theta, tx, ty, lift)
        img[y0:y1, x0:x1] = cv2.remap(np.ascontiguousarray(img[y0:y1, x0:x1]), mx, my, cv2.INTER_LINEAR,
                                      borderMode=cv2.BORDER_REPLICATE)
        alpha[y0:y1, x0:x1] = cv2.remap(np.ascontiguousarray(alpha[y0:y1, x0:x1]), mx, my, cv2.INTER_LINEAR,
                                        borderMode=cv2.BORDER_REPLICATE)


# ---------------------------------------------------------------------- сигналдар
def envelope(wav, sr, fps, total_frames, t0):
    """Дауыстың қаттылығы → ауыз ашылуы (кадр бойынша, 0..1)."""
    hop = sr // fps
    n = len(wav) // hop
    rms = np.array([np.sqrt(np.mean(wav[i * hop:(i + 1) * hop] ** 2) + 1e-9) for i in range(n)])
    db = 20 * np.log10(rms + 1e-9)
    ref = np.percentile(db[db > db.max() - 40], 90) if n else 0
    o = np.clip((db - (ref - 26)) / 22, 0, 1)
    # жылдам ашылып, сәл баяу жабылады — табиғи көрінеді
    sm = np.zeros_like(o)
    v = 0.0
    for i, x in enumerate(o):
        v = v + (x - v) * (0.75 if x > v else 0.45)
        sm[i] = v
    out = np.zeros(total_frames)
    f0 = int(round(t0 * fps))
    m = min(len(sm), total_frames - f0)
    if m > 0:
        out[f0:f0 + m] = np.maximum(out[f0:f0 + m], sm[:m])
    return out


def blink_track(total_frames, fps, seed, mean_gap=3.2):
    rng = np.random.default_rng(seed)
    b = np.zeros(total_frames)
    t = rng.uniform(0.6, 2.0)
    while t * fps < total_frames:
        f = int(t * fps)
        shape = [0.35, 0.8, 1.0, 1.0, 0.7, 0.35, 0.12]   # ~7 кадр ≈ 230 мс
        for k, v in enumerate(shape):
            if f + k < total_frames:
                b[f + k] = max(b[f + k], v)
        t += rng.uniform(0.6, 1.4) * mean_gap
        if rng.random() < 0.18:   # кейде қос жыпылықтау
            t2 = (f + 9) / fps
            for k, v in enumerate(shape):
                if int(t2 * fps) + k < total_frames:
                    b[int(t2 * fps) + k] = max(b[int(t2 * fps) + k], v)
    return b


def noise1d(total_frames, fps, seed, speeds=(0.13, 0.31, 0.57)):
    rng = np.random.default_rng(seed)
    t = np.arange(total_frames) / fps
    out = np.zeros(total_frames)
    for i, f in enumerate(speeds):
        out += math.pow(0.55, i) * np.sin(2 * math.pi * f * t + rng.uniform(0, 6.28))
    return out / 1.8


# ---------------------------------------------------------------------- визема (әріп → ауыз пішіні)
VIS = {}
for ch in "аәяа":
    VIS[ch] = (1.0, 0.0)
for ch in "еэ":
    VIS[ch] = (0.72, 0.0)
for ch in "оө":
    VIS[ch] = (0.70, 0.85)
for ch in "уұүю":
    VIS[ch] = (0.38, 1.0)
for ch in "ыіий":
    VIS[ch] = (0.42, 0.0)
for ch in "мбп":
    VIS[ch] = (0.0, 0.15)
for ch in "вф":
    VIS[ch] = (0.12, 0.0)
for ch in "шжщчс":
    VIS[ch] = (0.28, 0.45)
CONS = (0.26, 0.0)


def _align(text, words, dur):
    """Мәтін сөздерін Whisper сөздерінің уақытына сәйкестендіру."""
    tw = [w for w in text.replace("—", " ").split() if any(c.isalpha() for c in w)]
    ww = [w for w in words if any(c.isalpha() for c in w[0])]
    if ww and len(ww) == len(tw):
        return [(t, s, e) for t, (_, s, e) in zip(tw, ww)]
    s0 = ww[0][1] if ww else 0.05
    s1 = ww[-1][2] if ww else dur - 0.05
    lens = [len(t) + 1 for t in tw]
    tot = sum(lens)
    out, acc = [], s0
    for t, n in zip(tw, lens):
        d = (s1 - s0) * n / tot
        out.append((t, acc, acc + d * 0.92))
        acc += d
    return out


def viseme_track(text, words, wav, sr, fps, total_frames, t0):
    """Әріп-әріппен ауыз пішіні (ашылу, дөңгелену) + дыбыс қаттылығымен табиғи араласуы."""
    dur = len(wav) / sr
    keys = []   # (уақыт, ашылу, дөңгелену)
    for w, s, e in _align(text, words, dur):
        letters = [c for c in w.lower() if c.isalpha()]
        if not letters:
            continue
        step = (e - s) / len(letters)
        for j, c in enumerate(letters):
            ov, rv = VIS.get(c, CONS)
            keys.append((s + (j + 0.5) * step, ov, rv))
        keys.append((e + 0.04, 0.05, 0.0))
    n = int(np.ceil(dur * fps)) + 2
    tt = np.arange(n) / fps
    if keys:
        kt = np.array([k[0] for k in keys])
        ko = np.interp(tt, kt, [k[1] for k in keys], left=0, right=0)
        kr = np.interp(tt, kt, [k[2] for k in keys], left=0, right=0)
    else:
        ko = kr = np.zeros(n)
    env = envelope(wav, sr, fps, n, 0.0)
    gate = np.clip(env * 2.2, 0, 1)
    op = (0.62 * ko + 0.38 * env) * (0.35 + 0.65 * gate)
    # коартикуляция — жұмсақ ауысу (робот сияқты тықылдамасын)
    ker = np.exp(-0.5 * (np.arange(-3, 4) / 1.15) ** 2)
    ker /= ker.sum()
    op = np.convolve(op, ker, "same")
    kr = np.convolve(kr * (0.3 + 0.7 * gate), ker, "same")
    o_full = np.zeros(total_frames)
    r_full = np.zeros(total_frames)
    f0 = int(round(t0 * fps))
    mlen = max(0, min(n, total_frames - f0))
    o_full[f0:f0 + mlen] = op[:mlen]
    r_full[f0:f0 + mlen] = kr[:mlen]
    return np.clip(o_full, 0, 1), np.clip(r_full, 0, 1)

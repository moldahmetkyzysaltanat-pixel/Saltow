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
                 gap_max, inner_top=(62, 22, 28), inner_bot=(120, 46, 52)):
        self.mouth = mouth            # (cx, cy) — еріндердің түйіскен сызығы
        self.hw = mouth_hw            # ауыздың жарты ені
        self.jaw_h = jaw_h            # иек аймағының биіктігі (ауыз ашылғанда төмен жылжиды)
        self.eyes = eyes              # [(cx, cy, rx, ry)]
        self.head_c, self.head_r = head_c, head_r
        self.pivot = pivot            # мойын — бас айналатын нүкте
        self.body_x = body_x          # (x0, x1)
        self.shoulder_y, self.seat_y = shoulder_y, seat_y
        self.gap_max = gap_max
        self.inner_top = np.array(inner_top, np.float32)
        self.inner_bot = np.array(inner_bot, np.float32)
        # ROI — бас + иық
        hx, hy = head_c
        rx, ry = head_r
        self.roi = (int(max(0, min(hx - rx * 1.5, body_x[0]))), int(max(0, hy - ry * 1.45)),
                    int(max(hx + rx * 1.5, body_x[1])), int(seat_y))

    # ------------------------------------------------------------------ ауыз
    def mouth_open(self, img, o, wide=0.0):
        """o ∈ [0,1] — ашылу дәрежесі. Төменгі ерін мен иекті төмен тартып,
        арасын ауыз қуысымен (қараңғы + жоғарғы тістер) толтырады."""
        if o < 0.02:
            return
        cx, cy = self.mouth
        hw, H = self.hw * (1 - 0.12 * o + 0.1 * wide), self.jaw_h
        G = self.gap_max * o
        x0, x1 = int(cx - self.hw * 1.6), int(cx + self.hw * 1.6)
        y0, y1 = int(cy - 26), int(cy + H + 6)
        reg = img[y0:y1, x0:x1].astype(np.float32)
        hh, ww = reg.shape[:2]
        xs = np.arange(ww, dtype=np.float32)[None, :] + x0
        ys = np.arange(hh, dtype=np.float32)[:, None] + y0
        u = (xs - cx) / hw
        prof = np.clip(1 - u * u, 0, 1) ** 1.4          # ортасы көбірек ашылады
        g = G * prof                                      # төменгі ерін жылжуы
        gu = 0.22 * g                                     # жоғарғы ерін сәл көтеріледі
        # төменгі бөлік: [cy, cy+H] → [cy+g, cy+H]
        dy = ys - cy
        src_y = np.where(dy >= 0, cy + (dy - g) * H / np.maximum(H - g, 1), ys)
        src_y = np.where(dy >= H, ys, src_y)
        # жоғарғы ерін: [cy-18, cy] → [cy-18, cy-gu]
        up = (dy < 0) & (dy > -18)
        src_y = np.where(up, ys + gu * (dy + 18) / 18, src_y)
        src_x = np.broadcast_to(xs, src_y.shape).astype(np.float32)
        mx = (src_x - x0).astype(np.float32)
        my = (src_y - y0).astype(np.float32)
        warped = cv2.remap(reg, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        # ауыз қуысы: y ∈ (cy - gu, cy + g)
        top = cy - gu
        bot = cy + g
        a = np.clip(ys - top + 0.5, 0, 1) * np.clip(bot - ys + 0.5, 0, 1)
        a = a * smooth((1 - np.abs(u)) * 3.0)
        span = np.maximum(bot - top, 1)
        k = np.clip((ys - top) / span, 0, 1)[..., None]
        inner = self.inner_top * (1 - k) + self.inner_bot * k
        # жоғарғы тістер — ашық жолақ
        teeth_h = np.minimum(span * 0.32, 5.0)
        tm = (np.clip(top + teeth_h - ys, 0, 1) * smooth((0.78 - np.abs(u)) * 4) * min(1.0, o * 1.6))[..., None]
        inner = inner * (1 - tm) + np.array([238, 232, 226], np.float32) * tm
        # бұрыштарда көлеңке
        inner = inner * (1 - 0.35 * np.clip(np.abs(u), 0, 1))[..., None]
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

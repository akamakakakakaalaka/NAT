"""Is a looped sample one of the plain synthesiser waves? Decided by its harmonics: sine, triangle, square, pulse (duty), saw."""
import numpy as np


def harmonics(d, sl, P, n=24):
    """amplitudes of harmonics 1..n of the loop (or of the steady end of the sample), 1 = strongest"""
    ls, le = sl['ls'], min(sl['le'], len(d)); x = np.asarray(d, np.float64)
    if le > ls: L = x[ls:le]; L = np.concatenate([L, L[::-1]]) if sl.get('bidir') else L
    else: L = x[int(len(x) * .3):int(len(x) * .3) + int(P * max(1, (len(x) * .5) // P))]
    if len(L) < 8 or not P: return None
    k = max(1, round(len(L) / P)); L = np.tile(L, max(1, int(np.ceil(4096 / len(L)))))[:]; m = int(round(len(L) / P)); F = np.abs(np.fft.rfft(L - L.mean())); h = np.zeros(n)
    for i in range(1, n + 1):
        c = i * m
        if i > P / 2 - .5: break
        a, b = max(0, c - 1), min(len(F), c + 2)
        if a < b: h[i - 1] = F[a:b].max()
    top = h.max(); tot = np.sqrt((F ** 2).sum()) + 1e-9; return h / top if top else None, float(np.sqrt((h ** 2).sum()) / tot)


def kind(d, sl, P):
    """(name, duty or None, error in dB) or (None, None, error). name: sine, triangle, square, pulse, saw"""
    r = harmonics(d, sl, P)
    if r is None: return None, None, 99.0
    h, pure = r; n = np.arange(1, len(h) + 1); top = int(min(len(h), P / 2 - .5))
    if pure < .93 or top < 3: return None, None, 99.0
    D = lambda a: 20 * np.log10(np.maximum(a, 10 ** (-38 / 20)))
    if h[0] > .99 and np.sqrt((h[1:] ** 2).sum()) < .07: return 'sine', None, 0.0
    w = 1 / np.sqrt(n[:top]); best = (None, None, 99.0)
    def test(name, duty, t):
        nonlocal best
        t = t[:top] / t[:top].max(); T = D(t); H = D(h[:top])
        for tilt in (0, -1.5, -3, 1.5):                                         # a little low-pass or treble is allowed (dB per octave)
            q = T + tilt * np.log2(n[:top]); e = np.sqrt((w * np.clip(H - np.maximum(q - q.max(), -38), -16, 16) ** 2).sum() / w.sum()) + .35 * abs(tilt)
            if e < best[2]: best = (name, duty, float(e))
    test('triangle', None, np.where(n % 2, 1 / n ** 2, 1e-4)); test('saw', None, 1 / n)
    for q in np.arange(.06, .505, .02): test('square' if q > .47 else 'pulse', round(float(q), 2), np.abs(np.sin(np.pi * n * q)) / n + 1e-4)
    return best if best[2] < 4.2 else (None, None, best[2])

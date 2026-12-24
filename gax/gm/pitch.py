"""The true pitch of a sound: its fundamental, the octave settled by the waveform itself, and how periodic it is."""
import numpy as np


def nsdf(y, tmax):
    """normalised square difference: 1 = exact repeat after tau samples"""
    n = len(y); N = 1 << int(np.ceil(np.log2(2 * n))); F = np.fft.rfft(y, N); r = np.fft.irfft(F * np.conj(F), N)[:tmax + 2]
    c = np.concatenate([[0], np.cumsum(y.astype(np.float64) ** 2)]); t = np.arange(len(r)); m = c[n - t] - c[0] + c[n] - c[t]
    return 2 * r / np.maximum(m, 1e-9)


def periods(y, fs, lo=24.0, hi=5000.0, k=.93):
    """(period in samples, clarity) of a stretch of sound, or (None, clarity)"""
    y = np.asarray(y, np.float64); y = y - y.mean(); n = len(y)
    if n < 64 or not y.any(): return None, 0.0
    w = max(3, int(fs / 22))
    if n > 4 * w: y = y - np.convolve(np.pad(y, (w // 2, w - 1 - w // 2), 'edge'), np.ones(w) / w, 'valid')   # drift under 20 Hz
    tmax = min(int(fs / lo), n * 2 // 3); d = nsdf(y, tmax); a = max(2, int(fs / hi))
    if tmax <= a + 2: return None, 0.0
    pk = [i for i in range(a, tmax) if d[i] >= d[i - 1] and d[i] > d[i + 1] and d[i] > 0]
    z = np.where(d[:tmax] < 0)[0]
    if len(z) and pk: pk = [i for i in pk if i > z[0]]                     # past the first zero crossing
    if not pk: return None, 0.0
    top = max(d[i] for i in pk); p = next(i for i in pk if d[i] >= k * top)
    def fine(i):
        u, v, s = d[i - 1], d[i], d[i + 1]; q = u - 2 * v + s
        return i + (0.5 * (u - s) / q if q else 0)
    P = fine(p); m = 2                                                    # sharpen on later repeats of the same period
    while m * P < tmax - 2 and m <= 64:
        c = int(round(m * P)); r = max(1, int(P * .06)); a0, a1 = max(1, c - r), min(tmax - 1, c + r + 1)
        if a1 <= a0: break
        j = a0 + int(np.argmax(d[a0:a1]))
        if d[j] < .85 * d[p] or not (d[j] >= d[j - 1] and d[j] >= d[j + 1]): break
        P = fine(j) / m; m *= 2
    return float(P), float(top)


def steady(d, sl, n):
    """the sustained part of a sample as the player reads it: past the attack, round and round the loop"""
    x = np.asarray(d, np.float64); ls, le = sl['ls'], min(sl['le'], len(x)); st = sl.get('start', 0)
    if le > ls + 1:
        L = x[ls:le]; L = np.concatenate([L, L[::-1]]) if sl.get('bidir') else L
        return np.tile(L, n // len(L) + 2)[:max(n, min(3 * len(L), 4 * n))], len(L)
    y = x[st:]; e = np.sqrt(np.convolve(y ** 2, np.ones(64) / 64, 'same')); p = int(np.argmax(e)) if len(e) else 0
    q = np.where(e > e[p] * .03)[0] if len(e) else []
    return y[p:(q[-1] + 1) if len(q) else len(y)][:4 * n], 0


def fundamental(d, sl, fs, n=8192):
    """dict(P period in samples, clear 0-1, how) for a sample slot played at fs samples a second"""
    y, L = steady(d, sl, n); P, c = periods(y, fs); how = 'wave'
    if L:
        k = L / P if P else 0
        if P and round(k) >= 1 and abs(k - round(k)) / k < .012: P = L / round(k); how = 'loop/%d' % round(k)
        elif P is None and L >= fs / 5000: P = float(L); how = 'loop'; c = 1.0
    if not L or L < fs * .03:                                              # does the recording before a tiny loop agree?
        x = np.asarray(d, np.float64)[sl.get('start', 0):]; x = x[:sl['ls'] - sl.get('start', 0)] if L else x
        if L and len(x) > fs * .06:
            a, ca = periods(x[len(x) // 4:][:n], fs)
            if a and ca > .85 and P and abs(np.log2(a / P)) > .4: how += ' body %.2f' % (12 * np.log2(P / a))
    return dict(P=P, clear=round(c, 3), how=how)

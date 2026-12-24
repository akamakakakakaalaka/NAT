"""What a sound looks like to the classifier: 1.6 s of it (key held 1.0 s), at 22050 Hz."""
import numpy as np
SR = 22050; N = int(1.6 * SR); W = 1024; H = 220
_w = np.hanning(W).astype(np.float32); _f = np.fft.rfftfreq(W, 1 / SR)
B0 = np.geomspace(55, 9000, 27)                                                               # 26 bands, about 3.5 an octave
_B = np.stack([np.clip(1 - np.abs(np.log(np.maximum(_f, 1) / c)) / np.log(B0[1] / B0[0]), 0, 1) for c in np.sqrt(B0[1:] * B0[:-1])]).astype(np.float32)
for _i in range(len(_B)):
    if _B[_i].sum() < .5: _B[_i, int(round(np.sqrt(B0[_i] * B0[_i + 1]) * W / SR))] = 1
_B /= _B.sum(1, keepdims=True)
SEG = [(0, .02), (.02, .05), (.05, .1), (.1, .2), (.2, .4), (.4, .7), (.7, 1.0), (1.03, 1.13), (1.13, 1.3), (1.3, 1.58)]
NH = 20


def _db(x, ref): return 10 * np.log10(np.maximum(x, ref * 1e-7) / ref)


def feats(y, f0):
    """y: 1.6 s at 22050 Hz, f0: fundamental in Hz (or 0) -> vector"""
    y = np.asarray(y, np.float32)[:N]; y = np.pad(y, (0, N - len(y))) if len(y) < N else y
    y = y / (np.abs(y).max() + 1e-9); z = np.pad(y, (W // 2, W // 2)); n = N // H
    F = np.lib.stride_tricks.sliding_window_view(z, W)[::H][:n] * _w; P = np.abs(np.fft.rfft(F, axis=1)) ** 2             # n x bins
    M = P @ _B.T; tot = P.sum(1); ref = M.max() + 1e-12; t = np.arange(n) * H / SR
    A = np.stack([M[(t >= a) & (t < b)].mean(0) if ((t >= a) & (t < b)).any() else M[int(a * SR / H)] for a, b in SEG])
    L = _db(A, ref).reshape(-1)                                                                # 260
    Q = np.concatenate([_db(a, a.max() + 1e-12) for a in (A[0], A[1:3].mean(0), A[3:5].mean(0), A[5:7].mean(0))])       # shape of each segment by itself
    e = np.sqrt(np.convolve(y ** 2, np.ones(110) / 110, 'same'))[::110]; pk = e.max() + 1e-9; te = np.arange(len(e)) * 110 / SR; ip = int(np.argmax(e > .7 * pk))
    lv = [20 * np.log10(max(e[(te >= a) & (te < b)].mean(), pk * 1e-3) / pk) for a, b in ((0, .01), (.01, .03), (.03, .06), (.06, .12), (.12, .25), (.25, .5), (.5, .75), (.75, .98), (1.05, 1.1), (1.1, 1.2), (1.2, 1.4), (1.4, 1.6))]
    def sm(k0, k1):
        p = P[k0:k1].mean(0); s = p.sum() + 1e-12; c = (p * _f).sum() / s; b = np.sqrt((p * (_f - c) ** 2).sum() / s); q = np.cumsum(p) / s
        g = p[3:400] + 1e-12; return [np.log2(c + 20), np.log2(b + 20), np.log2(_f[min(512, int(np.searchsorted(q, .85)))] + 20), 10 * np.log10(np.exp(np.log(g).mean()) / g.mean())]
    k = lambda s: int(s * SR / H); T = sm(0, k(.05)) + sm(k(.1), k(.3)) + sm(k(.6), k(.95))
    a = np.log(tot[k(.15):k(.95)] + ref * 1e-6); a = a - np.convolve(np.pad(a, 12, 'edge'), np.ones(25) / 25, 'valid'); m = np.abs(np.fft.rfft(a * np.hanning(len(a)), 256)) / len(a); fm = np.fft.rfftfreq(256, H / SR)
    mo = [np.log10(m[(fm >= a) & (fm < b)].max() + 1e-4) for a, b in ((2.5, 5), (5, 8), (8, 14), (14, 30))]
    G = []                                                                                     # harmonics
    f = f0 if f0 else 261.63
    for a, w in ((0, 2048), (int(.1 * SR), 4096), (int(.6 * SR), 4096)):
        s = y[a:a + w] * np.hanning(w); S = np.abs(np.fft.rfft(s, 8192)); d = SR / 8192; top = S.max() + 1e-9; h = []; q = []
        for i in range(1, NH + 1):
            c = i * f; r = max(1.6 * SR / w, .025 * c if i < 4 else .012 * c)
            if c > 8800: h.append(-70.0); continue
            u = S[max(0, int((c - r) / d)):int((c + r) / d) + 1]; h.append(max(-70.0, 20 * np.log10((u.max() if len(u) else 0) / top + 1e-9)))
        for lo, hi in ((0, 5), (5, 10), (10, 20)):                                             # noise between harmonics
            v = [S[int((i + .5) * f / d)] for i in range(lo, hi) if (i + .5) * f < 8800 and int((i + .5) * f / d) < len(S)]; q.append(max(-70.0, 20 * np.log10(np.mean(v) / top + 1e-9)) if v else -70.0)
        G += h + q
    return np.array(list(L) + list(Q) + lv + T + mo + G + [np.log2(f0 / 440) * 12 + 69 if f0 else 60.0, 1.0 if f0 else 0.0], np.float32)


def names():
    return ['band%d@%d' % (b, s) for s in range(len(SEG)) for b in range(26)] + ['shape%d@%d' % (b, s) for s in range(4) for b in range(26)] + ['lev%d' % i for i in range(12)] + ['sp%d' % i for i in range(12)] + ['mod%d' % i for i in range(4)] + ['h%d@%d' % (h, s) for s in range(3) for h in list(range(1, NH + 1)) + ['n1', 'n2', 'n3']] + ['key', 'pitched']

"""Clean recreation of a steady synthetic waveform from its 8 kHz / 8-bit game copy, by additive resynthesis.

  1. pitch: from the game loop when it holds a whole number of periods (exact), else YIN on the steady part;
  2. analysis: complex amplitude of every harmonic below 95% of the old Nyquist frequency, fitted by least squares
     in frames of 4 periods (hop 1 period), so slow changes of level and timbre are kept and the 8-bit noise is not;
  3. extension: when the measured harmonics follow a classic waveform law (amplitude ~ n^-p, all harmonics or odd ones
     only, within 3 dB), the series is continued up to 20 kHz with the same law and phase pattern (a band-limited saw,
     square, triangle... as a synthesizer would make it); otherwise the spectrum stops where the game copy's does;
  4. synthesis at 44.1 kHz, 16-bit; a looped sound gets a loop of a whole number of periods whose end blends into its
     start (seamless), with the pitch residue put in the sample's tuning correction.
usage (module): recreate(x, rate, f0_hint, loop) -> dict(pcm, rate, loop, corr_cents, extended, law, harmonicity)"""
import math
import numpy as np


def yin_f0(x, rate, lo=40, hi=2000):
    x = np.asarray(x, float); n = len(x)
    seg = x[n // 4: n // 4 + min(4096, n // 2)] if n > 1024 else x
    W = len(seg) // 2
    if W < 32: return None
    tmax = min(int(rate / lo), W - 1); tmin = max(2, int(rate / hi))
    d = np.array([np.sum((seg[:W] - seg[t:t + W]) ** 2) for t in range(tmax + 1)])
    cm = d[1:] * np.arange(1, len(d)) / np.maximum(np.cumsum(d[1:]), 1e-12)
    cm = np.r_[1, cm]
    for t in range(tmin, tmax):
        if cm[t] < 0.15 and cm[t] <= cm[t - 1] and cm[t] <= cm[t + 1]:
            a, b, c = cm[t - 1], cm[t], cm[t + 1]; den = a - 2 * b + c
            return rate / (t + (0.5 * (a - c) / den if den else 0))
    t = tmin + int(np.argmin(cm[tmin:tmax]))
    return rate / t if cm[t] < 0.4 else None


def harmonicity(x, rate, f0):
    """correlation of the steady part with itself one period later (1 = perfectly periodic)"""
    x = np.asarray(x, float); n = len(x); P = rate / f0
    a = n // 5; b = n - int(P) - 2
    if b - a < 2 * P: a, b = 0, n - int(P) - 2
    if b - a < 16: return 0.0
    idx = np.arange(a, b); y0 = x[idx]; y1 = np.interp(idx + P, np.arange(n), x)
    y0 = y0 - y0.mean(); y1 = y1 - y1.mean()
    return float(np.dot(y0, y1) / math.sqrt(np.dot(y0, y0) * np.dot(y1, y1) + 1e-12))


def analyse(x, rate, f0):
    n = len(x); P = rate / f0; H = max(1, int(0.95 * (rate / 2) / f0))
    win = int(round(4 * P)); hop = max(1, int(round(P)))
    centers = np.arange(win // 2, max(win // 2 + 1, n - win // 2), hop)
    w = np.hanning(win + 2)[1:-1]
    C = np.zeros((len(centers), H), complex)
    hh = np.arange(1, H + 1)
    for j, c in enumerate(centers):
        i0 = c - win // 2; seg = np.r_[x[max(0, i0):i0 + win], np.zeros(max(0, i0 + win - n))][:win]
        if i0 < 0: seg = np.r_[np.zeros(-i0), x[:win + i0]]
        t = (np.arange(win) + i0) / rate
        E = np.exp(1j * 2 * np.pi * f0 * np.outer(t, hh))                  # (win, H)
        A = np.c_[E.real, -E.imag] * w[:, None]
        sol, *_ = np.linalg.lstsq(A, seg * w, rcond=None)
        C[j] = sol[:H] + 1j * sol[H:]
    return centers, C


def fit_law(amp):
    """amplitude ~ n^-p over all harmonics or odd ones only; returns (kind, p, rms_err_db) or None"""
    H = len(amp)
    if H < 4: return None
    db = 20 * np.log10(np.maximum(amp, 1e-9)); top = db.max(); out = []
    for kind, hs in (('all', np.arange(1, H + 1)), ('odd', np.arange(1, H + 1, 2))):
        sel = db[hs - 1] > top - 50
        if sel.sum() < 3: continue
        lx = np.log10(hs[sel]); ly = db[hs - 1][sel]
        k, b = np.polyfit(lx, ly, 1); err = float(np.sqrt(np.mean((ly - (k * lx + b)) ** 2)))
        if kind == 'odd':
            ev = np.arange(2, H + 1, 2)
            if len(ev) and (db[ev - 1] > top - 30).any(): continue        # strong even harmonics: not an odd-only wave
        out.append((err, kind, -k / 20, b))
    if not out: return None
    err, kind, p, b = min(out)
    return (kind, p, err, b) if err < 3 and 0.7 <= p <= 2.3 else None


def recreate(x, rate, f0_hint=None, loop=None, out_rate=44100, extend=True):
    x = np.asarray(x, float); x = x - np.median(x)
    n = len(x)
    f0 = None; m = None
    if loop and loop[1] - loop[0] > 8:
        L = loop[1] - loop[0]; est = f0_hint or yin_f0(x, rate)
        if est:
            m = max(1, int(round(L * est / rate))); f0 = m * rate / L
            if abs(1200 * math.log2(f0 / est)) > 60: f0 = None; m = None
    if f0 is None: f0 = f0_hint or yin_f0(x, rate)
    if not f0: return None
    hm = harmonicity(x, rate, f0)
    centers, C = analyse(x, rate, f0)
    H = C.shape[1]
    # steady spectrum (loop region or the middle) for the law fit and the phase pattern
    if loop: sel = (centers >= loop[0]) & (centers <= loop[1])
    else: sel = (centers >= n * 0.25) & (centers <= n * 0.75)
    if not sel.any(): sel = np.ones(len(centers), bool)
    S = C[sel].mean(0); amp = np.abs(S)
    law = fit_law(amp) if extend else None
    Hx = H
    if law:
        Hx = int(0.9 * (out_rate / 2) / f0)
        kind, p, err, b = law
        ph1 = np.angle(S[0])
        hs = np.arange(1, H + 1)
        dev = np.angle(S * np.exp(-1j * hs * ph1))
        pat = {par: np.angle(np.mean(np.exp(1j * dev[(hs % 2) == par][amp[(hs % 2) == par] > amp.max() * 1e-2]))) if ((hs % 2) == par).any() and (amp[(hs % 2) == par] > amp.max() * 1e-2).any() else 0.0 for par in (0, 1)}
        ext = np.zeros((len(centers), Hx - H), complex)
        he = np.arange(H + 1, Hx + 1)
        a_e = 10 ** ((b - 20 * p * np.log10(he)) / 20)
        if kind == 'odd': a_e = a_e * (he % 2 == 1)
        # each frame keeps its own level: scale by the frame's fundamental relative to the steady fundamental
        lvl = np.abs(C[:, 0]) / max(abs(S[0]), 1e-12)
        ph = he * ph1 + np.array([pat[h % 2] for h in he])
        ext = lvl[:, None] * (a_e * np.exp(1j * ph))[None, :]
        C = np.c_[C, ext]
    # synthesis
    dur = n / rate; N = int(round(dur * out_rate))
    f_syn = f0; lo = None
    if loop:
        ls_o = int(round(loop[0] * out_rate / rate)); L_o = int(round((loop[1] - loop[0]) * out_rate / rate))
        if m: f_syn = m * out_rate / L_o
        lo = (ls_o, ls_o + L_o); N = max(N, ls_o + L_o + 8)
    t_frames = centers / rate
    tt = np.arange(N) / out_rate
    if lo:   # loop region: coefficients blend back to the loop-start values over the last 25% of the loop
        t_ls, t_le = lo[0] / out_rate, lo[1] / out_rate
    y = np.zeros(N)
    hs = np.arange(1, C.shape[1] + 1)
    for h in range(C.shape[1]):
        if h >= H and f_syn * (h + 1) > 0.45 * out_rate: break
        re = np.interp(tt, t_frames, C[:, h].real); im = np.interp(tt, t_frames, C[:, h].imag)
        c = re + 1j * im
        if lo:
            c0 = np.interp(t_ls, t_frames, C[:, h].real) + 1j * np.interp(t_ls, t_frames, C[:, h].imag)
            k = np.clip((tt - (t_ls + 0.75 * (t_le - t_ls))) / (0.25 * (t_le - t_ls)), 0, 1)
            c = c * (1 - k) + c0 * k
            c[tt >= t_le] = c0
        y += np.real(c * np.exp(1j * 2 * np.pi * f_syn * (h + 1) * tt))
    # level: same peak relative to full scale as the game copy
    pk_in = np.abs(x).max() / (128 if np.abs(x).max() <= 128 else 32768)
    y = y / max(np.abs(y).max(), 1e-9) * min(0.98, max(pk_in, 0.05)) * 32767
    corr = 1200 * math.log2(f0 / f_syn) if f_syn else 0.0
    return dict(pcm=np.round(y).astype(np.int16), rate=out_rate, loop=lo, corr_cents=corr, extended=bool(law),
                law=law and dict(kind=law[0], slope=round(law[1], 2), fit_db=round(law[2], 2)), harmonicity=round(hm, 4),
                f0=f0, harmonics=int(min(C.shape[1], int(0.45 * out_rate / f_syn))))

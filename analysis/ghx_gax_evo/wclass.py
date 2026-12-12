"""Wave-channel class: a periodic GAX sample (not a pulse, not noise) whose single cycle survives being
stored as the GB/GBA wave channel's 4-bit table: 32 points (one wave bank, GHX-A 1.0+) or 64 points (both
banks, GHX-A 2.1+). Fidelity = correlation between the sample's mean cycle and the same cycle resampled to
the table size, quantized to 16 levels and played back band-limited."""
import sys, os
import numpy as np
sys.path.insert(0, os.path.join(os.environ.get('WORK', '.'), 'gpsg'))
import classify as C

TH = 0.95


def fourier_resample(x, n):
    X = np.fft.rfft(x); m = n // 2 + 1
    Y = np.zeros(m, complex); k = min(m, len(X)); Y[:k] = X[:k]
    if n % 2 == 0 and k == m: Y[-1] = Y[-1].real
    return np.fft.irfft(Y, n) * n / len(x)


def cycle(blob, loop, signed):
    x = np.frombuffer(bytes(blob), np.int8).astype(float) if signed else np.frombuffer(bytes(blob), np.uint8).astype(float) - 128
    if loop and 0 <= loop[0] < loop[1] <= len(x) and loop[1] - loop[0] >= 8:
        seg = x[loop[0]:loop[1]]
        body = np.tile(seg, max(1, 2048 // len(seg) + 1))[:4096] if len(seg) < 1024 else seg[:4096]
    else:
        body = x[:4096]
    body = body - body.mean()
    p, pc = C.period(body)
    if not p or pc < 0.9: return None, pc
    n = len(body) // p
    cyc = body[:n * p].reshape(n, p)
    if n >= 4:                                     # a steady timbre: first and last quarter of the cycles agree
        a, b = cyc[:n // 4].mean(0), cyc[-(n // 4):].mean(0)
        if np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12) < 0.95: return None, pc
    return cyc.mean(0), pc


def table(cyc, n):
    t = fourier_resample(cyc, n)
    lo, hi = t.min(), t.max()
    if hi - lo < 1e-9: return None
    return np.clip(np.round((t - lo) / (hi - lo) * 15), 0, 15).astype(int)


def fidelity(cyc, n):
    t = table(cyc, n)
    if t is None: return 0.0
    back = fourier_resample(t - t.mean(), len(cyc))
    a = cyc - cyc.mean()
    return float(np.dot(a, back) / (np.linalg.norm(a) * np.linalg.norm(back) + 1e-12))


def packed(t):
    """4-bit table, high nibble first (wave RAM order)"""
    return bytes((int(t[2 * i]) << 4) | int(t[2 * i + 1]) for i in range(len(t) // 2))


def classify(blob, loop=None, signed=False):
    k = C.classify(blob, loop, signed)
    if k['kind'] != 'pcm' or not blob or len(blob) < 32: return k
    cyc, pc = cycle(blob, loop, signed)
    if cyc is None or len(cyc) < 8: return k
    f32, f64 = fidelity(cyc, 32), fidelity(cyc, 64)
    k.update(w32=round(f32, 3), w64=round(f64, 3), wperiod=len(cyc))
    if f32 >= TH: k['kind'] = 'wave32'
    elif f64 >= TH: k['kind'] = 'wave64'
    return k

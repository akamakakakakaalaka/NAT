"""GAX 1.99/2.x samples are signed 8-bit, GAX 3 samples unsigned.
Classify a GAX sample: 'pulse' (a square/pulse wave a GB square channel can play: duty 12.5/25/50/75 %),
'noise' (unpitched, flat spectrum: hats, snares, cymbals, white-noise fx), or 'pcm' (everything else)."""
import numpy as np

DUTIES = (0.125, 0.25, 0.5, 0.75)


def period(x):
    n = len(x)
    if n < 32: return None, 0
    c = np.fft.irfft(np.abs(np.fft.rfft(x, 2 * n)) ** 2)[:n]
    if c[0] <= 0: return None, 0
    c = c / c[0]
    lo = 4
    k = lo + int(np.argmax(c[lo:min(n // 2, 4096)])) if n // 2 > lo else None
    return k, (c[k] if k else 0)


def pulse_score(cyc):
    """best correlation of one cycle against GB pulse waves (any duty, any phase)"""
    L = len(cyc); cyc = cyc - cyc.mean()
    if not cyc.any(): return 0, None
    best = (0, None)
    for d in DUTIES:
        w = np.where(np.arange(L) < d * L, 1.0, -1.0); w -= w.mean()
        F = np.fft.irfft(np.fft.rfft(cyc) * np.conj(np.fft.rfft(w)), L)
        r = F.max() / (np.linalg.norm(cyc) * np.linalg.norm(w) + 1e-12)
        if r > best[0]: best = (float(r), d)
    return best


def classify(blob, loop=None, signed=False):
    if not blob or len(blob) < 32: return dict(kind='pcm', why='short')
    x = np.frombuffer(bytes(blob), np.int8).astype(float) if signed else np.frombuffer(bytes(blob), np.uint8).astype(float) - 128
    if loop and 0 <= loop[0] < loop[1] <= len(x) and loop[1] - loop[0] >= 8:
        seg = x[loop[0]:loop[1]]
        body = np.tile(seg, max(1, 2048 // len(seg) + 1))[:4096] if len(seg) < 1024 else seg[:4096]
    else:
        body = x[:4096]
    body = body - body.mean()
    if not body.any(): return dict(kind='pcm', why='silent')
    p, pc = period(body)
    out = dict(len=len(x), looped=bool(loop), period=p, periodicity=round(float(pc), 3))
    if p and pc > 0.85:
        ncyc = len(body) // p
        cyc = body[:ncyc * p].reshape(ncyc, p).mean(0) if ncyc >= 1 else body[:p]
        sc, d = pulse_score(cyc)
        out.update(pulse=round(sc, 3), duty=d)
        if sc >= 0.93: out['kind'] = 'pulse'; return out
    S = np.abs(np.fft.rfft(x[:2048] * np.hanning(min(2048, len(x))))) ** 2 + 1e-9
    S = S[2:]
    flat = float(np.exp(np.mean(np.log(S))) / np.mean(S))
    out['flatness'] = round(flat, 3)
    if pc < 0.4 and flat > 0.25 and not loop: out['kind'] = 'noise'; return out
    if pc < 0.3 and flat > 0.35: out['kind'] = 'noise'; return out
    out['kind'] = 'pcm'; return out

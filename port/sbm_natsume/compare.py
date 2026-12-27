#!/usr/bin/env python3
"""compare.py <new wav dir> <original wav dir>: how much of each original is still there: cosine of the pitch-class profile every
1600 samples (all / below 220 Hz / above), next to the same number against the original shifted by a third of its length.
Files pair by their first two digits; render both at the same rate (tools/gsf2wav), or tuning and time drift apart.
INTRO: frames that an arrangement puts in front of the original's first bar."""
import glob, os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np, soundfile as sf
from concurrent.futures import ProcessPoolExecutor
INTRO = {'01': 216, '03': 192, '07': 192}


def chroma(x, sr, lo, hi, n=8192, h=1600):
    fr = np.fft.rfftfreq(n, 1 / sr); m = (fr > lo) & (fr < hi); pc = np.round(12 * np.log2(fr[m] / 440) + 69).astype(int) % 12; w = np.hanning(n)
    return np.array([np.bincount(pc, np.abs(np.fft.rfft(x[i:i + n] * w))[m], 12) for i in range(0, len(x) - n, h)])


def cos(a, b):
    a, b = (v - v.mean(1, keepdims=True) for v in (a, b)); d = np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1); k = d > 0; return float(((a * b).sum(1)[k] / d[k]).mean())


def one(j):
    p, o = j; x, r = sf.read(p, always_2d=True); y, q = sf.read(o, always_2d=True); assert r == q, 'render both at the same rate'
    k = os.path.basename(p)[:2]; x = x.mean(1)[int(INTRO.get(k, 0) / 59.7275 * r):]; y = y.mean(1); n = min(len(x), len(y)); v = []
    for lo, hi in ((55, 2000), (55, 220), (220, 2000)): a, b = chroma(x[:n], r, lo, hi), chroma(y[:n], r, lo, hi); v += [cos(a, b), cos(a, np.roll(b, len(b) // 3, 0))]
    return os.path.basename(p), v


if __name__ == '__main__':
    J = [(p, o[0]) for p in sorted(glob.glob(glob.escape(sys.argv[1]) + '/*.wav')) for o in [glob.glob(glob.escape(sys.argv[2]) + '/' + os.path.basename(p)[:2] + '*.wav')] if o]
    with ProcessPoolExecutor(4) as e: R = list(e.map(one, J))
    for n, v in R + [('mean', np.mean([v for _, v in R], 0))]: print('%-40s all %.2f (%.2f)  low %.2f (%.2f)  high %.2f (%.2f)' % (n[:40], *v))

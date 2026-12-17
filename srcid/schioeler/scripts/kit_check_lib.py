import numpy as np
from scipy.signal import fftconvolve
def ncc_abs(t, y, maxoff):
    n = len(t); need = n + maxoff
    if len(y) < need: y = np.r_[y, np.zeros(need - len(y))]
    y = y[:need]; c = fftconvolve(y, t[::-1], 'valid')[:maxoff + 1]
    cs = np.cumsum(np.r_[0, y * y]); en = np.sqrt(cs[n:n + maxoff + 1] - cs[:maxoff + 1])
    r = np.abs(c) / (np.sqrt((t * t).sum()) * np.maximum(en, 1e-9)); r[en < 1e-6] = 0
    return float(r.max())

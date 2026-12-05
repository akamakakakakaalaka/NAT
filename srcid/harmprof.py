"""Harmonic profile (dB re fundamental) of each copy of a pitched SBM sample, measured over the stretch that
corresponds to SBM's sample.  usage: python3 harmprof.py <target> <spec> ..."""
import sys, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, xcheck2
t = int(sys.argv[1]); T = xcheck2.TT[t]; INFO = xcheck2.INFO; f0 = INFO[t]['f0']; ST = xcheck2.pool_stretch(t)
for sp in sys.argv[2:]:
    src, pth, smp = sp.split('|'); s0 = 1.0 if src == 'sbm' else ST.get((pth, smp))
    x = np.asarray(xcheck2.load(sp, T, s0), float)
    o, _ = deep.compare(T, x, s0, f0)
    s, off = o['stretch'], o['offset']
    a0 = max(0, int(off / s)); w = x[a0:a0 + int(T.n / s)]
    w = w - w.mean()
    fc = match.f0_cps(w) or (f0 / T.rate / s)      # cycles per native sample
    N = len(w); win = np.hanning(N); X = np.abs(np.fft.rfft(w * win, 8 * N)); fr = np.fft.rfftfreq(8 * N)
    hs = []
    for h in range(1, 13):
        f = h * fc
        if f >= 0.5: break
        k = np.argmin(abs(fr - f)); band = X[max(0, k - 4 * 8):k + 4 * 8 + 1]
        hs.append(20 * np.log10(band.max() + 1e-12))
    hs = [round(v - hs[0], 1) for v in hs]
    print(f"{pth[-44:]:44s} f0={fc:.4f}cps period={1/fc:.1f} nyq_harm={0.5/fc:.1f} | " + ' '.join(f'{v:6.1f}' for v in hs[:10]))

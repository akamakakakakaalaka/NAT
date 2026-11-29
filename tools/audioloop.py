"""loop / end points of a long render from its own audio (deterministic emulation repeats exactly).
loop length: shortest lag at which the log-spectrogram repeats over the second half of the render;
intro: earliest frame from which the repeat holds; non-looping songs end where the audio stops."""
import sys, wave, numpy as np
SR = 22050; HOP = 512
def feats(path):
    a = np.frombuffer(wave.open(path).readframes(10 ** 9), np.int16).astype(np.float32).reshape(-1, 2).mean(1)
    n = (len(a) - 2048) // HOP
    idx = np.arange(2048)[None, :] + HOP * np.arange(n)[:, None]
    X = np.abs(np.fft.rfft(a[idx] * np.hanning(2048), axis=1))
    edges = np.unique(np.geomspace(2, 1024, 48).astype(int))
    B = np.stack([X[:, edges[k]:edges[k + 1]].sum(1) for k in range(len(edges) - 1)], 1)
    rms = np.sqrt((a[idx] ** 2).mean(1))
    return np.log(B + 1.0), rms
def analyse(path, max_loop=200):
    F, rms = feats(path); n = len(F); fps = SR / HOP
    db = 20 * np.log10(rms / 32768 + 1e-9)
    loud = np.where(db > -60)[0]
    if len(loud) == 0: return dict(kind='silent')
    last = loud[-1]
    if last < n - 10 * fps:                      # stops: a jingle / one-shot
        return dict(kind='end', start=loud[0] / fps, end=(last + 1) / fps)
    half = n // 2; best = None
    scale = np.abs(F[half:]).mean() + 1e-9
    for L in range(int(3 * fps), min(int(max_loop * fps), n - half - 1)):
        d = np.abs(F[half:n - L] - F[half + L:n]).mean() / scale
        if d < 0.02: best = (L, d); break
    if best is None: return dict(kind='noloop?', start=loud[0] / fps)
    L = best[0]
    err = np.abs(F[:n - L] - F[L:]).mean(1) / scale
    ok = err < 0.05
    # earliest t such that it matches from t onward (allow brief blips)
    # earliest t from which at least 95% of frames repeat one loop later (single-frame jitter allowed)
    suf = np.cumsum(ok[::-1])[::-1] / np.arange(len(ok), 0, -1)
    W = int(3 * fps); loc = np.convolve(ok.astype(float), np.ones(W) / W, mode='full')[W - 1:]   # mean of ok[t:t+W]
    good = np.where((suf >= 0.95) & (loc[:len(suf)] >= 0.8))[0]
    t = int(good[0]) if len(good) else n - L - 1
    return dict(kind='loop', start=loud[0] / fps, intro=t / fps, loop=L / fps, err=float(best[1]))
if __name__ == '__main__':
    for p in sys.argv[1:]:
        r = analyse(p); print(p.split('/')[-1], {k: (round(v, 2) if isinstance(v, float) else v) for k, v in r.items()})

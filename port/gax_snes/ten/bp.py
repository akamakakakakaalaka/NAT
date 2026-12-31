"""Notes heard in a recording: Spotify's basic-pitch network (Apache 2.0, ONNX file from its own package) with a small note tracker.
notes(y, sr) -> [(start s, end s, midi, strength)]"""
import os, numpy as np
from scipy.signal import resample_poly
from fractions import Fraction
SR = 22050; HOP = 256; WIN = 43844; OV = 30 * HOP; FPS = SR / HOP; S = None
PATH = os.environ.get('BASIC_PITCH', 'models/bp/basic_pitch/saved_models/icassp_2022/nmp.onnx')


def session():
    global S
    if S is None:
        import onnxruntime as o
        q = o.SessionOptions(); q.intra_op_num_threads = int(os.environ.get('BP_THREADS', '1')); q.inter_op_num_threads = 1; S = o.InferenceSession(PATH, q, providers=['CPUExecutionProvider'])
    return S


def raw(y, sr):
    """-> frame activity, onset activity, contour (time x bins)"""
    if sr != SR: r = Fraction(SR / sr).limit_denominator(1000); y = resample_poly(y, r.numerator, r.denominator)
    y = np.asarray(y, np.float32); n0 = len(y); y = np.concatenate([np.zeros(OV // 2, np.float32), y]); hop = WIN - OV; W = [np.pad(y[i:i + WIN], (0, max(0, WIN - len(y[i:i + WIN])))) for i in range(0, max(1, len(y)), hop)]; s = session(); A = [[], [], []]
    for i in range(0, len(W), 8):
        r = s.run(['StatefulPartitionedCall:1', 'StatefulPartitionedCall:2', 'StatefulPartitionedCall:0'], {'serving_default_input_2:0': np.array(W[i:i + 8], np.float32)[..., None]})
        for a, b in zip(A, r): a.append(b)
    m = int(np.ceil(n0 / HOP)); p = np.arange(m) * HOP; w = np.minimum(p // hop, len(W) - 1); q = np.round((p - w * hop + OV // 2) / HOP).astype(int)      # every frame from the window it lies in, at its true time: a window's hop is no whole number of frames
    A = [np.concatenate(a) for a in A]; return [a[w, np.minimum(q, a.shape[1] - 1)].reshape(m, a.shape[-1]) for a in A]


def track(F, O, on=.5, fr=.3, least=6):
    """notes from onset peaks, held while the frame activity lasts; then what is left over sounding without an onset"""
    F = F.copy(); n, m = F.shape; o = []; d = np.zeros_like(F)                                         # onsets the frame activity itself shows
    for k in (1, 2): x = np.zeros_like(F); x[k:] = F[k:] - F[:-k]; d = np.maximum(0, x) if k == 1 else np.minimum(d, np.maximum(0, x))
    d *= O.max() / (d.max() + 1e-9); O2 = np.maximum(O, d); pk = (O2 >= np.pad(O2, ((1, 0), (0, 0)))[:-1]) & (O2 > np.pad(O2, ((0, 1), (0, 0)))[1:]) & (O2 >= on); G = F.copy()
    for t, k in sorted(zip(*np.nonzero(pk)), key=lambda a: -a[0]):
        e = t + 1; q = 0
        while e < n and q < 11: q = q + 1 if G[e, k] < fr else 0; e += 1
        e -= q
        if e - t < least: continue
        a = float(F[t:e, k].mean()); G[t:e, max(0, k - 1):k + 2] = 0; o.append((t, e, k + 21, a, float(O2[t, k])))
    while True:
        t, k = np.unravel_index(G.argmax(), G.shape)
        if G[t, k] < max(fr, .4): break
        a = t; q = 0; b = t
        while b < n - 1 and q < 11: b += 1; q = q + 1 if G[b, k] < fr else 0
        b -= q; q = 0
        while a > 0 and q < 11: a -= 1; q = q + 1 if G[a, k] < fr else 0
        a += q; G[a:b + 1, max(0, k - 1):k + 2] = 0; G[t, k] = 0
        if b - a >= least * 2: o.append((a, b, k + 21, float(F[a:b, k].mean()), 0.))
    return sorted(o)


def notes(y, sr, on=.5, fr=.3, least=6):
    F, O, C = raw(y, sr); return [(t / FPS, e / FPS, int(k), a, q) for t, e, k, a, q in track(F, O, on, fr, least)]

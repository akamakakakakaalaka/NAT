"""compare a GAX arrangement render with the GBS original: aligned chroma similarity per section,
and the pitch-class agreement of the dominant chroma bin."""
import sys, numpy as np, librosa
def load(p, sr=22050): y, _ = librosa.load(p, sr=sr, mono=True); return y
def chroma(y, sr=22050, hop=512, tuning=0.0):
    C = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop, tuning=tuning, n_octaves=6, fmin=librosa.note_to_hz('C2'))
    return C / (np.linalg.norm(C, axis=0, keepdims=True) + 1e-9)
def compare(a, b, seconds=None, sr=22050, hop=512, tune_a=0.25, tune_b=0.0):
    """tune_*: tuning in semitones (the BfBB instrument bank sits a quarter tone sharp)"""
    ya, yb = load(a), load(b)
    if seconds: ya, yb = ya[:int(seconds * sr)], yb[:int(seconds * sr)]
    A, B = chroma(ya, tuning=tune_a), chroma(yb, tuning=tune_b); n = min(A.shape[1], B.shape[1])
    best = None
    for lag in range(-10, 11):
        if lag >= 0: x, y = A[:, lag:n], B[:, :n - lag]
        else: x, y = A[:, :n + lag], B[:, -lag:n]
        s = float((x * y).sum(0).mean())
        if best is None or s > best[0]: best = (s, lag)
    s, lag = best
    x, y = (A[:, lag:n], B[:, :n - lag]) if lag >= 0 else (A[:, :n + lag], B[:, -lag:n])
    sim = (x * y).sum(0); top = (x.argmax(0) == y.argmax(0)).mean()
    # chroma similarity of a random-shift baseline (how much is just key agreement)
    base = np.mean([(np.roll(x, k, 1) * y).sum(0).mean() for k in (37, 91, 173)])
    return dict(sim=round(s, 3), lag_ms=round(lag * hop / sr * 1000), top_bin_agree=round(float(top), 3), shuffled_baseline=round(float(base), 3),
                per10s=[round(float(sim[i:i + int(10 * sr / hop)].mean()), 2) for i in range(0, len(sim), int(10 * sr / hop))])
if __name__ == '__main__':
    print(compare(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else None))

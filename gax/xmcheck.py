#!/usr/bin/env python3
"""Compare a converted XM with the real engine: the XM played by libopenmpt (ffmpeg) against gsf2wav's render of the GSF.

usage: xmcheck.py <song.xm> <song.minigsf> [seconds]

mel    mean correlation over time of 40 log-mel bands (what sounds when, and how bright)
chroma mean cosine of the 12 pitch classes, frame by frame (are the notes right)
level  spread (dB, standard deviation) of the loudness difference over time
"""
import sys, os, subprocess, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); G2W = os.path.join(HERE, '..', 'tools', 'gsf2wav')
SR = 16000; HOP = 320; N = 2048
F = np.fft.rfftfreq(N, 1 / SR)

STRETCH = 59.7275 / 59.6                                           # XM tempo 149 against the GBA's frames


def _mel():
    m = np.linspace(2595 * np.log10(1 + 60 / 700), 2595 * np.log10(1 + 7000 / 700), 42); h = 700 * (10 ** (m / 2595) - 1)
    return np.array([np.interp(F, h[k:k + 3], [0, 1, 0]) / max(1e-9, np.interp(F, h[k:k + 3], [0, 1, 0]).sum()) for k in range(40)])


MEL = _mel()
CHR = np.zeros((12, len(F)))
for _k, _f in enumerate(F):
    if 80 < _f < 2500: CHR[int(round(12 * np.log2(_f / 440))) % 12, _k] = 1


def pcm(path, seconds):
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-t', str(seconds), '-ac', '1', '-af', 'highpass=f=45,highpass=f=45', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    return np.frombuffer(p.stdout, np.float32)


def engine(mini, seconds):
    with tempfile.TemporaryDirectory() as t:
        w = os.path.join(t, 'a.wav'); subprocess.run([G2W, mini, w, '32768', str(seconds), '0'], capture_output=True); return pcm(w, seconds)


def feats(x, stretch=1.0):
    n = int((len(x) - N) / (HOP * stretch)); w = np.hanning(N)
    if n < 5: x = np.pad(x, (0, N * 4)); n = int((len(x) - N) / (HOP * stretch))
    i = (np.arange(n) * HOP * stretch).astype(int)
    S = np.abs(np.fft.rfft(x[i[:, None] + np.arange(N)] * w, axis=1)) ** 2
    return np.log10(S @ MEL.T + 1e-7), S @ CHR.T, 10 * np.log10(S.sum(1) + 1e-6)


def compare(xm, mini, seconds=30):
    a, b = pcm(xm, seconds), engine(mini, seconds)
    if len(a) < SR // 4 or len(b) < SR // 4 or not np.abs(b).max() > 1e-4: return None
    short = len(a) < (seconds - 1) * SR
    b = b / np.sqrt((b ** 2).mean() + 1e-12) * .1; a = a / np.sqrt((a ** 2).mean() + 1e-12) * .1
    B = feats(b); A = feats(a, STRETCH); best = None
    for o in range(-10, 160):                                      # the engine starts a few frames after the GSF does
        p, q = max(0, -o), max(0, o); n = min(len(A[0]) - p, len(B[0]) - q)
        if n < 10: continue
        v = float(np.abs(A[0][p:p + n:3] - B[0][q:q + n:3]).mean())
        if best is None or v < best[0]: best = (v, o)
    if not best: return None
    top = None; at = best[1] * HOP
    for o in range(at - HOP, at + HOP + 1, HOP // 8):              # then to 2.5 ms
        r = score(feats(a[max(0, -o):], STRETCH), feats(b[max(0, o):]), 12 if short else 0)
        if r and (top is None or r['mel'] > top['mel']): top = dict(r, offset=o / SR)
    return top and dict(top, xm_s=len(a) / SR, gsf_s=len(b) / SR)


def score(A, B, less):
    n = min(len(A[0]), len(B[0])) - less                           # a song that stops: leave out the cut-off end
    if n < 5: return None
    A, B = [x[:n] for x in A], [x[:n] for x in B]; loud = B[2] > B[2].max() - 40
    x, y = A[0][loud], B[0][loud]; xc, yc = x - x.mean(1, keepdims=True), y - y.mean(1, keepdims=True)
    mel = (xc * yc).sum(1) / np.sqrt((xc ** 2).sum(1) * (yc ** 2).sum(1) + 1e-12)
    c, d = A[1][loud] ** .5, B[1][loud] ** .5
    chroma = (c * d).sum(1) / np.sqrt((c ** 2).sum(1) * (d ** 2).sum(1) + 1e-12); dl = (A[2] - B[2])[loud]
    return dict(mel=float(mel.mean()), chroma=float(chroma.mean()), level=float(np.std(np.clip(dl - np.median(dl), -20, 20))), per=[round(float(v), 2) for v in mel[::25]])


if __name__ == '__main__':
    r = compare(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 30)
    print({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()} if r else 'nothing to compare')

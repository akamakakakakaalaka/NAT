#!/usr/bin/env python3
"""Compare rendered port songs with renders of the original MP2000 songs.
usage: evaluate.py <render_dir> <song,...>   (expects orig_N.wav and port_N.wav in render_dir)
Prints per song: chroma similarity (mean cosine of 12-bin chroma frames, 0..1), log-mel spectral
similarity, and the loudness difference in dB (port minus original)."""
import sys, os
import numpy as np, soundfile as sf, librosa

def feats(path, secs=60):
    x, sr = sf.read(path, dtype='float32')
    if x.ndim > 1: x = x.mean(1)
    x = x[:int(secs * sr)]
    S = np.abs(librosa.stft(x, n_fft=4096, hop_length=2048)) ** 2
    ch = librosa.feature.chroma_stft(S=S, sr=sr, tuning=0.0)
    mel = librosa.power_to_db(librosa.feature.melspectrogram(S=S, sr=sr, n_mels=64), ref=1.0)
    rms = 10 * np.log10(np.mean(x ** 2) + 1e-12)
    return ch, mel, rms

def cos(a, b):
    n = min(a.shape[1], b.shape[1]); a, b = a[:, :n], b[:, :n]
    num = (a * b).sum(0); den = np.linalg.norm(a, axis=0) * np.linalg.norm(b, axis=0) + 1e-9
    m = den > 1e-6
    return float(np.mean(num[m] / den[m])) if m.any() else 0.0

def main():
    d, songs = sys.argv[1], sys.argv[2].split(',')
    rows = []
    for n in songs:
        o, p = os.path.join(d, f'orig_{n}.wav'), os.path.join(d, f'port_{n}.wav')
        if not (os.path.exists(o) and os.path.exists(p)): continue
        co, mo, ro = feats(o); cp, mp, rp = feats(p)
        mo = mo - mo.mean(); mp = mp - mp.mean()
        rows.append((n, cos(co, cp), cos(np.maximum(mo + 40, 0), np.maximum(mp + 40, 0)), rp - ro))
        print(f'{n:>4}  chroma {rows[-1][1]:.3f}  mel {rows[-1][2]:.3f}  level {rows[-1][3]:+.1f} dB', flush=True)
    if rows:
        print('mean  chroma %.3f  mel %.3f' % (np.mean([r[1] for r in rows]), np.mean([r[2] for r in rows])))

if __name__ == '__main__':
    main()

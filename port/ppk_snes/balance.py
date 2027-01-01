#!/usr/bin/env python3
"""balance.py <dir with built.pkl> [n]: the sound of the finished tracks beside the original songs of the SNES games (n of each, spread evenly): share of each octave band, stereo width, dynamics, in dB (10, 50, 90 % marks).
Original songs: $KON/sets/<set>/**/*.spc"""
import glob, os, pickle, subprocess, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import kon, world
from audio import EMU
E = [0, 88, 177, 354, 707, 1414, 2828, 5657, 16000]


def one(f):
    y = np.frombuffer(subprocess.run([EMU, 'render', f, '-', '45'], capture_output=True).stdout, '<i2').reshape(-1, 2).astype(float)[32000 * 2:]; m = y.mean(1)
    if len(m) < 32000 * 8 or np.abs(m).max() < 200: return None
    n = 8192; w = np.hanning(n); P = np.mean([np.abs(np.fft.rfft(m[i:i + n] * w)) ** 2 for i in range(0, len(m) - n, n)], 0); fr = np.fft.rfftfreq(n, 1 / 32000); b = np.array([P[(fr >= a) & (fr < c)].sum() for a, c in zip(E, E[1:])]); r = np.sqrt((m[:len(m) // 1600 * 1600].reshape(-1, 1600) ** 2).mean(1) + 1); r = r[r > r.max() * .05]
    return [*(10 * np.log10(b / b.sum() + 1e-9)), 10 * np.log10(((y[:, 0] - y[:, 1]) ** 2).mean() / 4 / (m ** 2).mean() + 1e-6), 20 * np.log10(np.percentile(r, 95) / np.percentile(r, 20)), 20 * np.log10(np.sqrt((m ** 2).mean()) / 32768)]


if __name__ == '__main__':
    from multiprocessing import Pool
    N = int(sys.argv[2]) if len(sys.argv) > 2 else 120; R = pickle.load(open(sys.argv[1] + '/built.pkl', 'rb')); A = [r['file'] for x, r in sorted(R.items()) if 'file' in r and r['one'] > 12]; B = []
    for i in world.MAIN + world.OTHER: F = sorted(glob.glob('%s/sets/%d/**/*.spc' % (kon.W, i), recursive=True)); B += F[::max(1, len(F) * 20 // N)][:N // 20 + 1]
    A = A[::max(1, len(A) // N)][:N]
    with Pool(4) as p: a, b = ([x for x in p.map(one, F) if x] for F in (A, B))
    a, b = np.array(a), np.array(b); print(len(a), 'tracks', len(b), 'SNES songs')
    for i, k in enumerate(['%d-%d Hz' % q for q in zip(E, E[1:])] + ['side / mid', 'dynamics', 'rms']): print('%-16s new %s   SNES %s' % (k, np.percentile(a[:, i], (10, 50, 90)).round(1), np.percentile(b[:, i], (10, 50, 90)).round(1)))

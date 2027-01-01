#!/usr/bin/env python3
"""listen.py <config.json> <sets dir (build.py)> <wav dir> [folder with recordings of real Natsume songs]: renders the three sets and looks at the sound.

  peak, clip   of the emulated GBA's output (dBFS), clipped samples      rms   loudness of the whole track
  quiet        longest silence inside the track, in seconds
  bands        share of every octave band (dB below the whole), side against middle, rise and fall: our tracks and the real songs, 10 % / middle / 90 %"""
import glob, json, os, subprocess, sys, wave
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); os.environ['OPENBLAS_NUM_THREADS'] = '1'
import numpy as np
SR = 48000; ED = [30, 88, 177, 354, 707, 1414, 2828, 5657, 12000]


def look(job):
    src, dst = job
    if src and (not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src)): subprocess.run([os.path.join(H, '../../tools/gsf2wav'), src, dst, str(SR)], check=True, capture_output=True)
    w = wave.open(dst); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, w.getnchannels()).astype(np.float32) / 32768; m = x.mean(1); n = int(sr * .05); f = np.sqrt((m[:len(m) // n * n].reshape(-1, n) ** 2).mean(1)); on = np.flatnonzero(f > 1e-3); best = r = 0
    if not len(on): return None
    for v in f[on[0]:on[-1] + 1] > 1e-3: r = 0 if v else r + 1; best = max(best, r)
    y = m[on[0] * n:(on[-1] + 1) * n]; N = 4096; k = range(0, max(1, len(y) - N), max(N, (len(y) - N) // 1500 + 1)); P = np.mean([np.abs(np.fft.rfft(y[i:i + N] * np.hanning(len(y[i:i + N])), N)) ** 2 for i in k], 0); fr = np.fft.rfftfreq(N, 1 / sr); b = np.array([P[(fr >= a) & (fr < c)].sum() for a, c in zip(ED, ED[1:])])
    s = (x[:, 0] - x[:, -1]) / 2; g = f[on[0]:on[-1] + 1]; h = 20 * np.log10(np.maximum(1e-4, np.sqrt(np.convolve(g ** 2, np.ones(8) / 8, 'valid') if len(g) > 8 else g ** 2)))
    return dict(peak=20 * np.log10(np.abs(x).max() + 1e-9), clip=int((np.abs(x) >= 32767 / 32768).sum()), rms=20 * np.log10(np.sqrt((y ** 2).mean()) + 1e-9), quiet=best * .05, sec=len(m) / sr, v=np.r_[10 * np.log10(b / b.sum() + 1e-9), 10 * np.log10((s ** 2).sum() / (m ** 2).sum() + 1e-9), np.percentile(h, 90) - np.percentile(h, 10)])


def main():
    import songs
    T = songs.table(); out, wav = sys.argv[2:4]; J = []
    for k, t in T.items():
        f = glob.glob(glob.escape(os.path.join(out, k[:2])) + '/%02d *.minigsf' % t['no'])
        if f: os.makedirs(os.path.join(wav, k[:2]), exist_ok=True); J.append((k, (f[0], os.path.join(wav, k[:2], '%02d.wav' % t['no']))))
    M = sorted(glob.glob(glob.escape(sys.argv[4]) + '/**/*.wav', recursive=True)) if len(sys.argv) > 4 else []
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(look, [j for _, j in J] + [(None, m) for m in M]))
    A, B = R[:len(J)], [r for r in R[len(J):] if r]
    for (k, _), r in zip(J, A): print('%-10s %-36s %4.0f s peak %5.1f clip %d rms %5.1f quiet %.2f' % (k, T[k]['title'][:36], r['sec'], r['peak'], r['clip'], r['rms'], r['quiet']))
    q = lambda Z, f: '%6.1f %6.1f %6.1f' % tuple(np.percentile([f(z) for z in Z], (10, 50, 90))) if Z else ''
    for i, n in enumerate(['%d-%d Hz' % p for p in zip(ED, ED[1:])] + ['side / middle', 'rise and fall']): print('%-16s ours %s    real songs %s' % (n, q(A, lambda z: z['v'][i]), q(B, lambda z: z['v'][i])))
    print('%-16s ours %s    real songs %s' % ('rms', q(A, lambda z: z['rms']), q(B, lambda z: z['rms']))); print('tracks', len(A), 'real songs', len(B), 'clipped', sum(r['clip'] > 0 for r in A), 'silence over .6 s', [k for (k, _), r in zip(J, A) if r['quiet'] > .6])


if __name__ == '__main__': main()

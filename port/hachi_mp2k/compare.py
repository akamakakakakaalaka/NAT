#!/usr/bin/env python3
"""Render an MP2000 set and its Hachiemon port track by track and measure how closely they agree.

usage: compare.py <MP2000 set> <port dir from build.py> <out dir> [rate] [-j N]
Writes <out>/orig/*.flac, <out>/port/*.flac and <out>/compare.json.  Per track: level of each, the lag
of the port, and correlations (waveform, spectral) of the full mix, the PCM part and the PSG part,
measured over at most the first 90 s after aligning on the PCM part.
"""
import os, sys, json, glob, subprocess, tempfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np, soundfile as sf
from scipy.signal import correlate, stft

G = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'gsf2wav')


def render(src, wav, rate, secs=None, only=None):
    cmd = [G, src, wav, str(rate)] + ([str(secs), '0'] if secs else []) + (['--only', only] if only else [])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sf.read(wav)[0]


def lag_of(a, b, sr, maxlag=None):
    """lag of b against a, searched within half a second, over the first 10 s after the music starts"""
    m, n = a.mean(1), b.mean(1)
    maxlag = maxlag or sr // 2
    loud = np.nonzero(abs(m) > 1e-3)[0]
    s = int(loud[0]) if len(loud) else 0
    x = m[s:s + 10 * sr]
    if x.std() == 0: return 0
    lo = max(0, s - maxlag); y = n[lo:s + len(x) + maxlag]
    if len(y) < len(x): return 0
    c = correlate(y, x, 'valid', method='fft')
    return int(c.argmax()) + lo - s


def measure(a, b, sr, lag):
    b = np.roll(b, -lag, axis=0)
    n = min(len(a), len(b), 90 * sr); k = sr if n > 3 * sr else 0; a, b = a[k:n], b[k:n]
    db = lambda x: float(20 * np.log10(x.std() + 1e-9))
    wc = float(np.corrcoef(a.ravel(), b.ravel())[0, 1]) if a.std() and b.std() else None
    _, _, A = stft(a.mean(1), sr, nperseg=4096); _, _, B = stft(b.mean(1), sr, nperseg=4096)
    sc = float(np.corrcoef(np.log1p(abs(A) * 100).ravel(), np.log1p(abs(B) * 100).ravel())[0, 1]) if a.std() and b.std() else None
    return {'orig_db': db(a), 'port_db': db(b), 'wave_corr': wc, 'spec_corr': sc}


def job(args):
    orig, port, out, rate = args
    name = os.path.splitext(os.path.basename(orig))[0]
    r = {'track': name}
    with tempfile.TemporaryDirectory() as td:
        a = render(orig, os.path.join(td, 'o.wav'), rate); b = render(port, os.path.join(td, 'p.wav'), rate)
        sf.write(os.path.join(out, 'orig', name + '.flac'), a, rate)
        sf.write(os.path.join(out, 'port', name + '.flac'), b, rate)
        secs = min(len(a) // rate, 92)
        ap = render(orig, os.path.join(td, 'op.wav'), rate, secs, 'pcm'); bp = render(port, os.path.join(td, 'pp.wav'), rate, secs, 'pcm')
        lag = lag_of(ap, bp, rate) if ap.std() else lag_of(a, b, rate)
        r['lag_samples'] = lag; r['seconds'] = len(a) / rate
        r['mix'] = measure(a, b, rate, lag)
        r['pcm'] = measure(ap, bp, rate, lag)
        r['psg'] = measure(render(orig, os.path.join(td, 'os.wav'), rate, secs, 'psg'),
                           render(port, os.path.join(td, 'ps.wav'), rate, secs, 'psg'), rate, lag)
    return r


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('-')]
    j = int(sys.argv[sys.argv.index('-j') + 1]) if '-j' in sys.argv else 2
    if '-j' in sys.argv: a.remove(str(j))
    dset, pdir, out = a[:3]; rate = int(a[3]) if len(a) > 3 else 32768
    for d in ('orig', 'port'): os.makedirs(os.path.join(out, d), exist_ok=True)
    jobs = [(m, os.path.join(pdir, os.path.basename(m)), out, rate)
            for m in sorted(glob.glob(os.path.join(glob.escape(dset), '*.minigsf')))
            if os.path.exists(os.path.join(pdir, os.path.basename(m)))]
    with ProcessPoolExecutor(j) as ex: res = list(ex.map(job, jobs))
    json.dump(res, open(os.path.join(out, 'compare.json'), 'w'), indent=1)
    for r in res:
        f = lambda k: ' '.join('%s %s' % (x, '%.3f' % r[k][x] if r[k][x] is not None else '-') for x in ('wave_corr', 'spec_corr'))
        print('%-48s lag %6d  mix %.1f/%.1f dB %s | pcm %s | psg %s' % (r['track'][:48], r['lag_samples'], r['mix']['orig_db'], r['mix']['port_db'], f('mix'), f('pcm'), f('psg')))


if __name__ == '__main__':
    main()

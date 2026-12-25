"""What people called these samples: SNES soundfonts that others made by hand hold the same recordings, with names, root keys
and drum keys. Every extracted sample is looked for in them (same waveform, any small offset).
usage: labels.py <alt dir> <out.json> <font.sf2>..."""
import sys, os, json, glob, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf')]
import sf2, samplematch as sm
from spcalt import soft
N, LAG, MIN = 768, 24, 0.965


def fonts(paths):
    W, M = [], []
    for p in paths:
        try: R = sf2.Reader(p)
        except Exception as e: print('unreadable', os.path.basename(p), e, file=sys.stderr); continue
        inst = collections.defaultdict(set)
        for i in range(len(R.inst) - 1):
            for b in range(R.inst[i][1], R.inst[i + 1][1]):
                g = dict(R.igen[R.ibag[b][0]:R.ibag[b + 1][0]])
                if 53 in g: inst[g[53]].add(R.nm(R.inst[i][0]))
        for si, uses in sm.preset_samples(R).items():
            if si >= len(R.shdr) - 1: continue
            try: x, rate, key, corr, loop = R.sample_pcm(si)
            except ValueError: continue                                  # a damaged file: the sample lies past its end
            if len(x) < 96: continue
            y = np.zeros(N + 2 * LAG, np.float32); s = soft(np.asarray(x), None)[:N + LAG]; y[LAG:LAG + len(s)] = s; W.append(y)
            M.append(dict(font=os.path.basename(p)[:-4].split('__')[-1], sample=R.nm(R.shdr[si][0]), inst=sorted(inst[si]), len=len(x), rate=rate, root=key, corr=corr,
                          uses=[[b, q, n, lo, hi] for b, q, n, lo, hi in sorted(set(uses))][:6]))
    return np.array(W), M


def main(alt_dir, out, paths):
    W, M = fonts(paths); V = np.lib.stride_tricks.sliding_window_view(W, N, axis=1); L = np.array([m['len'] for m in M]); print(len(M), 'named samples from', len(paths), 'fonts')
    cs = np.cumsum(np.pad(W ** 2, ((0, 0), (1, 0))), 1); nv = np.sqrt(np.maximum(cs[:, N:] - cs[:, :-N], 1e-3)); F = np.fft.rfft(W, 1024, axis=1); res = {}; seen = {}; tot = 0
    for f in sorted(glob.glob(os.path.join(alt_dir, '*', 'alt.json'))):
        m = json.load(open(f)); Z = np.load(f[:-8] + 'samples.npz'); r = {}
        for k, s in m['samples'].items():
            tot += 1
            if s['crc'] in seen:
                if seen[s['crc']]: r[k] = seen[s['crc']]
                continue
            x = Z['s' + k].astype(np.float32); n = min(N, len(x)); v = np.zeros(N, np.float32); v[:n] = x[:n]; v /= np.linalg.norm(v) + 1e-6
            c = np.fft.irfft(F * np.conj(np.fft.rfft(v, 1024)), 1024, axis=1)[:, :2 * LAG + 1] / nv; b = c.max(1); hit = np.flatnonzero((b >= MIN) & (L > 0.5 * min(n, N)) & (L < 8 * len(x)))
            seen[s['crc']] = r[k] = [dict(M[i], match=round(float(b[i]), 3)) for i in hit[np.argsort(-b[hit])][:5]]
            if not r[k]: del r[k]
        res[os.path.basename(f[:-9])] = r
    json.dump(res, open(out, 'w')); print(sum(len(r) for r in res.values()), 'of', tot, 'samples found in', len(res), 'sets')


if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3:])

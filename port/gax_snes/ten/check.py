"""Each SNES version against the sound of its GBA original: harmony, attacks, level curves (three ranges), balance by octave.
usage: check.py <work dir> <out dir> [songs per game] [game part] [i/n]"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, json, glob, hashlib, subprocess, random, math, pickle, numpy as np
from multiprocessing import Pool
FR = 60; SEC = 40


def feat(y, sr, g=0.):
    y = y.mean(1) if y.ndim > 1 else y; y = y / (np.sqrt((y ** 2).mean()) + 1e-9); h = sr / FR; N = int(len(y) / h) - 1; n = 1024 if sr > 40000 else 768; W = np.hanning(n); z = np.pad(y, (n // 2, n)); I = (np.arange(N) * h).astype(int); A = np.abs(np.fft.rfft(np.array([z[i:i + n] for i in I]) * W, axis=1)) ** 2; f = np.fft.rfftfreq(n, 1 / sr); E = np.array([np.sqrt(A[:, (f >= a) & (f < b)].sum(1)) for a, b in ((30, 200), (200, 2000), (2000, 9000))]).T
    L = np.log1p(np.sqrt(A) * .5); on = np.maximum(0, np.diff(L, axis=0, prepend=L[:1])).sum(1); m = 8192; z = np.pad(y, (m // 2, m)); I = (np.arange(int(len(y) / sr * 8)) * sr / 8).astype(int); S = np.abs(np.fft.rfft(np.array([z[i:i + m] for i in I]) * np.hanning(m), axis=1)); f = np.fft.rfftfreq(m, 1 / sr); ok = (f > 80) & (f < 2400); pc = np.round(12 * np.log2(f[ok] / 440) - g).astype(int) % 12; C = np.array([np.bincount(pc, s, 12) for s in S[:, ok]]); C /= C.max(1, keepdims=True) + 1e-6
    e = [45, 90, 180, 360, 720, 1440, 2880, 5760, 11000]; P = (S ** 2).sum(0); B = np.array([10 * np.log10(P[(f >= a) & (f < b)].sum() + 1e-9) for a, b in zip(e, e[1:])]); return C, on, E, B - B.max()


def corr(a, b): n = min(len(a), len(b)); a, b = a[:n] - a[:n].mean(0), b[:n] - b[:n].mean(0); return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))


def wav(cmd, ch=2): return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, '<i2').reshape(-1, ch).astype(float) / 32768


def gba(W, path, sec):
    k = '%s/ten/ref/%s_%d.npy' % (W, hashlib.md5(path.encode()).hexdigest()[:14], sec)
    if not os.path.exists(k):
        os.makedirs(os.path.dirname(k), exist_ok=True); t = k + '.wav'; subprocess.run([W + '/gsf2wav', path, t, '32768', str(sec), '0'], check=True, capture_output=True); y = wav(['ffmpeg', '-v', 'error', '-i', t, '-f', 's16le', '-ac', '1', '-ar', '32768', '-'], 1); os.remove(t); np.save(k, (y * 32767).astype(np.int16))
    return np.load(k)[:, 0] / 32768.


def one(a):
    W, g, path, mp, sec, i, tn = a; s = int(max(3, min(SEC, sec)))
    try: x = gba(W, path, s); y = wav(['ffmpeg', '-v', 'error', '-i', mp, '-t', str(s + 1), '-f', 's16le', '-ac', '2', '-ar', '32000', '-'])
    except Exception as e: return dict(g=g, i=i, err=repr(e)[:90])
    if len(x) < 32768 or len(y) < 32000: return dict(g=g, i=i, err='short')
    A, B = feat(x, 32768, tn), feat(y, 32000); nc = lambda q: q - q.mean(1, keepdims=True); h8 = {c: corr(nc(A[0][max(0, c):]), nc(B[0][max(0, -c):])) for c in range(-10, 31)}; best = max((corr(A[1][max(0, l):], B[1][max(0, -l):]) + h8[int(round(l / FR * 8))], l) for l in range(-70, 71)); l = best[1]; lag = (corr(A[1][max(0, l):], B[1][max(0, -l):]), l); c = int(round(l / FR * 8)); a, b = A[0][max(0, c):], B[0][max(0, -c):]; tr = [corr(a - a.mean(1, keepdims=True), np.roll(b, q, 1) - b.mean(1, keepdims=True)) for q in range(12)]; kb = int(np.argmax(tr))
    u, v = np.sqrt((A[2][max(0, l):] ** 2).sum(1)), np.sqrt((B[2][max(0, -l):] ** 2).sum(1)); m = min(len(u), len(v)); u, v = u[:m] / (np.median(u) + 1e-9), v[:m] / (np.median(v) + 1e-9); gone = float(np.mean((u > .3) & (v < .03)))
    lv = [corr(np.log(A[2][max(0, l):, j] + .02), np.log(B[2][max(0, -l):, j] + .02)) for j in range(3)]; return dict(g=g, i=i, gone=round(gone, 3), name=os.path.basename(mp)[:-4], harm=round(tr[0], 3), key=kb, kh=round(tr[kb], 2), on=round(lag[0], 3), lag=l, lv=[round(q, 2) for q in lv], band=[round(float(q), 1) for q in B[3] - A[3]], ab=[round(float(q), 1) for q in B[3]])


def main(W, out, n, part='', sl='0/1'):
    J = []; i0, m = map(int, sl.split('/'))
    for p in sorted(glob.glob(out + '/*.json')):
        g = os.path.basename(p)[:-5]
        if part.lower() not in g.lower(): continue
        S = pickle.load(open('%s/gba/%s.pkl' % (W, g), 'rb'))['songs']; R = [r for r in json.load(open(p)) if 'st' in r and r['st']['notes'] > 12]; random.seed(4); R = R if len(R) <= n else sorted(random.sample(R, n), key=lambda r: r['i']); J += [(W, g, S[r['i']]['path'], '%s/%s/%s.mp3' % (out, g, r['name']), r['len'], r['i'], float(r.get('tune', 0))) for r in R]
    with Pool(4) as p: X = p.map(one, J[i0::m], chunksize=1)
    json.dump(X, open(out + '/check.js', 'w')); G = [r for r in X if 'harm' in r]; h = np.array([r['harm'] for r in G]); print(len(X), 'tracks', len(X) - len(G), 'without result', [r for r in X if 'err' in r][:3])
    print('key right', np.mean([r['key'] == 0 for r in G]).round(3), 'harmony p10/50/90', np.percentile(h, [10, 50, 90]).round(2), 'attacks', np.percentile([r['on'] for r in G], [10, 50, 90]).round(2), 'level curves low/mid/high', np.median([r['lv'] for r in G], 0).round(2), 'p10', np.percentile([r['lv'] for r in G], 10, axis=0).round(2)); print('octave balance against the original (45 Hz up)', np.median([r['band'] for r in G], 0).round(1), 'own', np.median([r['ab'] for r in G], 0).round(1))
    print('silent where the original sounds, mean share', np.mean([r['gone'] for r in G]).round(4), [(r['g'][:22], r['name'][:20], r['gone']) for r in sorted(G, key=lambda r: -r['gone'])[:12]])
    for r in sorted(G, key=lambda r: r['harm'])[:14]: print('  ', r['g'][:26], r['i'], r['name'][:26], 'harm', r['harm'], 'key+%d %.2f' % (r['key'], r['kh']), 'on', r['on'], 'lag', r['lag'], r['lv'], r['band'])


if __name__ == '__main__': main(os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 4, *sys.argv[4:])

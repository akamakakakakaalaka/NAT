"""Which samples are the same recording (games of one company share theirs, cut or tuned a little differently).
same.py <table.json> <ear.npz> <out.json>     -> [[index into the table, ...], ...], best copy first"""
import sys, json, os
import numpy as np
RATE = 32000


def head(x, loop, n=9000):
    y = np.asarray(x, np.float64)
    if loop is not None and len(y) < n: y = np.concatenate([y] + [y[loop:]] * (-(-(n - len(y)) // max(1, len(y) - loop))))
    return y[:n]


def alike(a, b, ratio):
    """highest normalised correlation of b (played `ratio` times as fast) with a, over small shifts"""
    n = int(min(len(b) / ratio, len(a), 7000)); t = np.arange(n) * ratio; t = t[t < len(b) - 1]; v = np.interp(t, np.arange(len(b)), b); n = len(v)
    if n < 400: return 0.
    k = 1 << (2 * n - 1).bit_length(); u = a[:n]; c = np.fft.irfft(np.fft.rfft(u, k) * np.conj(np.fft.rfft(v, k)), k); s = min(700, n // 3); c = np.concatenate([c[:s], c[-s:]]); return float(c.max() / np.sqrt((u @ u) * (v @ v) + 1e-9))


def groups(T, P, share=.9, near=.8):
    P = P / np.linalg.norm(P, axis=1, keepdims=True); C = P @ P.T; Z = {}; X = []
    for r in T:
        if r['dir'] not in Z: Z = {r['dir']: np.load(r['dir'] + '/samples.npz')}
        x = head(Z[r['dir']]['s%d' % r['s']], r['loop']); X.append(x - x.mean())
    n = 0; G = []; order = sorted(range(len(T)), key=lambda i: -T[i]['notes'])
    simple = [r['loop'] is not None and r['loop'] + (r['played_loop'] or 0) < 1300 for r in T]      # short waves are all alike: only the very same one counts
    for i in order:                                                     # against the first member of each group, so that no chain of small differences forms
        for g in G:
            j = g[0]
            if C[i, j] <= near or (T[i]['root'] is None) != (T[j]['root'] is None): continue
            q = [1.]
            if T[i]['root'] is not None: d = T[j]['root'] - T[i]['root']; e = d - 12 * round(d / 12) if abs(d) > 11 else d; q += [2 ** (-d / 12), 2 ** (-e / 12)]
            n += 1
            if max(alike(X[i], X[j], f) for f in sorted(set(q)) if .4 < f < 2.5) >= (.985 if simple[i] or simple[j] else share): g.append(i); break
        else: G.append([i])
    def good(i):                                                        # the copy with the most detail, then the one its game uses most
        r = T[i]; return (r['own'] is not None, r['label'] is not None, r['root'] is not None, r['brr'] // 1500, np.log10(1 + r['notes']))
    return [sorted(g, key=good, reverse=True) for g in G], n


if __name__ == '__main__':
    T = json.load(open(sys.argv[1])); z = np.load(sys.argv[2]); ids = {tuple(i): n for n, i in enumerate(json.loads(str(z['ids'])))}; P = np.array([z['P'][ids[(r['game'], r['s'])]] for r in T], np.float32)
    G, n = groups(T, P); json.dump(G, open(sys.argv[3], 'w')); print(len(T), 'samples,', n, 'pairs compared,', len(G), 'different recordings; largest groups', sorted(map(len, G))[-8:])

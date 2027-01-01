#!/usr/bin/env python3
"""like.py <plans.json> <dir with built.pkl> [game ...]: does a track sound like the SNES songs it is modelled on? Every passage as played against the same bars of its model as played by the game's own file,
and, for comparison, against the passages that other tracks are modelled on.

  spectrum   likeness (correlation) of the long-term spectrum, 28 bands      attacks   likeness of the pattern of attacks in the bar, 16 steps, three frequency ranges"""
import collections, functools, json, os, pickle, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import audio, build, kon, ppk, world
FS = 32000; ED = np.geomspace(60, 14000, 29)


def feat(y, bars):
    """-> spectrum (dB, 28 bands), attacks (3 x 16)"""
    n = 1024; F = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(y, n)[::256] * np.hanning(n), axis=1)); f = np.fft.rfftfreq(n, 1 / FS); P = (F ** 2).mean(0); sp = np.array([10 * np.log10(P[(f >= a) & (f < max(b, a + 32))].mean() + 1e-3) for a, b in zip(ED, ED[1:])]); A = []
    for a, b in ((40, 200), (200, 2500), (2500, 15000)):
        e = np.log(F[:, (f >= a) & (f < b)].sum(1) + 1); d = np.maximum(0, np.diff(e, prepend=e[:1])); t = np.arange(len(d)) * 256 / len(y) * bars * 16; A.append(np.bincount(np.floor(t + .6).astype(int) % 16, d, 16))
    return sp, np.array(A)
def cor(a, b): a, b = a - a.mean(-1, keepdims=True), b - b.mean(-1, keepdims=True); return float(((a * b).sum(-1) / np.sqrt((a * a).sum(-1) * (b * b).sum(-1) + 1e-9)).mean())


_W = None
def model(a):
    (g, j), bars = a; m = _W.M[(g, j)]; s = _W.G[g].songs[j]; B = m.g['q'] * m.g['beats']; n = [(x['n']['T'], x['n']['t']) for v in m.v.values() for x in v]; f = np.polyfit(*np.array(n, float).T, 1); t = lambda b: f[1] + .004 + (m.first + b * B) * f[0]; y = audio.play(dict(file=s['f'], one=t(max(bars) + 4) + .1, rep=0, loop=None))[0].mean(1); o = {}
    for b in bars:
        z = y[max(0, int(t(b) * FS)):int(t(b + 4) * FS)]
        if len(z) > FS: o[(g, j, b)] = feat(z, 4)
    return o
def track(a):
    x, p, r = a; rd = ppk.Read(ppk.Song(x[0], x[1], p.get('z', 1))); y = audio.play(dict(r, rep=0))[0].mean(1); o = []
    for b, n, m, mb in p['plan']:
        if n != 4: continue
        t = [build.seconds(r['tempo'], 0, max(0, (q * rd.bt + rd.lead) / 2)) for q in (b, b + 4)]; z = y[int((t[0] + .028) * FS):int((t[1] + .028) * FS)]
        if len(z) > FS: o.append((x, tuple(map(int, m.split(':'))) + (mb,), *feat(z, 4)))
    return o


def main():
    global _W
    from multiprocessing import Pool
    P = json.load(open(sys.argv[1])); B = {x: r for x, r in pickle.load(open(sys.argv[2] + '/built.pkl', 'rb')).items() if 'file' in r and (len(sys.argv) < 4 or x[0] in sys.argv[3:])}; _W = world.World(); ppk.learned(); need = collections.defaultdict(set)
    for x in B: [need[tuple(map(int, q[2].split(':')))].add(q[3]) for q in P['%s:%d' % x]['plan'] if q[1] == 4]
    with Pool(4) as p: M = {k: v for o in p.imap_unordered(model, list(need.items()), chunksize=4) for k, v in o.items()}; T = [t for o in p.imap_unordered(track, [(x, P['%s:%d' % x], r) for x, r in B.items()], chunksize=4) for t in o]
    rng = np.random.default_rng(1); K = list(M); mean = np.mean([v[0] for v in M.values()], 0); O = []
    for x, k, sp, at in T:
        if k not in M: continue
        c = [K[i] for i in rng.integers(0, len(K), 12)]; c = [q for q in c if q[:2] != k[:2]]; O.append((cor(sp, M[k][0]), np.mean([cor(sp, M[q][0]) for q in c]), cor(sp - mean, M[k][0] - mean), np.mean([cor(sp - mean, M[q][0] - mean) for q in c]), cor(at, M[k][1]), np.mean([cor(at, M[q][1]) for q in c])))
    O = np.array(O); print('passages', len(O), 'spectrum: own model %.3f, others %.3f; apart from what all songs share: %.3f, %.3f; attacks: own model %.3f, others %.3f' % tuple(O.mean(0)))


if __name__ == '__main__': main()

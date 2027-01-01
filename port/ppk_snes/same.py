#!/usr/bin/env python3
"""same.py <dir with built.pkl> [game ...]: what is written in the SPC files against the Pocket songs, note by note.

  tune, bass, back   share of the song's notes that are there: same pitch class, same time (within 20 ms); back: every other part, notes that double or echo another part counted with that part
  hits, kind         share of the drum hits that are there, and of these the share played on a drum of the same kind
  add                notes that the song does not have (echoes of the tune): their share of all notes
  chord              likeness of the pitch classes, beat by beat (cosine)      rub   share of the time two voices stand a semitone or a major seventh apart for three steps (48th notes), here / in the song"""
import os, pickle, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import ppk
from look import grid, rubs


def one(a):
    x, r = a; rd = ppk.Read(ppk.Song(*x)); s = rd.s; path = rd.path(); E = [dict(e, v=v) for v, N in r['E'].items() for e in N]; end = r['end'] if r['loop'] is None else min(r['end'], s.end // 2); F = lambda t: (t + rd.lead) / 2; tol = 1
    real = [e for e in E if not e.get('drum')]; at = {}; [at.setdefault(e['t'] + d, set()).add(e['true'] % 12) for e in real for d in range(-tol, tol + 1)]; c = dict(tune=[0, 0], bass=[0, 0], back=[0, 0], hits=[0, 0], kind=[0, 0]); S = set()
    for p, v in rd.P.items():
        for n in v:
            t = int(round(F(n['t'])))
            if t < 0 or t >= end: continue
            j = 'bass' if p == 'bass' else 'tune' if path[min(len(path) - 1, max(0, int((n['t'] + 4) // rd.bt)) // 2)] == p else 'back'; c[j][1] += 1; c[j][0] += n['key'] % 12 in at.get(t, ()); [S.add((t + d, n['key'] % 12)) for d in range(-tol, tol + 1)]
    dr = {}; [dr.setdefault(e['t'] + d, []).append(e['kd']) for e in E if e.get('drum') for d in range(-tol, tol + 1)]
    for h in rd.D:
        t = int(round(F(h['t'])))
        if 0 <= t < end: c['hits'][1] += 1; k = dr.get(t, ()); c['hits'][0] += bool(k); c['kind'][1] += bool(k); c['kind'][0] += h['k'] in k
    add = sum((e['t'], e['true'] % 12) not in S for e in real); n = int(rd.nb * rd.bt // 4) + 8; G = [grid([(2 * e['t'] - rd.lead, 2 * e['e'] - rd.lead, e['true']) for e in N if not e.get('drum') and e['t'] < end and 2 * e['t'] >= rd.lead], n, 4) for N in r['E'].values()]; Q = [grid([(y['t'], y['e'], y['key']) for y in v if y['t'] >= 0], n, 4) for v in rd.P.values()]
    def pc(G, w=None):
        nb = n // 12; C = np.zeros((nb, 12))
        for g in G: z = np.flatnonzero(g[:nb * 12] >= 0); np.add.at(C, (z // 12, g[z] % 12), 1)
        return C
    A, B = pc(G), pc(Q); w = B.sum(1); on = (w > 0) & (A.sum(1) > 0); cos = (A * B).sum(1) / np.maximum(1e-9, np.linalg.norm(A, axis=1) * np.linalg.norm(B, axis=1)); return x, dict(c=c, add=add, n=len(real), chord=float(np.average(cos[on], weights=w[on])) if on.any() else 1., rub=rubs(G), rub0=rubs(Q), voices=float((np.array(G) >= 0).sum(0).mean()), voices0=float((np.array(Q) >= 0).sum(0).mean()) if Q else 0.)


if __name__ == '__main__':
    from multiprocessing import Pool
    R = {x: r for x, r in pickle.load(open(sys.argv[1] + '/built.pkl', 'rb')).items() if 'file' in r and (len(sys.argv) < 3 or x[0] in sys.argv[2:])}; ppk.learned()
    with Pool(4) as p: O = dict(p.imap_unordered(one, list(R.items()), chunksize=4))
    for g in [*dict.fromkeys(x[0] for x in R), None]:
        v = [o for x, o in O.items() if g is None or x[0] == g]; s = lambda k: 100 * sum(o['c'][k][0] for o in v) / max(1, sum(o['c'][k][1] for o in v)); print('%-4s tracks %3d  tune %.2f%% bass %.2f%% back %.2f%% hits %.2f%% kind %.1f%%  added %.1f%%  chord %.3f  rub %.2f%% (song %.2f%%)  voices %.2f (song %.2f)' % (g or 'all', len(v), s('tune'), s('bass'), s('back'), s('hits'), s('kind'), 100 * sum(o['add'] for o in v) / sum(o['n'] for o in v), np.mean([o['chord'] for o in v]), 100 * np.mean([o['rub'] for o in v]), 100 * np.mean([o['rub0'] for o in v]), np.mean([o['voices'] for o in v]), np.mean([o['voices0'] for o in v])))
    f = lambda o, k: o['c'][k][0] / max(1, o['c'][k][1]) if o['c'][k][1] else 1.
    print('tune below 97 %', [(x, round(f(o, 'tune'), 2)) for x, o in O.items() if f(o, 'tune') < .97][:20]); print('back below 90 %', [(x, round(f(o, 'back'), 2)) for x, o in O.items() if f(o, 'back') < .9][:30]); print('hits below 90 %', [(x, round(f(o, 'hits'), 2)) for x, o in O.items() if f(o, 'hits') < .9][:30]); print('rub more than in the song', sorted(((round(100 * (o['rub'] - o['rub0']), 1), x) for x, o in O.items()), reverse=True)[:15])

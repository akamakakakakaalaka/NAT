#!/usr/bin/env python3
"""The arrangements as notes, against the Pocket songs and against their models (the numbers of nick_natsume/check.py).

  tune    share of the original tune's notes that are there (same pitch class, same time)
  chord   likeness of the pitch classes, beat by beat, to the original (cosine)
  rub     share of the time two voices stand a semitone or a major seventh apart
  voices  pitched voices sounding on average, here / in the model (voicem)
  hits, bass, back, busy   likeness of the drum hits, of the starts of the bass notes and of the backing, and of the number of notes a bar, to the original
  model   share of the accompanying notes and drums whose place in the bar, length and sound are the model's own"""
import os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]


def grid(v, n, step=6):
    g = np.full(n, -1); [g.__setitem__(slice(int(round(a / step)), max(int(round(a / step)) + 1, int(round(b / step)))), k) for a, b, k in v]; return g
def rubs(G):
    """share of steps with a semitone or major seventh between two voices that lasts three steps"""
    G = np.array(G)
    if not len(G): return 0.
    on = ((G >= 0).sum(0) > 1).sum(); bad = np.zeros(G.shape[1], bool)
    for i in range(len(G)):
        for j in range(i):
            d = (G[i] - G[j]) % 12; z = (G[i] >= 0) & (G[j] >= 0) & ((d == 1) | (d == 11))
            if z.any(): r = z[2:] & z[1:-1] & z[:-2]; r &= (G[i][2:] == G[i][:-2]) & (G[j][2:] == G[j][:-2]); bad[2:] |= r
    return float(bad.sum() / max(1, on))


def groove(A, grids, hits):
    """rhythm of the arrangement against the original, bar by bar"""
    r = A.r; n = r.nb; st = 4 * r.beats; bt = r.bt; tune = {(x['b0'], x['b1']): x['tune'] for x in A.sp['sec']}; D = [(x['t'], x['k'], min(1, .35 + .8 * x['vel'] * x['vol'])) for x in r.D]; E = [(x['t'], x['src']['drum'], min(1, .25 + .75 * x['src']['lev'])) for v in A.out.values() for x in v if x.get('drum')]
    cos = lambda a, b: float((a * b).sum() / np.sqrt((a * a).sum() * (b * b).sum())) if (a * a).sum() * (b * b).sum() > 0 else float(a.sum() == b.sum()); bars = lambda a, b: float(np.mean([cos(a[i * st:i * st + st], b[i * st:i * st + st]) for i in range(n) if b[i * st:i * st + st].sum()] or [np.nan])); o = dict(hits=bars(hits(E, n * st), hits(D, n * st)))
    at = np.zeros(n, object); [at.__setitem__(slice(x0, x1), t) for (x0, x1), t in tune.items()]; pv = [(z, x) for z, v in A.out.items() for x in v if not x.get('drum')]; low = {}
    for z, x in pv: low.setdefault((int(x['t'] // bt), z), []).append(x['key'])
    lo = {}
    for (b, z), v in low.items(): lo[b] = min(lo.get(b, (999, 0)), (float(np.median(v)), z))
    from ds import top
    isb = lambda z, x: lo[int(x['t'] // bt)][1] == z and lo[int(x['t'] // bt)][0] < 57; o['bass'] = bars(grids([(x['t'], 1.) for z, x in pv if isb(z, x)], n * st), grids([(x['t'], 1.) for x in top(r.P.get(r.bass, []))], n * st))
    isT = lambda k, t: at[min(n - 1, max(0, int(t // bt)))] and A.names.get(at[min(n - 1, max(0, int(t // bt)))]) == k; o['back'] = bars(grids([(x['t'], 1.) for z, x in pv if not x.get('ds') and lo[int(x['t'] // bt)][1] != z], n * st), grids([(x['t'], 1.) for k, v in r.P.items() if k != r.bass for x in v if not isT(k, x['t'])], n * st))
    c = lambda T: np.bincount(np.clip(((np.array(T) + 4) // bt).astype(int), 0, n - 1), minlength=n).astype(float) if len(T) else np.zeros(n); u = c([x['t'] for _, x in pv] + [e[0] for e in E]); w = c([x['t'] for k, v in r.P.items() for x in top(v)] + [d[0] for d in D]); o['busy'] = float(np.mean(np.exp(-np.abs(np.log2((u + 4) / (w + 4)))))); return o


def look(A, more=None):
    """A: an Arr after .events()"""
    r = A.r; n = r.nb * r.bt // 6; res = {}; hit = tot = 0; ds = {}
    for v in A.out.values():
        for x in v:
            if x.get('ds'): ds.setdefault(int(round(x['t'] / 6)), set()).add(x['key'] % 12)
    for sec in A.sp['sec']:
        if sec['tune']:
            for x in A.line(sec['tune'], sec['b0'], sec['b1']): q = int(round(x['t'] / 6)); tot += 1; hit += any(x['key'] % 12 in ds.get(q + d, ()) for d in (0, -1, 1))
    res['tune'] = hit / max(1, tot) if tot else 1.; res['tuned'] = sum(s['b1'] - s['b0'] for s in A.sp['sec'] if s['tune']) / r.nb; P = [[(x['t'], x['e'], x['key']) for x in v if not x.get('drum')] for v in A.out.values()]; G = np.array([grid(v, n) for v in P]); nb = r.nb * r.beats; C = np.zeros((nb, 12))
    for g in G: z = np.flatnonzero(g >= 0); np.add.at(C, (np.minimum(nb - 1, z // 8), g[z] % 12), 1)
    Q = A.H[:nb]; cos = (C * Q).sum(1) / np.maximum(1e-9, np.linalg.norm(C, axis=1) * np.linalg.norm(Q, axis=1)); on = (Q.sum(1) > 0) & (C.sum(1) > 0); res['chord'] = float(np.average(cos[on], weights=Q.sum(1)[on])) if on.any() else 0.
    res['rub'] = rubs([g for g in G if (g >= 0).any()])
    if not hasattr(r, 'rubds'): r.rubds = rubs([grid([(x['t'], x['e'], x['key']) for x in v], n) for v in r.P.values()])
    res['rubds'] = r.rubds; w = np.zeros(2)
    for s in A.sp['sec']:
        m = s['m']
        if not hasattr(m, 'vmean'): m.vmean = float((np.array([grid([(x['t'], x['e'], x['key']) for x in v if not x['drum']], m.nb * m.bt // 6) for v in m.v.values()]) >= 0).sum(0).mean())
        w += (m.vmean * (s['b1'] - s['b0']), s['b1'] - s['b0'])
    res['voices'] = float((G >= 0).sum(0).mean()); res['voicem'] = float(w[0] / max(1, w[1])); al = [x for v in A.out.values() for x in v]; res['model'] = sum(not x.get('ds') for x in al) / max(1, len(al)); res['notes'] = len(al)
    if more: res.update(groove(A, *more))
    return res

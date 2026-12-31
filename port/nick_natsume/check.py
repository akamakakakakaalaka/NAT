#!/usr/bin/env python3
"""check.py <config.json> [sequence ...] [-v]: the arrangements as notes, against the DS songs and against their models.

  tune    share of the DS tune's notes that are there (same pitch class, same time)
  chord   likeness of the pitch classes, beat by beat, to the DS song (cosine), and the same with the model's figures left where they were (what no carrying over would give)
  rub     share of the time two voices stand a semitone or a major seventh apart: here / in the DS song / in the model
  voices  pitched voices sounding on average here / in the model
  model   share of the accompanying notes and drums whose place in the bar, length and sound are the model's own"""
import json, sys
import numpy as np
import build, songs


def grid(v, n, step=6):
    """[(start, end, key)] -> key per step"""
    g = np.full(n, -1); [g.__setitem__(slice(int(round(a / step)), max(int(round(a / step)) + 1, int(round(b / step)))), k) for a, b, k in v]; return g
def rubs(G):
    """share of steps with a semitone or major seventh between two voices (they must last three steps together)"""
    G = np.array(G); n = 0; on = 0; run = {}
    for t in range(G.shape[1]):
        k = [x for x in G[:, t] if x >= 0]; on += len(k) > 1; bad = {(a, b) for i, a in enumerate(k) for b in k[i + 1:] if (a - b) % 12 in (1, 11)}; run = {p: run.get(p, 0) + 1 for p in bad}; n += any(v >= 3 for v in run.values())
    return n / max(1, on)


def look(W, k):
    A = W.plan(k); E, lp, end = A.events(); r = A.r; n = r.nb * 192 // 6; res = {}
    # the tune
    hit = tot = 0; ds = {}
    for s, v in A.out.items():
        for x in v:
            if x.get('ds'): ds.setdefault(int(round(x['t'] / 6)), set()).add(x['key'] % 12)
    for sec in A.sp['sec']:
        if sec['tune']:
            for x in A.line(sec['tune'], sec['b0'], sec['b1']): q = int(round(x['t'] / 6)); tot += 1; hit += any(x['key'] % 12 in ds.get(q + d, ()) for d in (0, -1, 1))
    res['tune'] = hit / max(1, tot); res['tuned'] = sum(s['b1'] - s['b0'] for s in A.sp['sec'] if s['tune']) / r.nb
    P = [[(x['t'], x['e'], x['key']) for x in v if not x.get('drum') and not x['src']['drum']] for s, v in A.out.items() if s != 3]; G = [grid(v, n) for v in P]
    C = np.zeros((r.nb * 4, 12))
    for g in G:
        for t, x in enumerate(g):
            if x >= 0: C[min(len(C) - 1, t // 8), x % 12] += 1
    H = A.H[:len(C)]; cos = lambda a, b: (a * b).sum(1) / np.maximum(1e-9, np.linalg.norm(a, axis=1) * np.linalg.norm(b, axis=1)); on = (H.sum(1) > 0) & (C.sum(1) > 0); res['chord'] = float(np.average(cos(C, H)[on], weights=H.sum(1)[on])) if on.any() else 0
    res['rub'] = rubs([g for g in G if (g >= 0).any()]); D = [grid([(x['t'], x['e'], x['key']) for x in v], n) for v in r.P.values()]; res['rubds'] = rubs(D)
    m = A.sp['sec'][len(A.sp['sec']) // 2]['m']; M = [grid([(x['t'], x['e'], x['key']) for x in v if not x['drum']], m.nb * m.bt // 6) for s, v in m.v.items() if s != 3]; res['rubm'] = rubs([g for g in M if (g >= 0).any()])
    res['voices'] = float(np.mean([(np.array(G) >= 0).sum(0)])); res['voicem'] = float(np.mean([(np.array(M) >= 0).sum(0)])); same = al = 0
    for s, v in A.out.items():
        for x in v: al += 1; same += not x.get('ds')
    res['model'] = same / max(1, al); res['drums'] = sum(len(E[s]) for s in (3, 9)) / r.nb; res['min'] = min((x[2] + x[3]['transpose'] for s in (0, 1, 2) for x in E[s]), default=0); res['notes'] = {s: len(v) for s, v in E.items()}; res['moved'] = A.moved; return A, res


if __name__ == '__main__':
    W = build.World(json.load(open(sys.argv[1]))); want = [a for a in sys.argv[2:] if a[0] != '-']; Z = []
    for k in W.T:
        if k not in W.ds or want and not any(k.startswith(w) for w in want): continue
        A, q = look(W, k); Z.append(q); print('%-10s %-34s %-10s q%2d tune %.2f over %.2f  chord %.2f  rub %.2f ds %.2f model %.2f  voices %.1f model %.1f  model notes %.2f drums %.0f' % (k, W.T[k]['title'][:34], ' '.join(W.T[k]['models']), A.q, q['tune'], q['tuned'], q['chord'], q['rub'], q['rubds'], q['rubm'], q['voices'], q['voicem'], q['model'], q['drums']))
        if '-v' in sys.argv: print('\n'.join('     ' + l for l in A.log))
    print('mean  ' + '  '.join('%s %.3f' % (k, np.mean([z[k] for z in Z])) for k in ('tune', 'tuned', 'chord', 'rub', 'rubds', 'rubm', 'voices', 'voicem', 'model')))

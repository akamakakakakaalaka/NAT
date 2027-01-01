#!/usr/bin/env python3
"""check.py <config.json> [sequence ...] [-v]: the arrangements as notes, against the DS songs.

  tune, bass   share of the DS notes of these parts that are there at the same time with the same pitch class
  back         share of the other lines' notes that are there, and (cover) share of them whose pitch class sounds in some voice at that moment
  hits, kind   share of the drum hits that are there, and share of those on a drum of the same kind
  added        share of the notes that the DS song does not have (echo voice)
  chord        likeness of the pitch classes beat by beat (cosine);  rub: share of the time two voices stand a semitone or major seventh apart, here / in the DS song
  voices       pitched voices sounding on average, here / in the DS song"""
import bisect, collections, json, sys
import numpy as np
import build


def grid(v, n, step=6):
    """[(start, end, key)] -> key per step"""
    g = np.full(n, -1); [g.__setitem__(slice(int(round(a / step)), max(int(round(a / step)) + 1, int(round(b / step)))), k) for a, b, k in v if b > 0]; return g
def rubs(G):
    """share of steps with a semitone or major seventh between two voices (they must last three steps together)"""
    G = np.array(G); n = 0; on = 0; run = {}
    for t in range(G.shape[1]):
        k = [x for x in G[:, t] if x >= 0]; on += len(k) > 1; bad = {(a, b) for i, a in enumerate(k) for b in k[i + 1:] if (a - b) % 12 in (1, 11)}; run = {p: run.get(p, 0) + 1 for p in bad}; n += any(v >= 3 for v in run.values())
    return n / max(1, on)


def look(W, k):
    A = W.plan(k); E, lp, end = A.events(); r = A.r; n = r.nb * 32; o = {}; N = [x for s, v in A.out.items() if s != 3 for x in v if not x.get('drum')]; D = [x for s in (3, 9) for x in A.out[s] if x.get('drum')]
    pc = collections.defaultdict(set); [pc[round(x['t'] / 4)].add(x['key'] % 12) for x in N]; near = lambda x: any(x['key'] % 12 in pc.get(round(x['t'] / 4) + d, ()) for d in (-1, 0, 1)); lim = r.nb * 192 - 4; J = collections.defaultdict(list)
    for p, v in r.P.items():
        for x in v:
            if x['t'] >= lim: continue
            b = max(0, min(r.nb - 1, int((x['t'] + 4) // 192))); j = 'tune' if A.tune[b] == p else 'bass' if p == A.bass else 'back'; J[j].append(x)
    T = J['tune'] and [x for p in {A.tune[b] for b in range(r.nb)} - {None} for l in A.L if l.p == p and l.n == 0 for x in l.v if A.tune[max(0, min(r.nb - 1, int((x['t'] + 4) // 192)))] == p]; o['tune'] = np.mean([near(x) for x in T]) if T else np.nan; o['bass'] = np.mean([near(x) for x in J['bass']]) if J['bass'] else np.nan; o['back'] = np.mean([near(x) for x in J['back']]) if J['back'] else np.nan
    at = lambda v: (sorted(v, key=lambda x: x['t']), sorted(x['t'] for x in v)); V, ts = at(N); cov = lambda x: any(y['e'] > x['t'] + 2 and (y['key'] - x['key']) % 12 == 0 for y in V[max(0, bisect.bisect_left(ts, x['t'] - 400)):bisect.bisect_left(ts, x['t'] + 8)]); o['cover'] = np.mean([cov(x) for x in J['back']]) if J['back'] else np.nan
    H = collections.defaultdict(list); [H[round(x['t'] / 3)].append(x['kind']) for x in D]; h = [(x, A.K[(x['prog'], x['key'])]['d']['k']) for x in r.D if (x['prog'], x['key']) in A.K and x['t'] < lim]; got = [(k, [q for d in (-1, 0, 1) for q in H.get(round(x['t'] / 3) + d, ())]) for x, k in h]; o['hits'] = np.mean([k in ''.join(g) for k, g in got]) if got else np.nan; o['kind'] = np.mean([A.Sh.N.drum(*A.kitmap[(x['prog'], x['key'])])['k'] == k for x, k in h if A.kitmap.get((x['prog'], x['key']))] or [np.nan]) if h else np.nan
    o['added'] = np.mean([x['job'] == 'echo' for x in N]) if N else 0; G = [grid([(x['t'], x['e'], x['key']) for x in v if not x.get('drum')], n) for s, v in A.out.items() if s != 3]; Q = [grid([(x['t'], x['e'], x['key']) for x in l.v], n) for l in A.L]; C, Z = np.zeros((r.nb * 4, 12)), np.zeros((r.nb * 4, 12))
    for M, g in [(C, g) for g in G] + [(Z, g) for g in Q]:
        for t, x in enumerate(g):
            if x >= 0: M[min(len(M) - 1, t // 8), x % 12] += 1
    on = (C.sum(1) > 0) & (Z.sum(1) > 0); o['chord'] = float(((C * Z).sum(1) / np.maximum(1e-9, np.linalg.norm(C, axis=1) * np.linalg.norm(Z, axis=1)))[on].mean()) if on.any() else np.nan; o['rub'] = rubs(G); o['rubds'] = rubs(Q); o['voices'] = float(np.mean((np.array(G) >= 0).sum(0))); o['voiceds'] = float(np.mean((np.array(Q) >= 0).sum(0))); o['echo'] = A.echoed / max(1, len(A.seat)); o['silent'] = sum(1 for b in range(r.nb) if any(b * 192 <= x['t'] < b * 192 + 180 for v in list(r.P.values()) + [r.D] for x in v) and not any(x['t'] < b * 192 + 180 and x['e'] > b * 192 for s in A.out.values() for x in s)); return A, o


if __name__ == '__main__':
    W = build.World(json.load(open(sys.argv[1]))); want = [a for a in sys.argv[2:] if a[0] != '-']; Z = []; print('sound sets', W.share().most_common())
    def one(k): A, q = look(W, k); return A.home, A.text(), q
    for k, (home, text, q) in build.every(W, one, [k for k in W.T if k in W.ds and (not want or any(k.startswith(w) for w in want))]).items():
        Z.append(q); print('%-10s %-32s %-24s tune %.2f bass %.2f back %.2f cover %.2f hits %.2f kind %.2f  added %.2f chord %.2f rub %.2f/%.2f voices %.1f/%.1f echo %.2f silent %d' % (k, W.T[k]['title'][:32], home[:24], *(q[x] for x in ('tune', 'bass', 'back', 'cover', 'hits', 'kind', 'added', 'chord', 'rub', 'rubds', 'voices', 'voiceds', 'echo', 'silent'))))
        if '-v' in sys.argv: print(text)
    print('mean  ' + '  '.join('%s %.3f' % (k, np.nanmean([z[k] for z in Z])) for k in Z[0]))

#!/usr/bin/env python3
"""One clock for a song of Konami's SNES driver. Every voice counts its own ticks at its own tempo; here all voices are put on the ticks of the voice most others agree with, and one pass up to the loop is kept.

  one(song)   song: what the reader gives (events of 8 voices: k 'n' note, 'r' rest, 't' tie, 'c' command, with the time in seconds and the address)
              -> dict(V=[[note]] with T (tick), L (ticks to the next event, ties added), G (ticks held), loop=(start, end) or None, end, rate=[(tick, ticks a second)], tags)"""
import collections, bisect
import numpy as np
LEGATO = 0x7d


def voice(E):
    """notes of one voice on its own ticks, and where it loops: -> notes, points (tick, s), loop"""
    T = 0; N = []; P = []; seen = {}; loop = None; cur = None; depth = 0
    for i, e in enumerate(E):
        k = e['k']
        if k == 'c':
            c = e['c']
            if c == 0xFE: depth += 1
            elif c == 0xFF: depth = max(0, depth - 1)
            elif c == 0xFD and loop is None:
                nx = next((x for x in E[i + 1:i + 2]), None)
                if nx is not None and (nx['a'], 0) in seen: loop = (seen[(nx['a'], 0)], T)
            elif c in (0xE7, 0xE9) and e.get('again') and e['x'][0] == 0 and loop is None:
                nx = next((x for x in E[i + 1:i + 2]), None)
                if nx is not None and (nx['a'], 0) in seen: loop = (seen[(nx['a'], 0)], T)
            if depth == 0: seen.setdefault((e['a'], 0), T)
            continue
        if depth == 0: seen.setdefault((e['a'], 0), T)
        L = e['ln'] or 0; P.append((T, e['t']))
        if k == 'n': cur = dict(e, T=T, L=L, G=gate(L, e['gt'])); N.append(cur)
        elif k == 't' and cur is not None: cur['G'] = T - cur['T'] + gate(L, e['gt']); cur['L'] += L; e.get('slide') and cur.setdefault('sl2', []).append((T - cur['T'], e['slide']))
        else: cur = None
        T += L
    return N, P, loop, T


def gate(L, g):
    if g is None: return L
    return L if g >= LEGATO else max(1, L * g * 2 // 256)


def one(s):
    R = [voice(E) for E in s['V']]; C = {}
    for v, (N, P, lp, T) in enumerate(R):
        if len(P) < 3 or not N: continue
        q = np.array(P); u = np.unique(q[:, 0], return_index=True)[1]; C[v] = q[u]
    if not C: return None
    def to(c, t):                                    # seconds -> ticks of clock c
        a, b = c[:, 1], c[:, 0]; y = np.interp(t, a, b); k = min(len(c) - 1, 8)
        r0 = (b[k] - b[0]) / max(1e-6, a[k] - a[0]); r1 = (b[-1] - b[-1 - k]) / max(1e-6, a[-1] - a[-1 - k]); return np.where(t < a[0], b[0] + (t - a[0]) * r0, np.where(t > a[-1], b[-1] + (t - a[-1]) * r1, y))
    def off(c, p):
        d = to(c, p[:, 1]) - p[:, 0]; w = np.ones(len(d)); m = float(np.median(d)); return m, float(np.mean(np.abs(d - m) < 1.6))
    best = max(C, key=lambda r: (sum(len(R[v][0]) ** .5 * (off(C[r], C[v])[1] > .9) for v in C), len(R[r][0]))); ref = C[best]; z0 = min(float(to(ref, np.array([C[v][0, 1]]))[0]) for v in C); out = []; own = []; loops = []
    for v, (N, P, lp, T) in enumerate(R):
        if v not in C: out.append([]); continue
        m, ok = off(ref, C[v]); o = []
        if ok > .9:
            m = int(round(m))
            for n in N: o.append(dict(n, T=n['T'] + m, v=v))
            if lp: loops.append((lp[0] + m, lp[1] + m, v))
        else:
            own.append(v); f = lambda t: float(np.interp(t, C[v][:, 0], to(ref, C[v][:, 1]))) if t <= C[v][-1, 0] else float(to(ref, C[v][-1:, 1])[0]) + t - C[v][-1, 0]
            for n in N: a, b = f(n['T']), f(n['T'] + n['L']); k = (b - a) / max(1, n['L']); o.append(dict(n, T=round(a), L=max(1, round(b) - round(a)), G=max(1, round(n['G'] * k)), v=v))
            if lp: loops.append((round(f(lp[0])), round(f(lp[1])), v))
        out.append(o)
    rate = []; X = ref
    for i in range(0, len(X) - 1, 4):
        j = min(len(X) - 1, i + 8)
        if X[j, 1] > X[i, 1] + .05: rate.append((float(X[i, 0]), float((X[j, 0] - X[i, 0]) / (X[j, 1] - X[i, 1]))))
    return dict(V=out, own=own, loops=loops, rate=rate, end=max([n['T'] + n['L'] for o in out for n in o if n['L'] < 250] or [0]), first=min([n['T'] for o in out for n in o] or [0]))


if __name__ == '__main__':
    import sys, pickle
    for i in sys.argv[2:]:
        for j, s in enumerate(pickle.load(open('%s/%s.pkl' % (sys.argv[1], i), 'rb'))):
            if 'V' not in s: continue
            c = one(s)
            if c is None: print(i, j, 'empty'); continue
            L = collections.Counter((b - a) for a, b, v in c['loops']); r = [x for _, x in c['rate']]; print(i, j, s['f'].split('/')[-1][:30], 'first', c['first'], 'end', c['end'], 'own clock', c['own'], 'loops', [(a, b) for a, b, v in c['loops']], 'rate %.1f (%.1f-%.1f)' % (np.median(r), min(r), max(r)) if r else '')

#!/usr/bin/env python3
"""habits.py: what the reference songs have in common, over all games and songs, as plain numbers -> $KON/habits.json.

Read from every four bars of every song (block.Block says which voice does what):
  db      loudness of each job against the tune's, in dB (25, 50, 75 % marks)        pan    how far from the middle it stands (0-20), and how often it is in the middle
  echo    distance of a voice that echoes the tune, in ms and in ticks (48 a quarter), and its level      inner   share of tunes that echo themselves in their own rests, with distance and level
  vib     share of notes of a beat and more with vibrato, and the usual settings      eon    share of notes sent to the echo of the sound chip      gate   length of a note against the time to the next one
  free    what a voice does that has nothing of its own: how often the tune has an echo voice, a double, a parallel one"""
import collections, json, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import block, kon, world
from kon import PITCH
DB = 127 * 6.02 / 12.5                                                          # dB from no to full volume on the driver's curve


def adsr(x): return tuple(b if a is None else a for a, b in zip(x['n']['env'] or (None, None), x['snd']['rec'][3:5]))
def pitch(x): return x['n']['pitch'] + x['snd']['tune'] - PITCH
def loud(G, x):
    """level of a note in dB (its loudest 60 ms at full volume, and the volume it has)"""
    return G.V.loud(x['h'], round(pitch(x)), adsr(x)) + DB * (x['lev'] - 1)
def pan(x): p = x['n']['pan'] if isinstance(x['n']['pan'], int) else x['snd']['rec'][5]; return (p & 63) - 20
def eon(x): e = x['n']['echo']; return int(e == 1 or isinstance(e, tuple) and bool(e[1]))


def one(i):
    W = world.World((i,)); G = W.G[i]; O = []
    for m in W.M.values():
        for b in range(0, max(1, m.nb - 3), 4):
            B = block.Block(m, b, min(4, m.nb)); ms = m.fq * 1000 / 48
            if B.lead is None: continue
            L = [x for x in B.v[B.lead] if not B.soft(B.lead, x)]; ref = np.median([loud(G, x) for x in L]); d = dict(nv=len(B.v), nd=len(B.dr), both=len(set(B.v) & set(B.dr)), mono=m.mvol, job=[], dr=[], m=(i, m.n))
            for s, v in B.v.items():
                main = [x for x in v if not B.soft(s, x)]; soft = [x for x in v if B.soft(s, x)]; j, off = ('lead', 0) if s == B.lead else B.job[s]; w = sorted(main, key=lambda x: x['t']); gt = [(x['e'] - x['t']) / (y['t'] - x['t']) for x, y in zip(w, w[1:]) if 0 < y['t'] - x['t'] <= 48]; lg = [x for x in main if x['e'] - x['t'] >= 44]; q = dict(j=j, off=off, ms=off * ms, db=float(np.median([loud(G, x) for x in main]) - ref), key=float(np.median([x['key'] for x in main])), pan=float(np.median([pan(x) for x in main])), eon=float(np.mean([eon(x) for x in main])), gate=float(np.median(gt)) if gt else None, n=len(main), lg=len(lg), vib=sum(bool(x['n']['vib'] and x['n']['vib'][2]) for x in lg), vibs=[tuple(x['n']['vib']) for x in lg if x['n']['vib'] and x['n']['vib'][2]][:3], same=float(np.mean([x['h'] in {y['h'] for y in L} for x in main])), det=float(np.median([x['n']['det'] or 0 for x in main])))
                if len(soft) >= .15 * len(v):
                    c = collections.Counter(int(round(y['t'] - x['t'])) for y in soft for x in main if 5 <= y['t'] - x['t'] <= 120 and x['key'] == y['key'])
                    if c: q['in'] = (c.most_common(1)[0][0], c.most_common(1)[0][0] * ms, float(np.median([loud(G, y) for y in soft]) - np.median([loud(G, x) for x in main])))
                d['job'].append(q)
            for k in 'KSTHCP':
                v = [x for w in B.dr.values() for x in w if x['drum'] == k]
                if v: d['dr'].append(dict(k=k, db=float(np.median([loud(G, x) for x in v]) - ref), pan=float(np.median([pan(x) for x in v])), wide=float(np.ptp([pan(x) for x in v])), n=len(v), eon=float(np.mean([eon(x) for x in v]))))
            O.append(d)
    return O


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import habits
    with ProcessPoolExecutor(4) as e: R = [x for r in e.map(habits.one, world.MAIN + world.OTHER) for x in r]
    N = collections.Counter(d['m'] for d in R); wt = lambda d: 1 / N[d['m']]                       # every song counts the same
    def marks(v, w, p=(25, 50, 75)): v, w = np.array(v, float), np.array(w, float); o = v.argsort(); c = np.cumsum(w[o]) / w.sum(); return [round(float(v[o][min(len(v) - 1, np.searchsorted(c, q / 100))]), 2) for q in p]
    O = dict(songs=len(N), passages=len(R), job={}, drum={})
    J = collections.defaultdict(list); [J[q['j']].append((q, wt(d))) for d in R for q in d['job']]
    for j, v in J.items():
        q = [x for x, _ in v]; w = [x for _, x in v]; f = lambda k: marks([x[k] for x in q], w); g = [(x['gate'], y) for x, y in v if x['gate']]; lg = sum(x['lg'] * y for x, y in v); c = collections.Counter(); [c.update({tuple(z): y}) for x, y in v for z in x['vibs']]
        O['job'][j] = dict(n=len(v), db=f('db'), key=f('key'), pan=marks([abs(x['pan']) for x in q], w), mid=round(float(np.average([abs(x['pan']) <= 1 for x in q], weights=w)), 2), eon=round(float(np.average([x['eon'] for x in q], weights=w)), 2), gate=marks(*zip(*g)) if g else None, vib=round(sum(x['vib'] * y for x, y in v) / max(1e-9, lg), 2), vibs=[(list(a), round(b / sum(c.values()), 2)) for a, b in c.most_common(6)], same=round(float(np.average([x['same'] for x in q], weights=w)), 2), inner=round(float(np.average(['in' in x for x in q], weights=w)), 2), inner_ms=marks(*zip(*[(x['in'][1], y) for x, y in v if 'in' in x])) if any('in' in x for x in q) else None, inner_db=marks(*zip(*[(x['in'][2], y) for x, y in v if 'in' in x])) if any('in' in x for x in q) else None, inner_t=collections.Counter(x['in'][0] for x in q if 'in' in x).most_common(5))
        if j in ('echo', 'double', 'par'): O['job'][j].update(ms=f('ms'), off=[(a, round(b, 2)) for a, b in sorted(((a, sum(y for x, y in v if x['off'] == a) / sum(w)) for a in {x['off'] for x in q}), key=lambda z: -z[1])[:8]], det=collections.Counter(round(x['det'], 2) for x in q).most_common(6))
    D = collections.defaultdict(list); [D[q['k']].append((q, wt(d))) for d in R for q in d['dr']]
    for k, v in D.items(): q = [x for x, _ in v]; w = [x for _, x in v]; O['drum'][k] = dict(n=len(v), db=marks([x['db'] for x in q], w), pan=marks([x['pan'] for x in q], w), wide=marks([x['wide'] for x in q], w), eon=round(float(np.average([x['eon'] for x in q], weights=w)), 2))
    nv = collections.Counter(d['nv'] for d in R); O['voices'] = {str(k): round(v / len(R), 2) for k, v in sorted(nv.items())}; O['drum_voices'] = {str(k): round(v / len(R), 2) for k, v in sorted(collections.Counter(d['nd'] for d in R).items())}; O['shared'] = round(float(np.mean([d['both'] > 0 for d in R])), 2)
    O['has'] = {j: round(float(np.average([any(q['j'] == j for q in d['job']) for d in R], weights=[wt(d) for d in R])), 2) for j in J}; json.dump(O, open(kon.W + '/habits.json', 'w'), indent=1)
    for a in ('job', 'drum'): [print(a, k, v) for k, v in O[a].items()]
    print({k: v for k, v in O.items() if k not in ('job', 'drum')})

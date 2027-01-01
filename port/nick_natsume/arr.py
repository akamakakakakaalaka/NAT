#!/usr/bin/env python3
"""Who does what in a few bars of a song of the Natsume GBA driver: which voice has the tune, and what every other voice is there for.

  Block(song, bar, n)   .lead the voice with the tune, .job of every other voice: echo (at which distance), double, par (a second line in parallel), bass, arp, pad, stab, own
  cut, low, feel, warp  one voice without overlaps, the lower line of a part, how a song divides the quarter, a time moved to another division

sounds.py counts with it what every sound is used for, and how loud each job is beside the tune. Time: ticks, 48 a quarter. Nothing from any game is stored in this file."""
import collections, bisect, re
import numpy as np
import music as M, sound
from ds import top
PSG = (36, 95)


def lev(st): return st['level'] if st is not None else 0
def cut(v):
    """one voice: every note ends where the next one starts"""
    v = sorted(v, key=lambda x: x['t']); o = []
    for x in v:
        if o and x['t'] - o[-1]['t'] < 1: continue
        if o: o[-1]['e'] = min(o[-1]['e'], x['t'])
        o.append(x)
    return o


def feel(v):
    """how the quarter is divided: 's8' swung eighths, 's16' swung sixteenths, 'st' straight. v: start times in ticks"""
    c = collections.Counter(int(round((t % 48) / 4)) % 12 * 4 for t in v); n = max(1, sum(c.values())); st, tr, sw, h = c[12] + c[36], c[16] + c[32], c[16] + c[40], c[24]
    if tr > .12 * n and tr > 1.5 * (st + h) or (c[32] > .1 * n and c[32] > 2 * (c[36] + h)): return 's8'
    return 's16' if sw > .1 * n and sw > 1.8 * st else 'st'
WARP = {('st', 's16'): ((12, 16), (24, 24), (36, 40)), ('s16', 'st'): ((16, 12), (24, 24), (40, 36)), ('st', 's8'): ((12, 16), (24, 32), (36, 40)), ('s8', 'st'): ((16, 12), (32, 24), (40, 36)), ('s16', 's8'): ((16, 16), (24, 32), (40, 40)), ('s8', 's16'): ((16, 16), (32, 24), (40, 40))}
def warp(t, w):
    """a time moved from one division of the quarter to another"""
    if not w: return t
    q = t % 48; a = ((0, 0),) + w + ((48, 48),); i = next(i for i in range(len(a) - 1) if a[i][0] <= q < a[i + 1][0]); (x0, y0), (x1, y1) = a[i], a[i + 1]; return t - q + y0 + (q - x0) * (y1 - y0) / (x1 - x0)


class Block:
    """n bars of a model song from bar b (0-based): notes of each slot with times from the block's start, and the job of each pitched voice"""
    def __init__(self, m, b, n, lead=None, to=None):
        if lead is None and not hasattr(m, 'usual'): m.usual = None; c = collections.Counter(Block(m, a, 4).lead for a in range(0, max(1, m.nb - 3), 4)); c.pop(None, None); m.usual = {k: v / sum(c.values()) for k, v in c.items()}
        self.m, self.b, self.n = m, b, n; bt = m.bt; W = None
        if to:
            if not hasattr(m, 'feel'): m.feel = feel([x['t'] for v in m.v.values() for x in v])
            W = WARP.get((m.feel, to))
        self.v = {}; self.dr = {3: [], 9: []}
        for s, v in m.v.items():
            for x in v:
                for k in range(n):
                    a = (b + k) % m.nb if b + k >= m.nb else b + k
                    if a * bt - 3 <= x['t'] < (a + 1) * bt - 3:
                        y = dict(x, t=max(0, x['t'] - a * bt) + k * bt, m=x['t'], g=m.game); y['e'] = y['t'] + x['e'] - x['t']; y['t'], y['e'] = warp(y['t'], W), warp(y['e'], W); (self.dr[s] if x['drum'] or s == 3 else self.v.setdefault(s, [])).append(y)
        self.v = {s: v for s, v in self.v.items() if v}; self.med = {s: float(np.median([x['key'] for x in v])) for s, v in self.v.items()}; low = min(self.med.values(), default=0)
        self.sc = {s: self.leads(s) for s in self.v}; self.sc = {s: x + (.45 * (m.usual or {}).get(s, 0) if lead is None else 0) for s, x in self.sc.items()}; best = max(self.sc, key=self.sc.get, default=None); self.lead = lead if lead is not None else best if best is not None and self.sc[best] > .6 else None; self.job = {}
        for s in self.v:
            if s != self.lead: self.job[s] = self.jobof(s, low)

    def leads(self, s):
        """how much voice s sounds like the tune"""
        v = [x for x in self.v[s] if not self.soft(s, x)]
        if len(v) < 2: return -1.
        p = np.array([x['key'] for x in v]); t = np.array([x['t'] for x in v]); gap = np.diff(t); L = np.mean([lev(x['st']) if s < 8 else 15 if lev(x['st']) > 7 else 12 for x in v]) / 15; g = gap[gap > 0]; kinds = len(set((p % 12).tolist())); q = 1.1 * L * (1.25 if s in (8, 9) else 1.); q += .6 * min(1, max(0, (np.median(p) - 50) / 20)) - max(0, np.median(p) - 90) * .05
        q += .4 * np.mean(np.abs(np.diff(p)) <= 4) + .5 * min(1, kinds / 5) - 1.6 * max(0, np.mean(np.diff(p) == 0) - .3) + .35 * min(1, len(set(np.round(g / 6).tolist())) / 4)
        if np.median(p) < 52 and np.median(p) <= min(self.med.values()) + 1: q -= 2.
        if len(g) and np.median(g) <= 26 and np.std(g) < 4 and len(v) >= 8 * self.n: q -= .8                # an even run: a figure
        if len(v) < 1.5 * self.n: q -= .5
        return q
    def soft(self, s, x):
        """an echo note inside the voice itself: much softer than the voice's usual level"""
        u = self.__dict__.setdefault('use', {})
        if s not in u: c = collections.Counter(); [c.update({lev(y['st']): min(96, y['e'] - y['t'])}) for y in self.v[s]]; top = max(c); u[s] = max((l for l in c if c[l] >= .18 * sum(c.values())), default=top)
        return lev(x['st']) <= u[s] - 3

    def jobof(self, s, low):
        A = self.v[s]; n = len(A)
        if self.lead is not None:
            L = self.v[self.lead]; on = {}; [on.setdefault(round(x['t'] / 3), x) for x in L]; near = lambda t: next((on[q] for q in (round(t / 3), round(t / 3) - 1, round(t / 3) + 1) if q in on), None)
            hit = [(x, near(x['t'])) for x in A]; same = [(x, y) for x, y in hit if y]; ts = [x['t'] for x in L]
            un = [(x, y) for x, y in same if (x['key'] - y['key']) % 12 == 0]
            if len(un) >= .7 * n and n >= 2: return 'double', int(np.median([x['key'] - y['key'] for x, y in un]))
            c = collections.Counter()
            for x in A:
                for k in range(bisect.bisect_left(ts, x['t'] - 100), bisect.bisect_left(ts, x['t'] - 4)):
                    if (L[k]['key'] - x['key']) % 12 == 0: c[int(round((x['t'] - L[k]['t']) / 3)) * 3] += 1
            if c and n >= 4:
                d, h = c.most_common(1)[0]
                if h >= .66 * n and len({x['key'] for x in L}) >= 3 and self.med[s] > 50 and lev(A[n // 2]['st']) <= lev(L[len(L) // 2]['st']) + (8 if self.lead in (8, 9) else 0): return 'echo', d
            iv = np.array([x['key'] - y['key'] for x, y in same])
            if len(same) >= .72 * n and len(same) >= .6 * sum(not self.soft(self.lead, x) for x in L) and n >= 3 and self.med[s] > 48 and np.std(iv) <= 2.6 and np.mean(np.diff([y['key'] for _, y in same]) == 0) < .6: return 'par', int(np.clip(np.median(iv), -16, 16))
        p = np.array([x['key'] for x in A]); g = np.diff([x['t'] for x in A]); ln = np.array([x['e'] - x['t'] for x in A])
        if self.med[s] <= low + .5 and self.med[s] < 56: return 'bass', 0
        if n >= 5 * self.n and len(set(p.tolist())) >= 3 and np.median(g) <= 25 and np.mean(np.diff(p) == 0) < .4: return 'arp', 0
        if np.median(ln) >= 84: return 'pad', 0
        return ('stab', 0) if n > 1 and np.mean(np.diff(p) == 0) >= .4 else ('own', 0)

    def text(self): return ' '.join('%d%s' % (s, '=LEAD' if s == self.lead else ':%s%s' % (j[0], '%+d' % j[1] if j[1] else '')) for s, j in sorted({**self.job, **({self.lead: ('', 0)} if self.lead is not None else {})}.items())) + ' dr%d/%d' % (len(self.dr[9]) / self.n, len(self.dr[3]) / self.n)


def low(v, tol=3):
    """the lower line of a part"""
    d = {}
    for x in sorted(v, key=lambda x: x['t']):
        k = next((q for q in d if abs(q - x['t']) <= tol), x['t'])
        if k not in d or x['key'] < d[k]['key']: d[k] = dict(x, t=k)
    o = [d[k] for k in sorted(d)]
    for a, b in zip(o, o[1:]): a['e'] = min(a['e'], b['t'])
    return o

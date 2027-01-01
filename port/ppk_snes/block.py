#!/usr/bin/env python3
"""Who does what in a few bars of a song for Konami's SNES driver: the eyes of habits.py and shelf.py.

  Block(model, bar, n)       what every voice does in n bars: who leads, who echoes it at which distance, who doubles it, who moves in parallel, who has a figure of its own, who drums
Any of the eight voices can do any of these jobs, and a voice can play drums and notes by turns: that is how the games do it.
Time: 48 ticks a quarter here, 24 in the driver. Nothing from any game is stored in this file. Derived from port/nick_natsume/arr.py."""
import collections, bisect, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'nick_natsume')]
import music as M, sound
from ds import top
import importlib.util
_s = importlib.util.spec_from_file_location('nick_arr', os.path.join(os.path.dirname(H), 'nick_natsume', 'arr.py')); N = importlib.util.module_from_spec(_s); _s.loader.exec_module(N)
cut, feel, warp, WARP, low = N.cut, N.feel, N.warp, N.WARP, N.low
from kon import PITCH
SOFT = .10                                     # an echo inside a voice is this much softer (the driver's volume scale, 127 steps = 1, about 6 dB an eighth)
TOP = 23.9                                     # a sample can go two octaves up, no further


def snd(x): return (x['h'], x['snd']['rec'][3:5], x['snd']['rec'][1:3])


class Block:
    """n bars of a model song from bar b (0-based): notes of each voice with times from the block's start, and the job of each pitched voice"""
    def __init__(self, m, b, n, lead=None, to=None):
        if lead is None and not hasattr(m, 'usual'): m.usual = None; c = collections.Counter(Block(m, a, 4).lead for a in range(0, max(1, m.nb - 3), 4)); c.pop(None, None); m.usual = {k: v / sum(c.values()) for k, v in c.items()}
        self.m, self.b, self.n = m, b, n; bt = m.bt; W = None
        if to:
            if not hasattr(m, 'feel'): m.feel = feel([x['t'] for v in m.v.values() for x in v])
            W = WARP.get((m.feel, to))
        self.v = {}; self.dr = {}
        if not hasattr(m, 'bars'):
            m.bars = collections.defaultdict(list); [m.bars[int((x['t'] + 3) // bt)].append((s, x)) for s, v in m.v.items() for x in v]
        for k in range(n):
            a = b + k
            if a >= m.nb: a = a % m.nb if m.loop is None or m.nb - m.loop <= 0 else m.loop + (a - m.loop) % (m.nb - m.loop)
            for s, x in m.bars.get(a, ()): y = dict(x, t=max(0, x['t'] - a * bt) + k * bt, m=x['t'], g=m.game); y['e'] = y['t'] + x['e'] - x['t']; y['t'], y['e'] = warp(y['t'], W), warp(y['e'], W); (self.dr if x['drum'] else self.v).setdefault(s, []).append(y)
        self.fx = {s: self.v.pop(s) for s in [s for s, v in self.v.items() if all(x['h'][:6] in FX for x in v)]}
        for s, v in self.v.items(): self.v[s] = [x for x in v if x['h'][:6] not in FX]
        self.med = {s: float(np.median([x['key'] for x in v])) for s, v in self.v.items()}; lo = min(self.med.values(), default=0); self.low = lo
        self.sc = {s: self.leads(s) for s in self.v}; self.sc = {s: x + (.45 * (m.usual or {}).get(s, 0) if lead is None else 0) for s, x in self.sc.items()}; best = max(self.sc, key=self.sc.get, default=None); self.lead = lead if lead is not None else best if best is not None and self.sc[best] > .6 else None; self.job = {}
        for s in self.v:
            if s != self.lead: self.job[s] = self.jobof(s, lo)

    def leads(self, s):
        """how much voice s sounds like the tune"""
        v = [x for x in self.v[s] if not self.soft(s, x)]
        if len(v) < 2: return -1.
        p = np.array([x['key'] for x in v]); t = np.array([x['t'] for x in v]); gap = np.diff(t); L = np.mean([x['lev'] for x in v]); g = gap[gap > 0]; kinds = len(set((p % 12).tolist())); q = 1.5 * L + .6 * min(1, max(0, (np.median(p) - 50) / 20)) - max(0, np.median(p) - 92) * .05
        q += .4 * np.mean(np.abs(np.diff(p)) <= 4) + .5 * min(1, kinds / 5) - 1.6 * max(0, np.mean(np.diff(p) == 0) - .3) + .35 * min(1, len(set(np.round(g / 6).tolist())) / 4)
        pan = np.median([abs((x['n']['pan'] if isinstance(x['n']['pan'], int) else x['snd']['rec'][5]) - 20) for x in v]); q -= .03 * min(10, max(0, pan - 2))      # the tune sits in the middle more often than not
        if np.median(p) < 52 and np.median(p) <= min(self.med.values()) + 1: q -= 2.
        if len(g) and np.median(g) <= 26 and np.std(g) < 4 and len(v) >= 8 * self.n: q -= .8                # an even run: a figure
        if len(v) < 1.5 * self.n: q -= .5
        return q
    def soft(self, s, x):
        """an echo note inside the voice itself: much softer than the voice's usual level"""
        u = self.__dict__.setdefault('use', {})
        if s not in u: c = collections.Counter(); [c.update({round(y['lev'] * 20): min(96, y['e'] - y['t'])}) for y in self.v[s]]; u[s] = max((l for l in c if c[l] >= .18 * sum(c.values())), default=max(c)) / 20
        return x['lev'] <= u[s] - SOFT - .025

    def jobof(self, s, low):
        A = self.v[s]; n = len(A)
        if self.lead is not None:
            L = self.v[self.lead]; on = {}; [on.setdefault(round(x['t'] / 3), x) for x in L]; near = lambda t: next((on[q] for q in (round(t / 3), round(t / 3) - 1, round(t / 3) + 1) if q in on), None)
            hit = [(x, near(x['t'])) for x in A]; same = [(x, y) for x, y in hit if y]; ts = [x['t'] for x in L]; un = [(x, y) for x, y in same if (x['key'] - y['key']) % 12 == 0]
            if len(un) >= .7 * n and n >= 2: return 'double', int(np.median([x['key'] - y['key'] for x, y in un]))
            c = collections.Counter()
            for x in A:
                for k in range(bisect.bisect_left(ts, x['t'] - 100), bisect.bisect_left(ts, x['t'] - 4)):
                    if (L[k]['key'] - x['key']) % 12 == 0: c[int(round((x['t'] - L[k]['t']) / 2)) * 2] += 1
            if c and n >= 4:
                d, h = c.most_common(1)[0]
                if h >= .66 * n and len({x['key'] for x in L}) >= 3 and self.med[s] > 50 and np.median([x['lev'] for x in A]) <= np.median([x['lev'] for x in L]) + .04: return 'echo', d
            iv = np.array([x['key'] - y['key'] for x, y in same])
            if len(same) >= .72 * n and len(same) >= .6 * sum(not self.soft(self.lead, x) for x in L) and n >= 3 and self.med[s] > 48 and np.std(iv) <= 2.6 and np.mean(np.diff([y['key'] for _, y in same]) == 0) < .6: return 'par', int(np.clip(np.median(iv), -16, 16))
        p = np.array([x['key'] for x in A]); g = np.diff([x['t'] for x in A]); ln = np.array([x['e'] - x['t'] for x in A])
        if self.med[s] <= low + .5 and self.med[s] < 56: return 'bass', 0
        if n >= 5 * self.n and len(set(p.tolist())) >= 3 and np.median(g) <= 25 and np.mean(np.diff(p) == 0) < .4: return 'arp', 0
        if np.median(ln) >= 84: return 'pad', 0
        return ('stab', 0) if n > 1 and np.mean(np.diff(p) == 0) >= .4 else ('own', 0)
    def text(self): return ' '.join('%d%s' % (s, '=LEAD' if s == self.lead else ':%s%s' % (j[0], '%+d' % j[1] if j[1] else '')) for s, j in sorted({**self.job, **({self.lead: ('', 0)} if self.lead is not None else {})}.items())) + ' dr ' + ' '.join('%d:%d' % (s, len(v) / self.n) for s, v in sorted(self.dr.items()))


# sounds that are always played at one or two keys and are no instruments (ball, crowd, effects): left out of the arrangements
FX = set('08c159 881acd ad33aa 192d89 832f1f 4d48ee a1d26e ce0256 dabcf3 426842 25d2cb 5d3617 24e6b1 768972 573016 8be9cd ea6c78 bd7724'.split())


def dkey(x): e = x['n']['env'] or (None, None); return x['h'], int(round(x['n']['pitch'] + x['snd']['tune'])), e

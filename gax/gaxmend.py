#!/usr/bin/env python3
"""Repair the samples of optimised GSF sets.

A GSF optimiser blanks (writes 0 to) every ROM byte the emulator never read. On a high note the GAX mixer steps over
bytes, so single bytes inside a sample are blank too, and so is all that lies past the longest note. The GSF still sounds
right, because the mixer steps over the same bytes again. Anything else that plays the sample reads them: as full-scale
spikes, since GAX 3 samples are unsigned and 0 is the lowest level, or as drops to the middle line in signed ones.

mend(songs, rom, pool) fills them: with the real bytes when the same recording is whole in another set (pool), otherwise
from the bytes around them. What is blank up to the end of a sample is cut off.
"""
import collections
import numpy as np

SHORT = 24                                                  # longest blank that is bridged from its neighbours
TAIL = 48                                   # zeros between the last read byte and a loop's end that count as sound, not as a blank


def optimised(rom):
    """a library in which nearly everything is blank"""
    return bool(rom) and float((np.frombuffer(bytes(rom.b), np.uint8) == 0).mean()) > .8


def runs(m):
    d = np.diff(np.concatenate([[0], m.view(np.int8), [0]])); a = np.nonzero(d == 1)[0]; return a, np.nonzero(d == -1)[0] - a


def known(D, signed):
    """which bytes of a sample were read. Real runs of the lowest level (clipping) are kept."""
    z = 0 if signed else -128; m = D == z
    if signed: return ~m                                    # a real 0 is put back by the fill, as it lies between its neighbours
    x = D.astype(int); k = ~m
    for a, n in zip(*runs(m)):
        e = a + n; near = [x[i] < -88 for i in (a - 1, e) if 0 <= i < len(x)]
        if a and e < len(x) and all(near) and n < 100: k[a:e] = True
    return k


class Pool:
    """samples of other sets, to look recordings up in"""
    def __init__(p): p.items = []; p.at = collections.defaultdict(list); p.have = set()

    def add(p, D, k, src):
        h = (len(D), hash(D.tobytes()))
        if h in p.have or k.sum() < 64: return
        p.have.add(h); p.items.append((D, k, src)); p.at[len(D)].append(len(p.items) - 1)

    def fill(p, D, k):
        """-> (sample, known, sources): bytes taken over from every copy that agrees with all known bytes"""
        D, k = D.copy(), k.copy(); src = []
        for whole in (True, False):                         # full copies first
            for i in p.at[len(D)]:
                E, q, s = p.items[i]
                if k.all(): return D, k, src
                if q.all() != whole: continue
                both = k & q; n = int(both.sum())
                if n < 48 or n < .5 * min(k.sum(), q.sum()) or np.ptp(D[both].astype(int)) < 20 or not (D[both] == E[both]).all(): continue
                new = q & ~k
                if new.any(): D[new] = E[new]; k |= q; src.append(s)
        return D, k, src


def bridge(D, k):
    """short blanks from the bytes around them; longer ones fade to silence and back -> (sample, long blanks inside)"""
    if k.all() or not k.any(): return D, 0
    from scipy.interpolate import CubicSpline, PchipInterpolator
    x = D.astype(float); i = np.nonzero(k)[0]; u = np.nonzero(~k)[0]; f = CubicSpline(i, x[i]) if len(i) > 3 else None
    y = x.copy(); lin = PchipInterpolator(i, x[i], extrapolate=False)(u) if len(i) > 1 else np.zeros(len(u)); y[u] = np.nan_to_num(lin); far = 0
    for a, n in zip(*runs(~k)):
        e = a + n; l, r = x[a - 1] if a else 0, x[e] if e < len(x) else 0
        if n > SHORT:
            t = np.arange(1, n + 1); y[a:e] = l * np.clip(1 - t / 32, 0, 1) + r * np.clip(1 - (n + 1 - t) / 32, 0, 1); far += a > 0 and e < len(x)
        elif f is not None and n <= 2 and a and e < len(x):
            c = f(np.arange(a, e)); lo, hi = min(l, r), max(l, r); s = max(8, hi - lo); y[a:e] = np.clip(c, lo - s, hi + s)
    return np.clip(np.round(y), -128, 127).astype(np.int8), far


def envelope(e):
    """an envelope without its blank points. Those lie past the longest note, so what is left is what was heard, and it
    now ends in the last point, whose time is always read. A level that was not read follows from the slope before it."""
    pts = e['pts']; out = [pts[0]]; at = {0: 0}
    for i, (x, sl, y) in enumerate(pts[1:], 1):
        if (x, sl, y) == (0, 0, 0): at[i] = len(out) - 1; continue
        x0, _, y0 = out[-1]
        if not y and x > x0 and (sl or i < len(pts) - 1): y = max(0, min(255, y0 + (sl * (x - x0) >> 8)))
        out.append((x, int(round((y - y0) * 256 / (x - x0))) if x > x0 else sl, y)); at[i] = len(out) - 1
    return dict(sus=at.get(e['sus'], 255), loop=tuple(at.get(v, 255) for v in e['loop']) if e['loop'][0] in at and e['loop'][1] in at else (255, 255), pts=out)


def mend(songs, rom, pool=None):
    """repairs the slots of a set's songs in place -> [dict(id, len, blank, donor, rest, cut)] for the samples it changed"""
    whole = not optimised(rom); done = {}; log = []; own = None
    if any(s.get('opt') for s in songs):                    # a set of single files: what one song did not read, another may have
        own = Pool()
        for s in songs:
            for ins in s['inst'].values():
                for sl in ins['slots']:
                    if sl['data'] is not None: own.add(sl['data'], known(sl['data'], s['signed']), 'same set')
    for s in songs:
        if not s.get('opt', not whole): continue
        for ins in s['inst'].values():
            if ins['env'] and (0, 0, 0) in ins['env']['pts'][1:]: ins['env'] = envelope(ins['env'])
            for sl in ins['slots']:
                D = sl['data']
                if D is None or not len(D): continue
                key = (s['sset'], sl['id'], s['file'] if own else 0)
                if key not in done:
                    k0 = known(D, s['signed']); E, k, src = D, k0, []
                    for q in (own, pool):
                        if q: E, k, w = q.fill(E, k); src += w
                    end = int(np.nonzero(k)[0][-1]) + 1 if k.any() else len(D)
                    F, far = bridge(E[:end], k[:end]); done[key] = F
                    if (~k0).any(): log.append(dict(id=sl['id'], len=len(D), blank=int((~k0).sum()), inside=int((~k0[:end]).sum()), donor=int((k & ~k0).sum()),
                                                    rest=int((~k[:end]).sum()), cut=len(D) - end, far=int(far), src=src, song=s))
                F = done[key]; short = sl['le'] - len(F) if sl['le'] > sl['ls'] else 0
                if 0 < short <= TAIL and sl['le'] <= len(D): F = np.concatenate([F, D[len(F):sl['le']]])    # real zeros before the loop's end
                elif short > 2: sl['ls'] = sl['le'] = 0                                         # a loop no note ever got to
                sl['data'] = F
    return log


def collect(dirs):
    """a Pool of the samples of these sets, and of the whole sample tables of the libraries that are not optimised"""
    import gaxsong as G
    p = Pool()
    for d in dirs:
        r = G.load_set(d, probe=False, mend=False)
        if not r: continue
        R = r['rom']; opt = optimised(R); tabs = {}
        for s in r['songs'] + r['extra']:
            tabs[s['sset']] = s['signed']
            for x in s['inst'].values():
                for sl in x['slots']:
                    D = sl['data']
                    if D is not None and len(D) > 63: p.add(D, known(D, s['signed']) if s.get('opt', opt) else np.ones(len(D), bool), d)
        for t, signed in tabs.items() if R and not opt else []:
            for i in range(256):
                if not R.ok(t + 8 * i, 8): break
                a, m = R.u32(t + 8 * i), R.u32(t + 8 * i + 4)
                if i and not (R.ok(a) and 0 < m < 0x100000): break
                if R.ok(a, m) and 63 < m < 0x100000:
                    D = np.frombuffer(bytes(R.b[a - G.ROM:a - G.ROM + m]), np.uint8); p.add((D if signed else D ^ 128).view(np.int8), np.ones(m, bool), d)
    return p

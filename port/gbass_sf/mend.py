"""mend.py: the recordings of rips that blank every byte their songs never read (David Beckham Soccer, Godzilla, Karnaaj Rally, Rugrats, The Scorpion King)
The mixer steps over bytes on high notes, and a zero left there is a click. For every recording of such a rip, in this order:
  the same recording in another bank: it must hold the same bytes wherever both have one (other starts of up to 4 bytes are tried)
  a gap of up to 24 bytes is drawn from its neighbours (a cubic through two samples on either side); a longer one, or a blank tail, ends the recording there"""
import numpy as np


def gaps(x, quiet=2):
    """runs of zeros that cannot be the sound itself: next to samples that are not near zero, or 24 and longer"""
    z = np.concatenate([[0], (x == 0).astype(int), [0]]); d = np.diff(z); return [(int(a), int(b)) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)) if b - a >= 24 or max(abs(int(x[a - 1])) if a else 0, abs(int(x[b])) if b < len(x) else 0) > quiet]


def fill(x, g):
    y = x.astype(float).copy(); bad = np.zeros(len(x), bool)
    for a, b in g: bad[a:b] = True
    ok = np.flatnonzero(~bad)
    for a, b in g:
        i = np.searchsorted(ok, a); p = ok[max(0, i - 2):i + 2]; t = np.arange(a, b)
        if i == 0 or i >= len(ok): continue
        if len(p) == 4 and i >= 2: v = np.clip(np.polyval(np.polyfit(p - a, y[p], 3), t - a), y[p].min() - 12, y[p].max() + 12)
        else: v = np.interp(t, p, y[p])
        y[a:b] = v
    return np.clip(np.round(y), -128, 127).astype(np.int8)


def same(x, d, most=4):
    """the shift at which recording d holds the bytes of x, or None"""
    nz = np.flatnonzero(x != 0)
    for sh in sorted(range(-most, most + 1), key=abs):
        t = nz[(nz + sh >= 0) & (nz + sh < len(d))]
        if len(t) < max(40, .5 * min(len(nz), len(d))): continue
        e = d[t + sh]; both = e != 0
        if both.sum() >= 40 and (e[both] == x[t][both]).mean() > .995: return sh
    return None


def mend(A, whole):
    """A: {key: (loop start, end, signed bytes)}, whole: keys of banks with every byte -> {key: (loop start, end, bytes, 'whole', 'donor' or 'drawn')}"""
    O = {}
    for k, (ls, n, x) in A.items():
        if k in whole: O[k] = (ls, n, x, 'whole'); continue
        if np.count_nonzero(x) < 40: O[k] = (ls, n, x, 'empty'); continue
        y = x.copy(); D = [(j in whole, len(d), j, same(x, d)) for j, (_, _, d) in A.items() if j != k and len(d) >= 64]; D = sorted([q for q in D if q[3] is not None], key=lambda q: (not q[0], -q[1]))
        for _, _, j, sh in D: d = A[j][2]; i = np.arange(len(y)); w = (i + sh >= 0) & (i + sh < len(d)) & (y == 0); y[w] = d[(i + sh)[w]]
        g = [] if any(q[0] and q[1] + 8 >= len(x) for q in D) else gaps(y); cut = min([a for a, b in g if a > 0 and (b == len(y) and b - a > 4 or b - a > 24)] or [len(y)]); y = fill(y, [q for q in g if q[1] <= cut])[:cut]
        O[k] = (ls if ls is not None and cut >= len(x) - 8 else None, len(y), y, 'donor' if D else 'drawn')
    return O

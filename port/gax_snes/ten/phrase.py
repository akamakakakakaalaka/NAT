"""Recordings and macros that hold more than one note, written out as notes.

rec(q, u)  -> None (one note) or dict(kind='chord'|'riff'|'loop', ev=[(start s, length s, key, strength)], hits=[(start s, 'K'|'S'|'H', strength)])
              times and keys at the usual speed of the instrument (key heard = u['midi'])
macro(u, sl) -> None (plain) or list of (start tick, end tick or None, key offset to the note's own pitch or None, absolute key or None, strength, sample slot)
"""
import math, numpy as np
OVER = {12, 19, 24, 28, 31, 34, 36, 38, 40, 43}


def clean(bp):
    """notes heard -> without overtone ghosts, with split repeats joined"""
    L = sorted([list(x) for x in bp if x[3] > .3], key=lambda x: (x[2], x[0])); o = []
    for x in L:
        if o and o[-1][2] == x[2] and x[0] - o[-1][1] < .05 and x[4] < .5: o[-1][1] = max(o[-1][1], x[1]); o[-1][3] = max(o[-1][3], x[3]); continue
        o.append(x)
    r = []
    for x in o:
        g = False
        for y in o:
            if y is x: continue
            ov = min(x[1], y[1]) - max(x[0], y[0])
            if ov > .5 * (x[1] - x[0]) and int(round(x[2] - y[2])) in OVER and x[3] < y[3] * 1.15 + .02: g = True
        if not g: r.append(tuple(x))
    return sorted(r)


def rec(q, u):
    sec = q['sec']; P = clean(q['bp']); on = [x for x in q['on'] if x[1] > .2]; loop = q['loop']
    if sec < .2: return None
    P = [x for x in P if x[1] - x[0] > .045]; mx = max([x[3] for x in P], default=0); P = [x for x in P if x[3] > .55 * mx]
    # drum loop: several hits of clearly different colour, no steady pitch
    H = []
    for t, s, lo, mi, hi in on:
        k = 'K' if lo > .45 and lo > .8 * hi else 'S' if mi > .35 and hi > .25 else 'H' if hi > .2 and lo < .35 else None
        if k: H.append((t, k, s))
    gaps = [b[0] - a[0] for a, b in zip(H, H[1:])]
    if len(H) >= 3 and sec > .7 and u['clear'] < .72 and len({h[1] for h in H}) >= 2 and np.median(gaps) > .08: return dict(kind='loop', ev=[], hits=H, sec=sec)
    if u['clear'] < .3 and not P: return None
    # chord: notes that start together (within 60 ms) and last
    if P:
        t0 = min(x[0] for x in P); C = [x for x in P if x[0] < t0 + .09]; seq = [x for x in P if x[0] >= t0 + .09]; pcs = {x[2] % 12 for x in C}; big = [x for x in C if x[1] - x[0] > .3 * min(sec, 1.2)]
        later = sorted({x[2] for x in seq if min((abs(x[2] - c[2]) for c in C), default=9) > .5 and x[3] > .4})
        if len(P) >= 3 and len({x[2] for x in P}) >= 2 and len([x for x in later if (x - C[0][2]) % 12]) >= 1 and sec > .4:
            # several moments: a riff when the later notes begin with an attack of their own
            st = [x for x in P if x[0] >= t0 + .09 and (x[4] > .45)]
            if len(st) >= 2 or (len(st) == 1 and st[0][3] > .5): return dict(kind='riff', ev=[(x[0], x[1] - x[0], x[2], x[3]) for x in P], hits=[], sec=sec)
        if len({x[2] % 12 for x in big}) >= 2: return dict(kind='chord', ev=[(0., sec, x[2], x[3]) for x in big], hits=[], sec=sec)
        rep = [x for x in P if x[4] > .5]; at = [x for x in on if x[1] > .5 and max(x[2:]) > .35]
        if not loop and len(at) >= 3 and sec > .5 and len(rep) >= 3: return dict(kind='riff', ev=[(x[0], x[1] - x[0], x[2], x[3]) for x in rep], hits=[], sec=sec)
    return None


def macro(u, sl):
    S = u.get('steps')
    if not S: return None
    R = []                                                               # runs: start, end, pitch, slot, volume, restart
    for t, (s, p, v, new, snd, fx) in enumerate(S):
        if not snd or v <= 0:
            if R and R[-1][1] is None: R[-1][1] = t
            continue
        o = sl[s] if sl and s < len(sl) else None; q = p + o[0] if o and o[1] > .5 else None
        if R and R[-1][1] is None and not new and s == R[-1][3] and (q is None or R[-1][2] is None or abs(q - R[-1][2]) <= .7): R[-1][4] = max(R[-1][4], v); continue
        if R and R[-1][1] is None: R[-1][1] = t
        R.append([t, None, q, s, v, new, fx, p])
    return R or None

"""Does an instrument fit in with the others? Interval statistics between notes that sound together settle what the ear cannot
read off a recording: which semitone an instrument lies on when it is tuned half-way, and fundamentals that are a fifth off."""
import collections
import numpy as np
# how much more often than by chance an interval (upper minus lower note, mod 12) sounds between well-tuned instruments of the 127 games (natural log)
TABLE = [1.11, -0.99, -0.2, 0.11, 0.12, 0.13, -0.84, 0.52, -0.45, -0.28, -0.56, -1.17]


def pairs(songs, notes, pitch, ok=None, most=48):
    """pitch: {(set, ins): MIDI pitch minus GAX note, or None}; ok: instruments good enough to measure against
    -> {(set, ins): array (2, 48): intervals in quarter semitones, [0] while it is the upper note, [1] while it is the lower}"""
    H = collections.defaultdict(lambda: np.zeros((2, 48)))
    for s, q in zip(songs, notes):
        if not q: continue
        N = []
        for L in q['chans']:
            for v in L:
                k = (s['iset'], v['ins']); o = pitch.get(k)
                if o is None or not v['vol'] and not v['vols']: continue
                N.append((v['t0'], max(v['t0'] + 1, v['aud']), v['note'] + o, k))
        N.sort(key=lambda x: x[0]); live = []
        for a, z, p, k in N:
            live = [x for x in live if x[1] > a + 1][-most:]
            for a2, z2, p2, k2 in live:
                if k2 == k or min(z, z2) - a < 3: continue
                d = p - p2; j = int(round((abs(d) % 12) * 4)) % 48; w = min(1.0, (min(z, z2) - a) / 12)
                if ok is None or k2 in ok: H[k][0 if d >= 0 else 1, j] += w
                if ok is None or k in ok: H[k2][1 if d >= 0 else 0, j] += w
            live.append((a, z, p, k))
    return H


def fit(h, table, shifts=range(-6, 7)):
    """mean log likelihood of the intervals after moving the instrument by each shift (semitones, may be fractions) -> {shift: value}, weight"""
    n = h.sum(); out = {}
    if n <= 0: return {}, 0.0
    for r in shifts:
        k = int(round(r * 4)); g = np.roll(h[0], k), np.roll(h[1], -k); e = 0.0
        for q in g:
            w = q.reshape(12, 4); w = w + 0; c = w[:, 0] + np.roll(w[:, 3], 1) + np.roll(w[:, 2], 1) * .5 + w[:, 1] + w[:, 2] * .5      # nearest semitone
            e += float((c * table).sum())
        out[r] = e / n
    return out, n


def settle(songs, notes, x, clear, same=None, table=TABLE, wide=.3):
    """x: {(set, ins): MIDI key minus GAX note, exact}; clear: instruments whose pitch is certain. Whole semitones for all of them: the
    nearest one, and for instruments tuned about half-way between two keys the one that goes better with the well-tuned instruments of
    their songs. Half-way instruments of one song that are tuned alike go the same way, and where the songs say little, all instruments
    that use one recording (same: {(set, ins): recording}) do. -> {(set, ins): semitones}"""
    near = {k: int(round(v)) for k, v in x.items()}; half = [k for k in clear if k in x and abs(x[k] - near[k]) > wide]
    if not half: return near
    H = pairs(songs, notes, near, set(clear) - set(half)); lo = {k: int(np.floor(x[k])) for k in half}; vote = {}; top = {k: k for k in half}
    for k in half:
        q, n = fit(H[k], np.asarray(table), (lo[k] - near[k], lo[k] + 1 - near[k])) if k in H else ({}, 0); up = 60 * (x[k] - lo[k] - .5)
        if q and n > 8: up += (q[lo[k] + 1 - near[k]] - q[lo[k] - near[k]]) * min(n, 600)
        vote[k] = up
    def find(k):
        while top[k] != k: k = top[k]
        return k
    for s, q in zip(songs, notes):
        if not q: continue
        here = sorted({(s['iset'], v['ins']) for L in q['chans'] for v in L} & set(half))
        for a in here:
            for b in here:
                d = (x[a] - x[b]) % 1
                if a < b and min(d, 1 - d) < .13: top[find(a)] = find(b)
    G = collections.defaultdict(float)
    for k in half: G[find(k)] += vote[k]
    R = collections.defaultdict(float)
    for k in half: R[(same or {}).get(k, k), round((x[k] % 1) * 5)] += vote[k]
    for k in half: g = G[find(k)]; near[k] = lo[k] + ((g if abs(g) > 40 else R[(same or {}).get(k, k), round((x[k] % 1) * 5)]) > 0)
    return near

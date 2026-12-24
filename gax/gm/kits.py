"""Drum hits of a GAX game and the kits they are put in.

A hit is one drum sound the way the songs use it: at one pitch, with its slide and its length. Hits get the General MIDI key
of what they are; further pitches of a tom fill the tom row, further versions of other drums their twin key or a key outside
the General MIDI range. Songs whose drums do not get in each other's way share a kit."""
import os, sys, math, collections
import numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import gaxsim as M
import gax2xm as X
import render as R
FPS = M.FPS
TOMS = (41, 43, 45, 47, 48, 50); TOMHZ = {41: 78, 43: 92, 45: 108, 47: 128, 48: 150, 50: 180}
ROWS = [(TOMS, None), ((61, 60), None), ((64, 63), None), ((66, 65), None), ((68, 67), None), ((77, 76), None)]           # low to high
TWIN = {35: (36,), 36: (35,), 38: (40,), 40: (38,), 49: (57,), 57: (49,), 51: (59,), 59: (51,), 42: (44,), 44: (42,), 62: (63,), 78: (79,), 79: (78,), 80: (81,), 81: (80,), 86: (87,), 87: (86,), 71: (72,), 72: (71,), 73: (74,), 74: (73,)}
KIN = [(62, 63, 64, 60, 61, 66, 65), (60, 61, 62, 63, 64, 65, 66), (65, 66, 63, 64, 62, 60, 61), (69, 70, 82), (76, 77, 75), (67, 68), (49, 57, 55, 52), (86, 87)]      # keys of one family, for a further drum of a kind
EXTRA = list(range(88, 109)) + list(range(26, 11, -1)) + list(range(109, 128)) + list(range(11, -1, -1)) + [82, 83, 84, 85, 86, 87, 27, 28, 29, 30, 31, 32, 33, 34]
RING = {46, 49, 51, 52, 53, 55, 57, 59, 81}                                       # cymbals ring on in a kit


def natural(ins, note, cap=180):
    """ticks a hit lasts when nothing cuts it; cap when it would go on for ever"""
    lev = M.env_levels(ins['env'], cap); k = cap
    while k > 1 and lev[k - 1] < 2: k -= 1
    u = 0.0; last = 0
    for t, (s, pitch, vol, new, _, snd) in enumerate(X.simulate(ins, int(round(note * 32)), cap)):
        d = ins['slots'][s]
        if d['data'] is None: continue
        if new or t == 0: u = float(d['start'])
        if snd and vol and (d['le'] > d['ls'] or u < len(d['data'])): last = t + 1
        u += X.rate_of(pitch) / FPS
    return max(1, min(k, last))


def moves(v, stop):
    """slide and volume course of a voice while it sounds: (key, semitones per tick or None, volumes per tick or None)"""
    n = max(1, min(stop, v['aud']) - v['t0']); b = None; w = None; key = []
    B = [(t - v['t0'], x - v['note']) for t, x in v['bend'] if t - v['t0'] < n]
    if B and max(abs(x) for _, x in B) >= .3:
        b = np.zeros(n)
        for t, x in B: b[t:] = x
        key.append(('b', int(round(b[-1])), int(round(np.abs(b).max())), int(round(math.log2(max(1, np.argmax(np.abs(b - b[-1]) < .1)) + 1)))))
    V = [(t - v['t0'], x / max(1, v['vol'])) for t, x in v['vols'] if t - v['t0'] < n] if v['vol'] else []
    if V and (max(x for _, x in V) > 1.3 or min(x for _, x in V) < .7):
        w = np.ones(n)
        for t, x in V: w[t:] = x
        key.append(('v', int(round(w[-1] * 4)), int(round(math.log2(1 + np.argmax(np.abs(w - w[-1]) < .1))))))
    return tuple(key), b, w


def loud_of(u, note):
    """energy of an instrument's hit by the engine's rules"""
    return float(np.sqrt((R.play(u['ins'], note, 60, None, 22050) ** 2).sum()))


def collect(notes, songs, of, classes, at=None, skip=()):
    """skip: (song, (set, ins)) pairs that are played as melodic parts. of: {(set, ins): patch}; at: {(set, ins): {note: class}} for instruments that are different drums on different notes -> (hits, events per song). hit: dict(p, k, note, cls, n, songs, ticks, bend, vols, durs, rp); event: (t, hit key, volume 0-1, (set, ins))"""
    H = {}; EV = {}; nat = {}; rel = {}
    for si, (s, q) in enumerate(zip(songs, notes)):
        if not q: continue
        ev = []
        for L in q['chans']:
            for v in L:
                k = (s['iset'], v['ins']); p = of.get(k)
                if p is None or p.cls < 128 or not v['vol'] or (si, k) in skip: continue
                u = p_member(p, k); fixed = u['main'][2]; note = v['note'] if not fixed else u['med']; rp = round((u['main'][1] + (0 if fixed else note)) * 2) / 2
                stop = v['off'] if v['off'] is not None and u['ins']['env'] is None else v['end']; mk, b, w = moves(v, stop); nk = (k, round(note * 2)); 
                if nk not in nat: nat[nk] = natural(u['ins'], note)
                key = (id(p), rp, mk); h = H.get(key); cls = (at or {}).get(k, {}).get(int(v['note']), p.cls)
                if h is None: h = H[key] = dict(p=p, k=k, u=u, note=note, cls=cls, n=0, songs=collections.Counter(), bend=b, vols=w, durs=[], rp=rp, nat=nat[nk], best=-1, off=0)
                h['n'] += 1; h['songs'][si] += 1; h['durs'].append(v['aud'] - v['t0']); h['off'] += v['off'] is not None
                if (b is not None or w is not None) and v['aud'] - v['t0'] > h['best']: h.update(bend=b, vols=w, best=v['aud'] - v['t0'])
                g = 1.0
                if k != h['k']:                                                   # another instrument with the same drum: its own loudness
                    if (k, h['k'], rp) not in rel: x, y = loud_of(u, note), loud_of(h['u'], h['note']); rel[(k, h['k'], rp)] = float(np.clip(x / y, .05, 20)) if x > 1e-5 and y > 1e-5 else 1.0
                    g = rel[(k, h['k'], rp)]
                ev.append((v['t0'], key, v['vol'] / 255 * g, k))
        EV[si] = ev
    for h in H.values():                                                          # how long the hit is heard
        d = float(np.percentile(h['durs'], 85)); h['ticks'] = h['nat'] if d >= .5 * h['nat'] or (h['cls'] - 128 in RING and d > .3 * h['nat'] and h['nat'] < 180) else int(max(2, round(d)) + 1)
        h['heard'] = min(h['ticks'], h['nat'])
    high_kicks(H); return H, EV


TUNED = {**{c: 117 for c in TOMS + (60, 61, 62, 63, 64, 65, 66, 86, 87)}, **{c: 115 for c in (37, 75, 76, 77, 85)}, **{c: 113 for c in (56, 67, 68)}}      # drum key -> program for a drum that plays a tune


def tuned(H, most=7):
    """toms, hand drums, blocks and bells that play a tune: seven or more pitches within one song, more than a kit has keys for
    -> {(song, sound): program}"""
    by = collections.defaultdict(collections.Counter); out = {}
    for h in H.values():
        for s, n in h['songs'].items(): by[(s, h['p'].ent, h['p'].macro, h['cls'] - 128)][h['rp']] += n
    for (s, e, m, c), q in by.items():
        if c in TUNED and sum(n >= max(2, .02 * max(q.values())) for n in q.values()) >= most: out[(s, e, m)] = TUNED[c]
    return out


def high_kicks(H):
    """a kick played ten or more semitones above its usual pitch is a tom"""
    by = collections.defaultdict(list)
    for h in H.values():
        if h['cls'] - 128 in (35, 36): by[id(h['p'])].append(h)
    for L in by.values():
        c = collections.Counter()
        for h in L: c[h['rp']] += h['n']
        base = c.most_common(1)[0][0]
        for h in L:
            d = h['rp'] - base
            if d >= 10: f = pitch_of(h)[0]; h['cls'] = 128 + (min(TOMS, key=lambda k: abs(math.log(f / TOMHZ[k]))) if f else TOMS[min(5, int(d - 8) // 3 + 1)])


def p_member(p, k):
    for kk, u in p.members:
        if kk == k: return u


def spare(p):
    """the hit of a drum that no song plays"""
    k, u = p.members[0]; n = natural(u['ins'], u['med']); return (id(p), u['med'], ()), dict(p=p, k=k, u=u, note=u['med'], cls=p.cls, n=0, songs=collections.Counter(), bend=None, vols=None, durs=[], rp=round((u['main'][1] + (0 if u['main'][2] else u['med'])) * 2) / 2, nat=n, best=-1, off=0, ticks=n, heard=n, spare=True)


def pitch_of(h):
    """a number that orders versions of a drum from low to high"""
    u = h['u']; f = u['hz'] * 2 ** ((h['rp'] - u['main'][1] - (0 if u['main'][2] else u['med'])) / 12) if u.get('hz') and u['pitch']['clear'] > .5 else None
    return f, h['rp']


def assign(H, keys, songs=None):
    """keys for the given hits -> ({hit key: midi key}, notes that miss the key of what they are)"""
    out = {}; used = {}; miss = 0; w = {k: (sum(H[k]['songs'][s] for s in songs) if songs is not None else H[k]['n']) for k in keys}; L = sorted([k for k in keys if w[k]], key=lambda k: -w[k])
    for row, _ in ROWS:
        G = [k for k in L if H[k]['cls'] - 128 in row]
        if not G: continue
        G, more = G[:len(row)], G[len(row):]; val = {k: pitch_of(H[k]) for k in G}; hz = [val[k][0] for k in G]
        same = len({id(H[k]['p']) for k in G}) == 1; G.sort(key=lambda k: val[k][1] if same or None in hz else val[k][0])
        want = [H[k]['cls'] - 128 for k in G]; best = None
        import itertools
        for c in itertools.combinations(row, len(G)):                             # keep the order low to high, stay near the labels and the usual pitches
            e = sum(abs(row.index(a) - row.index(b)) for a, b in zip(c, want))
            if row is TOMS and None not in hz: e += sum(abs(12 * math.log2(val[k][0] / TOMHZ[a])) / 4 for k, a in zip(G, c))
            if best is None or e < best[0]: best = (e, c)
        for k, a in zip(G, best[1]): out[k] = a; used[a] = k
        for k in more: miss += w[k] * .5
    wanted = {H[k]['cls'] - 128 for k in L if k not in out}
    for k in L:
        if k in out: continue
        c = H[k]['cls'] - 128; o = next((a for a in (c,) + TWIN.get(c, ()) if a not in used), None)
        if o is None:
            row = sorted((r for r in KIN if c in r), key=lambda r: r.index(c)); free = [a for a in (row[0] if row else ()) if a not in used and a not in wanted]; o = free[0] if free else None; miss += .3 * w[k] if free else w[k]
            if o is None: o = next(a for a in EXTRA if a not in used and not (a in range(27, 35) and a == c))
        elif o != c and not any(H[j]['cls'] == H[k]['cls'] and id(H[j]['p']) == id(H[k]['p']) for j in out): miss += .15 * w[k]
        out[k] = o; used[o] = k
    return out, miss


def share(H, EV, most=9, give=.035):
    """groups the songs into kits -> [(songs, {hit key: midi key})], the biggest first"""
    G = []
    for s, ev in EV.items():
        ks = {e[1] for e in ev}
        if ks: G.append([[s], ks, *assign(H, ks, [s])])
    def join(a, b): S = a[0] + b[0]; K = a[1] | b[1]; return [S, K, *assign(H, K, S)]
    notes = {s: len(ev) for s, ev in EV.items()}
    # songs with the same drums first
    i = 0; seen = {}
    for g in G:
        k = frozenset(g[1])
        if k in seen: seen[k][0] += g[0]
        else: seen[k] = g
    G = [[g[0], g[1], *assign(H, g[1], g[0])] for g in seen.values()]; cache = {}
    while len(G) > 1:
        best = None
        for i in range(len(G)):
            for j in range(i):
                key = (id(G[i]), id(G[j])); 
                if key not in cache:
                    if len(G[i][1] | G[j][1]) > 118: cache[key] = (9e9, None)
                    else: z = join(G[i], G[j]); cache[key] = ((z[3] - G[i][3] - G[j][3]) / max(1, min(sum(notes[s] for s in G[i][0]), sum(notes[s] for s in G[j][0]))), z)
                if best is None or cache[key][0] < best[0]: best = (cache[key][0], i, j, cache[key][1])
        if best[3] is None or (best[0] > give and len(G) <= most): break
        i, j = best[1], best[2]; z = best[3]; G = [g for n, g in enumerate(G) if n not in (i, j)] + [z]; keep.append(z)
    G.sort(key=lambda g: -sum(notes[s] for s in g[0])); return [(g[0], g[2]) for g in G]


keep = []                                                                        # holds merged groups so that their ids stay unique

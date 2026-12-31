"""gather.py <out.pkl> <folder of ROM images> <raw.pkl>…: the songs read by capture.py as one body, in the layout of port/natq_sf/gm/roles.py, for port/natq_sf/gm/sounds.py; the work is port/gun_sf/gather.py's. Before that:
  the recordings of blanked rips are mended (mend.py), with the whole banks in the images as donors
  a song that repeats another one of any game is left out: all 20 of the Shantae demo, which holds Godzilla's whole music bank
  a recording three games play at 15,350 Hz and others at 7,661 Hz counts once, with the others' notes an octave lower
  two instruments whose scripts build a sound that no recording has are laid out as recordings of their own (MACROS)
  the recordings that no song plays (from whole banks) join as one song a game of single notes at their own speed: mostly sound effects"""
import os, sys, pickle, collections, importlib.util
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H]
import bank as K, mend as M
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m
G = module('gun_gather', R + '/port/gun_sf/gather.py'); G.RATES = (7660.8, 15349.7); FPS = G.FPS                                                            # timer periods of 2190 and 1093 cycles
MACROS = {('Magi Nation', 30): 'strikes every three frames', ('Magi Nation', 35): 'one recording for five frames, then another held'}; DEMO = 'Shantae Advance - Risky Revolution (Pitch Demo)'
short = lambda g: g.replace(' (Developer Demo)', '')


def macro(rec, b, m, ins, per, semi):
    """an instrument's script as one recording at the speed of note semi: each strike starts its sample anew, at its own volume; -> (loop start, end, bytes), volume frame by frame"""
    S = K.samples(b, m); ev = [(t, c, v) for t, c, v in K.script(b, K.instruments(b, m)[ins]['at'])[0]]; T = sorted({t for t, c, v in ev if c >> 4 == 3}); step = 2 ** (semi / 12); out = []; vol = []; V = 255; cur = 0
    for i, t in enumerate(T):
        for t2, c, v in ev:
            if t2 == t and c >> 4 == 3 and c != 0x3e: cur = v[0] if c == 0x3f else c & 15
            if t2 == t and c == 0x71: V = v[0]
        s = S[cur]; x = np.frombuffer(b[s['at']:s['at'] + s['n']], np.int8).astype(float) * V / 255; n = int(round((T[i + 1] - t) * per * step)) if i + 1 < len(T) else len(x); out.append((x[:n], s)); vol += [V] * ((T[i + 1] - t) if i + 1 < len(T) else 1)
    y = np.concatenate([x for x, _ in out]); s = out[-1][1]
    if len(T) > 2:                                                                                       # strikes that repeat: two of them, equally loud pairs, are the loop
        n = len(out[-2][0]) + len(out[-3][0]); y = np.concatenate([x for x, _ in out[:-1]]); w = 24
        for x in np.cumsum([len(x) for x, _ in out[:-2]]): y[x - w:x] = y[x - w:x] * np.linspace(1, .0, w) + y[min(x, len(y) - 1)] * np.linspace(0, 1, w)
        return (len(y) - n, len(y), np.clip(np.round(y), -127, 127).astype(np.int8)), vol
    return (len(y) - int(s['ll']) if s['ll'] else None, len(y), np.clip(np.round(y), -127, 127).astype(np.int8)), vol


def runs(r, n=6):
    C = collections.defaultdict(list); o = collections.Counter()
    for z in r['notes']: C[z[0]].append((z[1], z[10]))
    for v in C.values():
        q = [(x[1], round((y[0] - x[0]) / 3)) for x, y in zip(v, v[1:])]
        for a in range(len(q) - n + 1): o[tuple(q[a:a + n])] += 1
    return o


def main(out, img, *raws):
    RAW = [q for f in raws for q in pickle.load(open(f, 'rb'))]; A = {}; whole = set(); IMG = {}; BK = {}; per = {}; c = collections.Counter()
    for g, f, r in RAW:
        per[g] = r['per']; bl = r['inst'][0][0] is None
        for i, (ls, n, x, _, _) in r['rec'].items(): A[g, i] = (ls, n, np.frombuffer(x, np.int8)); whole |= set() if bl else {(g, i)}
    for f in sorted(os.listdir(img)):                                                                   # every recording of the whole banks
        g = f[:-4]; b = open('%s/%s' % (img, f), 'rb').read()
        for m in K.find(b):
            if not m['kind']: continue
            IMG[g] = b; BK[g, m['at']] = m; per.setdefault(g, 128)
            for j, s in enumerate(K.samples(b, m)):
                if s['ok'] and s['n'] >= 64: k = '%x%s' % (s['at'], 'l%d.%d' % (s['ll'], s['n']) if s['ll'] > 1 else ''); A.setdefault((g, k), (s['n'] - int(s['ll']) if s['ll'] > 1 else None, s['n'], np.frombuffer(b[s['at']:s['at'] + s['n']], np.int8))); whole.add((g, k)); c['whole banks'] += 1
    O = M.mend(A, whole); print('recordings', dict(collections.Counter(v[3] for k, v in O.items())))
    fast = {k: v for k, v in O.items() if per[k[0]] == 256}; rate = {}
    for k, v in O.items():
        if per[k[0]] == 128 and len(v[2]) >= 64 and any(len(d[2]) >= 64 and M.same(v[2], d[2]) is not None for d in fast.values()): rate[k] = 2.; c['read at half speed'] += 1
    keep = []; seen = set(); mac = {}; heard = collections.defaultdict(set); RAW.sort(key=lambda q: (q[0] == DEMO, q[0], q[1]))
    for g, f, r in RAW:
        q = runs(r); n = sum(q.values()); inn = sum(v for x, v in q.items() if x in seen) / max(n, 1)
        if n >= 24 and inn > .8 or g == DEMO: c['song again'] += 1; print('again', g, f, round(inn, 2)); continue
        seen |= set(q); heard[g] |= set(r['rec']); rec = {i: (rate.get((g, i), 1.), O[g, i][0], O[g, i][1], O[g, i][2].tobytes()) for i in r['rec']}; N = []; tr = list(r['traces'])
        for z in r['notes']:
            ch, fr, L, m, snd, lev, v, p, d, pan, key, ins, mc = z
            if snd.startswith('rec '):
                i = snd[4:]; m -= 12 * (rate.get((g, i), 1.) == 2)
                if (g, ins) in MACROS:
                    if (g, ins) not in mac: t = [y[3] for _, _, q in [x for x in RAW if x[0] == g] for y in q['notes'] if y[11] == ins and y[0] >= 4]; mac[g, ins] = macro(None, IMG[g], BK[g, r['bank']], ins, r['per'], float(np.median(t)))
                    (ls, n, x), vol = mac[g, ins]; nm = 'macro%d' % ins; rec[nm] = (1., ls, n, x.tobytes()); w = np.array(tr[v], float); q = np.array(vol + [vol[-1]] * len(w))[:len(w)] / 255; w = np.clip(w / q, 0, 255); w = np.maximum.accumulate(w[::-1])[::-1]; tr.append(np.round(w).astype(np.uint8)); v = len(tr) - 1; snd = 'rec ' + nm; tr.append(np.zeros(len(w), np.int16)); p = len(tr) - 1; m = float(key - 60) if key else m; c['macro notes'] += 1
            N.append([ch, fr, L, m, snd, lev, v, p, d, pan, None, key if key is not None else 60, None, False, ins])
        keep.append((short(g), f, dict(r, notes=N, traces=tr, rec=rec, K=r['per'] if r['rec'] else None)))
    dn = {g: [O[k][2] for k in O if k[0] == g and k[1] in heard[g]] for g in per}
    for (g, at), m in sorted(BK.items()):                                                               # what no song plays
        name = short(g) if g != DEMO else 'Godzilla - Domination!'; h = dn['Godzilla - Domination!'] if g == DEMO else dn[g]; N = []; tr = []; rec = {}; t = 0
        for j, s in enumerate(K.samples(IMG[g], m)):
            k = '%x%s' % (s['at'], 'l%d.%d' % (s['ll'], s['n']) if s['ll'] > 1 else '')
            if not s['ok'] or s['n'] < 200 or k in heard[g] or any(M.same(O[g, k][2], d) is not None for d in h): continue
            ln = O[g, k][1]; L = max(2, int(np.ceil(ln / per[g]))) if s['ll'] <= 1 else max(60, int(ln / per[g])); rec[k] = (rate.get((g, k), 1.), O[g, k][0], ln, O[g, k][2].tobytes()); tr += [np.full(L, 255, np.uint8), np.zeros(L, np.int16)]; N.append([4, t, L, -12. * (rate.get((g, k), 1.) == 2), 'rec ' + k, 1., len(tr) - 2, len(tr) - 1, 0, 0, None, 60, None, False, 1000 + j]); t += L + 60; c['not played'] += 1
        if N: keep.append((name, 'not played in a song %x' % at, dict(notes=N, traces=tr, rec=rec, waves={}, end=t, sec=t / FPS, K=per[g])))
    print(dict(c)); t = out + '.raw'; pickle.dump(keep, open(t, 'wb')); print(len(keep), 'songs')
    try: G.main(out, [t])
    finally: os.remove(t)


if __name__ == '__main__': main(*sys.argv[1:])

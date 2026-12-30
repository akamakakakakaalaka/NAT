"""The key a sound is heard at, checked against its strongest partial.

Autocorrelation finds the period that fits all partials at once. For struck bars and bells, whose partials do not stand in whole numbers
(1 : 4.0 : 9.9), that is a compromise up to a semitone beside the note one hears, or a low "root" that is not in the sound at all.
root.py <work dir>: goes through gba/*.pkl and ten/heard/*.pkl and corrects them (once: a corrected instrument is marked).
"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, glob, math, pickle, numpy as np
SR = 22050


def peaks(x, n=14):
    x = np.asarray(x, float)[:30000]
    if len(x) < 1500 or np.abs(x).max() < 1e-6: return []
    e = np.cumsum(x * x); k = min(len(x), max(4000, int(np.searchsorted(e, .985 * e[-1])))); x = x[:k]; m = 1 << 17; S = np.abs(np.fft.rfft(x * np.hanning(2 * k)[k:] ** .5 if k < 12000 else x * np.hanning(k), m)); f = np.fft.rfftfreq(m, 1 / SR); S[f < 25] = 0; o = []; top = S.max()
    while len(o) < n:
        j = int(S.argmax())
        if S[j] < .03 * top: break
        o.append((float(f[j]), float(S[j] / top))); w = max(f[j] * .028, 1.6 * SR / k); S[(f > f[j] - w) & (f < f[j] + w)] = 0
    return o


def refine(clip, hz):
    """-> (pitch, why)"""
    P = peaks(clip)
    if not P or not hz: return hz, ''
    st = lambda f: 12 * math.log2(f / hz); near = [(a, f) for f, a in P if abs(st(f)) < 1.45]; at = max([a for a, f in near if abs(st(f)) < .2], default=0); pw = sum(a * a for _, a in P)
    if near:
        a, f = max(near)
        if .2 <= abs(st(f)) and a > 3 * at and a >= .25 and a * a > .3 * pw: return f, 'beside'
    low = sum(a * a for f, a in P if f < 2.45 * hz) / pw; f, a = P[0]
    mine = lambda q: 1 / 1.14 < q / f < 1.14 or (q > 1.5 * f and abs(q / f - round(q / f)) < .02 * round(q / f))      # itself with its beating, and its own overtones
    if low < .02 and f > 2.45 * hz and sum(b * b for q, b in P if mine(q)) / pw > .7 and sum(b > .3 for q, b in P if not mine(q)) <= 1 and f < 4200: return f, 'false root'
    return hz, ''


def clash(r, U, k, d):
    """how far the instrument is out of tune with the rest of its songs (semitones), as it is and moved by d"""
    a = b = n = 0; I = r['inst']; fr = lambda i: i['midi'] - i['med']
    for u in U.values():
        if k not in u: continue
        c = sum(w * np.exp(2j * np.pi * fr(I[q])) for q, w in u.items() if q != k and not I[q]['fixed'] and I[q]['midi'] is not None and I[q]['clear'] > .8 and not I[q].get('root'))
        if c == 0: continue
        e = lambda f: abs((f - np.angle(c) / 2 / np.pi + .5) % 1 - .5); a += u[k] * e(fr(I[k])); b += u[k] * e(fr(I[k]) + d); n += u[k]
    return (a / n, b / n) if n else None


def main(W):
    sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]; import heard as H; F = H.F; tot = 0
    for p in sorted(glob.glob(W + '/gba/*.pkl')):
        r = pickle.load(open(p, 'rb')); q = '%s/ten/heard/%s' % (W, os.path.basename(p)); h = pickle.load(open(q, 'rb')); n = 0; w = {}; U = {}
        for j, s in enumerate(r['songs']):
            for v in s['notes']: x = min(90, v['aud'] - v['t']) * v['vol']; w[v['ins']] = w.get(v['ins'], 0) + x; u = U.setdefault(j, {}); u[v['ins']] = u.get(v['ins'], 0) + x
        for k, i in r['inst'].items():
            if i.get('root') or i['fixed'] or i['midi'] is None or not i['hz'] or isinstance(k[-1], str): continue
            z, why = refine(i['clip'], i['hz'])
            if not why: continue
            d = 12 * math.log2(z / i['hz']); c = clash(r, U, k, d)
            if c is None or (c[1] > c[0] - .1 if why == 'beside' else c[1] > c[0] + .05 or w.get(k, 0) == 0): continue          # taken only if the song is in tune with it
            i['root'] = (why, i['hz'], d); i['hz'] = z; i['midi'] += d; n += 1
            if i.get('off') is not None: i['off'] += d
            if k in h: h[k]['x'] = F.feats(i['clip'], z)
            print('%-34s %-20s %-10s %+6.2f  %7.1f Hz  out of tune %.2f -> %.2f weight %.3f  %s' % (os.path.basename(p)[:34], k, why, d, z, *c, w.get(k, 0) / max(1e-9, sum(w.values())), [(round(f / z, 2), round(a, 2)) for f, a in peaks(i['clip'], 5)]))
        if n: tot += n; pickle.dump(r, open(p + '.t', 'wb'), 4); os.replace(p + '.t', p); pickle.dump(h, open(q + '.t', 'wb'), 4); os.replace(q + '.t', q)
    print(tot, 'corrected')


if __name__ == '__main__': main(os.path.abspath(sys.argv[1]))

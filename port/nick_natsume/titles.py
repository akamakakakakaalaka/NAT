#!/usr/bin/env python3
"""titles.py <work dir> <out.pkl> [-v]: the title screens of the three DS games are recordings, not sequences. This writes them down as notes, in the form ds.py gives the sequences.

<work dir>/<VI|TB|GD>.npz holds the recording and its stems (st: drums bass other vocals guitar piano, 44.1 kHz, htdemucs 6 stems). The tempo of each is exact (they were bounced from a sequencer), so every
stem is read on the song's own grid: Spotify's basic-pitch network gives the strength of every pitch, a grid step keeps a pitch when most of the step sounds, bars that repeat are averaged, and what
is left becomes a bass line, a tune, a second line and drums. BASIC_PITCH names the network's ONNX file."""
import os, sys, collections, pickle
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, os.path.join(R, 'port', 'gax_snes', 'ten'), R + '/gax/gm', R + '/gax']
import music as M
STEMS = 'drums bass other vocals guitar piano'.split(); SR = 44100
# tempo, first bar line in seconds, steps a quarter, bars, stems of the harmony, highest key of the tune
SONG = {'VI': (150., .417, 4, 24, ('guitar', 'other'), 84), 'TB': (140., 1.7215, 4, 25, ('other', 'guitar', 'vocals'), 84), 'GD': (120., .943, 3, 14, ('other', 'vocals'), 90)}


def rolls(d, stems):
    import bp
    st = d['st'] / 32768.; x = d['x'] / 32768.; tot = np.sqrt((x ** 2).mean()); O = {}
    for k, n in enumerate(STEMS):
        r = np.sqrt((st[k] ** 2).mean())
        if n == 'drums' or r < .05 * tot or n not in stems: continue
        f, o = bp.raw(st[k] / np.abs(st[k]).max() * .7, SR)[:2]; O[n] = (f, o, r / tot)
    return O, bp.FPS


def cells(f, o, T0, P, n, fps):
    """strength and attack of every pitch in every grid step"""
    A = np.zeros((n, 88)); N = np.zeros((n, 88))
    for i in range(n):
        a, b = (T0 + i * P + .005) * fps, (T0 + (i + 1) * P + .005) * fps; ia, ib = int(max(0, round(a))), int(max(1, round(b)))
        if ia >= len(f): break
        A[i] = f[ia:max(ib, ia + 1)].mean(0); N[i] = o[max(0, ia - 3):max(1, ia + 3)].max(0)
    return A, N


def like(A, spb, least=.6):
    """bars that repeat, averaged"""
    nb = len(A[0]) // spb; V = np.concatenate([a[:nb * spb].reshape(nb, -1) for a in A], 1); V = V - V.mean(0) * .5; U = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-9); C = U @ U.T; out = [a.copy() for a in A]; g = []
    for b in range(nb):
        L = [c for c in range(nb) if C[b, c] > least]; g.append(len(L)); w = np.array([C[b, c] ** 2 * (1.5 if c == b else 1) for c in L]); w /= w.sum()
        for a, q in zip(A, out): q[b * spb:(b + 1) * spb] = sum(x * a[c * spb:(c + 1) * spb] for x, c in zip(w, L))
    return out, g


def line(A, N, lo, hi, on=.32, off=.24, high=True, tk=12, damp=.06):
    """one voice: the outer strong pitch of each step, held while it lasts"""
    o = []; W = A + .5 * N; k = np.arange(88) + 21; ok = (k >= lo) & (k <= hi); cur = None
    for i in range(len(A)):
        a = np.where(ok, A[i], 0); w = np.where(ok, W[i], 0); mx = w.max(); c = np.flatnonzero((a > on) & (w > .5 * mx)); p = (int(c.max()) if high else int(c.min())) if len(c) else None
        if cur is not None:
            j = cur['key'] - 21; new = N[i, j] > .45 and N[i, j] > N[i - 1, j] + .15
            if A[i, j] > off and not new and (p is None or p == j or (p > j) != high or N[i, p] < .3): cur['e'] = (i + 1) * tk; cur['s'] += a[j]; continue
            o.append(cur); cur = None
        if p is not None and (N[i, p] > .2 or A[i, p] > .45): cur = dict(t=i * tk, e=(i + 1) * tk, key=p + 21, s=a[p])
    return o + ([cur] if cur else [])


def smooth(v, tk):
    """a chord tone that comes through for a moment inside a held note is not the tune"""
    o = []
    for x in v:
        if len(o) > 1 and o[-1]['e'] - o[-1]['t'] <= 2 * tk and abs(o[-1]['key'] - x['key']) >= 5 and o[-2]['key'] == x['key'] and o[-2]['e'] >= o[-1]['t'] - 1 and o[-1]['e'] >= x['t'] - 1 and o[-1]['key'] < x['key']: o.pop(); o[-1]['e'] = x['e']; continue
        o.append(dict(x))
    return o


def riff(tune, bass, nb):
    """two bars without a tune: the bass riff is the tune, two octaves up"""
    c = lambda v, b: sum(min(x['e'], b * 192 + 192) - max(x['t'], b * 192) for x in v if x['t'] < b * 192 + 192 and x['e'] > b * 192); o = list(tune)
    for b in range(0, nb, 2):
        if sum(c(tune, q) for q in (b, b + 1)) < 90 <= sum(c(bass, q) for q in (b, b + 1)): o = [x for x in o if not b * 192 <= x['t'] < b * 192 + 384] + [dict(x, key=x['key'] + 24) for x in bass if b * 192 <= x['t'] < b * 192 + 384]
    return sorted(o, key=lambda x: x['t'])


def drums(x, T0, P, n, tk):
    import heard as HD
    from scipy.signal import resample_poly
    O = HD.onsets(resample_poly(x, 1, 2)); md = np.percentile([o[1] for o in O], 80); out = {}
    for t, s, lo, mi, hi in O:
        i = int(round((t - T0) / P)); v = [k for k, c in (('K', lo > .3), ('S', mi > .25 and hi > .15 and lo < .75), ('H', hi > .3 and mi < .25)) if c]
        if 0 <= i < n and s > .12 * md:
            for k in v: out[(i, k)] = max(out.get((i, k), 0), min(1, s / md))
    return [dict(t=i * tk, e=i * tk + tk, key={'K': 36, 'S': 38, 'H': 42}[k], vel=s, vol=1., trk=9, prog=127, pan=64, bend=[], sec=0) for (i, k), s in sorted(out.items())]


class Title:
    """the attributes of ds.Song that ds.Read uses"""
    def __init__(self, g, d):
        bpm, T0, spq, nb, st, hi = SONG[g]; P = 60 / bpm / spq; n = nb * 4 * spq; tk = 48 // spq; self.id = g + ' TITLE'; self.game, self.name = g, 'TITLE'; self.bpm = bpm; self.loop = None; self.ls = 0; self.end = nb * 192; self.r = {}
        O, fps = rolls(d, ('bass',) + st); C = {k: cells(f, o, T0, P, n, fps) for k, (f, o, r) in O.items()}; w = {k: O[k][2] for k in st if k in O}; tot = max(w.values()); A = np.max([C[k][0] * (w[k] / tot) ** .3 for k in w], 0); N = np.max([C[k][1] * (w[k] / tot) ** .3 for k in w], 0)
        (A, N, Ab, Nb), self.like = like([A, N, *C['bass']], 4 * spq); b = np.zeros_like(Ab); q = np.zeros_like(Nb)                                   # the bass: octaves folded together, sounded between E1 and Eb2
        for k in range(88): b[:, k] = 0
        for i in range(12):
            js = [j for j in range(88) if (j + 21) % 12 == i and 24 <= j + 21 <= 55]; t = next(j for j in range(88) if (j + 21) % 12 == i and j + 21 >= 33); b[:, t] = Ab[:, js].max(1); q[:, t] = Nb[:, js].max(1)
        bass = line(b, q, 33, 44, .3, .22, False, tk); tune = smooth(line(A, N, 60, hi, .34, .25, True, tk), tk); A2 = A.copy()
        for x in tune:
            for i in range(int(x['t'] // tk), int(x['e'] // tk)): j = x['key'] - 21; A2[i, max(0, j - 1):] = 0; A2[i, j - 12 if j >= 12 else 0] *= .6
        sec = line(A2, N, 52, hi, .34, .25, True, tk); A3 = A2.copy()
        for x in sec:
            for i in range(int(x['t'] // tk), int(x['e'] // tk)): A3[i, max(0, x['key'] - 22):] = 0
        thr = line(A3, N, 48, hi, .36, .27, True, tk); mk = lambda v, p, vol: [dict(t=x['t'], e=x['e'], key=x['key'], vel=.9, vol=vol, trk=p, prog=p, pan=64, bend=[], sec=0) for x in v if x['e'] - x['t'] >= tk]
        tune = riff(tune, bass, nb); self.parts = {(1, 1): mk(tune, 1, .9), (2, 2): mk(sec, 2, .6), (3, 3): mk(thr, 3, .5), (4, 4): mk(bass, 4, .9)}; self.parts = {k: v for k, v in self.parts.items() if v}; self.drums = drums(d['st'][0] / 32768., T0, P, n, tk)


def main():
    out = {}
    for g in SONG:
        f = os.path.join(sys.argv[1], g + '.npz')
        if os.path.exists(f): t = Title(g, np.load(f)); out[t.id] = t
    pickle.dump({k: dict(vars(v)) for k, v in out.items()}, open(sys.argv[2], 'wb'))
    if '-v' in sys.argv:
        for k, t in out.items():
            print('==', k, 'like bars', t.like); nm = lambda x: M.NAMES[x % 12] + str(x // 12 - 1); tk = 48 // SONG[t.game][2]
            for b in range(t.end // 192):
                for p, v in list(t.parts.items()): print('%2d %s ' % (b + 1, {1: 'tune', 2: 'sec ', 3: 'thrd', 4: 'bass'}[p[0]]) + ' '.join('%d:%s%s' % ((x['t'] - b * 192) // tk, nm(x['key']), '~%d' % ((x['e'] - x['t']) // tk) if x['e'] - x['t'] > tk else '') for x in v if b * 192 <= x['t'] < b * 192 + 192))
                r = {}; [r.setdefault((x['t'] - b * 192) // tk, []).append({36: 'K', 38: 'S', 42: 'h'}[x['key']]) for x in t.drums if b * 192 <= x['t'] < b * 192 + 192]; print('%2d drum ' % (b + 1) + ' '.join('%d%s' % (i, ''.join(v)) for i, v in sorted(r.items())))


if __name__ == '__main__': main()

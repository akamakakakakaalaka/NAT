"""A GAX song as real notes: macros and recordings that hold several notes written out, every note with the envelope the GBA gives it.

song(g, H, s) -> dict(N=[note], D=[hit], ...)   ticks of 1/59.7275 s
note: t, z (ticks), k (key heard, MIDI, fractional), a (loudness), u (instrument key), src ('note' | 'macro' | 'chord' | 'riff'), bend [(t, semitones)], vol [(t, factor)], cut, rel (ticks until 20 dB down after the end)
hit:  t, u, a, cls (None: whatever the instrument is, or 'K' 'S' 'H' heard inside a loop), k (key), room (ticks until the channel plays something else)
"""
import os, sys, math, json, pickle, collections, numpy as np
R0 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [R0 + '/gax/gm', R0 + '/gax', os.path.dirname(os.path.abspath(__file__))]
import gaxsim as M, phrase as PH
FPS = 59.7275
# recordings looked at one by one where the automatic reading was wrong: one sound after all, or another kind
ONE = {'62ab527ded2e', '102b28e2eeac', 'b067a6dce1fa', '454fc95b3586', '7a3b6b022cef', '0c87db24a847', '6ea715e9b050', '8ed1253a4527', '58d4be425c30', 'ec6f32be0afd', 'bd3abd1d9919', '65ca5b83c120', 'ffdf98ff05e7', '8cd48fd542e1', '7f0a7bdb2b98',
       '2b95c80f5928', '9fbe60a7588d', 'e06f6bd5c0ce', '9352f1fcd20a', '117e57111e08', '478cdb366025', 'c1dbf5029899', '6b6ca3e5da1b', '1f30573cc438', 'b9a82040a237', '568b15825764', 'fd2a3b929e43', 'a409d025b99e', 'ff43a1d8e49f'}


def weight(f):
    """how loud a frequency is to the ear (A curve), power factor"""
    f = np.maximum(np.asarray(f, float), 5.); a = 12194. ** 2 * f ** 4 / ((f * f + 20.6 ** 2) * np.sqrt((f * f + 107.7 ** 2) * (f * f + 737.9 ** 2)) * (f * f + 12194. ** 2)); return (a * 1.2589) ** 2


def loud(y, sr):
    """loudness of a sound: half A-weighted, half flat, of its loudest 150 ms"""
    y = np.asarray(y, float)
    if len(y) < 256 or not np.any(y): return 1e-6
    w = min(len(y), int(.15 * sr)); c = np.concatenate([[0], np.cumsum(y * y)]); i = int(np.argmax(c[w:] - c[:-w])); s = y[i:i + w]; S = np.abs(np.fft.rfft(s * np.hanning(len(s)))) ** 2; f = np.fft.rfftfreq(len(s), 1 / sr); e = S.sum() + 1e-12
    return float(math.sqrt((s * s).mean()) * (float((S * weight(f)).sum() / e) + .02) ** .25)


class Sound:
    """what one GBA instrument does, once for all its notes"""
    def __init__(x, u, q, ref, drum):
        x.u = u; x.q = q; x.drum = drum; x.midi = u['midi'] if u['midi'] is not None else 60.; x.lo = loud(u['clip'], 22050); x.top = max(1e-6, float(np.max(u['held']))); x.shape = np.asarray(u['held'], float) / x.top; x.parts = None; x.kind = 'note'; x.shift = 0.; x.med = u['med']
        x.sh = None; e = q['rec']
        ph = None if e in ONE else PH.rec(q, ref)                    # times and keys at the speed of the instrument it was heard with
        if ph and ph['kind'] == 'chord':
            ks = sorted({n[2] for n in ph['ev']}); iv = {(k - ks[0]) % 12 for k in ks}
            if iv <= {0, 7} or iv <= {0, 5}: ph = None                     # power chord: guitars of the SNES games are sampled the same way
        if ph and ph['kind'] == 'loop' and q['loop'] and not any(h[1] == 'S' for h in ph['hits']): ph = None
        x.ph = ph; x.refk = ref['midi'] if ref['midi'] is not None else ref['med']; x.refmed = ref['med']; x.refoff = (ref['midi'] - ref['med']) if ref['midi'] is not None else 0
        x.macro = None if drum or ph else x.read(u, q)
        env = u.get('env'); x.env = env if env and env.get('pts') else None; x.inst = u.get('ins') is not None

    def read(x, u, q):
        """macro with several pitches or strikes -> [(start, end or None, key against the note's own, strength)] or None"""
        R = PH.macro(u, q['sl'])
        if not R or len(R) < 2: return None
        P = [r for r in R if r[2] is not None]
        if not P: return None
        T = len(u['steps']); L = [(r[0], r[1] if r[1] is not None else T, r[2], r[4], r[5], r[6]) for r in R]
        # what sounds longest is the note itself
        w = collections.Counter(); [w.update({round(r[2] * 2) / 2: (r[1] - r[0]) * r[3]}) for r in L if r[2] is not None]; main = w.most_common(1)[0][0]                 
        steps = [r[1] - r[0] for r in L[:-1]]; fast = np.median(steps); keys = [r[2] for r in L if r[2] is not None]; dk = sorted({int(round(k - main)) for k in keys}); mono = all(b <= a + .1 for a, b in zip(keys, keys[1:])) or all(b >= a - .1 for a, b in zip(keys, keys[1:]))
        x.sh = float(round((main - x.midi) / 12) * 12) if abs(main - x.midi) < 30 else 0.          # main step against the measured key: another octave at most
        if len(L) >= 2 and L[0][1] - L[0][0] <= 3 and len(dk) <= 2 and len({int(round(r[2] - main)) for r in L[1:] if r[2] is not None}) == 1 and not any(r[4] for r in L[2:]): return None     # chiff before the note
        if len(L) >= 4 and mono and all(abs(b - a) <= 3 for a, b in zip(keys, keys[1:])) and not any(r[4] for r in L[1:]): return None                                                     # slide
        if fast <= 4 and len(dk) >= 2 and len(L) >= 4:                       # flutters through a chord: hold it
            c = collections.Counter(); [c.update({int(round(r[2] - main)): (r[1] - r[0]) * r[3]}) for r in L if r[2] is not None]; m = max(c.values()); dk = [d for d, v in c.items() if v > .3 * m]
            if len(dk) < 2: return None
            return ('chord', [(0, None, d, (.62 if abs(d) % 12 == 0 and d else .85) if len(dk) > 1 else 1.) for d in sorted(dk)])
        if len(L) >= 2 and fast >= 4:                                       # one after the other
            m = max(r[3] for r in L); o = []
            for r in L:
                if r[2] is None or r[1] - r[0] < 2: continue
                if o and not r[4] and abs(r[2] - main - o[-1][2]) < .7: o[-1] = (o[-1][0], r[1], o[-1][2], o[-1][3]); continue
                o.append((r[0], r[1] if r[1] < T else None, r[2] - main, r[3] / m))
            if len(o) >= 2: return ('seq', o)
        return None

    def level(x, n, off=None):
        """loudness curve (0..1) of a note held n ticks: measured, then the envelope's own release"""
        h = x.shape
        if n > len(h): t = h[-min(20, len(h)):]; h = np.concatenate([h, np.full(n - len(h), float(t.mean()))])
        return h[:n]

    def release(x, off):
        """ticks from the note-off until the sound is 20 dB down"""
        u = x.u
        if x.env and x.inst:
            e = np.array(M.env_levels(x.env, off + 120, off), float); a = e[max(0, off - 1)] if off else e[0]
            if a <= 0: return 1.
            q = np.nonzero(e[off:] <= a * .1)[0]; return float(q[0]) if len(q) else 120.
        g = int(u['gate']); r = np.asarray(u['rel'], float); h = np.asarray(u['held'], float)
        if len(r) <= g + 1 or r[max(0, g - 1)] < 1e-3 * x.top: return 2.
        n = min(len(r), len(h)); w = r[g:n] / np.maximum(1e-9, h[g:n]) if n > g else np.zeros(1); q = np.nonzero(w <= .1)[0]
        if len(q): return float(q[0])
        q = np.nonzero(r[g:] <= r[g - 1] * .1)[0]; return float(q[0]) if len(q) else 60.


def sounds(W, game, E):
    """all instruments of a game; E: rows of ten/gba.pkl by (game, key)"""
    g = pickle.load(open(W + '/gba/%s.pkl' % game, 'rb')); H = pickle.load(open(W + '/ten/heard/%s.pkl' % game, 'rb')); first = {}; X = {}
    for k, u in g['inst'].items():
        if k in H: first.setdefault(u['h'], u)
    for k, u in g['inst'].items():
        if k in H: X[k] = Sound(u, H[k], first[u['h']], E[(g['game'], k)]['drum'])
    return g, X


def song(g, X, s):
    N = []; D = []; TN = []; TD = []; end = s['end']; nxt = {}; LS = float(s.get('loop') or 0)
    for n in s['notes']: nxt.setdefault(n['ch'], []).append(n['t'])
    for v in nxt.values(): v.sort()
    import bisect
    for n in s['notes']:
        x = X.get(n['ins'])
        if x is None or n['t'] >= end: continue
        vol = [(n['t'], n['vol'])] + [tuple(q) for q in n['vols']]; v0 = max(v for _, v in vol)
        if v0 <= 0 or n['aud'] <= n['t']: continue
        if x.q['loop'] and 2990 <= n['aud'] - n['t'] <= 3010 and n['z'] - n['t'] > 3010: n = dict(n, aud=n['z'])      # the measurement ended there, not the sound
        L = nxt[n['ch']]; i = bisect.bisect_right(L, n['t']); room = (L[i] if i < len(L) else end + 60) - n['t']
        a = x.lo * v0 / 255; k = n['k'] - x.med + x.midi if not x.u['fixed'] or x.ph or x.macro else x.midi; off = n['off']; z = min(n['z'], n['t'] + room); held = (off if off is not None else z) - n['t']; vc = [(t, v / v0) for t, v in vol if t < z]; bd = [(t, b - n['k']) for t, b in n['bend'] if t < z]
        if x.ph and x.ph['kind'] in ('riff', 'loop'):
            r = 2 ** ((n['k'] - x.refmed) / 12); sec = x.ph['sec']; room = min(room, end + 60 - n['t'])
            if x.q['loop'] and i >= len(L) and n['z'] >= end - 1 and not s.get('once'): z = end + (next((t for t in L if t >= LS - 1), end) - LS); room = max(room, z - n['t'])       # goes on over the loop point until the channel has its next note
            reps = max(1, int(math.ceil((z - n['t']) / (sec / r * FPS)))) if x.q['loop'] else 1
            for c in range(min(reps, 64)):
                o = n['t'] + c * sec / r * FPS
                for b, l, m, st in x.ph['ev']:
                    t = o + b / r * FPS; e = min(z, t + max(4, l / r * FPS))
                    if t < z - 1: (TN if t >= end else N).append(dict(t=t, z=e, k=m - x.refmed + n['k'], a=a * min(1, st / .7) * .8, u=n['ins'], src='riff', bend=[], vol=[(t, 1.)], cut=False, rel=8., ch=n['ch'], lim=n['t'] + room))
                for b, w, st in x.ph['hits']:
                    t = o + b / r * FPS
                    if t < z - 1: (TD if t >= end else D).append(dict(t=t, u=n['ins'], a=a * max(.35, st), cls=w, k=60., room=30, aud=0))
            continue
        if x.drum:
            u = x.u; D.append(dict(t=n['t'], u=n['ins'], a=a * vol[0][1] / v0 if vol[0][1] else a, cls=None, k=(x.midi if u['fixed'] else k), room=room, held=held, aud=n['aud'] - n['t'], ch=n['ch'])); continue
        rel = 1.5 if off is None and n['cut'] else (x.release(held) if off is not None else 4.)
        e = n['aud'] if off is None else min(z, off)
        base = dict(u=n['ins'], ch=n['ch'], bend=bd, vol=vc, cut=off is None and n['cut'], rel=rel, end=min(z, n['aud']), lim=n['t'] + room)
        if x.ph and x.ph['kind'] == 'chord':
            for _, _, m, st in x.ph['ev']: N.append(dict(base, t=n['t'], z=e, k=m - x.refmed + n['k'], a=a * .72, src='chord'))
            continue
        if x.macro:
            kd, ev = x.macro
            for b, f, d, st in ev:
                t = n['t'] + b; q = min(e, n['t'] + f) if f is not None else e
                if t < e - 1: N.append(dict(base, t=t, z=max(q, t + 2), k=k + d + x.sh, a=a * st, src='macro' if kd == 'seq' else 'chord', vol=[(max(t, p), v) for p, v in vc] if kd == 'chord' else [(t, 1.)]))
            continue
        N.append(dict(base, t=n['t'], z=max(e, n['t'] + 2), k=k, a=a, src='note'))
    N.sort(key=lambda n: (n['t'], n['k'])); D.sort(key=lambda d: d['t'])
    return {'tail': TN, 'tail hits': TD, **dict(N=N, D=D, end=end, loop=s['loop'], rows=s['rows'], title=s['title'], name=s['name'], file=s['file'], echo=s['echo'], nch=s['nch'], path=s['path'], length=s['length'])}


if __name__ == '__main__':
    W = os.path.abspath(sys.argv[1]); E = {(e['game'], e['k']): e for e in pickle.load(open(W + '/ten/gba.pkl', 'rb'))}; tot = collections.Counter(); import glob
    for p in sorted(glob.glob(W + '/gba/*.pkl')):
        g, X = sounds(W, os.path.basename(p)[:-4], E); c = collections.Counter(); m = [(k[1], x.macro) for k, x in X.items() if x.macro]
        for s in g['songs']:
            r = song(g, X, s); c.update(n['src'] for n in r['N']); c['hit'] += sum(d['cls'] is None for d in r['D']); c['loop hit'] += sum(d['cls'] is not None for d in r['D'])
        tot += c; print(g['game'][:40], len(g['songs']), dict(c), 'macros', len(m), m[:2] if len(sys.argv) > 2 else '')
    print(dict(tot))

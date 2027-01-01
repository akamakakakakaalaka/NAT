#!/usr/bin/env python3
"""build.py <out dir> [game or game:track ...]: the arrangements (own.py) as SPC files, played by the driver of Jikkyou Powerful Pro Yakyuu 3.

First every track gets the SNES game whose sounds suit it best (-sets: only this; the choice is kept in $KON/sets.json; no game may take more than it deserves, see share()), then the files are written.
Needs (your own files, nothing of them is in this repository): $KON (songs/656.pkl: the image with the driver; shelf/: shelf.py), $KCEO, and the directory of the Pocket pipeline as the working directory."""
import collections, functools, json, os, pickle, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import kon, own, pack, ppk, ref, shelf, sound
from kon import PITCH
TAIL = 2.5                                                                   # seconds a song without a loop may ring on


@functools.lru_cache(None)
def image(): return next(s for s in pickle.load(open(kon.W + '/songs/656.pkl', 'rb')) if 'V' in s)['m']


class Slim:
    """when the sounds don't fit in the memory: the ones heard least are played on the most similar of the others (first those that are not from the song's main game)"""
    def __init__(self, lib, E, home):
        self.V = {i: g['V'] for i, g in lib.items()}; self.E = E; self.home = home; self.changed = []
    def table(self):
        U = {}
        for v in self.E.values():
            for n in v:
                s = n['snd']; u = U.setdefault(s['h'], dict(size=len(s['brr'][0]), w=0., tone=None, P=[], D=[], g=collections.Counter())); u['w'] += (.5 if n.get('drum') else min(96, n['e'] - n['t']) / 24) * (n['vel'] / 100) * n['tvol'] / 255; u['D' if n.get('drum') else 'P'].append(n); u['g'][n['src']['g']] += 1
        for h, u in U.items():
            u['home'] = self.home in u['g']; V = self.V[u['g'].most_common(1)[0][0]]; u['V'] = V
            if u['P']: P = sorted(u['P'], key=lambda n: n['src']['key'] + n['pitch'] - n['src']['n']['pitch']); n = P[len(P) // 2]; u['root'] = n['src']['true'] - n['src']['n']['pitch'] - n['src']['snd']['tune'] + PITCH; u['mid'] = n['pitch'] + n['snd']['tune']; u['adsr'] = self.env(n); u['key'] = int(round(u['root'] + u['mid'] - PITCH)); u['tone'] = V.tone(h, u['root'], u['key'], u['adsr']); u['n'] = n
        return U
    def env(self, n): e = n.get('env') or (None, None); return tuple(b if a is None else a for a, b in zip(e, n['snd']['adsr']))
    def step(self, need):
        """one sound less -> False when nothing is left to do"""
        U = self.table(); C = []
        for h, u in U.items():
            worst = 0.; plan_ = {}
            if u['P']:
                c = max(((sound.near(x['V'].tone(k, x['root'], max(0, min(120, u['key'])), x['adsr']), u['tone']), k) for k, x in U.items() if k != h and x['P'] and u['mid'] + u['root'] - x['root'] <= PITCH + own.TOP), default=None)
                if not c: continue
                plan_['P'] = c[1]; worst = max(worst, 1 - c[0])
            if u['D']:
                hit = u['D'][0]['src']['hit']; k0 = u['D'][0]['src']['drum']; c = max(((sound.alike(x['D'][0]['src']['hit'], hit) + .25 * (x['D'][0]['src']['drum'] == k0), k) for k, x in U.items() if k != h and x['D']), default=None)
                if not c: continue
                plan_['D'] = c[1]; worst = max(worst, 1.25 - c[0])
            C.append((u['w'] ** .6 * (.05 + worst) * (1.6 if u['home'] else 1.) / max(.25, min(1, u['size'] / max(1, need))), h, plan_))
        if not C: return False
        _, h, p = min(C, key=lambda c: c[:2]); u = U[h]; self.changed.append((h[:6], {k: v[:6] for k, v in p.items()}, round(_, 2)))
        if 'P' in p:
            x = U[p['P']]; y = x['n']['snd']; lv = lambda V, k, r, a: V.loud(k, u['mid'] + u['root'] - r - PITCH, a); d = int(np.clip(round(12.5 / 6.02 * (lv(x['V'], p['P'], x['root'], x['adsr']) - u['V'].loud(h, u['mid'] - PITCH, u['adsr']))), -24, 24))
            for n in u['P']: s = n['snd']; n['snd'] = dict(h=p['P'], brr=y['brr'], tune=s['tune'] + u['root'] - x['root'], adsr=x['adsr'], pan=s['pan'], att=max(0, min(127, s['att'] + d))); n['env'] = None
        if 'D' in p:
            z = collections.Counter(int(round(n['pitch'] + n['snd']['tune'])) for n in U[p['D']]['D']).most_common(1)[0][0]; y = next(n for n in U[p['D']]['D'] if int(round(n['pitch'] + n['snd']['tune'])) == z); a = y['snd']
            for n in u['D']: d = n['snd']; n['snd'] = dict(a, pan=d['pan']); n['pitch'] = y['pitch']; n.pop('slide', None)
        return True


def make(lib, k, n, home=None, base=None):
    """-> dict(spc, E, A, loop, end, tempo, secs, info)"""
    A = own.Own(ppk.Read(ppk.Song(k, n)), lib, home, base=base); E, loop, end, tp = A.events(); ec = A.S['echo'] and dict(A.S['echo'], mask=0)
    return finish(lib, A, E, loop, end, tp, A.home, ec, dict(title='%02d %s' % (n, ref.L[k][n - 1]['label']), game=ppk.NAME[k].replace('Kun ', '-kun '), comment='sounds: ' + A.S['title']))
def seconds(tp, a, b):
    """driver ticks a..b in seconds"""
    T = [t for t, _ in tp] + [10 ** 9]; return sum(max(0, min(b, T[i + 1]) - max(a, T[i])) * 256 / 125 / v for i, (_, v) in enumerate(tp))
def finish(lib, A, E, loop, end, tp, home, ec, tg):
    H = pack.Host(image()); E = {v: [dict(n) for n in N] for v, N in E.items() if N}; S = Slim(lib, E, home); lost = 0
    if ec and not any(n.get('echo') for v in E.values() for n in v): ec = None
    if ec: ec = dict(ec); ec['mask'] = sum(1 << v for v, N in E.items() if any(n.get('echo') for n in N[:1]))
    else:
        for v in E.values():
            for n in v: n['echo'] = 0
    one = seconds(tp, 0, end); rep = seconds(tp, loop, end) if loop is not None else 0; tg = dict(tg, secs=int(np.ceil(one + rep)) if loop is not None else int(np.ceil(one + TAIL)), fade=8000 if loop is not None else 500)
    for _ in range(60):
        try: b = H.build(E, loop, end, tp, ec, tg); break
        except pack.Full as x:
            need = getattr(H, 'over', 4000)
            if ec and ec['edl'] > 3: ec['edl'] -= 1; lost += 1; continue
            if not S.step(need): raise
    return dict(spc=b, E=E, A=A, loop=loop, end=end, tempo=tp, one=one, rep=rep, info=dict(H.info, home=home, echo=ec, slim=S.changed, edl=lost))



_L = _B = None
def look(a):
    """-> which games suit the track, and the levels of its parts"""
    k, n = a
    try: A = own.Own(ppk.Read(ppk.Song(k, n)), _L)
    except Exception as e: return a, None, repr(e)
    T = [own.level(x) for v in A.P.values() for x in v if x['tune']]; t = float(np.median(T)) if T else None
    return a, A.all, t and ([(g.label + ' ' + g.job, g.db) for g in A.G], [(d['k'], float(np.median([own.level(x) for x in v]))) for d, v, _ in A.K], t)
def share(S, price=.0009, turns=12):
    """every track takes the game with the best mark; a game in great demand costs a little more, so that near ties go to the others"""
    C = collections.Counter(); H = {}
    for _ in range(turns):
        for x, L in S.items():
            if x in H: C[H[x]] -= 1
            H[x] = max(L, key=lambda q: q[0] - price * C[q[1]])[1]; C[H[x]] += 1
    return H
def job(a):
    k, n, home, out = a
    try:
        q = make(_L, k, n, home, _B); d = os.path.join(out, k); f = os.path.join(d, '%02d %s.spc' % (n, ref.L[k][n - 1]['label'])); open(f, 'wb').write(q['spc']); A = q['A']; E = {v: [{x: y for x, y in e.items() if x not in ('src', 'snd', 'x')} | dict(h=e['snd']['h'], tune=e['snd']['tune'], adsr=e['snd']['adsr'], spn=e['snd']['pan'], att=e['snd']['att'], kd=e['x'].get('k'), true=e['x'].get('key', 0)) for e in N] for v, N in q['E'].items()}
        return (k, n), dict(file=f, E=E, loop=q['loop'], end=q['end'], tempo=q['tempo'], one=q['one'], rep=q['rep'], text=A.text(), info=dict(q['info'], lost=dict(A.lost), echoed=(getattr(A, 'echoed', 0), getattr(A, 'nsec', 0)), lag=A.lag and 1000 * A.lag / A.q))
    except Exception as e:
        import traceback; return (k, n), dict(err=repr(e) + traceback.format_exc()[-700:])


def main():
    global _L, _B
    from multiprocessing import Pool
    a = [x for x in sys.argv[1:] if x[0] != '-']; J = [(k, i + 1) for k in ppk.GAMES for i in range(len(ref.L[k]))]; _L = shelf.load(); ppk.learned(); F = kon.W + '/sets.json'
    if '-sets' in sys.argv or not os.path.exists(F):
        with Pool(4) as p: R = p.map(look, J, chunksize=4)
        S = {x: L for x, L, _ in R if L}; [print('no set for', x, e) for x, L, e in R if not L]; H = share(S); json.dump(dict(home={'%s:%d' % x: h for x, h in H.items()}, usual=own.usual([t for _, L, t in R if L and t])), open(F, 'w')); c = collections.Counter(H.values()); print('sets', [(shelf.world.SHORT[i], n) for i, n in c.most_common()], 'mean mark', round(np.mean([max(q[0] for q in L) for L in S.values()]), 3), '->', round(np.mean([next(q[0] for q in S[x] if q[1] == h) for x, h in H.items()]), 3)); print(json.load(open(F))['usual'])
        if '-sets' in sys.argv: return
    D = json.load(open(F)); _B = D['usual']; out = a[0]; want = a[1:]; J = [(k, n, D['home'].get('%s:%d' % (k, n)), out) for k, n in J if (not want or k in want or '%s:%d' % (k, n) in want) and '%s:%d' % (k, n) in D['home']]; [os.makedirs(os.path.join(out, k), exist_ok=True) for k in {j[0] for j in J}]; R = {}
    with Pool(4) as p:
        for x, r in p.imap_unordered(job, J, chunksize=4):
            R[x] = r
            if 'err' in r: print(x, r['err'], flush=True)
    ok = [r for r in R.values() if 'file' in r]; f = os.path.join(out, 'built.pkl'); old = pickle.load(open(f, 'rb')) if os.path.exists(f) else {}; old.update(R); pickle.dump(old, open(f, 'wb')); q = lambda k: np.percentile([r['info'][k] for r in ok], (5, 50, 95)).astype(int).tolist(); L = collections.Counter(); [L.update({('drums' if a in 'AB' else a if a == 'cut' else 'notes'): c}) for r in ok for a, c in r['info']['lost'].items()]; e = np.array([r['info']['echoed'] for r in ok])
    print('built', len(ok), 'of', len(J), 'song bytes', q('song'), 'sample bytes', q('sample_bytes'), 'samples', q('samples'), 'free', q('free'), 'sounds replaced in', sum(bool(r['info']['slim']) for r in ok), 'songs', collections.Counter(min(9, len(r['info']['slim'])) for r in ok), 'echo of the chip', sum(r['info']['echo'] is not None for r in ok)); print('notes', sum(len(v) for r in ok for v in r['E'].values()), 'left out', dict(L), 'echo voice in %d of %d passages' % tuple(e.sum(0)), 'echo ms', np.percentile([r['info']['lag'] for r in ok if r['info']['lag']], (10, 50, 90)).round())


if __name__ == '__main__': main()

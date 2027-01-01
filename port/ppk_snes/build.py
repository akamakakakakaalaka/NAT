#!/usr/bin/env python3
"""build.py <plans.json> <out dir> [game or game:track ...]: the arrangements as SPC files, played by the driver of Jikkyou Powerful Pro Yakyuu 3.

Needs (your own files, nothing of them is in this repository): $KON (songs/656.pkl: the image with the driver; models/: world.py), $KCEO, and the directory of the Pocket pipeline as the working directory."""
import collections, functools, json, os, pickle, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import arrange as arr, kon, pack, plan, ppk, ref, sound, world
from kon import PITCH
TAIL = 2.5                                                                   # seconds a song without a loop may ring on


@functools.lru_cache(None)
def image(): return next(s for s in pickle.load(open(kon.W + '/songs/656.pkl', 'rb')) if 'V' in s)['m']


class Slim:
    """when the sounds don't fit in the memory: the ones heard least are played on the most similar of the others (first those that are not from the song's main game)"""
    def __init__(self, W, E, home):
        self.V = {i: g.V for i, g in W.G.items()}; self.E = E; self.home = home; self.changed = []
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
                c = max(((sound.near(x['V'].tone(k, x['root'], max(0, min(120, u['key'])), x['adsr']), u['tone']), k) for k, x in U.items() if k != h and x['P'] and u['mid'] + u['root'] - x['root'] <= PITCH + arr.TOP), default=None)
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


def echo_of(W, A):
    """the echo of the game most of the song comes from: as its songs set it"""
    c = collections.Counter(); [c.update({(x['m'].game, x['m'].n): x['b1'] - x['b0']}) for x in A.sp['sec']]; g = collections.Counter(); [g.update({i[0]: n}) for i, n in c.items()]; home = g.most_common(1)[0][0]; m = W.M[next(i for i, _ in c.most_common() if i[0] == home)]; e = m.echo
    return home, dict(mask=0, l=e['evl'], r=e['evr'], edl=min(e['edl'], 5), efb=e['efb']) if e['edl'] and (e['evl'] or e['evr']) and e['eon'] else None


def make(W, k, n, p, gain=None):
    """a plan -> dict(spc, E, A, loop, end, tempo, secs, info)"""
    s = ppk.Song(k, n, p.get('z', 1)); r = ppk.Read(s); P = [(W.M[tuple(map(int, x[2].split(':')))], x[3]) for x in p['plan']]; sp = plan.layout(r, P, [tuple(x[:2]) for x in p['plan']], p.get('own', ())); sp['gain'] = gain; A = arr.Arr(r, sp); E, loop, end, tp = A.events(); home, ec = echo_of(W, A)
    return finish(W, A, E, loop, end, tp, home, ec, tags(k, n, p, W))
def tags(k, n, p, W):
    c = collections.Counter(); [c.update({int(x[2].split(':')[0]): x[1]}) for x in p['plan']]; return dict(title='%02d %s' % (n, ref.L[k][n - 1]['label']), game=ppk.NAME[k].replace('Kun ', '-kun '), comment='after ' + ', '.join(world.TITLE[i] for i, _ in c.most_common()))
def seconds(tp, a, b):
    """driver ticks a..b in seconds"""
    T = [t for t, _ in tp] + [10 ** 9]; return sum(max(0, min(b, T[i + 1]) - max(a, T[i])) * 256 / 125 / v for i, (_, v) in enumerate(tp))
def finish(W, A, E, loop, end, tp, home, ec, tg):
    H = pack.Host(image()); E = {v: [dict(n) for n in N] for v, N in E.items() if N}; S = Slim(W, E, home); lost = 0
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


def loudness(q):
    """the sections by model song: [(first section, last, level in dB as played, level of the Pocket song's notes there)]"""
    import audio, tempfile
    with tempfile.NamedTemporaryFile(suffix='.spc', dir='/dev/shm') as f: f.write(q['spc']); f.flush(); y, _ = audio.play(dict(file=f.name, one=q['one'], rep=0, loop=None))
    A = q['A']; y = y.mean(1); y = y - np.convolve(y, np.ones(400) / 400, 'same') * .7; G = []; S = A.sp['sec']; r = A.r                       # the lowest notes count less, as for the ear
    for i, s in enumerate(S):
        if G and S[i - 1]['m'] is s['m']: G[-1][1] = i
        else: G.append([i, i])
    for g in G:
        a, b = S[g[0]]['b0'] * r.bt, S[g[1]]['b1'] * r.bt; t = [seconds(q['tempo'], 0, max(0, int((x + r.lead) / 2))) for x in (a, b)]; z = y[int(t[0] * 32000) + 900:int(t[1] * 32000) + 900]; e = sum((x['vel'] * x['vol']) ** 2 * min(b, x['e'], x['t'] + 48) - (x['vel'] * x['vol']) ** 2 * max(a, x['t']) for v in r.P.values() for x in v if a <= x['t'] < b); g += [10 * np.log10(np.mean(z ** 2) + 1e-3) if len(z) else 0, 10 * np.log10(max(e, 1e-3) / (b - a)), b - a]
    return G
def balanced(W, k, n, p):
    """where another model song takes over, the level may change only as it does in the Pocket song"""
    q = make(W, k, n, p); S = q['A'].sp['sec']; q['jump'] = None
    if len({id(s['m']) for s in S}) < 2: return q
    G0 = [0.] * len(S)
    for turn in range(3):
        L = loudness(q); w = np.array([g[4] for g in L], float); off = np.array([g[2] for g in L]); w[off < off.max() - 30] = 1e-9; src = np.array([g[3] for g in L]); src = np.clip(.5 * (src - np.average(src, weights=w)), -2.5, 2.5); d = off - src; d -= np.average(d, weights=w); d[w < 1e-6] = 0; q['jump'] = q['jump'] or float(np.abs(d).max())
        if np.abs(d).max() < 1.2 or turn == 2: break
        for g, x in zip(L, d):
            for i in range(g[0], g[1] + 1): G0[i] = float(np.clip(G0[i] - x * 12.5 / 6.02, -22, 14))
        j = q['jump']; q = make(W, k, n, p, [int(round(x)) for x in G0]); q['jump'] = j
    q['left'] = float(np.abs(d).max()); return q


_W = None
def job(a):
    k, n, p, out = a
    try:
        q = balanced(_W, k, n, p); d = os.path.join(out, k); f = os.path.join(d, '%02d %s.spc' % (n, ref.L[k][n - 1]['label'])); open(f, 'wb').write(q['spc']); E = {v: [{x: y for x, y in e.items() if x not in ('src', 'snd')} | dict(h=e['snd']['h'], tune=e['snd']['tune'], adsr=e['snd']['adsr'], spn=e['snd']['pan'], att=e['snd']['att']) for e in N] for v, N in q['E'].items()}
        return (k, n), dict(file=f, E=E, loop=q['loop'], end=q['end'], tempo=q['tempo'], one=q['one'], rep=q['rep'], info=dict(q['info'], jump=q.get('jump'), left=q.get('left')))
    except Exception as e:
        import traceback; return (k, n), dict(err=repr(e) + traceback.format_exc()[-700:])


def main():
    global _W
    from multiprocessing import Pool
    P = json.load(open(sys.argv[1])); out = sys.argv[2]; want = sys.argv[3:]; J = [(k, i + 1) for k in ppk.GAMES for i in range(len(ref.L[k]))]; J = [(k, n, P['%s:%d' % (k, n)], out) for k, n in J if 'plan' in P.get('%s:%d' % (k, n), {}) and (not want or k in want or '%s:%d' % (k, n) in want)]; [os.makedirs(os.path.join(out, k), exist_ok=True) for k in {j[0] for j in J}]
    _W = world.World(); ppk.learned(); R = {}
    with Pool(4) as p:
        for x, r in p.imap_unordered(job, J, chunksize=4):
            R[x] = r
            if 'err' in r: print(x, r['err'], flush=True)
    ok = [r for r in R.values() if 'file' in r]; f = os.path.join(out, 'built.pkl'); old = pickle.load(open(f, 'rb')) if os.path.exists(f) else {}; old.update(R); pickle.dump(old, open(f, 'wb')); q = lambda k: np.percentile([r['info'][k] for r in ok], (5, 50, 95)).astype(int).tolist()
    j = [(r['info']['jump'], r['info']['left']) for r in ok if r['info'].get('left') is not None]; print('level steps between models, dB: before %.1f, after %.1f (mean of the largest); above 2 dB: %d, %d' % (*np.mean(j, 0), *(np.array(j) > 2).sum(0))) if j else None
    print('built', len(ok), 'of', len(J), 'song bytes', q('song'), 'sample bytes', q('sample_bytes'), 'samples', q('samples'), 'free', q('free'), 'sounds replaced in', sum(bool(r['info']['slim']) for r in ok), 'songs', collections.Counter(min(9, len(r['info']['slim'])) for r in ok), 'echo', sum(r['info']['echo'] is not None for r in ok))


if __name__ == '__main__': main()

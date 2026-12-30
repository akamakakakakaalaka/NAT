"""Everything that is needed from the SNES sets of picks.json, once for all games.
usage: pool.py <work dir> samples      every unique sample: true root, use, level curve, what it is, overtones -> ten/snes/<set>.pkl
       pool.py <work dir> habits       drum, bass and backing bars and the set-up of every song -> ten/lib/<set>.pkl"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, glob, json, math, pickle, collections, time, numpy as np
from multiprocessing import Pool
H0 = os.path.dirname(os.path.abspath(__file__)); R0 = os.path.dirname(os.path.dirname(os.path.dirname(H0))); sys.path[:0] = [os.path.dirname(H0), R0 + '/gax/gm', R0 + '/gax', H0]
# their pitch is not what the key table says, or no steady pitch at all: not for tunes (found by ear and spectrum)
HAND = 'd5b164 1ecdc1 9f87dd 12879c ab398e 9e03a7 2011aa e0f4dd d3361f'.split()
G = {}


def first(a):
    import snd as SN; return SN.job((a, G['S'][a]))


def tuned(h): return G['T'].f(h)


def settled(h): return G['SE'].one(h)


def flaw(h):
    """a click at the end, or a second sound after a pause"""
    import snd as SN; s = G['S'][h]
    if s['loop'] >= 0: return h, ''
    x = SN.unroll(s['brr'], -1)[0].astype(float); pk = abs(x).max()
    if len(x) < 1500 or pk < 1: return h, ''
    t = min(400, len(x) // 8); a = abs(x[-t:]).max(); r = np.sqrt((x[-6 * t:-t] ** 2).mean()) + 1
    if a > 7 * r and a > .25 * pk: return h, 'click'
    if len(x) > 6000:
        w = 320; e = np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1)); m = e.max()
        for i in np.nonzero(e < .03 * m)[0]:
            if i > 0 and e[:i].max() > .5 * m and i + 3 < len(e) and e[i:].max() > .3 * m: return h, 'two sounds'
    return h, ''


def feat(h):
    import match as MT; s = dict(G['S'][h]); MT.sound(s); return h, {k: s[k] for k in ('H', 'B', 'raw', 'life', 'key')}


def par(f, K, n=4, c=24):
    with Pool(n) as p: return p.map(f, K, chunksize=c)


def samples(W):
    t = time.time(); tell = lambda *a: print('%4d s' % (time.time() - t), *a, flush=True); os.chdir(os.path.dirname(W)); import snd as SN
    S = SN.pool(); G['S'] = S; X = []
    for h, r in par(first, list(S)):
        if r is None: S.pop(h); continue
        S[h].update({k: v for k, v in r.items() if k != 'X'}); S[h]['x'] = len(X); X.append(r['X'])
    X = np.array(X, np.float32); tell(len(S), 'samples;', sum(s['pitched'] for s in S.values()), 'with a pitch'); os.chdir(W + '/snes'); pickle.dump(S, open('snd.pkl', 'wb'), 4)
    sys.argv = ['tune', '.']; import tune as T; G['T'] = T; R = [r for r in par(tuned, list(T.U)) if r]; json.dump({r[0]: round(r[2], 3) for r in R}, open('tune.json', 'w')); tell('second opinion on the root', collections.Counter(r[3] for r in R))
    import settle as SE; G['SE'] = SE; Q = par(settled, list(SE.T)); n = 0
    for h, m, why, key, off in Q: n += abs(m - S[h]['m0']) > .3; S[h]['m1'] = S[h]['m0']; S[h]['m0'] = float(m); S[h]['own'] = key; S[h]['off'] = off
    tell('settled:', n, 'roots moved by more than .3; off key', sum(q[4] > .5 for q in Q)); os.chdir(os.path.dirname(W)); B = collections.Counter()
    for h, w in par(flaw, list(S)): B[w] += 1; S[h]['bad'] = w or ('by hand' if h[:6] in HAND else 'off key' if S[h].get('off', 0) > .5 and S[h]['pitched'] else '')
    for h, d in par(feat, list(S)): S[h].update(d)
    tell('overtones, flaws', dict(B)); os.environ['OPENBLAS_NUM_THREADS'] = '4'; from train import Ear; E = Ear(W + '/ear'); P = E(X); V = E.emb(X); tell('labelled')
    for s in S.values(): s['P'] = P[s['x']]; s['V'] = V[s['x']]; [s.pop(k, None) for k in ('clip', 'x')]
    os.makedirs(W + '/ten/snes', exist_ok=True); by = collections.defaultdict(dict)
    for h, s in S.items():
        for i in s['uses']: by[i][h] = s
    for i, L in by.items(): pickle.dump({h: dict(s, uses={i: s['uses'][i]}) for h, s in L.items()}, open(W + '/ten/snes/%d.pkl' % i, 'wb'), 4)
    tell(len(by), 'sets written')


class Bank:
    """the samples of one set in the shape the older readers expect"""
    def __init__(s, S):
        s.S = S; s.P = {}; s.my = {}
        for h, v in S.items(): v['aff'] = v['P']; v['x'] = h; s.P[h] = v['P']; d = float(v['P'][128:].sum()); v['_d'] = ((d > .5 and not (v['pitched'] and v['lv'][4] > -6)) or not v['pitched'], int(v['P'][128:].argmax()), int(v['P'][:128].argmax()))
    def energy(s, h, m, env=None): return max(1e-6, s.S[h]['rms'] / 32768)


def habit(i):
    W = os.environ['WORK']; import arr as A, pat as PA, use as US; A.BK = Bank(pickle.load(open(W + '/ten/snes/%d.pkl' % i, 'rb'))); os.chdir(W + '/snes')
    try: r = dict(pat=PA.one(i)[1], use=US.one('sets/%d.pkl' % i)[1])
    except Exception as e: return i, repr(e)[:120], 0
    pickle.dump(r, open(W + '/ten/lib/%d.pkl' % i, 'wb'), 4); return i, len(r['use']), len(r['pat'])


def habits(W):
    os.environ['WORK'] = W; os.makedirs(W + '/ten/lib', exist_ok=True); I = sorted(int(os.path.basename(p)[:-4]) for p in glob.glob(W + '/ten/snes/*.pkl')); R = par(habit, I, c=2)
    print(len(R), 'sets,', sum(r[1] for r in R if not isinstance(r[1], str)), 'songs,', sum(r[2] for r in R), 'on a grid; none on a grid:', [r[0] for r in R if not r[2]], 'failed:', [r for r in R if isinstance(r[1], str)])


if __name__ == '__main__': dict(samples=samples, habits=habits)[sys.argv[2]](os.path.abspath(sys.argv[1]))

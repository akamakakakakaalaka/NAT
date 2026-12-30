"""How well each SNES sample stands in for each GBA sound, and which ten SNES games cover the whole collection best.
usage: match.py <work dir> table        -> ten/gba.pkl (sounds with class, harmonics, decay), ten/M.npy (score GBA sound x SNES sample)
       match.py <work dir> pick [ids that must be in ...]"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '3'
import sys, glob, pickle, json, math, collections, numpy as np
H0 = os.path.dirname(os.path.abspath(__file__)); R0 = os.path.dirname(os.path.dirname(os.path.dirname(H0)))
sys.path[:0] = [os.path.dirname(H0), R0 + '/gax/gm', R0 + '/gax', H0]
from aff import A, SUST
FPS = 59.7275; HB = [(1, 1), (2, 2), (3, 3), (4, 4), (5, 6), (7, 8), (9, 11), (12, 15), (16, 22), (23, 32)]


def harm(y, sr, f0, a=.02, b=.5):
    """level of the overtones (dB, loudest 0, floor -50) in ten bands"""
    w = y[int(a * sr):int(b * sr)]
    if len(w) < 256: w = y[:max(256, int(b * sr))]
    if f0 <= 0 or len(w) < 64 or not np.any(w): return np.full(len(HB), -50.)
    n = 1 << max(13, int(math.ceil(math.log2(max(len(w), 8 * sr / f0))))); S = np.abs(np.fft.rfft(w * np.hanning(len(w)), n)) ** 2; k = f0 * n / sr; r = max(1, int(k * .22)); o = []
    P = [S[max(0, int(h * k) - r):int(h * k) + r + 1].sum() if h * k + r < len(S) else 0. for h in range(1, 33)]
    for p, q in HB: o.append(sum(P[p - 1:q]))
    o = 10 * np.log10(np.array(o) / (max(o) + 1e-20) + 1e-5); return o


def bands(y, sr):
    """hits: share of eight frequency bands over the first 60 ms and the next 200 ms, and how fast it dies"""
    f0 = [0, 90, 180, 350, 700, 1500, 3200, 6500, 11025]; o = []
    for a, b in ((0, .06), (.06, .26)):
        w = y[int(a * sr):int(b * sr)]; w = np.concatenate([w, np.zeros(max(0, 1024 - len(w)))]); S = np.abs(np.fft.rfft(w * np.hanning(len(w)) if a else w * np.linspace(1, 0, len(w)))) ** 2; f = np.fft.rfftfreq(len(w), 1 / sr); o += [S[(f >= p) & (f < q)].sum() for p, q in zip(f0, f0[1:])]
    o = np.array(o); return 10 * np.log10(o / (o.max() + 1e-20) + 1e-4)


def life(l):
    """ticks until a level curve has lost 6, 12 and 24 dB from its top"""
    l = np.asarray(l, float); m = l.max() + 1e-9; i = int(l.argmax()); o = []
    for d in (6, 12, 24):
        q = np.nonzero(l[i:] < m * 10 ** (-d / 20))[0]; o.append(int(i + q[0]) if len(q) else 999)
    return o


def isdrum(u, p):
    d = float(p[128:].sum()); r = u['role']; tone = (r.get('poly', 0) + r.get('bass', 0) + r.get('top', 0)) / max(1, r.get('n', 1)); K = len([k for k, c in u['keys'].items() if c >= .04 * u['n']])
    if u['clear'] > .78 and life(u['held'])[1] > 60 and d < .7: return False                     # a held tone, even if it always plays the same key
    return bool(u['fixed'] or (tone < .1 and d > .3) or (u['clear'] < .6 and d > .35) or (d > .75 and u['clear'] < .8) or (d > .8 and K <= 2) or u['clear'] < .3)


def gba(W):
    from train import Ear
    E = Ear(W + '/ear'); out = []
    for p in sorted(glob.glob(W + '/gba/*.pkl')):
        g = pickle.load(open(p, 'rb')); h = pickle.load(open(W + '/ten/heard/' + os.path.basename(p), 'rb')); K = [k for k in g['inst'] if k in h]; X = np.array([h[k]['x'] for k in K]); P = E(X); V = E.emb(X)
        for k, pr, v in zip(K, P, V):
            u = g['inst'][k]; q = h[k]; y = np.asarray(u['clip'], float)
            out.append(dict(game=g['game'], k=k, h=u['h'], rec=q['rec'], n=u['n'], songs=u['songs'], P0=pr, V=v, midi=u['midi'], med=u['med'], off=u['off'], hz=u['hz'], clear=u['clear'], fixed=u['fixed'], role=u['role'], keys=u['keys'], dur=u['dur'], gates=u['gates'], offs=u['offs'], held=u['held'], rel=u['rel'], sec=q['sec'], loop=q['loop'], H=harm(y, 22050, u['hz'] or 0), B=bands(y, 22050), life=life(u['held'])))
    # the same recording in several instruments and games: one opinion about what it is
    R = collections.defaultdict(list)
    for e in out: R[e['rec']].append(e)
    for L in R.values():
        w = np.array([math.sqrt(e['n']) for e in L]); p = np.exp(sum(a * np.log(e['P0'] + 1e-4) for a, e in zip(w, L)) / w.sum())
        for e in L: e['P'] = p / p.sum()
    for e in out: e['drum'] = isdrum(e, e['P'])
    return out


def sound(s):
    """what the comparison needs from a sample: overtones, bands, its own level curve, how long it lasts, the key it is usually read at"""
    import snd as S
    x, ls = S.unroll(s['brr'], s['loop']); y = x.astype(float); r = s['med'] / 4096
    s['H'] = harm(y, 32000, s['hz'] if s['pitched'] else 0, 0, .8) if len(y) > 300 else np.full(len(HB), -50.)
    if s['pitched'] and ls >= 0 and len(x) < 6000: z = np.concatenate([y, np.tile(y[ls:], 1 + 9000 // max(1, len(y) - ls))]); s['H'] = harm(z, 32000, s['hz'], 0, .3)
    s['B'] = bands(s['clip'].astype(float), 22050)
    t = S.play(x, len(x), ls, 4096 * r, int(2.5 * 32000)); c = np.concatenate([[0], np.cumsum(t.astype(float) ** 2)]); w = 32000 / FPS; s['raw'] = np.array([math.sqrt(max(0, c[int(min(len(t), (i + 1.5) * w))] - c[int(max(0, (i - .5) * w))]) / (2 * w)) for i in range(int(2.4 * FPS))]); s['life'] = life(s['raw'])
    s['key'] = s['m0'] + 12 * math.log2(s['med'] / 4096)


def snes(W):
    from train import Ear
    P = pickle.load(open(W + '/ten/snd.pkl', 'rb')); X = np.load(W + '/ten/feats.npz')['X']; E = Ear(W + '/ear'); Q = E(X); V = E.emb(X)
    for h, s in P.items(): s['P'] = Q[s['x']]; s['V'] = V[s['x']]; sound(s)
    return P


def score(E, S, K):
    """score matrix GBA sounds x SNES samples (list of hashes K), 0..1"""
    PU = np.array([e['P'] for e in E]); PS = np.array([S[h]['P'] for h in K]); AA = A[:216, :216]
    su = np.sqrt((PU @ AA * PU).sum(1)); ss = np.sqrt((PS @ AA * PS).sum(1)); C = (PU @ AA.T @ PS.T) / su[:, None] / ss[None]
    VC = np.array([e['V'] for e in E]) @ np.array([S[h]['V'] for h in K]).T
    HU = np.array([e['H'] for e in E]); HS = np.array([S[h]['H'] for h in K]); BU = np.array([e['B'] for e in E]); BS = np.array([S[h]['B'] for h in K])
    M = np.zeros((len(E), len(K)), np.float32); drS = np.array([S[h]['P'][128:].sum() for h in K]); pit = np.array([S[h]['pitched'] and S[h]['clear'] > .6 for h in K]); m0 = np.array([S[h]['m0'] for h in K]); lifeS = np.array([S[h]['life'] for h in K], float); key = np.array([S[h]['key'] for h in K])
    mid = np.array([(b + a) / 2 for a, b in HB])
    for i, e in enumerate(E):
        c = np.clip(C[i], 0, 1); v = np.clip((VC[i] - .1) / .8, 0, 1)
        if e['drum']:
            d = np.sqrt((((BU[i] - BS) ** 2) * np.where(np.maximum(BU[i], BS) > -28, 1, .2)).mean(1)); t = np.exp(-(d / 11) ** 2); lf = np.exp(-(np.abs(np.log2((min(e['life'][1], 90) + 3) / (np.minimum(lifeS[:, 1], 90) + 3))) / 2.2) ** 2)
            M[i] = (.45 * c + .3 * t + .25 * v) * (.6 + .4 * lf) * np.where(drS > .25, 1, .55)
        else:
            f = (e['hz'] or 300) * mid; w = np.where(f < 7000, 1., .15) * np.array([1.3, 1.3, 1.2, 1.1, 1, .9, .8, .7, .5, .4]); w /= w.sum()
            a = HU[i]; g = ((a - HS) * w).sum(1) * .5; d = np.sqrt((((a - HS - g[:, None]) ** 2) * w * np.where(np.maximum(a, HS) > -34, 1, .25)).sum(1)); t = np.exp(-(d / 13) ** 2)
            k = e['midi'] if e['midi'] is not None else 60.; up = k - m0; r = np.where(up > 15, np.exp(-((up - 15) / 7) ** 2), 1) * np.where(up < -30, np.exp(-((up + 30) / 10) ** 2), 1); r *= np.exp(-(np.maximum(0, np.abs(k - key) - 12) / 24) ** 2)
            need = min(e['life'][1], e['gates'][1] + 4, 120); lf = np.clip(lifeS[:, 1] * 2 ** ((key - k) / 12 * .6) / max(4, need), 0, 1) ** .5
            M[i] = (.36 * c + .34 * t + .30 * v) * (.35 + .65 * lf) * r * np.where(pit, 1, .1)
    return M


def table(W):
    E = gba(W); S = snes(W); K = sorted(S); M = score(E, S, K); pickle.dump(E, open(W + '/ten/gba.pkl', 'wb'), 4); pickle.dump(S, open(W + '/ten/snd2.pkl', 'wb'), 4); np.save(W + '/ten/M.npy', M); json.dump(K, open(W + '/ten/K.json', 'w'))
    print(len(E), 'GBA sounds,', sum(e['drum'] for e in E), 'hits;', len(K), 'samples; best score median', np.median(M.max(1)).round(3))


def pick(W, must):
    E = pickle.load(open(W + '/ten/gba.pkl', 'rb')); S = pickle.load(open(W + '/ten/snd2.pkl', 'rb')); K = json.load(open(W + '/ten/K.json')); M = np.load(W + '/ten/M.npy'); ids = sorted({i for s in S.values() for i in s['uses']}); G = json.load(open(W + '/../idx/snes_index.json')); G = {str(i): (G[str(i)] if isinstance(G, dict) else G[i]) for i in ids}
    nm = lambda i: (G.get(str(i), {}).get('name', '') if isinstance(G.get(str(i)), dict) else str(G.get(str(i))))[:28]
    tot = collections.Counter(); [tot.update({e['game']: e['n'] * min(40, e['dur'])}) for e in E]; w = np.array([e['n'] * min(40, e['dur']) / tot[e['game']] for e in E]) ** .75; w /= w.sum()
    B = np.stack([np.where(np.array([[i in S[h]['uses'] for h in K]]), M, 0).max(1) for i in ids], 1); B = B ** 2
    print('alone:', sorted([(round(float(w @ B[:, j]), 3), i, nm(i)) for j, i in enumerate(ids)], reverse=True))
    ch = [ids.index(i) for i in must]; cur = B[:, ch].max(1) if ch else np.zeros(len(E))
    while len(ch) < 10:
        g = [(float(w @ np.maximum(cur, B[:, j])), j) for j in range(len(ids)) if j not in ch]; v, j = max(g); ch.append(j); cur = np.maximum(cur, B[:, j]); print(round(v, 4), ids[j], nm(ids[j]))
    ch = set(ch); f = lambda c: float(w @ B[:, list(c)].max(1)); best = f(ch); go = True                                          # swaps
    while go:
        go = False
        for a in [x for x in ch if ids[x] not in must]:
            for b in set(range(len(ids))) - ch:
                v = f(ch - {a} | {b})
                if v > best + 1e-5: print('swap', nm(ids[a]), '->', nm(ids[b]), round(v, 4)); ch = ch - {a} | {b}; best = v; go = True; break
            if go: break
    J = sorted(ch); own = B[:, J].argmax(1); print('all 25:', round(float(w @ B.max(1)), 4), 'ten:', round(best, 4))
    for a, j in enumerate(J): print(ids[j], nm(ids[j]), 'share of the music %.3f' % w[own == a].sum(), 'loss without it %.4f' % (best - f(ch - {j})))


if __name__ == '__main__':
    W = os.path.abspath(sys.argv[1]); os.chdir(os.path.dirname(W))
    table(W) if sys.argv[2] == 'table' else pick(W, [int(x) for x in sys.argv[3:]])

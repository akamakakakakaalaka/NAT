"""The one palette for all games: which samples of the ten SNES games are in it, and what each GBA sound becomes -> ten/pal.pkl
usage: pal.py <work dir> [melodic] [drums]
Every GBA sound gets up to eight candidates (sample, score); for drums also the reading speed that brings the sample's colour closest to the original's."""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '3'
import sys, json, pickle, math, collections, numpy as np
H0 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(H0), H0]
import env as EN, match as MT
from lib import TEN, NAME
# their pitch is not what the key table says, or no steady pitch at all: not for tunes
AVOID = 'd5b164 1ecdc1 9f87dd 12879c ab398e 9e03a7 2011aa e0f4dd d3361f'.split()


def fits(E, S, K, M, ok):
    from multiprocessing import Pool
    I = np.array_split(np.arange(len(E)), 32)
    with Pool(4) as p: return np.concatenate(p.map(part, [([E[i] for i in q], {h: {k: S[h][k] for k in ('raw', 'loop', 'key')} for h in K}, K, M[q], ok) for q in I], chunksize=1))


def part(a):
    """how well the hardware can follow each GBA level curve on each sample: lowers the score where attack or decay would be off"""
    E, S, K, M, ok = a; R = {}; F = np.ones_like(M)
    for j, h in enumerate(K):
        if ok[j]: R[j] = S[h]['raw'].astype(float), S[h]['loop'] >= 0, S[h]['key']
    for i, e in enumerate(E):
        w = np.asarray(e['held'], float); n = int(np.clip(e['gates'][2] + 3, 8, 120)); k = e['midi'] if e['midi'] is not None else 60.; J = [j for j in np.argsort(-M[i])[:40] if ok[j]]; ta = EN.attack(w)
        for j in J:
            raw, lp, key = R[j]; r = 1. if e['drum'] else 2 ** (np.clip(k - key, -30, 24) / 12); q = EN.stretch(raw, r, lp); tr = EN.attack(q)
            if e['drum']: a, b = EN.db(w[:40], -30), EN.db(q[:len(w[:40])], -30); d = float(np.maximum(0, a - b)[:30].mean()); F[i, j] = math.exp(-(d / 14) ** 2)
            else: d = EN.fit(w, q, n)[3]; F[i, j] = math.exp(-(d / 12) ** 2)
            F[i, j] *= math.exp(-(max(0, tr - ta - .03) / .25) ** 2)
        F[i, [j for j in range(len(K)) if j not in J]] = .8
    return F


def cover(M, w, n):
    """n samples that serve all sounds best (greedy, then swaps)"""
    B = np.maximum(0, M) ** 3; cur = np.zeros(len(M)); ch = []
    for _ in range(n): g = w @ np.maximum(cur[:, None], B); g[ch] = -1; j = int(g.argmax()); ch.append(j); cur = np.maximum(cur, B[:, j])
    return ch, float(w @ cur / (w @ B.max(1)))


def bright(y, sr): return MT.bands(np.asarray(y, float), sr)


def tuned(e, s, x, ls):
    """speed change (semitones) of a drum sample that brings its bands closest to the original's"""
    import snd as SN
    best = None
    for d in (0, -2, 2, -4, 4, -6, 6):
        y = SN.play(x, len(x), ls, s['med'] * 2 ** (d / 12), 9600); c = MT.bands(y.astype(float), 32000); q = float(np.sqrt((((c - e['B']) ** 2) * np.where(np.maximum(c, e['B']) > -28, 1, .2)).mean())) + .35 * abs(d)
        if best is None or q < best[0] - .3: best = (q, d)
    return best


def main(W, nm=120, nd=48):
    os.chdir(os.path.dirname(W)); import snd as SN
    E = pickle.load(open(W + '/ten/gba.pkl', 'rb')); S = pickle.load(open(W + '/ten/snd2.pkl', 'rb')); K = json.load(open(W + '/ten/K.json')); M = np.load(W + '/ten/M.npy')
    ok = np.array([any(i in S[h]['uses'] for i in TEN) and h[:6] not in AVOID and sum(S[h]['uses'][i]['n'] for i in TEN if i in S[h]['uses']) >= 8 for h in K]); M = np.where(ok[None], M, 0); F = fits(E, S, K, M, ok); np.save(W + '/ten/F.npy', F); Q = M * (.45 + .55 * F)
    w = np.array([e['n'] * min(40, e['dur']) for e in E], float); tot = collections.Counter()
    for e, v in zip(E, w): tot[e['game']] += v
    w = np.array([v / tot[e['game']] for e, v in zip(E, w)]) ** .7; dr = np.array([e['drum'] for e in E]); drS = np.array([S[h]['P'][128:].sum() for h in K]); P = {}
    for nme, sel, n in (('melodic', ~dr, nm), ('drums', dr, nd)): ch, sh = cover(Q[sel], w[sel], n); P[nme] = ch; print(nme, n, 'samples keep %.3f of the best possible fit' % sh)
    out = {}; X = {}
    for i, e in enumerate(E):
        ch = P['drums' if e['drum'] else 'melodic']; c = sorted(ch, key=lambda j: -Q[i, j])[:8]; L = []
        for j in c:
            d = 0
            if e['drum']:
                h = K[j]
                if h not in X: X[h] = SN.unroll(S[h]['brr'], S[h]['loop'])
                d = tuned(e, S[h], *X[h])[1]
            L.append((K[j], float(Q[i, j]), d))
        out[(e['game'], e['k'])] = L
    pickle.dump(dict(map=out, melodic=[K[j] for j in P['melodic']], drums=[K[j] for j in P['drums']]), open(W + '/ten/pal.pkl', 'wb'), 4); used = collections.Counter(); ent = np.array([out[(e['game'], e['k'])][0][1] for e in E])
    for e, v in zip(E, w):
        h = out[(e['game'], e['k'])][0][0]; u = {i: S[h]['uses'][i]['n'] for i in TEN if i in S[h]['uses']}; used[max(u, key=u.get)] += v
    print('fit of the first choice, percentiles 5/25/50:', np.percentile(ent[~dr], [5, 25, 50]).round(2), 'drums', np.percentile(ent[dr], [5, 25, 50]).round(2)); t = sum(used.values())
    for i, v in used.most_common(): print('  %-36s %.3f' % (NAME[i], v / t))


if __name__ == '__main__': main(os.path.abspath(sys.argv[1]), *map(int, sys.argv[2:]))

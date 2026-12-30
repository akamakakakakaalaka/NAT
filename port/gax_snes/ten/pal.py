"""The palette of every game: which samples of its own ten SNES games (picks.json) it uses, and what each of its GBA sounds becomes -> ten/pal/<game>.pkl
usage: pal.py <work dir> [game part]
Every GBA sound gets up to eight candidates (sample, score); for drums also the reading speed that brings the sample's colour closest to the original's.
The file also holds the drum, bass and backing bars of the ten games, their usual echo and a sound for held chords."""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, json, pickle, math, collections, numpy as np
from multiprocessing import Pool
H0 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(H0), H0]
import env as EN, match as MT
PICK = json.load(open(os.environ.get('PICKS', H0 + '/picks.json'))); KEYS = dict(K=36, S=38, H=42, O=46, C=49, R=51, T=45); NEAR = dict(K=(35, 41), S=(40, 39, 37), H=(44, 70, 82), O=(49, 51, 44), C=(57, 55, 52, 51, 46), R=(59, 53, 46, 49), T=(47, 48, 43, 50, 41))
PADS = (48, 49, 50, 51, 52, 89, 91, 92, 94, 95)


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


def tens(game):
    """the samples of a game's ten SNES games, their bars and set-ups"""
    I = PICK['picks'][game]; S = {}; pat = {}; use = {}
    for i in I:
        for h, s in pickle.load(open('work/ten/snes/%d.pkl' % i, 'rb')).items():
            if h in S: S[h]['uses'].update(s['uses'])
            else: S[h] = s
        L = pickle.load(open('work/ten/lib/%d.pkl' % i, 'rb')); pat[i] = L['pat']; use[i] = L['use']
    return I, S, pat, use


def everyone(Q, ch, w, home, ten, least=.035, loss=(.06, .1, .15)):
    """first choice of every sound among the chosen samples; a SNES game that would hardly be heard gets the sounds it does nearly as well as the best,
    if need be with a sample that was not chosen"""
    ch = np.array(ch); pick = ch[Q[:, ch].argmax(1)]; top = Q[:, ch].max(1); tot = w.sum(); own = {i: np.array([i in h for h in home]) for i in ten}
    share = lambda: {i: sum(w[e] * own[i][pick[e]] / len(home[pick[e]]) for e in range(len(Q))) / tot for i in ten}
    for lim in loss:
        for i in sorted(ten, key=lambda i: share()[i]):
            if not own[i].any(): continue
            q = np.where(own[i], Q, 0); j = q.argmax(1); d = top - q.max(1); s = share()
            for e in np.argsort(d + .02 * (w > 2 * least * tot)):
                if s[i] >= least: break
                if d[e] > lim or i in home[pick[e]]: continue
                o = max(home[pick[e]], key=lambda x: s[x])
                if s[o] - w[e] / tot < least: continue
                pick[e] = j[e]; s = share()
    return pick, share()


def echo(use):
    """delay, feedback and loudness of the echo as the ten games set it"""
    L = [g for u in use.values() for g in u.values() if g['echo'].get('edl', 0) and abs(g['echo'].get('evl', 0)) > 4 and abs(g['mvol'][0]) > 8]
    if len(L) < 12: return None
    W = 1 / np.array([sum(1 for g in L if g is x or g['echo'] == x['echo']) for x in L], float) ** .5; m = lambda f: float(np.average([f(g) for g in L], weights=W))
    return m(lambda g: min(8, g['echo']['edl'])), m(lambda g: min(100, abs(g['echo']['efb']))), m(lambda g: min(1.2, abs(g['echo']['evl']) / abs(g['mvol'][0]))) * 90


def one(a):
    game, nm, nd = a; import snd as SN; I, S, pat, use = tens(game); E = [e for e in pickle.load(open('work/ten/gba.pkl', 'rb')) if e['game'] == game] if G is None else G[game]
    K = sorted(h for h, s in S.items() if not s['bad'] and sum(u['n'] for u in s['uses'].values()) >= 8); ok = np.ones(len(K), bool); M = MT.score(E, S, K)
    F = part((E, {h: {k: S[h][k] for k in ('raw', 'loop', 'key')} for h in K}, K, M, ok)); Q = M * (.45 + .55 * F); w = np.array([e['n'] * min(40, e['dur']) for e in E], float) ** .7; w /= w.sum(); dr = np.array([e['drum'] for e in E]); home = [tuple(S[h]['uses']) for h in K]; out = {}; X = {}; info = dict(n=len(E), cand=len(K)); share = collections.Counter(); first = np.zeros(len(E))
    for nme, sel, n in (('melodic', ~dr, nm), ('drums', dr, nd)):
        if not sel.any(): continue
        ch, sh = cover(Q[sel], w[sel], min(n, len(K))); pick, s = everyone(Q[sel], ch, w[sel], home, I); ch += [int(j) for j in sorted(set(pick)) if j not in ch]; pick = [ch.index(j) for j in pick]; q = Q[np.ix_(sel, ch)]; info[nme] = round(sh, 3)
        for i, v in s.items(): share[i] += v * w[sel].sum()
        for e, r, p in zip(np.nonzero(sel)[0], q, pick):
            c = sorted(range(len(ch)), key=lambda j: (j != p, -r[j]))[:8]; L = []; first[e] = r[p]
            for j in c:
                h = K[ch[j]]; d = 0
                if E[e]['drum']:
                    if h not in X: X[h] = SN.unroll(S[h]['brr'], S[h]['loop'])
                    d = tuned(E[e], S[h], *X[h])[1]
                L.append((h, float(max(r[j], r.max() + .001) if j == p else r[j]), d))
            out[(game, E[e]['k'])] = L
    n = {h: sum(u['n'] for u in S[h]['uses'].values()) for h in K}; kit = {}
    for k, m in KEYS.items(): c = [((float(S[h]['P'][128 + m]) + .4 * sum(float(S[h]['P'][128 + x]) for x in NEAR[k])) * math.log(2 + n[h]), h) for h in K]; v, h = max(c); kit[k] = (h, float(S[h]['P'][128 + m] + .4 * sum(S[h]['P'][128 + x] for x in NEAR[k])))
    pad = [(float(sum(S[h]['P'][p] for p in PADS)) * min(1, n[h] / 60) * (1 if S[h]['brr'] and len(S[h]['brr']) > 300 else .6), h) for h in K if S[h]['pitched'] and S[h]['clear'] > .8 and S[h]['loop'] >= 0 and S[h]['lv'][4] > -7 and 50 < S[h]['key'] < 84]
    pad = max(pad) if pad else (0, None); keep = {k: v for k, v in S.items() if k in n}
    for s in keep.values(): s.pop('V', None); s.pop('cur', None); s.pop('pit', None)
    pickle.dump(dict(ten=I, S=keep, map=out, pat=pat, kit=kit, pad=pad[1] if pad[0] > .25 else None, echo=echo(use), E={(e['game'], e['k']): e for e in E}), open('work/ten/pal/%s.pkl' % game, 'wb'), 4)
    info.update(fit=np.average(first[~dr], weights=w[~dr]).round(3) if (~dr).any() else 0, low=np.percentile(first[~dr], 10).round(2) if (~dr).any() else 0, dfit=np.average(first[dr], weights=w[dr]).round(3) if dr.any() else 0, share={i: round(float(share[i]), 3) for i in I}, kit={k: round(v[1], 2) for k, v in kit.items()}, pad=round(pad[0], 2), echo=echo(use)); return game, info


G = None


def main(W, part='', nm=64, nd=28):
    global G
    os.chdir(os.path.dirname(W)); os.makedirs(W + '/ten/pal', exist_ok=True); G = collections.defaultdict(list)
    for e in pickle.load(open(W + '/ten/gba.pkl', 'rb')): G[e['game']].append(e)
    J = [g for g in G if part.lower() in g.lower()]; miss = {i for g in J for i in PICK['picks'][g] if not os.path.exists(W + '/ten/lib/%d.pkl' % i)}
    if miss: print('sets that are not read:', {i: PICK['names'][str(i)] for i in miss}); return
    with Pool(4) as p: R = dict(p.imap_unordered(one, [(g, nm, nd) for g in sorted(J, key=lambda g: -len(G[g]))], chunksize=1))
    json.dump(R, open(W + '/ten/pal.json', 'w'), default=str); f = lambda k: np.percentile([float(r[k]) for r in R.values() if r[k]], [5, 25, 50, 75]).round(3)
    print(len(R), 'palettes; fit', f('fit'), 'lowest tenth', f('low'), 'drums', f('dfit'), '| SNES games under 2 %:', sum(v < .02 for r in R.values() for v in r['share'].values()), 'without a pad', sum(float(r['pad']) <= .25 for r in R.values()), 'weak crash', sum(r['kit']['C'] < .15 for r in R.values()))
    for g, r in sorted(R.items(), key=lambda x: float(x[1]['fit']))[:12]: print('  %-46s fit %s low %s drums %s' % (g[:46], r['fit'], r['low'], r['dfit']), ' '.join('%s %.2f' % (PICK['names'][str(i)][:12], v) for i, v in sorted(r['share'].items(), key=lambda x: -x[1])))


if __name__ == '__main__': main(os.path.abspath(sys.argv[1]), *sys.argv[2:3])

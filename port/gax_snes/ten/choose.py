"""Do the ten SNES games of every GBA game have the sounds it needs? choose.py <work dir> [write]
The ten were picked by genre, setting and tone. If a sound of the game has no good stand-in in them, the pick that is missed least makes room for a set that
serves the game better, but only one that games of the same kind picked (those that share the most sets with it), at most three per game, and never the first
three picks. -> picks.json (with 'write'), a list of the changes"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, json, re, pickle, glob, collections, math, numpy as np
from multiprocessing import Pool
H0 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(H0), H0]
import match as MT
FILE = os.environ.get('PICKS', H0 + '/picks.json'); G = {}
GOOD, GAIN = .77, .02      # a list that serves its game this well stays as it is; a swap must win this much


def row(g):
    """best score of every set for every sound of a game, and the sounds' weight"""
    E = G['E'][g]; M = MT.score(E, G['S'], G['K']); w = np.array([e['n'] * min(40, e['dur']) for e in E], float) ** .7; w /= w.sum()
    return g, np.stack([M[:, G['of'][i]].max(1) if len(G['of'][i]) else np.zeros(len(E)) for i in G['I']], 1).astype(np.float32), w


def main(W, write=False):
    S = {}; of = {}
    for p in sorted(glob.glob(W + '/ten/snes/*.pkl')):
        i = int(os.path.basename(p)[:-4]); of[i] = []
        for h, s in pickle.load(open(p, 'rb')).items():
            if s['bad'] or s['uses'][i]['n'] < 8: continue
            S.setdefault(h, {k: s[k] for k in ('P', 'V', 'H', 'B', 'life', 'key', 'm0', 'pitched', 'clear')}); of[i].append(h)
    K = sorted(S); ix = {h: j for j, h in enumerate(K)}; I = sorted(of); G.update(S=S, K=K, I=I, of={i: np.array([ix[h] for h in L], int) for i, L in of.items()}, E=collections.defaultdict(list))
    for e in pickle.load(open(W + '/ten/gba.pkl', 'rb')): G['E'][e['game']].append(e)
    P = json.load(open(FILE)); N = P['names']; pk = P['picks']; print(len(I), 'sets', len(K), 'samples')
    with Pool(4) as p: R = {g: (B, w) for g, B, w in p.imap_unordered(row, sorted(G['E'], key=lambda g: -len(G['E'][g])), chunksize=1)}
    pos = {i: j for j, i in enumerate(I)}; val = lambda g, L: float(R[g][1] @ np.max([R[g][0][:, pos[i]] for i in L], 0)) if L else 0.; a0 = []; a1 = []; best = []; new = {}; log = []
    for g in sorted(pk):
        have = [i for i in pk[g] if i in pos and len(of[i]) >= 4]; lost = [i for i in pk[g] if i not in have]; v0 = v = val(g, have); like = sorted(pk, key=lambda q: -len(set(pk[q]) & set(pk[g])))[1:12]; C = collections.Counter(i for q in like if set(pk[q]) & set(pk[g]) for i in pk[q] if i in pos and i not in have and len(of[i]) >= 6); cur = list(have); ch = []
        while len(cur) < 10 and set(C) - set(cur): v, i = max((val(g, cur + [i]), i) for i in C if i not in cur); cur.append(i); ch.append(('filled in', N[str(i)]))
        for _ in range(3):
            o = [(val(g, [x for x in cur if x != a] + [b]), a, b) for a in cur[3:] for b in C if b not in cur and C[b] > 1] if v < GOOD else []
            if not o: break
            q, a, b = max(o)
            if q < v + GAIN: break
            cur[cur.index(a)] = b; v = val(g, cur); ch.append((N[str(a)], N[str(b)]))
        a0.append(v0); a1.append(v); best.append(val(g, I)); new[g] = cur; log.append((v - v0, g, round(v0, 3), round(v, 3), round(best[-1], 3), ch, [N[str(i)] for i in lost]))
    print('fit before %.3f after %.3f, with every set there is %.3f; worst tenth %.3f -> %.3f' % (np.mean(a0), np.mean(a1), np.mean(best), np.percentile(a0, 10), np.percentile(a1, 10)), '| games changed', sum(bool(l[5]) for l in log), 'changes', sum(len(l[5]) for l in log))
    for l in sorted(log, key=lambda l: -l[0])[:25]: print('  %-44s %.3f -> %.3f (%.3f)' % (l[1][:44], *l[2:5]), '; '.join('%s > %s' % c for c in l[5]), '| too small: ' + ', '.join(l[6]) if l[6] else '')
    for g in new:      # prototypes, additions and special editions have the ten of their game
        b = re.sub(r' (\((Prototypes|Japanese additions)\)|Special Edition)$', '', g); new[g] = list(new.get(b, new[g]))
    if write: P['picks'] = new; P['names'] = {str(i): N[str(i)] for i in sorted({x for v in new.values() for x in v})}; json.dump(P, open(FILE, 'w'), ensure_ascii=False, indent=0)


if __name__ == '__main__': main(os.path.abspath(sys.argv[1]), 'write' in sys.argv[2:])

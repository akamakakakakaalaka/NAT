"""Pairwise deep comparison of every distinct recording inside the mixed groups, to split each into sub-groups.
usage: python3 subgroups.py <out.jsonl> <groups,comma>"""
import sys, json, types, itertools, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
from member_check_lib import rate_of
from kit_check_lib import ncc_abs
C = json.load(open('../ms/clusters.json'))
done = set()
try:
    for l in open(sys.argv[1]): r = json.loads(l); done.add((r['g'], r['a'], r['b']))
except FileNotFoundError: pass
out = open(sys.argv[1], 'a')
def load(game, name, h):
    x = np.load(f'../ms/wav/{h}.npy').astype(float) / 32768
    return types.SimpleNamespace(i=0, name=f'{h} {game} {name}', x=x - x.mean(), rate=rate_of(game, name) or 8363, n=len(x), p=None)
for g in [int(v) for v in sys.argv[2].split(',')]:
    M = {}
    for game, name, h, n in C[g]['members']: M.setdefault(h, (game, name, n))
    hs = sorted(M, key=lambda h: -M[h][2])
    for a, b in itertools.combinations(hs, 2):          # a is the longer one
        if (g, a, b) in done: continue
        T = load(*M[a][:2], a); U = load(*M[b][:2], b); base = T.rate / U.rate
        t = deep.highpass(T.x[:min(len(T.x), 4096)], 0.15)
        def at(c):
            s = base * 2 ** (c / 1200); y = match.stretch(U.x[:int((len(t) + 2048) / s) + 64], s)
            return (ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048)) if len(y) >= 64 else -1), s
        best = (-1, base, 0)
        for c in range(-3600, 3601, 100):
            v, s = at(c)
            if v > best[0]: best = (v, s, c)
        for c in range(best[2] - 75, best[2] + 76, 25):
            v, s = at(c)
            if v > best[0]: best = (v, s, c)
        try: o, _ = deep.compare(T, U.x, best[1], None)
        except Exception as e: o = {'verdict': f'error {e}', 'detail': None, 'cover': None}
        r = dict(g=g, a=a, b=b, ncc=round(float(best[0]), 3), stretch=round(float(best[1]), 4), detail=o.get('detail'), cover=o.get('cover'), verdict=o['verdict'])
        out.write(json.dumps(r) + '\n'); out.flush()

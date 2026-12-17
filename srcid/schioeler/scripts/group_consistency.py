"""For each of the 81 groups, deep-compare every distinct member recording with the group's longest member
(either polarity, +/- 3 octaves), to find groups that mix different recordings.
usage: python3 group_consistency.py <out.jsonl> [groups,comma]"""
import sys, json, types, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
from member_check_lib import rate_of
from kit_check_lib import ncc_abs
C = json.load(open('../ms/clusters.json'))
gs = [int(g) for g in sys.argv[2].split(',')] if len(sys.argv) > 2 else range(81)
done = set()
try:
    for l in open(sys.argv[1]): r = json.loads(l); done.add((r['g'], r['b']))
except FileNotFoundError: pass
out = open(sys.argv[1], 'a')
def load(game, name, h):
    x = np.load(f'../ms/wav/{h}.npy').astype(float) / 32768
    return types.SimpleNamespace(i=0, name=f'{h} {game} {name}', x=x - x.mean(), rate=rate_of(game, name) or 8363, n=len(x), p=None)
for g in gs:
    M = {}
    for game, name, h, n in C[g]['members']: M.setdefault(h, (game, name, n))
    if len(M) < 2: continue
    rh = max(M, key=lambda h: M[h][2]); T = load(M[rh][0], M[rh][1], rh)
    t = deep.highpass(T.x[:min(len(T.x), 4096)], 0.15)
    for h, (game, name, n) in M.items():
        if h == rh or (g, h) in done: continue
        U = load(game, name, h); base = T.rate / U.rate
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
        r = dict(g=g, label=C[g]['label'], rep=rh, rep_game=M[rh][0], b=h, game=game, name=name, n=n, ncc=round(float(best[0]), 3),
                 stretch=round(float(best[1]), 4), detail=o.get('detail'), cover=o.get('cover'), verdict=o['verdict'])
        out.write(json.dumps(r) + '\n'); out.flush()
        print(g, C[g]['label'], '|', game[:30], name, '|', r['ncc'], r['stretch'], r['detail'], r['cover'], r['verdict'][:40], flush=True)

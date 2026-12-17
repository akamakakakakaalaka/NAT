"""Deep-compare members of group A with members of cluster B (both from ../ms/wav), with their catalogue rates.
usage: python3 pair_check.py <groupA> <clusterB>"""
import sys, json, types, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
from member_check_lib import rate_of
from kit_check_lib import ncc_abs
C = json.load(open('../ms/clusters.json'))
def mems(g):
    out = {}
    for game, name, h, n in C[g]['members']:
        if h in out: continue
        x = np.load(f'../ms/wav/{h}.npy').astype(float) / 32768
        out[h] = types.SimpleNamespace(i=g, name=f'{h} {game[:30]} {name}', x=x - x.mean(), rate=rate_of(game, name) or 8363, n=len(x), p=None)
    return out
A, B = mems(int(sys.argv[1])), mems(int(sys.argv[2]))
for ha, T in A.items():
    t = deep.highpass(T.x[:min(len(T.x), 4096)], 0.15)
    for hb, U in B.items():
        base = T.rate / U.rate; best = (-1, base)
        R = int(__import__("os").environ.get("RANGE", "1200"))
        for c in range(-R, R + 1, 25):
            s = base * 2 ** (c / 1200); y = match.stretch(U.x[:int((len(t) + 2048) / s) + 64], s)
            if len(y) < 64: continue
            v = ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048))
            if v > best[0]: best = (v, s)
        o, _ = deep.compare(T, U.x, best[1], None)
        print(T.name, '<->', U.name, '| ncc', round(best[0], 3), 'stretch', round(best[1], 3), '| detail', o['detail'], 'cover', o['cover'], '|', o['verdict'][:60], flush=True)

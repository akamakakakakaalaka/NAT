"""Re-run the deep comparator on pairs judged 'different', starting it at octave stretches (0.25-4) and at the stretch
the high-passed correlation picked: the high-pass search misses low, thumpy sounds (kicks, congas).
usage: python3 recheck_pairs.py <in.jsonl> <out.jsonl> [skip groups]"""
import sys, json, types, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import deep
C = json.load(open('../ms/clusters.json'))
skip = {int(g) for g in sys.argv[3].split(',')} if len(sys.argv) > 3 else set()
def L(h):
    x = np.load(f'../ms/wav/{h}.npy').astype(float) / 32768; return x - x.mean()
def same(r): return r['verdict'].startswith(('identical', 'same')) or (r['verdict'].startswith('probably') and (r['detail'] or 0) >= 0.6)
done = set()
try:
    for l in open(sys.argv[2]): r = json.loads(l); done.add((r['g'], r['a'], r['b']))
except FileNotFoundError: pass
fo = open(sys.argv[2], 'a')
for l in open(sys.argv[1]):
    r = json.loads(l)
    a, b = r.get('a', r.get('rep')), r['b']
    if r['g'] in skip or same(r) or (r['g'], a, b) in done: continue
    xa, xb = L(a), L(b)
    if len(xb) > len(xa): a, b, xa, xb = b, a, xb, xa
    T = types.SimpleNamespace(i=0, name=a, x=xa, rate=8363, n=len(xa), p=None)
    best = None
    for s0 in sorted({0.25, 0.5, 1.0, 2.0, 4.0, r['stretch'], 1 / r['stretch']}):
        try: o, _ = deep.compare(T, xb, s0, None)
        except Exception: continue
        if best is None or (o['detail'] or -9) > (best[1]['detail'] or -9): best = (s0, o)
    if best is None: continue
    o = best[1]
    rec = dict(g=r['g'], a=a, b=b, s0=best[0], stretch=round(o['stretch'], 4), detail=o['detail'], cover=o['cover'], verdict=o['verdict'], before=r['verdict'][:30])
    fo.write(json.dumps(rec, default=float) + '\n'); fo.flush()
    print(r['g'], a[:6], b[:6], rec['s0'], rec['stretch'], rec['detail'], rec['cover'], rec['verdict'][:40], flush=True)

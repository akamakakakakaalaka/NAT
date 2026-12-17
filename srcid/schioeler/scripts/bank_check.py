"""Groups vs product-bank samples (bank/<md5(key)>.npz from credited game rips), wide stretch search + deep check.
usage: python3 bank_check.py <groups,comma> <key regex> [top]   (prints positives and the best few per group)"""
import os, sys, re, json, glob, hashlib, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
from kit_check_lib import ncc_abs
gs = [int(x) for x in sys.argv[1].split(',')]; rx = re.compile(sys.argv[2], re.I); top = int(sys.argv[3]) if len(sys.argv) > 3 else 10
IDX = {}
for f in glob.glob('bank/index_*.jsonl'):
    for l in open(f):
        r = json.loads(l)
        if r.get('n') and rx.search(r['key']): IDX[r['key']] = r
cands = []
for k in IDX:
    p = f"bank/{hashlib.md5(k.encode()).hexdigest()}.npz"
    if not os.path.exists(p): continue
    z = np.load(p); d = z['data'].astype(float); o = z['offs']; nm = z['names']
    for j in range(len(o) - 1):
        x = d[o[j]:o[j + 1]]
        if len(x) < 64: continue
        cands.append((k, str(nm[j]) if j < len(nm) else str(j), x - x.mean()))
print(len(IDX), 'archives,', len(cands), 'samples', flush=True)
for T in [T for T in match.TARGETS if T.i in gs]:
    t = deep.highpass(T.x[:min(len(T.x), 4096)], 0.15); sc = []
    for ci, (k, nm, x) in enumerate(cands):
        base = T.rate / 8363; best = (-1, base, 0)
        def at(c):
            s = base * 2 ** (c / 1200); y = match.stretch(x[:int((len(t) + 2048) / s) + 64], s)
            if len(y) < 64: return -1, s
            return ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048)), s
        for c in range(-3600, 3601, 100):
            v, s = at(c)
            if v > best[0]: best = (v, s, c)
        c0 = best[2]
        for c in range(c0 - 75, c0 + 76, 25):
            v, s = at(c)
            if v > best[0]: best = (v, s, c)
        sc.append((best[0], best[1], ci))
    sc.sort(reverse=True)
    for v, s, ci in sc[:top]:
        k, nm, x = cands[ci]
        try: o, _ = deep.compare(T, x, s, None)
        except Exception as e: print('ERR', repr(e)[:60]); continue
        print(T.i, T.name, '|', k[-60:], nm, '|', round(v, 3), round(s, 3), o['detail'], '|', o['verdict'][:50], flush=True)

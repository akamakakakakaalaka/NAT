"""Fast scan of every product-bank sample (bank/*.npz, credited game rips) against the targets in SBM_ONLY, then the
deep comparator on the best hits per target and archive.
usage: SBM_ONLY=... python3 bank_fast.py <out.jsonl> [gate=0.75] [per_target=40]"""
import os, sys, json, glob, collections, types, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, match_fast, deep
out = sys.argv[1]; gate = float(sys.argv[2]) if len(sys.argv) > 2 else 0.75; per = int(sys.argv[3]) if len(sys.argv) > 3 else 40
keys = {}
for f in glob.glob('bank/index_*.jsonl'):
    for l in open(f): r = json.loads(l); keys[__import__('hashlib').md5(r['key'].encode()).hexdigest()] = r
hits = collections.defaultdict(list); n = 0
for p in sorted(glob.glob('bank/*.npz')):
    h = os.path.basename(p)[:-4]; k = keys.get(h, {}).get('key', h)
    z = np.load(p); d = z['data'].astype(np.float32); o = z['offs']; nm = z['names']
    for j in range(len(o) - 1):
        x = d[o[j]:o[j + 1]]
        if len(x) < 64 or not np.any(x): continue
        n += 1
        for t, v in match_fast.score(x).items():
            if len(v) == 4 and v[0] >= gate: hits[t].append((v[0], float(v[1]), k, str(nm[j]) if j < len(nm) else str(j), p, j))
print(n, 'samples;', {t: len(v) for t, v in hits.items()}, flush=True)
TT = {T.i: T for T in match.TARGETS}
with open(out, 'w') as fo:
    for t, L in hits.items():
        L.sort(key=lambda r: -r[0]); seen = collections.Counter(); m = 0
        for sc, st, k, nmj, p, j in L:
            if seen[k] >= 2 or m >= per: continue
            seen[k] += 1; m += 1
            z = np.load(p); x = z['data'][z['offs'][j]:z['offs'][j + 1]].astype(float); x = x - x.mean()
            try: o, _ = deep.compare(TT[t], x, st, None)
            except Exception as e: print('ERR', t, k, e, flush=True); continue
            r = dict(target=t, name=TT[t].name, key=k, sample=nmj, score=round(sc, 4), stretch=round(st, 4), detail=o['detail'], cover=o['cover'], verdict=o['verdict'])
            fo.write(json.dumps(r, default=float) + '\n'); fo.flush()
            if not o['verdict'].startswith('diff'): print(t, TT[t].name, '|', k[:70], nmj, '|', sc, o['detail'], o['verdict'][:40], flush=True)

"""Deep same-recording check of module-scan hits, reading samples from local module copies.
usage: python3 deep_mod_hits.py <hits.jsonl> <module dir> <out.jsonl> [min_score=0.70] [per_target=8]
Local files are named <md5(modland path)[:12]>_<basename with _ for spaces>."""
import os, sys, json, glob, hashlib, subprocess, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
hits, mdir, out = sys.argv[1:4]; smin = float(sys.argv[4]) if len(sys.argv) > 4 else 0.70; per = int(sys.argv[5]) if len(sys.argv) > 5 else 8
done = set()
if os.path.exists(out):
    for l in open(out): r = json.loads(l); done.add((r['target'], r['path'], r['sample'], r['n']))
H = []
for l in open(hits):
    r = json.loads(l); H += [h for h in r.get('hits', []) if h['score'] >= smin]
best = {}
for h in H:
    k = (h['target'], h['path'], h['sample'], h['n'])
    if k not in best or h['score'] > best[k]['score']: best[k] = h
bt = {}
for k, h in sorted(best.items(), key=lambda kv: -kv[1]['score']):
    if k in done: continue
    if len(bt.setdefault(k[0], [])) < per: bt[k[0]].append(h)
P = [h for v in bt.values() for h in v]; print(len(P), 'to check', flush=True)
cache = {}
def samples(path):
    if path in cache: return cache[path]
    p = path.split('/', 1)[1]; f = os.path.join(mdir, hashlib.md5(p.encode()).hexdigest()[:12] + '_' + os.path.basename(p).replace(' ', '_'))
    b = subprocess.run(['./modsmp', f], capture_output=True, timeout=120).stdout; o = 0; d = {}
    while o < len(b):
        e = b.index(b'\n', o); name, ln, c5, flg, lps, lpe = b[o:e].decode('latin1').split('\t'); ln = int(ln); o = e + 1
        d.setdefault((name, ln), np.frombuffer(b[o:o + 4 * ln], np.float32).copy()); o += 4 * ln
    cache[path] = d; return d
with open(out, 'a') as fo:
    for h in P:
        t = h['target']; d = samples(h['path'])
        x = d.get((h['sample'], h['n']))
        if x is None: x = next((v for (nm, ln), v in d.items() if ln == h['n']), None)  # names may differ in padding
        if x is None: print('noaudio', h['path'], h['sample'], h['n']); continue
        f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
        try: o, _ = deep.compare(TT[t], x.astype(float), float(h['stretch']), f0)
        except Exception as e: print('ERR', h['sample'], repr(e)[:100], flush=True); continue
        o.update(target=t, path=h['path'], sample=h['sample'], n=h['n'], scan_score=h['score'])
        fo.write(json.dumps(o, default=float) + '\n'); fo.flush()
        print(t, round(h['score'], 3), '|', o['verdict'][:44], '|', o['detail'], '|', h['path'][8:], h['sample'], flush=True)

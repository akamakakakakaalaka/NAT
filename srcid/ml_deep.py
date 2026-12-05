"""Deep-check Modland module hits. usage: python3 ml_deep.py <hits.jsonl> <min_score> <per_target_top> <out.jsonl>"""
import os, sys, json, collections, numpy as np, warnings, urllib.parse
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, segcorr, refetch, scan_mods
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
hf, smin, top, outf = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
done = set()
if os.path.exists(outf): done = {(json.loads(l)['target'], json.loads(l)['path'], json.loads(l).get('n')) for l in open(outf)}
by = collections.defaultdict(list)
for l in open(hf):
    r = json.loads(l)
    for h in r.get('hits', []):
        if h['score'] >= smin: by[h['target']].append(dict(h, _path=r['_path']))
todo = []
for t, L in by.items():
    L.sort(key=lambda h: -h['score']); seen = set()
    for h in L:
        k = (h['_path'], h['n'])
        if k in seen: continue
        seen.add(k); todo.append(h)
        if len(seen) >= top: break
print(len(todo), 'to check', flush=True)
for h in todo:
    t = h['target']; p = h['_path']
    if (t, p, h['n']) in done: continue
    href = 'https://ftp.modland.com/pub/modules/' + urllib.parse.quote(p.split('/', 1)[1])
    f = refetch.fetch(href)
    scan_mods.B = os.environ.get('MODSMP', scan_mods.B); smp, _ = scan_mods.extract(f, dict(path='x/' + p.split('/', 2)[2]))
    cands = [(i, n, x) for i, (n, x) in enumerate(smp) if len(x) == h['n']]
    best = None
    for i, n, x in cands:
        f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
        try: o, arrs = deep.compare(TT[t], np.asarray(x, np.float32), float(h['stretch']), f0)
        except Exception as e: print('ERR', repr(e)[:80]); continue
        if best is None or o['detail_hp'] > best[0]['detail_hp']: best = (o, arrs, i, n)
    if not best: print('nosample', p); continue
    o, arrs, i, n = best
    key = f"ml_{t}_{abs(hash((p, i))) % 10**10}"
    np.savez_compressed(f'deep/arr/{key}.npz', t=arrs[0], y=arrs[1], tl=arrs[2], yq=arrs[3], fit=arrs[4])
    o.update(path=p, src='modland', sample=f'#{i + 1} {n}', n=h['n'], date=None, arr=key, scan_score=h['score'])
    try: o['seg'] = segcorr.summary(o)
    except Exception: pass
    with open(outf, 'a') as fo: fo.write(json.dumps(o, default=float) + '\n')
    print(t, h['score'], '|', o['verdict'][:44], '| hp', o['detail_hp'], 'ap', o.get('detail_ap'), '| seg', (o.get('seg') or {}).get('attack'), (o.get('seg') or {}).get('tail'), '|', p[-50:], o['sample'], flush=True)

"""Deep-check scan hits in credited games for untraced targets (any date; post-SBM copies still point at a source
via their sheet credits). usage: python3 cred_deep.py <sel.json> <worker> <nworkers> <out.jsonl>"""
import os, sys, json, numpy as np, warnings, collections
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, refetch, segcorr
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
sel = json.load(open(sys.argv[1])); w, nw, outf = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
done = set()
for f in ['deep/results.jsonl', 'deep/results_fix.jsonl', 'deep/probe.jsonl', 'deep/ganbaru.jsonl'] + [f'deep/results_cred{i}.jsonl' for i in range(8)]:
    if os.path.exists(f):
        for l in open(f):
            try: r = json.loads(l); done.add((r.get('target'), r['path']))
            except Exception: pass
# group by archive so each download is used for all its targets; order archives by best rank
byarc = collections.defaultdict(list)
for h in sel: byarc[h['_path']].append(h)
arcs = sorted(byarc, key=lambda a: min(h['rank'] for h in byarc[a]))
arcs = [a for i, a in enumerate(arcs) if i % nw == w]
for a in arcs:
    for h in sorted(byarc[a], key=lambda h: h['rank']):
        t = h['target']
        if (t, a) in done: continue
        try:
            smp, x = refetch.get(h)
            if x is None: print('noaudio', a[-60:], flush=True); continue
            f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
            o, arrs = deep.compare(TT[t], x, float(h['stretch']), f0)
        except Exception as e:
            print('ERR', a[-60:], repr(e)[:100], flush=True); continue
        key = f"cred_{t}_{abs(hash((a, h.get('sample')))) % 10**10}"
        np.savez_compressed(f'deep/arr/{key}.npz', t=arrs[0], y=arrs[1], tl=arrs[2], yq=arrs[3], fit=arrs[4])
        o.update(path=a, src=h['src'], sample=h.get('sample'), date=h['date'], arr=key, scan_score=h['score'])
        try: o['seg'] = segcorr.summary(o)
        except Exception: pass
        with open(outf, 'a') as f: f.write(json.dumps(o, default=float) + '\n')
        print(t, h['date'], h['score'], '|', o['verdict'][:44], '| hp', o['detail_hp'], 'ap', o.get('detail_ap'), '| seg', (o.get('seg') or {}).get('attack'), (o.get('seg') or {}).get('tail'), '|', a[-55:], flush=True)
print('DONE worker', w, flush=True)

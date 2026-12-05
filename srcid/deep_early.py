"""Deep-check only the scan hits that could move a sample's earliest copy: per target, unchecked hits >= min score dated
before that target's current earliest firm copy (or before SBM's release when no copy outside the GAX games is known).
usage: python3 deep_early.py [min_score=0.85] [dry]"""
import sys, json, collections
sys.path.insert(0, '.')
import deep_hits
SBM = '2004-10-27'
def limits():
    s = json.load(open('deep/final_summary.json'))
    return {int(k): min(((v.get('earliest') or {}).get('date') or SBM), SBM) for k, v in s.items()}
if __name__ == '__main__':
    smin = float(sys.argv[1]) if len(sys.argv) > 1 else 0.85
    L = limits(); allp = []
    for t, d in sorted(L.items()):
        P = [h for h in deep_hits.plan([t], smin, d) if h['date'] < d]
        allp += P
    print(len(allp), 'hits', collections.Counter(h['target'] for h in allp).most_common(), collections.Counter(h['src'] for h in allp), flush=True)
    if len(sys.argv) > 2: sys.exit()
    import deep_hits as D, refetch, deep, segcorr, numpy as np, os
    allp.sort(key=lambda h: (h['date'], -h['score']))
    for h in allp:
        t = h['target']
        try:
            smp, x = refetch.get(h)
            if x is None: print('noaudio', h['_path'][-60:]); continue
            f0 = D.INFO[t]['f0'] if D.INFO[t]['voiced'] > 0.5 else None
            o, arrs = deep.compare(D.TT[t], x, float(h['stretch']), f0)
        except Exception as e:
            print('ERR', h['_path'][-60:], repr(e)[:100], flush=True); continue
        key = f"fix_{t}_{abs(hash((h['_path'], h.get('sample')))) % 10**10}"
        np.savez_compressed(f'deep/arr/{key}.npz', t=arrs[0], y=arrs[1], tl=arrs[2], yq=arrs[3], fit=arrs[4])
        o.update(path=h['_path'], src=h['src'], sample=h.get('sample'), date=h['date'], arr=key, scan_score=h['score'])
        try: o['seg'] = segcorr.summary(o)
        except Exception: pass
        with open('deep/results_fix.jsonl', 'a') as f: f.write(json.dumps(o, default=float) + '\n')
        print(t, h['date'], h['score'], '|', o['verdict'][:44], '| hp', o['detail_hp'], 'ap', o.get('detail_ap'), '| seg', (o.get('seg') or {}).get('attack'), (o.get('seg') or {}).get('tail'), '|', h['_path'][-55:], flush=True)

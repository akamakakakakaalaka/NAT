"""Deep same-recording check of scan hits that have not been deep-compared yet.
usage: [SRCID_HITS=extra.jsonl,...] python3 deep_hits.py <targets,comma> <min_score> <max_date> [out=deep/results_fix.jsonl] [per_path=1]
Takes the best not-yet-checked hit per (archive, target) from every hits file, oldest first."""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, refetch, segcorr
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
POOLS = ['deep/results.jsonl', 'deep/probe.jsonl', 'deep/ganbaru.jsonl', 'deep/results_fix.jsonl', 'deep/perc_verify.jsonl']
def norm_date(d):
    d = str(d or '')
    import re
    m = re.match(r'(\d\d)/(\d\d)/(\d\d)$', d)
    if m: return ('19' if int(m.group(3)) > 50 else '20') + m.group(3) + '-' + m.group(1) + '-' + m.group(2)
    return d.replace('/', '-')
def plan(targets, smin, dmax, per=1):
    done = set()
    for f in POOLS:
        if os.path.exists(f):
            for l in open(f):
                r = json.loads(l); done.add((r.get('target'), r['path']))
    best = {}
    base = () if os.environ.get('SRCID_HITS_ONLY') else (('hits_joshw.jsonl', 'joshw'), ('hits_vgm.jsonl', 'vgm'), ('hits_mods.jsonl', 'mods'), ('hits_n64.jsonl', 'n64'), ('hits_fix.jsonl', None))
    for f, kind in base + tuple((f, None) for f in os.environ.get('SRCID_HITS', '').split(',') if f):
        if not os.path.exists(f): continue
        for l in open(f):
            r = json.loads(l); k = kind or r.get('kind')
            path = r['_path'][4:] if k == 'n64' and r['_path'].startswith('usf/') and False else r['_path']
            for h in r.get('hits', []):
                if h['target'] not in targets or h['score'] < smin: continue
                d = norm_date(h.get('date') or r.get('date') or (r.get('meta') or {}).get('date'))
                if not d or d > dmax or (h['target'], path) in done: continue
                key = (h['target'], path)
                best.setdefault(key, []).append(dict(h, _path=path, src=k, date=d))
    out = []
    for key, hs in best.items():
        hs.sort(key=lambda h: -h['score']); seen = set()
        for h in hs:
            if h.get('sample') in seen: continue
            seen.add(h.get('sample')); out.append(h)
            if len(seen) >= per: break
    out.sort(key=lambda h: (h['date'], -h['score']))
    return out
if __name__ == '__main__':
    targets = [int(a) for a in sys.argv[1].split(',')]; smin = float(sys.argv[2]); dmax = sys.argv[3]
    outf = sys.argv[4] if len(sys.argv) > 4 else 'deep/results_fix.jsonl'; per = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    POOLS.append(outf)
    P = plan(targets, smin, dmax, per)
    if os.environ.get('SHARD'):
        i_, n_ = map(int, os.environ['SHARD'].split('/')); P = [h for k, h in enumerate(sorted(P, key=lambda h: h['_path'])) if hash(h['_path']) % n_ == i_]
        P.sort(key=lambda h: (h['date'], -h['score']))
    import shutil, glob as _g
    def _cachegc():
        tot = sum(os.path.getsize(f) for f in _g.glob('cache/**', recursive=True) if os.path.isfile(f))
        if tot > 3 << 30:
            for f in sorted((f for f in _g.glob('cache/**', recursive=True) if os.path.isfile(f)), key=os.path.getmtime)[:-20]:
                try: os.unlink(f)
                except OSError: pass
    if os.environ.get('SRCID_FILTER'):
        import re; P = [h for h in P if re.search(os.environ['SRCID_FILTER'], h['_path'])]
    print(len(P), 'hits to check', flush=True)
    for k_, h in enumerate(P):
        t = h['target']
        if k_ % 25 == 0: _cachegc()
        try:
            smp, x = refetch.get(h)
            if x is None: print('noaudio', h['_path'][-60:]); continue
            f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
            o, arrs = deep.compare(TT[t], x, float(h['stretch']), f0)
        except Exception as e:
            print('ERR', h['_path'][-60:], repr(e)[:100], flush=True); continue
        key = f"fix_{t}_{abs(hash((h['_path'], h.get('sample')))) % 10**10}"
        np.savez_compressed(f'deep/arr/{key}.npz', t=arrs[0], y=arrs[1], tl=arrs[2], yq=arrs[3], fit=arrs[4])
        o.update(target=t, path=h['_path'], src=h['src'], sample=h.get('sample'), date=h['date'], arr=key, scan_score=h['score'])
        try: o['seg'] = segcorr.summary(o)
        except Exception: pass
        with open(outf, 'a') as f: f.write(json.dumps(o, default=float) + '\n')
        print(t, h['date'], h['score'], '|', o['verdict'][:44], '| hp', o['detail_hp'], 'ap', o.get('detail_ap'), '| seg', (o.get('seg') or {}).get('attack'), (o.get('seg') or {}).get('tail'), '|', h['_path'][-55:], flush=True)

"""Deep pass: for every SBM target, group identical candidate files, verify representatives with deep.compare.
Order: earliest groups first (to find the earliest true copy) and highest-score groups (to find ear-to-ear copies).
Output: deep/results.jsonl (one line per evaluated candidate), deep/arr/<target>_<k>.npz for plots."""
import sys, os, json, collections, numpy as np, warnings, traceback, re
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, refetch
from concurrent.futures import ProcessPoolExecutor
INFO = json.load(open('sbm/info.json')); T = {t.i: t for t in match.TARGETS}
os.makedirs('deep/arr', exist_ok=True)
FILES = [('mods', 'hits_mods.jsonl'), ('vgm', 'hits_vgm.jsonl'), ('joshw', 'hits_joshw.jsonl'), ('n64', 'hits_n64.jsonl')]
def dt(h):
    d = h.get('date') or h.get('year') or ''
    d = str(d) if d else ''
    m = re.match(r'(\d{4})(?:-(\d\d))?(?:-(\d\d))?', d)
    if not m:
        m2 = re.search(r'\((\d{4})', h['_path']); return (m2.group(1) if m2 else '9999')
    return '-'.join(g for g in m.groups() if g)
def pools():
    P = collections.defaultdict(list)
    for src, f in FILES:
        for l in open(f):
            r = json.loads(l)
            for h in r.get('hits', []):
                h = dict(h, src=src, _path=r['_path']); h['d'] = dt(h); P[h['target']].append(h)
    return P
def plan(P, n_top=25, n_early=25, minscore=0.80):
    jobs = collections.defaultdict(list)     # (src,path) -> [(target, hit, group_info)]
    groups_out = {}
    for t, hs in P.items():
        G = collections.defaultdict(list)
        for h in hs: G[(h['n'], round(h['score'], 3))].append(h)
        groups = []
        for k, m in G.items():
            m.sort(key=lambda h: h['d']); groups.append(dict(key=list(k), score=m[0]['score'], first=m[0], size=len(m),
                       members=[(h['d'], h['_path'], h.get('sample', '')) for h in m[:40]]))
        groups.sort(key=lambda g: -g['score'])
        sel = groups[:n_top]
        early = sorted([g for g in groups if g['score'] >= minscore], key=lambda g: g['first']['d'])[:n_early]
        if len([g for g in groups if g['score'] >= minscore]) < 5:     # weak targets: best available
            early = groups[:n_top + n_early]
        seen = set(); chosen = []
        for g in sel + early:
            if id(g) in seen: continue
            seen.add(id(g)); chosen.append(g)
        groups_out[t] = [dict(score=g['score'], size=g['size'], first=(g['first']['d'], g['first']['_path'], g['first'].get('sample', '')), members=g['members']) for g in chosen]
        for g in chosen:
            h = g['first']; jobs[(h['src'], h['_path'])].append((t, h, dict(size=g['size'], members=g['members'][:12])))
    return jobs, groups_out
def work(arg):
    (src, path), items = arg; out = []
    for t, h, gi in items:
        try:
            smp, x = refetch.get(h)
            if x is None: out.append(dict(target=t, path=path, src=src, sample=h.get('sample'), error='no audio')); continue
            Tt = T[t]; f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
            o, arrs = deep.compare(Tt, x, h['stretch'], f0)
            o.update(path=path, src=src, sample=h.get('sample'), date=h['d'], scan_score=h['score'], group=gi)
            key = f"{t}_{abs(hash((path, h.get('sample'), h['n'])))%10**10}"
            np.savez_compressed(f'deep/arr/{key}.npz', t=arrs[0], y=arrs[1], tl=arrs[2], yq=arrs[3], fit=arrs[4])
            o['arr'] = key; out.append(o)
        except Exception as e:
            out.append(dict(target=t, path=path, src=src, sample=h.get('sample'), error=repr(e)[:200]))
    return out
if __name__ == '__main__':
    P = pools(); jobs, groups = plan(P)
    json.dump(groups, open('deep/groups.json', 'w'), default=str)
    out = 'deep/results.jsonl'; done = set()
    if os.path.exists(out):
        for l in open(out):
            r = json.loads(l); done.add((r['src'], r['path'], r['target'], r.get('sample')))
    todo = []
    for k, items in jobs.items():
        items = [i for i in items if (k[0], k[1], i[0], i[1].get('sample')) not in done]
        if items: todo.append((k, items))
    print(len(jobs), 'archives', sum(len(v) for v in jobs.values()), 'comparisons;', len(todo), 'archives to do', flush=True)
    W = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    with ProcessPoolExecutor(W) as ex, open(out, 'a') as f:
        for k, res in enumerate(ex.map(work, todo)):
            for r in res: f.write(json.dumps(r, default=float) + '\n')
            f.flush()
            if k % 20 == 0: print(k, len(todo), flush=True)

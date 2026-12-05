"""Cross-check copies of one SBM sample found in several games against each other at their own (higher) fidelity:
if the hi-fi copies are the same recording as each other, and one of them sits in a game the sheet credits to
product P, the attribution of SBM's sample to P is firmer.
usage: python3 xcheck.py <target> <src|path|sample> ...   (src = joshw/n64/gax/vgm/mods)
Writes deep/xcheck_<target>.json (pairwise verdicts, fidelity of each copy)."""
import sys, os, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, refetch
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
class Fake:
    def __init__(s, x, name, i):
        x = np.asarray(x, float); s.x = x - x.mean(); s.n = len(x); s.rate = 22050; s.i = i; s.name = name
def load(spec):
    src, path, smp = spec.split('|')
    if src == 'sbm': return TT[int(path)].x
    out = refetch.samples_of(src, path, smp if src == 'vgm' else None)
    if smp.startswith('#'): return out[int(smp[1:])][1]
    c = [x for k, x in out if k == smp]
    return c[0] if c else None
if __name__ == '__main__':
    t = int(sys.argv[1]); specs = sys.argv[2:]
    X = {}
    for sp in specs:
        x = load(sp)
        if x is None: print('missing', sp); continue
        X[sp] = np.asarray(x, float)
    T = TT[t]; pT = match.f0_cps(T.x)
    ST = {}
    for f in ('deep/results.jsonl', 'deep/ganbaru.jsonl', 'deep/probe.jsonl', 'deep/results_fix.jsonl'):
        if os.path.exists(f):
            for l in open(f):
                r = json.loads(l)
                if r.get('target') == t: ST[(r['path'], str(r.get('sample')))] = r['stretch']
    info = {}
    for sp, x in X.items():
        p = match.f0_cps(x)
        _, pth, smp = sp.split('|')
        if smp.startswith('#') and len(sys.argv) > 0: ST.setdefault((pth, smp), ST.get((pth, '')))
        rel = 1.0 if sp.startswith('sbm|') else ((p / pT) if p and pT and INFO[t]['voiced'] > 0.5 else ST.get((pth, smp)) or ST.get((pth, 'None' if not smp else smp)))
        info[sp] = dict(n=len(x), f0_cps=p, band_edge=round(deep.band_edge(x), 3), bits=deep.resolution_bits(x) if hasattr(deep, 'resolution_bits') else None,
                        rel_rate=rel)
        print(sp.split('|')[1][-60:], info[sp])
    # length of SBM's sample expressed in each copy's samples
    res = []
    keys = list(X)
    for a in keys:
        for b in keys:
            if a == b: continue
            ia, ib = info[a], info[b]
            if not (ia['rel_rate'] and ib['rel_rate']): continue
            na = int(T.n / ia['rel_rate'])
            # reference window: where SBM's sample sits in copy a (found by aligning SBM to a)
            o, _ = deep.compare(T, X[a], ia['rel_rate'], INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None)
            st, off = o['stretch'], o['offset']
            a0 = max(0, int(off / st))
            ref = X[a][a0:a0 + max(na, 256)]
            F = Fake(ref, 'copy', t)
            s0 = ib['rel_rate'] / ia['rel_rate']
            try:
                r, _ = deep.compare(F, X[b], s0, None)
            except Exception as e:
                print('ERR', repr(e)[:80]); continue
            row = dict(ref=a, cand=b, verdict=r['verdict'], detail_hp=r['detail_hp'], detail_ap=r.get('detail_ap'), common=r['common'],
                       seg=r.get('seg'), cover=r['cover'], ref_len=len(ref))
            res.append(row)
            print(f"{a.split('|')[1][-38:]:38s} <- {b.split('|')[1][-38:]:38s} {r['verdict'][:40]:40s} hp {r['detail_hp']} ap {r.get('detail_ap')} seg {r.get('seg')}")
    json.dump(dict(target=t, info=info, pairs=res), open(f'deep/xcheck_{t}.json', 'w'), default=float, indent=1)

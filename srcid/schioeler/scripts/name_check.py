"""Deep-compare every sample of a local SoundFont whose name matches a pattern against one target, without the fast
matcher: the stretch starts from the pitch ratio (or 1) at octaves -2..+2, and the best fine detail per sample is kept.
usage: SBM_ONLY=<t> python3 name_check.py <target> <sf2> <regex> <out.jsonl>"""
import os, sys, re, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep, sf2
t = int(sys.argv[1]); src = sys.argv[2]; pat = re.compile(sys.argv[3], re.I); out = sys.argv[4]
INFO = json.load(open('sbm/info.json')); T = {x.i: x for x in match.TARGETS}[t]
f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
d = sf2.read(src); seen = set(); rows = []
for s in d['shdr']:
    nm = s['name'].strip(); k = (s['start'], s['end'])
    if nm == 'EOS' or k in seen or s['end'] - s['start'] < 256 or not pat.search(nm): continue
    seen.add(k)
    x = d['smpl'][s['start']:s['end']].astype(np.float32) / 32768
    pc = match.f0_cps(x - x.mean()); base = (pc / T.p) if (pc and T.p) else 1.0
    best = None
    for o in (-2, -1, 0, 1, 2):
        try: r, _ = deep.compare(T, x, base * 2 ** o, f0)
        except Exception as e: continue
        if best is None or (r.get('detail') or -9) > (best.get('detail') or -9): best = r
    if best is None: continue
    best.update(target=t, file=os.path.basename(src), sample=nm, n=int(s['end'] - s['start']))
    rows.append(best)
    print(f"{nm:28s} {best['verdict'][:40]:40s} detail {best.get('detail') or 0:.3f} ncc {best['ncc']:.3f} s {best['stretch']:.3f}", flush=True)
with open(out, 'a') as fo:
    for r in rows: fo.write(json.dumps(r, default=float) + '\n')
print('NAME_CHECK_DONE', len(rows))

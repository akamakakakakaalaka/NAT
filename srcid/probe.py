"""Targeted, exhaustive check of one archive against chosen SBM samples (used for games the sound-sources sheet credits
with a candidate source preset): every sample is scored with a low gate + the mid-sample window, the best few per target
go through the full same-recording comparison.  usage: python3 probe.py <src> <path> <targets,comma> [k]"""
import os, sys, json, numpy as np, warnings
os.environ['SRCID_GATE'] = '0.5'; os.environ['SRCID_MID'] = '1'
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match_fast, match, deep, refetch, segcorr
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
def probe(src, path, targets, k=4, date='?'):
    smp = refetch.samples_of(src, path); res = {t: [] for t in targets}
    for name, x in smp:
        if len(x) < 64: continue
        sc = match_fast.score(np.asarray(x, np.float32))
        for t in targets:
            v = sc.get(t)
            if v: res[t].append((v[0], float(v[1]), name, x))
    out = []
    for t in targets:
        for s, st, name, x in sorted(res[t], key=lambda r: -r[0])[:k]:
            f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
            try: o, arrs = deep.compare(TT[t], x, st, f0)
            except Exception as e: print('ERR', name, e); continue
            key = f"probe_{t}_{abs(hash((path, name))) % 10**10}"
            np.savez_compressed(f'deep/arr/{key}.npz', t=arrs[0], y=arrs[1], tl=arrs[2], yq=arrs[3], fit=arrs[4])
            o.update(path=path, src=src, sample=name, date=date, arr=key, scan_score=round(s, 3)); o['verdict'] = deep.verdict(o)
            o['seg'] = segcorr.summary(o); out.append(o)
            print(t, INFO[t]['name'], name[-34:], '| scan', round(s, 3), '|', o['verdict'], '| hp', o['detail_hp'], 'ap', o.get('detail_ap'), '| seg', o['seg']['attack'], o['seg']['tail'], flush=True)
    with open(os.environ.get('PROBE_OUT', 'deep/probe.jsonl'), 'a') as f:
        for o in out: f.write(json.dumps(o, default=float) + '\n')
    return out
if __name__ == '__main__':
    probe(sys.argv[1], sys.argv[2], [int(a) for a in sys.argv[3].split(',')], int(sys.argv[4]) if len(sys.argv) > 4 else 4, sys.argv[5] if len(sys.argv) > 5 else '?')

"""Run the deep same-recording comparison on the top closest-sounding candidates (perc_top.json), so a copy the
waveform scan missed would still be caught, and the closest-sounding pick gets the full detail breakdown."""
import sys, os, json, pickle, glob, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, refetch
S = __import__('os').environ.get('SRCID_SCRATCH', '..')
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
P = json.load(open('deep/perc_top.json'))
GAX = {}
def audio(src, path, n):
    if src == 'gax':
        if not GAX:
            for p in glob.glob(S + '/gaxsim/data/*.pkl'):
                d = pickle.load(open(p, 'rb')); GAX['GAX/' + d['name']] = d
        return (np.frombuffer(GAX[path]['samples'][n], np.uint8).astype(np.float32) - 128) / 128
    smp = refetch.samples_of(src, path, n if src == 'vgm' else None)
    c = [x for k, x in smp if k == n]
    return c[0] if c else None
if __name__ == '__main__':
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    out = open('deep/perc_verify.jsonl', 'w')
    for t, rows in sorted(P.items(), key=lambda kv: int(kv[0])):
        t = int(t); f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
        rows = [r for r in rows if not (r[4] == 'gax' and r[0] < 1.0)]   # byte-identical GAX copies are already known
        for row in rows[:k]:
            d, ds, de, s, src, path, n, date = row[:8]
            try:
                x = audio(src, path, n)
                if x is None: continue
                o, arrs = deep.compare(TT[t], x, float(s), f0)
            except Exception as e:
                print('ERR', path, repr(e)[:80]); continue
            key = f"perc_{t}_{abs(hash((path, n))) % 10**10}"
            np.savez_compressed(f'deep/arr/{key}.npz', t=arrs[0], y=arrs[1], tl=arrs[2], yq=arrs[3], fit=arrs[4])
            o.update(path=path, src=src, sample=n, date=date, perc=[d, ds, de], arr=key, group=dict(size=row[8] if len(row) > 8 else 1, members=[]))
            out.write(json.dumps(o, default=float) + '\n'); out.flush()
            print(t, INFO[t]['name'][:12], date, path[-50:], '|', o['verdict'], 'hp', o['detail_hp'], 'ap', o.get('detail_ap'), 'common', o['common'], flush=True)

"""Re-check corpus candidates against a cleaner reference: a GAX sibling that holds the same recording at a higher rate.
The wider band (up to the sibling's Nyquist) exposes fine detail that SBM's 1.76 kHz band hides.
usage: python3 hiref.py <target> <gax game name> <gax sample key>"""
import sys, os, json, pickle, glob, numpy as np, warnings, collections
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, refetch, deep_run
S = __import__('os').environ.get('SRCID_SCRATCH', '..')
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
class Ref:  # duck-types match.Target for deep.compare
    def __init__(s, t, x, rate, name):
        s.i = t; s.name = name; s.x = x - x.mean(); s.rate = rate; s.n = len(x)
        s.p = None
def main(t, game, key):
    gx = [r for r in map(json.loads, open('deep/gax_results.jsonl')) if r['target'] == t and r['sample'] == key][0]
    d = [pickle.load(open(p, 'rb')) for p in glob.glob(S + '/gaxsim/data/*.pkl')]
    d = [x for x in d if x['name'] == game][0]
    x = (np.frombuffer(d['samples'][key], np.uint8).astype(float) - 128) / 128
    s_ref = gx['stretch']; rate = INFO[t]['rate'] / s_ref
    ref = Ref(t, x, rate, INFO[t]['name'] + ' [hi-fi ref: ' + game + ']')
    if TT[t].p: ref.p = TT[t].p / s_ref          # period in reference samples
    f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
    R = [r for r in map(json.loads, open('deep/results.jsonl')) if r.get('target') == t and 'verdict' in r]
    P = deep_run.pools()[t]; hix = {(h['src'], h['_path'], h.get('sample')): h for h in P}
    out = open(f'deep/hiref_{t}.jsonl', 'w')
    for r in sorted(R, key=lambda r: -r['scan_score']):
        h = hix.get((r['src'], r['path'], r.get('sample')))
        if not h: continue
        try:
            smp, y = refetch.get(h)
            if y is None: continue
            o, arrs = deep.compare(ref, y, r['stretch'] / s_ref, f0)
        except Exception as e:
            print('ERR', r['path'], repr(e)[:100]); continue
        o.update(path=r['path'], src=r['src'], sample=r.get('sample'), date=r['date'], sbm_verdict=r['verdict'],
                 sbm_detail_hp=r['detail_hp'], ref=game, ref_rate=round(rate))
        out.write(json.dumps(o, default=float) + '\n'); out.flush()
        print(f"{r['date']:10s} {deep_run.re.sub(r'^.*?/', '', r['path'])[:55]:55s} sbm:[{r['verdict'][:22]:22s} hp {r['detail_hp']:.3f}] "
              f"hi-fi:[{o['verdict'][:22]:22s} hp {o['detail_hp']:.3f} band {o['common_band_hz']}Hz cv {o['fir_cv_snr_db']}]", flush=True)
if __name__ == '__main__':
    main(int(sys.argv[1]), sys.argv[2], sys.argv[3])

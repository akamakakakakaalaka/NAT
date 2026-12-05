"""Deep-compare every SBM target with the matching samples in the other GAX (Shin'en engine) games on disk.
Also measures whether a sibling copy is genuinely higher fidelity (real content above SBM's 1.76 kHz band),
so it can serve as a cleaner reference for checking the corpus candidates."""
import sys, os, json, glob, pickle, collections, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep
S = __import__('os').environ.get('SRCID_SCRATCH', '..')
INFO = json.load(open('sbm/info.json')); T = {t.i: t for t in match.TARGETS}
# GBA release dates (first release, any region); month precision where the day is not certain
DATES = {
 'Crash Bandicoot 2 - N-Tranced': '2003-01', 'Extreme Skate Adventure': '2003-08', 'Kill Switch': '2003-10',
 'SpongeBob SquarePants - Battle for Bikini Bottom': '2003-10-31', 'Cat in the Hat, The': '2003-11',
 'Cat in the Hat, The (AQTE)': '2003-11', 'Mighty Beanz - Pocket Puzzles': '2004-10',
 'Maya the Bee - Sweet Gold': '2005-04', 'Ford Racing 3': '2005-08', 'Scooby-Doo! - Unmasked': '2005-09',
 'SpongeBob SquarePants - Lights, Camera, Pants!': '2005-10', 'Chicken Little': '2005-10',
 'Harry Potter and the Goblet of Fire': '2005-11', 'Bibi und Tina - Ferien auf dem Martinshof (Germany)': '2005-11',
 'Over the Hedge': '2006-05', 'Monster House': '2006-07', 'Ant Bully, The': '2006-07',
 'Bibi Blocksberg - Der Magische Hexenkreis (Germany)': '2006-09', 'Camp Lazlo - Leaky Lake Games': '2006-10',
 'American Dragon - Jake Long - Rise of the Huntsclan': '2006-10', 'Sims 2, The - Pets': '2006-10',
 'Over the Hedge - Hammy Goes Nuts!': '2006-10', 'Rayman - Raving Rabbids': '2006-12',
 'Wilden Fussball-Kerle, Die - Entscheidung im Teufelstopf (Germany)': '2006', 'Enchanted - Once Upon Andalasia': '2007-11',
}
def load():
    D = {}
    for p in glob.glob(S + '/gaxsim/data/*.pkl'):
        d = pickle.load(open(p, 'rb')); D[d['name']] = d
    return D
if __name__ == '__main__':
    D = load()
    R = [json.loads(l) for l in open('hits_gax.jsonl')]
    os.makedirs('deep/arr', exist_ok=True); out = open('deep/gax_results.jsonl', 'w')
    for r in R:
        g = r['_path'][4:]
        for h in r['hits']:
            if h['score'] < 0.80: continue
            t = h['target']; b = D[g]['samples'][h['sample']]
            x = (np.frombuffer(b, np.uint8).astype(np.float32) - 128) / 128
            f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
            o, arrs = deep.compare(T[t], x, h['stretch'], f0)
            # genuine extra bandwidth: share of the sibling's energy above SBM's Nyquist (in SBM pitch frame)
            st = o['stretch']
            if st < 0.9:
                hi = deep.highpass(np.asarray(x, float), min(0.95, st))     # above SBM Nyquist after pitch alignment
                o['above_sbm_band_db'] = round(10 * np.log10(max((hi @ hi) / max(float(x @ x), 1e-20), 1e-12)), 1)
            o.update(path=r['_path'], src='gax', sample=h['sample'], date=DATES.get(g, '?'), scan_score=h['score'],
                     group=dict(size=1, members=[]), cand_native_rate=round(INFO[t]['rate'] / st))
            key = f"gax_{t}_{h['sample']}"
            np.savez_compressed(f'deep/arr/{key}.npz', t=arrs[0], y=arrs[1], tl=arrs[2], yq=arrs[3], fit=arrs[4])
            o['arr'] = key; out.write(json.dumps(o, default=float) + '\n')
            print(t, INFO[t]['name'][:14], g[:40], o['date'], round(h['score'], 3), 'st', o['stretch'], o['verdict'],
                  'hp', o['detail_hp'], 'ap', o.get('detail_ap'), 'cv', o['fir_cv_snr_db'], o['env_fit_cv_snr_db'],
                  'above', o.get('above_sbm_band_db'), flush=True)

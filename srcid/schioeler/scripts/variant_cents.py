"""pitch of every catalog copy relative to its group's reference recording (sbm/NN), in cents (+ = higher):
attack-correlation search over +-1 octave in 10-cent steps, refined to 2 cents; f0 ratio when both are pitched"""
import os, sys, json, math, glob, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, os.getcwd()); sys.path.insert(0, '../ms')
import numpy as np, soundfile as sf
import deep
from v2_search import at
CI = json.load(open('bm/catalog_index.json'))
out = json.load(open('bm/variant_cents.json')) if os.path.exists('bm/variant_cents.json') else {}
seen = {}
for g, v in CI.items():
    for r in v['presets']: seen.setdefault((r['cid'], r['hash']), r)
todo = [k for k in seen if f'{k[0]}|{k[1]}' not in out]
print(len(seen), 'copies,', len(todo), 'to measure', flush=True)
for i, (cid, h) in enumerate(todo):
    f = sorted(glob.glob(f'sbm/{cid:02d}_*.wav'))[0]; t, _ = sf.read(f)
    if t.ndim > 1: t = t[:, 0]
    x = np.load(f'../ms/wav/{h}.npy').astype(float) / 32768
    if len(x) == len(t) and np.allclose(x, t, atol=1e-3): out[f'{cid}|{h}'] = dict(cents=0.0, ncc=1.0); continue
    th = deep.highpass(t[:1024], 0.15)
    vals = [(at(th, x, 2 ** (k / 1200), 2048), k) for k in range(-1200, 1201, 10)]
    v0, k0 = max(vals)
    v1, k1 = max((at(th, x, 2 ** (k / 1200), 2048), k) for k in np.arange(k0 - 10, k0 + 11, 2))
    # stretch s plays the copy s times longer, i.e. 1200*log2(s) cents lower: the copy is k1 cents higher than the reference
    out[f'{cid}|{h}'] = dict(cents=round(float(k1), 1), ncc=round(float(v1), 3))
    if i % 200 == 0:
        print(i, cid, h, out[f'{cid}|{h}'], flush=True); json.dump(out, open('bm/variant_cents.json', 'w'))
json.dump(out, open('bm/variant_cents.json', 'w'))
import collections
print('done', len(out), collections.Counter(round(v['cents'] / 100) * 100 for v in out.values()).most_common(12))
print('weak (ncc<0.6):', sum(v['ncc'] < 0.6 for v in out.values()))

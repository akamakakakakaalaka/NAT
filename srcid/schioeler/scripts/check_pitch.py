"""pitch check of an upgraded SoundFont: each melodic replacement, at the game's root key, against the game sample (cents)"""
import sys, os, json, csv, math
sys.path.insert(0, os.getcwd()); sys.path.insert(0, '../ms')
import numpy as np, sf2
from recreate import yin_f0
CI = json.load(open('bm/catalog_index.json'))
sfp, game = sys.argv[1], sys.argv[2]
rows = {r['preset']: r for r in CI[game]['presets']}
d = sf2.read(sfp); S = d['shdr']; P = sf2.presets(d)
slot = {(p['bank'], p['prog']): p for p in P}
out = []
for t in csv.DictReader(open(sfp.replace('GM-GS Upgraded.sf2', 'GM-GS map.csv'))):
    if t['bank'] == '128' or t['kind'] == 'original': continue
    p = slot[(int(t['bank']), int(t['program']))]; z = p['insts'][0]['zones'][0]; s = S[z['sample']]
    y = np.array(d['smpl'][s['start']:s['end']], float); r = rows[t['preset']]
    xg = np.load(f"../ms/wav/{r['hash']}.npy").astype(float)
    fg = yin_f0(xg, 8363); fr = yin_f0(y, s['rate'])
    if not fg or not fr: out.append((t['preset'], t['kind'], None)); continue
    rk = z['gens'].get('58', z['gens'].get(58, s['root']))
    at_root = fr * 2 ** ((r['root'] - rk) / 12 + s['corr'] / 1200)
    c = 1200 * math.log2(at_root / fg); cm = (c + 600) % 1200 - 600
    out.append((t['preset'], t['kind'], t['sample'][:20], round(c), round(cm)))
for o in out: print(*o)
ok = [o for o in out if o[2] is not None and len(o) > 3]
print('within 50 cents (mod octave):', sum(abs(o[4]) <= 50 for o in ok), '/', len(ok), '; exact octave:', sum(abs(o[3]) <= 50 for o in ok))

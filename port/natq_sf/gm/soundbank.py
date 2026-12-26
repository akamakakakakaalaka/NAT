"""soundbank.py <work dir> <out dir>: the sounds of sounds.py as playable fonts, one per game, in the layout gax/gm/onefont.py reads: like port/kceo_sf/gm/soundbank.py, but PSG instruments get a recording of their own every few keys (band-limited, the duty switch and pitch slide always as long as on the hardware)"""
import sys, os, json, pickle, collections, importlib.util
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(os.path.dirname(H))); sys.path[:0] = [H, R + '/gax/gm', R + '/port/kceo_sf']
import sf2
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
KB = module('kceo_soundbank', R + '/port/kceo_sf/gm/soundbank.py'); SN = module('natq_sounds', H + '/sounds.py'); envelope, baked, sample, WHEEL = KB.envelope, KB.baked, KB.sample, KB.WHEEL
STEP = 5; ZONES = list(range(24, 109, STEP))


def zones(s, name):
    """[(recording, lowest, highest key)]"""
    if len(s.get('zones', ())) > 1:                                                               # several recordings side by side: each up to halfway to the next one's keys
        z = s['zones']; up = s['root'] - s['root0']; e = [int((a['hi'] + b['lo']) // 2) for a, b in zip(z, z[1:])]; e = [int(x + up) for x in np.maximum.accumulate(e)]
        return [(sample('%s %d' % (name[:15], i + 1), q['pcm'], q['rate'], q['root'] + up, q['loop']), lo, hi) for i, (q, lo, hi) in enumerate(zip(z, [0] + [x + 1 for x in e], e + [127])) if lo <= hi]
    if 'psg' not in s: return [(sample(name, s['pcm'], s['rate'], s['root'], s['loop']), 0, 127)]
    Z = []
    for i, k in enumerate(ZONES): y, rate, root, loop = SN.zone(s, k); y = np.concatenate([y, np.resize(y[loop[0]:loop[1]], 16)]); Z.append((sample('%s %d' % (name[:15], k), y, rate, root, loop), 0 if i == 0 else k - STEP // 2, 127 if k == ZONES[-1] else k + STEP - STEP // 2 - 1))
    return Z


def main(W, out):
    E = pickle.load(open(W + '/sounds.pkl', 'rb')); L = json.load(open(W + '/labels_gm.json')) if os.path.exists(W + '/labels_gm.json') else {}; own = collections.defaultdict(list); rows = []
    for s in E: own[s['u']['per'].most_common(1)[0][0]].append(s)
    for g, v in sorted(own.items()):
        v.sort(key=lambda s: -s['u']['n']); P = []; kits = collections.defaultdict(list)
        for i, s in enumerate(v):
            name = L.get(s['key'], {}).get('name', s['key'])[:20]; slot = (i // 128, i % 128); kit, key = i // 100, i % 100 + 14; y, rate = baked(s); s['root'] = L.get(s['key'], {}).get('root', s['root']); e = {**envelope(s), **WHEEL}
            P.append(sf2.Preset(name, *slot, [(sf2.Instrument(name, [sf2.Zone(q, lo, hi, e) for q, lo, hi in zones(s, name)]), 0, 127, {})])); kits[kit].append(sf2.Zone(sample(name, y, rate, key), key, key, {'releaseVolEnv': KB.tc(100.)}))
            rows.append(dict(id=s['id'], key=s['key'], kind=s['kind'], game=g, slot=slot, kit=(128, kit, key), name=name, ids=s['ids'], n=s['u']['n'], per=dict(s['u']['per'])))
        for k, z in kits.items(): P.append(sf2.Preset('kit %d' % k, 128, k, [(sf2.Instrument('kit %d' % k, z), 0, 127, {})]))
        os.makedirs('%s/%s' % (out, g), exist_ok=True); sf2.write('%s/%s/%s GM.sf2' % (out, g, g), P, g)
    json.dump(sorted(rows, key=lambda r: r['id']), open(out + '/bank.json', 'w'), indent=0); print(len(rows), 'sounds in', len(own), 'fonts')


if __name__ == '__main__': main(*sys.argv[1:3])

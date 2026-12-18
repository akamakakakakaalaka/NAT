"""index of the 86 game catalogs: per preset its sample hash, loop, root, generators, and its group (cluster)"""
import sys, os, json, glob, hashlib
sys.path.insert(0, '../ms'); import sf2
C = json.load(open('../ms/clusters.json'))
by = {}
for c in C:
    for g, pn, h, n in c['members']: by[(g, pn)] = c['cid']
hc = {}
for c in C:
    for g, pn, h, n in c['members']: hc.setdefault(h, c['cid'])
out = {}
for f in sorted(glob.glob('../ms_in/**/*.sf2', recursive=True)):
    game = os.path.basename(f).replace(' Native Sample Catalog.sf2', '').replace(' Source Catalog Calibrated.sf2', '')
    d = sf2.read(f); S = d['shdr']; rows = []
    for p in sf2.presets(d):
        z = p['insts'][0]['zones'][0]; s = S[z['sample']]
        raw = d['smpl'][s['start']:s['end']]; h = hashlib.sha1(raw.tobytes()).hexdigest()[:12]
        gens = {int(k): (v - 65536 if v > 32767 else v) for k, v in z['gens'].items()}
        cid = hc.get(h, by.get((game, p['name'])))
        rows.append(dict(preset=p['name'], prog=p['prog'], sample=z['sample'], hash=h, n=int(s['end'] - s['start']), rate=s['rate'], root=s['root'],
                         corr=s['corr'], loop=[int(s['ls'] - s['start']), int(s['le'] - s['start'])], gens=gens, cid=cid))
    out[game] = dict(file=f, presets=rows)
json.dump(out, open('bm/catalog_index.json', 'w'), indent=0)
n = sum(len(v['presets']) for v in out.values()); miss = sum(r['cid'] is None for v in out.values() for r in v['presets'])
print(len(out), 'games', n, 'presets', miss, 'without a group')
import collections
print(collections.Counter(r['gens'].get(54, 0) for v in out.values() for r in v['presets']))

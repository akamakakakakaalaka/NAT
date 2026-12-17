"""Deep-compare individual members of a Schioeler group against named samples in local reference fonts.
usage: python3 member_check.py <group> <font.sf2> <regex> [<font.sf2> <regex> ...]
Each member (hash in ../ms/wav) becomes its own target; candidates are the font samples whose name matches regex."""
import os, sys, re, json, glob, types, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep, sf2
C = json.load(open('../ms/clusters.json'))
g = int(sys.argv[1]); G = C[g]
rates = {}
def rate_of(game, name):
    k = (game, name)
    if k in rates: return rates[k]
    f = [p for p in glob.glob('../ms_in/**/*.sf2', recursive=True) if os.path.basename(p).startswith(game)]
    for p in f:
        d = sf2.read(p)
        for s in d['shdr']:
            if s['name'].strip() == name: rates[k] = s['rate']; return s['rate']
    return None
mem = {}
for game, name, h, n in G['members']:
    if h in mem: continue
    x = np.load(f'../ms/wav/{h}.npy').astype(float) / 32768
    r = rate_of(game, name) or 8363
    T = types.SimpleNamespace(i=g, name=f'{h} {game} {name}', x=x - x.mean(), rate=r, n=len(x), p=None)
    mem[h] = T
cands = []
a = sys.argv[2:]
for fp, rx in zip(a[::2], a[1::2]):
    d = sf2.read(fp)
    seen = set()
    for s in d['shdr']:
        nm = s['name'].strip()
        if not re.search(rx, nm, re.I): continue
        k = (nm, s['end'] - s['start'])
        if k in seen or s['end'] - s['start'] < 64: continue
        seen.add(k)
        cands.append((os.path.basename(fp), nm, s['rate'], d['smpl'][s['start']:s['end']].astype(float) / 32768))
print(len(mem), 'members x', len(cands), 'candidates', flush=True)
for h, T in mem.items():
    for font, nm, r, x in cands:
        best = (-1, 1.0)
        base = T.rate / r                      # candidate resampled to the target's rate at the same pitch
        for c in np.arange(-1200, 1201, 25):   # +/- one octave around the rate ratio
            s = base * 2 ** (c / 1200)
            y = match.stretch(x, s)
            if len(y) < 32: continue
            v = match.ncc(T.x[:min(len(T.x), 4096)], y, max(1, len(y)))
            v = v[0]
            if v > best[0]: best = (v, s)
        try:
            o, _ = deep.compare(T, x, best[1], None)
        except Exception as e:
            print('ERR', h, nm, repr(e)[:80]); continue
        print(json.dumps(dict(member=T.name, font=font, cand=nm, scan=round(best[0], 3), stretch=round(best[1], 4),
                              detail=o['detail'], cover=o['cover'], cv=o['fir_cv_snr_db'], verdict=o['verdict'][:70])), flush=True)

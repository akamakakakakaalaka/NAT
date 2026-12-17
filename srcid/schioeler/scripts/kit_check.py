"""Every unpitched group vs every drum-kit sample (bank 128 presets) of local reference fonts.
The fast scan misses short noisy hits (Wave 20 = GS Brush Tap scored 0.54), so: wide stretch search by normalised
correlation, then the deep comparator on the best candidates per group.
usage: python3 kit_check.py <out.jsonl> <font.sf2> [...]"""
import os, sys, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep, sf2
INFO = json.load(open('sbm/info.json'))
out = sys.argv[1]; fonts = sys.argv[2:]
G = [T for T in match.TARGETS if T.i <= 80 and INFO[T.i]['voiced'] <= 0.5]
if os.environ.get('KIT_T'): G = [T for T in match.TARGETS if str(T.i) in os.environ['KIT_T'].split(',')]
if os.environ.get('KIT_M'):                      # other recordings inside a group: "g:hash,g:hash"
    import types
    from member_check_lib import rate_of
    CL = json.load(open('../ms/clusters.json')); G = []
    for gh in os.environ['KIT_M'].split(','):
        g, h = gh.split(':'); m = next(m for m in CL[int(g)]['members'] if m[2] == h)
        x = np.load(f'../ms/wav/{h}.npy').astype(float) / 32768
        G.append(types.SimpleNamespace(i=gh, name=f'G{int(g):04d} {m[0][:30]} {m[1]}', x=x - x.mean(), rate=rate_of(m[0], m[1]) or 8363, n=len(x), p=None))
print(len(G), 'targets:', [T.i for T in G], flush=True)
cands = []
for fp in fonts:
    d = sf2.read(fp); S = d['shdr']; use = {}
    for p in sf2.presets(d):
        if p['bank'] != 128: continue
        for ins in p['insts']:
            for z in ins['zones']:
                lo, hi = z['kr']
                use.setdefault(z['sample'], set()).add(f"128:{p['prog']} {p['name']} / {ins['inst']} {lo}-{hi}")
    seen = set()
    for si, u in use.items():
        s = S[si]; n = s['end'] - s['start']
        k = (s['name'].strip(), n)
        if k in seen or n < 64: continue
        seen.add(k)
        x = d['smpl'][s['start']:s['end']].astype(float) / 32768
        cands.append((os.path.basename(fp), s['name'].strip(), s['rate'], x - x.mean(), sorted(u)[:6]))
print(len(cands), 'kit samples', flush=True)
from scipy.signal import fftconvolve
def ncc_abs(t, y, maxoff):
    n = len(t); need = n + maxoff
    if len(y) < need: y = np.r_[y, np.zeros(need - len(y))]
    y = y[:need]; c = fftconvolve(y, t[::-1], 'valid')[:maxoff + 1]
    cs = np.cumsum(np.r_[0, y * y]); en = np.sqrt(cs[n:n + maxoff + 1] - cs[:maxoff + 1])
    r = np.abs(c) / (np.sqrt((t * t).sum()) * np.maximum(en, 1e-9)); r[en < 1e-6] = 0
    return float(r.max())
GDONE = out + '.groups'
gdone = set(open(GDONE).read().split()) if os.path.exists(GDONE) else set()
G = [T for T in G if str(T.i) not in gdone]
done = set()
if os.path.exists(out):
    for l in open(out): r = json.loads(l); done.add((r['target'], r['font'], r['cand']))
with open(out, 'a') as fo:
    for T in G:
        t = deep.highpass(T.x[:min(len(T.x), 4096)], 0.15); sc = []
        for ci, (font, nm, r, x, u) in enumerate(cands):
            base = T.rate / r; best = (-1, base)
            def at(c):
                s = base * 2 ** (c / 1200); y = match.stretch(x[:int((len(t) + 2048) / s) + 64], s)
                if len(y) < 64: return -1, s
                return ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048)), s
            for c in range(-2400, 2401, 100):
                v, s = at(c)
                if v > best[0]: best = (v, s, c)
            if len(best) == 3:
                c0 = best[2]
                for c in range(c0 - 75, c0 + 76, 25):
                    v, s = at(c)
                    if v > best[0]: best = (v, s, c)
            sc.append((best[0], best[1], ci))
        sc.sort(reverse=True)
        for v, s, ci in sc[:int(os.environ.get('KIT_TOP', 20))]:
            font, nm, r, x, u = cands[ci]
            if (T.i, font, nm) in done: continue
            try: o, _ = deep.compare(T, x, s, None)
            except Exception as e: print('ERR', T.i, nm, repr(e)[:80], flush=True); continue
            rec = dict(target=T.i, name=T.name, font=font, cand=nm, ncc=round(v, 3), stretch=round(s, 4), uses=u,
                       detail=o['detail'], cover=o['cover'], cv=o['fir_cv_snr_db'], verdict=o['verdict'])
            fo.write(json.dumps(rec, default=float) + '\n'); fo.flush()
            if o['verdict'].startswith(('identical', 'same', 'probably')):
                print(T.i, T.name, '|', font[:10], nm, '|', round(v, 3), o['detail'], '|', o['verdict'][:40], '|', u[:2], flush=True)
        print('done', T.i, flush=True); open(GDONE, 'a').write(f'{T.i}\n')

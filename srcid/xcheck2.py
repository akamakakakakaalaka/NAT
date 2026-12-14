"""Pairwise same-recording check of the copies of one SBM sample, done at the copies' own fidelity.
Every copy is first aligned to SBM's sample (deep.compare), then the stretch of SBM's sample in it is
resampled to a common frame (SBM's frame x K, so pitch and timing line up), and each copy's window is
compared with every other copy: high-passed waveform detail and, for pitched sounds, the aperiodic part
(breath / bow / attack noise), with 16-bit quantisation instead of SBM's 8-bit so the hi-fi copies keep
their detail.
usage: python3 xcheck2.py <target> <src|path|sample> ...   ("sbm|<t>|x" for SBM itself, "#idx" picks an unnamed
       sample by index). Writes deep/xcheck2_<target>.json"""
import sys, os, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import match, deep, refetch
INFO = json.load(open('sbm/info.json')); TT = {t.i: t for t in match.TARGETS}
K = 4
class Frame:
    def __init__(s, x, rate, p, i, name):
        x = np.asarray(x, float); s.x = x - x.mean(); s.n = len(x); s.rate = rate; s.p = p; s.i = i; s.name = name
def pool_stretch(t):
    ST = {}
    for f in ('deep/results.jsonl', 'deep/ganbaru.jsonl', 'deep/probe.jsonl', 'deep/results_fix.jsonl', 'deep/results_modland.jsonl') + tuple('deep/results_cred%d.jsonl' % i for i in range(4)):
        if os.path.exists(f):
            for l in open(f):
                r = json.loads(l)
                if r.get('target') == t: ST[(r['path'], str(r.get('sample')))] = r['stretch']
    return ST
def load(spec, T, s0):
    src, path, smp = spec.split('|')
    if src == 'sbm': return TT[int(path)].x
    if src == 'modland':      # scene module from Modland; smp = '#<index>' (1-based, as ml_deep.py reports it)
        import urllib.parse, scan_mods
        scan_mods.B = os.environ.get('MODSMP', scan_mods.B)
        f = refetch.fetch('https://ftp.modland.com/pub/modules/' + urllib.parse.quote(path.split('/', 1)[1]))
        out, _ = scan_mods.extract(f, dict(path='x/y'))
        return out[int(smp.lstrip('#').split()[0]) - 1][1]
    out = refetch.samples_of(src, path, smp if src == 'vgm' else None)
    if smp.startswith('#'): return out[int(smp[1:])][1]
    c = [x for k, x in out if k == smp]
    if len(c) > 1 and s0:      # several samples share the name: take the one that lines up best with SBM's
        c.sort(key=lambda x: -deep.align(np.asarray(T.x, float), np.asarray(x, float), s0, 20)['ncc'])
    return c[0] if c else None
if __name__ == '__main__':
    t = int(sys.argv[1]); specs = sys.argv[2:]; T = TT[t]
    K = 4 if T.rate < 8000 else 2
    voiced = INFO[t]['voiced'] > 0.5; f0 = INFO[t]['f0'] if voiced else None
    ST = pool_stretch(t); pT = match.f0_cps(T.x)
    C = {}
    for sp in specs:
        src, pth, smp = sp.split('|')
        s0 = 1.0 if src == 'sbm' else ST.get((pth, smp))
        x = load(sp, T, s0)
        if x is None: print('missing', sp); continue
        x = np.asarray(x, float)
        if s0 is None and voiced:
            p = match.f0_cps(x); s0 = p / pT if p and pT and p > 0 else None
        if not s0: print('no stretch for', sp); continue
        o, _ = deep.compare(T, x, s0, f0)
        C[sp] = dict(x=x, s=o['stretch'], off=o['offset'], sign=o['sign'], vs_sbm=dict(verdict=o['verdict'], hp=o['detail_hp'], ap=o.get('detail_ap'), cover=o['cover']),
                     n=len(x), bits=round(deep.resolution_bits(x), 1), band_native=round(deep.band_edge(x), 3),
                     band_in_sbm_frame=round(min(1.0, deep.band_edge(x) / o['stretch']), 3))
        print(f"{pth[-50:]:50s} s={o['stretch']:.4f} off={o['offset']} vs SBM: {o['verdict'][:32]} hp {o['detail_hp']} ap {o.get('detail_ap')} | bits {C[sp]['bits']} band(SBM frame) {C[sp]['band_in_sbm_frame']}", flush=True)
    rate = T.rate * K; p = (T.p / K) if voiced and T.p else None
    pairs = []
    keys = list(C)
    _pi, _pn = map(int, os.environ.get('XC_PART', '0/1').split('/'))
    for _ai, a in enumerate(keys):
        if _ai % _pn != _pi: continue
        ca = C[a]; N = T.n * K
        y = deep.stretch(ca['x'], ca['s'] * K) * ca['sign']
        lo = ca['off'] * K; w = np.zeros(N)
        a0, a1 = max(0, lo), min(len(y), lo + N)
        if a1 > a0: w[a0 - lo:a1 - lo] = y[a0:a1]
        F = Frame(w, rate, p, t, 'copy')
        for b in keys:
            if a == b: continue
            cb = C[b]
            try:
                r, _ = deep.compare(F, cb['x'], cb['s'] * K, f0, qbits=16)
            except Exception as e:
                print('ERR', repr(e)[:80]); continue
            pairs.append(dict(ref=a, cand=b, verdict=r['verdict'], hp=r['detail_hp'], ap=r.get('detail_ap'), common=r['common'], cover=r['cover'],
                              common_band_hz=int(r['common_band_hz']), events=r['events'][:3], fir_cv=r['fir_cv_snr_db']))
            print(f"{a.split('|')[1][-34:]:34s} <- {b.split('|')[1][-34:]:34s} {r['verdict'][:34]:34s} hp {r['detail_hp']} ap {r.get('detail_ap')} band {int(r['common_band_hz'])}", flush=True)
    json.dump(dict(target=t, K=K, copies={k: {kk: vv for kk, vv in v.items() if kk != 'x'} for k, v in C.items()}, pairs=pairs),
              open(f'deep/xcheck2_{t}' + os.environ.get('XCHECK_TAG', '') + '.json', 'w'), default=float, indent=1)

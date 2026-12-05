"""Time-resolved agreement between two copies of an SBM sample (after the xcheck2 alignment): correlation of the
high-passed waveform and of the aperiodic (beating / breath / noise) part in 10 consecutive windows, so a copy that is
the same recording up to a different loop point shows agreement that stops at that point.
usage: python3 xtime.py <target> <ref spec> <cand spec> ..."""
import sys, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
import deep, xcheck2, match
t = int(sys.argv[1]); T = xcheck2.TT[t]; INFO = xcheck2.INFO; f0 = INFO[t]['f0'] if INFO[t]['voiced'] > 0.5 else None
K = 4 if T.rate < 8000 else 2; ST = xcheck2.pool_stretch(t)
def prep(sp):
    src, pth, smp = sp.split('|'); s0 = 1.0 if src == 'sbm' else ST.get((pth, smp))
    x = np.asarray(xcheck2.load(sp, T, s0), float); o, _ = deep.compare(T, x, s0, f0)
    return x, o
X = {sp: prep(sp) for sp in sys.argv[2:]}
specs = sys.argv[2:]
for a in specs:
    xa, oa = X[a]; N = T.n * K
    y = deep.stretch(xa, oa['stretch'] * K) * oa['sign']; lo = oa['offset'] * K; w = np.zeros(N)
    a0, a1 = max(0, lo), min(len(y), lo + N)
    if a1 > a0: w[a0 - lo:a1 - lo] = y[a0:a1]
    F = xcheck2.Frame(w, T.rate * K, (T.p / K) if f0 else None, t, 'copy')
    for b in specs:
        if a == b: continue
        xb, ob = X[b]
        r, arrs = deep.compare(F, xb, ob['stretch'] * K, f0, qbits=16)
        tl, yq = arrs[2], arrs[3]
        hpt, hpy = deep.highpass(tl, 0.15), deep.highpass(yq, 0.15)
        if f0:
            per, pfr = deep.period_track(tl, F.p); at_, ay_ = deep.aperiodic(tl, per, pfr), deep.aperiodic(yq, per, pfr)
        segs = np.array_split(np.arange(len(tl)), 10)
        h = [round(deep.corr(hpt[s], hpy[s]), 2) for s in segs]
        ap = [round(deep.corr(at_[s], ay_[s]), 2) for s in segs] if f0 else None
        print(f"{a.split('|')[1].split('/')[-1][:22]:22s} <- {b.split('|')[1].split('/')[-1][:22]:22s} ap {r.get('detail_ap')} | ap by tenth: {ap} | hp by tenth: {h}", flush=True)

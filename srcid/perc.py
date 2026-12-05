"""Closest-sounding search for SBM targets that have no same-recording copy.
Compares how a sample SOUNDS rather than its exact waveform:
  spectral shape (1/12-octave log spectrum over SBM's band) + volume envelope (log RMS over time)
  + for pitched targets, the harmonic profile and noisiness (aperiodic share).
Playback rate is unknown, so each candidate is tried over a grid of stretches; stretching time by s
shifts its spectrum by 1/s, so the spectral and time terms constrain the stretch together.
usage: python3 perc.py feats   -> deep/perc_feats.npz (features of every sample in the GAX library + cached archives)
       python3 perc.py match   -> deep/perc_top.json"""
import sys, os, json, glob, pickle, numpy as np, warnings, collections, math
warnings.filterwarnings('ignore'); sys.path.insert(0, '.')
from scipy.signal import welch
S = __import__('os').environ.get('SRCID_SCRATCH', '..')
G = np.geomspace(2e-4, 0.5, 160)             # cycles/sample grid, 1/12 octave-ish
FR = 16                                      # envelope frame (samples)
def feats(x):
    x = np.asarray(x, float); x = x - x.mean()
    if len(x) < 64 or not np.any(x): return None
    f, P = welch(x, nperseg=min(2048, len(x)), noverlap=None)
    L = 10 * np.log10(np.interp(G, f, P) + 1e-20)
    n = len(x) // FR * FR
    e = 10 * np.log10(np.sqrt((x[:n].reshape(-1, FR) ** 2).mean(1)) + 1e-6) if n else np.zeros(1)
    return L.astype(np.float32), e.astype(np.float32)
def tfeats(T):
    L, e = feats(T.x)
    f, P = welch(T.x, nperseg=min(2048, len(T.x)))
    Lt = 10 * np.log10(P + 1e-20); band = f[Lt > Lt.max() - 50]
    return L, e, (max(G[0], band.min() if len(band) else G[0]), min(0.5, band.max() if len(band) else 0.5))
def dist(tf, cf, s):
    """s: candidate stretch (target samples per candidate sample = 1/s ... same convention as the scan:
    candidate frequency f cps appears at f/s in the target frame)."""
    Lt, et, (lo, hi) = tf; Lc, ec = cf
    m = (G >= lo) & (G <= hi)
    Lc_t = np.interp(G[m] * s, G, Lc, left=-200, right=-200)  # candidate level at target freq g = cand freq g*s
    if (Lc_t < -150).mean() > 0.2: return 99, 99
    d = Lt[m] - Lc_t; d = d - np.median(d)
    ds = float(np.sqrt(np.mean(np.clip(d, -40, 40) ** 2)))
    # envelope: candidate frame k covers FR*k cand samples = FR*k/s target samples
    tt = np.arange(len(et)) * FR
    tc = np.arange(len(ec)) * FR / s
    ec_t = np.interp(tt, tc, ec, right=ec.min() - 30 if len(ec) else -120)
    a = et - et.max(); b = ec_t - ec_t.max()
    de = float(np.sqrt(np.mean(np.clip(np.maximum(a, -60) - np.maximum(b, -60), -40, 40) ** 2)))
    return ds, de
def corpus():
    """yield (source, path, sample name, x) for the GAX library and every cached archive in the deep plan."""
    for p in sorted(glob.glob(S + '/gaxsim/data/*.pkl')):
        d = pickle.load(open(p, 'rb'))
        if d['name'] == 'SpongeBob SquarePants Movie, The': continue
        for k, b in d['samples'].items():
            yield ('gax', 'GAX/' + d['name'], k, (np.frombuffer(b, np.uint8).astype(np.float32) - 128) / 128)
def job(key):
    import refetch
    src, path = key; out = []
    try:
        for n, x in refetch.samples_of(src, path, None if src != 'vgm' else None):
            f = feats(x)
            if f: out.append((src, path, n, f))
    except Exception as e:
        print('ERR', path, repr(e)[:80], flush=True)
    return out
if __name__ == '__main__':
    if sys.argv[1] == 'feats':
        from concurrent.futures import ProcessPoolExecutor
        rows = []
        for src, path, n, x in corpus():
            f = feats(x)
            if f: rows.append((src, path, n, f))
        print('gax samples', len(rows), flush=True)
        R = [json.loads(l) for l in open('deep/results.jsonl')]
        keys = sorted({(r['src'], r['path']) for r in R if r['src'] != 'vgm'})
        vg = sorted({(r['src'], r['path'], r.get('sample')) for r in R if r['src'] == 'vgm'})
        print('archives', len(keys), 'vgm files', len(vg), flush=True)
        W = int(sys.argv[2]) if len(sys.argv) > 2 else 2
        with ProcessPoolExecutor(W) as ex:
            for k, res in enumerate(ex.map(job, keys)):
                rows += res
                if k % 25 == 0: print(k, len(keys), len(rows), flush=True)
        import refetch
        for src, path, smp in vg:
            try:
                for n, x in refetch.samples_of(src, path, smp):
                    f = feats(x)
                    if f: rows.append((src, path, n, f))
            except Exception as e: print('ERR', path, repr(e)[:80])
        pickle.dump(rows, open('deep/perc_feats.pkl', 'wb'))
        print('done', len(rows))
    else:
        import match
        TT = {t.i: t for t in match.TARGETS}
        want = [int(a) for a in sys.argv[2].split(',')] if len(sys.argv) > 2 else sorted(TT)
        rows = pickle.load(open('deep/perc_feats.pkl', 'rb'))
        # identical samples recur across rips: keep one row per distinct sound, remember where else it occurs
        seen = {}; uniq = []
        for r in rows:
            k = hash(np.round(r[3][0], 0).tobytes()) ^ len(r[3][1])
            if k in seen: seen[k][1].append(r[1]); continue
            seen[k] = (len(uniq), [r[1]]); uniq.append(r)
        print('rows', len(rows), 'distinct', len(uniq), flush=True)
        dates = {}
        for l in open('deep/results.jsonl'):
            r = json.loads(l); dates[r['path']] = r.get('date', '?')
        import gax_deep
        for g, d in gax_deep.DATES.items(): dates['GAX/' + g] = d
        SG = np.geomspace(1 / 16, 16, 193); lr = np.log(G[1] / G[0])
        top = {}
        for t in want:
            T = TT[t]; Lt, et, (lo, hi) = tfeats(T); m = (G >= lo) & (G <= hi); Gm = G[m]
            fi = np.log(Gm[None, :] * SG[:, None] / G[0]) / lr          # fractional index into the candidate spectrum
            ok = (fi >= 0) & (fi <= len(G) - 1.001); i0 = np.clip(fi.astype(int), 0, len(G) - 2); fr = np.clip(fi - i0, 0, 1)
            Ltm = Lt[m]; tt = np.arange(len(et)) * FR; a_t = np.maximum(et - et.max(), -60)
            res = []
            for src, path, n, (Lc, ec) in uniq:
                Lc_t = Lc[i0] * (1 - fr) + Lc[i0 + 1] * fr
                valid = ok.mean(1) >= 0.8
                d = Ltm[None, :] - Lc_t; d = np.where(ok, d, np.nan)
                d = d - np.nanmedian(d, 1, keepdims=True)
                ds = np.sqrt(np.nanmean(np.clip(d, -40, 40) ** 2, 1))
                # envelope at each stretch: target frame time tt -> candidate frame index tt*s/FR
                p = tt[None, :] * SG[:, None] / FR
                j0 = np.clip(p.astype(int), 0, max(len(ec) - 2, 0)); jf = np.clip(p - j0, 0, 1)
                if len(ec) >= 2:
                    ec_t = ec[j0] * (1 - jf) + ec[j0 + 1] * jf
                else:
                    ec_t = np.full_like(p, ec[0] if len(ec) else -120.)
                ec_t = np.where(p > len(ec) - 1, ec.min() - 30 if len(ec) else -120, ec_t)
                b = np.maximum(ec_t - ec_t.max(1, keepdims=True), -60)
                de = np.sqrt(np.mean(np.clip(a_t[None, :] - b, -40, 40) ** 2, 1))
                enough = len(ec) * FR / SG >= 0.5 * T.n
                tot = np.where(valid & enough, ds + 0.5 * de, 99)
                k = int(np.argmin(tot))
                if tot[k] < 99:
                    others = seen[hash(np.round(Lc, 0).tobytes()) ^ len(ec)][1]
                    res.append((round(float(tot[k]), 2), round(float(ds[k]), 2), round(float(de[k]), 2), round(float(SG[k]), 4), src, path, n,
                                min((dates.get(q, '9999') for q in others), default='?'), len(set(others))))
            res.sort(); top[t] = res[:40]
            print(f'\n## {t} {T.name}', flush=True); [print('  ', r) for r in res[:12]]
        json.dump(top, open(os.environ.get('PERC_OUT', 'deep/perc_top.json'), 'w'), default=str)

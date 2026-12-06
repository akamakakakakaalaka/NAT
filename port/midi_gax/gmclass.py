"""Tag every GAX instrument with the GM program (and drum note) whose WDS (Roland GS) sample sounds closest.

Fingerprint (pitch independent, the same for GAX and WDS samples):
  pitched:   harmonic amplitudes 1..10 (dB below the strongest), odd/even balance, brightness (centroid / f0),
             noise share between harmonics, attack and decay in sample periods, looped or one-shot
  unpitched: band energies (log, 12 bands over the sample's own Nyquist), decay, length
GAX instruments add their volume envelope (frames) to attack/decay. Output: gm_tags.json
"""
import sys, json, glob, pickle, math, collections, numpy as np
sys.path.insert(0, '/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/srcid')
import sf2

FAM = ['Piano', 'Chromatic Perc', 'Organ', 'Guitar', 'Bass', 'Strings', 'Ensemble', 'Brass', 'Reed', 'Pipe',
       'Synth Lead', 'Synth Pad', 'Synth FX', 'Ethnic', 'Percussive', 'SFX']


def f0_cps(x):
    """fundamental in cycles per sample (CMND), or None"""
    x = x - x.mean(); n = len(x)
    if n < 256 or np.sqrt((x ** 2).mean()) < 1e-3: return None
    X = np.fft.rfft(x, 2 * n); ac = np.fft.irfft(X * np.conj(X))[:n]
    cs = np.cumsum(np.r_[0, x * x]); lags = np.arange(1, n // 2)
    d = np.r_[1, cs[n] + (cs[n] - cs[lags]) - 2 * ac[lags]]
    cm = d * np.arange(len(d)) / np.maximum(np.cumsum(d), 1e-12)
    lo, hi = 3, min(len(cm) - 2, n // 3)
    if hi <= lo + 2: return None
    k = lo + int(np.argmin(cm[lo:hi]))
    for j in range(lo, hi):
        if cm[j] < 0.15 and cm[j] <= cm[j + 1]: k = j; break
    if cm[k] > 0.35: return None
    a, b, c = cm[k - 1], cm[k], cm[k + 1]; k = k + 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
    return 1 / k


def steady(x, ls=None, le=None):
    if ls is not None and le is not None and le - ls >= 256: seg = x[ls:le]
    else:
        a = len(x) // 5; seg = x[a:a + max(256, len(x) // 2)]
    if len(seg) < 4096: seg = np.tile(seg, 4096 // max(1, len(seg)) + 1)[:4096]
    return seg[:16384]


def fingerprint(x, ls=None, le=None, env=None):
    """x float mono; env: optional GAX volume envelope (list of (frame, level))"""
    x = np.asarray(x, float); x = x - x.mean()
    if len(x) < 64 or not x.any(): return None
    seg = steady(x, ls, le); f = f0_cps(seg)
    e = np.sqrt(np.convolve(x ** 2, np.ones(64) / 64, 'same')) + 1e-9; edb = 20 * np.log10(e / e.max())
    pk = int(np.argmax(e)); looped = ls is not None and le is not None and le - ls >= 64
    out = dict(looped=looped)
    if f and 1 / 600 < f < 0.25:
        per = 1 / f
        n = 1 << 15; X = np.abs(np.fft.rfft(seg * np.hanning(len(seg)), n)); fx = np.arange(len(X)) / n
        H = []
        for k in range(1, 11):
            if k * f > 0.49: H.append(-60); continue
            m = (fx > k * f * 0.96) & (fx < k * f * 1.04); H.append(20 * np.log10(X[m].max() + 1e-9))
        H = np.maximum(np.array(H) - max(H), -60)
        harm = sum((X[(fx > k * f * 0.97) & (fx < k * f * 1.03)] ** 2).sum() for k in range(1, int(0.49 / f)))
        noise = 1 - harm / max((X ** 2).sum(), 1e-12)
        cent = (X ** 2 * fx).sum() / max((X ** 2).sum(), 1e-12) / f
        att = pk / per                                      # attack in periods
        tail = edb[pk:]; dec = float(np.polyfit(np.arange(len(tail)) / per, tail, 1)[0]) * 100 if len(tail) > 32 else 0  # dB per 100 periods
        if looped: dec = max(dec, -2.0)
        out.update(pitched=True, f0=f, H=[round(float(h), 1) for h in H], noise=round(float(noise), 3), cent=round(float(cent), 2),
                   att=round(float(att), 1), dec=round(dec, 2), oddeven=round(float(np.mean(H[0::2][:4]) - np.mean(H[1::2][:4])), 1))
    else:
        S = np.abs(np.fft.rfft(x[:16384] * np.hanning(min(len(x), 16384)))) ** 2; fr = np.linspace(0, 0.5, len(S))
        edges = np.geomspace(0.002, 0.5, 13); b = np.array([S[(fr >= a) & (fr < c)].sum() for a, c in zip(edges[:-1], edges[1:])])
        b = np.log10(b / max(b.sum(), 1e-12) + 1e-6)
        tail = edb[pk:]; dec = float(np.polyfit(np.arange(len(tail)) / len(x), tail, 1)[0]) if len(tail) > 32 else 0
        out.update(pitched=False, bands=[round(float(v), 2) for v in b], dec=round(dec, 1), length=len(x))
    if env and env.get('points'):
        pts = sorted(env['points']); lv = [min(255, p[1]) / 255 for p in pts]
        out['env_att'] = pts[int(np.argmax(lv))][0]; out['env_end'] = lv[-1]; out['env_sus'] = env.get('sustain', 255) != 255
    return out


def vec(fp):
    if fp['pitched']:
        return np.r_[np.array(fp['H']) / 20, fp['noise'] * 4, min(fp['cent'], 12) / 3, math.log1p(fp['att']) / 2,
                     np.clip(fp['dec'], -40, 0) / 10, 2.0 * fp['looped'], fp['oddeven'] / 10]
    return np.r_[np.array(fp['bands']) / 2, np.clip(fp['dec'], -200, 0) / 50]


# ------------------------------------------------------------- WDS reference set
def wds_refs(path):
    d = sf2.read(path); ref = []
    for p in sf2.presets(d):
        for ins in p['insts']:
            for z in ins['zones']:
                s = d['shdr'][z['sample']]; x = d['smpl'][s['start']:s['end']].astype(float) / 32768
                fp = fingerprint(x, s['ls'] - s['start'], s['le'] - s['start'])
                if not fp: continue
                ref.append(dict(bank=p['bank'], prog=p['prog'], preset=p['name'].strip(), sample=s['name'], kr=z['kr'], root=s['root'], fp=fp))
    return ref


def classify(fp, ref, k=5):
    if fp is None: return None
    v = vec(fp); cands = [r for r in ref if r['fp']['pitched'] == fp['pitched']]
    if not cands: return None
    D = sorted(((float(np.linalg.norm(vec(r['fp']) - v)), r) for r in cands), key=lambda t: t[0])[:k]
    votes = collections.Counter()
    for dist, r in D:
        key = ('drum', r['preset'], r['kr'][0]) if r['bank'] == 128 else ('gm', r['prog'])
        votes[key] += 1 / (dist + 0.05)
    (best, _), = votes.most_common(1)
    r0 = next(r for d_, r in D if (('drum', r['preset'], r['kr'][0]) if r['bank'] == 128 else ('gm', r['prog'])) == best)
    return dict(kind=best[0], prog=r0['prog'] if best[0] == 'gm' else None, drum_note=r0['kr'][0] if best[0] == 'drum' else None,
                preset=r0['preset'], sample=r0['sample'], dist=round(D[0][0], 3),
                family=FAM[r0['prog'] // 8] if best[0] == 'gm' else 'Drums')


if __name__ == '__main__':
    ref = wds_refs(sys.argv[1]); print(len(ref), 'WDS zones', flush=True)
    pickle.dump(ref, open('wds_ref.pkl', 'wb'))
    games = {}; CACHE = {}
    for p in sorted(glob.glob('/tmp/claude-0/-home-user-NAT/7606c49b-838b-53d9-9dd6-3d4a2ccbd4cf/scratchpad/gaxsim/data/*.pkl')):
        d = pickle.load(open(p, 'rb'))
        if not d['songs'] or not ({'Martin Schioeler', 'Manfred Linzner'} & set(', '.join(d['artists']).split(', '))): continue
        tags = {}
        for si, s in enumerate(d['songs']):
            for idx, ins in (s.get('instruments') or {}).items():
                key = f"{si}|{idx}"
                smp = ins.get('samples') or []
                r0 = ins['rows'][0] if ins.get('rows') else None
                slot = (max(r0['smp'], 1) - 1) if r0 else 0
                if slot >= len(smp) or smp[slot] not in d['samples']: continue
                ck = (smp[slot], json.dumps(ins.get('envelope'), sort_keys=True))
                if ck not in CACHE:
                    x = (np.frombuffer(d['samples'][smp[slot]], np.uint8).astype(float) - 128) / 128
                    fp = fingerprint(x, env=ins.get('envelope')); CACHE[ck] = (fp, classify(fp, ref))
                fp, c = CACHE[ck]; c = dict(c) if c else None
                if c: c['fixed'] = bool(r0 and r0['fixed']); c['f0'] = fp.get('f0'); tags[key] = c
        games[d['name']] = tags
        print(d['name'], len(tags), collections.Counter(t['family'] for t in tags.values()).most_common(4), flush=True)
    json.dump(games, open('gm_tags.json', 'w'))

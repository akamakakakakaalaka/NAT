"""Choose GHX-A roles for each Sigma Star Saga song, the way a GAX 3.05A composer with a PSG bank would:
bass -> wave channel, lead -> square 2 (25 %), counter line -> square 1 (50 %), hats/cymbals -> noise.
Everything else stays on GAX samples. Writes roles.json {song: {inst: kind}} and a per-song reason list."""
import sys, os, json, pickle, collections
import numpy as np
SP = os.environ.get('WORK', '.')
sys.path.insert(0, os.path.join(SP, 'gpsg')); sys.path.insert(0, os.path.join(SP, 'ghxevo', 'ana'))
import classify as C, wclass as W

g = pickle.load(open(sys.argv[1], 'rb')); out = {}; why = {}
for s in g['songs']:
    signed = s['ver'] == 2
    st = collections.defaultdict(lambda: dict(n=0, p=[], spans=[]))
    cur = [None] * len(s['events'])
    for c, ev in enumerate(s['events']):
        ev = [e for e in ev if e['note'] is not None]
        for k, e in enumerate(ev):
            if e['note'] == 1: continue
            if e['ins']: cur[c] = e['ins']
            u = cur[c]
            if u is None: continue
            end = ev[k + 1]['frame'] if k + 1 < len(ev) else s['frames']
            d = st[u]; d['n'] += 1; d['p'].append(e['note'] + e['tr']); d['spans'].append((e['frame'], end, c))
    feats = {}
    for u, d in st.items():
        x = s['inst'].get(u) or {}
        b = (x.get('blobs') or [None])[0]
        if not b or d['n'] < 8: continue
        sm = (x.get('samples') or [{}])[0]; ls, le = sm.get('loop_start', 0), sm.get('loop_end', 0)
        lp = (ls, le) if 0 <= ls < le <= len(b) and le - ls < len(b) else None
        k = C.classify(b, lp, signed)
        a = np.frombuffer(bytes(b), np.int8 if signed else np.uint8).astype(float) - (0 if signed else 128)
        per, corr = C.period(a[:4096] if lp is None else a[lp[0]:lp[1]][:4096] if lp[1] - lp[0] > 64 else a[:4096])
        X = np.abs(np.fft.rfft(a[:4096] * np.hanning(min(4096, len(a)))))
        cen = float((X * np.arange(len(X))).sum() / (X.sum() + 1e-9) / len(X))      # 0..1 of Nyquist
        ev = sorted(d['spans']); poly = 0; ends = []
        over = 0
        for a0, a1, c in ev:
            ends = [e for e in ends if e > a0]
            if ends: over += 1
            ends.append(a1)
        pitched = k['kind'] == 'pulse' or (corr > 0.6 and lp is not None)
        uniq = len(set(d['p']))
        feats[u] = dict(n=d['n'], med=float(np.median(d['p'])), poly=over / d['n'], pitched=pitched, kind=k['kind'], cen=cen,
                        loop=lp is not None, size=len(b), uniq=uniq)
    roles = {}; reason = []
    for u, f in feats.items():                                     # already chip-like samples move as they are
        if f['kind'] in ('pulse', 'noise'): roles[u] = f['kind']
    nz = [u for u, f in feats.items() if u not in roles and not f['loop'] and f['cen'] > 0.25 and f['uniq'] <= 3 and f['size'] < 12000]
    for u in sorted(nz, key=lambda u: -feats[u]['cen'])[:2]: roles[u] = 'noise'; reason.append('%d hats/cymbal -> noise' % u)
    mono = [u for u, f in feats.items() if u not in roles and f['pitched'] and f['poly'] < 0.1 and f['uniq'] >= 3]
    if mono:
        bass = min(mono, key=lambda u: feats[u]['med'])
        if feats[bass]['med'] < np.median([f['med'] for f in feats.values()]):
            roles[bass] = 'wave'; reason.append('%d bass -> wave' % bass); mono.remove(bass)
    sq = sum(1 for u in roles if roles[u] == 'pulse')
    for u in sorted(mono, key=lambda u: -feats[u]['n'] * (1 + feats[u]['med'] / 100)):
        if sq >= 2: break
        roles[u] = 'pulse'; sq += 1; reason.append('%d line -> square' % u)
    out[s['name']] = {str(u): k for u, k in roles.items()}; why[s['name']] = reason
json.dump(dict(roles=out, why=why), open(sys.argv[2], 'w'), indent=1)
for k in out: print(k, out[k], why[k])

"""Exhaustive byte-level search: every SBM sample against every sample in the other GAX games.
Reports exact shared runs (same bytes), where they start in each copy, and how much of SBM's sample they cover."""
import pickle, glob, json, numpy as np, soundfile as sf, sys
sys.path.insert(0, '.'); import gax_deep
INFO = json.load(open('sbm/info.json'))
D = {}
for p in glob.glob('../gaxsim/data/*.pkl'):
    d = pickle.load(open(p, 'rb')); D[d['name']] = d
D.pop('SpongeBob SquarePants Movie, The')
out = {}
for f in sorted(glob.glob('sbm/[0-2][0-9]_*.wav')):
    t = int(f[4:6])
    if t in (15, 19): continue
    x, _ = sf.read(f); u = (np.round(x * 128).astype(int) + 128).clip(0, 255).astype(np.uint8).tobytes()
    hits = []
    for g, d in D.items():
        for k, b in d['samples'].items():
            b = bytes(b)
            # find the longest run of SBM bytes that appears verbatim in this sample (probe with 32-byte seeds)
            best = (0, 0, 0)
            for s0 in range(0, max(1, len(u) - 32), 64):
                j = b.find(u[s0:s0 + 32])
                if j < 0: continue
                a, c = s0, j
                while a > 0 and c > 0 and u[a - 1] == b[c - 1]: a -= 1; c -= 1
                e, h = s0 + 32, j + 32
                while e < len(u) and h < len(b) and u[e] == b[h]: e += 1; h += 1
                if e - a > best[0]: best = (e - a, a, c)
                if best[0] == len(u): break
            if best[0] >= 256:
                hits.append(dict(game=g, sample=k, run=best[0], sbm_start=best[1], cand_start=best[2], cand_len=len(b),
                                 cover=round(best[0] / len(u), 3), date=gax_deep.DATES.get(g, '?')))
    hits.sort(key=lambda h: (-h['cover'], h['date']))
    out[t] = hits
    print(t, INFO[t]['name'], len(u), [(h['game'][:32], h['date'], h['cover'], h['sbm_start'], h['cand_start'], h['cand_len']) for h in hits[:8]], flush=True)
json.dump(out, open('deep/gax_exact.json', 'w'), indent=1)

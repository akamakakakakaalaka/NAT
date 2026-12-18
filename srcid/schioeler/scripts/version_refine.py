"""Second pass of version_check.py for the comparisons that decide a version: every candidate that a drum kit (bank 126-128, a zone
of at most four keys) plays at the group's key, or that is named like the instrument. The first pass searched pitch in 100-cent steps and could miss a
narrow correlation peak between steps (ColomboGMGS2's "Open High Conga" against G0006b: "different" at the grid's best,
"same recording" 0.978 at the true ratio). Here: 100-cent grid, the six best grid points refined in 10-cent steps
(+-60), the best of those in 2-cent steps (+-10), then the deep comparator at the best and at the two runner-up peaks.
usage: SBM_ONLY=<targets> python3 version_refine.py <out.jsonl> <font.sf2> [...]"""
import os, sys, re, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
from version_check import SPEC, ncc_abs, candidates


def relevant(u, keys, pat, nm):
    if re.search(pat, nm, re.I): return True
    for s in u:
        m = re.match(r'(\d+):\d+ .* (\d+)-(\d+)$', s)
        lo, hi = (int(m.group(2)), int(m.group(3))) if m else (0, 0)
        if m and int(m.group(1)) >= 126 and hi - lo <= 3 and any(lo <= k <= hi for k in keys): return True
    return False


if __name__ == '__main__':
    out = sys.argv[1]; fonts = sys.argv[2:]; done = set()
    if os.path.exists(out):
        for l in open(out): r = json.loads(l); done.add((r['target'], r['font'], r['cand']))
    with open(out, 'a') as fo:
        for T in match.TARGETS:
            if T.i not in SPEC: continue
            keys, pat = SPEC[T.i]
            t = deep.highpass(T.x[:min(len(T.x), 4096)], 0.15)
            for fp in fonts:
                for font, nm, r, x, u in candidates(fp, keys, pat):
                    if (T.i, font, nm) in done or not relevant(u, keys, pat, nm): continue
                    base = T.rate / r
                    def at(c):
                        s = base * 2 ** (c / 1200); y = match.stretch(x[:int((len(t) + 2048) / s) + 64], s)
                        if len(y) < 64: return -1.0
                        return ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048))
                    grid = sorted(((at(c), c) for c in range(-2400, 2401, 100)), reverse=True)[:6]
                    fine = sorted(((at(c), c) for _, c0 in grid for c in range(c0 - 60, c0 + 61, 10)), reverse=True)
                    v0, c0 = fine[0]; best = max((at(c), c) for c in range(c0 - 10, c0 + 11, 2))
                    peaks = [best[1]] + [c for _, c in fine[1:] if all(abs(c - p) > 30 for p in [best[1]])][:2]
                    res = None
                    for c in peaks:
                        try: o, _ = deep.compare(T, x, base * 2 ** (c / 1200), None)
                        except Exception as e: print('ERR', T.i, nm, repr(e)[:80], flush=True); continue
                        if res is None or o['detail'] > res[0]['detail']: res = (o, c)
                    if res is None: continue
                    o, c = res
                    rec = dict(target=T.i, font=font, cand=nm, ncc=round(best[0], 3), cents=c, stretch=round(base * 2 ** (c / 1200), 4),
                               uses=u, detail=o['detail'], cover=o['cover'], verdict=o['verdict'])
                    fo.write(json.dumps(rec, default=float) + '\n'); fo.flush()
    print('VERSION_REFINE_DONE', flush=True)

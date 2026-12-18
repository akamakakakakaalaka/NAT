"""Third pass of the version table, for the comparisons that decide it: samples that a kit labelled with a module version
(Bill90's "(GS)", "(88)", "(88pro)"; ColomboGMGS2's "SC55", "MT-32", "SC-88Pro", "SC-8820") plays at the group's key.
The pitch search of the first two passes correlated the whole group sample, which a shorter font sample dilutes
(ColomboGMGS2's SC-55 "Open High Conga" covers 86% of G0006b and scored 0.41 there, "same recording" 0.978 in the deep
comparator). Here the search uses the attack only (first 1024 samples), in 10-cent steps over +-2400 cents and 2-cent steps
around the five best peaks, and the deep comparator runs at all five; the best result is kept.
usage: SBM_ONLY=<targets> python3 version_decisive.py <out.jsonl> <font.sf2> [...]"""
import os, sys, re, json, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
from version_check import SPEC, ncc_abs, candidates
LAB = re.compile(r'\((?:GS|88|88pro)\)|SC-?55|MT-?32|SC-?88 ?Pro|SC-?8820|SC-?8850', re.I)


def decisive(u, keys):
    for s in u:
        m = re.match(r'(\d+):\d+ (.*) / .* (\d+)-(\d+)$', s)
        if not m: continue
        b, kit, lo, hi = int(m.group(1)), m.group(2), int(m.group(3)), int(m.group(4))
        if b >= 126 and hi - lo <= 3 and LAB.search(kit) and any(lo <= k <= hi for k in keys): return True
    return False


if __name__ == '__main__':
    out = sys.argv[1]; fonts = sys.argv[2:]; done = set()
    if os.path.exists(out):
        for l in open(out): r = json.loads(l); done.add((r['target'], r['font'], r['cand']))
    with open(out, 'a') as fo:
        for T in match.TARGETS:
            if T.i not in SPEC: continue
            keys, pat = SPEC[T.i]
            t = deep.highpass(T.x[:1024], 0.15)
            for fp in fonts:
                for font, nm, r, x, u in candidates(fp, keys, pat):
                    if (T.i, font, nm) in done or not decisive(u, keys): continue
                    base = T.rate / r
                    def at(c):
                        s = base * 2 ** (c / 1200); y = match.stretch(x[:int((len(t) + 2048) / s) + 64], s)
                        return (ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048)) if len(y) >= 64 else -1.0)
                    grid = sorted(((at(c), c) for c in range(-2400, 2401, 10)), reverse=True)
                    peaks = []
                    for v, c in grid:
                        if all(abs(c - p) > 30 for p in peaks): peaks.append(c)
                        if len(peaks) == 5: break
                    peaks = [max((at(c), c) for c in range(p - 10, p + 11, 2))[1] for p in peaks]
                    res = None
                    for c in peaks:
                        try: o, _ = deep.compare(T, x, base * 2 ** (c / 1200), None)
                        except Exception as e: print('ERR', T.i, nm, repr(e)[:80], flush=True); continue
                        if res is None or o['detail'] > res[0]['detail']: res = (o, c)
                    if res is None: continue
                    o, c = res
                    fo.write(json.dumps(dict(target=T.i, font=font, cand=nm, cents=c, stretch=round(base * 2 ** (c / 1200), 4), uses=u,
                                             detail=o['detail'], cover=o['cover'], verdict=o['verdict']), default=float) + '\n'); fo.flush()
    print('VERSION_DECISIVE_DONE', flush=True)

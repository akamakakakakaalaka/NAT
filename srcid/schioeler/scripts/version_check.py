"""Version table for product-traced drum groups: compare a group's recording with the sample that every drum kit of the
local GS fonts plays at the group's key(s), plus every sample named like the instrument, so that each module version the
fonts label (Bill90's "(GS)", "(88)", "(88pro)" kits; ColomboGMGS2's "Standard SC55", "Ethnic (SC-88Pro)",
"Asia (SC-8820)", "Standard MT-32" kits) is tested directly, whatever the fast scan kept.
Search: normalised correlation over -2400..+2400 cents (then +-75 in 25-cent steps) around the rate ratio, then the deep
same-recording comparator at the best stretch.
usage: SBM_ONLY=<targets> python3 version_check.py <out.jsonl> <font.sf2> [...]"""
import os, sys, re, json, numpy as np, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep, sf2
from scipy.signal import fftconvolve

SPEC = {   # target: (keys, instrument-name pattern)
    1433: ([63], r'conga|cga'), 10: ([64, 77], r'conga|cga'), 28: ([62], r'conga|cga'), 70: ([62], r'conga|cga'),
    50: ([75, 64], r'conga|cga'), 12: ([37], r'side ?stick|rim'), 34: ([58], r'tabla'),
    57: ([42, 57], r'kotsu|tsuzumi'), 53: ([39], r'brush'), 80: ([38], r'brush'),
    43: ([36, 6], r'jazz ?k|kick ?jazz|jazzk'), 1437: ([36, 6], r'jazz ?k|kick ?jazz|jazzk')}


def ncc_abs(t, y, maxoff):
    n = len(t); need = n + maxoff
    if len(y) < need: y = np.r_[y, np.zeros(need - len(y))]
    y = y[:need]; c = fftconvolve(y, t[::-1], 'valid')[:maxoff + 1]
    cs = np.cumsum(np.r_[0, y * y]); en = np.sqrt(cs[n:n + maxoff + 1] - cs[:maxoff + 1])
    r = np.abs(c) / (np.sqrt((t * t).sum()) * np.maximum(en, 1e-9)); r[en < 1e-6] = 0
    return float(r.max())


def candidates(fp, keys, pat):
    d = sf2.read(fp); S = d['shdr']; use = {}
    for p in sf2.presets(d):
        for ins in p['insts']:
            for z in ins['zones']:
                lo, hi = z['kr']; si = z['sample']
                if si is None or si >= len(S): continue
                nm = S[si]['name'].strip()
                kit = p['bank'] >= 120
                hit = [k for k in keys if lo <= k <= hi] if kit else []
                if hit or re.search(pat, nm, re.I):
                    use.setdefault(si, set()).add(f"{p['bank']}:{p['prog']} {p['name'].strip()} / {ins['inst'].strip()} {lo}-{hi}")
    out, seen = [], set()
    for si, u in use.items():
        s = S[si]; n = s['end'] - s['start']; k = (s['name'].strip(), n)
        if k in seen or n < 64: continue
        seen.add(k)
        x = d['smpl'][s['start']:s['end']].astype(float) / 32768
        out.append((os.path.basename(fp), s['name'].strip(), s['rate'], x - x.mean(), sorted(u)))
    return out


if __name__ == '__main__':
    out = sys.argv[1]; fonts = sys.argv[2:]
    done = set()
    if os.path.exists(out):
        for l in open(out): r = json.loads(l); done.add((r['target'], r['font'], r['cand']))
    with open(out, 'a') as fo:
        for T in match.TARGETS:
            if T.i not in SPEC: continue
            keys, pat = SPEC[T.i]
            t = deep.highpass(T.x[:min(len(T.x), 4096)], 0.15)
            for fp in fonts:
                for font, nm, r, x, u in candidates(fp, keys, pat):
                    if (T.i, font, nm) in done: continue
                    base = T.rate / r; best = (-1, base, 0)
                    def at(c):
                        s = base * 2 ** (c / 1200); y = match.stretch(x[:int((len(t) + 2048) / s) + 64], s)
                        if len(y) < 64: return -1, s
                        return ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048)), s
                    for c in range(-2400, 2401, 100):
                        v, s = at(c)
                        if v > best[0]: best = (v, s, c)
                    c0 = best[2]
                    for c in range(c0 - 75, c0 + 76, 25):
                        v, s = at(c)
                        if v > best[0]: best = (v, s, c)
                    try: o, _ = deep.compare(T, x, best[1], None)
                    except Exception as e: print('ERR', T.i, nm, repr(e)[:80], flush=True); continue
                    rec = dict(target=T.i, font=font, cand=nm, ncc=round(best[0], 3), stretch=round(best[1], 4), uses=u,
                               detail=o['detail'], cover=o['cover'], verdict=o['verdict'])
                    fo.write(json.dumps(rec, default=float) + '\n'); fo.flush()
                    print(T.i, font[:10], nm[:24], round(best[0], 3), o['detail'], o['verdict'][:30], u[:2], flush=True)
            print('done', T.i, flush=True)
    print('VERSION_CHECK_DONE', flush=True)

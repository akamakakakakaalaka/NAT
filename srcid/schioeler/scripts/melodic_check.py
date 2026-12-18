"""Control check for pitched groups whose product rests on credits: every sample of the two GS fonts named like the
instrument, compared with the group by the attack-window pitch search of version_decisive.py and the deep comparator.
usage: SBM_ONLY=<target> python3 melodic_check.py <out.jsonl> <name regex> <font.sf2> [...]"""
import os, sys, re, json, warnings
warnings.filterwarnings('ignore'); sys.path.insert(0, '.'); sys.path.insert(0, '../ms')
import match, deep
from version_check import ncc_abs
import sf2


def candidates(fp, pat):
    """samples named like the instrument, or played by a melodic preset or instrument named like it"""
    d = sf2.read(fp); S = d['shdr']; use = {}
    for p in sf2.presets(d):
        if p['bank'] >= 120: continue
        for ins in p['insts']:
            for z in ins['zones']:
                si = z['sample']
                if si is None or si >= len(S): continue
                if re.search(pat, S[si]['name'], re.I) or re.search(pat, p['name'], re.I) or re.search(pat, ins['inst'], re.I):
                    use.setdefault(si, set()).add(f"{p['bank']}:{p['prog']} {p['name'].strip()} / {ins['inst'].strip()} {z['kr'][0]}-{z['kr'][1]}")
    out, seen = [], set()
    for si, u in use.items():
        s = S[si]; n = s['end'] - s['start']; k = (s['name'].strip(), n)
        if k in seen or n < 64: continue
        seen.add(k); x = d['smpl'][s['start']:s['end']].astype(float) / 32768
        out.append((os.path.basename(fp), s['name'].strip(), s['rate'], x - x.mean(), sorted(u)))
    return out

if __name__ == '__main__':
    out, pat = sys.argv[1], sys.argv[2]; fonts = sys.argv[3:]; done = set()
    if os.path.exists(out):
        for l in open(out): r = json.loads(l); done.add((r['target'], r['font'], r['cand']))
    with open(out, 'a') as fo:
        for T in match.TARGETS:
            t = deep.highpass(T.x[:2048], 0.15)
            for fp in fonts:
                for font, nm, r, x, u in candidates(fp, pat):
                    if (T.i, font, nm) in done: continue
                    base = T.rate / r
                    def at(c):
                        s = base * 2 ** (c / 1200); y = match.stretch(x[:int((len(t) + 2048) / s) + 64], s)
                        return (ncc_abs(t, deep.highpass(y, 0.15), min(len(y), 2048)) if len(y) >= 64 else -1.0)
                    grid = sorted(((at(c), c) for c in range(-3600, 3601, 10)), reverse=True)
                    peaks = []
                    for v, c in grid:
                        if all(abs(c - p) > 30 for p in peaks): peaks.append(c)
                        if len(peaks) == 4: break
                    peaks = [max((at(c), c) for c in range(p - 10, p + 11, 2))[1] for p in peaks]
                    res = None
                    for c in peaks:
                        try: o, _ = deep.compare(T, x, base * 2 ** (c / 1200), None)
                        except Exception as e: print('ERR', T.i, nm, repr(e)[:80], flush=True); continue
                        if res is None or o['detail'] > res[0]['detail']: res = (o, c)
                    if res is None: continue
                    o, c = res
                    fo.write(json.dumps(dict(target=T.i, font=font, cand=nm, cents=c, uses=u[:8], detail=o['detail'], cover=o['cover'],
                                             verdict=o['verdict']), default=float) + '\n'); fo.flush()
    print('MELODIC_CHECK_DONE', flush=True)

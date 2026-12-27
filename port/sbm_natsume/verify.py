#!/usr/bin/env python3
"""verify.py <config.json> <set dir> [song index ...]: play every built song in the emulator past its loop and compare,
frame by frame, what the sound hardware does with what the plan says: square/wave pitch, sample address and play rate."""
import glob, json, os, struct, subprocess, sys, tempfile
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path[:0] = [HERE, os.path.join(ROOT, 'analysis', 'drvstats')]
import extract as X


def check(mini, t, lp, end, B):
    img = X.rom_image(mini); N = end + (min(end - lp, 1500) if lp is not None else 60)
    with tempfile.NamedTemporaryFile() as f:
        subprocess.run([X.G2W, mini, '/dev/null', '32000', '%.2f' % (N / 59.7275 + 1), '0', '--deep', f.name], check=True, capture_output=True); d = np.fromfile(f.name, X.DT)
    p, hw = d['psg'].astype(int), d['hw'].astype(int); lv = hw[:, :4]
    def ev(v):
        o = [(x[0] + (2 if x[5] is not None and x[1] - x[0] > 3 else 0), x[1], x[2], x[3]) for x in v]      # skip the 2-frame grace note
        if lp is not None: o += [(a + end - lp, b + end - lp, k, q) for a, b, k, q in o if a >= lp and a + end - lp < N]
        return o
    res = {}; off = None
    # offset: first frame the hardware sounds against the first note in the plan
    ref = [(s, v) for s, v in t.items() if s < 3]; best = (-1, 0)
    pit = {s: np.where(lv[:, s] > 0, X.psg_pitch(p, s), np.nan) + (12 if s == 2 else 0) for s in (0, 1, 2)}
    want = {}
    for s, v in ref:
        e = np.full(N + 40, np.nan)
        for a, b, k, _ in ev(v): e[a:b] = k
        want[s] = e
    for o in range(0, 30):
        h = sum((np.abs(pit[s][o:o + N] - want[s][:len(pit[s][o:o + N])]) < .6).sum() for s in want)
        if h > best[0]: best = (h, o)
    off = best[1]
    for s in want:
        q = pit[s][off:off + N]; w = want[s][:len(q)]; m = np.isfinite(w) & np.isfinite(q); res[s] = [(np.abs(q[m] - w[m]) < .6).mean(), np.isfinite(w[:len(q)]).sum() and (np.isfinite(w) & np.isfinite(q)).sum() / np.isfinite(w).sum()]
        bad = [i for i in np.flatnonzero(m) if abs(q[i] - w[i]) >= .6]
        if '-v' in sys.argv and bad: print(os.path.basename(mini)[:20], 'slot', s, [(int(i), float(w[i]), round(float(q[i]), 1)) for i in bad[:200:20]])
        a = end if lp is not None else None
        if a is not None and m[a:].any(): res[s].append((np.abs(q[a:][m[a:]] - w[a:][m[a:]]) < .6).mean())
    for s, k, src in ((8, 0, 'd1src'), (9, 1, 'd2src')):
        if s not in t: continue
        cache = {}; ok = n = pok = 0
        for a, b, key, pt in ev(t[s]):
            c = off + a + min(2, b - a - 1)
            if c >= len(d) or b - a < 2: continue
            m = X.nat_sample(img, int(d[src][c]), cache); n += 1
            if not m or 'hdr' not in m: continue
            if s == 8: exp = B.host.ins[B.idx[pt['ins']]]
            else: exp = B.host.drum.get(key)
            ok += m['hdr'] == exp; sel = (hw[c, 15] >> (10 + 4 * k)) & 1; tm = hw[c, 19 if sel else 17]; hz = 16777216 / max(1, 65536 - tm)
            sz, rate, fine, root = struct.unpack_from('<IHBB', img, exp - 0x08000000); pok += abs(12 * np.log2(hz / (rate * 2 ** ((key - root) / 12)))) < .3
        res[s] = [ok / max(1, n), pok / max(1, n)]
    return off, res


def main():
    import build, importlib
    cfg = json.load(open(sys.argv[1])); sys.path.append(cfg['source']); import source, songs
    want = [int(x) for x in sys.argv[3:] if x.isdigit()] or sorted(songs.PLANS); B = build.Bank(cfg); J = []
    for i in sorted(songs.PLANS):                           # all of them: the instrument numbers depend on it
        src = source.load(i); t, lp, end = songs.PLANS[i](src).tracks(); B.song(t, lp, end)
        if i in want: J.append((i, src['name'], t, lp, end))
    B.host.finish(); lo = 1
    with ThreadPoolExecutor(3) as ex: R = list(ex.map(lambda j: check(os.path.join(sys.argv[2], j[1] + '.minigsf'), *j[2:], B), J))
    for j, (o, r) in zip(J, R):
        print('%2d %-32s offset %d ' % (j[0], j[1][:32], o) + '  '.join({0: 'sq1', 1: 'sq2', 2: 'wave', 8: 'pcm', 9: 'kit'}[s] + ' ' + '/'.join('%.3f' % x for x in v) for s, v in sorted(r.items())), 'loops' if j[3] is not None else 'once')


if __name__ == '__main__': main()

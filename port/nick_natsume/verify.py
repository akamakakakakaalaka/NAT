#!/usr/bin/env python3
"""verify.py <config.json> <out dir> [sequence ...]: builds the sets, plays every song in the emulator past its loop and compares, frame by frame, what the sound hardware does with what the plan says:
pitch of the squares and the wave, sample address and play rate of the PCM voices, the kit's drums, and that nothing stops. A chip voice's three numbers: pitch, share of the note time it sounds (envelopes that die away before the note's end lower it), pitch after the loop."""
import json, os, struct, subprocess, sys, tempfile
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ThreadPoolExecutor
import build, extract as X, host


def check(mini, E, lp, end, Ho, img):
    N = end + (min(end - lp, 1500) if lp is not None else 60)
    with tempfile.NamedTemporaryFile() as f: subprocess.run([X.G2W, mini, '/dev/null', '32000', '%.2f' % (N / 59.7275 + 1), '0', '--deep', f.name], check=True, capture_output=True); d = np.fromfile(f.name, X.DT)
    p, hw = d['psg'].astype(int), d['hw'].astype(int); lv = hw[:, :4]; pit = {s: np.where(lv[:, s] > 0, X.psg_pitch(p, s), np.nan) + (12 if s == 2 else 0) for s in (0, 1, 2)}; want = {}; res = {}
    def ev(v): v = [x for x in v if x[1] > x[0]]; return v + ([(a + end - lp, b + end - lp, k, q) for a, b, k, q in v if a >= lp and a + end - lp < N] if lp is not None else [])
    for s in (0, 1, 2):
        if E.get(s):
            e = np.full(N + 40, np.nan)
            for a, b, k, st in ev(E[s]): e[a:b] = k + st['transpose'] + (0 if not st.get('fine') else 0)
            want[s] = e
    best = (-1, 0)
    for o in range(0, 40):
        h = sum((np.abs(pit[s][o:o + N] - want[s][:len(pit[s][o:o + N])]) < .6).sum() for s in want)
        if h > best[0]: best = (h, o)
    off = best[1]
    for s in want:
        q = pit[s][off:off + N]; w = want[s][:len(q)]; m = np.isfinite(w) & np.isfinite(q); res[s] = [(np.abs(q[m] - w[m]) < .6).mean() if m.any() else 0, m.sum() / max(1, np.isfinite(w).sum())]
        if '-v' in sys.argv: bad = [i for i in np.flatnonzero(m) if abs(q[i] - w[i]) >= .6]; print(os.path.basename(mini)[:20], 'slot', s, [(int(i), float(w[i]), round(float(q[i]), 1)) for i in bad[:200:20]]) if bad else None
        if lp is not None and m[end:].any(): res[s].append((np.abs(q[end:][m[end:]] - w[end:][m[end:]]) < .6).mean())
    for s, k, src in ((8, 0, 'd1src'), (9, 1, 'd2src')):
        if not E.get(s): continue
        ok = n = pok = 0; cache = {}
        for a, b, key, st in ev(E[s]):
            c = off + a + min(2, b - a - 2)                       # a note sounds one frame less than it is written
            if c >= len(d) or b - a < 3: continue
            q, i = Ho.key(s, key, st)
            if q is None: continue
            exp = Ho.kit[q] if st['mode'] == 2 else Ho.ins[i]; m = X.nat_sample(img, int(d[src][c]), cache); n += 1
            inside = exp + 8 <= int(d[src][c]) <= exp + 8 + struct.unpack_from('<I', img, exp - host.B)[0] + 32
            if not inside and (not m or 'hdr' not in m): continue
            same = inside or m['hdr'] == exp or img[m['hdr'] - host.B + 16:m['hdr'] - host.B + 80] == img[exp - host.B + 16:exp - host.B + 80]; ok += same
            sel = (hw[c, 15] >> (10 + 4 * k)) & 1; tm = hw[c, 19 if sel else 17]; hz = 16777216 / max(1, 65536 - tm); _, rate, fine, root = struct.unpack_from('<IHBB', img, exp - host.B); kk = q if st['mode'] == 2 else key + st['transpose']; pok += abs(12 * np.log2(hz / (rate * 2 ** ((kk - root) / 12)))) < .6
        res[s] = [ok / max(1, n), pok / max(1, n)]
    return off, res, len(d)


def main():
    W = build.World(json.load(open(sys.argv[1]))); want = [a for a in sys.argv[3:] if a[0] != '-']; J = []; W.share()
    for g in ('VI', 'TB', 'GD'):
        K = [k for k in W.T if k.startswith(g) and k in W.ds and (not want or any(k.startswith(w) for w in want))]
        if K: R, Ho, n = build.make(W, g, K, os.path.join(sys.argv[2], g)); img = X.rom_image(R[0][0]); J += [(x, Ho, img) for x in R]
    with ThreadPoolExecutor(4) as ex: Z = list(ex.map(lambda j: check(j[0][0], *j[0][3:6], j[1], j[2]), J))
    bad = 0
    for (x, _, _), (o, r, n) in zip(J, Z):
        low = min(v for s, w in r.items() for v in (w if s > 3 else w[:1] + w[2:])); bad += low < .97; print('%-10s %-34s off %2d ' % (x[1], W.T[x[1]]['title'][:34], o) + '  '.join({0: 'sq1', 1: 'sq2', 2: 'wave', 8: 'pcm', 9: 'kit'}[s] + ' ' + '/'.join('%.3f' % y for y in v) for s, v in sorted(r.items())), 'loops' if x[4] is not None else 'once', '' if low >= .97 else '  <--')
    print('songs', len(J), 'below .97:', bad)


if __name__ == '__main__': main()

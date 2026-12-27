#!/usr/bin/env python3
"""Play the built GBS, read the notes back from the sound hardware's registers and compare them with the arrangement.

usage: verify.py palsum.pkl songs.py out.gbs gbs2wav chipstate [song ...]"""
import sys, os, subprocess, tempfile
import numpy as np
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build
REC = np.dtype([('per', '<u2', 3), ('vol', 'u1', 4), ('duty', 'u1', 2), ('noise', 'u1'), ('trig', 'u1'), ('dmc', 'u1', 3), ('pan', 'u1'), ('init', 'u1', 2), ('wave', 'u1', 16)])


def capture(gbs, k, frames, g2w, cs):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([g2w, '--regs', gbs, d + '/r', str(k), str(frames)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run([cs, 'gb', d + '/r', str(frames), d + '/o'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return np.frombuffer(open(d + '/o', 'rb').read(), REC)


def check(a):
    pals, songs, gbs, g2w, cs, k = a; s = next(x for x in build.load(pals, songs) if x.k == k); end, lp = s.end(), s.loopf(); n = 2 * end - lp + 60
    x = capture(gbs, k, n, g2w, cs); per = x['per'].astype(float); r = dict(k=k, title=s.title); off = None
    f0 = [131072, 131072, 65536]
    midi = [69 + 12 * np.log2(np.maximum(1e-9, f0[c] / np.maximum(1, 2048 - per[:, c])) / 440) for c in range(3)]
    N = [s.frames(c) for c in range(4)]
    first = min(q[0][0] for q in N[:3] if q); c0 = next(c for c in (1, 0, 2) if N[c] and N[c][0][0] == first); off = int(np.flatnonzero((x['vol'][:, c0] > 0))[0]) - first
    for c in range(3):
        if not N[c]: continue
        bad = tot = 0; w = []
        for i, q in enumerate(N[c]):
            a_, b_ = q[0] + off, q[1] + off; want = q[2]
            if c == 2 and s.sec[q[4]]['wave']['per'] == 2: want -= 12                 # two periods in the wave: the register is an octave lower
            if c == 2 and want + (12 if s.sec[q[4]]['wave']['per'] == 2 else 0) < (36 if s.sec[q[4]]['wave']['per'] == 2 else 24): want += 12
            got = np.median(midi[c][a_ + 1:max(a_ + 2, min(b_ - 1, a_ + 8))]); v = x['vol'][a_ + 1:b_, c].max() if b_ > a_ + 1 else 1
            tot += 1
            if abs(got - want) > .45 or v < 1: bad += 1; w.append((i, q[0], want, round(float(got), 1), int(v)))
        r['ch%d' % c] = (tot - bad, tot); r.setdefault('bad', []).extend([(c, *z) for z in w[:4]])
    bad = []
    for i, q in enumerate(N[3]):                                      # every drum hit: its first noise register value at its first volume, on time
        kit = s.sec[q[4]]['p']['kit']; st = kit.get(q[2]) or kit[{'H': 'h', 'O': 'H', 'T': 'K'}[q[2]]]; a_ = q[0] + off; w = x[a_ - 1:a_ + 3]
        if not ((w['noise'] == st[0][0]) & (w['vol'][:, 3] == st[0][1])).any(): bad.append((3, i, q[0], q[2], [(hex(int(z['noise'])), int(z['vol'][3])) for z in w], st[0]))
    r['ch3'] = (len(N[3]) - len(bad), len(N[3])); r.setdefault('bad', []).extend(bad[:3])
    p1, p2 = x[lp + off + 4:end + off], x[end + off + 4:2 * end - lp + off]; m = min(len(p1), len(p2))
    p1, p2 = p1.copy(), p2.copy()
    for q in (p1, p2):                                                # settings of a silent channel do not matter
        q['noise'][q['vol'][:, 3] == 0] = 0
        for c in range(3): q['per'][q['vol'][:, c] == 0, c] = 0
    A = np.stack([p1[f][:m] if p1[f].ndim == 1 else p1[f][:m].sum(1) for f in ('per', 'vol', 'duty', 'noise')], 1); B = np.stack([p2[f][:m] if p2[f].ndim == 1 else p2[f][:m].sum(1) for f in ('per', 'vol', 'duty', 'noise')], 1)
    r['loop'] = float((A == B).all(1).mean()); r['off'] = off
    return r


if __name__ == '__main__':
    pals, songs, gbs, g2w, cs = sys.argv[1:6]; ks = [int(k) for k in sys.argv[6:]] or [s.k for s in build.load(pals, songs)]
    with ProcessPoolExecutor(4) as e:
        for r in e.map(check, [(pals, songs, gbs, g2w, cs, k) for k in ks]):
            print('%2d %-12s' % (r['k'], r['title']), ' '.join('%s %d/%d' % (n, *r[c]) for n, c in (('sq1', 'ch0'), ('sq2', 'ch1'), ('wave', 'ch2'), ('drums', 'ch3')) if c in r), 'second pass equal %.1f%%' % (100 * r['loop']), 'offset', r['off'], r.get('bad') or '')

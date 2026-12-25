"""check.py <raw.pkl> <config.json> <sets dir>…: the notes capture.py read from the running driver against the bytecode of the 2002 builds (port/gun_arr/gun.py): of the notes one side has, how many the other side has at the same frame (+-1), on the same channel kind and at the same pitch"""
import sys, os, pickle, json, collections
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [R + '/port/gun_arr', R + '/analysis/drvstats', H]
import gun as G, extract as X
from psf import load


def main(raw, cfg, dirs):
    D = pickle.load(open(raw, 'rb')); C = json.load(open(cfg)); by = collections.defaultdict(list)
    for g, f, r in D: by[g].append((f, r))
    for d in dirs:
        g = C[os.path.basename(d.rstrip('/'))]; T = collections.Counter()
        for f, r in by[g['name']]:
            img = X.rom_image(os.path.join(d, f)); rom = G.Rom(bytes(img)); n = load(os.path.join(d, f))[2][0]
            try: S = rom.song(n)
            except Exception: T['unread'] += 1; continue
            A = collections.defaultdict(set); B = collections.defaultdict(set); lim = {}                                # a pass of the song: up to the last event of every track
            for c, ev in enumerate(S):
                ev = ev[:next((i + 1 for i, e in enumerate(ev) if e[1] == 'raw' and e[2] != 1), len(ev))]                # the 2001 builds have events the reader does not know: compared up to there
                q = c if c < 4 else 'pcm'; e = min(ev[-1][0] if ev else 0, r['end'] - 40); lim[q] = min(lim.get(q, 1 << 30), e) if e > 60 else lim.get(q, 1 << 30)
                for t, k, *a in ev:
                    if k == 'legato' and c < 4 and a[0] or k == 'note' and c >= 4 and a[0]: A[q].add((t, (a[1] if k == 'legato' else a[2]) if c != 3 else 0))
            for z in r['notes']: B[z[0] if z[0] < 4 else 'pcm'].add((z[1], round(z[3]) - 36 if z[0] < 3 else 0 if z[0] == 3 else round(z[3])))
            best = max(range(0, 40), key=lambda o: sum((t + o, p) in B[c] for c in A for t, p in A[c] if t < 1500))
            for c in A:
                a = {(t + best, p) for t, p in A[c] if t < lim[c]}; b0 = {q for q in B[c] if best <= q[0] < best + lim[c]}; near = lambda x, Y: any((x[0] + i, x[1]) in Y for i in (0, 1, -1, 2)); up = max((0, 12, -12), key=lambda u: sum((t + 0, p + u) in b0 for t, p in a)); a = {(t, p + up) for t, p in a}
                T[c, 'read'] += len(a); T[c, 'found'] += sum(near(x, b0) for x in a); T[c, 'heard'] += len(b0); T[c, 'real'] += sum(near(x, a) for x in b0)
        print(g['name'].ljust(34), 'unread', T['unread'], *['| %s %d notes, found %.3f; heard %d, real %.3f' % (c, T[c, 'read'], T[c, 'found'] / T[c, 'read'], T[c, 'heard'], T[c, 'real'] / max(1, T[c, 'heard'])) for c in (0, 1, 2, 3, 'pcm') if T[c, 'read']])


if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3:])

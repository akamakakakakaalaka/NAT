#!/usr/bin/env python3
"""pool.py <folder of GSF sets> <out.pkl>: every song of the Natsume GBA driver games as bytecode notes, with the settings of each note.

out: {game: dict(img=ROM image, table, songs=[dict(n, title, T={slot: [dict(f, len, key, st)]}, loop, end, bt=frames per beat)])}. Scratch only: it holds game data."""
import sys, os, glob, pickle, struct, json, re
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [P + '/natq_sf', P, os.path.dirname(P) + '/analysis/drvstats']
import seqs, collections
import natsume_seq as NS
from extract import rom_image
from concurrent.futures import ProcessPoolExecutor
SAME = {'Medarot G'}                                       # the same music as Medabots AX


def titles(g):
    """song number -> title from this repository's tracklists (by the number in the file name)"""
    T = {}
    for f in glob.glob(os.path.dirname(P) + '/tracklists/*.json'):
        d = json.load(open(f)); n = os.path.basename(f)[:-5]
        if any(k and (g.startswith(k) or k.startswith(g)) for k in n.split(' + ')):
            for t in d['tracks']:
                m = re.search(r'(\d+)\.minigsf$', t['file']); q = int(m[1]) if m else int(t['file'][:2])
                if t.get('title'): T[q] = t['title']
    return T


def blocks(rd, start, most=60 * 200):
    """lengths (frames) of the repeated and called blocks of one track: they are whole bars, or simple parts of one"""
    A = NS.ARGS_GBA; f = 0; pc = start; hi = 0; L = {}; st = []; out = collections.Counter(); seen = set(); g = 0
    while f < most and g < 60000:
        g += 1; b = rd(pc)
        if b < 0x90: f += rd(pc + 1) + 1 + 256 * hi; hi = 0; pc += 2; continue
        if b < 0xE0: pc += 1; continue
        n = A.get(b, 0); a = [rd(pc + 1 + i) for i in range(n)]; nx = pc + 1 + n; ad = lambda: a[0] | a[1] << 8 | a[2] << 16 | a[3] << 24
        if b == 0xE0: f += a[0] + 1 + 256 * hi; hi = 0
        elif b in (0xF0, 0xF2): L[b] = [a[0], nx, f]
        elif b in (0xF1, 0xF3) and b - 1 in L:
            q = L[b - 1]; out[f - q[2]] += 1; q[0] -= 1; q[2] = f
            if q[0] > 0: nx = q[1]
        elif b == 0xF4:
            if ad() in seen: break
            seen.add(ad()); nx = ad()
        elif b == 0xF5: st.append((nx, f)); nx = ad()
        elif b == 0xF6 and st: nx, f0 = st.pop(); out[f - f0] += 1
        elif b == 0xFA: hi = a[0]
        elif b == 0xFF: break
        pc = nx
    return out


def events(img, table, n, most=60 * 200):
    """every voice up to the end of the longest one: a voice that jumps back earlier (a drum or bass pattern of a few bars) is played on"""
    rd = NS.gba_reader(img); s = NS.gba_song(img, table, n); Q = {sl: NS.Seq(rd, s['ptrs'][sl], max_frames=most) for sl in s['slots']}; T = {}
    lp = [(q.end_frame - q.loop_frame, q.loop_frame, q.end_frame) for q in Q.values() if q.loop_frame is not None]; end = max([q.end_frame for q in Q.values()] or [0]); loop = None
    if lp: z = max(lp, key=lambda x: (x[2], x[0])); loop = (z[1], z[2]); end = max(end, z[2])
    for sl, q in Q.items():
        v = [dict(f=e[1], len=e[2], key=e[3], st=e[4]) for e in q.events if e[0] == 'note']
        if q.loop_frame is not None and q.end_frame < end and q.end_frame - q.loop_frame > 5:
            L = q.end_frame - q.loop_frame; body = [x for x in v if x['f'] >= q.loop_frame]; k = 1
            while body and q.loop_frame + k * L < end and k < 4000: v += [dict(x, f=x['f'] + k * L) for x in body if x['f'] + k * L < end]; k += 1
        if sl == 3:
            for x in v: x['st']['mode'] = 2                       # some games leave out FE 02 here: the noise voice always plays the kit
        T[sl] = v
    return T, loop, end


def one(a):
    d, g = a; F = sorted(glob.glob(glob.escape(d) + '/*.minigsf')); img = rom_image(F[0]) if F else open(glob.glob(glob.escape(d) + '/*.gba')[0], 'rb').read(); tb, n = seqs.natsume_songs(img); S = []; T0 = titles(g)
    for i in range(n):
        T, lp, end = events(img, tb, i); rd = NS.gba_reader(img); S.append(dict(n=i, title=T0.get(i), T=T, loop=lp, end=end, blk=sum((blocks(rd, p) for p in NS.gba_song(img, tb, i)['ptrs'].values()), collections.Counter())))
    return g, dict(img=bytes(img), table=tb, songs=S, set=d)


if __name__ == '__main__':
    J = [(d, os.path.basename(d)) for x in sys.argv[1].split(',') for d in sorted(glob.glob(x + '/*')) if os.path.basename(d) not in SAME]
    with ProcessPoolExecutor(3) as ex: R = dict(ex.map(one, J))
    pickle.dump(R, open(sys.argv[2], 'wb'))
    for g, r in R.items():
        L = [s for s in r['songs'] if s['end'] > 600]; print('%-52s songs %3d titled %3d long %3d' % (g, len(r['songs']), sum(1 for s in r['songs'] if s['title']), len(L)))

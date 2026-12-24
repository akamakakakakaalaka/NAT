#!/usr/bin/env python3
"""Which set of instruments does a song need? In most of these games the set is loaded apart from the song.

    python3 sets.py game.sfc outdir song(hex) ...

Every set is loaded before the song, and the samples the song then plays are looked at: is there a whole sample at the
address the directory gives? Sets that supply everything are listed, grouped by the sample data the song really uses;
one SPC per set is kept as outdir/SONG_SET.spc. Where several groups remain, the game's own table of (set, song) pairs
decides: look for the code that calls the two loaders one after the other.
"""
import hashlib, os, sys
import numpy as np
from compare import play
from konami import Snes, find, rip, sample_sets, settle


def sample(b, k):
    """(start, BRR data up to the end flag) of directory entry k in an SPC file"""
    ram = b[0x100:0x10100]; d = b[0x1015d] * 256 + 4 * k; a = p = ram[d & 0xffff] | ram[(d + 1) & 0xffff] << 8
    while p < 0xfff7 and not ram[p] & 1: p += 9
    return a, ram[a:p + 9]


def check(b, srcs):
    """{sample number: what is wrong with it}; 'starts mid-sample' alone also happens in healthy songs"""
    out = {}; ram = b[0x100:0x10100]
    for k in sorted(srcs):
        a, x = sample(b, k); x = np.frombuffer(x, np.uint8)
        if a < 0x200 or a + len(x) >= 0xfff7 or not len(x): out[k] = 'runs out'
        elif (x != 0).mean() < .15 and len(x) > 40: out[k] = 'empty'
        elif (x[::9] >> 4 > 12).mean() > .03: out[k] = 'not BRR'
        elif not ram[a - 9] & 1: out[k] = 'starts mid-sample'
    return out


if __name__ == '__main__':
    s = Snes(sys.argv[1]); i = find(s.rom); st = settle(s, i); entry, last = sample_sets(s.rom, i); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    print('sets:', last // 3 + 1 if entry else 'none loaded apart')
    for a in (int(x, 16) for x in sys.argv[3:]):
        T = []
        for q in [None] + (list(range(0, last + 1, 3)) if entry else []):
            b, d = rip(s, st, i, a, (0, 3), pre=((entry, q),) if q is not None else ())
            if b: p = os.path.join(out, '%03x_%s.spc' % (a, '--' if q is None else '%02x' % (q // 3))); open(p, 'wb').write(b); T.append((p, b))
        good = {}; bad = []
        for (p, b), (n, r) in zip(T, play([p for p, _ in T], 25)):
            u = sorted(set(n['src'].tolist())); c = check(b, u); name = p[-6:-4]
            if set(c.values()) - {'starts mid-sample'}: bad.append(name); continue
            good.setdefault((hashlib.md5(b''.join(sample(b, k)[1] for k in u)).hexdigest(), tuple(c)), []).append(name)
        print('%03x' % a, ' | '.join(','.join(v) + (' (mid-sample: %s)' % ','.join(map(str, k[1])) if k[1] else '') for k, v in good.items()) or 'no set fits', ' missing samples with:', ','.join(bad) or '-', flush=True)

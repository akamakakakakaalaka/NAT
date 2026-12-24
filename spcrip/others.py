"""Rip the games whose songs are not started through the usual table loader of konami.py.

    python3 others.py game.sfc outdir

Madara 2 (Konami, an earlier loader): JSL $01D557, A = song id from $4C, 64 songs.
"""
import json, os, sys
import numpy as np
from snes import Snes


def keyed(s, after, wait):
    """the snapshot taken right before the first key-on that follows port write number `after`"""
    for q in range(0, wait, 4):
        k = s.keys(); late = np.flatnonzero(k['ports'] > after)
        if len(late): return s.files()[k[late[0]]['file']], int(k[late[0]]['frame'])
        s.run(4)
    return None, None


def madara(s, n):
    a = 0x4c + n; t = s.call(0x01d557, a=a, mx=0, wait=600)
    if t is None: return None, dict(why='loader did not return')
    for q in range(0, 120, 2):          # the interrupt handler sends the id afterwards
        p = s.ports(); w = np.flatnonzero((p['port'] == 0) & (p['val'] == a) & (p['pc'] == 0x8503))
        if len(w): r, f = keyed(s, w[-1], 600); return r, dict(id=a, took=t, writes=len(p))
        s.run(2)
    return None, dict(why='id not sent', id=a)


GAMES = [('Madara 2', madara, range(64), 1500)]


def main(rom, out):
    name = os.path.basename(rom); f, songs, start = next(g[1:] for g in GAMES if g[0] in name); os.makedirs(out, exist_ok=True)
    s = Snes(rom); s.log(1, 0, 3000, 0); s.run(start); st = s.save(); log = {}
    for n in songs:
        s.load(st); s.log(1, 0, 3000, 0); r, why = f(s, n); log[n] = dict(ok=r is not None, **why); print(n, hex(n), 'ok' if r else '--', why, flush=True)
        if r: open(f'{out}/{n:03x}.spc', 'wb').write(r)
    json.dump(log, open(f'{out}/log.json', 'w'), default=int)


if __name__ == '__main__': main(*sys.argv[1:3])

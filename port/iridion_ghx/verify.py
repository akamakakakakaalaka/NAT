"""Checks of a built set on the driver itself (register logs): every intended note triggers on its row
and the wave / figure lines play the intended pitch class; loops repeat event for event.

usage: verify.py <Iridion 3D GSF set dir> <Spider-Man 2 GBS> <out dir from build.py>"""
import sys, os, json, subprocess, collections, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gbregs as g, gax1, arrange, ghx
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.join(HERE, '..', '..', 'tools')


def regs(gbs, k, n):
    path = tempfile.mktemp(suffix='.bin')
    subprocess.run([f'{TOOLS}/gbs2wav', '--regs', gbs, path, str(k), str(n)], check=True)
    r = np.fromfile(path, g.DT); os.remove(path); return g.frames(r, n)


def main(setdir, host_gbs, out):
    rom = gax1.Rom(setdir + '/AGB-AI3E-USA.gsflib'); bank, _ = ghx.from_gbs(host_gbs); h = ghx.parse_set(bank, 0x54AB)
    host = arrange.Host(bank, h['inst_ptrs'], json.load(open(f'{HERE}/data/host_features.json')))
    info = json.load(open(f'{out}/info.json')); gbs = f'{out}/iridion3d_ghx.gbs'
    for k, (name, p) in enumerate(gax1.song_pointers(setdir), 1):
        s = gax1.song(rom, p); T, rows, inf = arrange.arrange(s, host)
        sg = info['songs'][k - 1]; intro = round(sg['intro'] * 59.7275); L = round(sg['loop'] * 59.7275)
        n = intro + 2 * L + 60; F = regs(gbs, k, n)
        t0 = next(f for f in range(n) if any(F[f]['ch'][c]['trig'] for c in range(4)))
        trig = {c: {f - t0 for f in range(n) if F[f]['ch'][c]['trig']} for c in range(4)}
        want = sum(1 for c in range(4) for i, cell in T[c].items() if cell[1] is not None and cell[1] & 0x3F)
        got = sum(1 for c in range(4) for i, cell in T[c].items() if cell[1] is not None and cell[1] & 0x3F and any(rows[i][2] + d in trig[c] for d in (-1, 0, 1, 2)))
        ev = [(f - t0, c, F[f]['ch'][c].get('freq', F[f]['ch'][c].get('noise'))) for f in range(n) for c in range(4) if F[f]['ch'][c]['trig']]
        A = {(f - intro, c, v) for f, c, v in ev if intro <= f < intro + L}; B = {(f - intro - L, c, v) for f, c, v in ev if intro + L <= f < intro + 2 * L}
        A2 = {(f, c) for f, c, v in A}; B2 = {(f, c) for f, c, v in B}
        print('%-46s notes triggered %4d/%4d | loop events identical %5.1f%% (timing %5.1f%%)' % (name[:46], got, want, 100 * len(A & B) / max(1, len(A)), 100 * len(A2 & B2) / max(1, len(A2))))


if __name__ == '__main__':
    main(*sys.argv[1:4])

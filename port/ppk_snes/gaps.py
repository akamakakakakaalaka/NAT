#!/usr/bin/env python3
"""gaps.py <plans.json> <dir with built.pkl> [game ...]: half bars in which the Pocket song sounds but the SPC file is (nearly) silent, 24 dB or more under the track's usual level."""
import json, os, pickle, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import build, audio, ppk


def one(a):
    x, z, r = a; rd = ppk.Read(ppk.Song(x[0], x[1], z)); y = audio.play(dict(r, rep=0))[0].mean(1); y = y - y.mean(); h = rd.bt / 2; n = rd.nb * 2; on = np.zeros(n); lv = np.full(n, -99.)
    for v in rd.P.values():
        for q in v:
            for i in range(max(0, int(q['t'] // h)), min(n, int(-(-q['e'] // h)))): on[i] += max(0, min(q['e'], (i + 1) * h) - max(q['t'], i * h)) / h * (q['vel'] * q['vol']) ** .5
    for q in rd.D:
        i = int(q['t'] // h)
        if 0 <= i < n: on[i] += .3
    for i in range(n):
        a, b = (int(32000 * build.seconds(r['tempo'], 0, max(0, (j * h + rd.lead) / 2)) + 900) for j in (i, i + 1)); s = y[a:b]
        if len(s) > 2000: lv[i] = 20 * np.log10(np.sqrt(np.mean(s ** 2)) / 32768 + 1e-6)
    u = np.median(lv[on > .3]) if (on > .3).any() else -30; bad = [i / 2 + 1 for i in range(n) if on[i] > .3 and lv[i] < max(u, -40) - 24 and lv[i] > -99]; return x, n, bad


def main():
    from multiprocessing import Pool
    P = json.load(open(sys.argv[1])); R = {x: r for x, r in pickle.load(open(sys.argv[2] + '/built.pkl', 'rb')).items() if 'file' in r and (len(sys.argv) < 4 or x[0] in sys.argv[3:] or '%s:%d' % x in sys.argv[3:])}
    with Pool(4) as p: O = sorted(p.imap_unordered(one, [(x, P['%s:%d' % x].get('z', 1), r) for x, r in R.items()], chunksize=4), key=lambda o: (-len(o[2]) / o[1], o[0]))
    print('tracks', len(O), 'half bars', sum(o[1] for o in O), 'silent', sum(len(o[2]) for o in O), 'in', sum(bool(o[2]) for o in O), 'tracks'); [print('  %s:%d' % x, '%d of %d' % (len(b), n), b[:12]) for x, n, b in O if b]


if __name__ == '__main__': main()

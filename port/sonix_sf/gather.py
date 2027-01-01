"""gather.py <out.pkl> <folder of ROM images> <raw.pkl>: the songs read by capture.py as one body, in the layout of port/natq_sf/gm/roles.py, for port/natq_sf/gm/sounds.py; the work is port/gun_sf/gather.py's. Before that:
  a song that repeats another one of its game is left out
  the recordings that no song plays join as one song a game of single notes at their own speed: sound effects, speech, and instruments of the drum maps left over"""
import os, sys, pickle, collections, importlib.util
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H]
import bank as K
from capture import PER, FPS, GAMES
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m
G = module('gun_gather', R + '/port/gun_sf/gather.py'); G.RATES = (PER * FPS,); G.cut_blank = lambda x, loop: (x, loop, False)               # these ROMs are whole: silence is silence


def runs(r, n=6):
    C = collections.defaultdict(list); o = collections.Counter()
    for z in r['notes']: C[z[0]].append((z[1], z[11]))
    for v in C.values():
        q = [(x[1], round((y[0] - x[0]) / 3)) for x, y in zip(v, v[1:])]
        for a in range(len(q) - n + 1): o[tuple(q[a:a + n])] += 1
    return o


def main(out, img, raw):
    keep = []; seen = collections.defaultdict(set); heard = collections.defaultdict(set)
    for g, f, r in pickle.load(open(raw, 'rb')):
        q = runs(r); inn = sum(v for x, v in q.items() if x in seen[g]) / max(1, sum(q.values())); heard[g] |= set(r['rec'])
        if inn > .8: print('again', g, f, round(inn, 2)); continue
        seen[g] |= set(q); keep.append((g, f, r))
    for g, c in zip(GAMES, ('BTNE', 'ABUE', 'BUCE')):
        b = open('%s/%s.bin' % (img, c), 'rb').read(); N = []; tr = []; rec = {}; t = 0
        for s in K.samples(b, K.find(b)):
            k = '%d' % s['i']
            if k in heard[g] or s['n'] < 200: continue
            n = max(2, int(np.ceil(s['n'] / s['hz'] * FPS))); n = max(60, n) if s['ll'] else n; rec[k] = (s['hz'] / (PER * FPS), s['n'] - s['ll'] if s['ll'] else None, s['n'], K.pcm(b, s).tobytes()); tr += [np.full(n, 255, np.uint8), np.zeros(n, np.int16)]; N.append([4, t, n, 0., 'rec ' + k, 1., len(tr) - 2, len(tr) - 1, 0, 0, None, 60, None, False, 1000 + s['i']]); t += n + 60
        if N: keep.append((g, 'not played in a song', dict(notes=N, traces=tr, rec=rec, waves={}, end=t, sec=t / FPS, K=PER))); print(g, 'not played', len(N))
    t = out + '.raw'; pickle.dump(keep, open(t, 'wb'))
    try: G.main(out, [t])
    finally: os.remove(t)


if __name__ == '__main__': main(*sys.argv[1:])

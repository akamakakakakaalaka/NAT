"""What the ten SNES games do, pooled: every bar of drums, bass and backing on a step grid; levels, places, echo, vibrato, note lengths -> ten/lib.pkl
usage: lib.py <work dir>"""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, pickle, types, collections, math, json, numpy as np
from multiprocessing import Pool
H0 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(H0), H0]
TEN = [1503, 309, 735, 1505, 365, 1085, 1798, 1641, 367, 1724]
NAME = {1503: 'Super Mario RPG', 309: 'Donkey Kong Country 2', 735: 'Kirby Super Star', 1505: "Super Mario World 2: Yoshi's Island", 365: 'EarthBound', 1085: 'Plok', 1798: 'X-Men: Mutant Apocalypse', 1641: 'Terranigma', 367: 'Earthworm Jim 2', 1724: 'Uniracers'}
import arr as A, pat as PA, use as US


class Bank:
    """the sample pool in the shape the older readers expect"""
    def __init__(s, W):
        s.S = pickle.load(open(W + '/ten/snd2.pkl', 'rb')); s.P = {}; s.my = {}
        for h, v in s.S.items():
            v['aff'] = v['P']; v['x'] = h; s.P[h] = v['P']; d = float(v['P'][128:].sum()); v['_d'] = ((d > .5 and not (v['pitched'] and v['lv'][4] > -6)) or not v['pitched'], int(v['P'][128:].argmax()), int(v['P'][:128].argmax()))
    def energy(s, h, m, env=None): return max(1e-6, s.S[h]['rms'] / 32768)


def job(i):
    W = os.environ['WORK']; A.BK = Bank(W); os.chdir(W + '/snes')
    return i, PA.one(i)[1], US.one('sets/%d.pkl' % i)[1]


def main(W):
    os.environ['WORK'] = W
    with Pool(4) as p: R = p.map(job, TEN, chunksize=1)
    L = dict(pat={i: a for i, a, _ in R}, use={i: b for i, _, b in R}); pickle.dump(L, open(W + '/ten/lib.pkl', 'wb'), 4)
    for i, a, b in R:
        print(NAME[i], len(a), 'songs on a grid', collections.Counter(g['S'] for g in a), 'with drums', sum(len(g['drums']) > 3 for g in a), 'bass', sum(len(g['bass']) > 3 for g in a), '| echo unit', collections.Counter(g['echo'].get('edl', 0) for g in b.values()).most_common(2), 'voices %.1f' % np.median([g['poly'] for g in b.values()]))


if __name__ == '__main__': main(os.path.abspath(sys.argv[1]))

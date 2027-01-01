#!/usr/bin/env python3
"""The reference songs, read once: python3 world.py [set ...] writes $KON/models/<set>.pkl = (Game, [Model], {(swing, beats): [RBlock]}). load() brings them all back.
An RBlock is a passage of four bars as numbers, for plan.py."""
import collections, os, pickle, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]
import kon, arrange as arr, music as M
MAIN = (656, 655, 620, 619, 214, 1320)                                      # the same code as the driver that plays the arrangements, for every command
OTHER = (940, 652, 1359, 653, 135, 1338, 1664, 22, 501, 1694, 466, 204, 467, 1665)
SHORT = {656: 'P3', 655: 'P2', 620: 'IS', 619: 'ID', 214: 'CM', 1320: 'EB', 940: 'NB', 652: 'OP', 1359: 'SS', 653: 'MV', 135: 'BM', 1338: 'SP', 1664: 'TT', 22: 'BA', 501: 'GP', 1694: 'PD', 466: 'G3', 204: 'DX', 467: 'G4', 1665: 'TM'}
TITLE = {656: 'Jikkyou Powerful Pro Yakyuu 3', 655: 'Jikkyou Powerful Pro Yakyuu 2', 620: 'International Superstar Soccer', 619: 'International Superstar Soccer Deluxe', 214: 'Chibi Maruko-chan: Mezase! Minami no Island!!', 1320: 'Soreyuke Ebisumaru: Karakuri Meiro', 940: "NBA Give 'n Go", 652: 'Jikkyou Oshaberi Parodius', 1359: 'Stable Star', 653: "Jikkyou Power Pro Wrestling '96 - Max Voltage", 135: 'Biker Mice from Mars', 1338: 'Sparkster', 1664: 'Tiny Toon Adventures: Wacky Sports Challenge', 22: 'The Adventures of Batman & Robin', 501: 'Gokujou Parodius', 1694: 'Tokimeki Memorial Taisen Puzzle-dama', 466: 'Ganbare Goemon 3', 204: 'Castlevania: Dracula X', 467: 'Ganbare Goemon: Kirakira Douchuu', 1665: 'Tokimeki Memorial'}


def tpl(c): v = np.zeros(12); iv = M.KINDS[c[1]]; v[[(c[0] + i) % 12 for i in iv]] = (1., .8, .7, .6)[:len(iv)]; v[c[2] if c[2] is not None else c[0]] += .35; return v / np.linalg.norm(v)
def grid(ev, n):
    """[(tick, weight)] -> n sixteenths"""
    g = np.zeros(n)
    for t, w in ev:
        i = int(round(t / 12))
        if 0 <= i < n: g[i] = max(g[i], w)
    return g
def hits(ev, n):
    """[(tick, kind, weight)] -> n sixteenths x (low, snare, high, cymbal)"""
    G = np.zeros((n, 4))
    for t, k, w in ev:
        i = int(round(t / 12))
        if not 0 <= i < n: continue
        c, f = {'K': (0, 1.), 'T': (0, .7), 'S': (1, 1.), 'P': (1, .5), 'H': (2, .55), 'C': (3, .7)}[k]; G[i, c] = max(G[i, c], f * w)
    return G


def tone(G, v):
    """the sound of a voice: its most used instrument at a middle pitch"""
    if not v: return None
    c = collections.Counter(); ad = lambda x: tuple(b if a is None else a for a, b in zip(x['n']['env'] or (None, None), x['snd']['rec'][3:5])); [c.update({(x['h'], ad(x)): x['e'] - x['t']}) for x in v]; w = c.most_common(1)[0][0]; v = sorted((x for x in v if (x['h'], ad(x)) == w), key=lambda x: x['key']); k = v[len(v) // 2]['key']
    return G.V.tone(w[0], G.info(w[0])['root'], k, w[1])


class RBlock:
    def __init__(self, G, m, b, to):
        B = arr.Block(m, b, 4, None, to); self.b = b; self.id = (m.game, m.n); bt = m.bt; be = m.beats; S = 16 * be; D = [(x['t'], x['drum'], min(1, .25 + .75 * x['lev']), x['hit']) for v in B.dr.values() for x in v]; self.dr = hits([d[:3] for d in D], S); self.kit = {q: max((d for _, k2, _, d in D if k2 == q and d), key=lambda d: d['ln'], default=None) for q in 'KSHC'}; lead = B.lead; jobs = B.job; ev = lambda s: [(x['t'], x) for x in B.v[s]]
        self.bass = grid([(t, 1.) for s, j in jobs.items() if j[0] == 'bass' for t, _ in ev(s)], S); own = [s for s, j in jobs.items() if j[0] in ('own', 'arp', 'stab', 'pad', 'par')]; self.comp = grid([(t, 1.) for s in own for t, _ in ev(s)], S); self.ch = np.array([tpl(m.chord(min(len(m.ch) * 48 - 1, b * bt + (i + .01) * 48))) for i in range(4 * be)]); bar = lambda v: np.bincount(np.clip([int((x['t'] + 3) // bt) for x in v], 0, 3), minlength=4).astype(float) if v else np.zeros(4)
        self.n = bar([x for s in B.v if s != lead for x in B.v[s]]); self.nd = bar([dict(t=d[0]) for d in D]); self.vo = np.array([sum(max(0, min(x['e'], (q + 1) * bt) - max(x['t'], q * bt)) for s in B.v for x in B.v[s] if x['t'] < (q + 1) * bt and x['e'] > q * bt) / bt for q in range(4)]); L = [x for x in B.v.get(lead, []) if not B.soft(lead, x)] if lead is not None else []
        self.ln = bar(L); self.tone = tone(G, L); self.btone = next((tone(G, B.v[s]) for s, j in jobs.items() if j[0] == 'bass'), None); self.ctone = next((tone(G, B.v[s]) for s in own), None); self.nv = len(B.v); self.rich = min(1., (len(B.v) + len(B.dr)) / 6); self.fq = m.fq; self.feel = m.feel


def make(i):
    G = kon.Game(i); O = []; R = collections.defaultdict(list)
    for j, s in enumerate(G.songs):
        if 'V' not in s: continue
        m = kon.Model(G, j)
        if not m.ok or m.nb < 2: continue
        pit = [x for v in m.v.values() for x in v if not x['drum'] and x['h'][:6] not in arr.FX]
        if len(pit) < 12 or len({x['key'] % 12 for x in pit}) < 3: continue                      # noises, not music
        m.feel = arr.feel([x['t'] for v in m.v.values() for x in v]); O.append(m); lp = m.loop or 0; st = sorted({b for b in range(lp % 4, m.nb - 3, 4)} | {b for b in range(lp, m.nb - 3, 4)}) or [0]
        for to in ('st', 's8', 's16'):
            for b in st:
                x = RBlock(G, m, b, to); x.intro = bool(m.loop) and b < lp; x.edge = bool(m.loop) and b + 4 == lp; x.short = m.nb < 4
                if sum(x.n) + sum(x.nd) + sum(x.ln) >= 6 and x.nv >= 2: R[(to, m.beats)].append(x)
    for s in G.songs: s.pop('V', None)
    for m in O: m.c = None; m.s = None
    os.makedirs(kon.W + '/models', exist_ok=True); pickle.dump((G, O, dict(R)), open('%s/models/%d.pkl' % (kon.W, i), 'wb')); return i, len(O), {k: len(v) for k, v in R.items()}


class World:
    def __init__(self, sets=MAIN + OTHER):
        self.G = {}; self.M = {}; self.R = collections.defaultdict(list)
        for i in sets:
            G, O, R = pickle.load(open('%s/models/%d.pkl' % (kon.W, i), 'rb')); self.G[i] = G
            for m in O: self.M[(i, m.n)] = m
            for k, v in R.items(): self.R[k] += v


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import world                                                            # so that the files name the classes of this module, not of __main__
    S = [int(x) for x in sys.argv[1:]] or sorted(MAIN + OTHER, key=lambda i: -os.path.getsize('%s/songs/%d.pkl' % (kon.W, i)))
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(world.make, S): print(*r, flush=True)

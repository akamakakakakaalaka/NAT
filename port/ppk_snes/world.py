#!/usr/bin/env python3
"""The reference songs, read once: python3 world.py [set ...] writes $KON/models/<set>.pkl = (Game, [Model]); World() brings them back."""
import os, pickle, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]
import kon, block
MAIN = (656, 655, 620, 619, 214, 1320)                                      # the same code as the driver that plays the arrangements, for every command
OTHER = (940, 652, 1359, 653, 135, 1338, 1664, 22, 501, 1694, 466, 204, 467, 1665)
SHORT = {656: 'P3', 655: 'P2', 620: 'IS', 619: 'ID', 214: 'CM', 1320: 'EB', 940: 'NB', 652: 'OP', 1359: 'SS', 653: 'MV', 135: 'BM', 1338: 'SP', 1664: 'TT', 22: 'BA', 501: 'GP', 1694: 'PD', 466: 'G3', 204: 'DX', 467: 'G4', 1665: 'TM'}
TITLE = {656: 'Jikkyou Powerful Pro Yakyuu 3', 655: 'Jikkyou Powerful Pro Yakyuu 2', 620: 'International Superstar Soccer', 619: 'International Superstar Soccer Deluxe', 214: 'Chibi Maruko-chan: Mezase! Minami no Island!!', 1320: 'Soreyuke Ebisumaru: Karakuri Meiro', 940: "NBA Give 'n Go", 652: 'Jikkyou Oshaberi Parodius', 1359: 'Stable Star', 653: "Jikkyou Power Pro Wrestling '96 - Max Voltage", 135: 'Biker Mice from Mars', 1338: 'Sparkster', 1664: 'Tiny Toon Adventures: Wacky Sports Challenge', 22: 'The Adventures of Batman & Robin', 501: 'Gokujou Parodius', 1694: 'Tokimeki Memorial Taisen Puzzle-dama', 466: 'Ganbare Goemon 3', 204: 'Castlevania: Dracula X', 467: 'Ganbare Goemon: Kirakira Douchuu', 1665: 'Tokimeki Memorial'}


def make(i):
    G = kon.Game(i); O = []
    for j, s in enumerate(G.songs):
        if 'V' not in s: continue
        m = kon.Model(G, j)
        if not m.ok or m.nb < 2: continue
        pit = [x for v in m.v.values() for x in v if not x['drum'] and x['h'][:6] not in block.FX]
        if len(pit) < 12 or len({x['key'] % 12 for x in pit}) < 3: continue                      # noises, not music
        m.feel = block.feel([x['t'] for v in m.v.values() for x in v]); O.append(m)
    for s in G.songs: s.pop('V', None)
    for m in O: m.c = None; m.s = None
    os.makedirs(kon.W + '/models', exist_ok=True); pickle.dump((G, O), open('%s/models/%d.pkl' % (kon.W, i), 'wb')); return i, len(O)


class World:
    def __init__(self, sets=MAIN + OTHER):
        self.G = {}; self.M = {}
        for i in sets:
            G, O = pickle.load(open('%s/models/%d.pkl' % (kon.W, i), 'rb')); self.G[i] = G
            for m in O: self.M[(i, m.n)] = m


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    import world                                                            # so that the files name the classes of this module, not of __main__
    S = [int(x) for x in sys.argv[1:]] or sorted(MAIN + OTHER, key=lambda i: -os.path.getsize('%s/songs/%d.pkl' % (kon.W, i)))
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(world.make, S): print(*r, flush=True)

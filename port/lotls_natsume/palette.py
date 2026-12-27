#!/usr/bin/env python3
"""Instruments of one Natsume game, as Medarot 5 driver settings.

Everything here is made from measurements of the games' own rips (palsum.pkl, written by the scratch
tools from the output of chipstate); no game data is stored in this file, only which measured hit plays which part.
"""
import pickle, struct

NESP = [4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068]


def nes_to_nr43(b):
    """NES noise period + mode -> the Game Boy noise setting with the nearest clock"""
    import math
    f = 1789773 / NESP[b & 15]
    best = min((abs(math.log2(524288 / (r or .5) / 2 ** (s + 1) / f)), s << 4 | r) for s in range(14) for r in range(8))
    return best[1] | (8 if b & 0x80 else 0)


# which measured hit is the kick, snare, soft / hard / open hat, tom: (first noise setting, first volume or None, least length in frames)
GB = dict(K=(0x36, None, 4), S=(0x15, None, 10), h=(1, 9, 2), H=(1, 12, 2), O=(1, 14, 10), T=(0x36, None, 4))
NES = dict(K=(0x0E, None, 4), S=(8, None, 12), h=(2, 10, 3), H=(2, 13, 3), O=(2, 11, 12), T=(0x0E, None, 4))
RACE = dict(K=(0x7B, None, 3), S=(0x60, None, 6), h=(0, None, 2), H=(0, None, 2), T=(0x7B, None, 2))
KITS = {
    ('gbs', 'Medarot 2 '): dict(GB, S=(0x16, None, 10)), ('gbs', 'Tokoro'): dict(GB, S=(0x16, None, 10)), ('gbs', 'Sylvanian'): dict(GB, S=(0x16, None, 10)),
    ('gbs', 'Medarot 4'): dict(GB, S=(0x4F, None, 10), h=(0x10, None, 3), H=(0x11, None, 3), T=(0x4E, None, 8)),
    ('gbs', 'Medarot 5'): dict(GB, S=(0x4D, None, 10), h=(0x10, None, 3), H=(0x11, None, 3), T=(0x3D, None, 6), O=(0x4E, None, 8)),
    ('gbs', 'Action Man'): dict(GB, K=(0x4E, 11, 6), S=(0x4F, None, 10), h=(0x11, None, 3), H=(0x13, None, 3), T=(0x4E, 11, 6)),
    ('gbs', 'Power Rangers - Light'): dict(GB, K=(0x3C, None, 8), S=(0x4F, None, 10), T=(0x3C, None, 6)),
    ('gbs', 'Power Rangers - Time'): dict(GB, S=(0x4F, None, 9), h=(0x11, None, 3), H=(0x10, None, 3)),
    ('gbs', 'WWF'): dict(GB, S=(0x4F, None, 10)), ('gbs', 'Real Pro'): dict(GB, T=(0x43, None, 10)),
    ('gbs', 'Tony'): RACE, ('gbs', 'Trick'): RACE, ('gbs', 'Ultimate'): RACE, ('gbs', 'Jeff'): RACE,
    ('gbs', 'Medarot Card'): dict(K=(0x32, None, 5), S=(0x11, 10, 4), h=(0x11, 8, 3), H=(0x11, 10, 3), T=(0x32, None, 5)),
    ('gbs', 'Casper'): dict(GB, h=(0, None, 6), H=(0, None, 10), K=(0, None, 5), S=(0, None, 12)), ('gbs', 'Jaguar'): dict(GB, h=(0x58, None, 1), K=(0x5B, None, 1), S=(0x24, None, 3)),
    ('nsf', 'Mitsume'): dict(NES, S=(0x0A, 11, 7)), ('nsf', 'Dragon F'): dict(NES, S=(7, None, 10), T=(8, None, 6)),
    ('nsf', 'Dungeon'): dict(NES, h=(1, 8, 1), H=(1, 10, 1), S=(9, None, 10)), ('nsf', 'Koufuku'): dict(NES, S=(9, None, 5), h=(9, None, 3)),
    ('nsf', 'Touhou'): dict(NES, h=(0, 15, 2), H=(0, 15, 2), S=(5, 12, 10), T=(5, 12, 6)),
    ('nsf', 'Palamedes'): dict(NES, h=(5, None, 3), H=(5, None, 3), S=(7, 7, 10)), ('nsf', 'SCAT'): dict(NES, h=(5, 4, 3), H=(5, 4, 3), S=(0x0A, None, 10)),
    ('nsf', 'Quarter'): dict(NES, h=(3, 8, 3), H=(2, None, 3), S=(5, None, 14), T=(8, 8, 3)), ('nsf', 'Abadox'): dict(NES, h=(7, 4, 2), H=(7, 4, 2)), ('nsf', 'Idol'): dict(NES, h=(7, 4, 2), H=(7, 4, 2)),
    ('nsf', 'Power Blade'): dict(NES, h=(4, 4, 2), H=(5, 8, 2), S=(4, 9, 12), T=(9, None, 1)), ('nsf', 'Power Blade 2'): dict(NES, h=(2, 7, 5), H=(2, 7, 5), S=(5, 4, 12), T=(3, None, 3)),
    ('nsf', 'Power Blade JP'): dict(NES, h=(4, 4, 2), H=(5, 8, 2), S=(4, 9, 12), T=(9, None, 1)),
}
FALL = {'gbs': 'Medarot 3 Kabuto Version', 'nsf': 'Shatterhand'}


def env_curve(level, a, d, c, r, n=20):
    """what the driver's envelope does over the first n frames of a long note"""
    v = level; o = [v]
    for _ in range(a >> 4): v += a & 15; o.append(v)
    for _ in range(d >> 4): v -= d & 15; o.append(v)
    while len(o) < n: o.append(v)
    if c == 0xFF: o = [max(0, x - i // (r >> 4)) for i, x in enumerate(o)]
    return [min(15, max(0, x)) for x in o[:n]]


def fit_env(E, target):
    """the envelope command nearest to a measured volume curve, scaled so that its first eight frames average `target`"""
    k = target / (sum(E[:8]) / 8); E = [min(15, e * k) for e in E]; best = None
    falls = E[18] < E[4] - 1.2
    for lv in range(max(3, round(E[0]) - 1), min(15, round(E[0]) + 1) + 1):
        for a in (0, 0x11, 0x12):
            for d in [0] + [i << 4 | j for i in range(1, 5) for j in range(1, 7)]:
                for c, r in ([(0xFF, f << 4 | 15) for f in (2, 3, 4, 5, 6, 8)] if falls else [(3, 0x12)]):
                    q = env_curve(lv, a, d, c, r); e = sum((x - y) ** 2 * (3 if i < 6 else 1) for i, (x, y) in enumerate(zip(q, E)))
                    if min(q[:10]) < 1: e += 50
                    if best is None or e < best[0]: best = (e, lv, (a, d, c, r))
    return best[1], best[2]


class Palettes:
    def __init__(self, path):
        self.S = pickle.load(open(path, 'rb')); self.cache = {}
    def find(self, name):
        n, _, kind = name.partition('/'); m = [k for k in self.S if k[1].startswith(n) and (not kind or k[0] == kind)]
        m.sort(key=lambda k: (k[1] != n, len(k[1]))); assert m, name
        return m[0]
    def hit(self, key, sel):
        for k in (key, next(q for q in self.S if q[0] == key[0] and q[1] == FALL[key[0]])):
            c = [(n, h) for h, n in self.S[k]['H'] if h[0][0] == sel[0] and (sel[1] is None or h[1][0] == sel[1]) and len(h[0]) >= sel[2]]
            if c: return k[0], max(c, key=lambda x: x[0])[1]
        return None
    def __call__(self, name):
        if name in self.cache: return self.cache[name]
        key = self.find(name); o = self.S[key]; kind = key[0]; p = dict(name=name, key=key)
        for c, target in (('S1', 6.7), ('S2', 7.7)):
            q = o[c]; lv, env = fit_env(q['env'], target)
            if q['fall'] > .1 and env[2] != 0xFF: env = (env[0], env[1], 20, 0x43)
            v = q['vib']
            vib = (min(30, v[0]), max(3, min(6, round(v[2]) or 5)) << 4 | max(1, min(4, round(v[1] / 7)))) if v else (0, 0)
            p[c] = dict(level=lv, env=env, duty=[d for d, w in q['duty'] if w > .12], vib=vib)
        ec = o['S1']['echo'] or o['S2']['echo']
        p['echo'] = max(1, min(4, round(ec[1]))) if ec and ec[0] >= 6 else 0            # in steps
        w = o['wave']
        p['wave'] = bytes.fromhex(w) if w and len(set(w)) > 2 else (bytes.fromhex('fedcba98765432100123456789abcdef') if kind == 'nsf' else None)
        p['bg'] = o['bass_gate']; rg = o.get('reg') or [None] * 3
        p['lead'] = max(66, min(77, rg[1])) if rg[1] else 72                                 # usual height of the lead, and the lowest bass root
        p['blo'] = max(30, min(39, round(rg[2]) - 6)) if rg[2] and rg[2] < 60 else 36
        ks = next((KITS[k] for k in sorted(KITS, key=lambda k: -len(k[1])) if k[0] == kind and key[1].startswith(k[1])), GB if kind == 'gbs' else NES)
        kit = {}
        for a, sel in ks.items():
            h = self.hit(key, sel)
            if not h: continue
            src, (regs, vols) = h; regs, vols = list(regs), list(vols); n = min(len(regs), len(vols), 16 if a in 'OS' else 10); regs, vols = regs[:n], vols[:n]
            if src == 'nsf': regs = [nes_to_nr43(x) for x in regs]; vols = [max(1, round(v * .82)) for v in vols]
            st = []
            for r, v in zip(regs, vols):
                if st and st[-1][0] == r and st[-1][1] == v: st[-1][2] += 1
                else: st.append([r, v, 1])
            kit[a] = tuple(map(tuple, st))
        p['kit'] = kit; self.cache[name] = p
        return p


def kit_script(steps):
    """[(nr43, level, frames)] -> kit script: E0 step length, E1 noise setting, Dx level (one step), FF end"""
    b = bytearray(); ln = nr = None
    for r, v, n in steps:
        if n != ln: b += bytes([0xE0, n]); ln = n
        if r != nr: b += bytes([0xE1, r]); nr = r
        b.append(0xD0 | v)
    return bytes(b) + b'\xFF'


if __name__ == '__main__':
    import sys
    P = Palettes(sys.argv[1])
    for k in P.S:
        p = P(k[1] + '/' + k[0]); print(k[0][0], k[1][:24], {c: (p[c]['level'], bytes(p[c]['env']).hex(' '), p[c]['duty'], '%d,%02x' % p[c]['vib']) for c in ('S1', 'S2')}, 'echo', p['echo'], 'kit', ' '.join(p['kit']))

#!/usr/bin/env python3
"""Nintendo DS sound data (SDAT) from a 2SF library or ROM: sequences as notes, banks, samples, streams.

  load(path)                 -> Sdat (first SDAT in the image)
  Sdat.seq(name or number)   -> dict(tracks=[Note, ...], loop, end, tempo, bank, vol)
A note: dict(t, len: ticks (48 a beat), key, vel, trk, prog, vol, exp, pan, bend (semitones), tr (transpose), tie, port, mod, at (seconds), sec (seconds))
Nothing from any game is stored in this file."""
import struct, zlib, sys, glob, os
import numpy as np

u16 = lambda b, a: struct.unpack_from('<H', b, a)[0]; u32 = lambda b, a: struct.unpack_from('<I', b, a)[0]; s16 = lambda b, a: struct.unpack_from('<h', b, a)[0]


def image(path):
    b = open(path, 'rb').read()
    if b[:3] != b'PSF': return b
    rs, n = u32(b, 4), u32(b, 8); d = zlib.decompress(b[16 + rs:16 + rs + n]); off, size = u32(d, 0), u32(d, 4); return bytes(off) + d[8:8 + size]


class Sdat:
    def __init__(self, b, at):
        self.b = b = b[at:at + u32(b, at + 8)]; so, _, io, _, fo, _, _, _ = struct.unpack_from('<8I', b, 16)
        fat = [(u32(b, fo + 12 + 16 * i), u32(b, fo + 16 + 16 * i)) for i in range(u32(b, fo + 8))]; self.file = lambda i: b[fat[i][0]:fat[i][0] + fat[i][1]]
        def table(base, k):
            o = u32(b, base + 8 + 4 * k)
            return [u32(b, base + o + 4 + 4 * i) for i in range(u32(b, base + o))] if o else []
        s = lambda a: b[a:b.index(b'\0', a)].decode('latin1'); self.names = {}; self.info = {}
        for k, n in enumerate(('seq', 'seqarc', 'bank', 'war', 'player', 'group', 'player2', 'strm')):
            self.info[n] = [io + x if x else None for x in table(io, k)]
            self.names[n] = [(s(so + x) if x else '') for x in table(so, k)] if so and n != 'seqarc' else [''] * len(self.info[n])

    def index(self, kind, n): return n if isinstance(n, int) else self.names[kind].index(n)

    def seq(self, n, passes=1, **k):
        i = self.index('seq', n); a = self.info['seq'][i]; f, _, bank, vol = struct.unpack_from('<HHHB', self.b, a); d = self.file(f); assert d[:4] == b'SSEQ', d[:4]
        r = play(d, u32(d, 24), passes=passes, **k); r.update(bank=bank, vol=vol, name=self.names['seq'][i], n=i); return r

    def bank(self, n):
        """{program: [(low key, high key, wave archive slot, wave, root, attack, decay, sustain, release, pan, kind)]}; kind 1 sample, 2 pulse, 3 noise"""
        i = self.index('bank', n); a = self.info['bank'][i]; f, _, *w = struct.unpack_from('<HH4H', self.b, a); d = self.file(f); P = {}
        rec = lambda o, lo, hi, t: (lo, hi, u16(d, o + 2), u16(d, o), *d[o + 4:o + 10], t)
        for p in range(u32(d, 0x38)):
            v = u32(d, 0x3c + 4 * p); t, o = v & 255, v >> 8
            if not t: continue
            if t < 16: P[p] = [rec(o, 0, 127, t)]
            elif t == 16: P[p] = [rec(o + 4 + 12 * (k - d[o]), k, k, u16(d, o + 2 + 12 * (k - d[o]))) for k in range(d[o], d[o + 1] + 1)]
            elif t == 17:
                e = [x for x in d[o:o + 8] if x]; lo = 0
                for j, h in enumerate(e): P[p].append(rec(o + 10 + 12 * j, lo, h, u16(d, o + 8 + 12 * j))) if p in P else P.setdefault(p, [rec(o + 10 + 12 * j, lo, h, u16(d, o + 8 + 12 * j))]); lo = h + 1
        return dict(prog=P, war=w, name=self.names['bank'][i])

    def wave(self, war, k):
        """(samples as float -1..1, rate, loop start or None)"""
        d = self.file(u16(self.b, self.info['war'][war])); o = u32(d, 0x3c + 4 * k); t, lp, rate, _, ls, n = d[o], d[o + 1], u16(d, o + 2), u16(d, o + 4), u16(d, o + 6), u32(d, o + 8); p = d[o + 12:o + 12 + 4 * (ls + n)]
        if t == 0: return np.frombuffer(p, 'i1') / 128., rate, ls * 4 if lp else None
        if t == 1: return np.frombuffer(p, '<i2') / 32768., rate, ls * 2 if lp else None
        return adpcm(p) / 32768., rate, max(0, ls * 8 - 8) if lp else None


STEP = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166,
        1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]


def adpcm(p):
    v, i = s16(p, 0), min(88, p[2] & 127); o = np.empty(2 * (len(p) - 4), np.int32); j = 0
    for x in p[4:]:
        for q in (x & 15, x >> 4):
            s = STEP[i]; d = (s >> 3) + (s >> 2 if q & 1 else 0) + (s >> 1 if q & 2 else 0) + (s if q & 4 else 0); v = max(-32767, v - d) if q & 8 else min(32767, v + d); i = max(0, min(88, i + (-1 if q & 7 < 4 else 2 * (q & 7) - 6))); o[j] = v; j += 1
    return o


def play(d, base, passes=1, most=48 * 4 * 600):
    """runs the 16 tracks tick by tick. Ends after `passes` returns to the loop start, or when all tracks are done."""
    def var(a):
        v = 0
        while True:
            c = d[a]; a += 1; v = v << 7 | c & 127
            if c < 128: return v, a
    u24 = lambda a: d[a] | d[a + 1] << 8 | d[a + 2] << 16
    new = lambda a, n: dict(pc=base + a, wait=0, n=n, stack=[], loops=[], prog=0, bank=0, vol=127, exp=127, pan=64, bend=0, br=2, tr=0, tie=0, port=None, mod=0, mspd=16, mtype=0, mrange=1, mdel=0, mono=1, on=True, cond=True, seen={}, last=None, jump=None, env=[None] * 4)
    T = {0: new(0, 0)}; O = []; tempo = 120; TM = [(0, 120)]; t = 0; V = {}; loop = {}; rng = np.random.default_rng(1)
    if d[base] == 0xfe: T[0]['pc'] += 3
    LEN = {0x93: 4, 0x94: 3, 0x95: 3, 0xa0: 0, 0xa1: 0, 0xa2: 0}
    while t < most and any(x['on'] for x in T.values()):
        for n in sorted(T):
            x = T[n]
            while x['on'] and x['wait'] <= 0:
                a = x['pc']; x.setdefault('mark', {}).setdefault(a, t); c = d[a]; a += 1; forced = None; run = True
                if c == 0xa2: run = x['cond']; c = d[a]; a += 1
                if c == 0xa0: c = d[a]; a += 1; forced = 'r'
                elif c == 0xa1: c = d[a]; a += 1; forced = 'v'
                if c < 0x80:
                    v = d[a]; a += 1
                    if forced: ln = s16(d, a); a += 4 if forced == 'r' else 0
                    else: ln, a = var(a)
                    if run:
                        k = max(0, min(127, c + x['tr'])); tie = x['tie'] and O and x['last'] is not None and O[x['last']]['t'] + O[x['last']]['len'] >= t
                        O.append(dict(t=t, len=ln, key=k, vel=v, trk=n, prog=x['prog'], vol=x['vol'], exp=x['exp'], pan=x['pan'], bend=x['bend'] / 127 * x['br'], tr=x['tr'], tie=bool(tie), port=x['port'], mod=(x['mod'], x['mspd'], x['mtype'], x['mrange'], x['mdel']), env=list(x['env']))); x['last'] = len(O) - 1
                        if x['mono']: x['wait'] = ln if ln else 0
                elif c == 0x80 or c == 0x81:
                    if forced == 'r': lo, hi = s16(d, a), s16(d, a + 2); v = (lo + hi) // 2; a += 4
                    elif forced: v = V.get(d[a], 0); a += 1
                    else: v, a = var(a)
                    if run:
                        if c == 0x80: x['wait'] = v
                        else: x['prog'] = v & 127; x['bank'] = v >> 7
                elif c == 0x93:
                    if run: T.setdefault(d[a], new(u24(a + 1), d[a])) if d[a] not in T else None
                    a += 4
                elif c == 0x94:
                    g = u24(a); a += 3
                    if run:
                        if base + g < a:
                            x['jump'] = (t, base + g); x['seen'][g] = x['seen'].get(g, 0) + 1; loop.setdefault(n, (x.get('mark', {}).get(base + g), t))
                            if x['seen'][g] >= passes + 0: x['on'] = False
                        a = base + g
                elif c == 0x95:
                    g = u24(a); a += 3
                    if run: x['stack'].append(a); a = base + g
                elif c == 0xfd:
                    if run and x['stack']: a = x['stack'].pop()
                elif c == 0xd4: 
                    if run: x['loops'].append([a + 1, d[a]])
                    a += 1
                elif c == 0xfc:
                    if run and x['loops']:
                        l = x['loops'][-1]
                        if l[1] == 0:
                            x['on'] = False; loop.setdefault(n, (x.get('mark', {}).get(l[0]), t))
                        else:
                            l[1] -= 1
                            if l[1]: a = l[0]
                            else: x['loops'].pop()
                elif c == 0xff: x['on'] = False
                elif c == 0xfe: a += 2
                elif 0xb0 <= c <= 0xbd: a += 3
                elif c in (0xe0, 0xe1, 0xe3):
                    v = s16(d, a); a += 2
                    if run:
                        if c == 0xe1: tempo = v; TM.append((t, v))
                        elif c == 0xe0: x['mdel'] = v
                elif 0xc0 <= c <= 0xdf:
                    if forced == 'r': v = (s16(d, a) + s16(d, a + 2)) // 2; a += 4
                    else: v = d[a]; a += 1
                    s = v - 256 if v > 127 else v
                    if run:
                        if c == 0xc0: x['pan'] = v
                        elif c == 0xc1: x['vol'] = v
                        elif c == 0xc3: x['tr'] = s
                        elif c == 0xc4: x['bend'] = s; O and x['last'] is not None and O[x['last']].setdefault('bends', []).append((t, s / 127 * x['br']))
                        elif c == 0xc5: x['br'] = v
                        elif c == 0xc7: x['mono'] = v
                        elif c == 0xc8: x['tie'] = v
                        elif c == 0xc9: x['port'] = v
                        elif c == 0xca: x['mod'] = v
                        elif c == 0xcb: x['mspd'] = v
                        elif c == 0xcc: x['mtype'] = v
                        elif c == 0xcd: x['mrange'] = v
                        elif c == 0xce: x['port'] = x['port'] if v else None
                        elif 0xd0 <= c <= 0xd3: x['env'][c - 0xd0] = v
                        elif c == 0xd5: x['exp'] = v; O and x['last'] is not None and O[x['last']].setdefault('exps', []).append((t, v))
                else: raise ValueError('command %02x at %x' % (c, a - 1 - base))
                x['pc'] = a
        w = [x['wait'] for x in T.values() if x['on']]
        if not w: break
        s = max(1, min(w)); t += s
        for x in T.values(): x['wait'] -= s
    # ticks -> seconds
    tm = [(a, b) for i, (a, b) in enumerate(TM) if i == len(TM) - 1 or TM[i + 1][0] != a]; ta = np.array([a for a, _ in tm]); sp = 60 / 48 / np.array([b for _, b in tm], float); base_s = np.concatenate([[0], np.cumsum(np.diff(ta) * sp[:-1])])
    def sec(k): i = np.searchsorted(ta, k, 'right') - 1; return float(base_s[i] + (k - ta[i]) * sp[i])
    for o in O: o['at'] = sec(o['t']); o['sec'] = sec(o['t'] + o['len']) - o['at']
    lp = [v for v in loop.values() if v[0] is not None]; end = max([v[1] for v in lp]) if lp else max([o['t'] + o['len'] for o in O] or [0]); start = min([v[0] for v in lp]) if lp else None
    return dict(notes=O, tempo=tm, loop=start, loops=loop, end=end, sec=sec(end), loopsec=sec(start) if start is not None else None, tracks=sorted(T))


def load(path):
    b = image(path); a = b.find(b'SDAT\xff\xfe'); assert a >= 0, path; return Sdat(b, a)


if __name__ == '__main__':
    s = load(sys.argv[1]); print({k: len(v) for k, v in s.info.items()}); print([(i, n) for i, n in enumerate(s.names['seq'])])
    for i, a in enumerate(s.info['seq']):
        if not a: continue
        try: r = s.seq(i)
        except Exception as e: print(i, s.names['seq'][i], 'ERR', repr(e)); continue
        print('%3d %-16s bank %-3d %6.1fs loop %s end %5d ticks, tempo %s, tracks %d, notes %d, progs %s' % (i, r['name'], r['bank'], r['sec'], r['loop'], r['end'], [x[1] for x in r['tempo']][:5], len(r['tracks']), len(r['notes']), sorted({o['prog'] for o in r['notes']})))

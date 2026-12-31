#!/usr/bin/env python3
"""The sound tables of any Natsume GBA driver game, read from its image: instruments, drum kit, noise drums, wave shapes, and at which pitch a key really sounds.

  Donor(name, image, song table)    .ins(n) / .drum(key) sample addresses, .noise(key) script, .wave(n) 16 bytes, .pan(key), .off(slot, st) semitones from key to sounding pitch
The five tables stand behind each other in the driver's literals (songs, frequencies, then instruments, drums and kit, which lie in that order in memory). The wave table ends where the frequency table starts."""
import os, sys, struct, functools
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [P + '/natq_sf', P + '/natq_sf/gm', os.path.dirname(P) + '/gax/gm', os.path.dirname(P) + '/analysis/drvstats', P]
import natsume_seq as NS
B = 0x08000000; HACHI = (0x0807EC8C, 0x0807EFAC, 0x0807F9E4, 0x0807F840, 0x0807F978, 0x0807EF0C)


class Donor:
    def __init__(self, name, img, table):
        self.name, self.img = name, img; w = np.frombuffer(img[:len(img) // 4 * 4], '<u4'); self.w = w; L = len(img); self.songs = table; self.tab = None
        for t in (table, table - 4, table - 8, table + 4):   # the run found may start an entry or two late
            for i in np.flatnonzero(w[:-8] == t):
                q = [int(x) for x in w[i:i + 5]]
                if all(B < x < B + L for x in q) and self.is_kit(max(q[2:])): self.tab = q; self.songs = t; break
            if self.tab: break
        if self.tab is None: raise ValueError('no tables: ' + name)
        self.freq = self.tab[1]; self.instr, self.drums, self.kit = sorted(self.tab[2:]); self.kn, self.klo, q = struct.unpack_from('<HHI', img, self.kit - B); new = q == self.kit + 8 + 4 * self.kn; self.kpar = q if new else None; self.kptr = self.kit + (8 if new else 4);   # the older kits have no pan bytes
        self.waves = self.find_waves()

    def u32(self, a): return struct.unpack_from('<I', self.img, a - B)[0] if B <= a < B + len(self.img) - 4 else 0
    def is_kit(self, a):
        n, lo = struct.unpack_from('<HH', self.img, a - B)
        if not (0 < n <= 128 and 20 <= lo < 128 and a - B + 8 + 4 * n < len(self.img)): return False
        p = [x for x in struct.unpack_from('<%dI' % n, self.img, a - B + 4) if x]; return len(p) > 1 and all(B < x < B + len(self.img) for x in p)
    def is_smp(self, a):
        if not B < a < B + len(self.img) - 16: return False
        sz, r, f, root, lf, ls = struct.unpack_from('<IHBBII', self.img, a - B); return 16 <= sz < 0x400000 and 1000 <= r <= 65535 and root < 128 and lf < 2 and ls <= sz and a - B + 16 + sz <= len(self.img)
    def find_waves(self):
        """the literal between the song table and the frequency table that lies a whole number of 16-byte shapes before the latter"""
        c = [int(x) for x in np.unique(self.w[:0x40000 * 6][(self.w[:0x40000 * 6] > self.songs) & (self.w[:0x40000 * 6] < self.freq)]) if (self.freq - int(x)) % 16 == 0 and self.freq - int(x) <= 16 * 128]
        c = [x for x in c if not self.is_song(x)]
        o = [x for x in c if self.img[x - B:x - B + 16] == b'\xff\x00' * 8]                    # shape 0 is the same coarse square in every game: other data may point in between
        return o[-1] if o else min(c) if c else self.freq - 16 * 10
    def is_song(self, a): fl = self.u32(a) & 0xFFFF; n = bin(fl).count('1'); return 0 < fl < 0x1000 and all(B < self.u32(a + 4 + 4 * i) < B + len(self.img) for i in range(n))
    def ins(self, n): a = self.u32(self.instr + 4 * n); return a if self.is_smp(a) else None
    def drum(self, k): a = self.u32(self.drums + 4 * (k - self.klo)) if 0 <= k - self.klo < self.kn else 0; return a if a and self.is_smp(a) else None
    def noise(self, k):
        a = self.u32(self.kptr + 4 * (k - self.klo)) if 0 <= k - self.klo < self.kn else 0
        if not B < a < B + len(self.img): return None
        o = bytearray(); p = a - B
        while len(o) < 200:
            b = self.img[p]; n = NS.ARGS_GBA.get(b, 0) if b >= 0x90 else 1 if b < 0x90 else 0; o += self.img[p:p + 1 + n]; p += 1 + n
            if b == 0xFF: return bytes(o)
            if b in (0xF4, 0xF5): return None
        return None
    def pan(self, k): return self.img[self.kpar - B + k - self.klo] if self.kpar and 0 <= k - self.klo < self.kn else 3
    def wave(self, n): return bytes(self.img[self.waves - B + 16 * n:self.waves - B + 16 * n + 16])
    def cycle(self, n): return [x for b in self.wave(n) for x in (b >> 4, b & 15)]
    def head(self, a): return struct.unpack_from('<IHBBII', self.img, a - B)
    def pcm(self, a): sz, r, f, root, lf, ls = self.head(a); return np.frombuffer(self.img, np.int8, sz, a - B + 16).copy(), float(r), root, (ls, sz) if lf and sz - ls > 8 else None

    @functools.lru_cache(None)
    def true(self, a):
        """(sounding midi of the sample at its own rate, clearness, header root)"""
        import roles
        x, r, root, lp = self.pcm(a)
        e = np.flatnonzero(x); x = x[:int(e[-1]) + 1] if len(e) and not lp else x
        if len(x) < 64: return float(root), 0., root
        m, c = roles.true_pitch(x.astype(np.float32) / 128, r, lp)
        if m and c > .5: m += roles.chord(x, r, lp, m)
        return (float(m), float(c), root) if m and c > .8 else (float(root), float(c or 0), root)
    @functools.lru_cache(None)
    def wave_off(self, n):
        c = np.array(self.cycle(n), float); m = -12; F = np.abs(np.fft.rfft(c - c.mean()))
        if F.max() < 1e-6: return -12
        while len(c) >= 8 and F[1::2].max() < .15 * F.max(): c = (c[:len(c) // 2] + c[len(c) // 2:]) / 2; m += 12; F = np.abs(np.fft.rfft(c - c.mean()))
        return m
    def off(self, slot, st):
        """semitones from the key byte to the pitch that sounds (transposition not included)"""
        if slot in (8, 9, 10, 11):
            a = self.ins(st['ins'])
            if a is None: return 0
            m, c, root = self.true(a); return int(round(m - root))
        return self.wave_off(st['ins']) if slot == 2 else 0


def load(pool): return {g: Donor(g, r['img'], r['table']) for g, r in pool.items()}


if __name__ == '__main__':
    import pickle, collections
    R = pickle.load(open(sys.argv[1], 'rb'))
    for g, r in R.items():
        try: d = Donor(g, r['img'], r['table'])
        except ValueError as e: print(e); continue
        ins = collections.Counter(); wv = collections.Counter(); nk = collections.Counter(); dk = collections.Counter()
        for s in r['songs']:
            for sl, v in s['T'].items():
                for x in v:
                    if x['st']['mode'] == 2: (nk if sl == 3 else dk)[x['key']] += 1
                    elif sl == 2: wv[x['st']['ins']] += 1
                    elif sl in (8, 9): ins[x['st']['ins']] += 1
        bad = [i for i in ins if d.ins(i) is None], [k for k in dk if d.drum(k) is None], [k for k in nk if d.noise(k) is None]
        print('%-34s kit %d from %d  waves %08x (%d) used %s  instruments %d drums %d noise %d  missing %s' % (g[:34], d.kn, d.klo, d.waves, (d.freq - d.waves) // 16, sorted(wv), len(ins), len(dk), len(nk), bad))
        print('    off ', ' '.join('%d:%+d%s' % (i, d.off(8, dict(ins=i)), '' if d.true(d.ins(i))[1] > .8 else '?') for i, _ in ins.most_common(40) if d.ins(i)), ' wave off', {i: d.wave_off(i) for i in sorted(wv)})

#!/usr/bin/env python3
"""New songs for the Natsume GBA driver, hosted in Hachiemon's image (its own driver, its own tables).

Host(image) appends samples, drum kit, noise scripts and songs behind Hachiemon's 4 MB and points the four
table literals (songs, kit, instruments, drums: 0x08000700-0x08000710) at the new tables.

* add_instrument(donor image, sample header address, gain)     one entry of the instrument table (E3 n, slot 8)
* add_drum(key, donor image, address, gain) / add_noise(key, script)   one kit key (FE 02, slots 9 and 3)
* add_song({slot: [note, ...]}, loop frame, end frame)

A note is (start frame, end frame, key, patch, level or None, grace key or None). A patch is a dict:
  duty 0-3, env (a, d, c, r), vib (delay, depth<<4|rate), echo frames, fine, wave, ins, level
Nothing from any game is stored in this file.
"""
import struct, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
import natsume_seq as NS

B = 0x08000000
FPS = 16777216 / 280896
SONGS, KIT, INSTR, DRUMS, WAVES = 0x0807EC8C, 0x0807F9E4, 0x0807F840, 0x0807F978, 0x0807EF0C
LITERALS = {0x08000700: SONGS, 0x08000708: KIT, 0x0800070C: INSTR, 0x08000710: DRUMS}
KIT_LO, KIT_N = 24, 80
FIRST_SONG = 1


def s8(x): return max(-128, min(127, int(round(x))))


class Host:
    def __init__(self, image):
        self.d = bytearray(image)
        for a, v in LITERALS.items(): assert struct.unpack_from('<I', self.d, a - B)[0] == v, hex(a)
        self.ins, self.drum, self.noise, self.songs, self.cache = [], {}, {}, [], {}

    def add(self, blob, align=4):
        while len(self.d) % align: self.d.append(0)
        a = B + len(self.d); self.d.extend(blob); return a

    def sample(self, donor, addr, gain=1.0, root=None, cut=None, fade=96):
        """copy a sample (16-byte header + s8 data), scaled. root: the key that plays it at its own rate; cut: seconds to keep (one-shots only)."""
        key = (id(donor), addr, round(gain, 4), root, cut)
        if key in self.cache: return self.cache[key]
        sz, rate, fine, root0, lf, ls = struct.unpack_from('<IHBBII', donor, addr - B)
        data = [b - 256 if b > 127 else b for b in donor[addr - B + 16:addr - B + 16 + sz]]
        if not lf:
            while len(data) > 64 and data[-1] == 0: data.pop()
            if cut: data = data[:int(cut * rate)]
            n = min(fade, len(data))
            for i in range(n): data[-1 - i] = data[-1 - i] * i / n
        out = bytes((s8(x * gain)) & 255 for x in data)
        hdr = struct.pack('<IHBBII', len(out), rate, fine, root0 if root is None else root, lf, ls if lf else 0)
        self.cache[key] = a = self.add(hdr + out + (out[ls:ls + 64] if lf else bytes(64)))
        return a

    def add_instrument(self, *a, **k):
        p = self.sample(*a, **k)
        if p not in self.ins: self.ins.append(p)
        return self.ins.index(p)

    def add_drum(self, key, *a, **k): self.drum[key] = self.sample(*a, **k)

    def add_noise(self, key, script): self.noise[key] = self.add(bytes(script), 1)

    def add_song(self, tracks, loop, end, prio=192):
        """tracks {slot: notes}; loop None = plays once. Returns the song number."""
        slots = sorted(tracks); flags = 0; ptr = []
        for s in slots:
            t = Track(s, tracks[s], loop, end); base = B + (len(self.d) + 3 & ~3)
            ptr.append(self.add(t.bytes(base))); flags |= 0x800 >> s
        self.songs.append(self.add(struct.pack('<HBB', flags, prio, 0) + b''.join(struct.pack('<I', p) for p in ptr)))
        return FIRST_SONG + len(self.songs) - 1

    def finish(self):
        w = lambda v: b''.join(struct.pack('<I', x) for x in v)
        params = self.add(bytes([3]) * KIT_N)
        kit = self.add(struct.pack('<HHI', KIT_N, KIT_LO, params) + w(self.noise.get(KIT_LO + i, 0) for i in range(KIT_N)))
        drums = self.add(w(self.drum.get(KIT_LO + i, 0) for i in range(KIT_N)))
        ins = self.add(w(self.ins)); songs = self.add(w([0] * FIRST_SONG + self.songs))
        for a, v in zip(LITERALS, (songs, kit, ins, drums)): struct.pack_into('<I', self.d, a - B, v)
        while len(self.d) % 4: self.d.append(0)
        return bytes(self.d)


class Track:
    """notes of one slot -> bytecode. State is written again at the loop point, so the jump is safe."""
    def __init__(self, slot, notes, loop, end):
        self.slot, self.loop, self.end = slot, loop, end
        self.b, self.st, self.at = bytearray(), {}, 0
        self.loop_off = None
        if slot in (3, 9): self.head()
        prev = 0
        for n in sorted(notes, key=lambda n: n[0]):
            f0, f1, key, p, lv, gr = n
            assert f0 >= prev, ('overlap', slot, n, prev)
            if loop is not None and self.loop_off is None and f0 >= loop: self.rest(loop - self.at); self.mark()
            f1 = min(f1, end); assert f1 > f0, n
            if loop is not None and f0 < loop < f1: f1 = loop
            self.rest(f0 - self.at); self.patch(p, lv)
            if gr is not None and f1 - f0 > 3: self.note(gr, 2); self.note(key, f1 - f0 - 2)
            else: self.note(key, f1 - f0)
            prev = f1
        if loop is not None and self.loop_off is None: self.rest(loop - self.at); self.mark()
        self.rest(end - self.at)

    def head(self): self.b += bytes([0xFE, 0x02, 0xDF])
    def mark(self):
        self.loop_off = len(self.b); self.st = {}
        if self.slot in (3, 9): self.head()

    def set(self, k, blob):
        if self.st.get(k) != blob: self.b += blob; self.st[k] = blob

    def patch(self, p, lv):
        s = self.slot
        if s in (3, 9): self.set('l', bytes([0xD0 | (15 if lv is None else lv)])); return
        if s == 8:
            self.set('i', bytes([0xE3, p['ins']])); e = p.get('env'); self.set('e', b'\xFD' if e is None else bytes([0xFB, *e, 0xFC]))
        elif s == 2: self.set('i', bytes([0xE3, p.get('wave', 1)])); self.set('e', bytes([0xFB]) + bytes(p['env']))
        else: self.set('i', bytes([0xE4 + p['duty']])); self.set('e', bytes([0xFB]) + bytes(p['env']))
        if s < 3:
            self.set('x', bytes([0xE9, p.get('echo', 0)])); self.set('f', bytes([0xF8, p.get('fine', 0)]))
        self.set('v', bytes([0xF9]) + bytes(p.get('vib', (0, 0))))
        self.set('l', bytes([0xD0 | max(0, min(15, p['level'] if lv is None else lv))]))

    def rest(self, n):
        assert n >= 0, (self.slot, self.at, n); self.at += n
        while n > 0: c = min(256, n); self.b += bytes([0x80, c - 1]); n -= c

    def note(self, key, n):
        self.at += n; assert 0 <= key < 0x80, (self.slot, key)
        if n > 256: self.b += bytes([0xFA, n - 1 >> 8])
        self.b += bytes([key, n - 1 & 255])

    def bytes(self, base):
        if self.loop is None: return bytes(self.b) + b'\xFF'
        return bytes(self.b) + b'\xF4' + struct.pack('<I', base + self.loop_off)

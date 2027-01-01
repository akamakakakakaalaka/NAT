#!/usr/bin/env python3
"""Songs for the Natsume GBA driver in the image of one of its games, with the sounds of any other game of the driver.

An event is (start frame, end frame, key, state); the state is the dict that natsume_seq reads from the bytecode (level, duty, env, envon, ins, opt, pan, p7, fine, vib, mode ...), so a passage
of a reference song can be written back exactly as it was. `st['d']` names the game (donor.Donor) whose sounds the state means. Host gives every sound used its place in the new tables.
Each game's build of the driver leaves out the commands its own songs don't use, and a song that meets a missing one stops. Harukanaru Toki no Naka de has all of them
(EA pan, FA long notes, F8 fine tune, pitched noise), so its image plays the songs.
Nothing from any game is stored in this file."""
import os, sys, struct
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [H, P]
from donor import Donor, B
FPS = 16777216 / 280896; KIT_LO, KIT_N = 0, 128; FIRST = 1; HOST = 'Harukanaru'


def scaled(s, f):
    """a noise script with all its levels times f"""
    o = bytearray(s); i = 0
    while i < len(o) and o[i] != 0xFF:
        if o[i] in (0xE1, 0xE2): i += 2; continue
        if o[i] & 0xF0 == 0xD0 and o[i] & 15: o[i] = 0xD0 | max(1, min(15, round((o[i] & 15) * f)))
        i += 1
    return bytes(o)


class Host:
    def __init__(self, D):
        """D: the Donor whose image plays the songs"""
        self.d = bytearray(D.img); find = lambda v: [B + 4 * int(i) for i in (D.w[:0x200000] == v).nonzero()[0]]
        self.lit = {k: find(v) for k, v in dict(songs=D.songs, kit=D.kit, ins=D.instr, drums=D.drums, waves=D.waves).items()}; assert all(self.lit.values()), self.lit
        self.ins, self.kit, self.nz, self.par, self.wav, self.songs, self.smp = [0], {}, {}, bytearray(b'\3' * KIT_N), [bytes(16)], [], {}; self.keys = {}; self.scr = {}; self.moved = {}

    def add(self, blob, align=4):
        while len(self.d) % align: self.d.append(0)
        a = B + len(self.d); self.d.extend(blob); return a
    def sample(self, D, a, gain=1.):
        k = (D.name, a, gain)
        if k not in self.smp:
            sz, r, f, root, lf, ls = D.head(a); raw = D.img[a - B + 16:a - B + 16 + sz + 64]
            if gain != 1.: raw = np.frombuffer(raw, np.int8).astype(float); raw = np.clip(np.round(raw * min(gain, max(1., 126 / max(1, np.abs(raw[:sz]).max())))), -128, 127).astype(np.int8).tobytes()        # louder only as far as the eight bits go
            blob = struct.pack('<IHBBII', sz, r, f, root, lf, ls) + raw; q = next((v for v in self.smp.values() if self.d[v - B:v - B + len(blob)] == blob), None); self.smp[k] = q or self.add(blob)
        return self.smp[k]
    def instrument(self, D, n, gain=1.):
        a = self.sample(D, D.ins(n), gain)
        if a not in self.ins: self.ins.append(a); assert len(self.ins) < 256
        return self.ins.index(a)
    def both(self, D, a, key, gain, b, key2, gain2):
        """two drums that fall together -> one sample, at the play rate of the quicker one"""
        k = (D.name, a, key, gain, b, key2, gain2)
        if k not in self.smp:
            V = []
            for a_, q, g in ((a, key, gain), (b, key2, gain2)): x, r, root, _ = D.pcm(a_); V.append((x.astype(float) * g, r * 2 ** ((q - root) / 12)))
            hz = max(r for _, r in V); n = int(min(1.2 * hz, max(len(x) * hz / r for x, r in V))); y = sum(np.interp(np.arange(n) * r / hz, np.arange(len(x)), x, right=0) for x, r in V); y *= min(1, 150 / max(1, np.abs(y).max())); f = n // 8; y[n - f:] *= np.linspace(1, 0, f)
            sz, r, fn, root, lf, ls = D.head(a); rate = int(round(hz * 2 ** ((root - key) / 12))); self.smp[k] = self.add(struct.pack('<IHBBII', n, min(65535, rate), 0, root, 0, 0) + np.clip(np.round(y), -128, 127).astype(np.int8).tobytes() + bytes(64))
        return self.smp[k]
    def drum(self, D, key, gain=1., mix=None):
        """kit key of another game -> a key of the new kit; mix: (key, gain) of a second drum at the same moment"""
        a = D.drum(key); k = ('d', self.both(D, a, key, gain, D.drum(mix[0]), *mix) if mix else self.sample(D, a, gain), D.head(a)[3] - key, D.pan(key))
        if k not in self.keys: q = self.free(key, self.kit, D.pan(key), a and D.head(a)[3]); self.keys[k] = q; self.kit[q] = self.shifted(k[1], q + k[2])
        return self.keys[k]
    def shifted(self, a, root):
        """the sample header again with another root key, so that the new key plays it at the old rate"""
        sz, r, f, r0, lf, ls = struct.unpack_from('<IHBBII', self.d, a - B)
        if r0 == root: return a
        k = (a, root)
        if k not in self.moved: assert 0 <= root < 128, (hex(a), root); self.moved[k] = self.add(struct.pack('<IHBBII', sz, r, f, root, lf, ls) + self.d[a - B + 16:a - B + 16 + sz + 64])
        return self.moved[k]
    def free(self, want, used, pan, root=None):
        for d in sorted(range(-127, 128), key=abs):
            q = want + d
            if 0 <= q < KIT_N and q not in used and (q not in self.kit and q not in self.nz or self.par[q] == pan) and 0 <= (root if root is not None else want) + d < 128: self.par[q] = pan; return q
        raise ValueError('kit full')
    def noise(self, D, key, dim=0):
        """noise drum of another game -> a key of the new kit; dim: dB louder or softer (the script's own levels: the voice has none besides)"""
        s = D.noise(key)
        if s is None: return None
        if dim: s = scaled(s, 10 ** (dim / 20))
        k = ('n', s, D.pan(key))
        if k not in self.keys: q = self.free(key, self.nz, D.pan(key)); self.keys[k] = q; self.nz[q] = self.scr.setdefault(s, None) or self.add(s, 1); self.scr[s] = self.nz[q]
        return self.keys[k]
    def wave(self, D, n):
        w = D.wave(n)
        if w not in self.wav: self.wav.append(w)
        return self.wav.index(w)

    def key(self, slot, key, st):
        """(key, instrument or wave number) in the new tables"""
        D = st['d']
        if st['mode'] == 2 or slot == 3: return (self.noise(D, key, st.get('dim', 0)) if slot == 3 else self.drum(D, key, st.get('gain', 1.), st.get('mix')) if D.drum(key) else None), 0
        if slot == 2: return key, self.wave(D, st['ins'])
        if slot in (8, 9): return (key, self.instrument(D, st['ins'], st.get('gain', 1.))) if D.ins(st['ins']) else (None, 0)
        return key, 0

    def song(self, tracks, loop, end, prio=192):
        """tracks {slot: [(f0, f1, key, st)]}; loop = frame to go back to, or None. -> song number"""
        slots = sorted(s for s in tracks if tracks[s]); fl = 0; ptr = []
        for s in slots: t = Track(self, s, tracks[s], loop, end); base = B + (len(self.d) + 3 & ~3); ptr.append(self.add(t.bytes(base))); fl |= 0x800 >> s
        self.songs.append(self.add(struct.pack('<HBB', fl, prio, 0) + b''.join(struct.pack('<I', p) for p in ptr))); return FIRST + len(self.songs) - 1
    def finish(self):
        w = lambda v: b''.join(struct.pack('<I', x) for x in v); par = self.add(bytes(self.par)); kit = self.add(struct.pack('<HHI', KIT_N, KIT_LO, par) + w(self.nz.get(KIT_LO + i, 0) for i in range(KIT_N))); drums = self.add(w(self.kit.get(KIT_LO + i, 0) for i in range(KIT_N)))
        ins = self.add(w(self.ins)); wav = self.add(b''.join(self.wav), 16); songs = self.add(w([0] * FIRST + self.songs))
        for k, v in dict(songs=songs, kit=kit, ins=ins, drums=drums, waves=wav).items():
            for a in self.lit[k]: struct.pack_into('<I', self.d, a - B, v)
        while len(self.d) % 4: self.d.append(0)
        return bytes(self.d)


class Track:
    """events of one slot -> bytecode. The settings are written again at the loop point, so the jump is safe."""
    def __init__(self, host, slot, ev, loop, end):
        self.h, self.slot, self.loop, self.end = host, slot, loop, end; self.b, self.st, self.at, self.off = bytearray(), {}, 0, None; self.opts = {k for *_, st in ev for k in ('opt', 'p7', 'fine') if st.get(k)}; self.pans = any(st.get('pan', 3) != 3 for *_, st in ev); prev = 0
        for f0, f1, key, st in sorted(ev, key=lambda x: x[0]):
            assert f0 >= prev, ('overlap', slot, f0, prev)
            if loop is not None and self.off is None and f0 >= loop: self.rest(loop - self.at); self.mark()
            if f0 >= end: break
            f1 = min(f1, end); f1 = loop if loop is not None and f0 < loop < f1 else f1; k, ins = host.key(slot, key, st); prev = f1
            if k is None or f1 <= f0: continue
            self.rest(f0 - self.at); self.state(st, ins); self.note(k + (0 if st['mode'] == 2 or slot == 3 else st.get('transpose', 0)), f1 - f0)
        if loop is not None and self.off is None: self.rest(loop - self.at); self.mark()
        self.rest(end - self.at)
    def mark(self): self.off = len(self.b); self.st = {}
    def set(self, k, blob):
        if self.st.get(k) != blob: self.b += blob; self.st[k] = blob
    def state(self, st, ins):
        s = self.slot; lv = max(0, min(15, st['level']))
        if s in (8, 9) and 8 <= lv < 12 and not st['d'].name.startswith(HOST): lv = 15                   # samples have two volumes: the host's driver goes to the full one at 12, the others at 8
        m = 2 if s == 3 else st['mode']; self.set('m', bytes([0xFE, m]) if m or s in (3, 9) else b''); self.set('l', bytes([0xD0 | lv]))
        if self.pans and s < 4: self.set('p', bytes([0xEA, st.get('pan', 3)]))
        if m == 2: return
        if s in (2, 8, 9): self.set('i', bytes([0xE3, ins]))
        else: self.set('i', bytes([0xE4 + st['duty']]))
        e = st.get('env'); self.set('e', b'' if e is None else bytes([0xFB, *e]) + (b'\xFC' if st.get('envon', True) else b'\xFD'))
        if e is None and not st.get('envon', True): self.set('e', b'\xFD')
        for k, c in (('opt', 0xE9), ('p7', 0xF7), ('fine', 0xF8)):
            if k in self.opts: self.set(k, bytes([c, st.get(k, 0) & 255]))
        self.set('v', bytes([0xF9, *st.get('vib', (0, 0))]))
    def rest(self, n):
        assert n >= 0, (self.slot, self.at, n); self.at += n
        while n > 0: c = min(256, n); self.b += bytes([0x80, c - 1]); n -= c
    def note(self, key, n):
        self.at += n; assert 0 <= key < 128, (self.slot, key)
        if n > 256: self.b += bytes([0xFA, n - 1 >> 8])
        self.b += bytes([key, n - 1 & 255])
    def bytes(self, base): return bytes(self.b) + (b'\xFF' if self.loop is None else b'\xF4' + struct.pack('<I', base + self.off))

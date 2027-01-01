#!/usr/bin/env python3
"""Writes songs for Konami's SNES driver (the build in Jikkyou Powerful Pro Yakyuu 3) and packs them as SPC files that this driver plays.

  Host(image).build(voices, loop, end, tempo, echo, tags) -> SPC file (bytes); .info afterwards: sizes

image: the 64 KB of sound memory with the driver in it, from your own rip. Nothing of it is stored here.
voices: {0..7: [note]}, a note is a dict with
  t, e      start and end of the held note, in driver ticks (24 a quarter)
  pitch     semitones as the driver counts them (note number with its transposing and detuning, before the instrument's own tuning)
  snd       the sound: dict(h name, brr (sample, loop block or -1), tune, adsr (a1, a2), pan, att)
  drum      True: goes into the drum table and is played in percussion mode
  vel, tvol note volume and track volume;  pan, env (a1, a2), rel, vib (3 bytes), rnd (3 bytes), port, pen (5 bytes), echo (0/1), slide (delay, length, semitones from the note, step), leg (slurred into the next note)
tempo: [(tick, value)], value = ticks a second * 256 / 125.  loop: tick to go back to, or None."""
import os, struct, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'gax_snes')]
from spcfile import squeeze
DIR, COMMON, DRUM, NDRUM, BANKPTR, BANKSEL, SONG, LOW, NCOM = 0x400, 0x800, 0x99d, 92, 0x7fa, 0xcfb, 0x4800, 0x2310, 20
INIT, START, MAIN, ID = 0x1098, 0x12e9, 0x1458, 0x47
STEREO = 0x14


def s8(x): return x - 256 if x > 127 else x
def u8(x): return int(x) & 255
def split(p):
    """semitones -> (hi, lo) as an instrument record has them: lo is signed"""
    q = int(round(p * 256)); lo = (q + 128 & 255) - 128; return u8((q - lo) // 256), u8(lo)


class Full(Exception): pass


class Host:
    def __init__(self, image): self.m0 = bytes(image); assert self.m0[START] == 0x68 and self.m0[MAIN:MAIN + 2] == b'\xe4\xfd', 'not the expected driver'

    # ---- sounds
    def sample(self, s):
        if s['h'] not in self.smp: self.smp[s['h']] = (len(self.smp), s['brr'])
        return self.smp[s['h']][0]
    def instrument(self, s):
        r = (self.sample(s), *split(s['tune']), *s['adsr'], s['pan'], s['att'])
        if r not in self.ins: self.ins[r] = len(self.ins)
        return self.ins[r]
    def drum(self, s, pitch):
        r = (self.sample(s), *split(s['tune'] + pitch - 60), *s['adsr'], s['pan'], s['att'])
        if r not in self.drums: self.drums[r] = len(self.drums); assert len(self.drums) <= NDRUM, 'too many drums'
        return self.drums[r]

    # ---- one voice
    def voice(self, N, loop, end, tempo, first):
        """-> tokens; b'LOOP' marks the loop point"""
        o = []; st = {}; at = 0; cuts = sorted({t for t, _ in tempo if t > 0} | {end} | ({loop} if loop else set())); tp = dict(tempo); ln = gt = None; self.raw = None; looped = loop is None
        use = {k for n in N for k in ('vib', 'rnd', 'port', 'pen', 'echo', 'drum') if n.get(k)} | ({'det'} if any(not n.get('drum') and round(n['pitch'] * 64) % 64 for n in N) else set()); N = sorted((n for n in N if n['t'] < end), key=lambda n: n['t']); N = [dict(n, x=min(n['e'], N[i + 1]['t'] if i + 1 < len(N) else end, end)) for i, n in enumerate(N)]
        def cmd(k, b):
            if st.get(k) != b: o.append(b); st[k] = b
        def point(t):
            """what happens at tick t apart from notes"""
            nonlocal looped, ln, gt
            if not looped and t == loop: o.append(b'LOOP'); st.clear(); ln = gt = None; looped = True; cmd('tempo', bytes([0xEA, [v for a, v in tempo if a <= t][-1]]))
            elif t in tp: cmd('tempo', bytes([0xEA, tp[t]]))
        def rest(t):
            nonlocal at, ln, gt
            while at < t:
                n = min(t - at, 255, *[c - at for c in cuts if c > at]); o.append(bytes([0xE0, n])); at += n; ln, gt = n, 0
                if at in cuts and at < end: point(at)
        for b in first: o.append(b)
        point(0)
        for i, n in enumerate(N):
            rest(n['t']); nx = N[i + 1]['t'] if i + 1 < len(N) else end; hold = max(1, n['x'] - at); stop = min(nx, loop if not looped else end, end)
            if hold > stop - at: hold = stop - at
            if hold < 1: continue
            s = n['snd']
            if n.get('drum'):
                cmd('perc', b'\x60'); d = self.drum(s, n['pitch']); raw = d; [st.pop(k, None) for k in ('inst', 'env', 'pan')]
                if 'det' in use: cmd('det', b'\x70')
                for k, z in (('vib', b'\xE4\0\0\0'), ('pen', b'\xF1\0\0\0\0\0'), ('rnd', b'\xE5\0\0\0')):
                    if k in use and k in st: cmd(k, z)
                if 'port' in use and st.get('port', b'\xF0\0') != b'\xF0\0': cmd('port', b'\xF0\0')
            else:
                if 'drum' in use: cmd('perc', b'\x61')
                k = self.instrument(s)
                if st.get('inst') != k: o.append(bytes([0xE2, k])); st['inst'] = k; st['env'] = bytes([0xFA, *s['adsr'], 0]); st['pan'] = bytes([0xE3, s['pan']])
                e = n.get('env') or (None, None); e = tuple(b if a is None else a for a, b in zip(e, s['adsr'])); cmd('env', bytes([0xFA, *e, n.get('rel') or 0])); raw = int(round(n['pitch'])); det = int(round((n['pitch'] - raw) * 64)); det = bytes([0x70 | det & 15]) if -8 <= det < 8 else bytes([0xF2, det & 255])
                if 'det' in use: cmd('det', det)
                cmd('pan', bytes([0xE3, s['pan'] if n.get('pan') in (None, 'i') else n['pan']]))
                if 'vib' in use: cmd('vib', bytes([0xE4, *(n.get('vib') or (0, 0, 0))]))
                if 'rnd' in use: cmd('rnd', bytes([0xE5, *(n.get('rnd') or (0, 0, 0))]))
                if 'pen' in use or 'port' in use:                            # both use the same place in the driver
                    b = bytes([0xF1, *n['pen']]) if n.get('pen') else bytes([0xF0, n['port']]) if n.get('port') else b'\xF0\0'; cmd('port', b)
            if 'echo' in use: cmd('echo', b'\x63' if n.get('echo') else b'\x64')
            cmd('tvol', bytes([0xEE, n['tvol']])); assert 0 <= raw < 0x60, ('note number', raw, n['pitch'])
            # the note, tied over tempo changes and lengths above 255
            fl = []; a = at; total = stop - at; seg = []
            while a < stop: c = min(stop - a, 255, *[q - a for q in cuts if q > a]); seg.append(c); a += c
            # only as many pieces as the note is held for; the rest is silence
            k = 0; left = hold; S = []
            for c in seg:
                if left <= 0: break
                S.append((c, min(c, left))); left -= c
            for j, (c, h) in enumerate(S):
                more = j + 1 < len(S); full = h >= c; g = 0x7f if more or (full and n.get('leg') and at + c == nx) else 0x7e if full else min(0x7c, -(-h * 128 // c))
                if j == 0:
                    same = ln == c; b = bytearray([raw | (0x80 if same else 0)])
                    if not same: b.append(c)
                    if gt != g: b.append(g)
                    b.append(0x80 | max(1, min(127, n['vel'])))
                    if n.get('slide'): d, l, iv, step = n['slide']; q = int(round(step * 256)); b += bytes([0xF3, d, l, u8((60 if n.get('drum') else raw) + iv), u8(q), u8(q >> 8)])
                    o.append(bytes(b))
                else: o.append(bytes([0xE1, c, g]))
                ln, gt = c, g; at += c
                if at in cuts and at < end: point(at)
        rest(end)
        if not looped: raise ValueError('loop point after the end')
        return o

    def build(self, V, loop, end, tempo, echo=None, tags=None, most=200):
        self.smp, self.ins, self.drums = {}, {}, {}; T = []; tempo = [(t, max(1, min(255, v))) for t, v in tempo]; lead = [v for v in range(8) if V.get(v)][:1] or [0]
        for v in range(8):
            f = []
            if echo and v in lead: f = [bytes([0xF4, echo['mask'] or 1, u8(echo['l']), u8(echo['r'])]), bytes([0xF5, echo['edl'], u8(echo['efb']), 0])]
            T.append(self.voice(V.get(v) or [], loop, end, tempo, f) if V.get(v) or v in lead else [b'\xff'])
        # repeated stretches become calls
        V2 = [[('M', -1, 1) if t == b'LOOP' else t for t in v] for v in T]; W, subs = squeeze(V2, most)
        m = bytearray(self.m0); edl = echo['edl'] if echo else 0; top = 0x10000 - edl * 2048; a = SONG + 16
        m[LOW:] = bytes(0x10000 - LOW)
        def put(b):
            nonlocal a
            if a + len(b) > top: raise Full('song %d' % (a + len(b) - top))
            m[a:a + len(b)] = b; a += len(b); return a - len(b)
        sa = [put(b''.join(s) + b'\xff') for s in subs]
        for v, toks in enumerate(W):
            b = bytearray(); base = a; lp = None
            for t in toks:
                if isinstance(t, tuple) and t[0] == 'M': lp = base + len(b)
                elif isinstance(t, tuple):
                    c = bytes([0xFE]) + struct.pack('<H', sa[t[1]]); b += c * t[2] if t[2] < 3 or True else c
                else: b += t
            if T[v] != [b'\xff']: b += b'\xff' if lp is None and loop is None else bytes([0xFD]) + struct.pack('<H', lp if lp is not None else base)
            struct.pack_into('<H', m, SONG + 2 * v, put(bytes(b)))
        code = self.stub(); stub = put(code); song = a - SONG
        # tables
        R = list(self.ins); assert len(R) < 250; bank = put(b''.join(bytes(r) for r in R[NCOM:])) if len(R) > NCOM else a; struct.pack_into('<H', m, BANKPTR, bank); m[BANKSEL] = 0
        for i, r in enumerate(R[:NCOM]): m[COMMON + 7 * i:COMMON + 7 * i + 7] = bytes(r)
        for i, r in enumerate(self.drums): m[DRUM + 7 * i:DRUM + 7 * i + 7] = bytes(r)
        # samples: the largest first, each where it leaves the least room
        free = [[LOW, SONG], [a, top]]; size = 0
        for h, (n, (raw, lb)) in sorted(self.smp.items(), key=lambda x: -len(x[1][1][0])):
            z = [f for f in free if f[1] - f[0] >= len(raw)]
            if not z: self.over = sum(len(r) for _, (r, _) in self.smp.values()) - sum(f[1] - f[0] for f in free) - size; raise Full('samples')
            f = min(z, key=lambda f: f[1] - f[0]); p = f[0]; f[0] += len(raw); m[p:p + len(raw)] = raw; size += len(raw); struct.pack_into('<HH', m, DIR + 4 * n, p, p + 9 * max(0, lb))
        self.info = dict(song=song, subs=len(subs), samples=len(self.smp), sample_bytes=size, instruments=len(R), drums=len(self.drums), free=sum(f[1] - f[0] for f in free)); self.at = a
        return self.pack(m, stub, edl, tags or {})

    def stub(self):
        """clears the driver's variables, lets the driver set itself up, starts the song and goes to its main loop"""
        o = bytearray(b'\x20\xc0\xcd\xff\xbd')                                    # CLRP, DI, MOV X,#FF, MOV SP,X
        o += b'\xe8\x00\x5d\xaf\xc8\xf0\xd0\xfb'                                  # MOV A,#0; MOV X,A; l: MOV (X)+,A; CMP X,#F0; BNE l
        o += b'\xe8\x00\x5d\xd5\x80\x01\x3d\xd0\xfa'                              # 0180-027F cleared (the stack at 01F0.. is not in use yet)
        o += b'\xcd\x00\xd5\x00\x01\x3d\xc8\xe0\xd0\xf8'                          # 0100-01DF
        o += b'\xcd\x00\xd5\x00\x02\x3d\xd0\xfa'                                  # 0200-02FF
        o += bytes([0x8f, 0x01, 0x14, 0x8f, 0x5d, 0xf2, 0x8f, DIR >> 8, 0xf3])     # echo marked as on, so that it gets switched off; sample directory
        o += bytes([0x3f]) + struct.pack('<H', INIT) + bytes([0xe8, ID, 0x3f]) + struct.pack('<H', START)
        o += bytes([0x8f, 0x20, 0xfa, 0x8f, 0x01, 0xf1, 0x5f]) + struct.pack('<H', MAIN); return bytes(o)

    def pack(self, m, pc, edl, tags):
        h = bytearray(0x100); h[:33] = b'SNES-SPC700 Sound File Data v0.30'; h[0x21:0x25] = bytes([26, 26, 26, 30]); struct.pack_into('<H', h, 0x25, pc); h[0x2b] = 0xff
        for k, at, n in (('title', 0x2e, 32), ('game', 0x4e, 32), ('dumper', 0x6e, 16), ('comment', 0x7e, 32)): b = tags.get(k, '').encode('ascii', 'replace')[:n]; h[at:at + len(b)] = b
        s, f = tags.get('secs', 120), tags.get('fade', 8000); b = b'%d' % round(min(999, s)); h[0xa9:0xa9 + len(b)] = b; b = b'%d' % f; h[0xac:0xac + len(b)] = b; d = bytearray(128); d[0x6c] = 0x20; d[0x5d] = DIR >> 8; d[0x5c] = 0xff; d[0x6d] = 0xff; d[0x0c] = d[0x1c] = 127
        for a in range(0xf0, 0x100): m[a] = 0
        m[0xf1] = 0x01; m[0xfa] = 0x20; x = b'xid6' + b'' ; return bytes(h) + bytes(m) + bytes(d) + bytes(64) + bytes(64)


def read(f): b = open(f, 'rb').read(); return b[0x100:0x10100]

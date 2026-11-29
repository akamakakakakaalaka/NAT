"""Reader / writer for the 2002 version of Konami KCEJ's GUN sound driver
(Groove Adventure Rave, Captain Tsubasa - Eikou no Kiseki).

Song table: 24 bytes per song = u32 base pointer + 10 u16 track offsets (relative to base).
A track is  wait (event wait)* :
  wait   : b < 0xF0 -> b frames;  0xFn xx -> (n << 8) | xx frames
  A0-AF i      : note on, volume = low nibble, instrument i (sample at its own pitch)
  B0-BF i t    : note on, volume = low nibble, instrument i, transpose t (signed semitones)
  C0-CF        : volume change (low nibble)
  D0-DF n      : legato pitch change to n semitones (relative), volume = low nibble
  E0-EF        : key off
  F1 x         : vibrato depth
  F2 x         : pitch bend (x - 0x40, 1/32 semitone)
  F3           : loop point (track offset is rebased here)
  FE           : end of pass: the whole song restarts from the loop points
  FF           : end (stop)
"""
import struct, zlib, re

HOSTS = {   # game code -> (song table, instrument table, play routine patch site)
    'ARVJ': dict(songs=0x080ECB30, insts=0x08113D30, literal=0x08021824, stub=0x08000F7E,
                 lib='AGB-ARVJ-JPN.gsflib', name='Groove Adventure Rave - Hikari to Yami no Daikessen'),
    'AKYJ': dict(songs=0x0806F210, insts=0x0809AA70, literal=0x08034528, stub=0x0800027E,
                 lib='AGB-AKYJ-JPN.gsflib', name='Captain Tsubasa - Eikou no Kiseki'),
}
SIG_SONGS = bytes.fromhex('60000019c000')
SIG_INSTS = bytes.fromhex('f8888000401802680021')


def load_psf(path):
    d = open(path, 'rb').read(); rs, ps = struct.unpack('<II', d[4:12])
    z = zlib.decompress(d[16 + rs:16 + rs + ps]); e, o, n = struct.unpack('<III', z[:12])
    return o, z[12:12 + n]


def locate(rom):
    """find the song and instrument tables of a 2002-version GUN driver by code signature"""
    out = {}
    m = rom.find(SIG_SONGS)
    p = m + len(SIG_SONGS); ins = struct.unpack('<H', rom[p:p + 2])[0]
    lit = ((p + 4) & ~3) + (ins & 0xff) * 4; out['songs'] = struct.unpack('<I', rom[lit:lit + 4])[0]
    m = rom.find(SIG_INSTS)
    p = m - 2; ins = struct.unpack('<H', rom[p:p + 2])[0]
    lit = ((p + 4) & ~3) + (ins & 0xff) * 4; out['insts'] = struct.unpack('<I', rom[lit:lit + 4])[0]
    out['ntracks'] = 10
    return out


class Rom:
    def __init__(self, data, base=0x08000000):
        self.d = data; self.base = base; self.t = locate(data)

    def u8(self, a): return self.d[a - self.base]
    def u16(self, a): return struct.unpack_from('<H', self.d, a - self.base)[0]
    def u32(self, a): return struct.unpack_from('<I', self.d, a - self.base)[0]
    def ok(self, a): return self.base <= a < self.base + len(self.d)

    def song_entry(self, n):
        a = self.t['songs'] + 24 * n
        return self.u32(a), [self.u16(a + 4 + 2 * i) for i in range(10)]

    def nsongs(self):
        n = 0
        while True:
            b, offs = self.song_entry(n)
            if not self.ok(b) or not self.ok(b + max(offs)) or max(offs) > 0x8000: return n
            n += 1

    def parse_track(self, base, off, maxev=20000):
        """-> list of (frame, kind, args...); stops at FE / FF / garbage"""
        p = base + off; t = 0; ev = []; loop = None
        def wait():
            nonlocal p
            b = self.u8(p); p += 1
            if b >= 0xF0: b = ((b & 0xF) << 8) | self.u8(p); p += 1
            return b
        t += wait()
        for _ in range(maxev):
            c = self.u8(p); p += 1
            if c == 0xFE: ev.append((t, 'end')); break
            if c == 0xFD: ev.append((t, 'halt')); break
            if c == 0xFF: ev.append((t, 'stop')); break
            if c == 0xF3: loop = t; ev.append((t, 'loop'))
            elif c in (0xF1, 0xF2): ev.append((t, 'vib' if c == 0xF1 else 'bend', self.u8(p))); p += 1
            elif c >= 0xF0: ev.append((t, 'bad', c)); break
            elif c >= 0xE0: ev.append((t, 'off', c & 15))
            elif c >= 0xD0: ev.append((t, 'legato', c & 15, self.u8(p))); p += 1
            elif c >= 0xC0: ev.append((t, 'vol', c & 15))
            elif c >= 0xB0:
                tr = self.u8(p + 1); tr -= 256 if tr > 127 else 0
                ev.append((t, 'note', c & 15, self.u8(p), tr)); p += 2
            elif c >= 0xA0: ev.append((t, 'note', c & 15, self.u8(p), 0)); p += 1
            else: ev.append((t, 'raw', c))          # ignored by this version (PSG tracks write 01 after their first note)
            t += wait()
        return ev

    def song(self, n):
        b, offs = self.song_entry(n)
        return [self.parse_track(b, o) for o in offs]

    def sample(self, i):
        """instrument i -> dict(rate, length, loop, data address)"""
        p = self.u32(self.t['insts'] + 4 * i)
        if not self.ok(p): return None
        return dict(ptr=p, rate=self.u32(p), length=self.u32(p + 4), loop=self.u32(p + 8), data=p + 12)


def enc_wait(n):
    assert 0 <= n <= 0xFFF
    return bytes([n]) if n < 0xF0 else bytes([0xF0 | (n >> 8), n & 0xFF])


# ---------------------------------------------------------------- writing
class Track:
    """event list writer: t = frame of each event; waits are filled in."""
    def __init__(self): self.ev = []          # (frame, bytes)
    def add(self, t, b): self.ev.append((int(t), bytes(b)))
    def note(self, t, vol, inst, tr=0):
        vol = max(0, min(15, vol))
        self.add(t, [0xA0 | vol, inst] if tr == 0 else [0xB0 | vol, inst, tr & 0xFF])
    def psg(self, t, vol, n, first=False):     # PSG note (D event); hosts write 00 01 after a track's first note
        self.add(t, [0xD0 | max(0, min(15, vol)), n])
        if first: self.add(t, [0x01])
    def vol(self, t, v): self.add(t, [0xC0 | max(0, min(15, v))])
    def off(self, t): self.add(t, [0xE0])
    def loop(self, t): self.add(t, [0xF3])
    def bytes(self, end=None, tail=0xFE):
        ev = sorted(self.ev, key=lambda e: e[0])   # stable: same-frame order kept
        out = bytearray(); t = 0
        if end is None: end = ev[-1][0] if ev else 0
        def wait(n):
            while n > 0xFFF:                       # a long rest: a no-op event (raw 01) splits the wait
                out.extend(enc_wait(0xFFF)); out.append(0x01); n -= 0xFFF
            out.extend(enc_wait(n))
        for tt, b in ev:
            wait(tt - t); t = tt; out.extend(b)
        wait(end - t); out.append(tail)
        return bytes(out)


def song_blob(tracks, base, end):
    """10 tracks -> (entry bytes for the song table, data). Empty tracks are a lone FD (stop)."""
    data = bytearray(); offs = []
    for tr in tracks:
        offs.append(len(data))
        if tr is None or not tr.ev: data.extend(b'\x00\xFD')
        else: data.extend(tr.bytes(end))
    assert len(data) < 0x10000
    return struct.pack('<I10H', base, *offs), bytes(data)


def psf(path, offset, data, tags=None):
    prog = struct.pack('<III', 0x08000000, offset, len(data)) + data
    z = zlib.compress(prog, 9)
    out = b'PSF\x22' + struct.pack('<III', 0, len(z), zlib.crc32(z)) + z
    if tags: out += b'[TAG]' + ''.join(f'{k}={v}\n' for k, v in tags.items()).encode('utf-8')
    open(path, 'wb').write(out)


def find_literal(rom, value, lo=0, hi=0x200000):
    return [o for o in range(lo, min(hi, len(rom) - 3), 2) if struct.unpack_from('<I', rom, o)[0] == value and o % 4 == 0]


def reencode(track_events):
    """parsed events -> Track (for the format round-trip check)"""
    T = Track()
    for e in track_events:
        t, k = e[0], e[1]
        if k == 'note': T.note(t, e[2], e[3], e[4])
        elif k == 'legato': T.add(t, [0xD0 | e[2], e[3]])
        elif k == 'vol': T.vol(t, e[2])
        elif k == 'off': T.add(t, [0xE0 | (e[2] if len(e) > 2 else 0)])
        elif k == 'loop': T.loop(t)
        elif k in ('vib', 'bend'): T.add(t, [0xF1 if k == 'vib' else 0xF2, e[2]])
        elif k == 'raw': T.add(t, [e[2]])
    return T


def build_set(code, lib_dir, outdir, songs, prefix, tags_for):
    """songs: list of (tracks[10], end_frame, tail per track or None). Writes the 3-level chain:
    host lib <- <prefix>_ptr.gsflib (song-table literal) <- <prefix>.gsflib (table + data) <- minigsfs"""
    import os, shutil
    H = HOSTS[code]; os.makedirs(outdir, exist_ok=True)
    dst = os.path.join(outdir, H['lib'])
    if not os.path.exists(dst): os.symlink(os.path.realpath(os.path.join(lib_dir, H['lib'])), dst)
    base = 0x08800000; table_size = 24 * len(songs)
    data = bytearray(); entries = b''
    for tracks, end, tails in songs:
        sbase = base + table_size + len(data)
        offs = []; blob = bytearray()
        for i, tr in enumerate(tracks):
            offs.append(len(blob))
            if tr is None or not tr.ev: blob.extend(b'\x00\xFD')
            else: blob.extend(tr.bytes(end, (tails or {}).get(i, 0xFE)))
        assert len(blob) < 0x10000, len(blob)
        entries += struct.pack('<I10H', sbase, *offs); data.extend(blob)
        while len(data) % 4: data.append(0)
    psf(os.path.join(outdir, prefix + '_ptr.gsflib'), H['literal'], struct.pack('<I', base), {'_lib': H['lib']})
    psf(os.path.join(outdir, prefix + '.gsflib'), base, entries + bytes(data), {'_lib': prefix + '_ptr.gsflib'})
    names = []
    for i in range(len(songs)):
        tg = dict(tags_for(i)); tg['_lib'] = prefix + '.gsflib'
        fn = f"{i + 1:02d} {tg.get('title', 'song')}.minigsf".replace('/', '-')
        psf(os.path.join(outdir, fn), H['stub'], bytes([i]), tg); names.append(fn)
    return names

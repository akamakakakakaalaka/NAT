"""GHX (Shin'en Game Boy Color sound engine, Ver.01206t) song data reader / writer.

Bank layout (driver at 0x4000, all data in the same 16 KB bank, 16-bit pointers):
  set table (word per GHX set) -> header: "GHX", songs, rows/pattern, 0, pattern table, instrument
  table, song table. Song table: 6 bytes per song = (count, start ptr), (loop count, loop ptr); each
  entry list holds count+1 sequence steps of 7 bytes: pattern + transpose for channels 1-3, pattern
  for channel 4. Pattern rows: e [instrument if e&0x40] [effect if e&0x80]; e&0x3F = note (0 = none),
  a note without an instrument byte changes pitch without retriggering; instrument byte = number
  (1-63, 0 = volume change only) | attenuation << 6; effect yF = speed y (frames per row), y8 = jump.
"""
import struct

BASE = 0x4000


class Bank:
    def __init__(self, data):                        # data: bytes for 0x4000..0x7FFF
        self.b = bytearray(data[:0x4000]) + bytearray(max(0, 0x4000 - len(data)))
    def u8(self, a): return self.b[a - BASE]
    def s8(self, a): return struct.unpack_from('<b', self.b, a - BASE)[0]
    def u16(self, a): return struct.unpack_from('<H', self.b, a - BASE)[0]
    def put(self, a, data): self.b[a - BASE:a - BASE + len(data)] = data
    def w16(self, a, v): struct.pack_into('<H', self.b, a - BASE, v)


def from_gbs(path):
    g = open(path, 'rb').read(); load = struct.unpack('<H', g[6:8])[0]
    img = bytearray(0x8000); d = g[0x70:]
    img[load:load + min(len(d), 0x8000 - load)] = d[:0x8000 - load]
    return Bank(img[0x4000:]), g


def header(bank, set_table, s=0):
    h = bank.u16(set_table + 2 * s)
    assert bank.b[h - BASE:h - BASE + 3] == b'GHX', hex(h)
    return dict(addr=h, songs=bank.u8(h + 3), rows=bank.u8(h + 4), unk=bank.u8(h + 5),
                pattab=bank.u16(h + 6), instab=bank.u16(h + 8), songtab=bank.u16(h + 10))


def parse_row(bank, a):
    e = bank.u8(a); n = 1; ins = fx = None
    if e & 0x40: ins = bank.u8(a + n); n += 1
    if e & 0x80: fx = bank.u8(a + n); n += 1
    return (e & 0x3F, ins, fx), n


def parse_pattern(bank, a, rows):
    out = []
    for _ in range(rows):
        r, n = parse_row(bank, a); out.append(r); a += n
    return out, a


def parse_set(bank, set_table, s=0):
    h = header(bank, set_table, s); songs = []
    for i in range(h['songs']):
        e = h['songtab'] + 6 * i
        start, loop = (bank.u8(e), bank.u16(e + 1)), (bank.u8(e + 3), bank.u16(e + 4))
        def steps(cnt, p):
            return [tuple(bank.u8(p + 7 * k + j) for j in range(7)) for k in range(cnt + 1)]
        songs.append(dict(start=steps(*start), loop=steps(*loop), start_ptr=start[1], loop_ptr=loop[1]))
    npat = max(max(st[0], st[2], st[4], st[6]) for sg in songs for st in sg['start'] + sg['loop']) + 1
    pats = []; ends = []
    for k in range(npat):
        p = bank.u16(h['pattab'] + 2 * k); rows, end = parse_pattern(bank, p, h['rows']); pats.append(rows); ends.append((p, end))
    ninst = (min(bank.u16(h['instab'] + 2 * k) for k in range(1)) - h['instab']) // 2
    inst = [bank.u16(h['instab'] + 2 * k) for k in range(ninst)]
    h.update(songs=songs, patterns=pats, pattern_spans=ends, inst_ptrs=inst)
    return h


def encode_row(note, ins=None, fx=None):
    e = note & 0x3F
    out = bytearray([0])
    if ins is not None: e |= 0x40; out.append(ins)
    if fx is not None: e |= 0x80; out.append(fx)
    out[0] = e
    return bytes(out)


def encode_pattern(rows):
    return b''.join(encode_row(*r) for r in rows)


class Alloc:
    """first-fit allocator over free [lo, hi) ranges of the bank"""
    def __init__(self, ranges): self.free = sorted([list(r) for r in ranges])
    def take(self, n):
        for r in self.free:
            if r[1] - r[0] >= n:
                a = r[0]; r[0] += n; return a
        raise MemoryError(f'no room for {n} bytes (free {[(hex(a), b - a) for a, b in self.free]})')
    def room(self): return sum(b - a for a, b in self.free)


def write_set(bank, alloc, set_table, songs, patterns, inst_ptrs, rows, new_insts=()):
    """songs: [dict(start=[7-tuples], loop=[7-tuples])]; patterns: [row lists]; inst_ptrs: existing
    instrument record addresses (index 1 = inst_ptrs[0]); new_insts: bytes records appended after them.
    Returns the header address."""
    pat_addr = []; cache = {}
    for rws in patterns:
        data = encode_pattern(rws)
        if data not in cache:
            a = alloc.take(len(data)); bank.put(a, data); cache[data] = a
        pat_addr.append(cache[data])
    ins = list(inst_ptrs)
    for rec in new_insts:
        a = alloc.take(len(rec)); bank.put(a, rec); ins.append(a)
    pattab = alloc.take(2 * len(pat_addr))
    for k, a in enumerate(pat_addr): bank.w16(pattab + 2 * k, a)
    instab = alloc.take(2 * len(ins))
    for k, a in enumerate(ins): bank.w16(instab + 2 * k, a)
    seq_ptr = []
    for sg in songs:
        ptrs = []
        for part in ('start', 'loop'):
            st = sg[part]
            if part == 'loop' and sg.get('loop_is_start_tail') is not None:
                ptrs.append((len(st) - 1, None, sg['loop_is_start_tail'])); continue
            a = alloc.take(7 * len(st))
            for k, step in enumerate(st): bank.put(a + 7 * k, bytes(step))
            ptrs.append((len(st) - 1, a, None))
        if ptrs[1][1] is None:                     # loop points into the start list
            ptrs[1] = (ptrs[1][0], ptrs[0][1] + 7 * ptrs[1][2], None)
        seq_ptr.append(ptrs)
    hdr = alloc.take(12 + 6 * len(songs))
    songtab = hdr + 12
    bank.put(hdr, b'GHX' + bytes([len(songs), rows, 0]) + struct.pack('<HHH', pattab, instab, songtab))
    for i, ((c0, a0, _), (c1, a1, _)) in enumerate(seq_ptr):
        bank.put(songtab + 6 * i, bytes([c0]) + struct.pack('<H', a0) + bytes([c1]) + struct.pack('<H', a1))
    bank.w16(set_table, hdr)
    return hdr


STUB_LOAD = 0x3F00


def build_gbs(path, banks, song_map, title='', author='', copyright='', sp=0xCFFE):
    """banks: list of Bank (bank 1, 2, ...); song_map: [(bank number, local song)] in GBS order.
    A stub in bank 0 selects the bank and calls the driver's init (C = 0: set 0)."""
    n = len(song_map)
    tab = STUB_LOAD + 0x40
    stub = bytes([0x5F, 0x16, 0x00, 0x21, tab & 0xFF, tab >> 8, 0x19, 0x19,   # ld e,a; ld d,0; ld hl,tab; add hl,de x2
                  0x2A, 0xEA, 0x00, 0x20,                                    # ld a,[hl+]; ld [$2000],a
                  0x7E, 0xF5, 0x0E, 0x00, 0xCD, 0x06, 0x40,                  # ld a,[hl]; push af; ld c,0; call $4006
                  0xF1, 0x0E, 0x00, 0xC3, 0x00, 0x40])                       # pop af; ld c,0; jp $4000
    img = bytearray(0x4000 * (len(banks) + 1))
    img[STUB_LOAD:STUB_LOAD + len(stub)] = stub
    for i, (bk, ls) in enumerate(song_map): img[tab + 2 * i] = bk; img[tab + 2 * i + 1] = ls
    for k, bk in enumerate(banks): img[0x4000 * (k + 1):0x4000 * (k + 2)] = bk.b
    data = bytes(img[STUB_LOAD:])
    while data.endswith(b'\0' * 16) and len(data) > 0x100: data = data[:-16]
    t = lambda s: s.encode('latin-1')[:32].ljust(32, b'\0')
    hdr = b'GBS' + bytes([1, n, 1]) + struct.pack('<HHHH', STUB_LOAD, STUB_LOAD, 0x4003, sp) + bytes([0, 0]) + t(title) + t(author) + t(copyright)
    open(path, 'wb').write(hdr + data)

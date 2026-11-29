"""GAX 3 song reader (layout from GaXM / BinarySerializer.Audio.GBA, byvar; loveemu's notes)."""
import struct, zlib, glob, os

ROM = 0x08000000
u8 = lambda b, o: b[o]
u16 = lambda b, o: struct.unpack_from('<H', b, o)[0]
s16 = lambda b, o: struct.unpack_from('<h', b, o)[0]
u32 = lambda b, o: struct.unpack_from('<I', b, o)[0]


def load_lib(path):
    b = open(path, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12])
    d = zlib.decompress(b[16 + rl:16 + rl + pl])
    off, n = u32(d, 4) & 0x1FFFFFF, u32(d, 8)
    rom = bytearray(max(off + n, 0)); rom[off:off + n] = d[12:12 + n]
    return bytes(rom)


def header(rom, addr):
    o = addr - ROM
    h = dict(addr=addr, channels=u16(rom, o), rows=u16(rom, o + 2), patterns=u16(rom, o + 4), loop=u16(rom, o + 6),
             volume=u16(rom, o + 8), seq=u32(rom, o + 0xC), instruments=u32(rom, o + 0x10), samples=u32(rom, o + 0x14),
             rate=u16(rom, o + 0x18), fxrate=u16(rom, o + 0x1A), fxslots=rom[o + 0x1C])
    h['chan_ptrs'] = [u32(rom, o + 0x20 + 4 * c) for c in range(h['channels'])]
    return h


def pattern(rom, seq, off, nrows):
    """decode one pattern: list of (row, kind, note, instr, fx, param)."""
    p = seq - ROM + off
    if rom[p]: return None, p + 1           # empty-track flag
    p += 1; row = 0; out = []
    while row < nrows:
        f = rom[p]; p += 1
        if f == 0x80: row += 1
        elif f == 0xFF: row += rom[p]; p += 1
        elif f == 0xFA: out.append((row, 'fx', None, None, rom[p], rom[p + 1])); p += 2; row += 1
        elif f & 0x80: out.append((row, 'note', f & 0x7F, rom[p], 0, 0)); p += 1; row += 1
        else: out.append((row, 'note', f, rom[p], rom[p + 1], rom[p + 2])); p += 3; row += 1
    return out, p


def song(rom, addr):
    h = header(rom, addr)
    chans = []
    for cp in h['chan_ptrs']:
        pats = []
        for i in range(h['patterns']):
            o = cp - ROM + 4 * i
            off, tr = u16(rom, o), struct.unpack_from('<b', rom, o + 2)[0]
            rows, end = pattern(rom, h['seq'], off, h['rows'])
            pats.append(dict(off=off, transpose=tr, rows=rows, end=end))
        chans.append(pats)
    h['chans'] = chans
    used = sorted({r[3] for c in chans for p in c if p['rows'] for r in p['rows'] if r[1] == 'note' and r[3]})
    h['used_instruments'] = used
    return h


def instrument(rom, iset, idx):
    ip = u32(rom, iset - ROM + 4 * idx)
    if not (ROM <= ip < ROM + len(rom)): return None
    o = ip - ROM
    ins = dict(addr=ip, b0=rom[o], sidx=list(rom[o + 1:o + 5]), vib=(rom[o + 8], rom[o + 9], rom[o + 10]),
               env=u32(rom, o + 0xC), rowspeed=rom[o + 0x10], nrows=rom[o + 0x11], rowsptr=u32(rom, o + 0x14))
    rows = []
    for r in range(ins['nrows']):
        q = ins['rowsptr'] - ROM + 8 * r
        e1, e2 = u16(rom, q + 4), u16(rom, q + 6)
        rows.append(dict(rel=struct.unpack_from('<b', rom, q)[0], fixed=rom[q + 1], smp=rom[q + 2], b3=rom[q + 3],
                         fx=[(e1 >> 8, e1 & 0xFF), (e2 >> 8, e2 & 0xFF)]))
    ins['rows'] = rows
    ns = max([r['smp'] for r in rows] + [1])
    smps = []
    for k in range(ns):
        q = o + 0x18 + 0x18 * k
        smps.append(dict(pitch=s16(rom, q), b2=rom[q + 2], bidir=rom[q + 3], start=u32(rom, q + 4),
                         loop_start=u32(rom, q + 8), loop_end=u32(rom, q + 12), i10=u32(rom, q + 16),
                         u14=u16(rom, q + 20), u16=u16(rom, q + 22)))
    ins['samples'] = smps
    e = ins['env'] - ROM
    if 0 <= e < len(rom):
        npts = rom[e]
        ins['envelope'] = dict(n=npts, sustain=rom[e + 1], loop=(rom[e + 2], rom[e + 3]),
                               points=[(u16(rom, e + 4 + 8 * k), rom[e + 4 + 8 * k + 4]) for k in range(npts)])
    return ins


def sample_data(rom, sset, idx):
    o = sset - ROM + 8 * idx
    p, n = u32(rom, o), u32(rom, o + 4)
    if not (ROM <= p < ROM + len(rom)) or n > 0x200000: return None
    return rom[p - ROM:p - ROM + n]


def scan_headers(rom):
    """lenient GAX 3 song header scan (works on trimmed GSF libs)."""
    isr = lambda p: ROM <= p < ROM + len(rom)
    out = []
    for o in range(0, len(rom) - 0x40, 4):
        nch = u16(rom, o)
        if not 1 <= nch <= 32 or rom[o + 0x1E] or rom[o + 0x1F]: continue
        rows, pats = u16(rom, o + 2), u16(rom, o + 4)
        if not (1 <= rows < 0x200 and 1 <= pats < 0x100): continue
        if not all(isr(u32(rom, o + k)) for k in (0xC, 0x10, 0x14)): continue
        cps = [u32(rom, o + 0x20 + 4 * c) for c in range(nch)]
        if not all(isr(p) and p % 4 == 0 for p in cps): continue
        rate = u16(rom, o + 0x18)
        if rate not in (5735, 9079, 10513, 11469, 13380, 15769, 18158, 21025, 26760, 31537, 36316, 40138, 42049, 0xFFFF, 0): continue
        out.append(ROM + o)
    return out

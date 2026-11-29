"""Reader for early GAX (v1/v2 handler-based) songs, as used by Iridion 3D.

Layout (after BinarySerializer.Audio.GBA, byvar): a song is a u32 item count followed by pointers to
sound handlers (init, unk, play, children count, children pointer, flags, data pointer). Item 0 lists
the channel handlers in channel order, item 1's data is the song info, each channel handler's data is
its pattern table ({u16 offset, s8 transpose, u8} per pattern). Pattern rows are coded as in GAX 3.
"""
import struct, glob, zlib
import gax3
R = 0x08000000


class Rom:
    def __init__(self, lib):
        self.b = gax3.load_lib(lib)
    def u8(self, a): return self.b[a - R]
    def s8(self, a): return struct.unpack_from('<b', self.b, a - R)[0]
    def u16(self, a): return struct.unpack_from('<H', self.b, a - R)[0]
    def s16(self, a): return struct.unpack_from('<h', self.b, a - R)[0]
    def u32(self, a): return struct.unpack_from('<I', self.b, a - R)[0]
    def ok(self, a): return R <= a < R + len(self.b)


def handler(rom, h):
    f = [rom.u32(h + 4 * i) for i in range(7)]
    return dict(addr=h, init=f[0], unk=f[1], play=f[2], nchild=f[3], children=f[4], flags=f[5], data=f[6])


def instrument(rom, iset, idx):
    ip = rom.u32(iset + 4 * idx)
    if not rom.ok(ip): return None
    o = ip
    ins = dict(addr=ip, b0=rom.u8(o), sidx=[rom.u8(o + 1 + k) for k in range(4)],
               vib=(rom.u8(o + 8), rom.u8(o + 9), rom.u8(o + 10)))
    smps = []
    for k in range(4):
        q = o + 12 + 28 * k
        smps.append(dict(b2=rom.u8(q), bidir=rom.u8(q + 1), start=rom.u32(q + 4), loop_start=rom.u32(q + 8),
                         loop_end=rom.u32(q + 12), i10=rom.u32(q + 16), u14=rom.u32(q + 20), u16=rom.u16(q + 24), pitch=rom.s16(q + 26)))
    ins['samples'] = smps
    q = o + 12 + 28 * 4
    ins['env'] = rom.u32(q); ins['unk_ptr'] = rom.u32(q + 4)
    ins['rowspeed'] = rom.u8(q + 8); ins['nrows'] = rom.u8(q + 9); ins['rowsptr'] = rom.u32(q + 12)
    rows = []
    for r in range(ins['nrows']):
        p = ins['rowsptr'] + 8 * r
        e1, e2 = rom.u16(p + 4), rom.u16(p + 6)
        rows.append(dict(rel=rom.s8(p), fixed=rom.u8(p + 1), smp=rom.u8(p + 2), b3=rom.u8(p + 3),
                         fx=[(e1 >> 8, e1 & 0xFF), (e2 >> 8, e2 & 0xFF)]))
    ins['rows'] = rows
    e = ins['env']
    if rom.ok(e):
        n = rom.u8(e)
        ins['envelope'] = dict(n=n, sustain=rom.u8(e + 1), loop=(rom.u8(e + 2), rom.u8(e + 3)),
                               points=[(rom.u16(e + 4 + 8 * k), rom.s16(e + 6 + 8 * k), rom.u8(e + 8 + 8 * k)) for k in range(n)])
    return ins


def song(rom, p):
    n = rom.u32(p); items = [rom.u32(p + 4 + 4 * i) for i in range(n)]
    top = handler(rom, items[0]); info_h = handler(rom, items[1])
    i = info_h['data']
    info = dict(rows=rom.u16(i + 2), patterns=rom.u16(i + 4), loop=rom.u16(i + 6), seq=rom.u32(i + 8),
                instruments=rom.u32(i + 12), samples=rom.u32(i + 16), u0=rom.u16(i))
    chans = []
    for c in range(top['nchild']):
        ch = handler(rom, rom.u32(top['children'] + 4 * c))
        pats = []
        for k in range(info['patterns']):
            q = ch['data'] + 4 * k
            off, tr = rom.u16(q), rom.s8(q + 2)
            rows, end = gax3.pattern(rom.b, info['seq'], off, info['rows'])
            pats.append(dict(off=off, transpose=tr, rows=rows, end=end))
        chans.append(pats)
    info['chans'] = chans
    used = sorted({r[3] for c in chans for pt in c if pt['rows'] for r in pt['rows'] if r[1] == 'note' and r[3]})
    info['used_instruments'] = used
    info['inst'] = {u: instrument(rom, info['instruments'], u) for u in used}
    return info


def song_pointers(setdir):
    """song header pointers from JoshW's minigsfs (they write it at 0x08004190)"""
    out = []
    for f in sorted(glob.glob(glob.escape(setdir) + '/*.minigsf')):
        b = open(f, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12]); x = zlib.decompress(b[16 + rl:16 + rl + pl])
        out.append((f.split('/')[-1][:-8], struct.unpack('<I', x[12:16])[0]))
    return out


def timeline(s, start_speed=6, max_passes=2):
    """Expand a song into rows: [(pattern, row, frame, speed)], following speed (F), alternating
    speed (7xy) and pattern break (D) effects; plays the order once, then the loop part again
    (max_passes - 1 times). Returns rows, per-channel events and the loop start row index."""
    R = s['rows']; P = s['patterns']; chans = s['chans']
    cells = []
    for c, pats in enumerate(chans):
        d = {}
        for p, pt in enumerate(pats):
            for r in pt['rows'] or []:
                d[(p, r[0])] = (r, pt['transpose'])
        cells.append(d)
    speed = start_speed; alt = None; frame = 0; rows = []; events = [[] for _ in chans]
    order = list(range(P)) + [p for _ in range(max_passes - 1) for p in range(s['loop'], P)]
    loop_row = None; k = 0; start_row_in_next = 0
    for oi, p in enumerate(order):
        if oi == P and loop_row is None: loop_row = len(rows)
        r = start_row_in_next; start_row_in_next = 0
        while r < R:
            brk = None
            for c in range(len(chans)):
                cell = cells[c].get((p, r))
                if not cell: continue
                (row, tr) = cell
                fx, par = row[4], row[5]
                if fx == 15 and par: speed = par; alt = None
                elif fx == 7 and par: alt = [par >> 4, par & 15]; speed = alt[0]
                elif fx == 13: brk = par
            rows.append((p, r, frame, speed))
            for c in range(len(chans)):
                cell = cells[c].get((p, r))
                if cell and cell[0][1] == 'note':
                    row, tr = cell
                    events[c].append(dict(i=len(rows) - 1, frame=frame, note=row[2], tr=tr, ins=row[3], fx=row[4], par=row[5]))
                elif cell and cell[0][1] == 'fx':
                    events[c].append(dict(i=len(rows) - 1, frame=frame, note=None, tr=cell[1], ins=None, fx=cell[0][4], par=cell[0][5]))
            frame += speed
            if alt: alt = alt[::-1]; speed = alt[0]
            r += 1
            if brk is not None: start_row_in_next = brk; break
    return rows, events, loop_row

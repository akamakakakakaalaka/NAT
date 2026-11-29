"""GAX 3 song writer and GSF host (songs play on a game's own GAX engine).

Pattern rows (GAX 3): 0x80 rest | 0xFF n rest n rows | 0xFA fx param | 0x80|note instr | note instr fx param.
A pattern starts with a flag byte (1 = empty pattern). Note 1 = note off.
"""
import struct, zlib, os

ROM = 0x08000000
HEADER_SIZE = 0xC8      # GAX 3 song header: 0x20 bytes of fields, 32 channel pointers, 0x28 reserved bytes


def encode_pattern(cells, nrows):
    """cells: {row: (note, instr, fx, param)}; note None = effect only."""
    if not cells: return b'\x01'
    out = bytearray(b'\x00'); r = 0
    while r < nrows:
        c = cells.get(r)
        if c is None:
            n = 1
            while r + n < nrows and (r + n) not in cells and n < 255: n += 1
            out += b'\x80' if n == 1 else bytes([0xFF, n]); r += n; continue
        note, ins, fx, par = c
        if note is None: out += bytes([0xFA, fx, par])
        elif fx: out += bytes([note & 0x7F, ins, fx, par])
        else: out += bytes([0x80 | note, ins])
        r += 1
    return bytes(out)


class Song:
    def __init__(self, nch, rows_per_pattern):
        self.nch = nch; self.R = rows_per_pattern
        self.cells = [dict() for _ in range(nch)]     # absolute row -> (note, instr, fx, param)
        self.length = 0

    def put(self, ch, row, note=None, instr=0, fx=0, param=0):
        old = self.cells[ch].get(row)
        if old and note is None and old[0] is not None:          # add an effect to an existing note
            self.cells[ch][row] = (old[0], old[1], fx, param); return
        self.cells[ch][row] = (note, instr, fx, param)
        self.length = max(self.length, row + 1)

    def build(self, base, instruments, samples, rate=15769, volume=0x100, loop_pattern=0, fxslots=0):
        """data block at address `base`, laid out as the games store it: sequence data, then the
        pattern tables, then the song header (the engine expects the header after its data).
        Returns (bytes, header address)."""
        npat = (self.length + self.R - 1) // self.R
        seq = bytearray(); cache = {}; offs = []
        for ch in range(self.nch):
            row = []
            for p in range(npat):
                cells = {r - p * self.R: v for r, v in self.cells[ch].items() if p * self.R <= r < (p + 1) * self.R}
                data = encode_pattern(cells, self.R)
                if data not in cache: cache[data] = len(seq); seq += data
                row.append(cache[data])
            offs.append(row)
        seq += bytes(-len(seq) % 4)
        tab_base = base + len(seq)
        tables = b''.join(struct.pack('<HbB', o, 0, 0) for row in offs for o in row)
        hdr_addr = tab_base + len(tables)
        hdr = struct.pack('<HHHHHHIIIHHBBH', self.nch, self.R, npat, loop_pattern, volume, 0,
                          base, instruments, samples, rate, 0, fxslots, 0, 0)
        hdr += b''.join(struct.pack('<I', tab_base + 4 * npat * ch) for ch in range(self.nch))
        hdr += bytes(HEADER_SIZE - len(hdr))     # the engine reads past the channel pointers: zero-fill like the games
        blob = bytes(seq) + tables + hdr
        blob += bytes(-len(blob) % 4)
        return blob, hdr_addr


def psf(path, offset, data, tags):
    prog = zlib.compress(struct.pack('<III', ROM, offset, len(data)) + bytes(data), 9)
    tag = ('[TAG]' + ''.join(f'{k}={v}\n' for k, v in tags.items())).encode('utf-8')
    with open(path, 'wb') as f:
        f.write(b'PSF\x22' + struct.pack('<III', 0, len(prog), zlib.crc32(prog)) + prog + tag)


HOSTS = {   # game-patched JoshW libs: a minigsf writes the song header address at `param`
    'BfBB': dict(lib='AGB-BSQE-USA.gsflib', param=0x08024B48),
    'Movie': dict(lib='AGB-BSNE-USA.gsflib', param=0x08000390),
}

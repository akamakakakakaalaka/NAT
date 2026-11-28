"""Write songs for the 2001 Natsume GBC driver into a host GBS (Medarot 5 by default).

The host image is extended downwards (a lower load address) to make room for song headers in
bank 0, and upwards with new ROM banks for track data. Song table entries of the host are pointed
at the new headers; GBS song k plays table entry k+1 (the host's init adds 3, the table is 1-based).

Header: u8 channel flags (0x80 >> channel; 0 sq1, 1 sq2, 2 wave, 3 noise), u8 priority, u8 bank,
then a u16 pointer per channel. Track data for one song must sit in one bank (0x4000-0x7FFF).
"""
import struct

HOST = dict(song_table=0x4DCC, kit=0x4CEE, kit_slots=29, waves=0x4C48)


class GBS:
    def __init__(self, path, head_room=0x600):
        b = open(path, 'rb').read()
        self.hdr = bytearray(b[:0x70])
        self.load = struct.unpack('<H', b[6:8])[0]
        self.base = self.load - head_room                     # new load address
        assert self.base >= 0x400
        self.img = bytearray(self.load) + bytearray(b[0x70:])  # image indexed by bank-0 address / bank*0x4000
        while len(self.img) % 0x4000: self.img.append(0)
        self.low = self.base                                    # next free byte in bank 0 below the host code
        self.banks = []                                         # new banks: [bytearray]
    # bank-0 data (headers, kit scripts, waves: always mapped)
    def add_low(self, blob):
        a = self.low
        assert a + len(blob) <= self.load, 'bank-0 room exhausted'
        self.img[a:a + len(blob)] = blob; self.low += len(blob)
        return a
    def new_bank(self):
        self.banks.append(bytearray())
        return len(self.img) // 0x4000 + len(self.banks) - 1
    def bank_room(self):
        return 0x4000 - len(self.banks[-1])
    def add_bank(self, blob):
        bk = self.banks[-1]
        a = 0x4000 + len(bk); bk.extend(blob)
        assert len(bk) <= 0x4000
        return a
    def r16(self, a, bank=1):
        o = a if a < 0x4000 else bank * 0x4000 + a - 0x4000
        return self.img[o] | self.img[o + 1] << 8
    def w16(self, a, v, bank=1):
        o = a if a < 0x4000 else bank * 0x4000 + a - 0x4000
        self.img[o:o + 2] = struct.pack('<H', v)
    def set_song(self, k, header_addr):
        """GBS song k (1-based) -> header."""
        self.w16(HOST['song_table'] + 2 * (k + 1), header_addr)
    def kit_ptr(self, i): return self.r16(HOST['kit'] + 2 * i)
    def set_kit(self, i, addr): self.w16(HOST['kit'] + 2 * i, addr)
    def write(self, path, n_songs, title, author, copyright):
        img = bytes(self.img[self.base:]) + b''.join(bytes(b) + bytes(0x4000 - len(b)) for b in self.banks)
        h = bytearray(self.hdr)
        h[4] = n_songs; h[5] = 1
        h[6:8] = struct.pack('<H', self.base)
        for o, s in ((0x10, title), (0x30, author), (0x50, copyright)):
            e = s.encode('latin1', 'replace')[:31]; h[o:o + 32] = e + bytes(32 - len(e))
        open(path, 'wb').write(bytes(h) + img)


def header(flags_ch, prio, bank, ptrs):
    fl = 0
    for c in flags_ch: fl |= 0x80 >> c
    return bytes([fl, prio, bank]) + b''.join(struct.pack('<H', p) for p in ptrs)

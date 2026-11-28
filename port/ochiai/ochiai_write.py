"""Encoder for Ochiai driver tracks and songs (see ochiai_seq.py for the format).

A track is built from events; lengths are given in ticks (384 = whole note) and are split into
the driver's note lengths (384/LEN[i]), joined with D4 ties for notes and with extra rests for rests.
"""
import struct
from ochiai_seq import LEN

TICKS = [384 // x for x in LEN]               # 384 192 128 96 64 48 32 24 16 12 8 6 3
DOT = {t * 3 // 2: i for i, t in enumerate(TICKS) if t % 2 == 0}   # dotted lengths -> index


PIECES = sorted([(L, i, False) for i, L in enumerate(TICKS)] + [(L3, i, True) for L3, i in DOT.items()], reverse=True)
_BEST = {0: []}


def _exact(t):
    """fewest pieces summing exactly to t (t < 768), or None."""
    if t in _BEST: return _BEST[t]
    best = None
    for L, i, dot in PIECES:
        if L <= t:
            r = _exact(t - L)
            if r is not None and (best is None or len(r) + 1 < len(best)): best = [(i, dot)] + r
    _BEST[t] = best
    return best


def split_ticks(t):
    """[(index, dotted)] whose lengths sum exactly to t: whole notes, then the fewest pieces for the
    rest. Any multiple of 3 ticks is exact; other remainders are rounded down to a multiple of 3."""
    out = []
    while t >= 768:
        out.append((0, False)); t -= 384
    t -= t % 3
    r = _exact(t)
    while r is None:            # not reachable for multiples of 3; kept as a guard
        t -= 3; r = _exact(t)
    return out + r


class Track:
    def __init__(self):
        self.b = bytearray()
        self.oct = None

    def cmd(self, *bs):
        self.b += bytes(x & 0xFF for x in bs)
        return self

    def octave(self, o):
        assert 0 <= o <= 6
        if self.oct is None or abs(o - self.oct) > 1: self.cmd(0x4F, o)
        elif o == self.oct + 1: self.cmd(0x6F)
        elif o == self.oct - 1: self.cmd(0x7E)
        self.oct = o

    def note(self, key, ticks, slur=False):
        """key: octave*12 + pitch class (driver note index)."""
        o, pc = divmod(key, 12)
        self.octave(o)
        parts = split_ticks(ticks)
        if not parts: return
        for k, (i, dot) in enumerate(parts):
            if k: self.cmd(0xD4)                    # tie to the same pitch
            self.cmd(i << 4 | pc)
            if dot: self.cmd(0xD1)
        if slur: self.cmd(0xD4)

    def rest(self, ticks):
        for i, dot in split_ticks(ticks):
            self.cmd(i << 4 | 0xD)
            if dot: self.cmd(0xD1)

    def loop_point(self): self.cmd(0xBF); self.oct = None
    def end(self): self.cmd(0xFF)


def song(tracks):
    """6 track byte strings -> song blob [u16 size][6 x u16 offset][data]."""
    assert len(tracks) == 6
    offs, data = [], b''
    for t in tracks:
        offs.append(14 + len(data)); data += bytes(t)
    blob = struct.pack('<7H', 14 + len(data), *offs) + data
    if len(blob) % 2:
        blob += b'\xFF'
        blob = struct.pack('<H', len(blob)) + blob[2:]
    return blob

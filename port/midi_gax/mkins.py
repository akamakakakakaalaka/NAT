"""Build GAX 3 instruments from scratch (one sample slot, one row).

Measured on Herbie's GAX 3.05A engine:
  sounding MIDI pitch = note + row rel + slot pitch / 32 + 12 log2(cycles per sample) + 68
  samples are unsigned 8-bit (0x80 = silence); row rel 0 is silent; note + rel is clamped above 97. Loop end is exclusive; byte 3 = 1 loops ping-pong.
  Envelope levels are linear amplitude (0..255), points (frame, slope 8.8, level); a note-off before the
  sustain point is reached is ignored until it is reached; with no sustain point a note-off cuts.
  Effects: 1xx/2xx slide pitch xx/32 semitone per tick (every tick of the row), 3xx tone portamento,
  Axx/Bxx raise/lower volume xx per tick, Cxx set volume (one note), Fxx row length in frames (this row on).
"""
import struct, math
def env_bytes(points, sustain=255, loop=(255, 255)):
    """points: [(frame, level 0..255)]; slopes are 8.8 per frame, stored with each point"""
    out = bytearray([len(points), sustain, loop[0], loop[1]])
    pf, pl = None, None
    for f, l in points:
        sl = 0 if pf is None or f == pf else int(round((l - pl) * 256 / (f - pf)))
        out += struct.pack('<HhBBBB', f, max(-32768, min(32767, sl)), l, 0, 0, 0)
        pf, pl = f, l
    return bytes(out)
def ins_raw(pitch=0, loop=None, start=0, vib=(0, 0, 0), b2=0, pingpong=False):
    """pitch: 1/32 semitone; loop: (ls, le) sample offsets (le exclusive) or None; byte 3 = 1 is ping-pong"""
    raw = bytearray(0x30)
    raw[0x8:0xB] = bytes(vib); raw[0x10] = 1; raw[0x11] = 1
    ls, le = loop if loop else (0, 0)
    struct.pack_into('<hBBIII', raw, 0x18, int(round(pitch)), b2, 1 if (loop and pingpong) else 0, start, ls, le)
    return raw
def rows_raw(rel=0, fixed=0, fx=((0, 0), (0, 0))):
    return struct.pack('<bBBBHH', rel, fixed, 1, 0, (fx[0][0] << 8) | fx[0][1], (fx[1][0] << 8) | fx[1][1])
def to8(x):
    import numpy as np
    return (np.clip(np.round(np.asarray(x) * 127), -128, 127) + 128).astype(np.uint8).tobytes()   # GAX samples are unsigned 8-bit

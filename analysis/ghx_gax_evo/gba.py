"""GB sound-register writes -> GBA sound-register writes, and the --inject stream for tools/gsf2wav."""
import struct

MAP = {0x10: 0x60, 0x11: 0x62, 0x12: 0x63, 0x13: 0x64, 0x14: 0x65,
       0x16: 0x68, 0x17: 0x69, 0x18: 0x6C, 0x19: 0x6D,
       0x1A: 0x70, 0x1B: 0x72, 0x1C: 0x73, 0x1D: 0x74, 0x1E: 0x75,
       0x20: 0x78, 0x21: 0x79, 0x22: 0x7C, 0x23: 0x7D,
       0x24: 0x80, 0x25: 0x81, 0x26: 0x84}
MAP.update({0x30 + i: 0x90 + i for i in range(16)})


def port(writes):
    """a GB driver's writes as a straight ARM port writes them on the GBA. The only change needed:
    the wave RAM the CPU sees is the bank NOT selected for playback, so 'NR30 off, write, NR30 on'
    becomes 'select bank 1 (CPU sees bank 0), write, enable bank 0'."""
    out = []
    for r, v in writes:
        if r == 0x26:
            if v & 0x80: out.append((0x84, 0x80))
            continue
        a = MAP.get(r)
        if a is None: continue
        if r == 0x1A: v = 0x80 if v & 0x80 else 0x40
        out.append((a, v))
    return out


def stream(frames, path, start=0):
    """frames: list (one entry per video frame) of [(gba_offset, value)] -> --inject file"""
    with open(path, 'wb') as f:
        for k, w in enumerate(frames):
            for a, v in w: f.write(struct.pack('<IBB', start + k, a, v & 0xFF))

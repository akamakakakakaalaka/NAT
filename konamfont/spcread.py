"""Reads what spcinst writes, and decodes BRR samples the way the SNES sound chip does."""
import struct
import numpy as np
AT = (.008, .02, .045, .09, .18, .36, .72, 1.4, 2.8)
NOTE = np.dtype(dict(names=['t', 'held', 'voice', 'pitch0', 'pitch', 'sample', 'adsr1', 'adsr2', 'gain', 'flags', 'noise', 'src', 'vol', 'lev'],
                     formats=['<f4', '<f4', '<u2', '<u2', '<u2', '<u2', 'u1', 'u1', 'u1', 'u1', 'u1', 'u1', '<u2', ('<f4', 9)],
                     offsets=[0, 4, 8, 10, 12, 14, 16, 17, 18, 19, 20, 21, 22, 24], itemsize=60))


def read(path):
    """([notes per song], [BRR sample: (bytes of the first pass, loop offset in bytes or -1, all bytes)])"""
    b = open(path, 'rb').read(); m, songs, n, sz = struct.unpack_from('<4I', b); assert m == 0x31495053 and sz == NOTE.itemsize, sz; o = 16; S = []; B = []
    for _ in range(songs): k = struct.unpack_from('<I', b, o)[0]; o += 4; S.append(np.frombuffer(b, NOTE, k, o)); o += k * sz
    for _ in range(n):
        k = struct.unpack_from('<I', b, o)[0]; o += 4; at, first = struct.unpack_from('<iI', b, o); B.append((first, at, b[o + 8:o + k])); o += k
    return S, B


def brr(data, p1=0, p2=0):
    """BRR blocks -> int16 samples (kept in 15 bits like the chip, doubled), and the filter state after them"""
    out = np.zeros(len(data) // 9 * 16, np.int32); k = 0
    for i in range(0, len(data) - 8, 9):
        h = data[i]; sh = h >> 4; f = h >> 2 & 3
        for j in range(1, 9):
            for nib in (data[i + j] >> 4, data[i + j] & 15):
                s = nib - 16 if nib > 7 else nib
                s = (s << sh) >> 1 if sh <= 12 else (-2048 if s < 0 else 0)
                if f == 1: s += p1 + (-p1 >> 4)
                elif f == 2: s += p1 * 2 + (-(p1 * 3) >> 5) - p2 + (p2 >> 4)
                elif f == 3: s += p1 * 2 + (-(p1 * 13) >> 6) - p2 + (p2 * 3 >> 4)
                s = max(-32768, min(32767, s)); s = ((s * 2 + 32768) & 65535) - 32768 >> 1
                p2, p1 = p1, s; out[k] = s; k += 1
    return out * 2, p1, p2


def pcm(smp):
    """(int16 samples, loop start or None). The loop is the game's own: same start, same length. The filters run on over the
    loop, so the second round can differ from the first; what the chip then repeats is kept."""
    first, at, d = smp; x, p1, p2 = brr(d[:first])
    if at < 0: return x.astype(np.int16), None
    body = d[at:first] if at < first else d[first:]; y, q1, q2 = brr(body, p1, p2)
    if at < first and np.abs(y - x[at // 9 * 16:]).max() <= 256: return x.astype(np.int16), at // 9 * 16
    for _ in range(12):                                                # until a round repeats itself
        z, q1, q2 = brr(body, q1, q2)
        if np.abs(z - y).max() <= 256: break
        x = np.concatenate([x, y]); y = z
    return np.concatenate([x, y]).astype(np.int16), len(x)

"""bank.py: the music bank ("SNX3") of a ROM with the Sonix sound driver (Sonix Audio Tools, 1.096 to 1.16), and its songs as notes
Bank, offsets from its start:
  +8 drum maps, +C end of the recordings, +14 instruments, +18 first recording's record (always 1C)
  recording, 16 bytes: length, loop length, flags (20 loops, 10 ignores note-offs, 0-3 priority), choke (1 cuts the channel's other notes, 3 releases them, 2 leaves them), speed in Hz at key 60, place. Unsigned 8-bit
  instrument, 16 bytes: kind (1 drum map, 2 starts later in the recording the harder the note), key range of the map, recording (4), step of that start per velocity (6), volume (A), voices a channel may have (B), release speed (C), first entry of the map (E)
  drum map, 3 bytes an entry: key the recording plays at, recording
Songs: a table of places behind the bank; each song names 16 instruments, one a channel, and is then a type 0 MIDI file. The driver reads notes, CC 7, CC 120, CC 121 and tempo; it skips program changes, pitch bends and everything else.
Level of a note: velocity x volume of the instrument x CC 7, no envelope but a release in a straight line. Mono. No use of the GBA's own square, wave and noise channels"""
import struct, re
import numpy as np
u16 = lambda b, a: struct.unpack_from('<H', b, a)[0]
u32 = lambda b, a: struct.unpack_from('<I', b, a)[0]


def find(b):
    for m in re.finditer(b'SNX3', b):
        o = m.start()
        if u32(b, o + 0x18) == 0x1c and u32(b, o + 0x14) < u32(b, o + 8) < u32(b, o + 12) < len(b) - o: return o


def samples(b, o):
    R = []
    for i, a in enumerate(range(o + 0x1c, o + u32(b, o + 0x14), 16)):
        n, ll, fl, ck, hz, at = struct.unpack_from('<IIBBHI', b, a); R.append(dict(i=i, n=n, ll=ll if fl & 32 and 1 < ll <= n else 0, flags=fl, choke=(0, 1, 0, 3)[ck & 3], hz=hz, at=o + at))
    return R


def pcm(b, s): return (np.frombuffer(b[s['at']:s['at'] + s['n']], np.uint8).astype(np.int16) - 128).astype(np.int8)


def instruments(b, o):
    R = []
    for a in range(o + u32(b, o + 0x14), o + u32(b, o + 8), 16):
        k, lo, hi, _, s, st, _, _, v, mx, rel, e = struct.unpack_from('<BBBBHHBBBBHH', b, a); R.append(dict(kind=k, lo=lo, hi=hi, s=s, start=st, vol=v, voices=mx, rel=rel, map=e))
    return R


def hit(b, o, I, key):
    """key, recording an instrument plays for a written key"""
    if I['kind'] & 1 and I['lo'] <= key < I['hi']: a = o + u32(b, o + 8) + 3 * (key - I['lo'] + I['map']); return b[a], u16(b, a + 1)
    return key, I['s']


def songs(b, o):
    t = o + u32(b, o + 12); n = u32(b, t) // 4; return [t + u32(b, t + 4 * i) for i in range(n)]


def song(b, a):
    """-> instruments of the channels, [(seconds, kind, channel, x, y)], length; kinds 'on' 'off' 'cc'"""
    m = b.index(b'MThd', a, a + 64); ch = list(b[m - 16:m]); div = b[m + 12] << 8 | b[m + 13]; p = m + 22; t = 0.; us = 500000; E = []; st = 0
    while True:
        d = 0
        while True:
            x = b[p]; p += 1; d = d << 7 | x & 127
            if x < 128: break
        t += d * us / div / 1e6
        if b[p] >= 128: st = b[p]; p += 1
        k, c = st >> 4, st & 15
        if k == 15:
            y, n = b[p], b[p + 1]; p += 2
            if y == 0x2f: return ch, E, t
            if y == 0x51: us = int.from_bytes(b[p:p + 3], 'big')
            p += n
        elif k in (12, 13): p += 1
        else:
            x, y = b[p], b[p + 1]; p += 2
            if k == 9 and y: E.append((t, 'on', c, x, y))
            elif k in (8, 9): E.append((t, 'off', c, x, 0))
            elif k == 11: E.append((t, 'cc', c, x, y))

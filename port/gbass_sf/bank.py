"""bank.py: finds and reads the music bank of a game with Paragon Five's GBASS driver (worked out from the driver code in the ROMs)
  bank        version, number of songs, songs; (two more words in one build); number of instruments, scripts, kinds; number of samples, samples; mixer pairs, voices, second voices, sampled channels; chip pairs, …, chip channels at word 15, DMA buffer at word 16
              kinds: one byte an instrument: 0, 1 squares, 2 wave, 3 noise, 4 recording. Rips blank what no song reads: then the channels that use a script tell its kind
  song        12 bytes: channels, tracks, name; track: address, then channel number (0-3 the sound chips, the others recordings)
  sample      24 bytes: address, rate factor, start, end, loop length (0: none), whole length; the last four with 16 bits of fraction; 8 bit signed
  voice       32 bytes in RAM: address, volume (0-255), place, end, step, loop length (the step itself: no loop), channel volume and master volume (16 bits each), rate factor
  channels    pairs of 96 bytes in RAM: for each of the two channels four streams of 8 bytes (wait, repeats, flag, place): order, pattern, instrument, effect instrument; then for each channel at 0x40 and 0x48: pitch (16 steps a semitone), octave, sample, effect, its value, its phase
Everything is one byte language, read by the driver tick by tick in each stream:
  0n wait n, 00 nn wait nn (00 00: end)      10 pattern (4 bytes)      2n ii note n with instrument ii (2c: instrument alone)      3n sample, duty, wave or noise kind n; 3f nn; 3e play past the loop to the end
  4n note in the same octave, 4c stop and let go, 4d stop, 4e, 4f …      5n octave      60 jump, 61 nn repeats, 62 back while repeats last, 63 jump unless second time (4 bytes each)
  70 volume 0, 71 nn volume (chips: level and envelope), 72 nn channel volume, 73 nn master volume
  80 no effect, 81 xy arpeggio, 82 xy slide up, 83 xy slide down, 84 nn nn slide to a note, 85 xy vibrato, 86 nn volume change a tick, 87 nn channel volume change a tick, 88 full volume, 89 xy moving sample start, 8a nn sample start, 8b nn strike again
  92 play now, 93 94 95 pan (left, right, both), 96 nn frequency sweep of square 1, 97 nn tempo, 98 wait for the end of the sample, 99 nn channel, 9a …"""
import struct
import numpy as np
BASE = 0x08000000; NAMES = dict(num=1, songs=2, ni=3, inst=4, kind=5, ns=6, smp=7, pairs=8, voices=9, second=10, pcm=11, chips=15, dma=16)
u32 = lambda b, a: struct.unpack_from('<I', b, a)[0]; u16 = lambda b, a: struct.unpack_from('<H', b, a)[0]
LEN1 = {0x60: 5, 0x61: 2, 0x62: 5, 0x63: 5, 0x70: 1, 0x71: 2, 0x72: 2, 0x73: 2, 0x80: 1, 0x81: 2, 0x82: 2, 0x83: 2, 0x84: 3, 0x85: 2, 0x86: 2, 0x87: 2, 0x88: 1, 0x89: 2, 0x8a: 2, 0x8b: 2, 0x96: 2, 0x97: 2, 0x99: 2, 0x9a: 1}


def find(b):
    """the banks in a ROM: [{field: value}], RAM addresses with them"""
    w = np.frombuffer(b[:len(b) // 4 * 4], '<u4').astype(np.int64); i = np.arange(len(w) - 24); out = []; rom = lambda x: (x >= BASE) & (x < BASE + len(b)); ram = lambda x: ((x >= 0x2000000) & (x < 0x2040000)) | ((x >= 0x3000000) & (x < 0x3008000))
    for sk in (0, 2):
        q = lambda j: w[i + j + (sk if j > 2 else 0)]; blank = lambda x: x == 0
        ok = rom(q(2)) & rom(q(4)) & rom(q(7)) & (q(1) < 400) & (q(1) > 0) & (q(3) > 0) & (q(3) < 512) & (q(6) > 0) & (q(6) < 512) & (q(8) > 0) & (q(8) < 9) & (ram(q(9)) & ram(q(10)) | blank(q(9)) & blank(q(10)))
        if sk: ok &= blank(w[i + 3]) & blank(w[i + 4])
        for p in np.flatnonzero(ok):
            d = {n: int(w[p + j + (sk if j > 2 else 0)]) for n, j in NAMES.items()}; s = d['songs'] - BASE
            if u32(b, s) not in range(1, 25) or not BASE <= u32(b, s + 4) < BASE + len(b): continue
            d['at'] = int(p) * 4; out.append(d)
    return out


def script(b, a, most=400):
    """a script as [(tick, code, values)]; stops at its end, a jump, or the wait for a sample's end"""
    t = 0; o = []; a0 = a
    while a - a0 < most and a < len(b):
        c = b[a]; h = c >> 4
        if h == 0:
            n, a = (c, a + 1) if c else (b[a + 1], a + 2)
            if not n: break
            t += n; continue
        if h == 1 or c == 0x60: o.append((t, c, u32(b, a + 1))); break
        n = 2 if h == 2 or c == 0x3f else LEN1.get(c, 1); o.append((t, c, bytes(b[a + 1:a + n]))); a += n
        if c == 0x98: break
    return o, t


def size(b, a):
    c = b[a]; h = c >> 4
    return (1 if c else 2) if h == 0 else 5 if h == 1 else 2 if h == 2 or c == 0x3f else LEN1.get(c, 1)


def samples(b, m):
    R = []
    for i in range(m['ns']):
        p, f, st, end, ll, full = struct.unpack_from('<6I', b, m['smp'] - BASE + 24 * i); p = p & 0x0fffffff; n = end >> 16; ok = BASE <= p < BASE + len(b) and 0 < n and p - BASE + n <= len(b) + 1
        R.append(dict(at=p - BASE, n=n, ll=ll / 65536, full=full >> 16, factor=f, ok=ok))
    return R


def instruments(b, m): return [dict(at=u32(b, m['inst'] - BASE + 4 * i) - BASE, kind=b[m['kind'] - BASE + i] if m['kind'] else None) for i in range(m['ni'])]


def songs(b, m):
    R = []
    for i in range(m['num']):
        ch, tr, nm = struct.unpack_from('<3I', b, m['songs'] - BASE + 12 * i)
        if not 0 < ch < 25 or not BASE <= tr < BASE + len(b): R.append(None); continue
        q = nm - BASE; e = b.find(b'\0', q) if 0 < q < len(b) else q; R.append(dict(n=ch, tracks=[(u32(b, tr - BASE + 8 * j) - BASE, b[tr - BASE + 8 * j + 4]) for j in range(ch)], name=bytes(b[q:e]).decode('latin1') if 0 < e - q < 40 else ''))
    return R

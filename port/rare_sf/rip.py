"""rip.py <rom> <out dir> [name]: a GSF set (one .gsflib, one .minigsf a song) of a game with Rare's driver that nobody has ripped (Sabre Wulf)
The game's own start-up code runs as it is, sound driver included; where it would go on to the title screen it plays one song and sleeps between interrupts. Everything is found in the image:
  play      "store the song's number as the request", the function in front of the one that swaps the two mixing buffers
  songs     the table the driver's initialisation puts beside the one of the sound effects; a song: number of tracks, ticks a beat, tracks, program map, instruments
  start-up  the function the cartridge's entry jumps to; its first loop is the game
Lengths come from the sequences: the end of the second round of the loop (controllers 102 and 103), or the end of a song that does not loop."""
import os, sys, struct, zlib, heapq
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]
import capture as C, check as K
B = C.BASE; W = lambda r, a: struct.unpack_from('<I', r, a - B)[0]


def bl(r, p):
    """target of the Thumb call at offset p"""
    a, b = struct.unpack_from('<2H', r, p)
    if a >> 11 != 0x1e or b >> 11 != 0x1f: return None
    o = (a & 0x7ff) << 12 | (b & 0x7ff) << 1; return p + 4 + (o - (1 << 23) if o & 1 << 22 else o)


def call(p, t): o = t - p - 4 & 0x7fffff; return struct.pack('<2H', 0xf000 | o >> 12, 0xf800 | o >> 1 & 0x7ff)


def driver(r):
    M = r.find(C.MIX); push = bytes.fromhex('f0b543464c4655465e466746f8b4'); play = r.find(push, M); assert M > 0 and r[play + 16:play + 18] == b'\x08\x60', 'not the driver this knows'      # ... ldr r1, request; str r0, [r1]
    init = r.find(push + bytes.fromhex('81b0'), play); lit = lambda o: W(r, B + (o + 4 & ~3) + (r[o] << 2)); T = []
    for o in range(init, init + 0xe0, 2):                                                                                                                                                  # ldr r0, =RAM; ldr r1, =table; str r1, [r0]
        if r[o + 1] == 0x48 and r[o + 3] == 0x49 and r[o + 4:o + 6] == b'\x01\x60' and lit(o + 2) >> 24 == 8: T.append(lit(o + 2))
    n = 0; T = [t for t in T if W(r, W(r, t) + 4) in range(24, 2000) and W(r, W(r, t)) in range(1, 17)]; assert len(T) == 1, T
    while B <= W(r, T[0] + 4 * n) < B + len(r) and W(r, W(r, T[0] + 4 * n)) in range(1, 17): n += 1
    return play, init, [W(r, T[0] + 4 * i) for i in range(n)]


def after(r, init):
    """where the start-up code goes over to the game: the first backward jump's target, once the sound driver is on"""
    g = r.find(struct.pack('<I', 0xE12FFF11), 0xc0); m = next(W(r, o + B + 8 + (struct.unpack_from('<I', r, o)[0] & 0xfff)) for o in range(g, 0xc0, -4) if struct.unpack_from('<I', r, o)[0] & 0xfffff000 == 0xE59F1000) - B & ~1; on = 0; seen = None
    for p in range(m, m + 0x400, 2):
        t = bl(r, p)
        if t is not None and (t == init or any(bl(r, q) == init for q in range(t, t + 6, 2))): on = p
        h = struct.unpack_from('<H', r, p)[0]
        if on and h >> 11 == 0x1c: j = (h & 0x7ff) << 1; j = p + 4 + (j - 0x1000 if j & 0x800 else j); seen = j if j < p and j > on else seen
        if seen: return seen
    raise ValueError('start-up code not understood')


def length(r, starts, ppq, sep, lim=900.):
    """seconds to the end of the second round, and whether the song loops"""
    tempo = 500000; Q = [(0., i, p) for i, p in enumerate(starts)]; heapq.heapify(Q); mark = {}; ends = {}; loops = False
    while Q:
        t, i, p = heapq.heappop(Q); idle = 0
        while t < lim * 1e6 and idle < 1000:
            e = K.event(r, p, sep)
            if e is None or e[0] == 11: ends[i] = max(ends.get(i, 0), t); break
            k, h, a, p = e; idle += 1
            if k == 0: tempo = int.from_bytes(r[a:a + 3], 'little')
            elif k < 4: heapq.heappush(Q, (t + int.from_bytes(r[a:a + k], 'little') * tempo / ppq, i, p)); break
            elif k == 7 and r[a] == 0x66: mark[i] = t
            elif k == 7 and r[a] == 0x67: ends[i] = t + t - mark.get(i, 0.); loops = True; break
    return max(ends.values(), default=0) / 1e6, loops


def main(rom, out, name=None):
    r = bytearray(open(rom, 'rb').read()); play, init, songs = driver(r); p = after(r, init); sep = int(r.find(struct.pack('<2I', 0xE1A01220, 0xE3C000F0), r.find(C.MIX), r.find(C.MIX) + 0x1400) < 0); name = name or bytes(r[0xa0:0xac]).rstrip(b'\0').decode(); code = bytes(r[0xac:0xb0]).decode()
    print('play %x, start-up code left at %x, %d songs' % (play + B, p + B, len(songs))); os.makedirs(out, exist_ok=True); S = [(W(r, s), W(r, s + 4), W(r, s + 8)) for s in songs]; L = [length(r, [W(r, t + 4 * i) - B for i in range(n)], q, sep) for n, q, t in S]
    r[p:p + 12] = struct.pack('<2H', 0x2000, 0x46c0) + call(p + 4, play) + struct.pack('<2H', 0xdf02, 0xe7fd)                      # movs r0, #song; nop; bl play; halt: swi 2; b halt
    L = [(s * 60 * 280896 / 2 ** 24 + (not loops), loops) for s, loops in L]        # the driver counts 60 frames a second, the GBA makes 59.73; a song that ends gets a second to ring out
    psf = lambda ep, off, d, tag: (lambda z: b'PSF\x22' + struct.pack('<3I', 0, len(z), zlib.crc32(z)) + z + b'[TAG]' + tag.encode())(zlib.compress(struct.pack('<3I', ep, off, len(d)) + bytes(d), 9)); lib = 'AGB-%s-USA.gsflib' % code; open(os.path.join(out, lib), 'wb').write(psf(B, B, r, ''))
    for i, (s, loops) in enumerate(L): open(os.path.join(out, '%02d.minigsf' % i), 'wb').write(psf(B, B + p, bytes([i]), 'utf8=1\n_lib=%s\ntitle=Song %02d\ngame=%s\ncopyright=Rare\nlength=%d:%06.3f\nfade=%d\n' % (lib, i, name, s // 60, s % 60, 10 if loops else 0)))
    print(' '.join('%02d:%d%s/%d' % (i, s, 'L' if o else '', q[0]) for i, ((s, o), q) in enumerate(zip(L, S))))


if __name__ == '__main__': main(*sys.argv[1:4])

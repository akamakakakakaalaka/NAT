"""bank.py: finds and reads Krawall's data in a ROM image: modules, instruments, samples (Sebastian Kienzl's XM/S3M player for the GBA; the structures are those of its published source, mtypes.h)
  sample      18 bytes: loop length, end address, C-2 rate, fine tune, relative note, volume, pan, loop (0 none, 1 forward, 2 there and back), interpolated or not; then unsigned 8 bit data
  instrument  302 bytes: 96 sample numbers (one a key), volume envelope, pan envelope (12 points of place << 9 | tick and step, then last, sustain, loop start, flags), fade-out, vibrato (kind, sweep, depth, rate)
  module      364 bytes: channels, orders, restart, 256 orders (254: a border between songs), 32 pans, 64 song starts, volume, speed, tempo, flags (instruments used, linear slides, …), then a pointer to each pattern
  pattern     16 offsets of every fourth row, rows, then per row bytes: channel | 32 note and instrument | 64 volume | 128 effect and parameter, 0 ends the row
The first releases have one byte for the number of rows and keep the ninth bit of an instrument number in the note's lowest bit; later ones put a third byte after a note above 127. fmt: 0 first releases, 1 two bytes of rows and the old notes, 2 the published format.
Rips blank what their songs never read: C-2 rates (the player works from the fine tune), row offsets, table entries. The tables are therefore found by their filled entries and the place the player's code points to."""
import struct
import numpy as np
BASE = 0x08000000; HEAD = 364
u16 = lambda b, a: struct.unpack_from('<H', b, a)[0]; u32 = lambda b, a: struct.unpack_from('<I', b, a)[0]


def sample(b, p):
    """the sample at p, or None"""
    if not 0 <= p <= len(b) - 18: return None
    ll, end, c2, fine, rel, vol, pan, loop, hq = struct.unpack_from('<3I2bBb2B', b, p); e = end - BASE
    if not (p + 18 <= e <= len(b) and ll <= e - p - 18 and e > p + 18 and c2 < 200000 and vol <= 64 and -64 <= pan <= 64 and loop <= 2 and hq <= 1): return None
    return dict(p=p + 18, n=e - p - 18, ll=ll if loop else 0, c2=c2, fine=fine, rel=rel, vol=vol, pan=pan, loop=loop, hq=hq)


def envelope(b, p):
    n = struct.unpack_from('<24H', b, p); mx, sus, ls, fl = b[p + 48:p + 52]; return dict(at=[c & 511 for c in n[::2]], level=[c >> 9 for c in n[::2]], inc=[struct.unpack('<h', struct.pack('<H', i))[0] for i in n[1::2]], last=mx, sus=sus, ls=ls, flags=fl)


def instrument(b, p):
    if not 0 <= p <= len(b) - 302: return None
    r = dict(keys=struct.unpack_from('<96H', b, p), vol=envelope(b, p + 192), pan=envelope(b, p + 244), fade=u16(b, p + 296), vib=tuple(b[p + 298:p + 302])); return r


def good_instrument(b, p, ns):
    r = instrument(b, p)
    if r is None or max(r['keys']) >= max(ns, 1): return False
    for e in (r['vol'], r['pan']):
        if e['flags'] > 7 or e['last'] > 12: return False
        if e['flags'] & 1 and (max(e['level'][:e['last'] + 1]) > 64 or any(y < x for x, y in zip(e['at'][:e['last']], e['at'][1:e['last'] + 1]))): return False
    return True


def module(b, p):
    if not 0 <= p <= len(b) - HEAD - 4: return None
    h = b[p:p + HEAD]; ch, no, rst = h[:3]; o = h[3:3 + no]
    if not (1 <= ch <= 32 and no and h[355] <= 128 and 1 <= h[356] <= 31 and h[357] >= 32 and max(h[358:363]) <= 1): return None
    k = [x for x in o if x < 254]
    if not k: return None
    pt = []
    for i in range(max(k) + 1):
        if p + HEAD + 4 * i + 4 > len(b): return None
        a = u32(b, p + HEAD + 4 * i) - BASE
        if not 0 < a < len(b) - 35 or not b[a + 32]: return None
        pt.append(a)
    return dict(p=p, ch=ch, orders=list(o), restart=rst, pans=struct.unpack('32b', h[259:291]), starts=list(h[291:355]), gvol=h[355], speed=h[356], bpm=h[357], inst=h[358], linear=h[359], fast=h[360], pat=pt)


def pattern(b, a, fmt):
    """rows of (channel, note, instrument, volume, effect, parameter); note 0 none, 127 let go; and where the pattern ends"""
    n, q = (u16(b, a + 32), a + 34) if fmt else (b[a + 32], a + 33); R = []
    for _ in range(n):
        r = []
        while True:
            f = b[q]; q += 1
            if not f: break
            no = I = v = e = p = 0
            if f & 32:
                no, I = b[q], b[q + 1]; q += 2
                if fmt < 2: I |= (no & 1) << 8; no >>= 1
                elif no & 128: I |= b[q] << 8; no &= 127; q += 1
            if f & 64: v = b[q]; q += 1
            if f & 128: e, p = b[q], b[q + 1]; q += 2
            r.append((f & 31, no, I, v, e, p))
        R.append(r)
    return R, q


def fits(b, m, fmt):
    """share of a module's patterns that read well in this format: channels and effects in range and the end right before the next pattern"""
    P = sorted(set(m['pat'])); ok = 0
    for a, z in zip(P, P[1:] + [m['p']]):
        try: R, q = pattern(b, a, fmt)
        except (IndexError, struct.error): continue
        ok += len(R) <= 256 and all(c < m['ch'] and e <= 50 and (no <= 96 or no == 127) for r in R for c, no, _, _, e, _ in r) and (0 <= z - q < 4 or z < q - 64 or z - q > 40000)
    return ok / len(P)


def tables(b, ok, least=4, gap=80):
    """tables of pointers whose targets pass ok(), blank entries between them allowed: [(first filled entry, entries to the last one, filled)], fullest first"""
    a = np.frombuffer(b[:len(b) // 4 * 4], '<u4').astype(np.int64); t = a - BASE; seen = {}; J = []
    for j in np.flatnonzero((t > 0) & (t < len(b))):
        x = int(t[j])
        if x not in seen: seen[x] = ok(x)
        if seen[x]: J.append(int(j))
    out = []; k = 0
    while k < len(J):
        n = k
        while n + 1 < len(J) and J[n + 1] - J[n] <= gap and t[J[n + 1]] > t[J[n]] and not a[J[n] + 1:J[n + 1]].any(): n += 1
        if n - k + 1 >= least: out.append((J[k] * 4, J[n] - J[k] + 1, n - k + 1))
        k = n + 1
    return sorted(out, key=lambda z: -z[2])


def base(b, first, back=80):
    """where a table starts, from the player's pointer to it: the nearest place at or before the first filled entry that a word of the ROM names, blanks only between"""
    a = np.frombuffer(b[:len(b) // 4 * 4], '<u4').astype(np.int64) - BASE; c = [int(x) for x in np.unique(a[(a <= first) & (a >= first - 4 * back)]) if x % 4 == 0 and not any(b[int(x):first])]; return max(c) if c else None


def find(b):
    """all of a ROM: the sample tables, the instrument tables and the modules with their format"""
    b = bytes(b); st = tables(b, lambda p: sample(b, p) is not None); a = np.frombuffer(b, np.uint8); n = len(a) - HEAD - 4; c = np.flatnonzero((a[:n:4] - 1 < 32) & (a[1:n + 1:4] > 0)); c = c * 4
    for o, lo, hi in ((355, 0, 128), (356, 1, 31), (357, 32, 255), (358, 0, 1), (359, 0, 1), (360, 0, 1), (361, 0, 1), (362, 0, 1)): c = c[(a[c + o] >= lo) & (a[c + o] <= hi)]
    M = [z for z in (module(b, int(p)) for p in c) if z]; out = []
    for m in M:
        s, f = max((fits(b, m, f), f) for f in (2, 1, 0))
        if s > .5: out.append(dict(m, fmt=f, fit=s))
    ns = st[0][1] + 80 if st else 0; it = tables(b, lambda p: good_instrument(b, p, ns)) if ns and any(m['inst'] for m in out) else []
    return dict(samples=[(p, n, k, base(b, p)) for p, n, k in st[:4]], instruments=[(p, n, k, base(b, p)) for p, n, k in it[:4]], modules=out)

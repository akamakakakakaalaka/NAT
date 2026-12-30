#!/usr/bin/env python3
"""Read the songs of a GSF set that plays on Shin'en's GAX Sound Engine (1.99, 2.x or 3.x) out of its library.

load_set(dir) -> dict(rom, songs): every song with its patterns per channel, the instruments it uses (volume envelope,
macro rows, vibrato, sample slots) and their 8-bit samples (converted to signed; GAX 3 stores them unsigned).

Struct layouts after BinarySerializer.Audio.GBA (byvar, MIT) and loveemu's notes; see port/ghx_gax and port/iridion_ghx.
"""
import collections, glob, os, re, struct, subprocess, tempfile, zlib
import numpy as np

ROM = 0x08000000
PLAYER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'gsf2wav')


class Rom:
    def __init__(s, b, opt=False): s.b = b; s.opt = opt     # opt: an optimised rip, in which unread bytes are 0
    def u8(s, a): return s.b[a - ROM]
    def s8(s, a): return struct.unpack_from('<b', s.b, a - ROM)[0]
    def u16(s, a): return struct.unpack_from('<H', s.b, a - ROM)[0]
    def s16(s, a): return struct.unpack_from('<h', s.b, a - ROM)[0]
    def u32(s, a): return struct.unpack_from('<I', s.b, a - ROM)[0]
    def ok(s, a, n=1): return ROM <= a and a + n <= ROM + len(s.b)


def program(path):
    b = open(path, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12])
    x = zlib.decompress(b[16 + rl:16 + rl + pl]) if pl else b''
    tag = b[16 + rl + pl:]
    return x, dict(re.findall(r'^\s*([^=\n\r]+?)\s*=\s*(.*?)\s*$', tag[5:].decode('utf-8', 'replace'), re.M))


def image(path):
    """the ROM image a (mini)gsf runs: its _lib chain, then itself"""
    x, t = program(path); rom = bytearray()
    if t.get('_lib'): rom = image(os.path.join(os.path.dirname(path), t['_lib']))
    if len(x) >= 12:
        off, n = struct.unpack('<II', x[4:12]); off &= 0x1FFFFFF; d = x[12:12 + n]
        if len(rom) < off + len(d): rom.extend(b'\0' * (off + len(d) - len(rom)))
        rom[off:off + len(d)] = d
    return rom


# ---- patterns ------------------------------------------------------------------------------------------------------
def pattern(R, a, nrows):
    """[(row, note or None, instrument, effect, parameter)], end address. Note 1 is a note-off.
    In an optimised rip the rows that were never played are blank: reading stops there."""
    b = R.b; p = a - ROM; out = []
    if b[p]: return out, a + 1                              # 'empty track' flag
    p += 1; row = 0
    while row < nrows:
        if R.opt and not any(b[p:p + 6]): R.gap = True; break
        f = b[p]; p += 1
        if f == 0x80: row += 1
        elif f == 0xFF: row += max(1, b[p]); p += 1
        elif f == 0xFA: out.append((row, None, 0, b[p], b[p + 1])); p += 2; row += 1
        elif f & 0x80: out.append((row, f & 0x7F, b[p], 0, 0)); p += 1; row += 1
        else: out.append((row, f, b[p], b[p + 1], b[p + 2])); p += 3; row += 1
    return out, p + ROM


def channel(R, table, seq, npat, nrows):
    pats = []; end = 0; R.gap = False
    for k in range(npat):
        off, tr = R.u16(table + 4 * k), R.s8(table + 4 * k + 2)
        rows, e = pattern(R, seq + off, nrows); end = max(end, e)
        pats.append(dict(off=off, tr=tr, rows=rows, gap=R.gap)); R.gap = False
    return pats, end


def macro_rows(R, p, n):
    out = []
    for r in range(n):
        q = p + 8 * r; e1, e2 = R.u16(q + 4), R.u16(q + 6)
        out.append(dict(rel=R.s8(q), fixed=R.u8(q + 1), smp=R.u8(q + 2), b3=R.u8(q + 3),
                        fx=[(e1 >> 8, e1 & 0xFF), (e2 >> 8, e2 & 0xFF)]))
    return out


def envelope(R, e):
    if not R.ok(e, 4): return None
    n = R.u8(e)
    if not n or not R.ok(e, 4 + 8 * n): return None
    return dict(sus=R.u8(e + 1), loop=(R.u8(e + 2), R.u8(e + 3)),
                pts=[(R.u16(e + 4 + 8 * k), R.s16(e + 6 + 8 * k), R.u8(e + 8 + 8 * k)) for k in range(n)])


def instrument(R, info, idx, v3):
    ip = R.u32(info['iset'] + 4 * idx)
    if not R.ok(ip, 0x18): return None
    ins = dict(idx=idx, addr=ip, b0=R.u8(ip), sidx=[R.u8(ip + 1 + k) for k in range(4)], vib=tuple(R.u8(ip + 8 + k) for k in range(3)))
    if v3:
        ins['env'] = envelope(R, R.u32(ip + 0xC)); q = ip + 0x10
    else:
        ins['env'] = envelope(R, R.u32(ip + 0x7C)); q = ip + 0x84
    ins['speed'] = R.u8(q); n = R.u8(q + 1); ins['rows'] = macro_rows(R, R.u32(q + 4), n)
    ns = max([r['smp'] for r in ins['rows']] + [1])
    if ns > 4: ns = 4
    slots = []
    for k in range(ns):
        if v3:
            q = ip + 0x18 + 0x18 * k
            s = dict(pitch=R.s16(q), b2=R.u8(q + 2), bidir=R.u8(q + 3), start=R.u32(q + 4), ls=R.u32(q + 8), le=R.u32(q + 12),
                     i10=R.u32(q + 16), u14=R.u16(q + 20), u16=R.u16(q + 22))
        else:
            q = ip + 12 + 28 * k
            s = dict(pitch=R.s16(q + 26), b2=R.u8(q), bidir=R.u8(q + 1), start=R.u32(q + 4), ls=R.u32(q + 8), le=R.u32(q + 12),
                     i10=R.u32(q + 16), u14=R.u32(q + 20), u16=R.u16(q + 24))
        s['id'] = ins['sidx'][k]; t = info['sset'] + 8 * s['id']; s['data'] = None
        if R.ok(t, 8):
            a, m = R.u32(t), R.u32(t + 4)
            if R.ok(a) and 0 < m <= 0x400000:
                x = np.frombuffer(bytes(R.b[a - ROM:min(a - ROM + m, len(R.b))]), np.uint8)
                s['data'] = x
        slots.append(s)
    ins['slots'] = slots
    return ins


# ---- songs ---------------------------------------------------------------------------------------------------------
def song(R, p):
    """a GAX 3 song header, or a GAX 1.99/2.x song (a list of sound handlers); raises when p is neither"""
    v3 = 1 <= R.u16(p) <= 32 and R.u16(p + 2) and all(R.ok(R.u32(p + k)) for k in (0xC, 0x10, 0x14))
    if v3:
        info = dict(ver=3, nch=R.u16(p), rows=R.u16(p + 2), npat=R.u16(p + 4), loop=R.u16(p + 6), volume=R.u16(p + 8),
                    seq=R.u32(p + 0xC), iset=R.u32(p + 0x10), sset=R.u32(p + 0x14), rate=R.u16(p + 0x18))
        tables = [R.u32(p + 0x20 + 4 * c) for c in range(info['nch'])]
    else:
        n = R.u32(p); assert 2 <= n <= 32
        hnd = lambda h: [R.u32(h + 4 * i) for i in range(7)]
        top, i = hnd(R.u32(p + 4)), hnd(R.u32(p + 8))[6]
        k = 8 if R.ok(R.u32(i + 8)) else 12                 # 2.x (and 1.99f) have a volume word before the pointers
        info = dict(ver=2 if k == 12 else 1, nch=top[3], rows=R.u16(i + 2), npat=R.u16(i + 4), loop=R.u16(i + 6),
                    volume=R.u16(i + 8) if k == 12 else 0, seq=R.u32(i + k), iset=R.u32(i + k + 4), sset=R.u32(i + k + 8),
                    rate=R.u16(i + k + 12) if k == 12 else 0)
        assert 1 <= info['nch'] <= 32
        q = top[6]                                          # mixer echo: the first n channels, delay in ms, strength in 1/16
        if R.ok(q, 12) and 1 <= R.u32(q) <= info['nch'] and 20 <= R.u32(q + 4) <= 1000 and 1 <= R.u32(q + 8) <= 16:
            info['echo'] = (R.u32(q), R.u32(q + 4), R.u32(q + 8))
        tables = [hnd(R.u32(top[4] + 4 * c))[6] for c in range(info['nch'])]
    assert 1 <= info['rows'] <= 0x200 and 1 <= info['npat'] <= 0x100
    assert all(R.ok(info[k]) for k in ('seq', 'iset', 'sset'))
    info.setdefault('echo', None); info['addr'] = p; info['chans'] = []; end = 0
    for t in tables:
        assert R.ok(t, 4 * info['npat'])
        c, e = channel(R, t, info['seq'], info['npat'], info['rows']); info['chans'].append(c); end = max(end, e)
    info['name'] = info['artist'] = ''
    m = re.match(rb'"([^"]{0,200})"\s*(?:\xa9|\(c\))?\s*([^\0]{0,120})', bytes(R.b[end - ROM:end - ROM + 340]))
    if m: info['name'], info['artist'] = m.group(1).decode('latin1').strip(), m.group(2).decode('latin1').strip()
    used = sorted({r[2] for c in info['chans'] for pt in c for r in pt['rows'] if r[1] is not None and r[1] != 1 and r[2]})
    info['inst'] = {}
    for u in used:
        x = None
        for form in (v3, not v3):                           # the first GAX 3 builds still have GAX 2's instrument records
            try: y = instrument(R, info, u, form)
            except Exception: continue
            if y and (y['rows'] or y['env']): x = y; x['old'] = v3 and not form; break
            x = x or (y if form == v3 else None)
        if x: info['inst'][u] = x
    data = {(s['id']): s['data'] for x in info['inst'].values() for s in x['slots'] if s['data'] is not None and len(s['data']) > 1}
    jump = lambda f: sum(float(np.abs(np.diff(f(x[:20000]).astype(np.int16))).sum()) for x in data.values())
    signed, unsigned = lambda x: x.view(np.int8), lambda x: (x ^ 128).view(np.int8)
    info['signed'] = jump(signed) < jump(unsigned)          # GAX 3 stores samples unsigned, but not its first builds: the smoother reading is right
    for x in info['inst'].values():
        for s in x['slots']:
            if s['data'] is not None: s['data'] = (signed if info['signed'] else unsigned)(s['data'])
    info['missing'] = [u for u in used if u not in info['inst']]
    return info


def scan(R, loose=False):
    """every song in an image: GAX 3 headers, else GAX 1.99/2.x handler lists"""
    b = R.b; w = np.frombuffer(bytes(b[:len(b) // 4 * 4]), '<u4'); isp = (w >= ROM) & (w < ROM + len(b))
    out = []
    lo, hi = w & 0xFFFF, w >> 16
    n = len(w) - 12
    c3 = np.nonzero((lo[:n] >= 1) & (lo[:n] <= 32) & (hi[:n] >= 1) & (hi[:n] <= 0x200) & (lo[1:n + 1] >= 1) & (lo[1:n + 1] <= 0x100)
                    & (hi[1:n + 1] < lo[1:n + 1]) & isp[3:n + 3] & isp[4:n + 4] & isp[5:n + 5] & isp[8:n + 8])[0]
    c2 = np.nonzero((w[:n] >= 3) & (w[:n] <= 35) & isp[1:n + 1] & isp[2:n + 2] & isp[3:n + 3])[0]
    for c in (c3, c2):
        for i in c:
            try: s = song(R, ROM + 4 * int(i))
            except Exception: continue
            if s['inst'] and (not s['missing'] or loose and len(s['missing']) <= len(s['inst'])) and any(p['rows'] for ch in s['chans'] for p in ch): out.append(s)
        if out: break
    return out


def usable(s): return bool(s['inst']) and any(p['rows'] for ch in s['chans'] for p in ch)


def key(s):
    """the same for two copies of one song"""
    return s['seq'], s['iset'], s['loop'], s['rows'], tuple(tuple((p['off'], p['tr']) for p in ch) for ch in s['chans'])


def playing(f, R, songs, frames=240):
    """the song a (mini)gsf plays: run it, and look for the song whose patterns the pointers in RAM walk through"""
    seen = set()
    with tempfile.TemporaryDirectory() as t:
        for base, n in ((0x02000000, 65536), (0x03000000, 8192)):
            subprocess.run([PLAYER, '--probe', f, t + '/r', str(frames), '0', hex(base), '4', str(n)], capture_output=True)
            seen |= set(np.unique(np.fromfile(t + '/r', '<u4').reshape(-1, n)[20::11]).tolist())
    ptr = [v for v in seen if R.ok(v)]; have = {s['addr'] for s in songs}; more = []
    for v in ptr:                                           # headers a scan missed
        if v % 4 or v in have: continue
        try: x = song(R, v)
        except Exception: continue
        if usable(x): more.append(x)
    votes = []
    for x in songs + more:
        o = [x['seq'] + p['off'] for ch in x['chans'] for p in ch]; votes.append((sum(min(o) <= v < max(o) + 64 for v in ptr), x))
    votes.sort(key=lambda v: -v[0])
    if votes and votes[0][0] >= 5 and (len(votes) < 2 or votes[0][0] > 2 * votes[1][0] or key(votes[0][1]) == key(votes[1][1])): return votes[0][1]
    return more[0] if len(more) == 1 else None


def load_set(d, probe=True, pool=None, mend=True, deep=True):
    """the songs of a set, each with the file that plays it.
    A minigsf holds a pointer to its song, or a song header of its own; when it only holds a song number, run it and see.
    Samples of optimised sets are repaired (gaxmend.py), with the help of pool, the samples of other sets."""
    import gaxmend
    sub = '/**/' if deep else '/'
    ms = sorted(glob.glob(glob.escape(d) + sub + '*.minigsf', recursive=True)) or sorted(glob.glob(glob.escape(d) + sub + '*.gsf', recursive=True))
    libs = sorted(glob.glob(glob.escape(d) + sub + '*.gsflib', recursive=True), key=os.path.getsize)
    if not ms: return None
    whole = lambda f: (lambda R: setattr(R, 'opt', gaxmend.optimised(R)) or R)(Rom(bytes(image(f))))
    R = whole(libs[-1]) if libs else None; songs = []; lost = []; seen = {}
    for f in ms:
        x, t = program(f); s = None
        if len(x) >= 16 and R:
            off, n = struct.unpack('<II', x[4:12]); d2 = x[12:12 + n]; M = None
            for k in range(0, min(len(d2), 64) - 3, 4):
                p = struct.unpack_from('<I', d2, k)[0]
                if not R.ok(p, 0x40) or p % 4: continue
                try: s = song(R, p)
                except Exception: s = None; continue
                if usable(s): break
                s = None
            if not s and len(d2) >= 16:
                M = whole(f)
                try: s = song(M, ROM + (off & 0x1FFFFFF))
                except Exception: s = None
                if s and not usable(s): s = None
        elif not R:                                         # a gsf with a whole ROM in it
            M = whole(f); a = scan(M, True); s = a[0] if len(a) == 1 else playing(f, M, a) if probe else None
            if s: s['opt'] = M.opt             # every file blanked on its own
        if s: songs.append((s, f, t))
        else: lost.append((f, t))
    named = bool(songs); every = scan(R, True) if R else []
    for f, t in lost if probe else []:
        s = playing(f, R, every) if R else None
        if s: songs.append((dict(s), f, t))
    lost = [f for f, _ in lost if f not in {x[1] for x in songs}]
    out = []
    for s, f, t in sorted(songs, key=lambda x: x[1]):
        s['file'] = f; s['tags'] = t; k = key(s); s['dup'] = seen.get(k); seen.setdefault(k, f); out.append(s)
    extra = [s for s in every if key(s) not in seen]        # in the ROM, played by no file
    log = gaxmend.mend((out or every) + extra, R, pool) if mend else []
    return dict(dir=d, mended=log, lib=libs[-1] if libs else None, rom=R, songs=out or every, minis=len(ms), named=bool(out), lost=lost, extra=extra)

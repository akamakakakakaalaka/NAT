#!/usr/bin/env python3
"""Every song of a SNES game with Konami's table driver (1993-96). The loader's handshake (LDA #cmd, STA/CMP $2141) is
looked up in the ROM; the song table {id, 24-bit pointer} it indexes with A = 4n ends where the next table starts.
    python3 konami.py game.sfc --info            what was found
    python3 konami.py game.sfc outdir [n ...]    rip songs (all by default)"""
import re, sys, os, json
from snes import *
HS = rb'\xa9(%s)\x8d\x41\x21\xcd\x41\x21\xd0\xf8'
ADC = lambda b: [int.from_bytes(x[1:3], 'little') for x in re.findall(rb'\x69..\xaa', b, re.S)]


def find(r):
    """dict(entry, table (CPU address), songs or None)"""
    m = re.search(HS % rb'\xff', r, re.S)
    if not m: return older(r)
    o = m.start(); bank = (o >> 15) | 0x80; lo = 0x8000 | (o & 0x7fff); adc = ADC(r[o - 90:o])
    tb = [x[3] for x in re.findall(rb'\xbf...', r[o - 60:o + 60], re.S) if x[1] in (0, 1, 2) and x[2] == 0]
    ent = sorted({int.from_bytes(x[1:3], 'little') for x in re.findall(b'\x22..' + re.escape(bytes([bank])), r, re.S) if lo - 125 < int.from_bytes(x[1:3], 'little') <= lo})
    nxt = adc[:-1] + [v for x in re.finditer(HS % rb'[\xfe\xf0]', r, re.S) for v in ADC(r[x.start() - 90:x.start()])]
    nxt = [v for v in nxt if v > adc[-1]]
    # the whole entry (sound set + song) is the first (STA dp;) PHX;PHA ... or PHX;LDX abs
    at = lambda e: ((bank & 0x7f) << 15) | (e & 0x7fff)
    good = [e for e in ent if r[at(e)] == 0xda or (r[at(e)] == 0x85 and r[at(e) + 2] == 0xda)]
    bz = re.findall(rb'\xae(..)\xd0', r[o - 110:o], re.S)
    n = (min(nxt) - adc[-1]) // 4 if nxt else None; o = (tb[0] & 0x7f) << 15 | (adc[-1] & 0x7fff); v = 1
    while r[o + 4 * v + 2] >= 0x80 and 0x80 <= r[o + 4 * v + 3] < 0x80 + (len(r) >> 15): v += 1      # entries that point into the ROM
    if v > 9: n = min(n or v, v)
    return dict(busy=int.from_bytes(bz[-1], 'little'), entry=bank << 16 | (good or ent)[0], table=tb[0] << 16 | adc[-1], songs=n)


def older(r):
    """1992-93 layouts: {id, pointer} songs behind another handshake, or sets of n bytes whose last one is the song's id"""
    cpu = lambda o: 0x800000 | (o >> 15 << 16) | 0x8000 | (o & 0x7fff)
    word = lambda b: int.from_bytes(b, 'little')
    m = re.search(rb'\xae(..)\xd0.\x0b\xda\x48\xa9..\x5b\x68\x18\x69(..)\xaa.{5,40}?\xe2\x20\xbf\x00\x00(.)\x85\x2a\x9c..\xa9.\x8d\x40\x21', r, re.S)
    if m:       # the samples' table follows; its reader is the other ADC on the same bank
        t = word(m[2]); nx = [word(x[1]) for x in re.finditer(rb'\x18\x69(..)\xaa', r[max(0, m.start() - 260):m.end() + 260], re.S)]; nx = [x for x in nx if x > t]
        return dict(busy=word(m[1]), entry=cpu(m.start()), table=m[3][0] << 16 | t, songs=(min(nx) - t) // 4 if nx else None)
    m = re.search(rb'(?:\xa0\x01\x00\x8c..\x48\x22...\x68)?\xa4\x54\xf0\x11\xac..\x10.\xa4\x52\x30\x08.{7}\x68(\x29\xff\x3f\x0a\x85\x00\x0a\x0a\x65\x00\x69(..)|\x18\x69(..))(?:\xda)?\xaa\xbf(.)\x00(.)\x29\xff\x00\xa8\x22...', r, re.S)
    if m:       # with 'sends', the interrupt handler starts the set's song after the upload
        t = m[5][0] << 16 | word(m[2] or m[3]); n = m[4][0] + 1; o = (t >> 16 & 0x7f) << 15 | (t & 0x7fff); k = 1
        while r[o + k * n + n - 1] < 0xfe and r[o + k * n + 2] | 0x80 in range(0x80, 0xa0) and (r[o + k * n + 1] >= 0x80 or not any(r[o + k * n:o + k * n + 3])): k += 1
        return dict(busy=0x1e2c, entry=cpu(m.start()), table=t, songs=k, step=1 if m[2] else n, size=n, first=1, sends=not m[2])
    return None


def sample_sets(r, i):
    """(entry, A of the last set) of the routine that loads a set of instruments: 3-byte pointers right before the song table"""
    t = i['table'] & 0xffff
    for m in re.finditer(rb'(?:\xe2\x20\x9c\x00\x42\xc2\x20|\x20(..))\x0b\x48\x22...\xa9..\x5b\xa9\x01\x00\x85\x30.{1,12}?\x69(..)\xaa', r, re.S):
        v = int.from_bytes(m[2], 'little'); o = m.start()
        if r[o - 11:o - 7] == b'\x48\x29\xff\x7f': o -= 11       # Goemon 3 checks first whether the set is there already
        if t - 0x180 < v < t - 3: return 0x800000 | (o >> 15 << 16) | 0x8000 | (o & 0x7fff), (t - v) // 3 * 3 - 3
    return None, 0


t0_ = lambda p: p['frame'][0]


def settle(s, i, first=420, last=5400, quiet=100):
    """run the game to a moment where its loader has been idle for a while and a call does something"""
    pads = [0, START, 0, A, 0, B, 0, START]; idle = 0; q = i.get('step', 4); probe = (4 * q, 6 * q) if (i['songs'] or 9) > 6 else (0, q); s.log(0, 0, 4096, 0); s.run(first); heard = len(s.keys())
    while s.n < last:
        s.run(5, pads[(s.n // 20) % 8] if s.n > 900 and idle < 40 else 0); idle = idle + 5 if not s.ram[i['busy']] and not s.ram[i['busy'] + 1] else 0; heard = heard or len(s.keys())
        if idle >= quiet and heard:
            st = s.save(); n = s.n; r = [rip(s, st, i, a) for a in probe]
            if all(x[0] for x in r) and signature(r[0][0]) != signature(r[1][0]): s.load(st); s.n = n; return st
            s.load(st); s.n = n; idle = 0; s.log(0, 0, 4096, 0)
    raise SystemExit('no quiet moment found')


def signature(b):
    """the sound RAM without the driver's own variables, echo and stack"""
    import hashlib
    return hashlib.sha1(b[256 + 0x400:256 + 0xf000]).hexdigest()


def rip(s, st, i, a, delays=(0, 1, 2, 5, 9, 14), pre=()):
    """attempt(), again a few frames later when the interrupt handler cut into the loader"""
    for d in delays:
        r = attempt(s, st, i, a, d, pre=pre)
        if r[0] or r[1]['why'].startswith(('no song', 'nothing')): break
    return r


def attempt(s, st, i, a, delay=0, frames=900, wait=240, pre=()):
    """(spc, info) for the loader called with A = a: the state at the first key-on after the upload"""
    s.load(st); s.run(delay) if delay else 0
    for e, x in pre:                    # sets of samples to load first
        s.call(e, a=x, mx=0, wait=400); f = 0
        while (s.ram[i['busy']] or s.ram[i['busy'] + 1]) and f < 600: s.run(1); f += 1
        s.run(4)
    s.log(1, 0, 400, 1); t = s.call(i['entry'], a=a, mx=0, wait=600)
    if t is None: return None, dict(why='call did not return')
    f = t; b = i['busy']
    while s.ram[b] or s.ram[b + 1]:
        s.run(1); f += 1
        if f > frames: return None, dict(why='upload does not end')
    n = len(s.ports()); k0 = len(s.keys())
    if n < 100: return None, dict(why='nothing uploaded', writes=n)
    k = max(k0 - 1, 0) if k0 else 0; ks = s.keys(); p = s.ports(); t0 = p['frame'][0]
    if i.get('sends'):
        o = ((i['table'] >> 16 & 0x7f) << 15) + (i['table'] & 0x7fff) + a // i['step'] * i['size'] + i['size'] - 1; v = s.rom[o]
        if not v: return None, dict(why='no song in this set')
        for q in range(0, wait, 2):
            p = s.ports(); w = np.flatnonzero((p['port'] == 0) & (p['val'] == v) & (p['frame'] >= t0_(p) + f - 1))
            if len(w):
                ks = s.keys(); late = np.flatnonzero(ks['ports'] > w[-1])
                if len(late): x = ks[late[0]]; return s.files()[x['file']], dict(upload=f, writes=n, key=int(x['frame'] - t0_(p)), id=v)
            s.run(2)
        return None, dict(why='song not started', id=v)
    # the start command ends the upload; the key-on may already have come in the same frame
    late = [j for j in range(len(ks)) if ks['frame'][j] >= t0 + f - 2 and ks['ports'][j] >= n - 12]
    g = 0
    while not late and g < wait:
        s.run(5); g += 5; ks = s.keys(); late = list(range(k0, len(ks)))
    if not late: return None, dict(why='no key-on', upload=f, writes=n)
    x = ks[late[0]]
    if x['file'] == 0xffffffff: return None, dict(why='too many key-ons before the end')
    return s.files()[x['file']], dict(upload=f, writes=n, key=int(x['frame'] - t0))


if __name__ == '__main__':
    s = Snes(sys.argv[1]); i = find(s.rom); print(os.path.basename(sys.argv[1])[:-4], {k: hex(v) if k != 'songs' else v for k, v in i.items()})
    if sys.argv[2] == '--info': sys.exit()
    out = sys.argv[2]; os.makedirs(out, exist_ok=True); st = settle(s, i); log = {}
    step = i.get('step', 4); todo = [int(x) for x in sys.argv[3:]] or range(i.get('first', 0), i['songs'] or 64)
    for n in todo:
        b, d = rip(s, st, i, step * n); log[n] = d
        if b: open(os.path.join(out, '%03x.spc' % (step * n)), 'wb').write(b)
        print(n, hex(step * n), 'ok' if b else '--', d, flush=True)
    json.dump(log, open(os.path.join(out, 'log.json'), 'w'))

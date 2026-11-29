#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make a GSF set from a GBA ROM that uses Shin'en's GAX Sound Engine.

A Python port of the identification and set-building logic of Gaxtapper by loveemu
(https://github.com/loveemu/gaxtapper, GPL-3.0), so this file is GPL-3.0 as well. The GSF
driver blocks (the small ARM/Thumb program that calls gax2_estimate/new/init, gax_irq and
gax_play) are not copied here: they are read from a Gaxtapper source checkout
(src/gaxtapper/gax_driver.hpp) given with --gaxtapper.

    python3 gax/gaxrip.py ROM|GSFLIB OUTDIR --gaxtapper PATH [--inspect] [--name NAME]
                          [--entry new=0x.. --entry init=0x.. --entry irq=0x.. --entry play=0x..]

What it does as Gaxtapper does:
  * finds the version text ("GAX Sound Engine x.yz") and the engine entry points by their
    opening bytes;
  * scans the ROM for song headers (v3: a header with channel pointers; v2: a "music entry"
    of handler pointers that lead to the header) and the song info text stored before the
    pattern data ("name" (C) artist);
  * the first header with no channels is the shared FX/sample set, passed to every song;
  * writes OUTDIR/NAME.gsflib (the ROM with the driver installed) and one minigsf per song: a
    16-byte parameter block (song, fx, fxid 0xFFFF, flags 0, mixing rate, volume 0xFFFF).

What it does beyond Gaxtapper (each found on games Gaxtapper leaves silent or broken):
  * the driver goes into padding at the end of the ROM (or past it), not over the game's entry
    point, where some games keep library routines the engine calls (Vicarious Visions' divide
    veneer at 0x0800024C, for one);
  * the game's start-up RAM image (code and data its crt0 copies to IWRAM/EWRAM, which the
    engine's IWRAM routines need) is found by booting the real ROM on the mGBA core
    (tools/gbarun) and restored by a short ARM prelude before the driver runs; the driver's RAM
    wipe is then skipped and its work area moved clear of the image;
  * GAX 2.1x parameter layout (no flags field: +0x0E is the FX voice count), with the song's
    own mixing rate; GAX 2.0x engines (entry points given with --entry, found by code shape),
    which use the same layout;
  * GAX 2.x work area of 0x3000 bytes instead of 0x2000;
  * GAX 2.x shared FX/sample set read from the game's own code (what it stores at +0x2C after
    calling gax2_new), since v2 ROMs have no channel-less header to find it by;
  * full 32 MB ROMs get the driver inside their own padding.
"""
import argparse, os, re, struct, sys, zlib

ROM = 0x08000000

ESTIMATE = [bytes.fromhex(h) for h in (
    'f0b557464e464546e0b482b0071c00240020 0090'.replace(' ', ''),   # GAX 3
    'f0b557464e464546e0b48bb0009000208046 0021'.replace(' ', ''),   # 2.3
    'f0b557464e464546e0b48ab08146002700200290',                     # 2.2
    'f0b557464e464546e0b488b0009000270020 0290'.replace(' ', ''),   # 2.1
)]
NEW = [bytes.fromhex(h) for h in ('f0b5474680b481b0061c002e', '10b5041c002c09d102480349')]
INIT = [bytes.fromhex(h) for h in (
    'f0b557464e464546e0b481b0071c00260e483968',   # 3
    'f0b557464e464546e0b481b0071c00220e483968',   # 3.05-ND
    'f0b557464e464546e0b486b0071c002005903a68',   # 2.3
    'f0b557464e464546e0b484b0071c002082463c68',   # 2.2
    'f0b557464e464546e0b484b0071c002081463b68',   # 2.1
)]
IRQ = [bytes.fromhex(h) for h in (
    'f0b53b48026811683a4881426dd1506d00286ad0506d01281ad102205065 3649'.replace(' ', ''),
    'f0b5334803681a683249071c8a425bd1586d002858d0586d01281ad102205865',
    'f0b53f48026811683e48814275d1906b002872d0906b01281ad13b49802008 80'.replace(' ', ''),
    '10b5274c23681968264881424 4d1186b002841d0186b012810d12349802008 80'.replace(' ', ''),
)]
PLAY = [bytes.fromhex(h) for h in (
    '70b581b04748016848 6d002800d1'.replace(' ', ''),
    'f0b581b03a480168886b002800d1',
    'f0b5304d2968886b002800d1d4e0',
    '70b54c4e3168086b002800d18ee0',
)]

# GAX 2.0x (2.01a-2.02C), which Gaxtapper does not identify. Derived from the engine functions of
# twelve 2.0x games (found by matching code shape against 2.11; for Downforce they agree with the
# game's own calls). Regexes: '.' covers literal-pool offsets that differ between builds. 2.01C/2.02
# gax2_new and 2.02 gax_play are already matched by the 2.2 and 2.1 patterns above.
NEW_RE = [rb'\x10\xb5\x04\x1c\x00\x2c\x09\xd0\x38\x21\xff\xf7']
INIT_RE = [rb'\xf0\xb5\x57\x46\x4e\x46\x45\x46\xe0\xb4\x83\xb0\x07\x1c\x00\x20']
IRQ_RE = [rb'\x10\xb5.\x4c\x23\x68\x19\x68.\x48\x81\x42.\xd1\x18\x6b\x00\x28.\xd0\x18\x6b\x01\x28\x10\xd1']
PLAY_RE = [rb'\x70\xb5.\x4e\x31\x68\x08\x6b\x00\x28(?:..|....)\x49\x68\x08\x8a\xff\x28']

V2 = dict(size=0x1FC, wram=0xC4, wram_size=0xC8, param=0xCC, new=0x1E0, init=0x1E8, irq=0x1F0, play=0x1F8)
V3 = dict(size=0x208, wram=0xCC, param=0xD0, estimate=0x1E4, new=0x1EC, init=0x1F4, irq=0x1FC, play=0x204, fximm=0x7C)


def u16(b, o): return struct.unpack_from('<H', b, o)[0]
def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def is_rom(p): return 0x08000000 <= p < 0x0A000000
def is_ram(p): return 0x02000000 <= p < 0x02040000 or 0x03000000 <= p < 0x03008000


def find_first(rom, pats, start=0, regexes=()):
    for p in pats:
        i = rom.find(p, start)
        if i >= 0: return ROM + i
    for r in regexes:
        for m in re.finditer(r, rom[start:], re.S):
            if (start + m.start()) % 2 == 0: return ROM + start + m.start()
    return 0


def version(rom):
    i = rom.find(b'GAX Sound Engine ')
    if i < 0: return '', (0, 0, 0.0)
    t = rom[i:i + 128].split(b'\0')[0]
    t = t.split(b'\xa9')[0].rstrip().decode('latin-1')
    m = re.search(r"GAX Sound Engine [vV]?(\d+)\.(\d+)", t)
    return t, ((int(m.group(1)), int(m.group(2)), float(m.group(1) + '.' + m.group(2))) if m else (0, 0, 0.0))


def info_text(rom, end):
    """the "name" (C) artist text that ends just before `end` (padded to 4 bytes)."""
    if end < 4 or end > len(rom): return '', ''
    lim = end - 4
    while end > lim and rom[end - 1] == 0: end -= 1
    o, q = end, 0
    while o > 0:
        c = rom[o - 1]
        if not (0x20 <= c <= 0x7E or (c >= 0x80 and c not in (0x81, 0x8D, 0x8F, 0x90, 0x9D))): break
        o -= 1
        if c == 0x22:
            q += 1
            if q == 2: break
    full = rom[o:end].decode('latin-1')
    name, artist = full, ''
    m = re.match(r'"([^"]*)"(?: \xa9 (.*))?', full)
    if m: name, artist = m.group(1), m.group(2) or ''
    return name, artist


def header_v3(rom, o):
    if o + 0x20 >= len(rom): return None
    nch = u16(rom, o)
    if nch > 32 or o + 0x20 + 4 * nch >= len(rom) or u16(rom, o + 0x1E) != 0: return None
    notes = u32(rom, o + 0xC)
    if nch or notes:
        if not is_rom(notes) or notes - ROM >= len(rom) or notes % 4: return None
    ins = u32(rom, o + 0x10)
    if not is_rom(ins) or ins % 4 or ins - ROM + 4 >= len(rom) or not is_rom(u32(rom, ins - ROM)): return None
    smp = u32(rom, o + 0x14)
    if not is_rom(smp) or smp - ROM + 8 >= len(rom) or not is_rom(u32(rom, smp - ROM)) or u32(rom, smp - ROM + 4): return None
    seq = []
    for c in range(nch):
        a = u32(rom, o + 0x20 + 4 * c)
        if not is_rom(a) or a - ROM >= len(rom) or a % 4: return None
        seq.append(a)
    if nch == 0 and (u16(rom, o + 2) or u16(rom, o + 4) or any(rom[o + 0x18:o + 0x20])): return None
    name, artist = info_text(rom, min(seq) - ROM) if seq else ('', '')
    return dict(addr=ROM + o, channels=nch, rate=u16(rom, o + 0x18), name=name, artist=artist)


def handler_v2(rom, o, depth=0):
    if o < 0 or o + 0x1C >= len(rom) or depth > 4: return None
    if not all(is_rom(u32(rom, o + k)) for k in (0, 4, 8)): return None
    data = u32(rom, o + 0x18)
    if not is_rom(data) or data - ROM >= len(rom): return None
    n, la = u32(rom, o + 0xC), u32(rom, o + 0x10)
    if n > 255: return None
    linked = []
    if n:
        if not is_rom(la) or la - ROM + 4 * n >= len(rom): return None
        for i in range(n):
            h = handler_v2(rom, u32(rom, la - ROM + 4 * i) - ROM, depth + 1)
            if h is None: return None
            linked.append(h)
    return dict(data=data, linked=linked)


def song_header_v2(rom, o):
    if o < 0 or o + 0x20 >= len(rom): return None
    nch = u16(rom, o)
    if nch == 0 or nch > 32: return None
    notes, ins, smp = u32(rom, o + 0xC), u32(rom, o + 0x10), u32(rom, o + 0x14)
    if not is_rom(notes) or notes - ROM >= len(rom) or notes % 4: return None
    if not is_rom(ins) or ins % 4 or ins - ROM + 4 >= len(rom) or not is_rom(u32(rom, ins - ROM)): return None
    if not is_rom(smp) or smp - ROM + 8 >= len(rom): return None
    sp = u32(rom, smp - ROM)
    if sp and (not is_rom(sp) or u32(rom, smp - ROM + 4)): return None
    return dict(channels=nch, rate=u16(rom, o + 0x18))


def entry_v2(rom, o):
    if o + 4 >= len(rom): return None
    n = u32(rom, o)
    if n < 4 or n > 255 or o + 4 + 4 * n >= len(rom): return None
    hs = []
    for i in range(n):
        a = u32(rom, o + 4 + 4 * i)
        if a == 0 and i == 2: hs.append(0); continue
        if not is_rom(a): return None
        hs.append(a)
    pat = handler_v2(rom, hs[0] - ROM)
    if pat is None: return None
    sh = handler_v2(rom, hs[1] - ROM)
    if sh is None: return None
    hdr = song_header_v2(rom, sh['data'] - ROM)
    if hdr is None: return None
    name, artist = ('', '')
    if pat['linked']: name, artist = info_text(rom, min(h['data'] for h in pat['linked']) - ROM)
    return dict(addr=ROM + o, channels=hdr['channels'], rate=hdr['rate'], name=name, artist=artist)


def scan(rom, major):
    out, f = [], header_v3 if major == 3 else entry_v2
    # cheap prefilter: v3 headers have u16 channels <= 32 and a zero u16 at +0x1E;
    # v2 entries start with a u32 handler count 4..255
    for o in range(0, len(rom) - 0x24, 4):
        if major == 3:
            if rom[o + 1] or rom[o] > 32 or rom[o + 0x1E] or rom[o + 0x1F] or rom[o + 0x13] not in (8, 9): continue
        else:
            if not (4 <= rom[o] and rom[o + 1] == rom[o + 2] == rom[o + 3] == 0) or rom[o + 7] not in (8, 9): continue
        s = f(rom, o)
        if s: out.append(s)
    return out


def inspect(rom):
    vt, (major, minor, vnum) = version(rom)
    est = find_first(rom, ESTIMATE)
    start = est - ROM if est else 0
    p = dict(version_text=vt, major=major, minor=minor, vnum=vnum, estimate=est,
             new=find_first(rom, NEW, start, NEW_RE), init=find_first(rom, INIT, start, INIT_RE),
             irq=find_first(rom, IRQ, start, IRQ_RE), play=find_first(rom, PLAY, start, PLAY_RE))
    wram = 0
    if p['play']:
        po = p['play'] - ROM
        if major == 3: wram = u32(rom, po + 0x124)
        else: wram = u32(rom, po + {0x30: 0xC4, 0x4C: 0x134}.get(rom[po + 2], 0xF0))
    p['wram'] = wram if is_ram(wram) else 0
    p['ok'] = bool(major and p['new'] and p['init'] and p['irq'] and p['play'] and (major != 3 or p['estimate']))
    p['songs'] = scan(rom, major) if major else []
    return p


def bl_sites(rom, target):
    """offsets of Thumb BL instructions that call `target`."""
    out = []
    for m in re.finditer(rb'[\x00-\xff][\xf0-\xf7][\x00-\xff][\xf8-\xff]', rom):
        o = m.start()
        if o % 2: continue
        h1, h2 = struct.unpack_from('<HH', rom, o)
        off = ((h1 & 0x7FF) << 12) | ((h2 & 0x7FF) << 1)
        if off & 0x400000: off -= 0x800000
        if ROM + o + 4 + off == target: out.append(o)
    return out


def game_params_v2(rom, new_addr):
    """GAX 2.x: what the game itself passes to the engine, read from its own code around its call
    to gax2_new. A small symbolic tracker follows the Thumb code from the calling function's start:
    registers are 'base register + offset' or literal-pool constants (movs/adds/ldr =lit), so the
    parameter block is found even when the game embeds it in a bigger structure and stores through
    computed registers (Power Rangers: Time Force at +0x2C, Frogger Advance at +0x58).
    Returns {'fx': shared FX/sample set at +0x2C, 'voices': FX voice count at +0x0E,
    'work': work area address at +0x00, 'work_size': its size at +0x04} (0 = unknown)."""
    out = {'fx': 0, 'voices': 0, 'work': 0, 'work_size': 0}
    for o in bl_sites(rom, new_addr):
        start = o
        while start > max(0, o - 0x200) and (u16(rom, start) & 0xFF00) != 0xB500: start -= 2
        regs = {r: ('r', r, 0) for r in range(8)}
        P = None; stores = {}
        q = start
        while q < o + 0x80:
            h = u16(rom, q)
            if q == o:                                           # bl gax2_new: r0 is the parameter block
                P = regs[0]; q += 4
                for r in range(4): regs[r] = ('?', q, r)
                continue
            if (h & 0xF800) == 0xF000: q += 4; [regs.__setitem__(r, ('?', q, r)) for r in range(4)]; continue
            if (h & 0xF800) == 0x4800:                           # ldr rd,[pc,#imm]
                a = ((ROM + q + 4) & ~3) + (h & 0xFF) * 4
                regs[(h >> 8) & 7] = ('lit', u32(rom, a - ROM)) if 0 <= a - ROM < len(rom) - 4 else ('?', q, 0)
            elif (h & 0xF800) == 0x2000:                         # movs rd,#imm
                regs[(h >> 8) & 7] = ('lit', h & 0xFF)
            elif (h & 0xF800) == 0x3000:                         # adds rd,#imm8
                d = (h >> 8) & 7; v = regs[d]
                regs[d] = (v[0], v[1], v[2] + (h & 0xFF)) if v[0] == 'r' else ('lit', v[1] + (h & 0xFF)) if v[0] == 'lit' else ('?', q, d)
            elif (h & 0xFE00) == 0x1C00:                         # adds rd,rn,#imm3
                n, d, imm = (h >> 3) & 7, h & 7, (h >> 6) & 7; v = regs[n]
                regs[d] = (v[0], v[1], v[2] + imm) if v[0] == 'r' else ('lit', v[1] + imm) if v[0] == 'lit' else ('?', q, d)
            elif (h & 0xF800) == 0x0000 and ((h >> 6) & 0x1F):   # lsls rd,rn,#imm
                n, d, sh = (h >> 3) & 7, h & 7, (h >> 6) & 0x1F; v = regs[n]
                regs[d] = ('lit', (v[1] << sh) & 0xFFFFFFFF) if v[0] == 'lit' else ('?', q, d)
            elif (h & 0xF800) in (0x6000, 0x8000):               # str / strh rs,[rn,#imm]
                n, sv = (h >> 3) & 7, regs[h & 7]; imm = ((h >> 6) & 0x1F) * (4 if h & 0xF800 == 0x6000 else 2)
                b = regs[n]
                if b[0] == 'r': stores[('r', b[1], b[2] + imm)] = sv
                elif b[0] == 'lit': stores[('abs', 0, b[1] + imm)] = sv
            elif (h & 0xFE00) == 0x5000:                         # str rs,[rn,rm]
                pass
            elif (h & 0xF800) in (0x6800, 0x8800, 0x7800) or (h & 0xFF00) in (0x4600, 0x1800):
                d = h & 7 if (h & 0xFF00) != 0x4600 else (h & 7) | ((h >> 4) & 8)
                if d < 8: regs[d] = ('?', q, d)
            q += 2
        if not P or P[0] not in ('r', 'lit'): continue
        get = (lambda off: stores.get(('r', P[1], P[2] + off))) if P[0] == 'r' else (lambda off: stores.get(('abs', 0, P[1] + off)))
        fx, vo, wk, ws = get(0x2C), get(0x0E), get(0x00), get(0x04)
        if fx and fx[0] == 'lit' and is_rom(fx[1]): out['fx'] = fx[1]
        if vo and vo[0] == 'lit' and 0 < vo[1] <= 16: out['voices'] = vo[1]
        if wk and wk[0] == 'lit' and is_ram(wk[1]): out['work'] = wk[1]
        if ws and ws[0] == 'lit' and 0x400 <= ws[1] <= 0x10000: out['work_size'] = ws[1]
        if out['fx'] or out['voices'] or out['work']: return out
    return out


def game_fx_v2(rom, new_addr):
    return game_params_v2(rom, new_addr)['fx']


def driver_blocks(gaxtapper_src):
    """the two driver byte arrays from Gaxtapper's gax_driver.hpp."""
    src = open(os.path.join(gaxtapper_src, 'src', 'gaxtapper', 'gax_driver.hpp'), encoding='utf-8').read()
    out = {}
    for name in ('gax2_driver_block', 'gax3_driver_block'):
        m = re.search(name + r'\s*=\s*\{(.*?)\};', src, re.S)
        out[name] = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', m.group(1)))
    return out


def psf(path, offset, data, tags=None):
    prog = zlib.compress(struct.pack('<III', ROM, offset, len(data)) + bytes(data), 9)
    tag = ('[TAG]' + ''.join(f'{k}={v}\n' for k, v in tags.items())).encode('utf-8') if tags else b''
    with open(path, 'wb') as f:
        f.write(b'PSF\x22' + struct.pack('<III', 0, len(prog), zlib.crc32(prog)) + prog + tag)


def safe(s):
    return re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', s).strip(' .') or 'untitled'


GBARUN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'gbarun')
WORK_EWRAM = 0x02030000      # GAX work area when the game's own RAM image is restored
V2_WORK = 0x3000             # GAX 2.x work size: Gaxtapper uses 0x2000, which is too small for songs with
                             # many channels at 21 kHz (gax2_init fails and the song is silent); 0x2800 is
                             # the most measured, so 0x3000 leaves margin


def boot_sections(rom_path, tmp, frames=(0, 10, 60)):
    """the RAM the game's start-up code fills from ROM (code and initialised data copied to IWRAM
    and EWRAM), as [(dst, src, length)]. Found by booting the real ROM on the mGBA core, dumping
    RAM after a few frames (some games copy their IWRAM code only after a short delay) and looking
    each non-zero block of RAM up in the ROM; blocks found at several frames are merged."""
    import subprocess
    rom = open(rom_path, 'rb').read()
    args = [GBARUN, rom_path, str(max(frames) + 1)]
    for f in frames:
        args += ['--dump', str(f), '0x3000000', '0x8000', os.path.join(tmp, f'iw{f}.bin'),
                 '--dump', str(f), '0x2000000', '0x40000', os.path.join(tmp, f'ew{f}.bin')]
    subprocess.run(args, capture_output=True)
    cover = {}                                  # RAM address -> (src, length) of the longest match
    for f in frames:
        for name, base in ((f'iw{f}.bin', 0x03000000), (f'ew{f}.bin', 0x02000000)):
            path = os.path.join(tmp, name)
            if not os.path.exists(path): continue
            m = open(path, 'rb').read(); os.remove(path)
            i = 0
            while i < len(m) - 32:
                if not any(m[i:i + 4]): i += 4; continue
                k = rom.find(m[i:i + 32])
                if k < 0: i += 4; continue
                n = 32
                while i + n < len(m) and k + n < len(rom) and m[i + n] == rom[k + n]: n += 1
                n &= ~3
                if n >= 64 and n > cover.get(base + i, (0, 0))[1]: cover[base + i] = (ROM + k, n)
                i += max(n, 4)
    out, end = [], 0
    for dst in sorted(cover):                   # drop blocks inside a longer one already taken
        src, n = cover[dst]
        if dst + n <= end: continue
        if dst < end: src += end - dst; n -= end - dst; dst = end
        out.append((dst, src, n)); end = dst + n
    return out


def prelude(sections, driver_addr, addr):
    """ARM code at `addr`: copy each (dst, src, len) and branch to the driver."""
    code = struct.pack('<9I', 0xE28F4020, 0xE8B40007, 0xE3520000, 0x0A000004, 0xE4903004, 0xE4813004,
                       0xE2522004, 0xCAFFFFFB, 0xEAFFFFF7)
    code += struct.pack('<I', 0xEA000000 | (((driver_addr - (addr + 0x24 + 8)) >> 2) & 0xFFFFFF))
    for dst, src, n in sections: code += struct.pack('<III', src, dst, n)
    return code + struct.pack('<III', 0, 0, 0)


def build(rom, p, blocks, outdir, name, sections=()):
    gp = game_params_v2(bytes(rom), p['new']) if p['major'] == 2 else {'fx': 0, 'voices': 0, 'work': 0, 'work_size': 0}
    work_size = V2_WORK
    if gp['work']:
        # at least V2_WORK (some games size it for their common case only: FILA Decathlon 0xC80), but an
        # IWRAM work area must stay below the stacks at 0x03007000
        work_size = max(gp['work_size'], V2_WORK)
        if 0x03000000 <= gp['work'] < 0x03008000: work_size = max(gp['work_size'], min(work_size, 0x03007000 - gp['work']))
    if gp['work'] and sections:
        # RAM the game hands to the engine as its work area holds engine state copied in at run
        # time, not start-up data: never restore it (in Mortal Kombat Advance that corrupts the
        # engine, which then stays silent)
        sections = [x for x in sections if not (x[0] < gp['work'] + work_size and gp['work'] < x[0] + x[2])]
    rom = bytearray(rom)
    v3 = p['major'] == 3
    L = V3 if v3 else V2
    blk = bytearray(blocks['gax3_driver_block' if v3 else 'gax2_driver_block'])
    assert len(blk) == L['size']
    pre = prelude(sections, 0, 0) if sections else b''
    # Gaxtapper puts the driver at the game's entry point, but in some games (Vicarious Visions'
    # among them) library routines the engine calls, such as the divide helper, follow the start-up
    # code there and would be overwritten. So the driver goes into padding (a run of 0xFF or 0x00)
    # at the end of the ROM, or just past the end when the ROM is full.
    need = L['size'] + len(pre) + 0x10
    tail = len(rom)
    while tail > 0 and rom[tail - 1] in (0xFF, 0x00) and rom[tail - 1] == rom[-1]: tail -= 1
    tail = (tail + 0x103) & ~0xFF
    if len(rom) - tail >= need: o = tail
    elif len(rom) + need <= 0x02000000: o = len(rom); rom += b'\xff' * need
    else:
        # a full 32 MB ROM: use the last long run of padding inside it
        runs = [m for m in re.finditer(rb'(\x00|\xff)\1{%d,}' % (need + 0x200), bytes(rom))]
        if not runs: raise SystemExit('no free space for the driver in a full 32 MB ROM')
        o = (runs[-1].start() + 0x103) & ~0xFF
    entry = ROM + o
    work = 0x03000000
    if p['wram'] and (p['wram'] & ~0xFFFFFF) == work and p['wram'] < 0x03004000: work = p['wram'] + 4
    if gp['work']: work = gp['work']             # GAX 2.x: the same work area the game gives the engine
    if sections:
        # the game's RAM image is restored by the prelude, so the driver must not wipe RAM
        # (SWI 1 with r0 = 0xFF at +0x28) and its work area must stay clear of the image
        assert blk[0x28:0x2C] == b'\x00\x00\x01\xef'
        blk[0x28:0x2C] = struct.pack('<I', 0xE1A00000)
        used = [(d, d + n) for d, s, n in sections]
        if not gp['work'] and any(a < work + 0x4000 and work < b for a, b in used): work = WORK_EWRAM
    rom[o:o + L['size']] = blk
    def w32(k, v): struct.pack_into('<I', rom, o + L[k], v)
    for k in ('new', 'init', 'irq', 'play') + (('estimate',) if v3 else ()): w32(k, p[k] | 1)
    w32('wram', work)
    if v3: rom[o + L['fximm']] = 0x30 if p['minor'] >= 5 else 0x2C
    else: w32('wram_size', work_size)
    if p['vnum'] < 2.2:
        # GAX 2.1x has no flags field in its init parameters: the game sets +0x08 = mixing rate,
        # +0x0E = number of FX voices (4). Gaxtapper's v2 driver writes the 2.2/2.3 layout
        # (+0x0E flags, +0x10 voices, +0x12 volume), which leaves 2.1x with no FX voices and an
        # invalid rate (DirectSound timer at ~88 kHz, output ~38 dB too quiet). Patch the Thumb
        # code: +0x0E = 4, leave +0x10/+0x12 at gax2_new's defaults; the rate comes from the song.
        assert bytes(rom[o + 0x6A:o + 0x7A]) == bytes.fromhex('6889e081a8892081e889608204202082')
        voices = gp['voices'] or 4                                             # the game's own FX voice count
        struct.pack_into('<H', rom, o + 0x6A, 0x2000 | voices)                 # movs r0,#voices (strh r0,[r4,#0xE] follows)
        struct.pack_into('<4H', rom, o + 0x72, 0x46C0, 0x46C0, 0x46C0, 0x46C0)  # drop the +0x12 / +0x10 stores
    start = entry
    if sections:
        start = entry + ((L['size'] + 3) & ~3)
        pre = prelude(sections, entry, start)
        rom[start - ROM:start - ROM + len(pre)] = pre
    off = (start - (ROM + 8)) >> 2
    struct.pack_into('<I', rom, 0, 0xEA000000 | (off & 0xFFFFFF))
    os.makedirs(outdir, exist_ok=True)
    lib = name + '.gsflib'
    psf(os.path.join(outdir, lib), ROM, rom)
    fx = next((s for s in p['songs'] if s['channels'] == 0), None)
    if fx is None and p['major'] == 2:
        if gp['fx']: fx = dict(addr=gp['fx'])
    songs = [s for s in p['songs'] if s['channels']]
    names = [safe(s['name']) if s['name'] else f'{name}-{s["addr"]:08x}' for s in songs]
    dup = {n for n in names if names.count(n) > 1}
    files = []
    for s, n in zip(songs, names):
        if n in dup: n = f'{n}-{s["addr"]:08x}'
        rate = s['rate'] if p['vnum'] < 2.2 and s['rate'] else 0xFFFF
        blockp = struct.pack('<IIHHHH', s['addr'], fx['addr'] if fx else 0, 0xFFFF, 0, rate, 0xFFFF)
        tags = {'_lib': lib, 'gsfby': 'gaxrip (Gaxtapper port)'}
        if s['artist']: tags['artist'] = s['artist']
        if s['name']: tags['title'] = s['name']
        psf(os.path.join(outdir, n + '.minigsf'), entry + L['param'], blockp, tags)
        files.append(n + '.minigsf')
    return entry, files


def plays(minigsf, secs=10):
    """True when the first seconds of a render are not silent; None when gsf2wav is missing."""
    import subprocess, tempfile, wave
    exe = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'gsf2wav')
    if not os.path.exists(exe): return None
    fd, w = tempfile.mkstemp(suffix='.wav'); os.close(fd)
    subprocess.run([exe, minigsf, w, '16384', str(secs), '0'], capture_output=True)
    try:
        with wave.open(w) as f: data = f.readframes(f.getnframes())
    finally: os.remove(w)
    return any(b not in (0, 0xFF) for b in data[::2][:]) and max(abs(int.from_bytes(data[i:i + 2], 'little', signed=True)) for i in range(0, len(data) - 1, 64)) > 32


def unpack_gsflib(path, blocks):
    """a (Gaxtapper-made) .gsflib as a plain ROM image: the program section unpacked, an installed
    GSF driver (recognised by its first 0x28 bytes) erased and the ROM header branch pointed back
    at the usual entry point 0x080000C0. Used to re-rip sets whose own driver is wrong, such as
    JoshW's Tony Hawk's Pro Skater 3 (GAX 2.11 with the 2.2/2.3 parameter layout)."""
    b = open(path, 'rb').read()
    rl, pl = struct.unpack('<II', b[4:12])
    d = zlib.decompress(b[16 + rl:16 + rl + pl])
    off, n = u32(d, 4) & 0x01FFFFFF, u32(d, 8)
    rom = bytearray(off + n); rom[off:] = d[12:12 + n]
    br = u32(rom, 0)
    if br >> 24 == 0xEA:
        t = 8 + ((((br & 0xFFFFFF) ^ 0x800000) - 0x800000) * 4)
        for blk in blocks.values():
            if t != 0xC0 and bytes(rom[t:t + 0x28]) == blk[:0x28]:
                rom[t:t + len(blk)] = b'\xff' * min(len(blk), len(rom) - t)
                struct.pack_into('<I', rom, 0, 0xEA00002E)
                print(f'  removed an installed GSF driver at {ROM + t:#x}; header branch restored to 0x080000C0')
                break
    return bytes(rom)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom'); ap.add_argument('outdir', nargs='?')
    ap.add_argument('--gaxtapper'); ap.add_argument('--name'); ap.add_argument('--inspect', action='store_true')
    ap.add_argument('--no-boot-image', action='store_true', help="don't restore the game's start-up RAM image")
    ap.add_argument('--entry', action='append', default=[], metavar='NAME=ADDR',
                    help='engine entry point found by other means (new, init, irq, play, estimate), for engines '
                         'older than the byte patterns cover (GAX 2.0x)')
    a = ap.parse_args()
    rom_path = a.rom
    if open(a.rom, 'rb').read(4) == b'PSF\x22':
        rom = unpack_gsflib(a.rom, driver_blocks(a.gaxtapper))
        if a.outdir:
            os.makedirs(a.outdir, exist_ok=True)
            rom_path = os.path.join(a.outdir, '_unpacked.gba'); open(rom_path, 'wb').write(rom)
    else:
        rom = open(a.rom, 'rb').read()
    p = inspect(rom)
    for e in a.entry:
        k, v = e.split('=')
        p[k] = int(v, 0)
    if a.entry:
        major = p['major']
        p['ok'] = bool(major and p['new'] and p['init'] and p['irq'] and p['play'] and (major != 3 or p['estimate']))
        if not p['wram'] and p['play'] and major == 2:
            po = p['play'] - ROM
            w = u32(rom, po + {0x30: 0xC4, 0x4C: 0x134}.get(rom[po + 2], 0xF0))
            p['wram'] = w if is_ram(w) else 0
    print(f"{p['version_text'] or 'no GAX'} | ok={p['ok']} est={p['estimate']:#x} new={p['new']:#x} init={p['init']:#x} "
          f"irq={p['irq']:#x} play={p['play']:#x} wram={p['wram']:#x} | {sum(1 for s in p['songs'] if s['channels'])} songs, "
          f"{sum(1 for s in p['songs'] if not s['channels'])} fx")
    if a.inspect:
        for s in p['songs']: print(f"  {s['addr']:#010x} ch={s['channels']:2d} rate={s['rate']:5d} {s['name']!r} {s['artist']!r}")
        return
    if not p['ok']: sys.exit('GAX identification incomplete')
    name = a.name or os.path.splitext(os.path.basename(a.rom))[0]
    os.makedirs(a.outdir, exist_ok=True)
    secs = [] if a.no_boot_image else boot_sections(rom_path, a.outdir)
    if rom_path != a.rom: os.remove(rom_path)
    for d, s_, n in secs: print(f'  boot image: {n:#x} bytes ROM {s_:#x} -> RAM {d:#x}')
    blocks = driver_blocks(a.gaxtapper)
    entry, files = build(rom, p, blocks, a.outdir, name, secs)
    if secs and files and plays(os.path.join(a.outdir, files[0])) is False:
        # the restored image can also break a game (Mortal Kombat Advance): try without it
        print('  first song is silent with the start-up RAM image; rebuilding without it')
        for f in files: os.remove(os.path.join(a.outdir, f))
        entry, files2 = build(rom, p, blocks, a.outdir, name, [])
        if plays(os.path.join(a.outdir, files2[0])) is False:
            print('  still silent without it; keeping the RAM image')
            for f in files2: os.remove(os.path.join(a.outdir, f))
            entry, files2 = build(rom, p, blocks, a.outdir, name, secs)
        files = files2
    print(f'driver at {entry:#x}, {len(files)} minigsf written to {a.outdir}')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Find and identify the Z80 sound driver inside Neo Geo Pocket (Color) ROM images.

How NGP sound works: the TLCS-900H main CPU copies a Z80 program into the 4 KB RAM it shares
with the sound CPU (900H 0x7000-0x7FFF = Z80 0x0000-0x0FFF), then releases the Z80. That
program is the game's sound driver, and it is stored verbatim in the cartridge ROM. On the Z80
side the T6W28 PSG is written at 0x4001 (left / tone) and 0x4000 (right / noise), the 900H
mailbox is read and written at 0x8000, and 0xC000 interrupts the 900H. So a cluster of
LD (4000h),A / LD (4001h),A within 4 KB marks the driver.

    python3 ngp_z80scan.py ROM [ROM...] [--refs DIR] [--dump OUTDIR] [--disasm N] [--group]

Most commercial games upload the driver with SNK's library loader, which copies a fixed 4 KB
block; the tool finds that loader first and falls back to the PSG-write scan otherwise.

--refs reads reference drivers from C sources (arrays named in REF_ARRAYS, e.g. homebrew
drivers) or from .bin files, and reports how similar each found driver is to each reference
(Jaccard similarity of 4-instruction opcode skeletons, operands masked).
"""
import argparse, glob, hashlib, os, re, sys
from z80dis import z80

SIGS = {
    'psg_r': b'\x32\x00\x40',     # LD (4000h),A
    'psg_l': b'\x32\x01\x40',     # LD (4001h),A
    'psg_hl': b'\x21\x00\x40',    # LD HL,4000h
    'mbox_rd': b'\x3a\x00\x80',   # LD A,(8000h)
    'mbox_wr': b'\x32\x00\x80',   # LD (8000h),A
    'irq900': b'\x32\x00\xc0',    # LD (C000h),A
}
REF_ARRAYS = r'(SFXDriver_Z80|vgmdriver|s_z80drv|[A-Za-z_]*[Zz]80[A-Za-z_]*)'


def find_all(d, pat):
    out, i = [], d.find(pat)
    while i >= 0:
        out.append(i); i = d.find(pat, i + 1)
    return out


def decode(blob, pc):
    try:
        x = z80.decode(blob[pc:pc + 4], pc)
        return x if x.len else None
    except Exception:
        return None


def walk(blob, start=0):
    """linear sweep: [(addr, length, mnemonic, operands-string)]"""
    pc, out = start, []
    while pc < len(blob):
        x = decode(blob, pc)
        if x is None:
            pc += 1; continue
        s = z80.decoded2str(x)
        out.append((pc, x.len, s.split(' ')[0], s))
        pc += x.len
    return out


def abs_targets(ins):
    t = []
    for a, n, m, s in ins:
        if m in ('JP', 'CALL'):
            h = re.findall(r'0x([0-9A-Fa-f]{3,4})', s)
            if h: t.append(int(h[-1], 16))
    return t


def clusters(d):
    hits = sorted(set(sum((find_all(d, SIGS[k]) for k in ('psg_r', 'psg_l')), [])))
    groups, cur = [], []
    for h in hits:
        if cur and h - cur[0] > 0x1000:
            groups.append(cur); cur = []
        cur.append(h)
    if cur: groups.append(cur)
    return [g for g in groups if len(g) >= 4]


def locate(d, g):
    """choose the blob start: the candidate whose absolute JP/CALL targets (from code up to the
    last PSG write) land on instruction boundaries most often (the driver runs at Z80 address 0).
    Then grow the end to cover every JP/CALL target that code references, transitively."""
    best = None
    lo = max(0, g[-1] - 0x1000)
    for p in range(lo, g[0] + 1):
        if d[p] not in (0xF3, 0x31, 0xC3, 0x18): continue
        blob = d[p:p + 0x1000]
        ins = walk(blob)
        starts = {a for a, *_ in ins}
        core = [i for i in ins if i[0] <= g[-1] - p]
        t = [x for x in abs_targets(core) if x < 0x1000]
        if len(t) < 4: continue
        good = sum(1 for x in t if x in starts)
        score = (good / len(t), good)
        if best is None or score > best[0]:
            best = (score, p, good, len(t))
    if best is None: return None
    _, p, good, tot = best
    blob = d[p:p + 0x1000]
    ins = walk(blob)
    starts = {a for a, *_ in ins}
    end = g[-1] - p + 3
    while True:      # grow over JP/CALL targets referenced by code already inside
        t = [x for x in abs_targets([i for i in ins if i[0] < end]) if x in starts and x < 0x1000]
        far = max(t + [end])
        nxt = next((a + n for a, n, m, s in ins if a >= far and (m in ('RET', 'RETI', 'JP') and ',' not in s)), far)
        # a run of 32+ zero/FF bytes is the driver's workspace or padding: stop there
        gap = re.search(rb'\x00{32,}|\xff{32,}', blob[end:])
        if gap and end + gap.start() < nxt: nxt = end
        if nxt <= end: break
        end = nxt
    # finish the routine the last PSG write or target sits in
    end = next((a + n for a, n, m, s in ins if a + n >= end and m in ('RET', 'RETI', 'JP') and ',' not in s
                and not re.search(rb'\x00{32,}|\xff{32,}', blob[end:a])), end)
    return dict(start=p, size=min(end, 0x1000), jumps_ok=good, jumps=tot)


def skeleton(blob):
    return [m for _, _, m, _ in walk(blob)]


def shingles(sk, k=4):
    return {tuple(sk[i:i + k]) for i in range(len(sk) - k + 1)}


def jaccard(a, b):
    return len(a & b) / max(1, len(a | b))


def load_refs(path):
    refs = {}
    for f in glob.glob(os.path.join(path, '**', '*'), recursive=True):
        if f.endswith('.bin'):
            refs[os.path.basename(f)] = open(f, 'rb').read()
        elif f.endswith('.c'):
            src = open(f, errors='replace').read()
            for m in re.finditer(r'(?:const\s+)?(?:unsigned\s+char|u8)\s+' + REF_ARRAYS + r'\s*\[\]\s*=\s*\{(.*?)\};', src, re.S):
                vals = [int(v, 0) for v in re.findall(r'0[xX][0-9a-fA-F]+|\b\d+\b', m.group(2))]
                if len(vals) > 64:
                    refs[f'{os.path.basename(f)}:{m.group(1)}'] = bytes(v & 255 for v in vals)
    return refs


def code_part(v):
    m = re.search(rb'\x00{32,}|\xff{32,}', v)
    return v[:m.start()] if m else v


def rom_title(d):
    if d[:3] in (b'COP', b' LI'):
        return d[0x24:0x30].decode('ascii', 'replace').strip('\x00 ')
    return '?'


# SNK's library routine that uploads the driver: LD XDE,0x7000 ; LD BC,0x0FFF-ish ; LD XHL,<source>
SNK_LOADER = bytes.fromhex('42007000001ec3ff43')
SNK_RESET = bytes.fromhex('f331c000c3')


def snk_upload(d):
    """sources of the 4 KB block the SNK library copies to the shared RAM (ROM offsets)."""
    out = []
    for o in find_all(d, SNK_LOADER):
        v = int.from_bytes(d[o + len(SNK_LOADER):o + len(SNK_LOADER) + 4], 'little')
        if 0x200000 <= v < 0x200000 + len(d) and v - 0x200000 not in out:
            out.append(v - 0x200000)
    return out


def drivers(d):
    """[(method, rom offset, blob)], primary first: the block SNK's loader uploads, else the
    PSG-write cluster scan; copies found by the SNK reset header follow (games with their own
    upload code, the BIOS, or a copy linked in from the SDK library)."""
    out = [('snk-loader', o, d[o:o + 0x1000]) for o in snk_upload(d)]
    if not out:
        for g in clusters(d):
            r = locate(d, g)
            if r: out.append(('psg-scan', r['start'], d[r['start']:r['start'] + r['size']]))
    for o in find_all(d, SNK_RESET):
        if len(d) - o >= 0x200 and all(abs(o - q) >= 0x100 for _, q, _ in out):
            out.append(('snk-reset', o, d[o:o + 0x1000]))
    return out


def group(found):
    """exact builds first (>= 97 % equal bytes over 0x000-0x5FF, the driver's fixed code area),
    then families: builds whose opcode skeletons are >= 0.45 similar (single linkage)."""
    eq = lambda a, b: sum(x == y for x, y in zip(a[:0x600], b[:0x600])) / 0x600
    builds = []
    for name, blob in found:
        for b in builds:
            if eq(blob, b[0][1]) >= 0.97: b.append((name, blob)); break
        else: builds.append([(name, blob)])
    sk = [shingles(skeleton(b[0][1])) for b in builds]
    fam = list(range(len(builds)))
    root = lambda x: x if fam[x] == x else root(fam[x])
    for x in range(len(builds)):
        for y in range(x):
            if jaccard(sk[x], sk[y]) >= 0.45: fam[root(x)] = root(y)
    fams = {}
    for x in range(len(builds)): fams.setdefault(root(x), []).append(builds[x])
    for k, bl in enumerate(sorted(fams.values(), key=lambda bl: -sum(map(len, bl)))):
        print(f'family {chr(65 + k)}: {sum(map(len, bl))} games, {len(bl)} build(s)')
        for j, b in enumerate(sorted(bl, key=len, reverse=True)):
            print(f'  build {chr(65 + k)}{j + 1} ({len(b)}, md5 of 0x000-0x5FF {hashlib.md5(b[0][1][:0x600]).hexdigest()[:8]}):')
            for name, _ in b: print(f'    {name}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('roms', nargs='+')
    ap.add_argument('--refs')
    ap.add_argument('--dump')
    ap.add_argument('--disasm', type=int, default=0)
    ap.add_argument('--group', action='store_true', help='group all found drivers into families and builds')
    a = ap.parse_args()
    # trailing zeros in a reference are workspace, not code
    refs = {k: shingles(skeleton(code_part(v))) for k, v in (load_refs(a.refs) if a.refs else {}).items()}
    found = []
    for f in a.roms:
        d = open(f, 'rb').read()
        name = os.path.splitext(os.path.basename(f))[0]
        print(f'== {os.path.basename(f)}  title "{rom_title(d)}"  {len(d) >> 10} KB')
        res = drivers(d)
        for method, start, blob in res:
            counts = {k: len(find_all(blob, v)) for k, v in SIGS.items()}
            print(f"  driver at ROM 0x{start:06X} ({method}), {len(blob)} bytes, md5 {hashlib.md5(blob).hexdigest()[:12]}")
            print('   ', ' '.join(f'{k}={v}' for k, v in counts.items()))
            sh = shingles(skeleton(code_part(blob)))
            for rn, rs in sorted(refs.items(), key=lambda kv: -jaccard(sh, kv[1])):
                print(f'    similarity {jaccard(sh, rs):.2f}  {rn}')
            if a.dump:
                os.makedirs(a.dump, exist_ok=True)
                open(os.path.join(a.dump, f'{name}_{start:06X}.z80'), 'wb').write(blob)
            for adr, n, m, s in walk(blob)[:a.disasm]:
                print(f'      {adr:04X}  {blob[adr:adr + n].hex(" "):12s}  {s}')
        if res: found.append((name, res[0][2]))
        else: print('  no Z80 driver found')
    if a.group and found:
        print()
        group(found)


if __name__ == '__main__':
    main()

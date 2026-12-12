#!/usr/bin/env python3
"""Hachiemon's Natsume driver + a native MP2000 player: build a GSF set that plays an MP2000 game's songs.

usage: build.py <Hachiemon set dir> <MP2000 set dir> <out dir> [--table 0x08xxxxxx]

* compiles drv/ (arm-none-eabi-gcc) and appends it to Hachiemon's image at 0x083B0000
* places the MP2000 game's own image, unchanged, at 0x09000000 (the player adds 0x01000000 to its pointers)
* patches play-BGM (0x08069E94) and the VBlank sound calls (0x080007E8/EC)
* writes one minigsf per MP2000 minigsf: Hachiemon's own play-BGM call, with song number 0x100 + n

Nothing from either game is stored in this repo.
"""
import json, os, struct, subprocess, sys, tempfile, zlib, glob

HERE = os.path.dirname(os.path.abspath(__file__))
DRV = os.path.join(HERE, 'drv')
GSF2WAV = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
DONOR_AT = 0x09000000
DRV_AT = 0x083B0000
SONG_LIT = 0x083A862C          # the GSF stub's play-BGM argument (a word literal)
FIRST = 0x100


def read_psf(p):
    b = open(p, 'rb').read()
    assert b[:4] == b'PSF\x22', p
    rs, ps = struct.unpack('<II', b[4:12])
    d = zlib.decompress(b[16 + rs:16 + rs + ps]) if ps else b''
    tags = {}
    t = b[16 + rs + ps:]
    if t.startswith(b'[TAG]'):
        for l in t[5:].decode('utf-8', 'replace').splitlines():
            if '=' in l:
                k, v = l.split('=', 1); tags[k.strip()] = v.strip()
    return d, tags


def write_psf(p, data, tags):
    c = zlib.compress(data, 9)
    t = ('[TAG]' + ''.join('%s=%s\n' % kv for kv in tags.items())).encode() if tags else b''
    open(p, 'wb').write(b'PSF\x22' + struct.pack('<III', 0, len(c), zlib.crc32(c)) + c + t)


def flatten_lib(path):
    """lib chain -> (bytearray image at 0x08000000)."""
    img = bytearray()
    d, t = read_psf(path)
    for k in sorted(k for k in t if k.startswith('_lib')):
        sub = flatten_lib(os.path.join(os.path.dirname(path), t[k]))
        if len(img) < len(sub): img.extend(bytes(len(sub) - len(img)))
        img[:len(sub)] = sub
    if d:
        e, off, size = struct.unpack('<III', d[:12]); off &= 0x1FFFFFF
        if len(img) < off + size: img.extend(bytes(off + size - len(img)))
        img[off:off + size] = d[12:12 + size]
    return img


def build_driver(tmp):
    subprocess.check_call([sys.executable, os.path.join(DRV, 'gen_tables.py'), os.path.join(DRV, 'tables.h')])
    cc = ['arm-none-eabi-gcc', '-mcpu=arm7tdmi', '-mthumb', '-O2', '-ffreestanding', '-fno-builtin',
          '-fno-tree-loop-distribute-patterns', '-nostdlib', '-Wall', '-Wno-unused-function']
    subprocess.check_call(cc + ['-c', os.path.join(DRV, 'mp2k.c'), '-o', os.path.join(tmp, 'mp2k.o')])
    subprocess.check_call(['arm-none-eabi-as', '-mcpu=arm7tdmi', os.path.join(DRV, 'hooks.s'), '-o', os.path.join(tmp, 'hooks.o')])
    elf = os.path.join(tmp, 'drv.elf')
    subprocess.check_call(cc[:3] + ['-nostdlib', '-T', os.path.join(DRV, 'link.ld'), '-o', elf,
                                    os.path.join(tmp, 'hooks.o'), os.path.join(tmp, 'mp2k.o'), '-lgcc'])
    subprocess.check_call(['arm-none-eabi-objcopy', '-O', 'binary', '-j', '.text', '-j', '.iwram', elf, os.path.join(tmp, 'drv.bin')])
    syms = {}
    for l in subprocess.check_output(['arm-none-eabi-nm', elf]).decode().splitlines():
        a, _, n = l.split(); syms[n] = int(a, 16)
    return open(os.path.join(tmp, 'drv.bin'), 'rb').read(), syms


def thumb_bl(at, target):
    off = target - (at + 4)
    assert -0x400000 <= off < 0x400000
    return struct.pack('<HH', 0xF000 | ((off >> 12) & 0x7FF), 0xF800 | ((off >> 1) & 0x7FF))


# ---------------------------------------------------------------- the MP2000 game
def u32(img, a): return struct.unpack_from('<I', img, a - 0x08000000)[0]


def valid_header(img, h):
    o = h - 0x08000000
    if not (0 <= o < len(img) - 8) or h & 3: return False
    nt = img[o]
    if not 1 <= nt <= 16: return False
    vg = u32(img, h + 4)
    if not 0x08000000 <= vg < 0x08000000 + len(img): return False
    for i in range(nt):
        if o + 8 + 4 * i + 4 > len(img): return False
        p = u32(img, h + 8 + 4 * i)
        if not 0x08000000 <= p < 0x08000000 + len(img): return False
    return True


def probe_words(gsf, frames, addr, count):
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, 'p.bin')
        subprocess.check_call([GSF2WAV, '--probe', gsf, out, str(frames), '0', hex(addr), '4', str(count)],
                              stdout=subprocess.DEVNULL)
        raw = open(out, 'rb').read()
    return struct.unpack('<%dI' % (len(raw) // 4), raw)[-count:]


def sound_info(gsf):
    """SoundInfo fields of the running MP2000 game (via the pointer at 0x03007FF0)."""
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, 'p.bin')
        subprocess.check_call([GSF2WAV, '--probe', gsf, out, '120', '0x03007FF0', '0', '4', '3'], stdout=subprocess.DEVNULL)
        w = struct.unpack('<3I', open(out, 'rb').read()[-12:])
    io = probe_words(gsf, 120, 0x04000088, 1)[0] & 0xFFFF
    return {'reverb': (w[1] >> 8) & 0xFF, 'maxChans': (w[1] >> 16) & 0xFF, 'masterVol': (w[1] >> 24) & 0xFF,
            'freq': w[2] & 0xFF, 'daBits': (io >> 14) & 3, 'ident': w[0]}


def song_number(mini):
    d, _ = read_psf(mini)
    if not d: return None
    e, off, size = struct.unpack('<III', d[:12])
    v = int.from_bytes(d[12:12 + min(size, 4)], 'little')
    return v, off, size


def find_table(img, gsfs):
    """The song table: a run of 8-byte entries whose first words are song headers, holding every header
    the set's minigsfs play (found in RAM while they play) at the index their minigsf selects."""
    playing = {}
    for g in gsfs:
        n = song_number(g)[0]
        ram = probe_words(g, 90, 0x03000000, 0x2000) + probe_words(g, 90, 0x02000000, 0x10000)
        hs = {w for w in ram if 0x08000000 <= w < 0x08000000 + len(img) and not w & 3 and valid_header(img, w)}
        playing[g] = (n, hs)
    best = None
    for g, (n, hs) in playing.items():
        for h in hs:
            pat = struct.pack('<I', h)
            i = img.find(pat)
            while i >= 0:
                if i % 4 == 0:
                    t = 0x08000000 + i - 8 * n
                    ok = sum(1 for g2, (n2, hs2) in playing.items()
                             if 0 <= t - 0x08000000 + 8 * n2 < len(img) - 4 and u32(img, t + 8 * n2) in hs2)
                    if best is None or ok > best[0]: best = (ok, t)
                i = img.find(pat, i + 1)
    if not best: raise SystemExit('song table not found')
    return best[1], count_songs(img, best[1]), best[0], len(playing)


def count_songs(img, t):
    """entries up to the last valid header before the table stops holding ROM pointers"""
    n = last = 0
    while t - 0x08000000 + 8 * n + 8 <= len(img) and n < 4096:
        h = u32(img, t + 8 * n)
        if h == 0 and n - last < 256: n += 1; continue         # unused slots (song 0, gaps before jingles)
        if not 0x08000000 <= h < 0x08000000 + len(img): break
        if valid_header(img, h): last = n + 1
        n += 1
    return last


def assemble(himg, blob, blob_at, table, nsongs, delta, freq, max_chans, master_vol, reverb, da_bits):
    """Hachiemon's image + the player (cfg filled in) + hooks + a block of MP2000 data at blob_at."""
    with tempfile.TemporaryDirectory() as td:
        drv, syms = build_driver(td)
    assert len(drv) < 0x40000
    cfg = bytearray(drv[:24])
    assert cfg[:4] == b'MPK2'
    struct.pack_into('<III', cfg, 4, table, nsongs, delta)
    cfg[16:22] = bytes([freq, max_chans, master_vol, reverb, da_bits, 0])
    struct.pack_into('<H', cfg, 22, FIRST)
    drv = bytes(cfg) + drv[24:]
    img = bytearray(himg)
    if len(img) < DRV_AT - 0x08000000 + len(drv): img.extend(bytes(DRV_AT - 0x08000000 + len(drv) - len(img)))
    assert not any(img[DRV_AT - 0x08000000:DRV_AT - 0x08000000 + len(drv)])
    img[DRV_AT - 0x08000000:DRV_AT - 0x08000000 + len(drv)] = drv
    # play-BGM: bx pc / nop / ldr r12,[pc] / bx r12 / .word hook_play|1
    o = 0x08069E94 - 0x08000000
    img[o:o + 16] = struct.pack('<HHIII', 0x4778, 0x46C0, 0xE59FC000, 0xE12FFF1C, syms['hook_play'] | 1)
    o = 0x080007E8 - 0x08000000
    assert img[o:o + 8] == thumb_bl(0x080007E8, 0x08069478) + thumb_bl(0x080007EC, 0x0806866C)
    img[o:o + 8] = thumb_bl(0x080007E8, syms['hook_vblank']) + struct.pack('<HH', 0x46C0, 0x46C0)
    o = blob_at - 0x08000000
    if len(img) < o + len(blob): img.extend(bytes(o + len(blob) - len(img)))
    img[o:o + len(blob)] = blob
    return img, syms, len(drv)


# ---------------------------------------------------------------- main
def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    hset, dset, out = a[:3]
    os.makedirs(out, exist_ok=True)
    hlib = glob.glob(os.path.join(glob.escape(hset), '*.gsflib'))[0]
    himg = flatten_lib(hlib)
    minis = sorted(glob.glob(os.path.join(glob.escape(dset), '*.minigsf')))
    dlibs = {read_psf(m)[1].get('_lib') for m in minis}
    assert len(dlibs) == 1, dlibs
    dimg = flatten_lib(os.path.join(dset, dlibs.pop()))
    end = len(dimg.rstrip(b'\x00'))
    if end > 0x01000000: raise SystemExit('MP2000 image uses %d MB; at most 16 MB fits after Hachiemon' % (end >> 20))
    del dimg[(end + 3) & ~3:]
    if '--table' in sys.argv:
        table = int(sys.argv[sys.argv.index('--table') + 1], 0)
        nsongs = count_songs(dimg, table)
        found = None
    else:
        table, nsongs, ok, tot = find_table(dimg, minis[:6])
        found = (ok, tot)
    si = sound_info(minis[0])
    img, syms, drv_len = assemble(himg, dimg, DONOR_AT, table, nsongs, DONOR_AT - 0x08000000, si['freq'] or 4,
                                  min(si['maxChans'] or 8, 12), si['masterVol'] & 15 or 15, si['reverb'] & 0x7F, si['daBits'])
    libname = 'hachiemon_mp2k.gsflib'
    write_psf(os.path.join(out, libname), struct.pack('<III', 0x08000000, 0x08000000, len(img)) + img, {})
    report = {'table': hex(table), 'songs': nsongs, 'table_check': found, 'soundinfo': si,
              'driver_bytes': drv_len, 'hook_play': hex(syms['hook_play']), 'hook_vblank': hex(syms['hook_vblank']), 'tracks': []}
    for m in minis:
        n = song_number(m)[0]
        d, tags = read_psf(m)
        tags = {k: v for k, v in tags.items() if not k.startswith('_lib')}
        tags = dict({'_lib': libname}, **tags)
        tags['comment'] = 'MP2000 song %d played by Hachiemon\'s Natsume driver + native MP2000 player' % n
        write_psf(os.path.join(out, os.path.basename(m)),
                  struct.pack('<III', 0x08000000, SONG_LIT, 4) + struct.pack('<I', FIRST + n), tags)
        report['tracks'].append({'file': os.path.basename(m), 'song': n})
    json.dump(report, open(os.path.join(out, 'build.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in report.items() if k != 'tracks'}))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Make a GSF set from a ROM that uses Natsume's GBA sound driver.

The game's main loop is replaced, after the game's own hardware and
sound-driver init, by:   movs r0,#SONG ; bl playBGM ; 1: svc 5 ; b 1b   (10 bytes)
(or, with --literal:      ldr r0,=SONG ; bl playBGM ; 1: svc 5 ; b 1b ; .word SONG, 16 bytes,
 word-aligned patch offset; used for the Medarot Ni Core sets).
The driver keeps running from the game's own VBlank interrupt handler.
Each minigsf only overwrites the SONG immediate (1 byte) or literal (4 bytes).

usage: rip_natsume.py <rom.gba> <outdir> <patch_off> <playBGM_addr> <first> <last> [--prefix AGB-XXXX-YYY] [--literal]
                      [--frame-call ADDR]   (older driver revisions update from the main loop, not the
                                             VBlank IRQ: the loop becomes 1: svc 5 ; bl ADDR ; b 1b)
                      [--set ADDR]          (store 1 to the u32 at ADDR first, e.g. a game's "sound on"
                                             flag that gates the driver update in its VBlank handler)

The output contains the full ROM image (no gsfopt pass): keep it private.
"""
import argparse, os, struct, zlib


def bl(src, dst):
    off = (dst - (src + 4)) >> 1
    return struct.pack('<HH', 0xF000 | ((off >> 11) & 0x7FF), 0xF800 | (off & 0x7FF))


def psf(path, data_off, data, tags):
    prog = zlib.compress(struct.pack('<III', 0x08000000, data_off, len(data)) + data, 9)
    with open(path, 'wb') as f:
        f.write(b'PSF\x22' + struct.pack('<III', 0, len(prog), zlib.crc32(prog)) + prog)
        f.write(b'[TAG]' + ''.join(f'{k}={v}\n' for k, v in tags.items()).encode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom'); ap.add_argument('outdir')
    ap.add_argument('patch_off', type=lambda x: int(x, 0)); ap.add_argument('play_bgm', type=lambda x: int(x, 0))
    ap.add_argument('first', type=int); ap.add_argument('last', type=int)
    ap.add_argument('--prefix')
    ap.add_argument('--literal', action='store_true')
    ap.add_argument('--frame-call', type=lambda x: int(x, 0))
    ap.add_argument('--set', type=lambda x: int(x, 0))
    a = ap.parse_args()
    rom = bytearray(open(a.rom, 'rb').read())
    code = rom[0xAC:0xB0].decode()
    prefix = a.prefix or f'AGB-{code}'
    p = a.patch_off
    base = 0x08000000 + p
    if a.literal:
        assert p % 4 == 0, 'patch offset must be word aligned'
        lit = p + 0xC
        patch = struct.pack('<H', 0x4800 | ((lit - ((p + 4) & ~3)) >> 2)) + bl(base + 2, a.play_bgm) \
            + struct.pack('<HHH', 0xDF05, 0xE7FD, 0) + struct.pack('<I', 0)
        song_off, song_fmt = lit, '<I'
    else:
        assert p % 2 == 0 and a.last < 256
        code = b''
        if a.set:
            code += struct.pack('<HHH', 0x4900, 0x2001, 0x6008)        # ldr r1,=ADDR ; movs r0,#1 ; str r0,[r1]
        song_off = p + len(code)
        code += struct.pack('<H', 0x2000) + bl(base + len(code) + 2, a.play_bgm)
        loop = len(code)
        code += struct.pack('<H', 0xDF05)                               # 1: svc 5 (VBlankIntrWait)
        if a.frame_call:
            code += bl(base + len(code), a.frame_call)
        code += struct.pack('<H', 0xE000 | (((loop - (len(code) + 4)) >> 1) & 0x7FF))   # b 1b
        if a.set:
            while (p + len(code)) % 4:
                code += b'\0\0'
            lit = p + len(code)
            code = bytearray(code)
            code[0:2] = struct.pack('<H', 0x4900 | ((lit - ((p + 4) & ~3)) >> 2))
            code = bytes(code) + struct.pack('<I', a.set)
        patch = code
        song_fmt = '<B'
    rom[p:p + len(patch)] = patch
    os.makedirs(a.outdir, exist_ok=True)
    lib = f'{prefix}.gsflib'
    psf(os.path.join(a.outdir, lib), 0x08000000, bytes(rom), {})
    names = []
    for n in range(a.first, a.last + 1):
        fn = f'{prefix}-{n:04d}.minigsf'
        psf(os.path.join(a.outdir, fn), 0x08000000 + song_off, struct.pack(song_fmt, n), {'_lib': lib})
        names.append(fn)
    open(os.path.join(a.outdir, '!playlist.m3u'), 'w').write('\n'.join(names) + '\n')
    print(f'{len(names)} songs -> {a.outdir}')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Make a GSF set from a ROM that uses Natsume's GBA sound driver.

The game's main loop is replaced, after the game's own hardware and
sound-driver init, by:   ldr r0,=SONG ; bl playBGM ; 1: svc 5 ; b 1b
The driver keeps running from the game's own VBlank interrupt handler.
Each minigsf only overwrites the SONG literal.

usage: rip_natsume.py <rom.gba> <outdir> <patch_off> <playBGM_addr> <first> <last> [--prefix AGB-XXXX-YYY]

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
    a = ap.parse_args()
    rom = bytearray(open(a.rom, 'rb').read())
    code = rom[0xAC:0xB0].decode()
    prefix = a.prefix or f'AGB-{code}'
    p = a.patch_off
    assert p % 4 == 0, 'patch offset must be word aligned'
    base = 0x08000000 + p
    lit = p + 0xC
    patch = struct.pack('<H', 0x4800 | ((lit - ((p + 4) & ~3)) >> 2)) + bl(base + 2, a.play_bgm) \
        + struct.pack('<HHH', 0xDF05, 0xE7FD, 0) + struct.pack('<I', 0)
    rom[p:p + len(patch)] = patch
    os.makedirs(a.outdir, exist_ok=True)
    lib = f'{prefix}.gsflib'
    psf(os.path.join(a.outdir, lib), 0x08000000, bytes(rom), {})
    names = []
    for n in range(a.first, a.last + 1):
        fn = f'{prefix}-{n:04d}.minigsf'
        psf(os.path.join(a.outdir, fn), 0x08000000 + lit, struct.pack('<I', n), {'_lib': lib})
        names.append(fn)
    open(os.path.join(a.outdir, '!playlist.m3u'), 'w').write('\n'.join(names) + '\n')
    print(f'{len(names)} songs -> {a.outdir}')


if __name__ == '__main__':
    main()

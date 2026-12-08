#!/usr/bin/env python3
"""Zero every byte of a gsflib that no song touched, like the public GSF rips do.

usage: gsfblank.py in.gsflib out.gsflib cov1.bin [cov2.bin ...]
The cov*.bin files come from tools/gsfcov (one run per song). The first 0x200 bytes
(cartridge header and entry) are always kept: mGBA reads them outside the CPU's load path.
Check the result by rendering every song from both libs and comparing the WAVs byte for byte.
"""
import struct, sys, zlib
import numpy as np

def main():
    src, dst, covs = sys.argv[1], sys.argv[2], sys.argv[3:]
    d = open(src, 'rb').read()
    rs, ps = struct.unpack('<II', d[4:12])
    z = zlib.decompress(d[16 + rs:16 + rs + ps])
    ep, off, n = struct.unpack('<III', z[:12])
    rom = np.frombuffer(z[12:12 + n], np.uint8).copy()
    c = np.zeros(1 << 25, np.uint8)
    for f in covs:
        c |= np.fromfile(f, np.uint8)
    o = off & 0x1FFFFFF
    keep = c[o:o + n].astype(bool)
    keep[:0x200] = True
    rom[~keep] = 0
    rom = rom[:int(np.nonzero(rom)[0][-1]) + 1]
    prog = zlib.compress(struct.pack('<III', ep, off, len(rom)) + rom.tobytes(), 9)
    with open(dst, 'wb') as f:
        f.write(b'PSF\x22' + struct.pack('<III', 0, len(prog), zlib.crc32(prog)) + prog + d[16 + rs + ps:])
    print(f'kept {int((rom != 0).sum())} non-zero bytes; {len(prog) // 1024} KB compressed')

if __name__ == '__main__':
    main()

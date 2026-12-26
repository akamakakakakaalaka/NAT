"""host.py <Ty 2 rom> <Ty 2 gsflib> <out dir> <rom>…: puts the music of every game that uses the Engine Software GBA driver on one running driver, as <out>/<game>/<song>.minigsf
The driver is the same machine code in every game and a bank has no absolute address in it, so one rip that starts the driver can play them all: the bank is appended to its image and the pointer to its own bank changed.
Host: Ty the Tasmanian Tiger 2 with the start-up patch of its GSF rip (the rip itself has all code blanked that its own songs do not need; 18 voices; its mixing rate, at 0x320, is lowered from 13378 to 5734 Hz, so that 16 channels never run out of time: only the voices are read, not the sound): the pointer lies at 0x324, the song number at 0x278.
That game keeps room for 8 channels and 128 instruments only; its memory function (0xb5594) is replaced by one with room for 16 and 512, in work RAM that is free while music plays."""
import os, sys, struct, zlib, re, glob
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.dirname(os.path.dirname(H)) + '/tools/trace']
from bank import music, song
from psf import load
POINTER, SONG, AT = 0x324, 0x278, 0x800000; ROOM = 0xb5594, struct.pack('<4HI', 0x02C0, 0x4901, 0x1A08, 0x4770, 0x03006000)            # lsls r0, #11; ldr r1, =03006000; subs r0, r1, r0; bx lr


def gsf(path, off, data, **tags):
    c = zlib.compress(struct.pack('<3I', 0x08000000, off, len(data)) + data, 1); open(path, 'wb').write(b'PSF\x22' + struct.pack('<3I', 0, len(c), zlib.crc32(c)) + c + b'[TAG]' + ''.join('%s=%s\n' % t for t in tags.items()).encode())


def name(f): return re.sub(r' \((USA|Europe|France|En,|Proto|Beta).*', '', os.path.splitext(os.path.basename(f))[0]).strip()


def one(a):
    rom, lib, out, f = a; b = open(f, 'rb').read(); g = name(f); K = music(b); im = bytearray(open(rom, 'rb').read()[:AT].ljust(AT, b'\0')); u = load(lib)[2]
    for i in range(min(len(u), AT)):
        if u[i] and u[i] != im[i]: im[i] = u[i]
    im[POINTER:POINTER + 4] = struct.pack('<I', 0x08000000 + AT); im[0x320:0x324] = struct.pack('<I', 0x1666); im[ROOM[0]:ROOM[0] + len(ROOM[1])] = ROOM[1]; n = 0
    for j, k in enumerate(K):
        d = '%s/%s%s' % (out, g, ' #%d' % (j + 1) if len(K) > 1 else ''); os.makedirs(d, exist_ok=True); end = max([k['end']] + [song(b, k, i)['end'] for i in range(len(k['songs']))]); gsf(d + '/bank.gsflib', 0x08000000, bytes(im) + b[k['p']:end + 0x40000])
        for i in range(len(k['songs'])): gsf(d + '/%03d.minigsf' % i, 0x08000000 + SONG, bytes([i]), _lib='bank.gsflib'); n += 1
    return g, len(K), n


if __name__ == '__main__':
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(one, [(*sys.argv[1:4], f) for f in sys.argv[4:]]): print(*r, sep='\t')

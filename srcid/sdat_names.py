"""Name the SWAR (wave archive) at a given offset of a 2SF set's NDS image, via the SDAT symbol table."""
import sys, os, glob, struct, tempfile, subprocess, shutil
sys.path.insert(0, '.')
import extx, refetch
def rom_of(path):
    plat, sub = path.split('/', 1)
    it = [i for i in refetch.cat(plat) if i['path'] == sub][0]
    f = refetch.fetch(it['href']); t = tempfile.mkdtemp(dir='tmp'); rom = bytearray()
    try:
        subprocess.run(['7z', 'x', '-y', '-o' + t, f], capture_output=True)
        for g in sorted(glob.glob(t + '/**/*', recursive=True)):
            if os.path.isfile(g):
                b = open(g, 'rb').read()
                if b[:3] == b'PSF':
                    ver, res, prog, tags = extx.psf(b)
                    if ver == 0x24: extx.nds_rom(prog, rom)
    finally: shutil.rmtree(t, ignore_errors=True)
    return bytes(rom)
def swar_names(r):
    out = {}; s = r.find(b'SDAT')
    while s >= 0:
        try:
            symb, _, info, _, fat = struct.unpack_from('<IIIII', r, s + 0x10)
            if r[s + fat:s + fat + 4] == b'FAT ' and r[s + info:s + info + 4] == b'INFO':
                nf = struct.unpack_from('<I', r, s + fat + 8)[0]
                fo = [struct.unpack_from('<II', r, s + fat + 12 + 16 * i) for i in range(nf)]
                wi = struct.unpack_from('<I', r, s + info + 8 + 4 * 3)[0]; I = s + info + wi
                n = struct.unpack_from('<I', r, I)[0]
                names = {}
                if symb and r[s + symb:s + symb + 4] == b'SYMB':
                    ws = struct.unpack_from('<I', r, s + symb + 8 + 4 * 3)[0]; W = s + symb + ws
                    nn = struct.unpack_from('<I', r, W)[0]
                    for i in range(nn):
                        o = struct.unpack_from('<I', r, W + 4 + 4 * i)[0]
                        if o: e = r.find(b'\0', s + symb + o); names[i] = r[s + symb + o:e].decode('latin1')
                for i in range(n):
                    eo = struct.unpack_from('<I', r, I + 4 + 4 * i)[0]
                    if not eo: continue
                    fid = struct.unpack_from('<H', r, s + info + eo)[0]
                    if fid < nf: out[s + fo[fid][0]] = names.get(i, f'WAVEARC_{i}')
        except Exception as e: print('ERR', e)
        s = r.find(b'SDAT', s + 4)
    return out
if __name__ == '__main__':
    r = rom_of(sys.argv[1]); N = swar_names(r)
    for p, nm in sorted(N.items()): print(hex(p), nm)

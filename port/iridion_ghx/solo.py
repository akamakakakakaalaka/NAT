"""channel-solo renders of Iridion 3D songs on the real engine (other channels pointed at an empty pattern)."""
import sys, os, struct, zlib, shutil, subprocess, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gax1
GSF2WAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'gsf2wav')
def write_lib(path, rom_bytes):
    data = bytes(rom_bytes).rstrip(b'\0'); data += bytes(-len(data) % 4)
    prog = zlib.compress(struct.pack('<III', 0x08000000, 0x08000000, len(data)) + data, 6)
    open(path, 'wb').write(b'PSF\x22' + struct.pack('<III', 0, len(prog), zlib.crc32(prog)) + prog)
def solo_renders(setdir, outdir, songs=None, seconds_cap=120):
    rom = gax1.Rom(setdir + '/AGB-AI3E-USA.gsflib')
    res = {}
    for name, p in gax1.song_pointers(setdir):
        if songs and name[:2] not in songs: continue
        s = gax1.song(rom, p); rows, ev, _ = gax1.timeline(s, max_passes=1)
        secs = min(seconds_cap, (rows[-1][2] + rows[-1][3]) / 59.7275 + 1)
        # an empty pattern: any nonzero byte within 64 KB after the sequence base
        base = s['seq'] - 0x08000000
        emp = next(o for o in range(0, 0xFFFF) if rom.b[base + o])
        top = gax1.handler(rom, rom.u32(p + 4))
        chh = [gax1.handler(rom, rom.u32(top['children'] + 4 * c)) for c in range(top['nchild'])]
        for c in range(len(chh)):
            if not any(e['note'] for e in ev[c]): continue
            d = f'{outdir}/{name[:2]}_{c}'; os.makedirs(d, exist_ok=True)
            b = bytearray(rom.b)
            for k, h in enumerate(chh):
                if k == c: continue
                for q in range(s['patterns']):
                    struct.pack_into('<H', b, h['data'] - 0x08000000 + 4 * q, emp)
            write_lib(f'{d}/AGB-AI3E-USA.gsflib', b)
            shutil.copy(f'{setdir}/{name}.minigsf', f'{d}/s.minigsf')
            subprocess.run([GSF2WAV, f'{d}/s.minigsf', f'{d}/s.wav', '22050', '%.2f' % secs, '0'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.remove(f'{d}/AGB-AI3E-USA.gsflib')
        res[name] = len(chh)
    return res
if __name__ == '__main__':
    print(solo_renders(sys.argv[1], sys.argv[2], sys.argv[3:] or None))

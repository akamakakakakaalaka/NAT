#!/usr/bin/env python3
"""Render each MP2000 track of a song on its own (reference levels for the port).
usage: mp2k_solo.py <set_dir> <gsflib> <song_table> <song_no> <minigsf> <outdir> [seconds]"""
import os, struct, subprocess, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'trace'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from psf import load
from rip_natsume import psf

def main():
    sdir, lib, table, n, mini, outd = sys.argv[1:7]
    secs = sys.argv[7] if len(sys.argv) > 7 else '30'
    table, n = int(table, 0), int(n)
    os.makedirs(outd, exist_ok=True)
    ep, off, d, t = load(lib); d = bytearray(d)
    B = 0x08000000
    h = struct.unpack('<I', d[table + 8 * n - B: table + 8 * n - B + 4])[0]
    nt = d[h - B]
    ptrs = [struct.unpack('<I', d[h + 8 + 4 * i - B: h + 12 + 4 * i - B])[0] for i in range(nt)]
    e2, o2, md, mt = load(mini)
    # the tempo command lives in one track (usually track 0); a solo starts with a stub that sets the
    # song's first tempo and jumps into the track, so every solo plays at the real speed
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import mp2k
    rom = mp2k.Rom(bytes(d))
    tempo = None
    for tp in ptrs:
        for ev in mp2k.parse_track(rom, tp)['events']:
            if ev[1] == 'tempo' and (tempo is None or ev[0] < tempo[0]): tempo = (ev[0], ev[2])
    for i in range(nt):
        e = bytearray(d)
        blob = (bytes([0xBB, tempo[1]]) if tempo else b'') + b'\xB2' + struct.pack('<I', ptrs[i])
        if len(e) + 16 <= 0x2000000:
            while len(e) % 4: e.append(0)
            stub = B + len(e); e += blob
        else:                       # full-size ROM: use the padding at its end
            pad = e[-1]
            o = len(e) - 64
            assert all(x == pad for x in e[o:]), 'no free space for the tempo stub'
            stub = B + o; e[o:o + len(blob)] = blob
        e[h - B] = 1; e[h + 8 - B:h + 12 - B] = struct.pack('<I', stub)
        psf(os.path.join(outd, 'lib.gsflib'), 0x08000000, bytes(e), {})
        psf(os.path.join(outd, f't{i}.minigsf'), o2, md, {'_lib': 'lib.gsflib'})
        subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'gsf2wav'),
                        os.path.join(outd, f't{i}.minigsf'), os.path.join(outd, f't{i}.wav'), '48000', secs, '0'], capture_output=True)
        os.remove(os.path.join(outd, f't{i}.minigsf'))
    os.remove(os.path.join(outd, 'lib.gsflib'))
    print(nt, 'tracks rendered')

if __name__ == '__main__':
    main()

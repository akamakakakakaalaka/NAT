#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""GSF sets for games on GAX Sound Engine 1.99 (1.99d, 1.99f), which no ripper drives directly.

    python3 gax/gaxrip_v1.py ROM OUTDIR [--name NAME]

The engine API of GAX 1.99 is not known well enough to call it from a GSF driver, so this
rips the way JoshW's Iridion 3D and Earthworm Jim sets do: it lets the game itself run and
makes it play the chosen song.

  * Songs are found like GAX 2.x "music entries" (a handler count and handler pointers). The
    1.99d song header has no volume field, so its pointers start at +0x08 (layout from
    GaXM / BinarySerializer.Audio.GBA, byvar); 1.99f already has the 2.x layout.
  * Every 4-aligned word in the ROM that holds a song entry's address (song tables and literal
    pools) is pointed at one proxy slot in the ROM's padding. The gsflib carries that ROM.
  * Each minigsf writes its song's entry into the proxy slot. An entry is only absolute handler
    pointers, so a copy works anywhere. Whatever song the game starts first is then this song.
  * The game boots with no input until it starts music. The moment the renders of two different
    songs first differ is the music start; it is written as `skip` (tools/gsf2wav discards that
    much lead-in; `length` stays measured from power-on).
"""
import argparse, os, re, struct, subprocess, sys, tempfile, wave

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gaxrip import u16, u32, is_rom, ROM, handler_v2, info_text, version, psf, safe   # noqa: E402

GSF2WAV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools', 'gsf2wav')


def header_v1(rom, o, has_volume):
    if o < 0 or o + 0x20 >= len(rom): return None
    nch, rows, pats = u16(rom, o), u16(rom, o + 2), u16(rom, o + 4)
    if not (1 <= nch <= 32 and rows < 0x200 and pats < 0x100): return None
    b = o + (0x0C if has_volume else 0x08)
    seq, ins, smp = u32(rom, b), u32(rom, b + 4), u32(rom, b + 8)
    if not all(is_rom(x) and x - ROM < len(rom) for x in (seq, ins, smp)): return None
    if not is_rom(u32(rom, ins - ROM)): return None
    return nch


def songs(rom, has_volume):
    out = []
    for o in range(0, len(rom) - 0x24, 4):
        n = u32(rom, o)
        if not 4 <= n <= 35 or rom[o + 7] not in (8, 9): continue
        hs = [u32(rom, o + 4 + 4 * i) for i in range(n)]
        if not all(is_rom(h) or (i == 2 and h == 0) for i, h in enumerate(hs)): continue
        pat, sh = handler_v2(rom, hs[0] - ROM), handler_v2(rom, hs[1] - ROM)
        if not pat or not sh: continue
        nch = header_v1(rom, sh['data'] - ROM, has_volume)
        if not nch: continue
        name, artist = info_text(rom, min(h['data'] for h in pat['linked']) - ROM) if pat['linked'] else ('', '')
        out.append(dict(addr=ROM + o, size=4 + 4 * n, channels=nch, name=name, artist=artist))
    return out


def level_track(path, secs, rate=16384):
    fd, w = tempfile.mkstemp(suffix='.wav'); os.close(fd)
    subprocess.run([GSF2WAV, path, w, str(rate), str(secs), '0'], capture_output=True)
    with wave.open(w) as f: data = f.readframes(f.getnframes())
    os.remove(w)
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('rom'); ap.add_argument('outdir'); ap.add_argument('--name')
    ap.add_argument('--probe', type=float, default=150, help='seconds to boot while looking for the music start')
    a = ap.parse_args()
    rom = bytearray(open(a.rom, 'rb').read())
    vt, (major, minor, vnum) = version(bytes(rom))
    if not vt.startswith('GAX Sound Engine v1.99'): sys.exit(f'not GAX 1.99: {vt!r}')
    ss = songs(bytes(rom), 'f' in vt.split()[3])
    if not ss: sys.exit('no songs found')
    addrs = {s['addr'] for s in ss}
    refs = [o for o in range(0, len(rom) - 3, 4) if u32(rom, o) in addrs]
    print(f'{vt}: {len(ss)} songs, {len(refs)} references to them')
    # proxy slot in the padding at the end of the ROM, or past the end
    need = max(s['size'] for s in ss) + 0x40
    tail = len(rom)
    while tail > 0 and rom[tail - 1] in (0xFF, 0x00) and rom[tail - 1] == rom[-1]: tail -= 1
    tail = (tail + 0x103) & ~0xFF
    if len(rom) - tail >= need: proxy = tail
    else: proxy = len(rom); rom += b'\xff' * need
    for o in refs: struct.pack_into('<I', rom, o, ROM + proxy)
    first = ss[0]
    rom[proxy:proxy + first['size']] = rom[first['addr'] - ROM:first['addr'] - ROM + first['size']]
    name = a.name or os.path.splitext(os.path.basename(a.rom))[0]
    os.makedirs(a.outdir, exist_ok=True)
    lib = name + '.gsflib'
    psf(os.path.join(a.outdir, lib), ROM, rom)
    files = []
    for s in ss:
        entry = bytes(rom[s['addr'] - ROM:s['addr'] - ROM + s['size']])
        fn = (safe(s['name']) if s['name'] else f'{name}-{s["addr"]:08x}') + '.minigsf'
        if fn in files: fn = fn[:-8] + f'-{s["addr"]:08x}.minigsf'
        tags = {'_lib': lib, 'gsfby': 'gaxrip_v1 (song-entry redirection)'}
        if s['name']: tags['title'] = s['name']
        if s['artist']: tags['artist'] = s['artist']
        psf(os.path.join(a.outdir, fn), ROM + proxy, entry, tags)
        files.append(fn)
    # music start: first sample where the two most different-sized songs' renders part
    pair = sorted(range(len(ss)), key=lambda i: ss[i]['channels'])
    x = level_track(os.path.join(a.outdir, files[pair[0]]), a.probe)
    y = level_track(os.path.join(a.outdir, files[pair[-1]]), a.probe)
    d = next((i for i in range(0, min(len(x), len(y)), 4) if x[i:i + 4] != y[i:i + 4]), None)
    if d is None:
        print('  the game played no redirected song within the probe time; no skip set')
        skip = 0.0
    else:
        skip = max(0.0, d / 4 / 16384 - 0.02)
        print(f'  music starts {skip:.2f} s after power-on')
    for fn in files:
        p = os.path.join(a.outdir, fn)
        b = open(p, 'rb').read()
        if skip: open(p, 'wb').write(b + f'skip={skip:.3f}\n'.encode())
    print(f'proxy entry at {ROM + proxy:#x}; {len(files)} minigsf written to {a.outdir}')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""MIDI + SoundFont -> MusicPlayer2000 song, injected into an MP2000 game's gsflib.

usage: mid2mp2k.py <mid> <sf2> <host.gsflib> <song_table> <slot> <out_dir> [name]

The song is written in m4a bytecode (24 ticks per quarter) with a new voicegroup built from the SoundFont:
  * every melodic MIDI channel gets a keysplit instrument whose sub-voices are the SF2 zones its notes use
    (the zone's root key, fine tune and attenuation; 16-bit PCM -> signed 8-bit, loop end = sample end);
  * channel 10 gets a drum kit, one DirectSound voice per key, played at that key;
  * SF2 volume envelopes become m4a ADSR bytes (attack per frame, decay / release as a per-frame multiplier,
    sustain level), at 59.73 frames per second;
  * CC7 and velocity are squared (the GM / FluidSynth curve) because m4a scales linearly; CC10 -> PAN;
    pitch wheel -> BEND with BENDR 2.
The new song header replaces song <slot> of the host's table. The host's own engine then plays it, which is
also how the other drivers' converters (natsume_port.py, mp2k2ochiai.py, gun_arr) read it: as an MP2000 song.
Writes <out_dir>/<name>.gsflib (the host lib with the song appended at the end of the ROM), a minigsf that
plays it (copied from any host minigsf with the song number replaced) and <name>.json.
"""
import json, math, os, struct, sys, glob, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'midi_gax'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
sys.path.insert(0, os.path.join(HERE, '..'))
import midi_notes, wdszones, psf, mp2k

B = 0x08000000
FPS = 16777216 / 280896
LEN = mp2k.LEN
TPQ = 24


def tc_secs(tc): return 0.0 if tc <= -12000 else 2 ** (tc / 1200.0)


def adsr(z, drum=False):
    a_s = tc_secs(z['attack']) + tc_secs(z['delay'])
    a = 255 if a_s < 0.5 / FPS else max(1, min(255, int(round(255 / (a_s * FPS)))))
    sus_cb = max(0, min(1440, z['sustain']))
    s = int(round(255 * 10 ** (-sus_cb / 200.0)))
    def mult(tc, span_db=96.0):
        t = tc_secs(tc)
        if t <= 0: return 0
        db = span_db / (t * FPS)
        return max(0, min(255, int(round(256 * 10 ** (-db / 20.0)))))
    d = mult(z['decay']) if s < 255 else 255
    if s >= 255: d = 255
    r = mult(z['release'])
    if z['release'] <= -12000 or r < 128: r = max(r, 128)       # FluidSynth's minimum release is ~ a few ms
    return (a, d, s, r)


def pcm8(z, S, gain):
    raw = S.pcm(z)
    import numpy as np
    x = np.frombuffer(raw, '<i2').astype(np.float64) * gain / 256.0
    loop = z['mode'] in (1, 3)
    end = len(x)
    if loop:
        le = z['le'] - z['start']; ls = z['ls'] - z['start']
        end = max(ls + 1, min(le, len(x)))
        x = x[:end]
    y = np.clip(np.round(x), -128, 127).astype(np.int8).tobytes()
    ls = (z['ls'] - z['start']) if loop else 0
    return y, loop, max(0, ls)


def wait_bytes(n):
    out = b''
    while n > 0:
        i = max(j for j in range(len(LEN)) if LEN[j] <= min(n, 96))
        out += bytes([0x80 + i]); n -= LEN[i]
    return out


def note_bytes(key, vel, d):
    """(bytes, needs_eot) for a note of d ticks."""
    best = None
    for i in range(1, len(LEN)):
        g = d - LEN[i]
        if 0 <= g <= 3: best = (i, g)
    if best and d <= 99:
        i, g = best
        b = bytes([0xD0 + i - 1, key, vel]) + (bytes([g]) if g else b'')
        return b, False
    return bytes([0xCF, key, vel]), True


class Builder:
    def __init__(s, rom):
        s.d = bytearray(rom)
        s.base = len(s.d)
        while len(s.d) % 16: s.d.append(0)
    def add(s, blob, align=4):
        while len(s.d) % align: s.d.append(0)
        a = B + len(s.d); s.d.extend(blob); return a
    def put32(s, a, v): s.d[a - B:a - B + 4] = struct.pack('<I', v)


def convert(mid, sf2, rom, table, slot, mixgain=1.0):
    import mido
    M = midi_notes.load(mid); S = wdszones.SF(sf2)
    bpm = 120.0
    for e in mido.MidiFile(mid).tracks[0]:
        if e.type == 'set_tempo': bpm = 60e6 / e.tempo; break
    q = M['tpq'] / TPQ
    T = lambda t: int(round(t / q))
    bld = Builder(rom)
    samples = {}                    # (sample id, gain) -> address
    def sample_addr(z, gain):
        k = (z['sample'], z['start'], round(gain, 4))
        if k in samples: return samples[k]
        y, loop, ls = pcm8(z, S, gain)
        tune = z['coarse'] * 100 + z['fine'] + z['corr']
        freq = z['rate'] * 2 ** ((60 - z['root']) / 12.0 + tune / 1200.0)
        hdr = struct.pack('<IIII', 0x40000000 if loop else 0, int(round(freq * 1024)), ls, len(y))
        samples[k] = bld.add(hdr + y + b'\x00'); return samples[k]
    def dsvoice(z, key=60, drum=False):
        gain = 10 ** (-z['atten'] / 200.0)          # SF2 attenuation baked into the 8-bit sample (cB)
        a = sample_addr(z, gain)
        p = z['pan']
        pan = 0x80 | max(0, min(127, 64 + int(round(p * 64 / 500)))) if p else 0
        return struct.pack('<BBBBI', 0, key, 0, pan, a) + bytes(adsr(z, drum))
    chans = sorted({n['ch'] for n in M['notes']})
    vg = bytearray(12 * 128)
    prog_of = {}
    info = {}
    for i, c in enumerate(chans):
        drum = c == 9
        bank = M['banks'].get(c, {}).get(0, 0); prog = M['progs'].get(c, 0)
        notes = [n for n in M['notes'] if n['ch'] == c]
        if drum:
            kit = bytearray(12 * 128)
            used = {}
            for n in notes:
                zs = S.find(bank, prog, n['note'], 100, drum=True)
                if zs: used[n['note']] = zs[0]
            for k, z in used.items(): kit[12 * k:12 * k + 12] = dsvoice(z, k, True)
            ka = bld.add(bytes(kit))
            vg[12 * i:12 * i + 12] = struct.pack('<BBBBI', 0x80, 0, 0, 0, ka) + b'\0\0\0\0'
            info[c] = dict(kind='drums', keys=len(used), names=sorted({z['sname'] for z in used.values()}))
        else:
            vel = int(sorted(n['vel'] for n in notes)[len(notes) // 2])
            zl = []
            keymap = {}
            for n in notes:
                zs = S.find(bank, prog, n['note'], vel)
                if not zs: continue
                z = min(zs, key=lambda z: abs(z['pan']))
                kz = (z['sample'], z['start'], z['root'])
                if kz not in [x[0] for x in zl]: zl.append((kz, z))
                keymap[n['note']] = [x[0] for x in zl].index(kz)
            # every key gets the zone whose key range covers it (or the nearest used one)
            sub = bytearray(12 * len(zl))
            for j, (_, z) in enumerate(zl): sub[12 * j:12 * j + 12] = dsvoice(z)
            sa = bld.add(bytes(sub))
            tbl = bytearray(128)
            for k in range(128):
                cand = [j for j, (_, z) in enumerate(zl) if z['kr'][0] <= k <= z['kr'][1]]
                tbl[k] = cand[0] if cand else min(range(len(zl)), key=lambda j: min(abs(k - zl[j][1]['kr'][0]), abs(k - zl[j][1]['kr'][1])))
            for k, j in keymap.items(): tbl[k] = j
            ta = bld.add(bytes(tbl))
            vg[12 * i:12 * i + 12] = struct.pack('<BBBBI', 0x40, 0, 0, 0, sa) + struct.pack('<I', ta)
            info[c] = dict(kind='melodic', prog=prog, zones=[z['sname'] for _, z in zl])
        prog_of[c] = i
    vga = bld.add(bytes(vg))
    tracks = []
    for c in chans:
        ev = collections.defaultdict(list)     # tick -> [(order, bytes)]
        ctl = M['ctl'].get(c, [])
        cc7 = [v for (t, k, v) in ctl if k == 7]; cc10 = [v for (t, k, v) in ctl if k == 10]
        head = b''
        if c == chans[0]: head += bytes([0xBB, max(1, min(255, int(round(bpm / 2))))])
        head += bytes([0xBD, prog_of[c], 0xC1, 2])
        vol = cc7[0] if cc7 else 100
        head += bytes([0xBE, max(0, min(127, int(round(127 * (vol / 127) ** 2 * mixgain))))])
        head += bytes([0xBF, cc10[0] if cc10 else 64])
        for (t, k, v) in ctl:
            if k == 7 and t > 0: ev[T(t)].append((0, bytes([0xBE, int(round(127 * (v / 127) ** 2 * mixgain))])))
            if k == 10 and t > 0: ev[T(t)].append((0, bytes([0xBF, v])))
        last_b = None
        for (t, v) in M['bends'].get(c, []):
            b = max(-64, min(63, int(round(v / 8192 * 64))))
            if b != last_b: ev[T(t)].append((1, bytes([0xC0, 0x40 + b]))); last_b = b
        for n in M['notes']:
            if n['ch'] != c: continue
            t0 = T(n['t']); d = max(1, T(n['t'] + n['dur']) - t0)
            v = max(1, min(127, int(round(127 * (n['vel'] / 127) ** 2))))
            b, eot = note_bytes(n['note'], v, d)
            ev[t0].append((3, b))
            if eot: ev[t0 + d].append((2, bytes([0xCE, n['note']])))
        out = bytearray(head); cur = 0
        for t in sorted(ev):
            out += wait_bytes(t - cur); cur = t
            for _, b in sorted(ev[t], key=lambda x: x[0]): out += b
        out += b'\xB1'
        tracks.append(bytes(out))
    tptr = [bld.add(t) for t in tracks]
    hdr = struct.pack('<BBBBI', len(tracks), 0, 0x7F, 0, vga) + b''.join(struct.pack('<I', p) for p in tptr)
    ha = bld.add(hdr)
    old = struct.unpack('<I', bld.d[table + 8 * slot - B:table + 8 * slot - B + 4])[0]
    bld.put32(table + 8 * slot, ha)
    # music player index: keep the slot's own player (bytes 4-5 of the table entry)
    return bld, dict(header=hex(ha), replaced=hex(old), voicegroup=hex(vga), samples=len(samples), bpm=bpm,
                     channels={str(c): info[c] for c in chans}, rom_bytes=len(bld.d) - bld.base,
                     ticks=max(T(n['t'] + n['dur']) for n in M['notes']))


def main():
    mid, sf2, lib, table, slot, outdir = sys.argv[1:7]
    name = sys.argv[7] if len(sys.argv) > 7 else 'passport_mp2k'
    table = int(table, 0); slot = int(slot, 0)
    ep, off, rom, tags = psf.load(lib)
    assert off == B
    bld, info = convert(mid, sf2, rom, table, slot, float(os.environ.get('MIXGAIN', 1.0)))
    os.makedirs(outdir, exist_ok=True)
    libname = name + '.gsflib'
    write_psf(os.path.join(outdir, libname), B, bytes(bld.d))
    # minigsf: copy a host minigsf (same offset / width), write the slot number
    hostdir = os.path.dirname(os.path.abspath(lib))
    mini = sorted(glob.glob(os.path.join(glob.escape(hostdir), '*.minigsf')))[0]
    _, moff, mdata, _ = psf.load(mini)
    data = slot.to_bytes(len(mdata), 'little')
    write_psf(os.path.join(outdir, name + '.minigsf'), moff, data, {'_lib': libname, 'title': name, 'length': '3:00', 'fade': '5'})
    info.update(minigsf_offset=hex(moff), minigsf_width=len(mdata), host_minigsf=os.path.basename(mini))
    json.dump(info, open(os.path.join(outdir, name + '.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != 'channels'}))


def write_psf(path, offset, data, tags=None):
    import zlib
    prog = struct.pack('<III', 0x08000000, offset, len(data)) + data
    z = zlib.compress(prog, 6)
    out = b'PSF\x22' + struct.pack('<III', 0, len(z), zlib.crc32(z)) + z
    if tags: out += b'[TAG]' + ''.join(f'{k}={v}\n' for k, v in tags.items()).encode('utf-8')
    open(path, 'wb').write(out)


if __name__ == '__main__':
    main()

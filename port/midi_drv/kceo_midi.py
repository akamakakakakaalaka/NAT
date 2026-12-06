#!/usr/bin/env python3
"""MIDI + SoundFont -> a KCE Osaka-style arrangement on MP2000, modelled on the closest KCE Osaka song.

usage: kceo_midi.py <mid> <sf2> <host.gsflib> <song_table> <slot> <out_dir>

The model is J-League Pocket's track 19 (AGB-AJPJ-JPN-0019), the KCE Osaka song closest to Passport on
every MIDI statistic (kceo_nearest.py). KCE Osaka's own sequencer writes MP2000's mixer channels and the
PSG directly, one sound per channel; track 19 uses them like this (measured from the transcript):
  * PCM channel 0: the lead (organ, sine lead; a crash now and then), held legato;
  * PCM channel 1: the middle line (strings, synth brass, trumpet, crowd), one note at a time;
  * PCM channel 2: the bass (picked bass), notes cut at about 0.85 of the time to the next note;
  * PCM channel 3: kick and snare on the same channel;
  * noise: the hats, a 2-frame hit at level 2-3 (NR43 0x01) with a 1-frame tail (NR43 0x00), and open
    hats of ~20 frames (NR43 0x10);
  * wave channel: short mid-register chord notes at low level; KCE Osaka plays chords on the PSG as fast
    arpeggios (1-2 frame steps);
  * at most 4 PCM voices at once, dry, notes cut a frame or two after key-off.
Passport's parts go to those channels by role and priority (each channel is monophonic, the higher
priority part takes it), all PCM notes keep their WDS samples. The song is MP2000 bytecode, one MP2000
track per KCE Osaka channel, played by the host's own MP2000 engine (a KCE Osaka MP2000 game: K-1 Pocket
Grand Prix), since the variant's own sequencer format is not documented.
"""
import collections, json, math, os, struct, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'midi_gax')); sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
import midi_notes, wdszones, psf
import mid2mp2k as M2

B = 0x08000000
TPQ = 24
HAT = {42: ('ch', 79), 44: ('ch', 79), 46: ('oh', 76), 54: ('tamb', 78), 69: ('shk', 80), 70: ('shk', 80)}
WAVE = bytes.fromhex('0123456789ABCDEFFEDCBA9876543210')       # triangle, as KCE Osaka's wave parts sound
# track: (name, sources in priority order)
PLAN = {0: ('lead', [4, 6, 8]), 1: ('mid', [7, 5, 3]), 2: ('bass', [1, 2]), 3: ('drums', [9])}


def main():
    mid, sf2, lib, table, slot, outdir = sys.argv[1:7]
    table = int(table, 0); slot = int(slot, 0)
    import mido
    MM = midi_notes.load(mid); S = wdszones.SF(sf2)
    bpm = 120.0
    for e in mido.MidiFile(mid).tracks[0]:
        if e.type == 'set_tempo': bpm = 60e6 / e.tempo; break
    q = MM['tpq'] / TPQ; T = lambda t: int(round(t / q))
    ep, off, rom, tags = psf.load(lib)
    bld = M2.Builder(rom)
    cc7 = {c: ([v for (t, k, v) in L if k == 7] or [100])[0] for c, L in MM['ctl'].items()}
    cc10 = {c: ([v for (t, k, v) in L if k == 10] or [64])[0] for c, L in MM['ctl'].items()}
    notes = [dict(ch=n['ch'], key=n['note'], vel=n['vel'], t0=T(n['t']), t1=max(T(n['t']) + 1, T(n['t'] + n['dur']))) for n in MM['notes']]
    # ---------------------------------------------------------------- voicegroup
    samples = {}
    def sample_addr(z):
        k = (z['sample'], z['start'])
        if k in samples: return samples[k]
        gain = 10 ** (-z['atten'] / 200.0)
        y, loop, ls = M2.pcm8(z, S, gain)
        tune = z['coarse'] * 100 + z['fine'] + z['corr']
        freq = z['rate'] * 2 ** ((60 - z['root']) / 12.0 + tune / 1200.0)
        samples[k] = bld.add(struct.pack('<IIII', 0x40000000 if loop else 0, int(round(freq * 1024)), ls, len(y)) + y + b'\0')
        return samples[k]
    def ds(z, key=60, role='mel'):
        a, d, s, r = M2.adsr(z)
        r = {'bass': 150, 'drums': 200, 'lead': 190, 'mid': 170}.get(role, 170)     # KCE Osaka: notes stop within a frame or two
        if role == 'drums': a, d, s, r = 255, 255, 255, 230
        return struct.pack('<BBBBI', 0, key, 0, 0, sample_addr(z)) + bytes((a, d, s, r))
    # plain DirectSound voices only, one per SF2 zone: the host's rip keeps no keysplit, drum-kit, pan or
    # bend-range code (JoshW's sets zero whatever the game never runs), so each note selects its zone's voice
    vg = bytearray(12 * 128); vidx = {}
    role_of = {c: PLAN[t][0] for t in PLAN for c in PLAN[t][1]}
    def voice_for(n):
        c = n['ch']; bank = MM['banks'].get(c, {}).get(0, 0); p = MM['progs'].get(c, 0)
        zs = S.find(bank, p, n['key'], 100 if c == 9 else n['vel'], drum=c == 9)
        if not zs: return None
        z = min(zs, key=lambda z: abs(z['pan']))
        role = 'drums' if c == 9 else role_of.get(c, 'mel')
        k = (z['sample'], z['start'], z['root'], role)
        if k not in vidx:
            i = len(vidx); assert i < 118
            vg[12 * i:12 * i + 12] = ds(z, 60, role); vidx[k] = i
        return vidx[k]
    for n in notes:
        if n['ch'] == 9 and n['key'] in HAT: continue
        n['voice'] = voice_for(n)
    notes = [n for n in notes if n.get('voice') is not None or (n['ch'] == 9 and n['key'] in HAT) or n['ch'] == 0]
    WV, NZ = 120, 121
    wa = bld.add(WAVE)
    vg[12 * WV:12 * WV + 12] = struct.pack('<BBBBI', 3, 60, 0, 0, wa) + bytes((0, 0, 15, 0))          # wave: held, cut at key-off
    vg[12 * NZ:12 * NZ + 12] = struct.pack('<BBBBI', 4, 60, 0, 0, 0) + bytes((0, 1, 0, 0))           # noise: one level a frame
    vga = bld.add(bytes(vg))
    # ---------------------------------------------------------------- channel allocation (monophonic channels, priorities)
    tracks = collections.defaultdict(list)       # track -> notes (dict with t0, t1, ch, key, vel, prog)
    stats = collections.Counter()
    def place(tr, n, pr):
        L = tracks[tr]
        if L and L[-1]['t1'] > n['t0']:
            last = L[-1]
            if last['pr'] < pr: return False                      # the channel is held by a higher-priority part
            if last['t0'] == n['t0']:
                if last['pr'] == pr and last['key'] >= n['key']: return False    # a chord: the top note stays
                L.pop()
            else:
                last['t1'] = n['t0']
        L.append(dict(n, pr=pr)); return True
    order = sorted(notes, key=lambda n: (n['t0'], -n['key']))
    for n in order:
        c = n['ch']
        if c == 9:
            if n['key'] in HAT: tracks[5].append(dict(n, pr=0)); stats['noise'] += 1; continue
            pr = 0 if n['key'] in (35, 36) else 1 if n['key'] in (38, 40, 37, 39) else 2
            if place(3, n, pr): stats['pcm_drums'] += 1
            else: stats['drums_dropped'] += 1
            continue
        if c == 0:
            tracks[4].append(dict(n, pr=0)); stats['wave'] += 1; continue      # the piano's chords -> wave arpeggio
        done = False
        for tr, (role, src) in PLAN.items():
            if c in src and place(tr, n, src.index(c)): done = True; stats[role] += 1; break
        if not done and role_of.get(c) == 'lead' and place(1, n, 0): done = True; stats['lead_on_mid'] += 1
        if not done: stats['dropped'] += 1
    # gates: lead and middle line legato (up to a 16th gap), bass at 0.85 of the time to the next note
    for tr in (0, 1, 2):
        L = sorted(tracks[tr], key=lambda n: n['t0']); tracks[tr] = L
        for a, b in zip(L, L[1:]):
            gap = b['t0'] - a['t1']
            if tr in (0, 1) and 0 < gap <= TPQ // 4: a['t1'] = b['t0']
            if tr == 2: a['t1'] = max(a['t0'] + 1, min(a['t1'], a['t0'] + int(round(0.85 * (b['t0'] - a['t0'])))))
    # wave: chords as a 2-tick arpeggio (KCE Osaka's fast PSG arpeggio), single notes held
    W = sorted(tracks[4], key=lambda n: n['t0']); wave_ev = []
    by = collections.defaultdict(list)
    for n in W: by[n['t0']].append(n)
    starts = sorted(by)
    for i, t0 in enumerate(starts):
        ch = sorted({n['key'] for n in by[t0]}); t1 = max(n['t1'] for n in by[t0])
        if i + 1 < len(starts): t1 = min(t1, starts[i + 1])
        vel = max(n['vel'] for n in by[t0])
        if len(ch) == 1: wave_ev.append(dict(t0=t0, t1=t1, key=ch[0], vel=vel)); continue
        t = t0; j = 0
        while t < t1:
            wave_ev.append(dict(t0=t, t1=min(t + 2, t1), key=ch[j % len(ch)], vel=vel)); t += 2; j += 1
    tracks[4] = wave_ev
    # ---------------------------------------------------------------- encode
    def vlin(v, c): return max(1, min(127, int(round(127 * (v / 127) ** 2))))
    out_tracks = []
    only = [int(x) for x in os.environ['KCEO_ONLY'].split(',')] if os.environ.get('KCEO_ONLY') else range(6)   # solo renders
    for tr in range(6):
        L = sorted(tracks[tr], key=lambda n: n['t0']) if tr in only else []
        if not L: continue
        ev = collections.defaultdict(list)
        head = bytes([0xBC, 0])                     # KEYSH 0 first, as the host's own tracks do
        if not out_tracks: head += bytes([0xBB, int(round(bpm / 2))])
        if tr == 4:
            head += bytes([0xBD, WV, 0xBE, 56])
        elif tr == 5:
            head += bytes([0xBD, NZ, 0xBE, 100])
        else:
            head += bytes([0xBE, 127])
        cur_prog = None; cur_vol = None
        for n in L:
            t0, t1 = n['t0'], max(n['t0'] + 1, n['t1'])
            if tr < 4:
                c = n['ch']
                if n['voice'] != cur_prog: ev[t0].append((0, bytes([0xBD, n['voice']]))); cur_prog = n['voice']
                v = int(round(127 * (cc7.get(c, 100) / 127) ** 2))
                if v != cur_vol: ev[t0].append((0, bytes([0xBE, v]))); cur_vol = v
                b, eot = M2.note_bytes(n['key'], vlin(n['vel'], c), t1 - t0)
            elif tr == 4:
                b, eot = M2.note_bytes(n['key'], max(20, vlin(n['vel'], 0)), t1 - t0)
            else:
                kind, key = HAT[n['key']]
                length = {'ch': 2, 'shk': 2, 'tamb': 3, 'oh': 16}[kind]
                lvl = {'ch': 40, 'shk': 30, 'tamb': 45, 'oh': 40}[kind]
                v = max(8, min(127, int(round(lvl * (0.5 + n['vel'] / 127)))))
                b, eot = M2.note_bytes(key, v, length); t1 = t0 + length
            ev[t0].append((3, b))
            if eot: ev[t1].append((2, bytes([0xCE, b[1]])))
        out = bytearray(head); cur = 0
        for t in sorted(ev):
            out += M2.wait_bytes(t - cur); cur = t
            for _, b in sorted(ev[t], key=lambda x: x[0]): out += b
        out += b'\xB1'
        out_tracks.append(bytes(out))
    tp = [bld.add(t) for t in out_tracks]
    ha = bld.add(struct.pack('<BBBBI', len(tp), 0, 0x7F, 0, vga) + b''.join(struct.pack('<I', p) for p in tp))
    bld.put32(table + 8 * slot, ha)
    os.makedirs(outdir, exist_ok=True)
    M2.write_psf(os.path.join(outdir, 'passport_kceo.gsflib'), B, bytes(bld.d))
    mini = sorted(glob.glob(os.path.join(glob.escape(os.path.dirname(os.path.abspath(lib))), '*.minigsf')))[0]
    _, moff, mdata, _ = psf.load(mini)
    M2.write_psf(os.path.join(outdir, 'passport_kceo.minigsf'), moff, slot.to_bytes(len(mdata), 'little'),
                 {'_lib': 'passport_kceo.gsflib', 'title': 'Passport (KCE Osaka style, WDS samples)', 'length': '1:55', 'fade': '0'})
    info = dict(header=hex(ha), samples=len(samples), stats=dict(stats), tracks={tr: len(tracks[tr]) for tr in range(6)})
    json.dump(info, open(os.path.join(outdir, 'passport_kceo.json'), 'w'), indent=1)
    print(json.dumps(info))


if __name__ == '__main__':
    main()

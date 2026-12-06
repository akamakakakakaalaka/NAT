#!/usr/bin/env python3
"""MIDI + SoundFont -> the 2002 GUN driver (Konami KCEJ), in the style of Groove Adventure Rave.

usage: gun_midi.py <mid> <sf2> <host set dir> <out dir> [host code, default ARVJ]

Every DirectSound note plays a SoundFont sample, added to the host's instrument table (gunhost.py). The
samples are stored the way GUN stores its own: resampled to the rate the driver plays an instrument at
(rate field 2048 = about 10.02 kHz, measured on the driver), at their recorded pitch, transposed by
`B` notes.

Rave's own habits (measured over its 29 songs, see the README):
  * PSG carries a lot: pulse 1 the lead (vibrato F1 10 after a delay, pitch bends F2), pulse 2 a second
    line, the wave channel the synth bass with stepwise C decays, the noise channel the hats and shakers
    as volume scripts (one D to set the noise, then C steps 6-4-2-1-0 two frames apart; open hats and
    cymbals ring down from 9 over ~60 frames);
  * DirectSound: track 4 kick / snare at volume 15, track 5 the other drums, tracks 6 and 7 the pitched
    PCM parts, 8 and 9 for overflow; note volumes near the top, software envelopes as C steps;
  * every track is monophonic: notes are allocated one by one, by part priority.
"""
import collections, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'midi_gax')); sys.path.insert(0, os.path.join(HERE, '..', 'gun_arr'))
import midi_notes, wdszones, gun, gunhost
import mid2mp2k

FPS = 59.7275
R0 = 10020.0                        # Hz at rate field 2048, transpose 0 (measured)
WAVE_V = float(os.environ.get("GUN_WAVE_V", 6))
NOISE_KEYS = {42: 'ch', 44: 'ch', 46: 'oh', 54: 'tamb', 69: 'shk', 70: 'shk', 51: 'ride', 59: 'ride', 53: 'ride'}
PULSE1, PULSE2, WAVE, NOISE = 0, 1, 2, 3
DRUM_A, DRUM_B = 4, 5
MEL = [6, 7, 8, 9]


def resample(x, src, dst):
    import scipy.signal as sg
    from fractions import Fraction
    fr = Fraction(dst / src).limit_denominator(512)
    return sg.resample_poly(x, fr.numerator, fr.denominator)


def env_levels(z, frames_on, peak, release=True, cap=600):
    """SF2 volume envelope -> linear level per frame (0..1 * peak) while held, then the release."""
    a, d, s, r = mid2mp2k.adsr(z)
    out = []; e = 0.0; t = 0
    while t < min(frames_on, cap):
        if e < 1.0 and a < 255: e = min(1.0, e + a / 255.0)
        elif e < 1.0: e = 1.0
        elif d < 255 and e > s / 255.0: e = max(s / 255.0, e * d / 256.0)
        out.append(e); t += 1
        if e <= 0.004: break
    if release:
        rel = max(r, 160)                         # GUN cuts notes quickly; keep at most a short tail
        for _ in range(12):
            e *= rel / 256.0
            if e < 0.03: break
            out.append(e)
    return [peak * v for v in out]


def main():
    mid, sf2, hostdir, outdir = sys.argv[1:5]
    code = sys.argv[5] if len(sys.argv) > 5 else 'ARVJ'
    import mido
    M = midi_notes.load(mid); S = wdszones.SF(sf2)
    spb = 0.5
    for e in mido.MidiFile(mid).tracks[0]:
        if e.type == 'set_tempo': spb = e.tempo / 1e6; break
    F = lambda t: int(round(t / M['tpq'] * spb * FPS)) + 4
    cc7 = {c: ([v for (t, k, v) in L if k == 7] or [100])[0] for c, L in M['ctl'].items()}
    H = gun.HOSTS[code]
    hrom = gun.load_psf(os.path.join(hostdir, H['lib']))[1]
    bank = gunhost.Bank(hrom)
    insts = {}                                    # zone key -> (instrument index, base midi, rms, loop)
    def instrument(z):
        k = (z['sample'], z['start'], z['root'])
        if k in insts: return insts[k]
        x = np.frombuffer(S.pcm(z), '<i2').astype(np.float64) / 256.0 * 10 ** (-z['atten'] / 200.0)
        loop = z['mode'] in (1, 3)
        ls = le = None
        if loop:
            ls = z['ls'] - z['start']; le = min(len(x), z['le'] - z['start'])
            body = x[ls:le]
            x = np.concatenate([x[:le]] + [body] * max(1, int(0.25 * z['rate'] / max(1, len(body)))))   # room for resampling
        tune = z['coarse'] * 100 + z['fine'] + z['corr']
        y = resample(x, z['rate'] * 2 ** (-tune / 1200.0), R0)
        y = np.clip(np.round(y * 1.0), -128, 127).astype(np.int8)
        lp = None
        if loop:
            lp = int(round(ls * R0 / z['rate'])); n_loop = max(2, int(round((le - ls) * R0 / z['rate'])))
            y = y[:lp + n_loop]
        rms = float(np.sqrt(np.mean(y[:max(32, int(R0 * 0.3))].astype(float) ** 2))) or 20.0
        idx = bank.add(y.tobytes(), lp)
        insts[k] = (idx, z['root'], rms, loop)
        return insts[k]

    # ---- note list with roles
    roles = {}                                     # channel -> role
    for c in {n['ch'] for n in M['notes']}:
        p = M['progs'].get(c, 0)
        roles[c] = ('drums' if c == 9 else 'lead' if 80 <= p <= 87 else 'bass' if 32 <= p <= 39 else 'mel')
    # Rave: the PSG carries the lead (square lead -> pulse 1), a second line on pulse 2 and the synth bass on the wave
    psg_of = {}
    leads = [c for c in roles if roles[c] == 'lead']
    if leads: psg_of[leads[0]] = PULSE1
    synb = [c for c in roles if roles[c] == 'bass' and M['progs'].get(c, 0) in (38, 39)]
    if synb: psg_of[synb[0]] = WAVE
    polys = [c for c in roles if 88 <= M['progs'].get(c, 0) <= 95]
    if polys: psg_of[polys[0]] = PULSE2            # the pad's top voice on pulse 2, the rest on DirectSound
    prio = {'drums': 0, 'bass': 1, 'lead': 2, 'mel': 3}
    vel_lvl = lambda n: (n['vel'] / 127) ** 2 * (cc7.get(n['ch'], 100) / 127) ** 2
    notes = []
    for n in M['notes']:
        c = n['ch']; f0 = F(n['t']); f1 = max(f0 + 1, F(n['t'] + n['dur']))
        d = dict(ch=c, key=n['note'], f0=f0, f1=f1, lvl=vel_lvl(n), role=roles[c])
        if c == 9 and n['note'] in NOISE_KEYS:
            d['dest'] = 'noise'; d['nk'] = NOISE_KEYS[n['note']]
        elif c in psg_of and psg_of[c] != PULSE2:
            d['dest'] = 'psg'; d['tr'] = psg_of[c]
        else:
            zs = S.find(M['banks'].get(c, {}).get(0, 0), M['progs'].get(c, 0), n['note'], n['vel'], drum=c == 9)
            if not zs: continue
            d['z'] = min(zs, key=lambda z: abs(z['pan'])); d['dest'] = 'ds'
        notes.append(d)
    # pulse 2: the highest note of each pad chord
    if polys:
        pc = polys[0]
        by = collections.defaultdict(list)
        for d in notes:
            if d['ch'] == pc: by[d['f0']].append(d)
        for f, L in by.items():
            top = max(L, key=lambda d: d['key']); top['dest'] = 'psg'; top['tr'] = PULSE2
    # levels: DS nibble = level x sample loudness, one song gain so the loudest notes reach 15
    for d in notes:
        if d['dest'] == 'ds':
            idx, base, rms, loop = instrument(d['z'])
            d['inst'], d['base'], d['raw'] = idx, base, d['lvl'] * rms
    raw = [d['raw'] for d in notes if d['dest'] == 'ds']
    gain = 15.0 / max(1e-6, float(np.percentile(raw, 97)))
    T = [gun.Track() for _ in range(10)]
    busy = [-1] * 10; last = {}
    stats = collections.Counter()
    placed = collections.defaultdict(list)
    order = sorted(notes, key=lambda d: (d['f0'], prio[d['role']], -d['key']))
    bends = {c: [(F(t), v) for t, v in L] for c, L in M['bends'].items()}
    for d in order:
        f0, f1 = d['f0'], d['f1']
        if d['dest'] == 'noise':
            placed[NOISE].append(d); busy[NOISE] = max(busy[NOISE], f0 + 2); stats['noise'] += 1; continue
        if d['dest'] == 'psg':
            tr = d['tr']
            if busy[tr] > f0 and placed[tr] and placed[tr][-1]['f0'] == f0: stats['psg_chord_dropped'] += 1; continue
            placed[tr].append(d); busy[tr] = f1; stats['psg'] += 1; continue
        z = d['z']
        if d['role'] == 'drums':
            k = d['key']
            pref = [DRUM_A, DRUM_B] if k in (35, 36, 38, 40, 37, 39) else [DRUM_B, DRUM_A]
            pref += [9, 8]
            dur = f0 + max(2, min(90, f1 - f0 + 20))
        else:
            pref = MEL + [DRUM_B]
            dur = f1
        lt = last.get(d['ch'])
        cand = ([lt] if lt in pref else []) + [t for t in pref if t != lt]
        tr = next((t for t in cand if busy[t] <= f0), None)
        if tr is None and d['role'] != 'drums':
            if d['role'] in ('bass', 'lead', 'mel') and len(placed) and d['f1'] - f0 >= 10:
                tr = next((t for t in (PULSE2,) if busy[t] <= f0 and d['ch'] not in psg_of), None)
                if tr is not None:
                    d = dict(d, dest='psg', tr=tr); placed[tr].append(d); busy[tr] = f1; stats['to_pulse'] += 1; continue
            # steal the DS track whose note started earliest (a drum's ring-out first)
            cands = [t for t in pref if t in MEL + [DRUM_B]]
            tr = min(cands, key=lambda t: (placed[t][-1]['role'] != 'drums', placed[t][-1]['f0'] if placed[t] else -1))
            stats['stolen'] += 1
        elif tr is None:
            tr = min((DRUM_A, DRUM_B), key=lambda t: placed[t][-1]['f0'] if placed[t] else -1); stats['drum_stolen'] += 1
        last[d['ch']] = tr
        d['ring'] = dur
        placed[tr].append(d); busy[tr] = dur; stats['ds'] += 1
    end = max(d['f1'] for d in notes) + 60
    # ---- write
    for tr, L in placed.items():
        L.sort(key=lambda d: (d['f0'], -d['key']))
        first = True
        for j, d in enumerate(L):
            nxt = next((e['f0'] for e in L[j + 1:] if e['f0'] > d['f0']), None)
            if j + 1 < len(L) and L[j + 1]['f0'] == d['f0']: continue      # same-frame duplicates: keep the last (highest priority sort)
            a = d['f0']
            if tr == NOISE:
                start = {'ch': 6, 'oh': 9, 'tamb': 7, 'shk': 4, 'ride': 7}[d['nk']]
                start = max(1, min(15, int(round(start * (0.55 + 0.6 * math.sqrt(d['lvl']))))))
                nz = {'ch': 6, 'oh': 9, 'tamb': 6, 'shk': 4, 'ride': 9}[d['nk']]
                steps = {'ch': 2, 'shk': 2, 'tamb': 3, 'oh': 6, 'ride': 8}[d['nk']]
                lim = (nxt - a) if nxt else 200
                if first or d['nk'] != getattr(T[tr], '_nk', None):
                    T[tr].psg(a, start, nz, first); T[tr]._nk = d['nk']; first = False
                else:
                    T[tr].vol(a, start)
                v = start; t = a
                while v > 0 and t + steps < a + lim:
                    v = v - 2 if v > 4 else v - 1
                    t += steps; T[tr].vol(t, max(0, v))
                if t + 2 < a + lim: T[tr].off(t + 2)
                continue
            if d['dest'] == 'psg':
                b = min(d['f1'], nxt) if nxt else d['f1']
                pn = d['key'] - 36
                while pn < 0: pn += 12
                while pn > 63: pn -= 12
                if tr == WAVE:
                    v0 = max(5, min(15, int(round(WAVE_V + 4 * math.sqrt(d["lvl"])))))
                    T[tr].psg(a, v0, pn, first); first = False
                    v = v0; t = a + 4
                    while t < b - 1 and v > v0 - 4:                    # Rave's wave bass: a C step every 3-4 frames
                        v -= 1; T[tr].vol(t, v); t += 3 + (v & 1)
                else:
                    v0 = max(2, min(8, int(round(3 + 5 * math.sqrt(d['lvl'])))))
                    T[tr].psg(a, v0, pn, first); first = False
                    if b - a >= 30 and tr == PULSE1:
                        T[tr].add(a + 20, [0xF1, 10]); T[tr]._vib = True     # delayed vibrato, as Rave's leads
                    if b - a >= 24:                                         # slow decay of a held pulse note
                        v = v0; t = a + 18
                        while t < b - 1 and v > max(2, v0 - 3):
                            v -= 1; T[tr].vol(t, v); t += 18
                    if d['ch'] in bends:
                        for (bt, bv) in bends[d['ch']]:
                            if a <= bt < b: T[tr].add(bt, [0xF2, max(0, min(127, 0x40 + int(round(bv / 8192 * 64))))])
                if nxt is None or nxt > b:
                    if getattr(T[tr], '_vib', False): T[tr].add(b, [0xF1, 0]); T[tr]._vib = False
                    T[tr].off(b)
                continue
            # DirectSound
            b_hold = d['f1'] if d['role'] != 'drums' else d['f0'] + 1
            stop = nxt if nxt else end
            lv = env_levels(d['z'], b_hold - a, min(15.0, d['raw'] * gain))
            if d['role'] == 'drums' and not insts[(d['z']['sample'], d['z']['start'], d['z']['root'])][3]:
                lv = [lv[0]] * min(stop - a, 120)                     # one-shot drums play out at their own decay
            tr_ = d['key'] - d['base']
            if d['role'] == 'drums': tr_ = d['key'] - d['z']['root']
            if not -30 <= tr_ <= 30: stats['out_of_range'] += 1
            tr_ = max(-30, min(30, tr_))
            nib = [max(0, min(15, int(round(v)))) for v in lv]
            T[tr].note(a, max(1, nib[0]), d['inst'], tr_)
            cur = nib[0]; t_end = a + len(nib)
            for i, v in enumerate(nib[1:], 1):
                if a + i >= stop: break
                if v != cur: T[tr].vol(a + i, v); cur = v
            if t_end < stop or (nxt is None):
                T[tr].off(min(t_end, stop) if nxt else t_end)
    used = [i for i in range(10) if T[i].ev]
    tails = {i: 0xFD for i in range(10)}
    tails[min(used)] = 0xFF
    for i in range(10): T[i].ev.sort(key=lambda e: e[0])
    tags = lambda i: {'title': 'Passport (GUN driver, WDS samples)', 'game': 'Passport (GUN driver arrangement)',
                      'artist': 'arr. for the Konami KCEJ GUN driver (Groove Adventure Rave style)',
                      'length': f"{int((end / FPS) // 60)}:{(end / FPS) % 60:06.3f}", 'fade': '0'}
    names, info = gunhost.build_set(code, hostdir, os.path.join(outdir), [(T, end, tails)], bank, 'passport_gun', tags)
    info.update(stats=dict(stats), gain=gain, end_frames=end, notes=len(notes),
                tracks={i: len(T[i].ev) for i in range(10)})
    json.dump(info, open(os.path.join(outdir, 'passport_gun.json'), 'w'), indent=1)
    print(json.dumps(info))


if __name__ == '__main__':
    main()

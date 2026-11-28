#!/usr/bin/env python3
"""Arrange MP2000 songs for the Ochiai GBA driver, in the style of Magical Houshin (Quintet, 2002).

usage: mp2k2ochiai.py <mp2k.gsflib> <song_table> <mp2k_set_dir> <host_lib_dir> <out_dir> [songs]

Channels (as in Magical Houshin): 0 square 1, 1 square 2, 2 wave (bass), 3 noise (hats, Magical Houshin's
own noise macros), 4 PCM A (lead/melodic samples), 5 PCM B (drum samples).

What is kept from the original: notes, timing, tempo, loop point, the MP2000 square duties and wave
shapes, every DirectSound sample (at its own 10.5 kHz rate, loops kept seamless).
What is changed to the Quintet style:
  * PCM is one sample per FIFO (no software mixer): the strongest melodic PCM part takes PCM A, other
    PCM notes go to PCM B when no drum plays, then to free square time, else they are dropped.
  * PCM volume is the driver's two steps (50 % / 100 %); square and wave are kept quiet against PCM.
  * Squares: the Magical Houshin duty "pluck" (DE), a delayed vibrato (DF), envelopes that breathe
    (sustain capped at 80 %), and the house echo: a longer note gives up its last 16th to a quieter
    copy of itself panned to alternating sides.
  * Hard L/R/C panning only (the driver writes NR51 / FIFO enable bits).
"""
import json, math, os, struct, sys, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import mp2k
import ochiai_seq as Q
import ochiai_host as H
from ochiai_write import split_ticks

PCM_K_MAX = 49           # entries 50-52 of the driver's PCM pitch table are broken
SQ_GAIN, WAVE_GAIN = 1.05, 1.1
PCM_RATE_CAP = 13379      # Quintet-style lo-fi: samples played higher are stored decimated
PCM_SCALE = 0.75          # MP2000 velocity*volume -> PCM amplitude
PCM_LEVELS = [(b, g) for b in (1, 0) for g in (1.0, 0.71, 0.5)]   # (driver volume bit, baked gain)
# fewer sample variants when a song would need more than the driver's 128 sample slots
BUDGET_LEVELS = [PCM_LEVELS, [(b, g) for b in (1, 0) for g in (1.0, 0.5)], [(1, 1.0), (0, 1.0)], [(1, 1.0), (0, 1.0)]]
SPILL = os.environ.get('OCHIAI_SPILL', '1') == '1'          # melodic PCM onto free square time
ECHO_ON = os.environ.get('OCHIAI_ECHO', '1') == '1'
ECHO = 24                 # echo length in driver ticks (a 16th note)
NOISE_MACRO = {38: 5, 39: 3, 40: 4}      # MP2000 noise drum key -> Magical Houshin noise macro
DUTY_PLUCK = {0: (0, 1), 1: (1, 2), 2: (2, 1)}   # MP2000 duty -> DE start/end duty (Magical Houshin presets)


# ----------------------------------------------------------------------------------------------
# MP2000 side

def song_notes(rom, header):
    """notes: dict(tick, key, vel, len, voice, vol, pan, trk, mod); tempo events; loop/end ticks."""
    notes, tempos, loops, ends = [], [], [], []
    for ti, tp in enumerate(header['tracks']):
        t = mp2k.parse_track(rom, tp)
        if t['looped']: loops.append(t['loop_tick'])
        ends.append(t['end_tick'])
        prog, vol, pan, keysh, mod = 0, 100, 64, 0, 0
        for e in t['events']:
            k = e[1]
            if k == 'voice': prog = e[2]
            elif k == 'vol': vol = e[2]
            elif k == 'pan': pan = e[2]
            elif k == 'keysh': keysh = e[2] - 256 if e[2] > 127 else e[2]
            elif k == 'mod': mod = e[2]
            elif k == 'tempo': tempos.append((e[0], e[2]))
            elif k == 'note':
                key = e[2] + keysh
                v = mp2k.resolve(rom, header['voicegroup'], prog, max(0, min(127, e[2])))
                notes.append(dict(tick=e[0], key=key, vel=e[3], len=max(1, e[4]), voice=v, vol=vol,
                                  pan=pan, trk=ti, mod=mod, held=len(e) > 5 and e[5]))
    end = max(ends) if ends else 0
    loop = min(loops) if loops else None
    return notes, sorted(set(tempos)), loop, end


def classify(n):
    v = n['voice']; t = v['type'] & 7
    if t == 0:
        if not v['ptr']: return None
        return 'pcm_drum' if v.get('drum') else 'pcm'
    return {1: 'sq1', 2: 'sq2', 3: 'wave', 4: 'noise'}.get(t)


# ----------------------------------------------------------------------------------------------
# instrument banks (shared by all songs of the set)

class Bank:
    def __init__(self, rom, mh_waves):
        self.rom = rom
        self.samples = []            # (rate, bytes)
        self.sidx = {}               # (ptr, shift) -> (index, e7)
        cnt = struct.unpack('<H', mh_waves[:2])[0]
        self.waves = [mh_waves[2 + 16 * i:18 + 16 * i] for i in range(cnt)]
        self.widx = {}

    def wave(self, ptr):
        if ptr not in self.widx:
            self.widx[ptr] = len(self.waves)
            self.waves.append(self.rom.d[ptr - mp2k.B:ptr - mp2k.B + 16])
        return self.widx[ptr]

    def wave_chunk(self):
        return struct.pack('<H', len(self.waves)) + b''.join(self.waves)

    def sample(self, ptr, shift, gain=1.0, dec=1):
        """record for MP2000 sample ptr played `shift` octaves lower than its rate (rate * 2**shift),
        scaled by gain and decimated by dec (low-passed, stored at rate/dec). Returns (index, E7 args)."""
        key = (ptr, shift, gain, dec)
        if key in self.sidx: return self.sidx[key]
        s = mp2k.sample(self.rom, ptr)
        data = np.frombuffer(s['data'], np.int8).astype(np.float32) * gain
        ls = s['loop_start']
        rate = s['rate'] * 2 ** shift
        if s['loop'] and s['size'] - ls >= 8:
            pcm, rate, e7 = make_loop(lowpass(data, dec) if dec > 1 else data, ls, rate, dec)
        else:
            pcm = decimate(data, dec) if dec > 1 else data
            rate /= dec
            e7 = (0, 0, 0)
        L = len(pcm)
        rec = record_size_for(L)
        out = np.zeros(rec - 6, np.float32); out[:L] = pcm
        self.samples.append((int(round(rate)), np.clip(np.round(out), -128, 127).astype(np.int8).tobytes()))
        self.sidx[key] = (len(self.samples) - 1, e7)
        return self.sidx[key]


def lowpass(x, d):
    """windowed-sinc low-pass with cutoff 0.45/d (before keeping every d-th sample)."""
    n = 16 * d + 1
    t = np.arange(n) - n // 2
    h = np.sinc(0.9 * t / d) * np.hamming(n); h /= h.sum()
    return np.convolve(x, h, mode='same')


def decimate(x, d):
    return lowpass(x, d)[::d]


def drv_len(rec):
    """the driver's playable length for a record of `rec` bytes (header included)."""
    return ((rec - 64) * 994) // 1000


def record_size_for(L):
    """smallest even record size whose driver length is >= L (and equal to L when possible)."""
    rec = 64 + (L * 1000 + 993) // 994
    while drv_len(rec) < L: rec += 1
    if rec % 2: rec += 1
    return rec


def make_loop(data, ls, rate, dec=1):
    """unroll and resample so the loop lands exactly on the driver's percent positions:
    total driver length 100*U, loop from c*U to 100*U, loop region = whole periods.
    dec > 1 also lowers the sample rate by that factor (data must already be low-passed).
    Returns (pcm, new_rate, (0, 100, c))."""
    N = len(data); P = N - ls
    ls_full, P_full = ls, P
    ls, P = ls / dec, P / dec                      # plan in decimated units
    k = max(1, math.ceil(0.5 * ls / P))
    c = min(95, max(1, math.ceil(100 * ls / (ls + k * P))))
    U = max(1, round(k * P / (100 - c)))
    f = U * (100 - c) / (k * P)                 # resampling factor (period P -> P*f)
    while c * U < ls * f - 1e-9: c += 1; f = U * (100 - c) / (k * P)
    total = 100 * U
    # resample: new sample x is at x/f in decimated units = x*dec/f in the original (periodic past ls)
    x = np.arange(total + 2) * dec / f
    xi = np.where(x < ls_full, x, ls_full + np.mod(x - ls_full, P_full))
    i0 = np.floor(xi).astype(int); fr = xi - i0
    i1 = i0 + 1
    i1 = np.where(i1 >= N, ls_full + (i1 - N), i1)
    pcm = data[np.clip(i0, 0, N - 1)] * (1 - fr) + data[np.clip(i1, 0, N - 1)] * fr
    # pad: record padding must keep the driver length exactly 100*U
    rec = record_size_for(total)
    if drv_len(rec) != total:
        for r in range(rec, rec + 16, 2):
            if drv_len(r) == total: rec = r; break
    return pcm[:total], rate * f / dec, (0, 100, c)


# ----------------------------------------------------------------------------------------------
# allocation onto the six monophonic channels

class Chan:
    def __init__(self): self.iv = []           # (start, end, note)
    def free(self, a, b, slack=0):
        for s, e, _ in self.iv:
            if s < b and a < e - slack: return False
        return True
    def window(self, a, b):
        """end of the free time from a (<= b), or None if something is sounding at a."""
        end = b
        for s, e, _ in self.iv:
            if s <= a < e: return None
            if a < s < end: end = s
        return end
    def put(self, a, b, n):
        # monophonic: a new note cuts whatever is still sounding
        out = []
        for s, e, m in self.iv:
            if s < b and a < e:
                if s < a: out.append((s, a, m))
            else: out.append((s, e, m))
        out.append((a, b, n)); out.sort(key=lambda x: x[0]); self.iv = out


def sample_ticks(rom, n, raw):
    """how long the note's sample really sounds, in MP2000 ticks (one-shot samples), or None (looping)."""
    v = n['voice']
    s = mp2k.sample(rom, v['ptr'])
    if s['loop']: return None
    fixed = bool(v['type'] & 8)
    K = v['key'] if v.get('drum') and not fixed else n['key']
    rate = s['rate'] * (1 if fixed else 2 ** ((K - 60) / 12))
    return max(1, int(s['size'] / rate * 59.7275 * raw / 75))


def allocate(notes, rom, raw, strategy='lead,energy'):
    order_mode, score_mode = strategy.split(',')
    ch = [Chan() for _ in range(6)]
    stats = dict(pcm=0, pcm_a=0, pcm_b=0, pcm_sq=0, pcm_wave=0, partial=0, dropped=0)
    # fixed-hardware parts first, in time order (newer note cuts older)
    for n in sorted(notes, key=lambda n: (n['tick'], -n['key'])):
        c = classify(n); n['cls'] = c
        a, b = n['tick'], n['tick'] + n['len']
        if c == 'sq1': ch[0].put(a, b, n)
        elif c == 'sq2': ch[1].put(a, b, n)
        elif c == 'wave': ch[2].put(a, b, n)
        elif c == 'noise': ch[3].put(a, b, dict(n, len=min(n['len'], 24)))
    # PCM notes ring for their sample's length (a rest on a PCM track stops the sample)
    for n in notes:
        if n['cls'] in ('pcm', 'pcm_drum'):
            st = sample_ticks(rom, n, raw)
            n['ring'] = max(n['len'], min(st, 96)) if st else n['len'] + 6
    mel = [n for n in notes if n['cls'] == 'pcm']
    score = {}
    for n in mel:
        w = n['len'] if score_mode == 'energy' else 24        # 'count': every note weighs the same
        score[n['trk']] = score.get(n['trk'], 0) + w * n['vel'] * n['vol'] * (max(n['key'], 24) / 60) ** 2
    order = sorted(score, key=lambda t: -score[t])
    first = order[:1] if order_mode == 'lead' else []

    def place_mel(n, chans):
        a, b = n['tick'], n['tick'] + n['len']
        need = min(n['len'], max(6, n['len'] // 2))          # at least half the note (or a 64th)
        for k in chans:
            if k == 2 and n['key'] >= 60: continue
            e = ch[k].window(a, b)
            if e is not None and e - a >= need:
                ch[k].put(a, e, dict(n, revoice={2: 'wave', 0: 'sq', 1: 'sq'}[k]) if k < 4 else n)
                stats[{4: 'pcm_a', 5: 'pcm_b', 2: 'pcm_wave', 0: 'pcm_sq', 1: 'pcm_sq'}[k]] += 1
                stats['partial'] += e < b
                return True
        stats['dropped'] += 1
        return False

    # 1. the lead melodic part owns PCM A
    for t in first:
        for n in sorted([m for m in mel if m['trk'] == t], key=lambda m: (m['tick'], -m['key'])):
            stats['pcm'] += 1
            place_mel(n, (4, 5) + ((2, 0, 1) if SPILL else ()))
    # 2. drums on PCM B (placed by gate, they ring into free time afterwards); a second hit at the
    #    same tick goes to PCM A when it is free
    drums = sorted([n for n in notes if n['cls'] == 'pcm_drum'], key=lambda n: (n['tick'], -n['vel']))
    last = None
    for n in drums:
        a = n['tick']; b = a + n['len']
        if last is not None and last == a:
            if ch[4].free(a, b): ch[4].put(a, b, n)
            continue
        ch[5].put(a, b, n); last = a
    # 3. the other melodic parts fill what is left
    for t in [t for t in order if t not in first]:
        for n in sorted([m for m in mel if m['trk'] == t], key=lambda m: (m['tick'], -m['key'])):
            stats['pcm'] += 1
            place_mel(n, (4, 5) + ((2, 0, 1) if SPILL else ()))
    # a PCM note keeps sounding until the next note on its channel (bounded by its ring time)
    for k in (4, 5):
        iv = ch[k].iv
        for i, (s, e, n) in enumerate(iv):
            nxt = iv[i + 1][0] if i + 1 < len(iv) else s + n.get('ring', e - s)
            iv[i] = (s, max(e, min(nxt, s + n.get('ring', e - s))), n)
    return ch, stats


# ----------------------------------------------------------------------------------------------
# per-channel atoms (state changes + notes) -> bytes

def pan3(p):
    return 'L' if p < 44 else 'R' if p > 84 else 'C'


PANREG = {0: (0xEE, {'C': 0x11, 'R': 0x01, 'L': 0x10}), 1: (0xDD, {'C': 0x22, 'R': 0x02, 'L': 0x20}),
          2: (0xBB, {'C': 0x44, 'R': 0x04, 'L': 0x40}), 3: (0x77, {'C': 0x88, 'R': 0x08, 'L': 0x80}),
          4: (0xFC, {'C': 0x03, 'R': 0x01, 'L': 0x02}), 5: (0xCF, {'C': 0x30, 'R': 0x10, 'L': 0x20})}


def cgb_env(adsr, quintet=True):
    """MP2000 CGB envelope (attack, decay, sustain 0-15, release) -> D2 (start%, peak%, sustain%, t1, t2).
    t1 (attack frames) must not be 0: the driver divides by it on the first frame of every note."""
    a, d, s, r = adsr
    peak = 100
    start = 0 if a else peak
    t1 = min(255, a * 4) if a else 1            # never 0: the driver divides by the attack time
    sus = round(100 * s / 15)
    if quintet and sus > 80: sus = 80                 # Magical Houshin squares breathe: decay to <= 80 %
    t2 = min(255, max(4, (15 - s) * d if d else 12))
    return (start, peak, sus, t1, t2)


def build_channel(k, iv, ctx, m, loop_o, end_o):
    """returns the track's atom list. atom: ('n', key_index, ticks) | ('r', ticks) | (name, value)."""
    atoms = []
    t = 0
    echo_side = 'R'
    for s, e, n in iv:
        s_o, e_o = s * m, e * m
        if loop_o is not None and s_o < loop_o < e_o:      # split notes across the loop point
            pass
        if s_o > t: atoms.append(('r', s_o - t))
        L = e_o - s_o
        if L < 3: L = 3
        st, key = state_for(k, n, ctx)
        for name, val in st: atoms.append((name, val))
        if k in (0, 1, 4) and L >= 2 * ECHO and not n.get('revoice') and ctx['echo'].get(k):
            atoms.append(('n', key, L - ECHO))
            atoms.append(('vol', 0 if k == 4 else max(1, dict(st)['vol'] - 2)))
            atoms.append(('pan', echo_side)); echo_side = 'L' if echo_side == 'R' else 'R'
            atoms.append(('n', key, ECHO))
        else:
            atoms.append(('n', key, L))
        t = s_o + L
    if end_o > t: atoms.append(('r', end_o - t))
    return atoms


def state_for(k, n, ctx):
    """(state list, key index) for note n on channel k."""
    v = n['voice']; vel = n['vel'] * n['vol'] / (127 * 127)
    st = [('pan', pan3(n['pan']))]
    if k in (0, 1):
        if n.get('revoice'):
            st += [('duty', ('DE',) + (2, 2, 1)), ('env', (100, 100, 60, 1, 16)), ('vib', (0x14, 0x0E, 3))]
            vol = max(1, min(15, round(10 * vel * SQ_GAIN)))
        else:
            duty = v['ptr'] & 3
            st += [('duty', ('DE', 2) + DUTY_PLUCK[duty]) if duty in DUTY_PLUCK else ('duty', ('2F', duty))]
            st += [('env', cgb_env(v['adsr'])), ('vib', (0x00, 0x07, 0x0D) if n['mod'] else (0x14, 0x0E, 3))]
            vol = max(1, min(15, round(15 * vel * SQ_GAIN)))
        st.append(('vol', vol))
        key = n['key'] - 36
        while key < 0: key += 12
        while key > 71: key -= 12
        return st, key
    if k == 2:
        if n.get('revoice'):        # a PCM bass note: Magical Houshin's own bass wave and envelope
            st += [('wave', 3), ('env', (0x28, 0x64, 0x50, 0x0A, 0x28)),
                   ('vol', max(1, min(4, round(4 * vel * WAVE_GAIN + 0.3))))]
            key = n['key'] - 24       # PCM key K sounds at K; the wave sounds at 24 + index
        else:
            st += [('wave', ctx['bank'].wave(v['ptr'])), ('env', cgb_env(v['adsr'], quintet=False)),
                   ('vol', max(1, min(4, round(4 * vel * WAVE_GAIN + 0.3))))]
            key = n['key'] - 36       # MP2000 wave key K sounds at K - 12
        while key < 0: key += 12
        while key > 71: key -= 12
        return st, key
    if k == 3:
        st += [('macro', NOISE_MACRO.get(n['voice'].get('drumkey'), 5))]
        return st, 24
    # PCM
    fixed = bool(v['type'] & 8)
    K = v['key'] if v.get('drum') and not fixed else n['key']
    kk = 24 if fixed else 24 + K - 60
    shift = 0
    while kk > PCM_K_MAX: kk -= 12; shift += 1
    while kk < 0: kk += 12; shift -= 1
    amp = max(vel * PCM_SCALE, 0.2)
    levels = BUDGET_LEVELS[ctx.get('budget', 0)]
    b, g = min(levels, key=lambda bg: abs(math.log((0.5 + 0.5 * bg[0]) * bg[1] / amp)))
    play = mp2k.sample(ctx['bank'].rom, v['ptr'])['rate'] * 2 ** shift * 2 ** ((kk - 24) / 12)
    dec = 1
    while play / dec > PCM_RATE_CAP and dec < 16: dec *= 2
    if ctx.get('budget', 0) >= 3:            # one decimation per sample (the first one asked for)
        dec = ctx.setdefault('dec_of', {}).setdefault(v['ptr'], dec)
    idx, e7 = ctx['bank'].sample(v['ptr'], shift, g, dec)
    if k == 5 and v.get('drum') and v.get('drumkey') not in (35, 36, 37, 38, 39, 40):
        # Magical Houshin's PCM B pattern for side hits: centre, right, centre, left
        ctx['side'] = (ctx.get('side', -1) + 1) % 4
        st[0] = ('pan', 'CRCL'[ctx['side']])
    st += [('sample', idx), ('e7', e7), ('vol', b)]
    return st, kk


CMD = {'vol': lambda k, v: [0x5E, v], 'wave': lambda k, v: [0xDA, v], 'macro': lambda k, v: [0xDB, v],
       'sample': lambda k, v: [0xDC if k == 4 else 0xDD, v], 'e7': lambda k, v: [0xE7, *v],
       'env': lambda k, v: [0xD2, *v], 'vib': lambda k, v: [0xDF, *v],
       'pan': lambda k, v: [0xD0, PANREG[k][0], PANREG[k][1][v]],
       'duty': lambda k, v: ([0xDE, *v[1:]] if v[0] == 'DE' else [0x2F, v[1]]),
       'tempo': lambda k, v: [0x7F, v], 'detune': lambda k, v: [0xD5, v & 0xFF]}


def dedup(atoms):
    """drop state atoms that repeat the current value (state is reset at the loop point)."""
    out, cur = [], {}
    for a in atoms:
        if a[0] == 'loop':
            out.append(a); cur = {}; continue
        if a[0] in CMD:
            if cur.get(a[0]) == a[1]: continue
            cur[a[0]] = a[1]
        out.append(a)
    return out


def compress(atoms, max_block=64):
    """greedy repeat detection on atoms: returns a nested list with ('rep', block, count)."""
    out, i, n = [], 0, len(atoms)
    while i < n:
        best = None
        if atoms[i][0] != 'loop':
            for P in range(min(max_block, (n - i) // 2), 1, -1):
                blk = atoms[i:i + P]
                if any(a[0] == 'loop' for a in blk): continue
                r = 1
                while i + (r + 1) * P <= n and atoms[i + r * P:i + (r + 1) * P] == blk: r += 1
                if r >= 2:
                    gain = (r - 1) * P
                    if best is None or gain > best[0]: best = (gain, P, r)
                    if r * P > 8: break
        if best and best[0] >= 3:
            _, P, r = best
            while r > 255: out.append(('rep', compress(atoms[i:i + P], max_block), 255)); i += 255 * P; r -= 255
            out.append(('rep', compress(atoms[i:i + P], max_block), r)); i += r * P
        else:
            out.append(atoms[i]); i += 1
    return out


def serialize(k, atoms):
    b = bytearray()
    st = {'oct': None}
    def emit(items):
        for a in items:
            if a[0] == 'rep':
                b.append(0xD6); st['oct'] = None
                emit(a[1])
                b.extend([0xD7, a[2]]); st['oct'] = None
            elif a[0] == 'loop':
                b.append(0xBF); st['oct'] = None
            elif a[0] == 'n':
                o, pc = divmod(a[1], 12)
                if st['oct'] is None or abs(o - st['oct']) > 1: b.extend([0x4F, o])
                elif o == st['oct'] + 1: b.append(0x6F)
                elif o == st['oct'] - 1: b.append(0x7E)
                st['oct'] = o
                parts = split_ticks(a[2])
                for j, (i, dot) in enumerate(parts):
                    if j: b.append(0xD4)
                    b.append(i << 4 | pc)
                    if dot: b.append(0xD1)
            elif a[0] == 'r':
                for i, dot in split_ticks(a[1]):
                    b.append(i << 4 | 0xD)
                    if dot: b.append(0xD1)
            else:
                b.extend(x & 0xFF for x in CMD[a[0]](k, a[1]))
    emit(atoms)
    b.append(0xFF)
    return bytes(b)


# ----------------------------------------------------------------------------------------------

def tempo_mult(raw_max):
    for m in (6, 3):
        if round(m * 37 * raw_max / 75) <= 255: return m
    return 3


def convert_song(rom, header, bank, strategy='lead,energy', budget=0, forbid=frozenset()):
    notes, tempos, loop, end = song_notes(rom, header)
    notes = [n for n in notes if classify(n) and not (n['voice']['type'] & 7 == 0 and n['voice']['ptr'] in forbid)]
    raws = [t[1] for t in tempos] or [75]
    ch, stats = allocate(notes, rom, raws[0], strategy)
    m = tempo_mult(max(raws))
    ctx = dict(bank=bank, echo={}, budget=budget)
    # echo only on parts that are not too dense (Magical Houshin echoes lines of 8ths and longer)
    for k in (0, 1, 4):
        lens = [e - s for s, e, n in ch[k].iv if not n.get('revoice')]
        ctx['echo'][k] = ECHO_ON and bool(lens) and np.median(lens) * m >= 2 * ECHO
    loop_o = loop * m if loop is not None else None
    end_o = end * m
    tracks = []
    keep = [int(x) for x in os.environ.get('OCHIAI_ONLY', '012345')]
    for k in range(6):
        iv = split_at_loop(ch[k].iv, loop) if k in keep else []
        atoms = build_channel(k, iv, ctx, m, loop_o, end_o)
        if loop_o is not None: atoms = insert_loop(atoms, loop_o)
        if k == 0:
            atoms = insert_tempos(atoms, [(t * m, round(m * 37 * r / 75)) for t, r in tempos] or [(0, round(m * 37 * 75 / 75))])
        atoms = dedup(atoms)
        tracks.append(serialize(k, compress(atoms)))
    from ochiai_write import song
    blob = song(tracks)
    stats.update(m=m, bytes=len(blob), loop=loop, end=end, tracks=[len(t) for t in tracks])
    return blob, stats


def split_at_loop(iv, loop):
    if loop is None: return iv
    out = []
    for s, e, n in iv:
        if s < loop < e: out += [(s, loop, n), (loop, e, n)]
        else: out.append((s, e, n))
    return out


def insert_loop(atoms, loop_o):
    out, t, done = [], 0, False
    for a in atoms:
        if not done and t >= loop_o:
            out.append(('loop',)); done = True
        if a[0] in ('n', 'r'):
            if not done and t < loop_o < t + a[-1]:     # a rest straddling the loop point
                if a[0] == 'r':
                    out.append(('r', loop_o - t)); out.append(('loop',)); out.append(('r', t + a[1] - loop_o))
                    t += a[1]; done = True; continue
            t += a[-1]
        out.append(a)
    if not done: out.append(('loop',))
    # state after the loop point must be complete: repeat the last value of every state before it
    i = out.index(('loop',))
    last = {}
    for a in out[:i]:
        if a[0] in CMD: last[a[0]] = a
    return out[:i + 1] + list(last.values()) + out[i + 1:]


def insert_tempos(atoms, tempos):
    out, t, ti = [], 0, 0
    tempos = sorted(tempos)
    for a in atoms:
        while ti < len(tempos) and tempos[ti][0] <= t and a[0] in ('n', 'r', 'loop'):
            out.append(('tempo', tempos[ti][1])); ti += 1
        out.append(a)
        if a[0] in ('n', 'r'): t += a[-1]
    return out


def secs(x):
    v = 0.0
    try:
        for p in str(x).strip().split(':'): v = v * 60 + float(p)
    except ValueError: return 0.0
    return v


def main():
    lib, table, set_dir, host_dir, outdir = sys.argv[1:6]
    only = [int(x) for x in sys.argv[6].split(',')] if len(sys.argv) > 6 else None
    table = int(table, 0)
    sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools', 'trace'))
    sys.path.insert(0, os.path.join(HERE, '..', '..', 'tools'))
    import psf, settags
    rom = mp2k.Rom(psf.load(lib)[2])
    host = psf.load(os.path.join(host_dir, H.HOST_LIB))[2]
    ch = Q.archive(host, 0x08000000, 0x08074504)
    raw = lambda k: host[ch[k][0]:ch[k][0] + ch[k][1]]
    pl = os.path.join(set_dir, '!playlist.m3u')
    files = [l.strip() for l in open(pl, encoding='utf-8', errors='replace') if l.strip().endswith('.minigsf')] if os.path.exists(pl) \
        else sorted(os.path.basename(p) for p in glob.glob(os.path.join(glob.escape(set_dir), '*.minigsf')))
    songs, titles, lengths, info, archives = [], [], [], [], []
    smap = json.load(open(os.environ['OCHIAI_STRATEGY_MAP'])) if os.environ.get('OCHIAI_STRATEGY_MAP') else {}
    for f in files:
        p = os.path.join(set_dir, f)
        num = psf.load(p)[2][0]
        if only and num not in only: continue
        tags = settags.read(p)[1]
        h = mp2k.song_header(rom, table, num)
        strat = smap.get(str(num), os.environ.get('OCHIAI_STRATEGY', 'lead,energy'))
        forbid = set()
        for budget in range(len(BUDGET_LEVELS)):
            bank = Bank(rom, raw(2))                 # every song gets its own archive and banks
            blob, st = convert_song(rom, h, bank, strat, budget)
            if len(bank.samples) <= 128: break
        while len(bank.samples) > 128:               # still too many: drop the least-used samples' notes
            use = {}
            for (ptr, *_), _ in bank.sidx.items(): use[ptr] = use.get(ptr, 0) + 1
            cnt = {}
            for n in song_notes(rom, h)[0]:
                if n['voice']['type'] & 7 == 0: cnt[n['voice']['ptr']] = cnt.get(n['voice']['ptr'], 0) + 1
            ranked = sorted((p for p in use if p not in forbid), key=lambda p: cnt.get(p, 0))
            forbid.update(ranked[:max(1, len(bank.samples) - 128)])
            bank = Bank(rom, raw(2))
            blob, st = convert_song(rom, h, bank, strat, budget, frozenset(forbid))
        st.update(strategy=strat, samples=len(bank.samples), waves=len(bank.waves), budget=budget,
                  samples_dropped=len(forbid))
        archives.append(H.archive([blob], se=raw(1), waves=bank.wave_chunk(), macro0=raw(3), macro1=raw(4),
                                  samples0=bank.samples))
        songs.append(blob)
        titles.append(tags.get('title', f[:-8]))
        L = secs(tags.get('length', '0'))
        lengths.append((L, float(tags.get('fade', 10))) if L else None)
        info.append(dict(file=f, mp2k_song=num, **st))
        print(f, json.dumps(st))
    common = {'game': 'Sonic Pinball Party (Ochiai driver arrangement)', 'artist': 'arr. for the Ochiai driver (Magical Houshin style)'}
    H.write_set(outdir, 'spp_ochiai', archives, titles, common, lengths=lengths, host_lib_dir=host_dir)
    total = sum(len(a) for a in archives)
    json.dump(dict(songs=info, archive_bytes=total),
              open(os.path.join(outdir, 'arrangement.json'), 'w'), indent=1)
    print('archives', total, 'bytes; samples per song max', max(x['samples'] for x in info))


if __name__ == '__main__':
    main()

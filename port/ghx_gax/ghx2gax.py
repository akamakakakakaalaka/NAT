"""Arrange a GHX (Game Boy) transcript as a GAX 3 song in the style of the SpongeBob GBA games,
using Battle for Bikini Bottom's own instruments and engine.

Channels: 0 drums | 1 bass | 2 lead | 3 harmony / counter-melody | 4 chord sample | 5 chord voice
"""
import json, math, collections, struct
import numpy as np
import gaxwrite as W

ROWS_PER_PATTERN = 64
# instruments whose strongest partial is not their fundamental (bell / metallic samples): the tuning
# analysis can read them two octaves high; checked against spectral peaks of in-range renders
OCTAVE_AMBIGUOUS = {8, 145, 68}
SCALES = {'maj': [0, 2, 4, 5, 7, 9, 11], 'min': [0, 2, 3, 5, 7, 8, 10]}
KS_MAJ = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KS_MIN = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]


def note_offset(tune, ins):
    """GAX note -> MIDI offset of an instrument: 10 + 12k (all samples sit a quarter tone sharp)."""
    v = tune[str(ins)]
    o = v['offset'] if v['offset'] is not None else 10.25
    return 10 + 12 * round((o - 10.25) / 12)


def main_pitch(nt):
    """the pitch a note settles on (graces and octave flips ignored)."""
    offs = [round(x) for x in nt['offs'] if x is not None]
    if not offs or nt['pitch'] is None: return None
    body = offs[1:] if len(offs) > 2 else offs
    c = collections.Counter(o for o in body if abs(o) < 12 or True)
    # octave flips: prefer offset 0 when it is among the most common
    best = max(c.items(), key=lambda kv: (kv[1], kv[0] == 0))[0]
    if nt['cls']['kind'] == 'octave': best = 0
    return nt['pitch'] + best


def chord_of(nt):
    """arpeggio / strum notes -> (root midi, quality, pitch set) ; quality maj|min|other."""
    offs = sorted({round(x) for x in nt['offs'] if x is not None})
    if nt['pitch'] is None or len(offs) < 3: return None
    pitches = [nt['pitch'] + o for o in offs]
    pcs = {round(p) % 12 for p in pitches}
    for q, ivs in (('maj', (0, 4, 7)), ('min', (0, 3, 7))):
        for r in range(12):
            tri = {(r + i) % 12 for i in ivs}
            if tri <= pcs:
                lo = min(pitches)
                root = lo + ((r - round(lo)) % 12)          # lowest root at or above the lowest note
                return dict(root=root, quality=q, pitches=pitches, extra=sorted(pcs - tri))
    return dict(root=min(pitches), quality='other', pitches=pitches, extra=[])


def note_kind(nt):
    """chord: an arpeggio (three or more pitches cycling, or held past 6 frames) | blip: a one-shot
    pitch drop of a few frames (GHX's percussive bass articulation) | mel: one sounding pitch
    (grace notes and octave flicker included)."""
    o = [round(x) for x in nt['offs'] if x is not None]
    if len(set(o)) < 3: return 'mel'
    cycles = sum(1 for k in range(1, len(o)) if o[k] == o[0] and o[k - 1] != o[0])
    return 'blip' if cycles == 0 and len(o) <= 6 else 'chord'


def voice_roles(sq):
    """GHX instruments are told apart by channel + envelope + note kind; each such voice gets one
    role: chord | bass | lead (melody channel) | counter (the other channel)."""
    groups = collections.defaultdict(list)
    for n in sq: groups[n['voice']].append(n)
    roles = {}
    for v, ns in groups.items():
        c, env, k = v
        if k == 'chord': roles[v] = 'chord'; continue
        med = float(np.median([n['pitch'] for n in ns]))
        if ((env >> 4) >= 0xE or k == 'blip') and med < 60 or med < 50: roles[v] = 'bass'
    for v, ns in groups.items():          # ghost blips on a channel whose accent blips are bass
        if v not in roles and v[2] == 'blip' and any(r == 'bass' and w[0] == v[0] and w[2] == 'blip' for w, r in roles.items()):
            roles[v] = 'bass'
    mel = collections.Counter()
    for v, ns in groups.items():
        if v not in roles: mel[v[0]] += len(ns)
    lead_c = 1 if mel[1] >= mel[0] * 0.5 or not mel[0] else 0
    for v in groups:
        if v not in roles: roles[v] = 'lead' if v[0] == lead_c else 'counter'
    return roles


def detect_key(pitches):
    h = np.zeros(12)
    for p in pitches: h[round(p) % 12] += 1
    best = None
    for r in range(12):
        for q, prof in (('maj', KS_MAJ), ('min', KS_MIN)):
            c = np.corrcoef(np.roll(prof, r), h)[0, 1]
            if best is None or c > best[0]: best = (c, r, q)
    return best[1], best[2]


def diatonic_third_below(p, key):
    r, q = key; sc = [(r + s) % 12 for s in SCALES[q]]
    pc = round(p) % 12
    if pc not in sc: return p - 3
    i = sc.index(pc); t = sc[(i - 2) % 7]
    return p - ((pc - t) % 12)


def drum_roles(T, start_row):
    """GHX noise macro -> kick | snare | hat | tom_lo | tom_mid | tom_hi, from where it falls in the bar."""
    idx = {f: i for i, f in enumerate(T['row_starts'])}
    pos = collections.defaultdict(collections.Counter)
    for nt in T['notes'][3]:
        i = idx.get(nt['start'])
        if i is None: continue
        sig = (tuple(nt['noises'][:3]), nt['env'])
        pos[sig][(i - start_row) % 16] += 1
    roles = {}
    for sig, c in pos.items():
        tot = sum(c.values()); nz = sig[0][0]
        down = sum(v for k, v in c.items() if k % 8 == 0) / tot
        back = sum(v for k, v in c.items() if k % 8 == 4) / tot
        bright = (nz >> 4) <= 5
        tonal = len(set(sig[0])) == 1 and nz not in (0x50,)
        if tonal and (nz >> 4) >= 8: roles[sig] = 'tom_lo'
        elif tonal and (nz >> 4) >= 6: roles[sig] = 'tom_mid'
        elif tonal and (nz >> 4) <= 4: roles[sig] = 'hat'
        elif tonal: roles[sig] = 'tom_hi'
        elif bright: roles[sig] = 'hat'
        elif (sig[1] >> 4) >= 14 and down >= back: roles[sig] = 'kick'
        else: roles[sig] = 'snare'
    return roles


def choose_rows(L):
    """rows per pattern: must divide the loop length (GAX loops to a pattern; the games never use
    pattern breaks), preferably a multiple of 16. Returns (rows, loop unroll factor)."""
    for R in (64, 48, 32):
        if L % R == 0: return R, 1
    for R in range(64, 23, -1):
        if L % R == 0: return R, 1
    for m in (1, 2, 3, 4):
        if (m * L) % 16 == 0: return 16, m
    return L if L <= 255 else 1, 1


def arrange(T, loop, cfg, tune, host, ivol=None, irange=None):
    """ivol: instrument -> the set-volume the host game plays it at (absent: full level, no effect);
    irange: instrument -> (lowest, median, highest) note the game plays it at"""
    ivol = ivol or {}; irange = irange or {}
    rs = T['row_starts']; st, L = loop['start_row'], loop['rows']
    nrows = st + L
    rowlen = [rs[i + 1] - rs[i] for i in range(nrows)]
    idx = {f: i for i, f in enumerate(rs)}
    R, m = choose_rows(L)
    loop_row = -(-st // R) * R                       # loop target: first pattern boundary at or after the intro end
    total = loop_row + m * L                         # song rows (a multiple of R)
    src = lambda t: t if t < nrows else st + (t - st) % L
    S = W.Song(6, R)
    free_fx = collections.defaultdict(set)          # row -> channels whose cell still has no effect

    def put(ch, row, note, ins, vol=None):
        if row >= nrows: return
        if vol is not None:
            S.put(ch, row, note, ins, 12, max(1, min(255, int(vol))))
        else:
            S.put(ch, row, note, ins); free_fx[row].add(ch)

    def end_note(ch, row):
        if row < total and row not in S.cells[ch]: S.put(ch, row, 1, 0); free_fx[row].add(ch)

    ioff = {}

    def gnote(ins, midi):
        n = int(round(midi - ioff.get(ins, note_offset(tune, ins))))
        return max(2, min(96, n))

    # --- collect GHX square notes inside intro+loop
    sq = []
    for c in (0, 1):
        for nt in T['notes'][c]:
            i = idx.get(nt['start'])
            if i is None or i >= nrows or nt['pitch'] is None: continue
            j = idx.get(nt['end'])
            if j is None: j = min(nrows, i + max(1, round((nt['end'] - nt['start']) / max(1, rowlen[min(i, nrows - 1)]))))
            j = max(i + 1, min(j, nrows))
            k = note_kind(nt)
            if k == 'blip': j = i + 1                       # staccato, as the 4-frame original
            p = nt['pitch'] if k == 'blip' else main_pitch(nt)
            prev = next((n for n in reversed(sq) if n['c'] == c), None)
            # GHX echo: a quieter copy of the previous note on the same channel 1-3 rows later. The games
            # double in thirds rather than echo, so the note sustains through its echo instead.
            if prev and k == 'mel' and prev['kind'] != 'chord' and prev['pitch'] is not None and \
                    round(p) == round(prev['pitch']) and 1 <= i - prev['row'] <= 3 and (nt['env'] >> 4) <= 0.6 * prev['vol']:
                prev['end'] = max(prev['end'], j); continue
            sq.append(dict(c=c, row=i, end=j, vol=nt['env'] >> 4, voice=(c, nt['env'], k), kind=k,
                           chord=chord_of(nt) if k == 'chord' else None, pitch=p))
    vroles = voice_roles(sq)
    key = detect_key([n['pitch'] for n in sq if n['pitch'] and not n['chord']])
    # --- each instrument's octave: its measured pitch class, in the register the game plays it in
    want = collections.defaultdict(list)
    for n in sq:
        r = vroles[n['voice']]
        if r == 'bass': want[cfg['bass']].append(n['pitch'])
        elif r == 'lead':
            want[cfg['lead']].append(n['pitch'])
            if cfg.get('harmony', True): want[cfg.get('harmony_instr', cfg['lead'])].append(n['pitch'] - 3)
        elif r == 'counter': want[cfg.get('counter', cfg['lead'])].append(n['pitch'])
    for ins in (cfg['chord_voice'], cfg['chord_stab'], cfg.get('chord_sustain')):
        if ins: want[ins].append((cfg.get('chord_lo', 55) + cfg.get('chord_hi', 67)) / 2)
    for ins, ms in want.items():
        base = note_offset(tune, ins)
        if ins in irange:
            med = float(np.median(ms)); lo, gm, hi = irange[ins]
            # keep the measured octave unless our notes would leave the game's range for the instrument
            dist = lambda o: max(0.0, lo - 2 - (med - o), (med - o) - hi - 2)
            # at most an octave away from the original line (the measured octave is right for nearly all
            # instruments; a few bell-like ones read two octaves high, so allow that shift only for them)
            span = range(-2, 3) if ins in OCTAVE_AMBIGUOUS else range(-1, 2)
            ioff[ins] = min((base + 12 * j for j in span), key=lambda o: (dist(o), abs(o - base)))
    role_max = collections.defaultdict(int)
    for n in sq: role_max[vroles[n['voice']]] = max(role_max[vroles[n['voice']]], n['vol'])

    gain = cfg.get('role_gain', {})                  # mix calibration against the model song (mixcal)

    def vel(n, ins, scale=1.0, grp='tonal'):
        """the game's level for the instrument, with the GHX envelope as an accent within the role"""
        acc = (max(n['vol'], 1) / max(role_max[vroles[n['voice']]], 1)) ** 0.8 * scale * gain.get(grp, 1.0)
        v = ivol.get(ins, 255) * acc
        return None if v >= 250 else max(8, int(v))

    def busy(ch, a, b):
        return any(r in S.cells[ch] and S.cells[ch][r][0] not in (None, 1) for r in range(a, b))

    # --- chords first (arpeggios -> the games' chord samples, or single-pitch voices), then bass, lead, counter
    order = {'chord': 0, 'bass': 1, 'lead': 2, 'counter': 3}
    lead_rows = []
    for n in sorted(sq, key=lambda n: (order[vroles[n['voice']]], n['row'])):
        role = vroles[n['voice']]
        if role == 'chord':
            ch = n['chord']; dur_rows = n['end'] - n['row']
            if ch['quality'] == 'maj':
                ins = cfg['chord_sustain'] if dur_rows >= cfg.get('sustain_rows', 3) and cfg.get('chord_sustain') else cfg['chord_stab']
                root = ch['root']
                while root < cfg.get('chord_lo', 55): root += 12
                while root > cfg.get('chord_hi', 67): root -= 12
                put(4, n['row'], gnote(ins, root), ins, vel(n, ins))
                end_note(4, n['end'])
                if ch['extra']:
                    e = root + ((ch['extra'][0] - round(root)) % 12)
                    put(5, n['row'], gnote(cfg['chord_voice'], e), cfg['chord_voice'], vel(n, cfg['chord_voice'], 0.8))
                    end_note(5, n['end'])
            else:
                # no chord sample for it: the chord as single-pitch voices sounding together on 4, 5 (and 3 when free)
                ps = sorted(ch['pitches'])[:3]
                for k, p in enumerate(ps):
                    cc = (4, 5, 3)[k]
                    if busy(cc, n['row'], n['end']): continue
                    while p < cfg.get('chord_lo', 55): p += 12
                    put(cc, n['row'], gnote(cfg['chord_voice'], p), cfg['chord_voice'], vel(n, cfg['chord_voice'], 0.8))
                    end_note(cc, n['end'])
            continue
        if role == 'bass' and not busy(1, n['row'], n['row'] + 1):
            put(1, n['row'], gnote(cfg['bass'], n['pitch']), cfg['bass'], vel(n, cfg['bass'], grp='bass'))
            end_note(1, n['end']); continue
        ch = 2 if role == 'lead' and not busy(2, n['row'], n['row'] + 1) else 3
        if busy(ch, n['row'], n['row'] + 1): continue
        ins = cfg['lead'] if ch == 2 else cfg.get('counter', cfg['lead'])
        put(ch, n['row'], gnote(ins, n['pitch']), ins, vel(n, ins, 1.0 if ch == 2 else 0.85))
        end_note(ch, n['end'])
        if ch == 2: lead_rows.append(n)
    # --- harmony in thirds under the lead (the games' doubled-melody style), on sustained notes
    if cfg.get('harmony', True):
        hins = cfg.get('harmony_instr', cfg['lead'])
        for n in lead_rows:
            if n['end'] - n['row'] < cfg.get('harmony_min_rows', 2): continue
            if busy(3, n['row'], n['end']): continue
            h = diatonic_third_below(n['pitch'], key)
            put(3, n['row'], gnote(hins, h), hins, vel(n, hins, 0.75))
            end_note(3, n['end'])
    # --- drums
    roles = drum_roles(T, st)
    kit = cfg['kit']
    dnotes = []
    for nt in T['notes'][3]:
        i = idx.get(nt['start'])
        if i is None or i >= nrows: continue
        dnotes.append((i, roles.get((tuple(nt['noises'][:3]), nt['env']), 'hat'), nt['env'] >> 4))
    dmax = collections.defaultdict(int)
    for i, role, v in dnotes: dmax[role] = max(dmax[role], v)
    for i, role, v in dnotes:
        ins = kit.get(role) or kit['hat']
        lv = ivol.get(ins, 255) * (max(v, 1) / max(dmax[role], 1)) ** 0.8 * gain.get('drums', 1.0)
        put(0, i, 38, ins, None if lv >= 250 else max(8, int(lv)))
    # --- unroll: rows past the end of the GHX loop repeat its start, up to the GAX loop end
    for t in range(nrows, total):
        for ch in range(6):
            c = S.cells[ch].get(src(t))
            if c is not None and c[0] is not None:
                S.cells[ch][t] = (c[0], c[1], c[2] if c[2] == 12 else 0, c[3] if c[2] == 12 else 0)
                if S.cells[ch][t][2] == 0: free_fx[t].add(ch)
    S.length = total
    rowlen_u = [rowlen[src(t)] for t in range(total)]
    # --- tempo: GHX row lengths as GAX speed effects where the groove changes
    def place_fx(row, fx, par):
        for ch in sorted(free_fx[row]) + [c for c in range(6) if row not in S.cells[c]]:
            cell = S.cells[ch].get(row)
            if cell is None:
                S.put(ch, row, None, 0, fx, par); return True
            if cell[2] == 0:
                S.cells[ch][row] = (cell[0], cell[1], fx, par); free_fx[row].discard(ch); return True
        for ch in range(6):                          # steal a volume effect
            cell = S.cells[ch].get(row)
            if cell and cell[2] == 12: S.cells[ch][row] = (cell[0], cell[1], fx, par); return True
        return False
    cur = None; k = 0
    while k < total:
        a = rowlen_u[k]; b = rowlen_u[k + 1] if k + 1 < total else None
        alt = b is not None and b != a and a <= 15 and b <= 15 and all(rowlen_u[j] == (a if (j - k) % 2 == 0 else b) for j in range(k, min(total, k + 6)))
        if cur is None: pred = None
        elif cur[0] == 'set': pred = cur[1]
        else: pred = cur[1] if cur[3] % 2 == 0 else cur[2]
        if pred != a or k == loop_row:   # the loop target always restates its speed
            if alt: place_fx(k, 7, (a << 4) | b); cur = ['mod', a, b, 0]
            else: place_fx(k, 15, a); cur = ['set', a]
        if cur[0] == 'mod': cur[3] += 1
        k += 1
    loop_pat = loop_row // R
    info = dict(key=key, octave_fix={i: (o - note_offset(tune, i)) // 12 for i, o in ioff.items() if o != note_offset(tune, i)}, voices={f'{v[0]}/{v[1]:02x}/{v[2]}': r for v, r in vroles.items()}, rows=total, rows_per_pattern=R, loop_row=loop_row, loop_pattern=loop_pat, roles={str(k): v for k, v in roles.items()})
    return S, loop_pat, info

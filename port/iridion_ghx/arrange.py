"""Arrange an Iridion 3D (GAX) song for GHX (Shin'en's Game Boy Color engine), with Spider-Man 2's
GHX instruments. One GHX row per GAX row.

  noise   drums of every channel (snare > kick > crash > hat)
  wave    the bass line (lowest pitched channel)
  pulse 1 the lead (per 32-row block: the most melodic upper channel)
  pulse 2 chords as GHX chord-shape instruments (fixed arpeggios), else the counter line
"""
import collections
import gax1, model as M

ROWS = 16
REST_MIN = 3          # a GAX note-off becomes a GHX rest only before a gap of this many rows
# the host's fixed-arpeggio chord instruments (others with arpeggios are leads with an arpeggiated attack)
CHORD_INSTRUMENTS = {5, 12, 18, 19, 26, 32, 38, 39, 41, 52, 53, 54, 55, 58, 59, 62}
# host (Spider-Man 2) instruments
NOISE = dict(kick=6, snare=7, hat=9, crash=37, tom=17)     # as Spider-Man 2 uses its kit: 6 downbeat, 7 backbeat, 9 hats
WAVE_SUS, WAVE_SHORT = 61, 51
LEAD = dict(vib=23, vib_soft=30, pad=13, short=10)
COUNTER = dict(short=4, mid=42)


def att_of(vol):
    return 0 if vol >= 150 else 1 if vol >= 70 else 2 if vol >= 30 else 3


class Host:
    """chord-shape instruments of the host: shape (sorted offsets from the root) -> instrument, base offset"""
    def __init__(self, bank, inst_ptrs, audition):
        self.shapes = {}
        for i, a in enumerate(inst_ptrs, 1):
            f = audition.get(str(i))
            if not f or f['ch'] > 1: continue
            b = bank.b[a - 0x4000:]
            steps = b[0] & 0x3F; k = 5 if b[1] & 0x80 else 3
            offs = []
            for s in range(steps):
                n, c1, c2 = b[k + 3 * s:k + 3 * s + 3]
                if n & 0x3F and not n & 0x40: offs.append((n & 0x3F) - 1)
                if c2 & 0x80 and not c2 & 0x40 or c1 & 0x80 and not c1 & 0x40: break     # loop: one cycle read
            if len(set(offs)) < 3 or i not in CHORD_INSTRUMENTS: continue
            base = min(offs); shape = tuple(sorted({o - base for o in offs}))
            sus = f['decay_ms'] >= 1000
            self.shapes.setdefault((shape, sus), (i, base))
    def chord(self, pcs_rel, sustained):
        """pcs_rel: sorted pitch classes relative to the bass of the chord (0 first)."""
        cands = []
        for (shape, sus), (i, base) in self.shapes.items():
            sp = {x % 12 for x in shape}
            score = len(sp & set(pcs_rel)) * 2 - len(sp ^ set(pcs_rel)) + (1 if sus == sustained else 0)
            cands.append((score, -abs(len(shape) - len(pcs_rel)), i, base, shape))
        cands.sort(reverse=True)
        return cands[0] if cands else None


def song_events(s):
    """per channel: note events with sounding pitch / drum type / volume"""
    rows, ev, _ = gax1.timeline(s, max_passes=1)
    mods = {k: M.model(v) for k, v in s['inst'].items()}
    out = []
    for c, E in enumerate(ev):
        notes = []; vol = 255
        for e in E:
            if e['fx'] == 12: vol = e['par']
            if e['note'] is None: continue
            if e['note'] == 1: notes.append(dict(row=e['i'], off=True)); continue
            md = mods.get(e['ins']) or dict(drum=None, offset=None)
            v = e['par'] if e['fx'] == 12 else 255
            notes.append(dict(row=e['i'], off=False, pitch=(e['note'] + e['tr'] + md['offset']) if md.get('offset') is not None else None,
                              drum=md.get('drum'), vol=v, ins=e['ins'], vib=bool(s['inst'].get(e['ins']) and s['inst'][e['ins']]['vib'][1])))
        out.append(notes)
    return rows, out


def channel_features(spans, N):
    import numpy as np
    out = {}
    for c, L in enumerate(spans):
        if not L: continue
        P = [round(p) for _, _, p, _, _ in L]; D = [en - st for st, en, _, _, _ in L]
        seq = tuple(P); rep = 0
        for k in range(8, len(seq), 8):
            if seq[k:k + 8] in [seq[j:j + 8] for j in range(0, k, 8)]: rep += 1
        out[c] = dict(n=len(L), med=float(np.median(P)), dur=float(np.median(D)), distinct=len(set(P)),
                      rep=rep / max(1, len(seq) // 8), vib=any(x[4] for x in L))
    return out


def find_doubles(spans, chans):
    """(copy, original, lag, interval): channel `copy` repeats `original` lag rows later at a fixed interval"""
    res = []
    for a in chans:
        A = {st: round(p) for st, _, p, _, _ in spans[a]}
        if len(A) < 8: continue
        for b in chans:
            if b == a: continue
            B = {st: round(p) for st, _, p, _, _ in spans[b]}
            best = None
            for lag in range(0, 5):
                cnt = collections.Counter(B[r + lag] - p for r, p in A.items() if r + lag in B)
                if not cnt: continue
                iv, k = cnt.most_common(1)[0]
                frac = k / max(len(A), len(B))
                if best is None or frac > best[0]: best = (frac, lag, iv)
            if best and best[0] >= 0.6 and (best[1] > 0 or a < b):
                res.append((b, a, best[1], best[2], best[0]))
    return res


def place(n, lo, hi):
    while n > hi: n -= 12
    while n < lo: n += 12
    return int(round(n))


def arrange(s, host, opts=None):
    opts = opts or {}
    rows, chans = song_events(s)
    N = len(rows); loop_row = s['loop'] * s['rows'] if s['loop'] * s['rows'] < N else 0
    spans = []
    for notes in chans:
        L = []
        for k, n in enumerate(notes):
            if n['off'] or n['pitch'] is None: continue
            nxt = next((m['row'] for m in notes[k + 1:] if m['off'] or m['pitch'] is not None), N)
            L.append((n['row'], nxt, n['pitch'], n['vol'], n['vib']))
        spans.append(L)
    F = channel_features(spans, N)
    pitched = [c for c in F if F[c]['n'] >= 2]
    low = sorted(pitched, key=lambda c: F[c]['med'])
    busy = [c for c in low if F[c]['n'] >= 16] or low
    bass_ch = opts.get('bass', busy[:1])
    upper = [c for c in pitched if c not in bass_ch]
    doubles = find_doubles(spans, upper)
    copies = {d[0]: d for d in doubles}
    originals = [c for c in upper if c not in copies]
    T = [dict() for _ in range(4)]
    # --- drums (pure drum instruments, and the kick of Iridion's kick+bass hybrids)
    prio = dict(snare=4, kick=3, crash=2, tom=2, hat=1)
    for c, notes in enumerate(chans):
        for n in notes:
            if n['off'] or not n.get('drum'): continue
            pr = prio[n['drum']] - (0.5 if n['pitch'] is not None else 0)
            cur = T[3].get(n['row'])
            if cur and cur[3] >= pr: continue
            T[3][n['row']] = (13, NOISE[n['drum']] | att_of(n['vol']) << 6, None, pr)
    # --- bass (wave): the bass channels' notes, lowest first at each row, with rests at note ends
    bn = sorted(((st, en, p, v) for c in bass_ch for st, en, p, v, _ in spans[c]), key=lambda x: (x[0], x[2]))
    seen = {}
    for st, en, p, v in bn:
        if st not in seen: seen[st] = (en, p, v)
    starts = sorted(seen)
    for k, st in enumerate(starts):
        en, p, v = seen[st]
        T[2][st] = (place(p - 23, 6, 40), WAVE_SUS | att_of(v) << 6, None)
        nxt = starts[k + 1] if k + 1 < len(starts) else N
        if en < nxt and en < N and nxt - en >= REST_MIN: T[2][en] = (0, 0x00, None)     # GAX releases fade: only longer gaps rest
    # --- chord stacks: channels whose onsets mostly coincide with another channel's
    on = {c: {st for st, *_ in spans[c]} for c in originals}
    stack = set()
    for a in originals:
        for b in originals:
            if a < b and on[a] and on[b]:
                co = len(on[a] & on[b]) / min(len(on[a]), len(on[b]))
                if co >= 0.5 and F[a]['dur'] <= 8 and F[b]['dur'] <= 8: stack |= {a, b}
    if len(stack) >= len(originals): stack = set()          # nothing left for a melody
    # accompaniment indicator: share of a channel's onsets that coincide with another upper channel's
    onu = {c: {st for st, *_ in spans[c]} for c in upper}
    coin = {c: max([len(onu[c] & onu[o]) / max(1, len(onu[c])) for o in upper if o != c] or [0]) for c in upper}
    # --- lead: per 16-row window the most melodic channel (melody, not figure / chord voice)
    B = 16; lead_of = {}
    def mscore(c, sp):
        P = [round(p) for _, _, p, _, _ in sp]; D = sorted(en - st for st, en, _, _, _ in sp)
        return len(set(P)) + 1.5 * min(D[len(D) // 2], 8) + 0.5 * min(len(sp), 16) - 8 * F[c]['rep'] - 6 * coin.get(c, 0) + (3 if F[c]['vib'] else 0) + F[c]['med'] / 24 - (10 if len(sp) < 3 else 0)
    for b0 in range(0, N, B):
        best = None
        for c in (opts.get('lead_from') or originals or upper):
            sp = [x for x in spans[c] if b0 <= x[0] < b0 + B]
            if len(sp) < 1: continue
            sc = mscore(c, sp)
            if best is None or sc > best[0]: best = (sc, c)
        if best: lead_of[b0 // B] = best[1]
    lead_ch = collections.Counter(lead_of.values()).most_common(1)[0][0] if lead_of else None
    lead_spans = sorted(x for c in upper for x in spans[c] if lead_of.get(x[0] // B) == c)
    lead_dur = sorted(en - st for st, en, *_ in lead_spans)[len(lead_spans) // 2] if lead_spans else 2
    lead_ins = opts.get('lead_ins') or (LEAD['pad'] if lead_dur >= 6 else 35 if lead_dur >= 3 else LEAD['vib'])
    for k, (st, en, p, v, vib) in enumerate(lead_spans):
        T[0][st] = (place(p - 35, 8, 50), lead_ins | att_of(v) << 6, None)
        nxt = lead_spans[k + 1][0] if k + 1 < len(lead_spans) else N
        if en < nxt and en < N and nxt - en >= REST_MIN: T[0][en] = (0, 0xC0, None)
    # --- pulse 2: every other upper channel; stacked notes become a GHX chord-shape instrument,
    # single notes the counter line (or the lead's echo when that is all there is)
    cands = lambda r: [c for c in upper if lead_of.get(r // B) != c]
    onsets = sorted({st for c in upper for st, *_ in spans[c]})
    fig = {c: F[c]['dur'] <= 2 for c in upper}
    p2_rows = 0; chords = 0
    for r in onsets:
        cs = cands(r)
        snd = [(p, v, en - st, st == r, c) for c in cs for st, en, p, v, _ in spans[c] if st <= r < en]
        if not snd or not any(x[3] for x in snd): continue
        # an echo/double of the lead alone: play it as the GHX echo (quieter copy)
        if all(c in copies and copies[c][1] == lead_of.get(r // B) for *_, c in snd):
            p, v, dur, new_, c = max(snd, key=lambda x: x[3])
            T[1][r] = (place(p - 35, 8, 50), lead_ins | min(3, att_of(v) + 1) << 6, None); p2_rows += 1; continue
        pcs = sorted({round(p) % 12 for p, *_ in snd}); lo = min(p for p, *_ in snd)
        v = max(x[1] for x in snd); dur = max(x[2] for x in snd)
        if len(pcs) >= 2:
            ch = host.chord(sorted({(pc - round(lo)) % 12 for pc in pcs}), dur >= 6)
            if ch:
                _, _, ins, base, shape = ch
                T[1][r] = (place(lo - 35 - base, 1, 40), ins | att_of(v) << 6, None); p2_rows += 1; chords += 1; continue
        p, v, dur, new_, c = max((x for x in snd if x[3]), key=lambda x: x[0])
        ins = COUNTER['short'] if dur <= 2 else COUNTER['mid']
        T[1][r] = (place(p - 35, 8, 50), ins | att_of(v) << 6, None); p2_rows += 1
    mode = 'chords %d of %d' % (chords, p2_rows); p2_src = [c for c in upper if c not in lead_of.values()]
    keys = sorted(T[1])
    for k, r in enumerate(keys):
        nxt = keys[k + 1] if k + 1 < len(keys) else N
        # last sounding end among the candidate notes that started at r
        ends = [en for c in cands(r) for st, en, *_ in spans[c] if st <= r < en]
        e = max(ends) if ends else r + 1
        if e < nxt and nxt - e >= REST_MIN + 1 and e < N: T[1][e] = (0, 0xC0, None)
    # --- speeds: at the start, at the loop start and wherever they change
    prev = None
    for i, (p, r, f, sp) in enumerate(rows):
        if sp != prev or i in (0, loop_row):
            for ch in (3, 2, 1, 0):
                cell = T[ch].get(i)
                if cell is None: T[ch][i] = (0, None, (min(15, sp) << 4) | 0xF); break
                if cell[2] is None: T[ch][i] = (cell[0], cell[1], (min(15, sp) << 4) | 0xF); break
        prev = sp
    info = dict(rows=N, loop_row=loop_row, stack=sorted(stack), bass=bass_ch, upper=upper, doubles=[(a, b, l, i, round(f, 2)) for a, b, l, i, f in doubles],
                lead=lead_ch, lead_blocks=lead_of, lead_ins=lead_ins, p2=mode, p2_src=p2_src, features={c: {k: (round(v, 2) if isinstance(v, float) else v) for k, v in f.items()} for c, f in F.items()})
    return T, rows, info


def chunks(T, start, end):
    """GHX patterns (16 rows) for rows [start, end) of the 4 tracks; returns sequence steps as row lists"""
    steps = []
    for b in range(start, end, ROWS):
        pat = []
        for ch in range(4):
            rws = []
            for r in range(b, b + ROWS):
                cell = T[ch].get(r) if r < end else None
                if cell is None: rws.append((0, None, None))
                else: rws.append((cell[0], cell[1], cell[2]))
            pat.append(rws)
        steps.append(pat)
    return steps

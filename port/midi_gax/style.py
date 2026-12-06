"""Arrange a GM MIDI for GAX 3 in one composer's way, with the instruments of the composer's song closest to it.

The closest song (songstats.py) gives the instrument set, the channel count, the header (volume, mixing rate)
and the host engine (the song's own game). Passport's voices are reduced to that many channels the way the
composer's songs share channels: fixed roles where they can, notes that matter most first (melody, bass,
kick/snare, then riffs, chord tops, inner chord notes), instrument changes within a channel where needed.

Composer habits (measured over their GAX songs, see README):
  Schioeler  speed restated at row 0 of every pattern (channel 0), set-volume on every note, staccato by an
             effect-only C00 one row after the note (gate) or a note-off, echo of a line on a free channel two
             rows later at half volume, no volume slides, pitch falls with effect 2
  Linzner    note-offs (usually 1-2 rows after the note, about half way to the next note), volume slides down
             (B01-B04) on held notes, instrument changes within channels, set-volume on fewer notes (128/160/64),
             speed restated on the channel his song uses, vibrato instruments where his game has them

usage: style.py <composer: schioeler|linzner> <mid> <sf2> <out dir>
"""
import sys, os, json, math, pickle, glob, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, '/home/user/NAT/port/gax_restyle', '/home/user/NAT/port/ghx_gax']
import hostlib, gaxwrite as W, songstats, midi_notes, wdszones, gmclass, drumcat

FR = 59.7275
ROWTICKS = 120                                  # one GAX row = a 16th note (tpq 480)
R = 32
COMPOSER = {
    'schioeler': dict(name='Martin Schioeler', game='Sigma Star Saga', file='34 BGM #34.minigsf', nch=8, speed_ch=0, stick=2.0,
                      gate=True, offs=False, echo=(2, 0.5), slides=False, c_every=True),
    'linzner': dict(name='Manfred Linzner', game='Iridion II', file='006 Tearing.minigsf', nch=6, speed_ch=2, stick=0.8,
                    gate=False, offs=True, echo=None, slides=True, c_every=False, drum_chs=[0], speed=5),
}
ROLE_PRIO = dict(hit=9, lead=8, bass=7, brass=6, sbass=5.5, arp=5, chords=2.0, comp=1.5)
DRUM_PRIO = {36: 7, 35: 7, 38: 7, 40: 7, 49: 5.5, 57: 5.5, 42: 4, 44: 3.5, 46: 4.5, 41: 4.5, 43: 4.5, 45: 4.5, 47: 4.5, 48: 4.5, 50: 4.5}


# ------------------------------------------------------------------ data
def tune_of(P, T, PT, game, key):
    x = P[game]['inst'][key]; k = f"{game}|{key[0]:x}|{key[1]}"
    fixed = bool(x['rows'] and x['rows'][0]['fixed'])
    t = T.get(k)
    if t is None and not fixed and not x.get('perc') and PT.get(k) is not None: t = PT[k] + 68.0
    return None if fixed else t


def fs_eff(x, note):
    """effective sample rate (Hz) of the instrument's first sample played at GAX note `note`"""
    r0 = x['rows'][0]; slot = max(r0['smp'], 1) - 1; p = x['samples'][slot]['pitch']
    n = 0 if r0['fixed'] else note
    return 440 * 2 ** ((n + r0['rel'] + p / 32 - 1) / 12), slot


def drum_feat(x, fs):
    """common-axis drum fingerprint: 14 log bands 40 Hz..12 kHz (share of energy), decay (s to -30 dB), length (s)"""
    x = np.asarray(x, float); x = x - x.mean()
    if len(x) < 32 or not x.any(): return None
    n = 1 << int(np.ceil(np.log2(max(len(x), 2048))))
    S = np.abs(np.fft.rfft(x[:n] * np.hanning(min(len(x), n)), n)) ** 2; f = np.fft.rfftfreq(n, 1 / fs)
    edges = np.geomspace(40, 12000, 15)
    b = np.array([S[(f >= a) & (f < c)].sum() for a, c in zip(edges[:-1], edges[1:])]); b = np.log10(b / max(b.sum(), 1e-12) + 1e-5)
    e = np.sqrt(np.convolve(x ** 2, np.ones(64) / 64, 'same')) + 1e-9; edb = 20 * np.log10(e / e.max()); pk = int(np.argmax(e))
    below = np.where(edb[pk:] < -30)[0]; dec = (below[0] if len(below) else len(x) - pk) / fs
    return np.r_[b / 1.5, math.log10(dec + 0.01) * 1.5, math.log10(len(x) / fs + 0.01)]


# ------------------------------------------------------------------ arrangement
def arrange(who, mid, sf2, out):
    C = COMPOSER[who]; game = C['game']
    P = pickle.load(open(os.path.join(HERE, 'pal_all.pkl'), 'rb')); T = json.load(open(os.path.join(HERE, 'probe/tune.json')))
    PT = pickle.load(open(os.path.join(HERE, 'pal_tune_fixed.pkl'), 'rb')); songstats.PT.update(PT)
    vecs = pickle.load(open(os.path.join(HERE, 'vecs.pkl'), 'rb'))
    G = P[game]; s0 = next(s for s in G['songs'] if s['file'] == C['file']); iset0 = s0['instruments']
    # instrument usage stats over the whole game (the song where each instrument plays most)
    gv = {}
    for s in G['songs']:
        st = songstats.gax_stats(s, P, T, {}, vecs)
        if not st: continue
        for v in st['voices']:
            if v['drum']: continue
            k = (s['instruments'], v['ins'])
            if k not in gv or v['notes'] > gv[k]['notes']: gv[k] = v
    st0 = songstats.gax_stats(s0, P, T, {}, vecs)
    m = songstats.midi_voices(mid, sf2)
    d, parts, match = songstats.song_distance(m, st0)
    # ---- instruments per MIDI channel: the closest song's match, else the game's best fit
    inst_for = {}; why = {}
    used0 = {(iset0, v['ins']) for v in st0['voices'] if not v['drum']}
    for mv in m['voices']:
        if mv['drum']: continue
        b = next((bn for a, bn, c in match if a == mv['name']), None)
        if b and b != 'drums':
            k = (iset0, int(b.split()[1])); inst_for[mv['ch']] = k; why[mv['ch']] = f'matched in {C["file"]}'
            continue
        best = min(gv.items(), key=lambda kv: songstats.voice_cost(mv, kv[1])[0] - (0.3 if kv[0] in used0 else 0))
        inst_for[mv['ch']] = best[0]; why[mv['ch']] = 'game palette' + (' (same song)' if best[0] in used0 else '')
    # ---- tuning of the chosen pitched instruments, measured on the host engine at the host song's rate and volume
    import probe2
    want = sorted({k for k in inst_for.values()})
    lo_hi = {}
    for c, k in inst_for.items():
        x = G['inst'][k]; t0 = tune_of(P, T, PT, game, k) or 0.0; rn = int(x.get('rawnote') or 48)
        lo_hi.setdefault(k, set()).update({rn - 12, rn, rn + 12})
    res = probe2.probe(game, [(k, sorted(n for n in lo_hi[k] if 13 <= n <= 84)) for k in want], os.path.join(out, 'tune_probe'), C['file'],
                       rate=s0['rate'] or 15769, volume=s0['volume'])
    TUNE = {}
    for k in want:
        t_ = probe2.probe.tune_from(res.get(k[1], []))
        if t_ is None:      # same sample as an instrument with a measured tuning: differs only by row rel and slot pitch
            import hashlib
            x = G['inst'][k]; r0 = x['rows'][0]; sl = max(r0['smp'], 1) - 1; h = hashlib.md5(x['blobs'][sl]).hexdigest()
            for k2, x2 in G['inst'].items():
                if k2 == k or not x2['rows']: continue
                r2 = x2['rows'][0]; s2 = max(r2['smp'], 1) - 1
                if s2 >= len(x2['blobs']) or hashlib.md5(x2['blobs'][s2]).hexdigest() != h or r2['fixed']: continue
                t2 = probe2.probe.tune_from(res.get(k2[1], [])) if k2 in want else T.get(f"{game}|{k2[0]:x}|{k2[1]}")
                if t2 is None: continue
                t_ = t2 + (r0['rel'] - r2['rel']) + (x['samples'][sl]['pitch'] - x2['samples'][s2]['pitch']) / 32; break
        TUNE[k] = t_ if t_ is not None else tune_of(P, T, PT, game, k)
    # ---- drum map: every GS drum key -> the game's percussion instrument that sounds closest (on a common Hz axis)
    S2 = wdszones.SF(sf2); M = midi_notes.load(mid)
    cats = drumcat.classify_game(P, T, PT, game)
    in_song = {(iset0, i) for i in s0['used_instruments']}
    feat = {}
    for k, v in cats.items():
        x = G['inst'][k]; fs, slot = fs_eff(x, v['note'])
        feat[k] = drum_feat((np.frombuffer(x['blobs'][slot], np.uint8).astype(float) - 128) / 128, fs)
    drum_for = {}
    for key in sorted({n['note'] for n in M['notes'] if n['ch'] == 9}):
        z = S2.find(0, 0, key, 100, drum=True)
        if not z: continue
        z = z[0]; fs = z['rate'] * 2 ** ((key - z['root'] + z['coarse'] + (z['fine'] + z['corr']) / 100) / 12)
        f = drum_feat(S2.pcm(z).astype(float) / 32768, fs); want = drumcat.GS_CAT.get(key, 'perc')
        best = None
        for step, cat in enumerate(drumcat.FALLBACK[want]):
            for k, v in cats.items():
                if v['cat'] != cat or feat[k] is None: continue
                sc = float(np.linalg.norm(feat[k] - f)) + 3.0 * step - (1.0 if k in in_song else 0) - 0.8 * math.log10(v['notes'])
                if best is None or sc < best[0]: best = (sc, k, v)
        if best is None: continue
        sc, k, v = best; note = v['note']
        x = G['inst'][k]
        if want == 'tom' and not x['rows'][0]['fixed']: note = int(note + round((key - 45) * 1.5))
        drum_for[key] = (k, note, round(sc, 2), v['cat'])
    # the composer's own explicit volumes and note counts for instruments the host song uses
    import glob as _g
    gd = next(pickle.load(open(f, 'rb')) for f in sorted(_g.glob(os.path.join(HERE, '../gaxsim/data/*.pkl'))) if pickle.load(open(f, 'rb'))['name'] == game)
    gs = next(x for x in gd['songs'] if x['file'] == C['file']); cvol = collections.defaultdict(list); insong_n = collections.Counter()
    for t_, c_, n_, i_, tr_, fx_, p_ in songstats.gax_song_events(gs)[0]:
        insong_n[i_] += 1
        if fx_ == 12: cvol[(iset0, i_)].append(p_)
    # the host song's own kick: a percussion instrument sitting on the downbeats there (macro kits are mis-binned by centroid)
    kc = [(insong_n[k[1]], k) for k, v in cats.items() if k[0] == iset0 and v['sk'] >= 0.6 and insong_n[k[1]] >= 32]
    if kc:
        k = max(kc)[1]
        for key in (35, 36):
            if key in drum_for: drum_for[key] = (k, cats[k]['note'], 0.0, 'kick (host song downbeats)')
    CVOL = {k: float(np.median(v)) for k, v in cvol.items() if len(v) >= 8}
    # ---- notes on the row grid
    notes = []
    for n in M['notes']:
        r = int(round(n['t'] / ROWTICKS)); dr = max(1, int(round(n['dur'] / ROWTICKS)))
        notes.append(dict(ch=n['ch'], p=n['note'], row=r, end=r + dr, vel=n['vel']))
    role = {0: 'chords', 1: 'bass', 2: 'sbass', 3: 'arp', 4: 'lead', 5: 'comp', 6: 'lead', 7: 'brass', 8: 'hit'}
    by_row = collections.defaultdict(list)
    for n in notes: by_row[(n['ch'], n['row'])].append(n)
    for n in notes:
        if n['ch'] == 9: n['prio'] = DRUM_PRIO.get(n['p'], 3); n['role'] = 'drums'; continue
        rl = role[n['ch']]; pr = ROLE_PRIO[rl]
        grp = by_row[(n['ch'], n['row'])]
        if len(grp) > 1:
            top = max(g['p'] for g in grp); low = min(g['p'] for g in grp)
            if n['p'] == top: pr += 2.0
            elif rl in ('chords', 'comp') and n['p'] == low and n['p'] < 50: pr += 0.5
            else: pr -= 0.5 * sorted([g['p'] for g in grp], reverse=True).index(n['p'])
        if rl == 'sbass' and n['p'] < 50: pr = 3.0                          # synth bass low notes double the slap bass
        n['prio'] = pr; n['role'] = rl
    # doublings of a louder part at the same row and pitch class drop down
    at = collections.defaultdict(list)
    for n in notes: at[n['row']].append(n)
    for n in notes:
        if n['ch'] == 9: continue
        if any(o is not n and o['ch'] != 9 and o['prio'] > n['prio'] and (o['p'] - n['p']) % 12 == 0 for o in at[n['row']]): n['prio'] -= 2.5
    # ---- channel allocation
    nch = C['nch']; chan = [dict(end=-1, prio=0, role=None, ins=None, last=-99) for _ in range(nch)]
    placed = []; dropped = 0; global LAST_PLACED; LAST_PLACED = placed
    total_rows = max(n['end'] for n in notes) + 8
    for r in range(total_rows):
        here = sorted([n for n in notes if n['row'] == r], key=lambda n: -n['prio'])
        taken = set()
        for n in here:
            ins = drum_for[n['p']][0] if n['ch'] == 9 else inst_for.get(n['ch'])
            if ins is None: continue
            best = None
            dch = C.get('drum_chs')
            cand = range(nch) if not dch else (dch if n['role'] == 'drums' else [c for c in range(nch) if c not in dch])
            for c in cand:
                if c in taken: continue
                st = chan[c]; free = st['end'] <= r
                if not free and st['prio'] >= n['prio'] - 0.5: continue
                score = 0.0
                if st['role'] == n['role']: score -= C['stick']
                if st['ins'] == ins: score -= 0.5
                if not free: score += 3 + st['prio'] - n['prio'] * 0.2
                if who == 'linzner' and n['role'] == 'drums' and c != 0 and chan[0]['end'] <= r: score += 1.5   # his drums sit on channel 0
                if best is None or score < best[0]: best = (score, c)
            if best is None: dropped += 1; continue
            c = best[1]; taken.add(c)
            chan[c].update(end=max(n['end'], r + 1), prio=n['prio'], role=n['role'], ins=ins, last=r)
            n['gch'] = c; n['ins'] = ins; placed.append(n)
    # ---- write the song
    total = (total_rows + 2 * R - 1) // R * R
    S = W.Song(nch, R); cells = collections.defaultdict(dict)
    bank = hostlib.Bank(); idx = {}
    def gidx(k):
        if k not in idx:
            x = G['inst'][k]; idx[k] = bank.instrument(x['raw'], x['raw_env'], x['raw_rows'], x['blobs'])
        return idx[k]
    spans = {}
    for n in placed:
        x = G['inst'][n['ins']]
        if n['ch'] == 9: note = drum_for[n['p']][1]
        else:
            t = TUNE.get(n['ins']) if TUNE.get(n['ins']) is not None else (tune_of(P, T, PT, game, n['ins']) or 0.0)
            note = int(round(n['p'] - t)); lo, hi = x.get('span') or (note, note)
            while note < lo - 7 and note + 12 <= 84: note += 12
            while note > hi + 7 and note - 12 >= 13: note -= 12
            top = 96 - (x['rows'][0]['rel'] if x['rows'] else 0) + 1
            while note > top: note -= 12           # fold down by octaves rather than piling up on the clamp
            while note < 2: note += 12
        base = CVOL.get(n['ins']) or x.get('vol') or 255
        acc = min(1.2, max(0.55, n['vel'] / 100))
        vol = int(min(255, round(base * acc / 16) * 16)) or 16
        put_c = C['c_every'] or x.get('vol') is not None or acc < 0.85
        cells[n['gch']][n['row']] = [note, gidx(n['ins']), 12 if put_c else 0, vol if put_c else 0]
        n['gnote'] = note; n['gvol'] = vol
    # note ends, per composer
    byc = collections.defaultdict(list)
    for n in placed: byc[n['gch']].append(n)
    n_off = n_gate = n_slide = n_echo = 0
    for c, L in byc.items():
        L.sort(key=lambda n: n['row'])
        for a, b in zip(L, L[1:] + [None]):
            nxt = b['row'] if b else total
            if a['ch'] == 9: continue
            x = G['inst'][a['ins']]; looped = x.get('looped')
            end = min(a['end'], nxt)
            if end >= nxt or end in cells[c]: continue
            if C['gate']:
                if looped and nxt - end >= 1:
                    cells[c][end] = [None, 0, 12, 0]; n_gate += 1
            elif C['offs']:
                if (looped or (x.get('off_rate') or 0) > 0.3) and nxt - end >= 2:
                    cells[c][end] = [1, 0, 0, 0]; n_off += 1
            if C['slides'] and looped and end - a['row'] >= 10:
                rs = max(a['row'] + 3 * (end - a['row']) // 4, end - 4)
                for rr in range(rs, end):
                    if rr not in cells[c]: cells[c][rr] = [None, 0, 11, int(x.get('slide') or 2)]; n_slide += 1
    # pitch bends of the lead lines: row-level slides (both composers slide with 1xx / 2xx)
    for ch, Lb in M['bends'].items():
        ev = [(int(round(t / ROWTICKS)), v / 8192 * 2) for t, v in Lb]
        if not any(abs(s) > 0.05 for _, s in ev): continue
        rows_b = collections.OrderedDict()
        for r, s in ev: rows_b[r] = s
        for n in [n for n in placed if n['ch'] == ch]:
            cur = 0.0
            for r in range(n['row'] + 1, n['end'] + 1):
                if r not in rows_b: continue
                want = rows_b[r] * 32; dlt = want - cur
                if abs(dlt) < 4 or r in cells[n['gch']]: continue
                p = min(255, int(round(abs(dlt) / 5)))
                cells[n['gch']][r] = [None, 0, 1 if dlt > 0 else 2, p]; cur += (p if dlt > 0 else -p) * 5
    # echo (Schioeler): the lead on a free channel two rows later at half volume
    if C['echo']:
        dl, ratio = C['echo']
        for n in placed:
            if n['role'] != 'lead': continue
            r = n['row'] + dl
            for c in range(nch):
                if c == n['gch']: continue
                busy = any(o['gch'] == c and o['row'] <= r < max(o['end'], o['row'] + 1) for o in byc[c]) or any(rr in cells[c] for rr in range(r, r + 2))
                if busy: continue
                cells[c][r] = [n['gnote'], gidx(n['ins']), 12, max(16, int(n['gvol'] * ratio) // 16 * 16)]
                if C['gate']: cells[c][r + 1] = [None, 0, 12, 0]
                n_echo += 1; break
    # speed restated at row 0 of every pattern
    for pr in range(0, total, R):
        for c in [C['speed_ch']] + list(range(nch)):
            cell = cells[c].get(pr)
            if cell is None: cells[c][pr] = [None, 0, 15, C.get("speed", 5)]; break
            if cell[2] == 0 or (cell[2] == 12 and cell[3] == 255): cell[2], cell[3] = 15, C.get("speed", 5); break
    solo = os.environ.get('SOLO')
    for c, rows in cells.items():
        if solo is not None and c != int(solo): rows = {r: v for r, v in rows.items() if v[2] == 15 and v[0] is None}
        for r, (note, ins, fx, par) in rows.items():
            if note is None: S.put(c, r, None, 0, fx, par)
            else: S.put(c, r, note, ins, fx, par)
    S.length = total
    info = dict(composer=C['name'], closest=dict(game=game, file=C['file'], distance=round(d, 3), parts=parts, match=match),
                instruments={f"ch{c + 1} prog {M['progs'].get(c)}": dict(game_instrument=k[1], why=why[c], tune=None if TUNE.get(k) is None else round(TUNE[k], 2)) for c, k in inst_for.items()},
                drums={str(k): dict(game_instrument=v[0][1], note=v[1], score=v[2], category=v[3]) for k, v in drum_for.items()},
                channels=nch, rows=total, notes_in=len([n for n in notes]), notes_placed=len(placed), dropped=dropped,
                offs=n_off, gates=n_gate, slides=n_slide, echoes=n_echo, bank=len(bank.instruments))
    return S, bank, s0, info


def write(who, mid, sf2, out):
    S, bank, s0, info = arrange(who, mid, sf2, out)
    C = COMPOSER[who]
    lib = [g for g in json.load(open(os.path.join(HERE, 'composer_games.json'))) if g[0] == C['game']][0][2]
    mini = os.path.join(os.path.dirname(lib), C['file'])
    n = hostlib.write_set(out, lib, mini, [(f'passport_{who}', S, dict(rate=s0['rate'], volume=s0['volume'], loop_pattern=0),
                                            {'title': f"Passport ({C['name']} style, {C['game']} instruments)"}, bank)], lib_name=f'passport_{who}.gsflib')
    info['bytes'] = n
    return S, bank, s0, info


if __name__ == '__main__':
    who, mid, sf2, out = sys.argv[1:5]
    S, bank, s0, info = write(who, mid, sf2, out)
    json.dump(info, open(os.path.join(out, 'info.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in info.items() if k not in ('closest',)}, indent=None)[:3000])

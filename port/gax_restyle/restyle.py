"""Re-arrange a GAX 3 song in another composer's style, with that composer's own instruments.

The notes, rhythm, tempo, loop and pattern effects of the source song stay. What changes:

* Instruments: each source instrument (pitched ones with a wide range are split at their median note into
  a low and a high part) is replaced by the closest instrument from the target palette: sample spectrum,
  volume envelope, sustaining vs one-shot, the register the target composer played it in, and pitched vs
  percussive. Per song, one target game is chosen as the "kit" (the game whose instruments fit the song
  best overall); an instrument from another target game is used only when it fits much better.
* Tuning: a note n on source instrument s becomes n + round(tune_s - tune_t), so it sounds at the same pitch
  on the target instrument t. Percussion is played on the note the target composer used for it.
* Pitch macros of the source instrument (octave flips, arpeggio rows) are kept: the target instrument's row
  table is rewritten with the source's relative notes.
* The target composer's habits with that instrument: the volume he played it at (effect C), note-offs
  (share of notes he cut, after how many rows) and volume slides (A/B) on the notes he slid.
"""
import math, collections
import numpy as np
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ghx_gax'))
import gaxwrite as W
from palette import flat

MAX_SAMPLE = 200000


def candidates(P, games):
    out = []
    for g in games:
        for key, x in P[g]['inst'].items():
            if x.get('notes', 0) < 4 or x['spec'] is None: continue
            if max(len(b) for b in x['blobs']) > MAX_SAMPLE: continue
            out.append(x)
    return out


def sources(song, inst):
    """virtual source instruments: (instrument index, part) -> dict(x, notes)"""
    by = collections.defaultdict(list)
    for ev in flat(song):
        for row, n, ins, fx, par in ev:
            if n and n > 1: by[ins].append(n)
    out = {}
    for u, notes in by.items():
        x = inst.get((song['instruments'], u))
        if x is None: continue
        lo, hi = np.percentile(notes, 10), np.percentile(notes, 90)
        if not x['perc'] and hi - lo >= 19:
            m = float(np.median(notes))
            out[(u, 'lo')] = dict(x=x, notes=[n for n in notes if n < m], split=m)
            out[(u, 'hi')] = dict(x=x, notes=[n for n in notes if n >= m], split=m)
        else: out[(u, '')] = dict(x=x, notes=notes, split=None)
    return out


def cost(src, t):
    s = src['x']
    if s['perc'] != t['perc']: return 99.0
    c = 6 * (1 - float(np.dot(s['spec'], t['spec']))) + 2 * float(np.mean(np.abs(s['envc'] - t['envc'])))
    if s['looped'] != t['looped']: c += 0.7
    if not s['perc']:
        sound = float(np.median(src['notes'])) + s['tune']
        c += 0.08 * abs(sound - t['sounding'])
    else:
        c += 0.15 * abs(math.log2(max(len(s['blobs'][0]), 64) / max(len(t['blobs'][0]), 64)))
    return c - 0.05 * math.log1p(t['notes'])


def choose(srcs, P, games, reuse_penalty=0.3, fallback_margin=1.0):
    C = candidates(P, games)
    keys = sorted(srcs, key=lambda k: -len(srcs[k]['notes']))
    costs = {k: np.array([cost(srcs[k], t) for t in C]) for k in keys}
    best_game, best_total = None, 1e9
    for g in games:
        idx = [i for i, t in enumerate(C) if t['game'] == g]
        if len(idx) < 6: continue
        tot = sum(len(srcs[k]['notes']) * min(costs[k][idx]) for k in keys)
        if tot < best_total: best_game, best_total = g, tot
    used = collections.Counter(); pick = {}
    for k in keys:
        c = costs[k] + np.array([reuse_penalty * used[id(t)] for t in C])
        ing = np.array([t['game'] == best_game for t in C])
        i_g = int(np.argmin(np.where(ing, c, 1e9))); i_all = int(np.argmin(c))
        i = i_all if c[i_g] - c[i_all] > fallback_margin else i_g
        pick[k] = (C[i], float(c[i])); used[id(C[i])] += 1
    return best_game, pick


def rows_with_macro(s, t):
    """target row table rewritten with the source's pitch macro (relative to each table's first row)"""
    tr = bytearray(t['raw_rows']); tmpl = tr[:8]; out = bytearray()
    base_t = t['rows'][0]['rel']; base_s = s['rows'][0]['rel']
    for r in s['rows']:
        row = bytearray(tmpl); row[0] = (base_t + r['rel'] - base_s) & 0xFF
        out += row
    raw = bytearray(t['raw']); raw[0x10] = s['raw'][0x10]; raw[0x11] = len(s['rows']); raw[0x12:0x14] = s['raw'][0x12:0x14]
    return bytes(raw), bytes(out)


def arrange(song, inst, P, games, bank):
    srcs = sources(song, inst)
    game, pick = choose(srcs, P, games)
    imap = {}; info = dict(kit=game, instruments=[])
    for k, (t, c) in pick.items():
        s = srcs[k]['x']
        raw, rows = t['raw'], t['raw_rows']
        if s['macro'] and not s['perc'] and not t['perc'] and t['rows']: raw, rows = rows_with_macro(s, t)
        idx = bank.instrument(raw, t['raw_env'], rows, t['blobs'])
        if s['perc']:
            m_s = collections.Counter(srcs[k]['notes']).most_common(1)[0][0]
            nmap = ('perc', m_s, t['mode'])
        else:
            shift = int(round(s['tune'] - t['tune']))
            med = float(np.median(srcs[k]['notes'])) + shift
            oc = 0
            if t.get('rawnote') is not None and abs(t['rawnote'] - med) > 14: oc = int(np.clip(round((t['rawnote'] - med) / 12), -1, 1))
            nmap = ('pitch', shift + 12 * oc)
        if s.get('loud') is not None and t.get('loud') is not None: gain = 10 ** ((s['loud'] - t['loud']) / 20)
        else: gain = (t['vol'] / (s.get('vol') or 255)) if t.get('vol') else 1.0
        imap[k] = dict(t=t, idx=idx, nmap=nmap, s=s, gain=gain)
        info['instruments'].append(dict(source=f'{k[0]}{k[1]}', notes=len(srcs[k]['notes']), target=f"{t['game']} #{t['idx']}", cost=round(c, 2),
                                        map=nmap, off=(round(t.get('off_rate') or 0, 2), t.get('off_delay')), vol=t.get('vol')))

    R = song['rows']; S = W.Song(song['channels'], R)
    stats = collections.Counter()
    for ch, ev in enumerate(flat(song)):
        cur = None; notes_at = [e[0] for e in ev if e[1] and e[1] > 1]
        occupied = {e[0] for e in ev}
        for j, (row, n, ins, fx, par) in enumerate(ev):
            if n is None:                     # effect-only row: rescale volumes for the instrument now playing
                if fx == 12 and cur: par = par * cur['gain']
                S.put(ch, row, None, 0, fx, par); continue
            if n == 1: S.put(ch, row, 1, 0, fx, par); continue
            sp = srcs.get((ins, '')) and (ins, '')
            if not sp:
                sp_ = [k for k in imap if k[0] == ins]
                if not sp_: S.put(ch, row, n, ins, fx, par); continue
                split = srcs[sp_[0]]['split']; sp = (ins, 'lo' if n < split else 'hi')
            m = imap[sp]; cur = m
            if m['nmap'][0] == 'perc': nn = m['nmap'][2] + (n - m['nmap'][1])
            else: nn = n + m['nmap'][1]
            while nn > 96: nn -= 12
            while nn < 2: nn += 12
            if fx == 12: par = par * m['gain']
            elif fx == 0 and abs(m['gain'] - 1) > 0.03: fx, par = 12, 255 * m['gain']
            S.put(ch, row, nn, m['idx'], fx, par); stats['notes'] += 1
            # the target composer's articulation on this instrument
            nxt = next((e[0] for e in ev[j + 1:] if e[1] is not None or e[3] == 12), row + R)
            t = m['t']; gap = nxt - row
            d = max(1, int(round(t['off_ratio'] * gap))) if t.get('off_ratio') else None
            if os.environ.get('NO_ARTIC'): d = None
            if d and (t.get('off_rate') or 0) >= 0.25 and gap > d and (row + d) not in occupied and (t['off_rate'] >= 0.6 or gap >= (t.get('gap') or 0)):
                S.put(ch, row + d, 1, 0, 0, 0); stats['offs'] += 1; occupied.add(row + d)
            elif (t.get('slide_rate') or 0) >= 0.25 and t.get('slide') and gap > 2 and (row + 1) not in occupied:
                S.put(ch, row + 1, None, 0, *t['slide']); stats['slides'] += 1; occupied.add(row + 1)
    S.length = max(S.length, R * song['patterns'])
    # volumes keep the source's balance; if they need more than the maximum, the song volume goes up instead
    vols = [c[3] for cells in S.cells for c in cells.values() if c[2] == 12]
    top = float(np.percentile(vols, 98)) if vols else 255
    scale = 255 / top if top > 0 else 1.0
    for cells in S.cells:
        for r, c in cells.items():
            if c[2] == 12: cells[r] = (c[0], c[1], 12, int(max(0, min(255, round(c[3] * scale)))))
    info['stats'] = dict(stats); info['volume_scale'] = round(1 / scale, 3)
    info['instruments_gain_db'] = {f'{k[0]}{k[1]}': round(20 * math.log10(v['gain']), 1) for k, v in imap.items()}
    return S, info


def scale_vol(v, m):
    tv, sv = m['t'].get('vol'), m['s'].get('vol')
    if tv is None: return v
    return int(max(0, min(255, round(v * tv / (sv if sv else 255)))))

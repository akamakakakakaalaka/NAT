"""Note-level transcription of a GHX (Shin'en, Game Boy) song from its sound-register writes.

Row starts come from GHX's global row tick countdown (WRAM 0xDEBD reloads at each row; the
reload value is the speed, which can alternate), pattern rows from 0xDEC1 (16 rows per pattern).
A note starts where a channel triggers, or changes pitch audibly, on a row start; triggers
between row starts are the instrument's own retriggers. Each note keeps its per-frame pitch
offsets (relative to its first frame) so arpeggios, vibrato, octave flips and slides can be told
apart, and its Game Boy volume envelope.
"""
import numpy as np, subprocess, math, os, json, collections
import gbregs as g

GBS = None


def probe(song, n, addr, cnt, path):
    if not os.path.exists(path):
        subprocess.run([g.GBS2WAV, '--probe', GBS, path, str(song), str(n), hex(addr), str(cnt)], check=True)
    return np.fromfile(path, np.uint8).reshape(n, cnt).astype(int)


def env_volume(env, frames):
    """GB envelope: initial volume, direction, step period in 1/64 s; returns volume per frame."""
    v0, up, per = env >> 4, env & 8, env & 7
    out = []
    for f in range(frames):
        if per == 0: out.append(v0); continue
        steps = int(f * (64 / 59.7275) / per)
        out.append(min(15, v0 + steps) if up else max(0, v0 - steps))
    return out


def classify(offs):
    """offs: per-frame pitch offsets in semitones from the note's first frame."""
    o = np.array([x for x in offs if x is not None])
    if len(o) == 0: return dict(kind='plain')
    r = np.round(o).astype(int); dev = np.abs(o - r).max()
    vals = sorted(set(r.tolist()))
    if len(vals) == 1 and dev < 0.3: return dict(kind='plain')
    if dev >= 0.3 and np.abs(o).max() < 1.2: return dict(kind='vibrato')
    if set(vals) <= {0, 12, -12, 24, -24}: return dict(kind='octave')
    changes = int(np.sum(np.diff(r) != 0))
    pcs = sorted({v % 12 for v in vals})
    if changes >= 2 and len(vals) >= 2 and np.abs(np.diff(r)).max() >= 3:
        # monotonic runs are slides, cycling sets are arpeggios
        mono = np.all(np.diff(r) >= 0) or np.all(np.diff(r) <= 0)
        if mono and len(vals) >= 3 and changes == len(vals) - 1: return dict(kind='slide', to=int(r[-1]))
        return dict(kind='arp', intervals=vals, pcs=pcs)
    if np.all(np.diff(o) >= -0.05) or np.all(np.diff(o) <= 0.05): return dict(kind='slide', to=float(o[-1]))
    return dict(kind='other', intervals=vals)


def transcribe(gbs, song, seconds, logdir='logs'):
    global GBS; GBS = gbs
    n = int(seconds * 59.7275)
    r = g.log(gbs, song, n, f'{logdir}/s{song:02d}_{n}.bin')
    F = g.frames(r, n)
    tick = probe(song, n, 0xDEBD, 1, f'{logdir}/tick_{song:02d}_{n}.bin')[:, 0]
    prow = probe(song, n, 0xDEC1, 1, f'{logdir}/prow_{song:02d}_{n}.bin')[:, 0]
    starts = [f for f in range(1, n) if tick[f] > tick[f - 1]]
    rowset = set(starts)
    pattern_starts = [f for f in starts if prow[f] > prow[f - 1]]
    notes = {0: [], 1: [], 3: []}
    for c in (0, 1, 3):
        cur = None
        vol = [0] * n; pitch = [None] * n
        last_env, last_trig = 0, None
        for f in range(n):
            st = F[f]['ch'][c]
            if st['trig']: last_env, last_trig = st['env'], f
            if last_trig is not None:
                vol[f] = env_volume(last_env, f - last_trig + 1)[-1]
            if c < 2:
                hz = g.hz_sq(st['freq']); pitch[f] = g.midi(hz) if hz > 0 else None
        for f in starts:
            st = F[f]['ch'][c]
            if st['trig'] and (st['env'] >> 4) > 0:
                kind = 'trig'
            elif c < 2 and cur is not None and vol[f] > 0 and pitch[f] is not None and cur['pitch'] is not None \
                    and abs(pitch[f] - (cur['pitch'] + (cur['offs'][f - cur['start']] if f - cur['start'] < len(cur['offs']) else 0))) > 0.6 \
                    and not st['trig']:
                kind = 'legato'
            else:
                continue
            if cur: notes[c].append(cur)
            cur = dict(start=f, pitch=pitch[f] if c < 2 else None, env=F[f]['ch'][c]['env'], duty=F[f]['ch'][c].get('duty'),
                       noise=F[f]['ch'][c].get('noise'), how=kind, offs=[], vols=[], noises=[], end=None)
        if cur: notes[c].append(cur)
        # fill per-frame data and ends
        nl = notes[c]
        for k, nt in enumerate(nl):
            nxt = nl[k + 1]['start'] if k + 1 < len(nl) else n
            end = nxt
            for f in range(nt['start'], nxt):
                if vol[f] == 0 and f > nt['start']: end = f; break
            nt['end'] = end
            nt['vols'] = vol[nt['start']:end]
            if c < 2:
                nt['offs'] = [(pitch[f] - nt['pitch']) if (pitch[f] is not None and nt['pitch'] is not None) else None
                              for f in range(nt['start'], end)]
                nt['cls'] = classify(nt['offs'])
            else:
                nt['noises'] = [F[f]['ch'][3]['noise'] for f in range(nt['start'], min(end, nt['start'] + 8))]
    pan = [F[f]['pan'] for f in range(n)]
    return dict(song=song, frames=n, row_starts=starts, pattern_starts=pattern_starts, speeds=[int(tick[f]) + 1 for f in starts],
                notes=notes, pan=pan)

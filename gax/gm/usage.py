"""How every instrument of a game is used in its songs: register, note lengths, chords, bass or lead, drum-like or melodic."""
import os, sys, collections, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gax2xm as X
import pitch as P


def main_slot(ins, note, ticks=30):
    """the slot that carries most of the sound, with its reading pitch relative to the note (semitones) and whether it is fixed"""
    q = X.simulate(ins, int(round(note * 32)), ticks); c = collections.Counter()
    for a in q:
        if a[5] and a[2] and ins['slots'][a[0]]['data'] is not None: c[(a[0], round(a[1] / 32 - (0 if a[4] == 1 else note), 4), a[4] == 1)] += a[2]
    return c.most_common(1)[0][0] if c else None


def profile(songs, notes):
    """{(iset, ins): record}; notes = tracks.voices() of every song (with 'aud', the tick a voice falls silent)"""
    U = {}
    for si, (s, q) in enumerate(zip(songs, notes)):
        if not q: continue
        V = [v for L in q['chans'] for v in L if v['ins'] in s['inst']]; T = max(1, q['end'])
        for v in V:
            k = (s['iset'], v['ins']); u = U.get(k)
            if u is None: u = U[k] = dict(ins=s['inst'][v['ins']], n=0, songs=collections.Counter(), keys=collections.Counter(), dur=[], gate=[], vol=[], bends=0, offs=0, onsets=[], chans=collections.Counter())
            u['n'] += 1; u['songs'][si] += 1; u['keys'][round(v['note'])] += 1; u['dur'].append(v['aud'] - v['t0']); u['vol'].append(v['vol']); u['bends'] += bool(v['bend']); u['offs'] += v['off'] is not None
            u['gate'].append((v['off'] if v['off'] is not None else v['end']) - v['t0']); u['onsets'].append((si, v['t0'], v['note'], v['aud'], v['ch'])); u['chans'][(si, v['ch'])] += 1
    for k, u in U.items():
        med = sorted(u['keys'].elements())[u['n'] // 2]; u['med'] = med; m = main_slot(u['ins'], med); u['main'] = m
        if m is None: continue
        sl = u['ins']['slots'][m[0]]; rel = m[1] + (0 if m[2] else med); fs = X.rate_of(rel * 32); f = P.fundamental(sl['data'], sl, fs); u['pitch'] = f; u['fs'] = fs
        u['hz'] = fs / f['P'] if f['P'] else None; u['midi'] = 69 + 12 * math.log2(u['hz'] / 440) if u['hz'] else None          # at the median key
        u['off'] = None if u['midi'] is None or m[2] else u['midi'] - med; u['fixed'] = m[2]
    return U


def plain(data, **slot):
    """an instrument that just plays a recording once (a macro row with step 0 would be silent, so step 1 on a sample tuned one semitone down)"""
    return dict(idx=-1, vib=None, env=None, speed=1, rows=[dict(rel=1, fixed=0, smp=1, b3=0, fx=[(0, 0), (0, 0)])], slots=[dict(dict(pitch=-32, b2=0, bidir=0, start=0, ls=0, le=0, i10=0, u14=0, u16=0, id=-1, data=data), **slot)])


def spare(ins, note=60):
    """usage record of an instrument that no song plays, for a second-long note in the middle of its range"""
    for _ in range(4):
        m = main_slot(ins, note)
        if m is None: return None
        sl = ins['slots'][m[0]]; rel = m[1] + (0 if m[2] else note); fs = X.rate_of(rel * 32); f = P.fundamental(sl['data'], sl, fs); hz = fs / f['P'] if f['P'] else None; midi = 69 + 12 * math.log2(hz / 440) if hz else None
        if m[2] or midi is None or 42 <= midi <= 84 or f['clear'] < .6: break
        note += 12 * int(round((60 - midi) / 12))
    return dict(ins=ins, n=0, songs=collections.Counter(), keys=collections.Counter({note: 1}), dur=[60], gate=[60], vol=[255], bends=0, offs=0, onsets=[], chans=collections.Counter(), med=note, main=m, pitch=f, fs=fs, hz=hz, midi=midi,
                off=None if midi is None or m[2] else midi - note, fixed=m[2], role=dict(n=0, poly=0, bass=0, top=0, alone=0), spare=True)


def roles(songs, notes, U):
    """adds to every record: poly (same instrument sounding together), bass / top (share of its notes that are the lowest / highest pitched sound), others"""
    for si, (s, q) in enumerate(zip(songs, notes)):
        if not q: continue
        N = []
        for L in q['chans']:
            for v in L:
                u = U.get((s['iset'], v['ins']))
                if not u or u.get('main') is None: continue
                pit = u['midi'] + v['note'] - u['med'] if u.get('off') is not None and u['pitch']['clear'] > .6 else None
                N.append((v['t0'], v['aud'], pit, (s['iset'], v['ins'])))
        N.sort(key=lambda x: x[0]); live = []
        for i, (a, b, p, k) in enumerate(N):
            live = [x for x in live if x[1] > a]; near = live + [x for x in N[i + 1:i + 24] if x[0] <= a + 1]; u = U[k]
            r = u.setdefault('role', dict(n=0, poly=0, bass=0, top=0, alone=0)); r['n'] += 1; same = [x for x in near if x[3] == k]; pp = [x[2] for x in near if x[2] is not None and x[3] != k]
            r['poly'] += bool([x for x in same if abs(x[0] - a) <= 2]); allp = pp + [x[2] for x in same if x[2] is not None]
            if p is not None: r['bass'] += all(p < y - .5 for y in allp) if allp else 0; r['top'] += all(p > y + .5 for y in allp) if allp else 0
            r['alone'] += not near; live.append((a, b, p, k))
    return U

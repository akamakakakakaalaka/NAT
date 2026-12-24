"""What every channel of a GAX song plays, as notes: when a note starts and ends, its pitch and volume moves.

voices(song) -> dict(chans=[[voice, ...] per channel], rows=[(position, row, first tick, ticks)], end=ticks, loop=first tick of the loop)
voice: t0, end (tick it stops sounding or is cut), off (tick of the note-off or None), ins (instrument number),
       note (semitones, GAX numbering, transpose included), vol (0-255), bend [(tick, semitones)], vols [(tick, vol)], cut (ended by the next note)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import gax2xm as X
import gaxsim as M


def voices(s, cap=60 * 900):
    od, cells = X.order(s); rows = []; t = 0; loop = 0
    for pp, rr in enumerate(od):
        if pp == s['loop']: loop = t
        for r, sp in rr:
            rows.append((pp, r, t, sp)); t += sp
    end = min(t, cap); out = []
    for ch in range(s['nch']):
        c = M.Chan(s); L = []; v = None; tr = s['chans'][ch]
        for pp, r, a, sp in rows:
            if a >= end: break
            cell = cells[ch][pp].get(r); x = tr[pp]['tr']
            if cell is None and (not c.on) and c.delay is None: c.fx = (0, 0); continue
            quiet = cell is None or cell[3] not in (1, 2, 3, 10, 11, 14)
            for k in range(sp):
                n = a + k
                st = c.step(cell, x, k)
                if st is None:
                    if v is not None: v['end'] = n; v = None
                    continue
                if st['start']:
                    if v is not None: v['end'] = n; v['cut'] = True
                    v = dict(ch=ch, t0=n, end=None, off=None, ins=st['ins'], note=c.base / 32, vol=c.vol, bend=[], vols=[], cut=False, row=(pp, r)); L.append(v); b = c.base; w = c.vol
                elif v is not None:
                    if c.base != b: v['bend'].append((n, c.base / 32)); b = c.base
                    if c.vol != w: v['vols'].append((n, c.vol)); w = c.vol
                if v is not None and v['off'] is None and c.off is not None: v['off'] = n
        if v is not None and v['end'] is None: v['end'] = end
        out.append(L)
    return dict(chans=out, rows=rows, end=end, loop=loop)


def audible(ins, v):
    """tick at which a voice has died away (sample over, envelope at zero, or cut)"""
    n = max(1, v['end'] - v['t0']); off = None if v['off'] is None else v['off'] - v['t0']
    lev = M.env_levels(ins['env'], min(n, 3000), off); k = len(lev)
    while k > 1 and lev[k - 1] == 0: k -= 1
    q = X.simulate(ins, int(round(v['note'] * 32)), min(n, 240)); u = 0.0; dead = None; last = 0
    for t, (sl, pitch, vol, new, _, snd) in enumerate(q):
        d = ins['slots'][sl]
        if new or t == 0: u = float(d['start'])
        u += X.rate_of(pitch) / M.FPS
        loop = d['le'] > d['ls']
        if snd and vol and d['data'] is not None and (loop or u < len(d['data'])): last = t + 1
    if last < len(q): return v['t0'] + min(k, last)
    d = ins['slots'][q[-1][0]]
    if d['data'] is not None and not d['le'] > d['ls']: k = min(k, last + int((len(d['data']) - u) / (X.rate_of(q[-1][1]) / M.FPS)) + 1)
    return v['t0'] + min(k, n)

#!/usr/bin/env python3
"""Tick-level model of the GAX player: what every song channel does on every frame (one tick = one frame, 59.7275 Hz).

Pitch is kept in 1/32 semitone: a sample is read at 440 * 2^((pitch/32 - 1)/12) samples per second.
Checked frame by frame against the engine's own channel records (see README.md, "GAX to XM").
"""
FPS = 59.7275


class Macro:
    """an instrument's own row list: sample slot, pitch offset or fixed pitch, volume and slides, one step per tick"""
    def __init__(m, ins):
        m.ins = ins; m.rows = ins['rows']; m.speed = max(1, ins['speed']); m.r = 0; m.wait = 0
        m.smp = 0; m.rel = 0; m.fixed = 0; m.vol = 255; m.slide = 0; m.fx = (); m.timer = 0; m.new = False

    def tick(m):
        m.new = False
        if m.rows and m.wait == 0 and m.r < len(m.rows):
            for _ in range(8):                                  # a jump lands on its row in the same tick
                q = m.rows[m.r]; m.r += 1; m.wait = m.speed; m.fx = q['fx']
                if q['rel']:
                    m.rel = q['rel'] * 32; m.fixed = q['fixed']; m.slide = 0
                if q['smp']: m.smp = q['smp'] - 1; m.new = True
                jump = None
                for e, p in q['fx']:
                    if e == 12: m.vol = p
                    elif e == 15: m.speed = m.wait = max(1, p)
                    elif e == 6: m.timer = p
                    elif e == 5: jump = p
                break
            m.jump = jump
        elif m.wait == 0: m.fx = (); m.jump = None
        for e, p in m.fx:
            if e == 1: m.slide += p
            elif e == 2: m.slide -= p
            elif e == 10: m.vol = min(255, m.vol + p)
            elif e == 11: m.vol = max(0, m.vol - p)
        if m.wait: m.wait -= 1
        if m.wait == 0 and m.rows and m.jump is not None:
            if m.timer == 0: m.r = min(m.jump, len(m.rows) - 1)
            else: m.timer -= 1
            m.jump = None


def env_levels(env, n, off=None):
    """envelope level on ticks 0..n-1, with the note-off on tick off (None: held)"""
    if not env: return [255] * n
    pts = env['pts']; sus = env['sus']; l0, l1 = env['loop']; l1 = l1 if l0 < len(pts) else 255; out = []; x = 0
    for t in range(n):
        if off is not None and t >= off and sus == 255: out.append(0); continue
        k = 0
        while k + 1 < len(pts) and pts[k + 1][0] <= x: k += 1
        if k + 1 < len(pts):
            y = pts[k][2] + (pts[k + 1][1] * (x - pts[k][0]) >> 8)
        else: y = pts[-1][2]
        out.append(max(0, min(255, y)))
        if sus != 255 and sus < len(pts) and x == pts[sus][0] and (off is None or t < off): continue
        if l1 != 255 and l1 < len(pts) and x == pts[l1][0]: x = pts[l0][0]; continue
        x += 1
    return out


def order(s, passes=1):
    """rows in playing order: (pattern, row, ticks), following F, 7 and D. The loop start is the row index returned."""
    cells = [[{r[0]: r for r in p['rows']} for p in ch] for ch in s['chans']]
    speed, alt, out, brk = 6, None, [], 0; start = {}
    seq = list(range(s['npat'])) + [p for _ in range(passes - 1) for p in range(s['loop'], s['npat'])]
    for p in seq:
        r, brk = brk, 0; start.setdefault(p, len(out))
        while r < s['rows']:
            nxt = None
            for ch in cells:
                c = ch[p].get(r)
                if not c: continue
                if c[3] == 15 and c[4]: speed = c[4]; alt = None
                elif c[3] == 7 and c[4]: alt = [c[4] >> 4, c[4] & 15]; speed = alt[0]
                elif c[3] == 13: nxt = c[4]
            out.append((p, r, max(1, speed)))
            if alt: alt.reverse(); speed = alt[0]
            r += 1
            if nxt is not None: brk = nxt if nxt < s['rows'] else 0; break
    return out, start.get(s['loop'], 0)


class Chan:
    """one song channel; step(cell, tick) returns (instrument, slot, pitch, note volume, macro volume, note start, off)"""
    def __init__(c, s):
        c.s = s; c.ins = None; c.mac = None; c.base = 0; c.target = 0; c.vol = 255; c.off = None; c.t = 0; c.on = False; c.delay = None

    def trigger(c, note, ins, tr):
        x = c.s['inst'].get(ins) if ins else None
        c.ins = x; c.on = x is not None
        if note: c.base = c.target = (note + tr) * 32
        if x: c.mac = Macro(x)
        c.vol = 255; c.off = None; c.t = 0

    def step(c, cell, tr, tick):
        started = False
        if tick == 0:
            c.fx = (0, 0)
            if cell:
                _, note, ins, e, p = cell; c.fx = (e, p)
                c.delay = None
                if e == 14 and p >> 4 == 13 and note is not None: c.delay = (p & 15, note, ins, tr)
                elif note == 1:
                    if c.off is None: c.off = c.t
                elif note is not None:
                    if not ins:                                 # legato: only the pitch jumps
                        if note: c.base = c.target = (note + tr) * 32
                    elif e == 3 and c.on and note:
                        if c.off is not None:                       # after a note-off: a new note that glides from the old pitch
                            old = c.base; c.trigger(note, ins, tr); c.base = old; started = True
                        c.target = (note + tr) * 32
                    else: c.trigger(note, ins, tr); started = True
        if c.delay and tick == c.delay[0]:
            _, note, ins, tr2 = c.delay; c.delay = None
            if note == 1: c.off = c.t if c.off is None else c.off
            else: c.trigger(note, ins, tr2); started = True
        e, p = c.fx
        if e == 1: c.base += p
        elif e == 2: c.base -= p
        elif e == 3 and c.base != c.target:
            c.base = min(c.target, c.base + p) if c.base < c.target else max(c.target, c.base - p)
        elif e == 10: c.vol = min(255, c.vol + p)
        elif e == 11: c.vol = max(0, c.vol - p)
        elif e == 12 and tick == 0: c.vol = p
        if not c.on: return None
        m = c.mac; m.tick(); c.t += 1
        sl = c.ins['slots'][min(m.smp, len(c.ins['slots']) - 1)]
        pitch = (m.rel + 64 if m.fixed else c.base + m.rel) + m.slide + sl['pitch']
        return dict(ins=c.ins['idx'], slot=m.smp, pitch=pitch, vol=c.vol, mvol=m.vol, start=started, age=c.t - 1, off=c.off, new=m.new)

#!/usr/bin/env python3
"""GAX (Shin'en GAX Sound Engine 1.99/2/3) songs -> FastTracker II .xm modules.

usage: gax2xm.py <GSF set folder> <out folder>

Song structure is kept: one XM pattern per order position, the same rows and channels, the same restart position.
Channels without a single note are left out. What an XM cannot express is folded into samples: an instrument whose
macro switches samples, moves pitch or changes volume is played tick by tick at the song's own mixing rate into a new
16-bit sample, one per note it is used on. All other instruments keep the game's 8-bit samples and loops untouched.
"""
import sys, os, struct, math, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gaxsong as G
import gaxsim as M
FPS = M.FPS
BPM = 149                                   # 59.6 ticks a second, the nearest XM tempo to the GBA's 59.7275 frames
CAP = 720                                   # longest baked note in ticks before it is looped


def order(s):
    """(position, [(row, ticks)]) in playing order"""
    cells = [[{r[0]: r for r in p['rows']} for p in ch] for ch in s['chans']]
    ctl = [{} for _ in range(s['npat'])]
    for ch in cells:
        for p in range(s['npat']):
            for r, c in ch[p].items():
                if c[3] in (7, 13, 15): ctl[p].setdefault(r, []).append((c[3], c[4]))
    speed, alt, brk, out = 6, None, 0, []
    for p in range(s['npat']):
        r, brk, rows = brk, 0, []
        while r < s['rows']:
            nxt = None
            for e, v in ctl[p].get(r, ()):
                if e == 15 and v: speed = v; alt = None
                elif e == 7 and v: alt = [v >> 4, v & 15]; speed = alt[0]
                elif e == 13: nxt = v
            rows.append((r, max(1, speed)))
            if alt: alt.reverse(); speed = alt[0]
            r += 1
            if nxt is not None: brk = nxt if nxt < s['rows'] else 0; break
        out.append(rows)
    return out, cells


# ---- samples -------------------------------------------------------------------------------------------------------
def unfold(sl, u):
    """source sample values at unfolded read positions u (samples since the start of the file)"""
    d = sl['data']; n = len(d); ls, le = sl['ls'], min(sl['le'], n); i = u.astype(np.int64)
    if le > ls:
        L = le - ls; o = i - ls; past = i >= le
        if sl['bidir']:
            m = o % (2 * L); i = np.where(past, np.where(m < L, ls + m, le - 1 - (m - L)), i)
        else: i = np.where(past, ls + o % L, i)
        return d[np.clip(i, 0, n - 1)].astype(np.float32)
    return np.where(i < n, d[np.clip(i, 0, n - 1)], 0).astype(np.float32)


def rate_of(pitch): return 440 * 2 ** ((pitch / 32 - 1) / 12)


def simulate(ins, base, T):
    """per tick: slot, pitch, macro volume, sample restart"""
    m = M.Macro(ins); out = []; ns = len(ins['slots'])
    for t in range(T):
        m.tick(); k = min(m.smp, ns - 1)
        out.append((k, (m.rel + 64 if m.fixed else base + m.rel) + m.slide + ins['slots'][k]['pitch'], m.vol, m.new, m.fixed, m.rel != 0))
    return out


def bake(ins, base, T, rate, env_end=None):
    """the macro played for T ticks at the engine's mixing rate -> (int16 data, loop start, loop length)"""
    q = simulate(ins, base, T); spt = rate / FPS; out = []; u = 0.0; acc = 0.0; edges = [0]; win = None
    for t, (k, pitch, vol, new, _, sounding) in enumerate(q):
        sl = ins['slots'][k]
        if new or t == 0:
            u = float(sl['start']); win = [sl['start'], 1, 0] if sl['b2'] and sl['i10'] and sl['u16'] else None
        acc += spt; n = int(acc); acc -= n
        step = rate_of(pitch) / rate
        if sl['data'] is None or not sounding: out.append(np.zeros(n, np.float32)); edges.append(edges[-1] + n); continue
        if win:                                                  # a loop window that walks through the sample
            win[2] += 1
            if win[2] % sl['u16'] == 0:
                w = win[0] + win[1] * sl['u14']
                if w + sl['i10'] > sl['le'] and win[1] > 0: win[1] = -1
                elif w < sl['ls'] and win[1] < 0: win[1] = 1
                w = win[0] + win[1] * sl['u14']
                if 0 <= w and (w + sl['i10'] <= sl['le'] or win[1] < 0): win[0] = w
            v = dict(data=sl['data'], ls=max(0, win[0]), le=win[0] + sl['i10'], bidir=sl['bidir'])
            pos = u + step * np.arange(1, n + 1); out.append(unfold(v, pos) * vol)
            e = pos[-1] if n else u; L = sl['i10']
            u = v['ls'] + (e - v['ls']) % (L * (2 if sl['bidir'] else 1)) if e >= v['le'] else e
        else:
            pos = u + step * np.arange(1, n + 1); out.append(unfold(sl, pos) * vol); u += step * n
        edges.append(edges[-1] + n)
    x = np.concatenate(out) if out else np.zeros(1, np.float32)
    x = np.clip(np.round(x * (256 / 255)), -32768, 32767).astype(np.int16)
    return x, q, edges


def steady_loop(ins, q, edges, rate):
    """a loop for the end of a baked macro: the sample's own loop once the macro has settled -> (start, length) or None"""
    k, pitch, vol, *_ = q[-1]; sl = ins['slots'][k]; s0 = len(q) - 1
    while s0 > 0 and q[s0 - 1][:3] == q[-1][:3] and not q[s0][3]: s0 -= 1
    if sl['data'] is None or sl['b2']: return None
    le = min(sl['le'], len(sl['data']))
    if le <= sl['ls']: return None
    step = rate_of(pitch) / rate; P = (le - sl['ls']) * (2 if sl['bidir'] else 1) / step
    a = edges[s0] + int(max(0, le - sl['start']) / step) + 2       # first moment inside the loop
    room = edges[-1] - a; best = None
    for j in range(1, 4000):
        if j * P > room or j * P > 65536: break
        if j * P < 32: continue
        e = abs(j * P - round(j * P)) / (j * P); g = abs(j * P - round(j * P))
        if best is None or e < best[0]: best = (e, round(j * P))
        if e < 2e-4 and g < .1: break
    return (a, best[1]) if best and best[0] < 2e-3 else None


def pingpong(x, ls, le):
    L = x[ls:le]; return np.concatenate([x[:le], L[::-1]]), ls, 2 * (le - ls)


class Instruments:
    """GAX (instrument, note) -> XM (instrument number, note), with the samples each one needs"""
    def __init__(I, s, need, shift):
        I.s = s; I.need = need; I.shift = shift; I.rate = s['rate'] if 4000 <= s['rate'] <= 48000 else 15769
        I.xi = []; I.map = {}; I.kind = {}; I.lossy = 0

    def classify(I, u):
        if u in I.kind: return I.kind[u]
        ins = I.s['inst'][u]; T = max([v for (a, _), v in I.need.items() if a == u] + [1])
        q = simulate(ins, 0, min(T, 2000)); f = {a[4] for a in q}
        still = len({a[:3] for a in q}) == 1 and not any(a[3] for a in q[1:]) and q[0][5]
        sl = ins['slots'][q[0][0]]
        silent = all(ins['slots'][a[0]]['data'] is None or not a[5] or not a[2] for a in q)
        kind = 'none' if silent else 'raw' if still and not (sl['b2'] and sl['i10'] and sl['u16']) else 'baked'
        I.kind[u] = kind, bool(q) and f <= {1, 255} and f != {0}, q[0]; return I.kind[u]

    def new(I, u, part=0):
        ins = I.s['inst'][u]; env = ins['env']; pts = env['pts'] if env else [(0, 0, 255)]
        peak = max(p[2] for p in pts) or 1
        e = [(p[0] - pts[0][0], int(round(64 * p[2] / peak))) for p in pts][:12]
        for k in range(1, len(e)): e[k] = (max(e[k][0], e[k - 1][0] + 1), e[k][1])    # two points at one time: an XM needs a tick between
        sus, lo = (env['sus'], env['loop']) if env else (255, (255, 255))
        x = dict(gax=u, name='GAX instrument %d%s' % (u, chr(97 + part) if part else ''), env=e if len(e) > 1 else [], peak=peak,
                 sus=sus if sus < len(e) else None, loop=lo if lo[0] < len(e) and lo[1] < len(e) else None,
                 vib=ins['vib'], samples=[], keys={})
        I.xi.append(x); return x

    def tune(I, y): return int(math.floor(y + .5)), int(round((y - math.floor(y + .5)) * 128))

    def get(I, u, base):
        """-> (XM instrument number, XM note 1-96, fixed pitch?) for a GAX note at base (1/32 semitones), None when silent"""
        kind, fixed, q0 = I.classify(u)
        if kind == 'none': return None
        note = 48 if fixed else max(0, min(95, int(round(base / 32)) + I.shift))
        key = (u, 0 if kind == 'raw' else note)
        if key not in I.map:
            ins = I.s['inst'][u]; C = 12 * math.log2(440 / 8363)
            if kind == 'raw':
                k, pitch, vol, *_ = q0; sl = ins['slots'][k]; x = I.new(u); d = sl['data']; ls, le = sl['ls'], min(sl['le'], len(d))
                st = min(max(0, sl['start']), len(d) - 1); loop = None
                y = pitch / 32 - 1 + 48 + C + (0 if fixed else -I.shift)     # where note 0 lands
                rel, ft = I.tune(y - (48 if fixed else 0))
                if le > ls:
                    if st > ls:                                      # starts inside its loop: write the loop out once more
                        n = (2 if sl['bidir'] else 1) * (le - ls); v = dict(sl, le=le)
                        e = max(st, le); w = unfold(v, np.arange(st, e + n)).astype(np.int8); d, loop = w, (e - st, n, 1)
                    else: d, loop = d[st:le], (ls - st, le - ls, 2 if sl['bidir'] else 1)
                else: d = d[st:]
                x['samples'].append(dict(data=d, loop=loop, rel=rel, ft=ft, vol=vol, name='sample %d' % sl['id'])); I.map[key] = (x, 0)
            else:
                T = max([v for (a, b), v in I.need.items() if a == u and (fixed or max(0, min(95, int(round(b / 32)) + I.shift)) == note)] or [v for (a, _), v in I.need.items() if a == u] + [1])
                T = max(2, min(T + 2, CAP + 60)); b = (note - I.shift) * 32
                data, q, edges = bake(ins, b, T, I.rate); loop = None
                if T > 90:
                    z = steady_loop(ins, q, edges, I.rate)
                    if z: loop = (z[0], z[1], 1); data = data[:z[0] + z[1]]
                    elif T > CAP: loop = (edges[CAP // 3], edges[CAP] - edges[CAP // 3], 1); data = data[:edges[CAP]]; I.lossy += 1
                nz = np.nonzero(data)[0]
                if not loop: data = data[:nz[-1] + 1] if len(nz) else data[:1]
                pk = int(np.abs(data.astype(np.int32)).max()) or 1; vol = 255
                if pk < 16000: g = min(255 / 16, 32000 / pk); data = np.round(data * g).astype(np.int16); vol = 255 / g
                y = 48 + 12 * math.log2(I.rate / 8363); rel, ft = I.tune(y - note)
                x = next((x for x in I.xi if x['gax'] == u and len(x['samples']) < 16), None) or I.new(u, sum(x['gax'] == u for x in I.xi))
                x['samples'].append(dict(data=data, loop=loop, rel=rel, ft=ft, vol=vol, name='macro, note %d' % note)); x['keys'][note] = len(x['samples']) - 1
                I.map[key] = (x, len(x['samples']) - 1)
        x, k = I.map[key]
        return I.xi.index(x) + 1, note + 1, fixed, x['samples'][k]['vol'] * x['peak'] / 255


# ---- song ----------------------------------------------------------------------------------------------------------
def tail(env, held, off):
    """how long a note sounds: ticks held until the next note, and the tick of its note-off"""
    if not env: return held if off is None else off + 1
    pts = env['pts']; sus = env['sus']; end = pts[-1][0]; dead = pts[-1][2] == 0 and env['loop'][1] == 255
    if sus == 255:
        n = min(held, off + 1) if off is not None else held
        return min(n, end + 2) if dead else n
    if off is None or not dead: return held
    x = pts[min(sus, len(pts) - 1)][0]
    return min(held, max(off, x) + end - x + 2)


def needs(s, od, cells):
    """(instrument, pitch base) -> longest time it sounds, over the song and once more around its loop"""
    need = {}; flat = []; t = 0
    for p in list(range(s['npat'])) + list(range(min(s['loop'], s['npat'] - 1), s['npat'])):
        for r, sp in od[p]: flat.append((p, r, t)); t += sp
    end = t
    for ch in range(s['nch']):
        cur = None; base = 0
        def close(t1):
            if cur:
                u, b, t0, off = cur; i = s['inst'].get(u)
                if i: need[u, b] = max(need.get((u, b), 1), tail(i['env'], t1 - t0, None if off is None else off - t0))
        for p, r, t in flat:
            c = cells[ch][p].get(r)
            if not c or c[1] is None: continue
            _, note, u, e, v = c
            if not u and note != 1: continue                         # legato, or an empty cell
            if note == 1:
                if cur and cur[3] is None: cur[3] = t
            elif e == 3 and cur and note and cur[3] is None: pass
            elif e == 3 and cur and note:                            # after a note-off: starts again at the old pitch
                close(t); cur = [u, base, t, None]; base = (note + s['chans'][ch][p]['tr']) * 32
            else:
                close(t)
                if note: base = (note + s['chans'][ch][p]['tr']) * 32
                cur = [u, base, t, None] if u else None
        close(end)
    return need


def echo(s, od, pats, level):
    """the mixer's echo as extra channels: the echoed channels again, later and quieter -> how many were added"""
    n, ms, strength = s['echo']; d = ms * FPS / 1000; at = []; t = 0; added = 0
    for p, rows in enumerate(od):
        for ri, (r, sp) in enumerate(rows): at.append((t, p, ri, sp)); t += sp
    used = [c for c in range(n) if any(pats[p][ri][c] for _, p, ri, _ in at)]
    for tap in (1, 2, 3):
        gain = (strength / 16) ** tap; late = int(round(tap * d))
        if gain < .12 or s['nch'] + added + len(used) > 30: break
        for c in used:
            out = {}; j = 0; last = None
            for t, p, ri, sp in at:
                x = pats[p][ri][c]; lv = level.get((c, p, ri), 0); v = int(round(lv * gain)) if lv else 0
                if not x and v == last: continue
                x = x or (0, 0, 0, 0, 0); hold = x[4] & 15 if x[3] == 14 and x[4] >> 4 == 13 else 0; to = t + late + hold
                while j + 1 < len(at) and at[j + 1][0] <= t + late: j += 1
                k = j
                while k + 1 < len(at) and at[k + 1][0] <= to: k += 1
                o = to - at[k][0]
                if o >= at[k][3]: break                              # past the end of the song
                if x[0] == 97:                                      # FastTracker replays a delayed key-off: cut, or use the nearest row
                    if not lv and o: out[k] = out[k] if k in out and out[k][0] else (0, 0, 0, 14, 0xC0 | min(15, o))
                    else:
                        if o * 2 > at[k][3] and k + 1 < len(at): k += 1
                        out[k] = (97, 0, 0 if lv else 0x10, 0, 0)
                elif x[0] and x[3] != 3 and x[2] != 0xFF:                            # a note: exact, with a note delay
                    if k in out and out[k][0]: continue
                    out[k] = (x[0], x[1], 0x10 + v if x[0] != 97 or not lv else 0, 14 if o else 0, 0xD0 | min(15, o) if o else 0)
                else:                                               # volume and slides: on the nearest row
                    if o * 2 > at[k][3] and k + 1 < len(at): k += 1
                    q = out.get(k, (0, 0, 0, 0, 0)); e, a = (x[3], x[4]) if x[3] in (1, 2, 3, 33) or x[3] == 14 and not hold else (0, 0)
                    if not (q[0] and x[0]): out[k] = (q[0] or x[0], q[1], q[2] or 0x10 + v, q[3] or e, q[4] or a if q[3] else a)
                last = v
            for i, (_, p, ri, _) in enumerate(at): pats[p][ri].append(out.get(i))
            added += 1
    return added


def convert(s, title=None):
    od, cells = order(s); need = needs(s, od, cells)
    lo = [int(b / 32) for (u, b) in need] or [0]
    shift = 0
    while max(lo) + shift > 95: shift -= 12
    while min(lo) + shift < 0 and max(lo) + shift + 12 <= 95: shift += 12
    I = Instruments(s, need, shift); level = {}; nch = s['nch']; pats = [[[None] * nch for _ in rows] for rows in od]
    for ch in range(nch):
        base = target = 0; vol = 255; xv = 64.0; on = None; err = 0.0; cut = True; sv = 255.0
        fixed = True; off = aim = False
        for p, rows in enumerate(od):
            tr = s['chans'][ch][p]['tr']
            for ri, (r, sp) in enumerate(rows):
                c = cells[ch][p].get(r); n = i = v = e = a = 0; jump = again = False
                if c:
                    _, note, u, ef, pa = c; delay = ef == 14 and pa >> 4 == 13 and note is not None
                    if note == 1:
                        off = True; env = s['inst'][on]['env'] if on in s['inst'] else None
                        if on is not None and not cut:
                            if not env or env['sus'] == 255: n, v, cut = 97, 0x10, True
                            elif len(env['pts']) > 1: n = 97
                    elif note is not None and not u:                 # no instrument: the note goes on, only its pitch jumps
                        if note:
                            base = target = (note + tr) * 32
                            if not cut and not fixed:
                                err = 0.0; n = max(1, min(96, note + tr + shift + 1)); jump = True
                    elif note is not None and ef == 3 and on is not None and note and not off:
                        aim = False; target = (note + tr) * 32; n = max(1, min(96, note + tr + shift + 1)) if not fixed else 0
                    elif note is not None:
                        again = ef == 3 and on is not None and note  # after a note-off: a new note that starts at the old pitch
                        if note: target = (note + tr) * 32; base = base if again else target
                        aim = again; off = False
                        vol = 255; err = 2.0 * (base - 32 * round(base / 32)); g = I.get(u, base) if u in s['inst'] else None; on = u if u in s['inst'] else None
                        if g: i, n, fixed, sv = g; cut = False; xv = min(64, round(64 * sv / 255))
                        else: fixed = True; n, v, cut = (97, 0x10, True) if not cut else (0, 0, True)
                    if delay: e, a = 14, 0xD0 | min(15, pa & 15)
                    if ef in (1, 2, 3) and on is not None:
                        b0 = base
                        if ef == 1: base += pa * sp
                        elif ef == 2: base -= pa * sp
                        else: base = min(target, base + pa * sp) if base < target else max(target, base - pa * sp)
                        if not cut and not fixed:
                            if ef == 3 and not again:
                                if aim and b0 != target: n = max(1, min(96, target // 32 + shift + 1)); aim = False
                                if b0 != target or n: e, a = 3, max(1, min(255, round(sp * pa / 2 / max(1, sp - 1)))) if pa else 0
                            else:
                                want = 2 * (base - b0) + err; mag = abs(want); up = want > 0; f = 4 * max(1, sp - 1)   # 1/64 semitones
                                y = min(255, int(round(mag / f)))
                                if sp > 1 and y and (abs(y * f - mag) <= 4 or mag > 60): e, a = (1 if up else 2), y; got = y * f
                                elif mag <= 15.5: got = int(round(mag)); e, a = (33, (0x10 if up else 0x20) | got) if got else (0, 0)
                                elif mag <= 62: y = int(round(mag / 4)); got = 4 * min(15, y); e, a = 14, (0x10 if up else 0x20) | min(15, y)
                                elif sp > 1: y = max(1, y); e, a = (1 if up else 2), y; got = y * f
                                else: e, a, got = 0, 0, 0
                                err = want - (got if up else -got)
                    if ef == 12: vol = pa
                    if ef in (10, 11):
                        step = pa if ef == 10 else -pa; v0 = max(0, min(255, vol + step)); v1 = max(0, min(255, vol + step * sp))
                        if not cut and sp > 1:
                            w0, w1 = 64 * sv * v0 / 65025, 64 * sv * v1 / 65025; y = min(15, int(round(abs(w1 - w0) / (sp - 1))))
                            if round(w0) != xv: xv = round(w0); v = 0x10 + int(xv)
                            if y: e, a = 10, (y << 4 if step > 0 else y); xv = max(0, min(64, xv + (y if step > 0 else -y) * (sp - 1)))
                            vol = v1
                            if jump: e, a, v = (e, a, 0xFF) if e and not v else (3, 255, v)
                            pats[p][ri][ch] = (n, i, v, e, a); level[ch, p, ri] = xv; continue
                        vol = v1
                if not cut:
                    w = min(64, round(64 * sv * vol / 65025))
                    if w == 0 and vol and sv: w = 1
                    if w != xv: xv = w; v = 0x10 + int(w)
                if jump: e, a, v = (e, a, 0xFF) if e and not v else (3, 255, v)      # as fast a tone portamento as there is
                level[ch, p, ri] = 0 if cut else xv
                if n or i or v or e or a: pats[p][ri][ch] = (n, i, v, e, a)
    if s['echo']: nch += echo(s, od, pats, level)
    used = [c for c in range(nch) if any(row[c] for rows in pats for row in rows)] or [0]
    pats = [[[row[c] for c in used] for row in rows] for rows in pats]; nch = len(used)          # channels without a note go
    # speed changes: into free effect columns, and into a channel of their own only where a row has none
    cur = s0 = min(31, od[0][0][1]); spare = []
    for p, rows in enumerate(od):
        for ri, (r, sp) in enumerate(rows):
            f = sp; d = 0; want = []
            if sp > 31: f, d = min(((f, d) for d in range(1, 16) for f in range(1, 32)), key=lambda z: (abs(z[0] * (z[1] + 1) - sp), z[1]))
            if f != cur or (ri == 0 and p == s['loop']): want.append((15, f)); cur = f
            if d: want.append((14, 0xE0 | d))
            row = pats[p][ri]
            for c in sorted(range(nch), key=lambda c: row[c] is not None):
                if want and not (row[c] and (row[c][3] or row[c][4])): row[c] = (row[c] or (0, 0, 0))[:3] + want.pop(0)
            if want: spare.append((p, ri, want))
    extra = max([len(w) for *_, w in spare] + [0]); extra += (nch + extra) % 2                    # FastTracker wants an even number
    for rows in pats:
        for row in rows: row += [None] * extra
    for p, ri, w in spare:
        for k, x in enumerate(w): pats[p][ri][nch + k] = (0, 0, 0) + x
    I.nch = nch + extra; I.empty = extra - (extra > 0 and max([len(w) for *_, w in spare] + [0]))
    return write(title or s['name'] or 'GAX song', pats, min(s['loop'], s['npat'] - 1), s0, I, nch + extra), I


def write(title, pats, restart, speed, I, nch):
    uniq = {}; seq = []; body = []
    for rows in pats:
        b = bytearray()
        for row in rows:
            for c in row:
                if not c: b.append(0x80); continue
                n, i, v, e, a = c; m = 0x80 | (n > 0) | (i > 0) << 1 | (v > 0) << 2 | (e > 0) << 3 | (a > 0) << 4
                b.append(m); b += bytes(z for z in (n, i, v, e, a) if z)
        k = (len(rows), bytes(b))
        if k not in uniq:
            uniq[k] = len(uniq); body.append(struct.pack('<IBHH', 9, 0, len(rows), len(b) if any(any(r) for r in rows) else 0) + (bytes(b) if any(any(r) for r in rows) else b''))
        seq.append(uniq[k])
    t = title.encode('latin1', 'replace')[:20].ljust(20, b' ')
    o = [b'Extended Module: ' + t + b'\x1a' + b'gax2xm'.ljust(20) + struct.pack('<HI8H', 0x104, 276, len(seq), restart, nch, len(uniq), len(I.xi), 1, speed, BPM)
         + bytes(seq).ljust(256, b'\0')] + body
    for x in I.xi:
        env = x['env'] or [(0, 64)]; keys = bytearray(96)
        if x['keys']:                                                # notes in between use the nearest baked one
            ks = sorted(x['keys'])
            for n in range(96): keys[n] = x['keys'][min(ks, key=lambda z: abs(z - n))]
        fl = (1 if x['env'] else 0) | (2 if x['env'] and x['sus'] is not None else 0) | (4 if x['env'] and x['loop'] else 0)
        dly, dep, spd = x['vib']
        pe = b''.join(struct.pack('<HH', *p) for p in env).ljust(48, b'\0')
        h = struct.pack('<I22sBH', 263, x['name'].encode()[:22], 0, len(x['samples'])) + struct.pack('<I', 40) + bytes(keys) + pe + bytes(48)
        h += struct.pack('<BB3B3BBBBBBBH', len(env) if x['env'] else 0, 0, x['sus'] or 0, *(x['loop'] or (0, 0)), 0, 0, 0, fl, 0,
                         0, min(255, 2 * dly) if dep else 0, min(255, dep), min(255, 4 * spd) if dep else 0, 0) + bytes(22)
        assert len(h) == 263, len(h)
        o.append(h); hd = []; da = []
        for q in x['samples']:
            d = q['data']; w = d.dtype == np.int16; z = 2 if w else 1; ls, ll, ty = q['loop'] or (0, 0, 0)
            hd.append(struct.pack('<IIIBbBBbB22s', len(d) * z, ls * z, ll * z, int(max(1, min(64, round(64 * q['vol'] * x['peak'] / 65025)))), max(-128, min(127, q['ft'])),
                                  ty | (16 if w else 0), 128, max(-96, min(95, q['rel'])), 0, q['name'].encode()[:22]))
            da.append(np.diff(d.astype(np.int32), prepend=0).astype(np.int16 if w else np.int8).tobytes())
        o += hd + da
    return b''.join(o)


def clean(x): return re.sub(r'\s+', ' ', re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', x)).strip(' .') or 'untitled'


def main():
    """gax2xm.py <GSF set folder> <out folder> [--donors <GSF set folder>...]"""
    a = sys.argv[1:]; pool = None
    if '--donors' in a: k = a.index('--donors'); import gaxmend; pool = gaxmend.collect(a[k + 1:]); a = a[:k]
    r = G.load_set(a[0], pool=pool); os.makedirs(a[1], exist_ok=True)
    for k, s in enumerate(r['songs']):
        if s.get('dup'): continue
        nm = clean(os.path.splitext(os.path.basename(s['file']))[0]) if s.get('file') else clean('%02d %s' % (k + 1, s['name']))
        data, I = convert(s); open(os.path.join(a[1], nm + '.xm'), 'wb').write(data)
        print('%-50s %2d channels %3d patterns %3d instruments %6d KB' % (nm[:50], I.nch, s['npat'], len(I.xi), len(data) // 1024))


if __name__ == '__main__': main()

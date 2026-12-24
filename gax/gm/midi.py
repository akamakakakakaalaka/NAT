"""GAX songs as Standard MIDI files that play on their game's own GM soundfont.

One track per part. A part is one preset on one MIDI channel; notes that bend or fade while others of the same preset hold
get a channel of their own, and channels are shared out over time when a song uses more than fifteen."""
import os, sys, math, struct, collections
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
FPS = 59.7275
PPQ = 480


# ---------------------------------------------------------------- time
class Clock:
    """engine ticks <-> MIDI ticks. Rows are even in MIDI time; alternating speeds (7xy) stay as swing inside a steady tempo."""
    def __init__(c, rows, per_beat=None):
        d = [r[3] for r in rows]; n = len(d); seg = []; i = 0
        while i < n:                                                            # longest run of an a,b,a,b... pattern
            j = i + 1
            while j + 1 < n and d[j + 1] == d[j - 1]: j += 1
            if j < n and j == i + 1 and d[j] != d[i] and j + 1 < n and d[j + 1] == d[j]: seg.append((i, i + 1)); i += 1; continue      # a lone row before a steady run
            e = min(n, j + 1)
            if e - i > 1 and (e - i) % 2 and d[i] != d[i + 1]: e -= 1
            seg.append((i, e)); i = e
        out = []                                                                # join neighbours of the same mean speed
        for a, b in seg:
            v = sum(d[a:b]) / (b - a)
            if out and abs(out[-1][2] - v) < 1e-9: out[-1] = (out[-1][0], b, v)
            else: out.append((a, b, v))
        w = collections.Counter()
        for a, b, v in out: w[round(v, 4)] += (b - a) * v
        main = w.most_common(1)[0][0] if w else 6; c.per = per_beat or beat(main, rows); c.rt = PPQ // c.per; c.seg = []
        for a, b, v in out: c.seg.append((rows[a][2], a * c.rt, c.rt / v, v))                      # first tick, first MIDI tick, MIDI ticks per engine tick, ticks per row
        c.end = n * c.rt; c.last = rows[-1][2] + rows[-1][3] if rows else 0; c.k = 0

    def __call__(c, t):
        lo, hi = 0, len(c.seg) - 1
        while lo < hi:
            m = (lo + hi + 1) // 2
            if c.seg[m][0] <= t: lo = m
            else: hi = m - 1
        a, b, k, _ = c.seg[lo]; return int(round(b + (t - a) * k))

    def tempi(c): return [(b, int(round(1e6 * c.per * v / FPS))) for a, b, k, v in c.seg]          # MIDI tick, microseconds per beat


def beat(speed, rows):
    """rows per beat: 4 when that gives a tempo between 70 and 180, else 8, 2, ... ; 3, 6 or 12 for patterns that only divide by three"""
    pat = collections.Counter(); 
    for r in rows: pat[r[0]] += 1
    L = pat.most_common(1)[0][1] if pat else 64; full = [x for x in pat.values()]; L = max(collections.Counter(full).items(), key=lambda x: x[1])[0] if full else 64
    cand = (3, 6, 12) if L % 3 == 0 and L % 8 else (4, 8, 2, 16)
    bpm = {k: 60 * FPS / (speed * k) for k in cand}; ok = [k for k in cand if 68 <= bpm[k] <= 182]
    return ok[0] if ok else min(cand, key=lambda k: abs(math.log(bpm[k] / 120)))


# ---------------------------------------------------------------- notes
def notes_of(v, route, legato):
    """one voice -> [(t0, t1, key, vol curve [(t, amp)], bend curve [(t, semitones)])]. route: shift, legato: split jumps into notes of their own"""
    b = [(v['t0'], v['note'])] + list(v['bend']); w = [(v['t0'], v['vol'] / 255)] + [(t, x / 255) for t, x in v['vols']]; stop = v['off'] if v['off'] is not None else v['end']; stop = max(v['t0'] + 1, min(stop, max(v['aud'], v['t0'] + 1)))
    b = [x for x in b if x[0] < stop]; parts = [[b[0]]]
    for i in range(1, len(b)):
        j = b[i][1] - b[i - 1][1]; alone = (i + 1 == len(b) or b[i + 1][0] > b[i][0] + 2) and (b[i][0] > b[i - 1][0] + 2 or len(parts[-1]) == 1)
        if legato and abs(j) >= .99 and alone: parts.append([b[i]])
        else: parts[-1].append(b[i])
    out = []
    for i, p in enumerate(parts):
        a = p[0][0]; z = parts[i + 1][0][0] if i + 1 < len(parts) else stop; dur = collections.Counter()
        for j, (t, n) in enumerate(p): dur[round(n)] += (p[j + 1][0] if j + 1 < len(p) else z) - t
        key = dur.most_common(1)[0][0]; bend = [(t, n - key) for t, n in p]
        lv = [x for x in w if x[0] < z]; k = max(j for j, x in enumerate(lv) if x[0] <= a) if lv[0][0] <= a else 0; lv = [(a, lv[k][1])] + lv[k + 1:]
        out.append((a, z, key, lv, bend if len(bend) > 1 or abs(bend[0][1]) > 1e-6 else [(a, 0.0)]))
    return out


class Lane:
    """notes of one preset that can share a MIDI channel"""
    def __init__(l, prog): l.prog = prog; l.notes = []; l.live = []

    def fits(l, n):
        a, z, key, vc, bc = n
        for m in reversed(l.live):
            if m[1] <= a: continue
            if m[2] == key: return False                                        # the same key twice at once
            if not same(m[3], vc, a, min(z, m[1])) or not same(m[4], bc, a, min(z, m[1]), .02): return False
        return True

    def add(l, n): l.live = [m for m in l.live if m[1] > n[0]] + [n]; l.notes.append(n)


def same(p, q, a, b, tol=None):
    """do two curves run alike between a and b? volume curves are compared by their course after the note's own peak level"""
    def rel(c):
        if tol is not None: return c
        m = max(x for _, x in c) or 1; return [(t, x / m) for t, x in c]
    p, q = rel(p), rel(q); e = tol or .04
    def at(c, t):
        v = c[0][1]
        for s, x in c:
            if s > t: break
            v = x
        return v
    ts = {a} | {t for t, _ in p if a <= t < b} | {t for t, _ in q if a <= t < b}; return all(abs(at(p, t) - at(q, t)) <= e for t in ts)


def lanes(N):
    """N: [(prog, note tuple)] in time order -> lanes"""
    by = collections.defaultdict(list)
    for prog, n in sorted(N, key=lambda x: (x[1][0], -x[1][2])):
        for l in by[prog]:
            if l.fits(n): l.add(n); break
        else: l = Lane(prog); l.add(n); by[prog].append(l)
    return [l for L in by.values() for l in L]


def channels(L, gap=60, most=15):
    """MIDI channels for the lanes: own channel each while they last, else shared over time. -> [(lane, notes, channel)], lanes that found no room"""
    if len(L) <= most: return [(l, l.notes, i) for i, l in enumerate(L)], []
    P = []
    for l in L:                                                                 # cut the lanes at rests
        run = [l.notes[0]]; z = l.notes[0][1]
        for n in l.notes[1:]:
            if n[0] - z > gap: P.append((l, run)); run = []
            run.append(n); z = max(z, n[1])
        P.append((l, run))
    P.sort(key=lambda p: p[1][0][0]); free = [0] * most; last = {}; out = []; lost = []; use = [None] * most
    for l, run in P:
        a = run[0][0]; z = max(n[1] for n in run) + 12; c = last.get(id(l))
        if c is None or free[c] > a or use[c] is not l:
            same_p = [i for i in range(most) if free[i] <= a and use[i] is not None and use[i].prog == l.prog]; idle = [i for i in range(most) if free[i] <= a]
            if not idle: lost.append((l, run)); continue
            c = same_p[0] if same_p else min(idle, key=lambda i: (use[i] is not None, free[i]))
        free[c] = z; use[c] = l; last[id(l)] = c; out.append((l, run, c))
    return out, lost


# ---------------------------------------------------------------- bytes
def vlq(n):
    b = [n & 127]; n >>= 7
    while n: b.append(n & 127 | 128); n >>= 7
    return bytes(b[::-1])


def track(ev):
    """ev: [(tick, order, bytes)]"""
    out = bytearray(); now = 0
    for t, _, b in sorted(ev, key=lambda e: (e[0], e[1])): out += vlq(max(0, t - now)) + b; now = max(now, t)
    out += vlq(0) + b'\xff\x2f\x00'; return b'MTrk' + struct.pack('>I', len(out)) + bytes(out)


def meta(k, b): return bytes([255, k]) + vlq(len(b)) + b
def cc(c, k, v): return bytes([0xB0 | c, k, max(0, min(127, int(v)))])


def write(path, song, title, routes, drums, clock, end, loop=None, rev=0, floor=.0):
    """song: [(prog=(bank, program), note tuple with amplitudes relative to the preset at full level)]; drums: [(t, key, amp)] with kit number in routes['kit'];
    routes: name(prog) -> track name. Returns statistics."""
    Lv = lambda a: 127 * math.sqrt(max(a, 0)); st = collections.Counter(); T = []; head = [(0, 0, meta(3, title.encode('utf-8', 'replace')[:120]))]
    num, den = 4, 2
    if clock.per in (3, 6, 12): num = 4
    head += [(0, 1, meta(0x58, bytes([num, den, 24, 8])))] + [(b, 2, meta(0x51, struct.pack('>I', u)[1:])) for b, u in clock.tempi()]
    if loop is not None: head += [(clock(loop), 3, meta(6, b'loopStart')), (clock.end, 3, meta(6, b'loopEnd'))]
    L = lanes(song); A, lost = channels(L); st['lanes'] = len(L); st['lost'] = sum(len(r) for _, r in lost); C = [c if c < 9 else c + 1 for c in range(15)]
    ev = collections.defaultdict(list); names = {}; state = {}
    for l, run, c0 in sorted(A, key=lambda x: x[1][0][0]):
        c = C[c0]; e = ev[id(l)]; names[id(l)] = l; peak = [max(x for _, x in n[3]) for n in run]; allp = sorted(max(x for _, x in n[3]) for n in l.notes); ref = allp[int(len(allp) * .85)] if allp else 1
        vol = max(1, min(127, round(Lv(ref / (104 / 127) ** 2)))); lead = min(clock(run[0][0]), 2 + int(PPQ / 32)); t = clock(run[0][0]) - lead; span = max([abs(x) for n in run for _, x in n[4]] + [0]); s = state.get(c)
        rng = 2 if span <= 2 else 12 if span <= 12 else 24 if span <= 24 else 48
        if s is None or s['prog'] != l.prog: e += [(t, 10, cc(c, 0, l.prog[0])), (t, 11, cc(c, 32, 0)), (t, 12, bytes([0xC0 | c, l.prog[1]]))]
        if s is None: e += [(t, 13, cc(c, 10, 64)), (t, 13, cc(c, 91, rev)), (t, 13, cc(c, 93, 0)), (t, 13, cc(c, 1, 0))]; s = dict(prog=None, vol=None, exp=None, bend=0, rng=2)
        if s['vol'] != vol: e.append((t, 14, cc(c, 7, vol)))
        fine = l.prog[2] if len(l.prog) > 2 else 0
        if s.get('fine', 0) != fine: w = max(0, min(16383, 8192 + int(round(fine * 81.92)))); e += [(t, 15, cc(c, 101, 0)), (t, 15.1, cc(c, 100, 1)), (t, 15.2, cc(c, 6, w >> 7)), (t, 15.3, cc(c, 38, w & 127)), (t, 15.4, cc(c, 101, 127)), (t, 15.5, cc(c, 100, 127))]
        s['fine'] = fine
        if s['rng'] != rng: e += [(t, 15, cc(c, 101, 0)), (t, 16, cc(c, 100, 0)), (t, 17, cc(c, 6, rng)), (t, 18, cc(c, 38, 0)), (t, 19, cc(c, 101, 127)), (t, 19, cc(c, 100, 127))]
        s.update(prog=l.prog, vol=vol, rng=rng); g = (vol / 127) ** 2
        for i, (a, z, key, vc, bc) in enumerate(run):
            pk = max(x for _, x in vc)
            if pk <= floor: st['silent'] += 1; continue
            v = max(1, min(127, round(Lv(pk / g)))); st['loud'] += Lv(pk / g) > 128; x0, x1 = clock(a), max(clock(a) + 1, clock(z)); k = int(round(key))
            if not 0 <= k <= 127: st['range'] += 1; k = min(127, max(0, k % 12 + (108 if k > 127 else 12)))
            for tt, w in vc:
                q = max(0, min(127, round(127 * math.sqrt(w / pk))))
                if q != s['exp']: e.append((clock(tt), 30, cc(c, 11, q))); s['exp'] = q; st['cc11'] += 1
            for tt, w in bc:
                q = max(0, min(16383, 8192 + int(round(w / rng * 8191.5))))
                if q != s['bend'] + 8192: e.append((clock(tt), 31, bytes([0xE0 | c, q & 127, q >> 7]))); s['bend'] = q - 8192; st['bends'] += 1
            e.append((x0, 40, bytes([0x90 | c, k, v]))); e.append((x1, 5, bytes([0x80 | c, k, 0]))); st['notes'] += 1
        state[c] = s
    for i, e in ev.items(): e.append((0, 0, meta(3, routes['name'](names[i].prog).encode('latin-1', 'replace')))); T.append((min(x[0] for x in e if x[1] == 40) if any(x[1] == 40 for x in e) else 0, e))
    if drums:                                                                     # the same drum twice at one moment is one louder hit
        both = collections.defaultdict(float); first = {}
        for t, key, a in drums: both[(clock(t), key)] += a; first.setdefault((clock(t), key), t)
        drums = [(first[k], k[1], a) for k, a in both.items()]
        c = 9; pk = sorted(a for _, _, a in drums); ref = pk[int(len(pk) * .9)]; vol = max(1, min(127, round(Lv(ref / (112 / 127) ** 2)))); g = (vol / 127) ** 2; e = [(0, 0, meta(3, routes['kitname'].encode('latin-1', 'replace'))), (0, 10, cc(c, 0, routes.get('kitbank', 0))), (0, 11, cc(c, 32, 0)), (0, 12, bytes([0xC9, routes['kit']])), (0, 13, cc(c, 7, vol)), (0, 13, cc(c, 10, 64)), (0, 13, cc(c, 91, rev)), (0, 13, cc(c, 93, 0)), (0, 14, cc(c, 11, 127))]
        on = {}
        for t, key, a in sorted(drums):
            x = clock(t); v = max(1, min(127, round(Lv(a / g)))); st['loud'] += Lv(a / g) > 128
            if key in on and on[key] > x: e = [y for y in e if not (y[0] == on[key] and y[1] == 5 and y[2][1] == key)]; e.append((x, 5, bytes([0x89, key, 0])))
            e.append((x, 40, bytes([0x99, key, v]))); on[key] = x + max(1, clock.rt - 2); e.append((on[key], 5, bytes([0x89, key, 0]))); st['drums'] += 1
        T.append((-1, e))
    if loop is not None and T: T[0][1].append((clock(loop), 6, bytes([0xB0 | (9 if T[0][0] == -1 and drums else 0), 111, 0])))
    T.sort(key=lambda x: x[0]); head.append((clock.end, 99, meta(1, b'end'))); tr = [track(head)] + [track(e) for _, e in T]
    open(path, 'wb').write(b'MThd' + struct.pack('>IHHH', 6, 1, len(tr), PPQ) + b''.join(tr)); return dict(st)

#!/usr/bin/env python3
"""Arranging tools: a source song's parts + a bar form + patterns -> notes for the six Natsume slots.

Time is counted in source rows; a pattern string of any length is spread evenly over one bar, one character per step.
Pattern characters:
  bass   r root, R root + octave, 5/3/6/7/2/4 chord degree above the root, f fifth below, a half step below the next
         root, A half step above it, - hold, . rest
  arp    0-9 a-f index into the chord's tones counted up from `lo`, - hold, . rest
  stab   x short, X long (to the next step sign), - hold, . rest
  drums  letters looked up in the kit map
Slots: 0 square 1, 1 square 2, 2 wave, 3 noise, 8 melodic PCM, 9 drum kit.
"""
import bisect, re

PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
QUAL = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'M7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), 'mM7': (0, 3, 7, 11), '6': (0, 4, 7, 9),
        'm6': (0, 3, 7, 9), 'dim': (0, 3, 6), 'dim7': (0, 3, 6, 9), 'm7b5': (0, 3, 6, 10), '+': (0, 4, 8), '7+': (0, 4, 8, 10), '9': (0, 4, 7, 10, 14),
        'sus4': (0, 5, 7), '7sus4': (0, 5, 7, 10), '7b9': (0, 4, 7, 10, 13), '5': (0, 7), 'm9': (0, 3, 7, 10, 14), 'M9': (0, 4, 7, 11, 14), 'sus2': (0, 2, 7)}


class Chord:
    def __init__(self, t):
        m = re.match(r'([A-G][#b]?)([^/]*)(?:/([A-G][#b]?))?$', t); assert m, t
        pc = lambda n: (PC[n[0]] + (n[1:] == '#') - (n[1:] == 'b')) % 12
        self.t, self.root, self.iv = t, pc(m[1]), QUAL[m[2]]; self.bass = pc(m[3]) if m[3] else self.root
        self.pcs = [(self.root + i) % 12 for i in self.iv]; self.minor = 3 in self.iv
    def deg(self, d):
        """semitones above the root for a scale degree, as this chord has it"""
        c = [i % 12 for i in self.iv]; pick = lambda opts, dflt: next((i for i in opts if i in c), dflt)
        return {'3': pick((3, 4, 5, 2), 4), '5': pick((7, 6, 8), 7), '7': pick((10, 11, 9), 10), '6': 9, '2': 2, '4': 5}[d]
    def guide(self):
        """the two tones two voices should have: third and seventh, or third and fifth"""
        c = [i % 12 for i in self.iv]; th = next((i for i in (3, 4, 5, 2) if i in c), 7); se = next((i for i in (10, 11, 9) if i in c), next((i for i in (6, 7, 8) if i in c), 0))
        return [(self.root + th) % 12, (self.root + se) % 12]


class N(list):
    """[start row, end row, pitch, level offset, grace pitch]"""
    r0 = property(lambda s: s[0]); r1 = property(lambda s: s[1]); p = property(lambda s: s[2])


def n(r0, r1, p, lv=0, g=None): return N([r0, r1, p, lv, g])


# ---------------------------------------------------------------- note list transforms
def tr(ns, k): return [n(a, b, p + k, l, g if g is None else g + k) for a, b, p, l, g in ns]
def lev(ns, d): return [n(a, b, p, l + d, g) for a, b, p, l, g in ns]
def mono(ns, top=True):
    """one voice: the highest (or lowest) of notes that start together, each cut at the next start"""
    d = {}
    for x in ns:
        k = round(x[0], 3)
        if k not in d or (x[2] > d[k][2]) == top: d[k] = n(*x)
    o = [d[k] for k in sorted(d)]
    for a, b in zip(o, o[1:]): a[1] = min(a[1], b[0])
    return o
def leg(ns, mx=99, end=None):
    """hold each note until the next one (at most mx rows longer)"""
    o = [n(*x) for x in ns]
    for a, b in zip(o, o[1:] + ([n(end, end, 0)] if end is not None else [])): a[1] = min(max(a[1], a[1] + mx), b[0]) if b[0] > a[1] else a[1]
    return o
def gate(ns, k): return [n(a, a + (b - a) * k, p, l, g) for a, b, p, l, g in ns]
def cap(ns, mx): return [n(a, min(b, a + mx), p, l, g) for a, b, p, l, g in ns]
def delay(ns, rows, d=0): return [n(a + rows, b + rows, p, l + d, g) for a, b, p, l, g in ns]
def fit(ns, lo, hi):
    """move the whole line by octaves so its middle lies in [lo, hi]"""
    if not ns: return ns
    s = sorted(x[2] for x in ns); m = s[len(s) // 2]; k = 0
    while m + k < lo: k += 12
    while m + k > hi: k -= 12
    return tr(ns, k)
def fold(ns, lo, hi):
    o = []
    for a, b, p, l, g in ns:
        k = 0
        while p + k < lo: k += 12
        while p + k > hi: k -= 12
        o.append(n(a, b, p + k, l, g if g is None else g + k))
    return o
def grace(ns, iv=-1, every=None, minlen=2):
    """a 2-frame grace note in front, like the steel drum and shamisen parts of the real games"""
    return [n(a, b, p, l, p + iv if b - a >= minlen and (every is None or i % every == 0) else g) for i, (a, b, p, l, g) in enumerate(ns)]
def strum(ns, at, lv=-8, minlen=4):
    """strike a held note again `at` rows after its start, softer (the driver has only two PCM volumes: level < 8 is half)"""
    o = []
    for a, b, p, l, g in ns:
        cuts = [0] + [c for c in (at if isinstance(at, (list, tuple)) else [at]) if c < b - a - .01] if b - a >= minlen else [0]
        for i, c in enumerate(cuts): o.append(n(a + c, a + cuts[i + 1] if i + 1 < len(cuts) else b, p, l + (lv if i else 0), g if i == 0 else None))
    return o
def rng(ns, a, b, q):
    """notes that start in bars a..b (1-based) of q rows"""
    return [x for x in ns if (a - 1) * q <= x[0] < b * q]
def roll(ns, iv, step=.5, minlen=4, after=0):
    """tremolo between the note and note + iv on long notes"""
    o = []
    for a, b, p, l, g in ns:
        if b - a < minlen: o.append(n(a, b, p, l, g)); continue
        if after: o.append(n(a, a + after, p, l, g))
        t, k = a + after, 0
        while t < b - 1e-6: o.append(n(t, min(b, t + step), p + (iv if k % 2 else 0), l)); t += step; k += 1
    return o


class Song:
    def __init__(self, src, rpb, chords=None, form=None, loop=0, scale=None):
        """src: dict(rows=[(pattern, row, tick, length)], ch=[[dict(t, e, p, ins, vol)]], end); form: source bar per output bar"""
        self.src, self.rpb = src, rpb
        self.T = [r[2] for r in src['rows']] + [src['end']]
        self.nsb = (len(self.T) - 1) // rpb
        self.form = list(form) if form is not None else list(range(self.nsb))
        self.loop = loop; self.scale = scale
        self.B = [0]
        for b in self.form: self.B.append(self.B[-1] + self.T[(b + 1) * rpb] - self.T[b * rpb])
        self.nb = len(self.form); self.tr = {}; self.kit = {}; self.log = []
        row = {t: i for i, t in enumerate(self.T)}
        def R(t):
            if t in row: return row[t]
            i = min(len(self.T) - 2, bisect.bisect_right(self.T, t) - 1); return i + (t - self.T[i]) / (self.T[i + 1] - self.T[i])
        self.sn = []
        for c, ch in enumerate(src['ch']):
            for x in ch: self.sn.append((R(x['t']), R(min(x['e'], x['aud'])), x['p'], x['ins'], c, x['vol']))
        self.cs = self.parse(chords) if chords else None

    # ---- time
    def F(self, r):
        r = max(0, r); b = min(self.nb - 1, int(r // self.rpb + 1e-9)); q = r - b * self.rpb; s = self.form[b] * self.rpb; q = min(q, self.rpb)
        i = int(q); f = q - i; T = self.T; t = T[s + i] + (f * (T[s + i + 1] - T[s + i]) if f > 1e-9 else 0)
        return self.B[b] + t - T[s]

    # ---- chords: 'Am | D7 G7 | C . . G' one cell per source bar; words split the bar evenly, '.' repeats; '%' = the bar before
    def parse(self, s):
        out = []; last = None
        for c in s.split('|'):
            w = c.split()
            if w == ['%']: out.append(out[-1]); continue
            if len(w) == 2 and w[0] == '%': out.append(out[int(w[1]) - 1]); continue
            cell = []
            for i, x in enumerate(w):
                if x != '.': last = Chord(x)
                cell.append((i * self.rpb / len(w), last))
            out.append(cell)
        assert len(out) == self.nsb, 'chord bars %d, source bars %d' % (len(out), self.nsb)
        return out
    def chord(self, r):
        b = min(self.nb - 1, int(r // self.rpb + 1e-9)); q = r - b * self.rpb; c = self.cs[self.form[b]]
        return [x for x in c if x[0] <= q + 1e-6][-1][1]
    def next_root(self, r):
        """first chord after row r whose bass differs from the one sounding"""
        c0 = self.chord(r)
        for k in range(1, 2 * self.rpb):
            q = r + k
            if q >= self.nb * self.rpb:
                if self.loop is None: break
                q = self.loop * self.rpb + q - self.nb * self.rpb
            c = self.chord(q)
            if c.bass != c0.bass: return c
        return c0

    # ---- source parts
    def part(self, ins, b0, b1, ch=None, k=None, top=True, bars=None):
        """the notes of some source instruments under output bars b0..b1 (1-based, b1 included); k = k-th voice from the top.
        bars: read these source bars (1-based) instead of the form's"""
        ins = (ins,) if isinstance(ins, int) else tuple(ins); o = []
        for i, b in enumerate(range(b0 - 1, b1)):
            s = (self.form[b] if bars is None else bars[i % len(bars)] - 1) * self.rpb; d = b * self.rpb - s
            q = [x for x in self.sn if s - 1e-6 <= x[0] < s + self.rpb - 1e-6 and x[3] in ins and (ch is None or x[4] in (ch if isinstance(ch, (tuple, list)) else (ch,))) and x[2] is not None]
            if k is None: o += [n(x[0] + d, x[1] + d, x[2]) for x in q]
            else:
                on = {}
                for x in q: on.setdefault(round(x[0], 3), []).append(x)
                for v in on.values():
                    v.sort(key=lambda x: -x[2])
                    if len(v) > k: o.append(n(v[k][0] + d, v[k][1] + d, v[k][2]))
        return mono(o, top) if k is not None or ch is None or isinstance(ch, int) or True else o

    # ---- patterns
    def _steps(self, b, pat):
        """(row, char, length in rows) for one bar"""
        L = len(pat); w = self.rpb / L; i = 0
        while i < L:
            j = i + 1
            while j < L and pat[j] == '-': j += 1
            yield (b * self.rpb + i * w, pat[i], (j - i) * w, w); i = j
    def _pats(self, pats, i): return pats[i % len(pats)] if isinstance(pats, (list, tuple)) else pats

    def bass(self, b0, b1, pats, lo=36):
        o = []
        for i, b in enumerate(range(b0 - 1, b1)):
            for r, c, l, w in self._steps(b, self._pats(pats, i).replace(' ', '')):
                if c in '.-':
                    if c == '-' and o: o[-1][1] = r + l
                    continue
                h = self.chord(r); q = lo + (h.bass - lo) % 12; off = 0
                if c in 'aA':
                    x = self.next_root(r); t = lo + (x.bass - lo) % 12; p = t + (-1 if c == 'a' else 1)
                    if p - q > 7: p -= 12
                    o.append(n(r, r + l, p)); continue
                if h.bass != h.root and c in '3567':       # chord over another bass: take the nearest chord tone above
                    want = h.root + h.deg(c); p = q + ((want - q) % 12 or 12); o.append(n(r, r + l, p)); continue
                p = q + {'r': 0, 'R': 12, 'f': h.deg('5') - 12}.get(c, 0) if c in 'rRf' else q + h.deg(c)
                o.append(n(r, r + l, p))
        return o

    def tones(self, r, lo, extra=()):
        h = self.chord(r); pcs = {*h.pcs, *((h.root + e) % 12 for e in extra)}; return [p for p in range(lo, 116) if p % 12 in pcs]
    def arp(self, b0, b1, pats, lo, extra=(), lv=0):
        o = []
        for i, b in enumerate(range(b0 - 1, b1)):
            for r, c, l, w in self._steps(b, self._pats(pats, i).replace(' ', '')):
                if c == '-' and o: o[-1][1] = r + l
                if c in '.-': continue
                o.append(n(r, r + l, self.tones(r, lo, extra)[int(c, 16)], lv))
        return o

    def stab(self, b0, b1, pats, center, voice=0, full=False, lv=0, walk=None):
        """chord hits, one voice of a close voicing round `center`, moving as little as it can; voice 0 top, 1 next, 2 ...
        walk: per bar, how many chord tones the voicing climbs, so that a vamp on one chord does not stand still"""
        o = []; prev = center; walk = walk or ((0,) if full else (0, 1, 0, 2))
        for i, b in enumerate(range(b0 - 1, b1)):
            for r, c, l, w in self._steps(b, self._pats(pats, i).replace(' ', '')):
                if c == '-' and o: o[-1][1] = r + l
                if c in '.-': continue
                h = self.chord(r); pcs = h.pcs if full else h.guide(); g = h.guide()
                top = min((p for p in range(center - 7, center + 8) if p % 12 in g), key=lambda p: (abs(p - prev) + .6 * abs(p - center)))
                prev = top
                for _ in range(walk[i % len(walk)]): top = next(p for p in range(top + 1, top + 13) if p % 12 in h.pcs)
                v = [top]
                while len(v) <= voice:
                    x = v[-1] - 3
                    pool = g if len(v) == 1 and not full else h.pcs
                    while x % 12 not in pool or x % 12 == v[-1] % 12: x -= 1
                    v.append(x)
                o.append(n(r, r + (l if c == 'X' else l), v[voice], lv + (2 if c == 'X' else 0)))
        return o

    def harm(self, ns, step=3, lo=None):
        """a second voice under a melody: the next chord tone at least `step` semitones below (scale tone for passing notes)"""
        o = []
        for a, b, p, l, g in ns:
            h = self.chord(a); pcs = h.pcs; x = p - step
            if p % 12 not in pcs and self.scale:
                sc = [q for q in range(p - 12, p) if q % 12 in self.scale]; x = sc[-2] if step < 5 else sc[-5]
                while (x % 12 not in self.scale): x -= 1
            else:
                while x % 12 not in pcs: x -= 1
            if lo is not None:
                while x < lo: x += 12
            o.append(n(a, b, x, l))
        return o

    def below(self, r, p, step=3):
        x = p - step; pcs = self.chord(r).pcs
        while x % 12 not in pcs: x -= 1
        return x
    def dyad(self, ns, every=None, minlen=2, step=3):
        """steel drum / shamisen double stops: the chord tone below as a 2-frame grace note"""
        return [n(a, b, p, l, self.below(a, p, step) if b - a >= minlen and (every is None or i % every == 0) else g) for i, (a, b, p, l, g) in enumerate(ns)]
    def trem(self, ns, minlen=6, after=3, step=1 / 3, below=3):
        """long notes of a sound that dies away: after `after` rows a fast roll with the chord tone below"""
        o = []
        for a, b, p, l, g in ns:
            if b - a < minlen: o.append(n(a, b, p, l, g)); continue
            q = roll([n(a, b, p, l, g)], self.below(a, p, below) - p, step, 0, after); o += q[:1] + lev(q[1:], -8)      # at half volume, so it reads as a tail
        return o

    def drums(self, b0, b1, pats, kit):
        o = []
        for i, b in enumerate(range(b0 - 1, b1)):
            for r, c, l, w in self._steps(b, self._pats(pats, i).replace(' ', '')):
                if c in '.-': continue
                k = kit[c]; o.append(n(r, r + l, k))
        return o

    # ---- writing a slot; later parts replace what they overlap
    def put(self, slot, ns, patch=None, lv=None):
        T = self.tr.setdefault(slot, []); q = []
        for a, b, p, l, g in ns:
            f0, f1 = int(round(self.F(a))), int(round(self.F(b)))
            if f1 - f0 < 1: continue
            q.append([f0, f1, int(p), patch, None if patch is None else max(1, min(15, (patch['level'] if lv is None else lv) + int(l))), g])
        q.sort(key=lambda x: x[0]); m = []
        for x in q:
            if m and x[0] < m[-1][1]:
                if x[0] == m[-1][0]: continue
                m[-1][1] = x[0]
            m.append(x)
        keep = []; starts = [x[0] for x in m]
        for y in T:
            i = bisect.bisect_right(starts, y[0]) - 1
            if i >= 0 and y[0] < m[i][1]: continue
            j = bisect.bisect_right(starts, y[0])
            if j < len(m) and m[j][0] < y[1]: y[1] = m[j][0]
            if y[1] > y[0]: keep.append(y)
        self.tr[slot] = sorted(keep + m, key=lambda x: x[0])

    def clear(self, slot, b0, b1, r0=0, r1=None):
        a, b = self.F((b0 - 1) * self.rpb + r0), self.F((b1 - 1) * self.rpb + (self.rpb if r1 is None else r1)); o = []
        for x in self.tr.get(slot, []):
            if a - .5 <= x[0] < b - .5: continue
            if x[0] < a < x[1]: x[1] = int(round(a))
            o.append(x)
        self.tr[slot] = o

    def row(self, f):
        """frame -> row"""
        b = min(self.nb - 1, bisect.bisect_right(self.B, f) - 1); s = self.form[b] * self.rpb; t = f - self.B[b] + self.T[s]
        i = max(s, bisect.bisect_right(self.T, t) - 1); i = min(i, s + self.rpb - 1); return b * self.rpb + i - s + (t - self.T[i]) / (self.T[i + 1] - self.T[i])

    def avoid(self, slots=(0, 2), other=(8, 1), mx=6):
        """move accompaniment notes that would rub a semitone against the tune, the bass or each other (for more than
        `mx` frames) to the nearest chord tone that doesn't; quiet delayed copies (patch 'copy') are left alone"""
        done = [x for s in other for x in self.tr.get(s, [])]
        def rub(f0, f1, p):
            w = 0
            for y in done:
                if y[0] < f1 and f0 < y[1] and (p - y[2]) % 12 in (1, 11): w += max(0, min(f1, y[1]) - max(f0, y[0]) - mx * .99)
            return w
        for s in slots:
            v = self.tr.get(s, []); near = []
            for x in v:
                if x[3].get('copy'): continue
                w = rub(x[0], x[1], x[2])
                if w > 0:
                    pcs = self.chord(self.row(x[0]) + 1e-3).pcs
                    c = sorted((rub(x[0], x[1], x[2] + d) * 3 + abs(d) + (d > 0) * .1, d) for d in range(-5, 6) if d == 0 or (x[2] + d) % 12 in pcs)
                    x[2] += c[0][1]; self.moved = getattr(self, 'moved', 0) + (c[0][1] != 0)
                near.append(x)
            done += near

    def tracks(self):
        """notes per slot; (tracks, loop frame, end frame)"""
        for s in (0, 1, 2):                                 # the driver's chip notes go no lower than C2
            for x in self.tr.get(s, []):
                while x[2] < 36: x[2] += 12
                while x[2] > 95: x[2] -= 12                 # ... and the driver's table ends at B6
                if x[5] is not None and x[5] < 36: x[5] += 12
        for s in (0, 1, 2):                                 # chip notes are at least 6 frames long when there is room
            v = self.tr.get(s, [])
            for i, x in enumerate(v):
                nx = v[i + 1][0] if i + 1 < len(v) else self.B[-1]
                if x[1] - x[0] < 6: x[1] = max(x[1], int(min(nx, x[0] + 6)))
        self.avoid(); end = int(self.B[-1]); lp = None if self.loop is None else int(self.B[self.loop]); o = {}
        for s, v in self.tr.items():
            q = []
            for x in v:
                f1 = min(x[1], end)
                if f1 > x[0]: q.append((x[0], f1, x[2], x[3], x[4], x[5]))
            if q: o[s] = q
        return o, lp, end

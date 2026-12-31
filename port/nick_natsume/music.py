#!/usr/bin/env python3
"""Bars, chords, keys and parts of a song given as notes. Time is counted in ticks, 48 to a quarter.

  bars_of(T, loop, end)      frames a bar, beats a bar, first bar line of a Natsume song (bytecode notes in frames)
  Model(song)                a Natsume song on that grid: bars, chords, key, the job of every voice in every bar
  chords(notes, ...)         chord symbols from the notes (root, kind, bass), one state a beat, by a Viterbi search
Nothing from any game is stored in this file."""
import collections, bisect
import numpy as np

KINDS = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'M7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), 'dim': (0, 3, 6), 'dim7': (0, 3, 6, 9), 'm7b5': (0, 3, 6, 10), '+': (0, 4, 8), 'sus4': (0, 5, 7), 'sus2': (0, 2, 7), '6': (0, 4, 7, 9), 'm6': (0, 3, 7, 9), 'mM7': (0, 3, 7, 11), '5': (0, 7)}
PRIOR = {'': 0, 'm': 0, '7': -.05, 'm7': -.05, 'M7': -.08, 'dim': -.12, 'dim7': -.16, 'm7b5': -.14, '+': -.16, 'sus4': -.08, 'sus2': -.12, '6': -.15, 'm6': -.15, 'mM7': -.16, '5': -.06}
NAMES = ['C', 'C#', 'D', 'Eb', 'E', 'F', 'F#', 'G', 'Ab', 'A', 'Bb', 'B']
MAJOR = (0, 2, 4, 5, 7, 9, 11); MINOR = (0, 2, 3, 5, 7, 8, 10)
STATES = [(r, k) for r in range(12) for k in KINDS]
TPL = np.zeros((len(STATES), 12)); W = np.zeros(len(STATES))
for i, (r, k) in enumerate(STATES):
    iv = KINDS[k]; TPL[i] = -1.
    for j, d in enumerate(iv): TPL[i][(r + d) % 12] = (1.15, 1., .75, .8)[j] if k != '5' else (1.15, 1.)[j]
    W[i] = PRIOR[k]


def chords(notes, nbeats, step=48, change=(.55, .8, 1.5), beats=4, scale=None, low=None):
    """notes: (start, end, midi, weight). One chord a step. -> [(root, kind, bass pitch class or None)]"""
    H = np.zeros((nbeats, 12)); B = [collections.Counter() for _ in range(nbeats)]
    for a, b, p, w in notes:
        for q in range(max(0, int(a // step)), min(nbeats, int((b - 1) // step) + 1)):
            d = min(b, (q + 1) * step) - max(a, q * step)
            if d <= 0: continue
            H[q][p % 12] += w * min(1., d / step * 1.5) * (1.25 if a >= q * step - 2 else .8); B[q][p] += d
    S = H.sum(1, keepdims=True); E = H / np.maximum(S, 1e-9); X = np.zeros((nbeats, len(STATES))); bass = []
    for q in range(nbeats):
        lo = min((p for p, d in B[q].items() if d >= step * .15), default=None); bass.append(lo % 12 if lo is not None and lo < (low or 60) else None)
    out = np.array([(r in (scale or range(12))) for r, _ in STATES])
    for q in range(nbeats):
        X[q] = E[q] @ TPL.T + W * (S[q] > 0) - .1 * (~out) * (S[q] > 0)
        if bass[q] is not None:
            for i, (r, k) in enumerate(STATES):
                X[q, i] += .38 if r == bass[q] else (.1 if (bass[q] - r) % 12 in KINDS[k] else -.1)
        if S[q] < 1e-6: X[q] = 0
    D = X[0].copy(); P = np.zeros((nbeats, len(STATES)), int)
    for q in range(1, nbeats):
        c = change[0] if q % beats == 0 else change[1] if q % 2 == 0 else change[2]; j = int(D.argmax()); stay = D >= D[j] - c; P[q] = np.where(stay, np.arange(len(STATES)), j); D = np.where(stay, D, D[j] - c) + X[q]
    i = int(D.argmax()); o = []
    for q in range(nbeats - 1, -1, -1): o.append(i); i = P[q][i]
    o = o[::-1]; return [(STATES[i][0], STATES[i][1], bass[q]) for q, i in enumerate(o)]


def key_of(notes):
    """(tonic, minor?) by Krumhansl profiles, lengths as weights"""
    h = np.zeros(12)
    for a, b, p, w in notes: h[p % 12] += w * min(b - a, 192)
    M = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]); m = np.array([6.33, 2.68, 3.52, 5.38, 2.6, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]); c = lambda v, t: np.corrcoef(h, np.roll(v, t))[0, 1]
    if h.sum() == 0: return 0, False
    return max(((c(v, t), t, i == 1) for t in range(12) for i, v in enumerate((M, m))))[1:]


# ---------------------------------------------------------------- the bar grid of a Natsume song
def bars_of(T, loop, end, blk=None):
    """(frames a bar, beats a bar, frame of bar 0, triplet feel?, score)"""
    on = []; dr = collections.defaultdict(list)
    for s, v in T.items():
        for x in v:
            on.append((x['f'], x['len'], s))
            if s in (3, 9) and x['st']['mode'] == 2: dr[(s, x['key'])].append(x['f'])
    if len(on) < 12: return None
    F = np.array([a for a, _, _ in on], float); L = np.array([b for _, b, _ in on], float); w = np.array([1. if s < 9 and s != 3 else .7 for *_, s in on]); lo, hi = (loop if loop else (0, end)); span = hi - lo; best = None
    key = {}; blk = {k: v for k, v in (blk or {}).items() if k >= 60}; nblk = sum(k * v for k, v in blk.items())
    for s, v in T.items():
        for x in v: key.setdefault((x['f']), []).append((s, x['key'] if s in (3, 9) else 0))
    ev = sorted(key); evs = {f: frozenset(k) for f, k in key.items()}; low = [x for s in (1, 8, 2, 0) if s in T for x in T[s] if x['key'] < 50 and x['st']['mode'] != 2]
    cand = set()
    if loop:
        for n in range(1, 161):
            for d in (1, 2):
                B = span / n * d
                if d == 2 and n % 2 == 0: continue
                if 68 <= B <= 260: cand.add((round(B, 4)))
    else:
        for B in np.arange(68, 260, .5): cand.add(float(B))
    for B in cand:
        for beats in (4, 3):
            q = B / beats
            if not 20 <= q <= 62: continue
            x = (F - lo) / q
            for sub in (4, 6):
                e = np.abs(x * sub - np.round(x * sub)) * q / sub; fit = float((w * np.clip(1 - e / 1.6, 0, 1)).sum() / w.sum()); fit = (fit - 3.2 / (q / sub) * .5) / (1 - 3.2 / (q / sub) * .5)
                if fit < .55: continue
                # does a bar repeat one bar later?
                h = t = 0
                for f in ev[::max(1, len(ev) // 400)]:
                    g = f + B
                    if g >= end: break
                    t += 1; h += max((len(evs[f] & evs.get(int(round(g)) + d, frozenset())) / len(evs[f]) for d in (-1, 0, 1)))
                rep = h / t if t else 0
                down = np.mean([abs((y['f'] - lo) / B - round((y['f'] - lo) / B)) * B < 1.6 for y in low if y['len'] >= q * .4]) * beats if len(low) > 8 else 1
                on4 = float((w * (np.abs(x - np.round(x)) * q < 1.6)).sum() / w.sum()) * sub; tempo = 60 * 59.7275 / q; pr = -abs(np.log2(tempo / 132)) * .35
                n = span / B; sq = (.12 if abs(n - round(n)) < .01 else 0) + (.12 if abs(n / 4 - round(n / 4)) < .003 else 0) + (.04 if abs(n / 8 - round(n / 8)) < .003 else 0) if loop else 0
                sc = 1.6 * fit + 1.0 * rep + .12 * min(down, 2) + .1 * min(on4, 3) + pr + sq - (.12 if beats == 3 else 0) - (.12 if sub == 6 else 0) - (.1 if abs(B - round(B)) > .01 else 0)
                if nblk: sc += .5 * sum(k * v for k, v in blk.items() if min(abs(k / B - round(k / B)) if k > .7 * B else 1, abs(2 * k / B - 1), abs(4 * k / B - 1) + .0) < .02) / nblk
                if best is None or sc > best[0]: best = (sc, B, beats, sub == 6, fit, rep)
    if best is None: return None
    sc, B, beats, tri, fit, rep = best; first = lo % B if loop else 0
    if first > B - 2: first -= B
    return dict(bar=B, beats=beats, tri=tri, first=first, score=sc, fit=fit, rep=rep)


def snap(t, g=(12, 16)):
    """ticks onto sixteenths or triplets when within 2.2 ticks of one"""
    c = min((round(t / s) * s for s in g), key=lambda y: abs(y - t)); return c if abs(c - t) <= 2.2 else t


class Model:
    """a Natsume song in bars. v[slot] = [dict(t, e (ticks), key (sounding midi), off (sounding - written), st, grace)]"""
    def __init__(self, game, song, g=None, donor=None):
        self.game, self.n, self.title = game, song['n'], song['title']; g = g or bars_of(song['T'], song['loop'], song['end']); self.g = g; self.beats = g['beats']; self.bt = 48 * g['beats']; self.fq = g['bar'] / g['beats']; self.v = {}
        self.nb = int(round((song['end'] - g['first']) / g['bar'])); self.loop = int(round((song['loop'][0] - g['first']) / g['bar'])) if song['loop'] else None; k = 48 / self.fq; gr = (12, 16) if g['tri'] else (12,)
        for s, v in song['T'].items():
            o = []; pend = None
            for x in v:
                a, b = (x['f'] - g['first']) * k, (x['f'] + x['len'] - g['first']) * k; dr = x['st']['mode'] == 2; off = donor.off(s, x['st']) if donor and not dr and s != 3 else 0; key = x['key'] + x['st']['transpose'] + off
                if x['len'] <= 3 and not dr: pend = (x['f'] + x['len'], key, a); continue
                gk = None
                if pend and pend[0] == x['f']: gk = pend[1]; a = pend[2]
                pend = None; o.append(dict(off=off, t=snap(a, gr), e=max(snap(b, (6, 8)), snap(a, gr) + 3), key=x['key'] if dr else key, st=x['st'], grace=gk, drum=dr, fl=x['len'], len=x['len']))
            self.v[s] = o
        pit = [(x['t'], x['e'], x['key'] - (12 if s == 2 else 0) * 0, 1. if s != 8 else 1.1) for s, v in self.v.items() if s != 3 for x in v if not x['drum']]; self.key = key_of(pit); self.scale = {(self.key[0] + i) % 12 for i in (MINOR if self.key[1] else MAJOR)}
        self.ch = chords(pit, max(1, self.nb * self.beats), beats=self.beats, scale=self.scale); self.role = self.roles()

    def chord(self, t): return self.ch[max(0, min(len(self.ch) - 1, int((t + 1e-6) // 48)))]
    def bar(self, s, b): return [x for x in self.v.get(s, []) if b * self.bt - 3 <= x['t'] < (b + 1) * self.bt - 3]

    def roles(self):
        """job of each pitched voice in each bar: bass, lead, arp, stab, harm, pad, echo, double"""
        R = {}
        for b in range(self.nb):
            B = {s: self.bar(s, b) for s in (0, 1, 2, 8) if s in self.v}; med = {s: float(np.median([x['key'] for x in v])) for s, v in B.items() if v and not v[0]['drum']}
            for s, v in B.items():
                if s not in med: continue
                p = np.array([x['key'] for x in v]); t = np.array([x['t'] for x in v]); ln = np.array([x['e'] - x['t'] for x in v]); n = len(v); low = all(med[s] <= m + .5 for m in med.values()); others = {o: B[o] for o in med if o != s}
                dbl = max((np.mean([any(abs(y['t'] - x['t']) < 3 and (y['key'] - x['key']) % 12 == 0 for y in w) for x in v]) for w in others.values()), default=0)
                par = max((np.mean([any(abs(y['t'] - x['t']) < 3 for y in w) for x in v]) for w in others.values()), default=0); kinds = len(set(p.tolist())); rep = np.mean(np.diff(p) == 0) if n > 1 else 1
                if low and med[s] < 55: r = 'bass'
                elif s == 8: r = 'lead'
                elif n >= 6 and kinds >= 3 and np.median(np.diff(t)) <= 25 and rep < .4: r = 'arp'
                elif n >= 1 and ln.min() >= self.bt * .45: r = 'pad'
                elif rep >= .45 and np.median(ln) <= 30: r = 'stab'
                elif par >= .6 and med[s] < max(med.values()) - .5: r = 'harm'
                elif med[s] >= max(med.values()) - .5: r = 'lead'
                else: r = 'harm'
                R[(s, b)] = (r, float(dbl))
        # an echo is another voice's notes again, later
        for s in (0, 1, 2):
            for o in (8, 0, 1, 2):
                if s == o or s not in self.v or o not in self.v or not self.v[o] or self.v[o][0]['drum']: continue
                A = self.v[s]; O = [(x['t'], x['key'] % 12) for x in self.v[o]]; ts = [x[0] for x in O]
                for b in range(self.nb):
                    q = self.bar(s, b)
                    if len(q) < 3: continue
                    c = collections.Counter()
                    for x in q:
                        for k in range(bisect.bisect_left(ts, x['t'] - 52), bisect.bisect_left(ts, x['t'] - 5)):
                            if O[k][1] == x['key'] % 12: c[int(round((x['t'] - O[k][0]) / 3)) * 3] += 1
                    if c:
                        d, h = c.most_common(1)[0]
                        if h >= .8 * len(q) and len({x['key'] for x in q}) >= 3 and R.get((s, b), ('',))[0] not in ('bass', 'arp'): R[(s, b)] = ('echo', d, o)
        return R

    def name(self): return '%s %d%s' % (self.game, self.n, ' "%s"' % self.title if self.title else '')


def cname(c): return NAMES[c[0]] + c[1] + ('/' + NAMES[c[2]] if c[2] is not None and c[2] != c[0] else '')

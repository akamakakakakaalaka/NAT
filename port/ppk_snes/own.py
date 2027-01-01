#!/usr/bin/env python3
"""The arranger: a Power Pro Kun Pocket song for Konami's SNES driver, as its own arrangement.

Every note is the song's own: tune, second lines, chords, bass, drums, form, glides. The SNES games on the same driver serve as examples for the rest:
  sounds   one game's shelf (shelf.py) gives the track all its instruments and its drum kit, chosen by likeness to the song's own sounds and by what each sound is used for in that game; the set stays the same from the first bar to the last
  habits   levels of the parts against the tune, places in the stereo picture, an echo voice behind the tune when a voice is free, vibrato on long notes, echoes in the rests: the usual values over all 719 SNES songs (habits.py), not those of any one song

  Own(read, lib).events() -> {voice: [note for pack.py]}, loop tick, end tick, tempo list
Time: 48 ticks a quarter here, 24 in the driver. Nothing from any game is stored in this file."""
import bisect, collections, json, math, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'nick_natsume')]
import kon, pocket, sound, voices
from kon import PITCH
TOP = 23.9; DB = 127 * 6.02 / 12.5
GM = dict(bass_synth=((38, 39), (32, 40)), bass_pick=((34, 33), (32, 40)), bass_finger=((33, 32), (32, 40)), bass_slap=((36, 37), (32, 40)), strings=((48, 49), (40, 52)), synth_strings=((50, 51, 48), (40, 52)), organ=((16, 17, 18, 19, 20), (16, 24)), accordion=((21, 22, 23), (16, 24)), choir=((52, 53, 54, 91), (48, 55)), voice_ooh=((53, 52, 54, 91), (48, 55)), brass_section=((61, 62, 63), (56, 64)), trumpet=((56, 59), (56, 64)), clarinet=((71, 68, 69), (64, 76)), piccolo=((72, 73, 74), (72, 80)), flute=((73, 74, 72), (72, 80)), ocarina=((79, 75, 73), (72, 80)), harpsichord=((6, 7), (0, 8)), celesta=((8, 9, 10), (8, 16)), marimba=((12, 13), (8, 16)), bell=((14, 9), (8, 16)), glockenspiel=((9, 8), (8, 16)), guitar_dist=((30, 29), (24, 32)), guitar_clean=((27, 26, 28), (24, 32)), square_lead=((80,), (80, 88)), sine_lead=((79, 80), (72, 88)), saw_lead=((81, 62), (80, 88)), sq=((80, 81, 62), (80, 88)), wave=((80, 82, 79, 16), (72, 88)))
# dB against the tune (habits.py: middle of 3806 passages), and distance from the middle of the stereo picture (0-20)
LEVEL = dict(tune=0., bass=4., par=-1.4, pad=-4., back=-2.6, oct=-5., echo=-8.6, rest=-12.5); HIT = dict(K=8., S=1.9, T=3.5, H=-8.8, C=-2.5, P=4.6)
LAG, DETUNE, INLAG = 251., .11, 195.                                            # ms, semitones, ms
ATT = (4100, 2600, 1500, 1000, 640, 380, 260, 160, 96, 64, 40, 24, 16, 10, 6, 0)      # ms to full level, by the chip's attack setting
RING = dict(K=.5, S=.55, T=.7, P=.45, H=.3, C=1.9); LEAST = dict(K=20, S=20, T=20, P=18, H=12, C=36)
LIKE = {'K': 'KT', 'T': 'TK', 'S': 'SP', 'P': 'PST', 'H': 'HC', 'C': 'CH'}


def label(k, prog):
    if prog in ('sq1', 'sq2'): return 'sq'
    return prog if isinstance(prog, str) else voices.info(k, tuple(prog))['label']
def plain(d):
    """cymbals and hats whose recording is too dull to compare: the numbers of an ordinary one"""
    if d['k'] in 'CH' and d['mid'] < 1500: m = pocket.MID[d['k']]; return dict(d, mid=m[0], ln=max(d['ln'], m[1]) if d['k'] == 'C' else m[1], lo=m[2], hi=m[3])
    return d
def level(x): return 20 * math.log10(max(.03, x['vel'] * x['vol']))


class Group:
    """notes that get one and the same sound: a Pocket sound in one job (tune, bass, backing)"""
    def __init__(self, k, prog, job, N):
        self.k, self.prog, self.job, self.N = k, prog, job, N; key = np.array([x['key'] for x in N]); w = np.array([min(96, x['e'] - x['t']) for x in N], float); self.w = float(w.sum()) ** .6 * dict(tune=1.8, bass=1.2, back=1.)[job]; o = key.argsort(); c = np.cumsum(w[o]) / w.sum(); self.med = float(key[o][np.searchsorted(c, .5)]); self.lo, self.hi = np.percentile(key, (4, 96)); self.max = int(key.max()); self.label = label(k, prog); self.psg = self.label in ('sq', 'wave'); self.tone = pocket.tone(k, N); self.db = float(np.median([level(x) for x in N]))
        self.long = float(np.average([min(1, (x['e'] - x['t']) / 72) for x in N], weights=w))
    def fit(self, r):
        """how well a sound r of a shelf suits, 0..1"""
        if not r['tone'] or self.hi > r['cap']: return -1.
        g = GM.get(self.label, ((), (0, 0))); q = min(r['tone'], key=lambda k: abs(k - self.med)); t = r['tone'][q]
        if t is None: return -1.
        like = sound.near(t, self.tone); P = r['P']; fam = min(1., 1.3 * float(P[list(g[0])].sum()) + .8 * float(P[g[1][0]:g[1][1]].sum())) if g[0] else .3; job = r['role'].get(dict(tune='lead', bass='bass').get(self.job, 'back'), 0.); job = min(1., job + (.5 * r['role'].get('lead' if self.job == 'back' else 'back', 0) if self.job != 'bass' else 0))
        far = max(0, self.hi - r['hi'] - 4) / 12 + max(0, r['lo'] - self.lo - 4) / 12; fade = max(0., min(12., -4 - t[12])) / 12 * self.long                       # a long note on a sound that dies away
        a, b, c = (.22, .18, .42) if self.psg else (.36, .36, .18); return a * like + b * fam + c * job + .05 * min(1, math.log10(max(1, r['n'])) / 3) + .10 * min(1, len(r['songs']) / 4) + .03 * min(1, 2.5 * r['share']) - .16 * far - .22 * fade - .35 * min(1, max(0, ATT[r['adsr'][0] & 15] - .4 * self.short) / 120) - .3 * float(P[112:].sum()) - (.25 if r['bad'] else 0)


class Set_:
    """the sounds of one game for one song"""
    def __init__(self, S, groups, hits, room=41000):
        self.S = S; self.ok = bool(S['P'] and S['D']); self.score = -9.
        if not self.ok: return
        C = []
        for g in groups:
            c = sorted(((g.fit(r), i) for i, r in enumerate(S['P'])), reverse=True)[:14]
            if not c or c[0][0] < 0: self.ok = False; return
            C.append(c)
        K = []
        for d, n, w in hits:
            c = []
            for i, r in enumerate(S['D']):
                if r['k'] not in LIKE[d['k']]: continue
                far = 0 if r['hit'] is None else sound.alike(d, r['hit']); c.append((.62 * far + (.28 if r['k'] == d['k'] else 0) + .10 * min(1, 1.5 * r['share']), i))
            K.append(sorted(c, reverse=True)[:10] or [(0., None)])
        W = [g.w for g in groups]; z = sum(W) or 1; zk = sum(w for _, _, w in hits) or 1; a = [0] * len(C); b = [0] * len(K); P, D = S['P'], S['D']
        def cost():
            use = {P[C[i][j][1]]['h']: P[C[i][j][1]]['size'] for i, j in enumerate(a)}; use.update({D[K[i][j][1]]['h']: D[K[i][j][1]]['size'] for i, j in enumerate(b) if K[i][j][1] is not None}); s = sum(W[i] * C[i][j][0] for i, j in enumerate(a)) / z + .55 * sum(hits[i][2] * K[i][j][0] for i, j in enumerate(b)) / zk - 1.2 * max(0, sum(use.values()) - room) / room
            for i in range(len(a)):
                for q in range(i):
                    x, y = C[i][a[i]][1], C[q][a[q]][1]
                    if groups[i].label == groups[q].label and groups[i].job == groups[q].job: s += .03 * (x == y) * min(W[i], W[q]) / z
                    elif P[x]['h'] == P[y]['h']: s -= (.16 if 'tune' in (groups[i].job, groups[q].job) else .10) * min(W[i], W[q]) / z * 2
                    so = P[x]['songs'] & P[y]['songs']; s += .09 * min(1, len(so) / 3) * min(W[i], W[q]) / z
            for i, j in enumerate(b):                                                 # a kit that the pitched sounds are really heard with
                y = K[i][j][1]; s += 0 if y is None else .10 * hits[i][2] / zk * sum(W[q] * (len(P[C[q][a[q]][1]]['songs'] & D[y]['songs']) > 0) for q in range(len(a))) / z
            for i in range(len(b)):
                for q in range(i): s -= .05 * (K[i][b[i]][1] is not None and K[i][b[i]][1] == K[q][b[q]][1])
            return s
        best = cost()
        for _ in range(3):
            old = best
            for v, L in ((a, C), (b, K)):
                for i in range(len(v)):
                    z0 = v[i]; top = (best, z0)
                    for j in range(len(L[i])):
                        v[i] = j; c = cost()
                        if c > top[0] + 1e-9: top = (c, j)
                    best, v[i] = top
            if best <= old + 1e-6: break
        self.score = best; self.P = [P[C[i][j][1]] for i, j in enumerate(a)]; self.D = [D[K[i][j][1]] if K[i][j][1] is not None else None for i, j in enumerate(b)]; self.fits = [round(C[i][j][0], 2) for i, j in enumerate(a)], [round(K[i][j][0], 2) for i, j in enumerate(b)]


class Own:
    def __init__(self, r, lib, home=None, crowd=None, base=None):
        """r: ppk.Read, lib: shelf.load(), home: the game whose sounds are used (None: the best one), crowd: {game: price for being used often}, base: usual levels in the Pocket games (see usual())"""
        self.r = r; s = r.s; self.bt, self.beats, self.nb, self.lead = r.bt, r.beats, r.nb, r.lead; self.q = 2 * s.rate(); self.lb = None if s.loop is None else int(round((s.ls - r.lead) / r.bt)); self.base = base or {}; self.log = []; self.lost = collections.Counter(); self.parts(); self.copies(); self.groups(); self.hits()
        L = [Set_(lib[i], self.G, self.K) for i in ([home] if home else lib)]; L = [x for x in L if x.ok]; self.all = sorted(((round(x.score - (crowd or {}).get(x.S['i'], 0), 4), x.S['i']) for x in L), reverse=True); i = self.all[0][1]; self.set = next(x for x in L if x.S['i'] == i); self.home = i; self.S = self.set.S

    # ---- who plays what in the Pocket song
    def parts(self):
        r = self.r; path = r.path(); self.P = {p: [dict(x, p=p) for x in v] for p, v in r.P.items()}; bt = self.bt
        for p, v in self.P.items():
            for x in v: x['tune'] = p != 'bass' and path[min(len(path) - 1, max(0, int((x['t'] + 4) // bt)) // 2)] == p
        if not any(x['tune'] for v in self.P.values() for x in v) and len(self.P) == 1: [x.__setitem__('tune', True) for v in self.P.values() for x in v]
        self.share = {p: sum(x['e'] - x['t'] for x in v if x['tune']) / max(1, sum(x['e'] - x['t'] for x in v)) for p, v in self.P.items()}; self.loudp = {p: float(np.mean([10 ** (level(x) / 20) for x in v])) for p, v in self.P.items()}
    def rank(self, p): return 3. * self.share[p] + 2. * (p == 'bass') + .8 * (p[:3] == 'pcm') + self.loudp[p]
    def copies(self):
        """a part that doubles or echoes another one for two bars: x['copy'] = ('same' | 'oct' | 'echo', distance)"""
        P = self.P; w = 2 * self.bt; ch = lambda t: int((t + 4) // w); by = {p: collections.defaultdict(list) for p in P}; self.lags = collections.Counter()
        for p, v in P.items():
            for x in v: x['copy'] = None; by[p][ch(x['t'])].append(x)
        for p in sorted(P, key=self.rank):
            if p == 'bass': continue
            for c, A in by[p].items():
                tu = any(x['tune'] for x in A); best = None
                for q in P:
                    B = by[q].get(c, [])
                    if q == p or not B or tu and not any(x['tune'] for x in B): continue
                    bt_ = any(x['tune'] for x in B)
                    if not tu and not bt_ and self.rank(q) < self.rank(p): continue
                    on = {round(y['t'] / 3): y for y in B}; near = lambda t: next((on[k] for k in (round(t / 3), round(t / 3) - 1, round(t / 3) + 1) if k in on), None); m = [(x, near(x['t'])) for x in A]; m = [(x, y) for x, y in m if y and (x['key'] - y['key']) % 12 == 0]
                    if len(m) >= .8 * len(A) and len(m) >= .5 * len(B): d = int(np.median([x['key'] - y['key'] for x, y in m])); best = ('same' if d == 0 else 'oct', d, q, bt_); break
                    if len(A) < 3 or len({x['key'] for x in A}) < 2: continue
                    full = [y for y in P[q] if c * w - 100 <= y['t'] < (c + 1) * w]; k = collections.Counter(int(round((x['t'] - y['t']) / 2)) * 2 for x in A for y in full if 4 <= x['t'] - y['t'] <= 96 and (x['key'] - y['key']) % 12 == 0)
                    if k:
                        d, n = k.most_common(1)[0]
                        if n >= .8 * len(A) and n >= .5 * len(B): best = ('echo', d, q, bt_); self.lags[d] += n if bt_ else 0; break
                if best:
                    for x in A: x['copy'] = best
    def groups(self):
        """the sounds the song needs"""
        G = collections.defaultdict(list); sec = self.r.s.k; self.par = {}; T = {round(x['t'] / 3) for v in self.P.values() for x in v if x['tune']}
        for p, v in self.P.items():
            v2 = [x for x in v if not x['copy'] or x['copy'][0] != 'same']; self.par[p] = len(v2) > 7 and np.mean([any(round(x['t'] / 3) + d in T for d in (-1, 0, 1)) for x in v2]) > .72
            job = 'bass' if p == 'bass' else 'tune' if self.share[p] >= .5 else 'back'; c = collections.Counter(); [c.update({self.pk(x): x['e'] - x['t']}) for x in v]; main = c.most_common(1)[0][0] if c else None; n = sum(c.values())
            for x in v: k = self.pk(x); k = k if c[k] >= (.25 if p == 'bass' else .05) * n else main; x['g'] = (k, job); G[x['g']].append(x)
        self.G = [Group(sec, 'sq1' if k == 'sq' else k, j, N) for (k, j), N in G.items()]; self.gi = {g: i for i, g in enumerate(G)}
        for g in self.G: g.short = float(np.percentile([x['e'] - x['t'] for x in g.N], 35)) / self.q * 1000               # ms of its shorter notes: a slow sound would never be heard in them
    def pk(self, x): return 'sq' if x['prog'] in ('sq1', 'sq2') else x['prog'] if isinstance(x['prog'], str) else tuple(x['prog'])
    def hits(self):
        k = self.r.s.k; C = collections.defaultdict(list); [C[(x['k'], x['prog'] if isinstance(x['prog'], str) else tuple(x['prog']))].append(x) for x in self.r.D]; self.K = []; self.ki = {}
        for g, v in C.items(): self.ki[g] = len(self.K); self.K.append((plain(pocket.drum(k, v[0])), v, len(v) ** .5 * (1.3 if g[0] in 'KS' else 1.)))

    # ---- the voices
    def rows(self):
        """every part and the drums with a voice of their own where there are enough; then note by note"""
        P = self.P; L = {p: [x for x in v if not x['copy'] or x['copy'][0] == 'oct' or x['copy'][0] == 'echo' and not x['copy'][3]] for p, v in P.items()}; L = {p: v for p, v in L.items() if v}; D = [dict(x, dr=1, e=x['t'] + LEAST[x['k']]) for x in self.r.D]; A = [x for x in D if x['k'] in 'KST']; B = [x for x in D if x['k'] in 'HCP']
        for v in [*L.values(), A, B]:                                                  # one line: a note ends where the next one starts
            v.sort(key=lambda x: x['t']); nx = None
            for i in range(len(v) - 1, -1, -1):
                if i + 1 < len(v) and v[i + 1]['t'] > v[i]['t'] + 2: nx = v[i + 1]['t']
                if nx is not None and nx > v[i]['t'] + 2: v[i]['e'] = min(v[i]['e'], nx)
        imp = {p: self.rank(p) + .6 * math.log10(1 + len(v)) - (1.5 if all(x['copy'] for x in v) else 0) for p, v in L.items()}; rows = sorted(L, key=lambda p: -imp[p]); first = [p for p in rows if self.share[p] > 0][:1]; order = first + [p for p in ('bass',) if p in L and p not in first] + ['A'] * bool(A) + ['B'] * bool(B) + [p for p in rows if p not in first and p != 'bass']; L = dict(L, A=A, B=B); own = {}; home = {}
        self.V = [[] for _ in range(8)]; over = lambda a, b: self.overlap(a, b)
        for p in order:
            v = [(x['t'], x['e']) for x in L[p]]; n = sum(b - a for a, b in v); c = []
            for s in range(8):
                if s not in own: c.append((.004, s)); continue
                c.append((over(own[s], v) / max(1, n), s))
            s = min(c)[1]; home[p] = s; own[s] = sorted(own.get(s, []) + v)
        self.home_ = home; self.own = own; N = []
        for p in order:
            for x in L[p]: x['row'] = p; N.append(x)
        pr = {p: i for i, p in enumerate(order)}; key = lambda x: (0 if x.get('tune') and not x['copy'] else 1 if x['row'] == 'bass' else 2 if x['row'] == 'A' else 2.5 if x.get('k') in ('C', 'P') else 3 if x['row'] == 'B' else 4 + pr[x['row']] + (6 if x.get('copy') else 0), x['t'])
        last = {}
        for x in sorted(N, key=key): self.put(x, home[x['row']], last)
    @staticmethod
    def overlap(a, b):
        """ticks that two lists of (start, end) share"""
        t = 0; i = 0; a = sorted(a)
        for s, e in sorted(b):
            while i and a[i - 1][1] > s: i -= 1
            while i < len(a) and a[i][1] <= s: i += 1
            j = i
            while j < len(a) and a[j][0] < e: t += min(e, a[j][1]) - max(s, a[j][0]); j += 1
        return t
    def space(self, s, t):
        """free ticks in voice s from t on"""
        v = self.V[s]; i = bisect.bisect_right(v, t, key=lambda x: x['t'])
        if i and v[i - 1]['e'] > t: return 0
        return v[i]['t'] - t if i < len(v) else 9999
    def until(self, s, t):
        """ticks from t until a part that has its home in voice s needs it"""
        v = self.own.get(s, []); i = bisect.bisect_right(v, t, key=lambda q: q[0]); return 0 if i and v[i - 1][1] > t else v[i][0] - t if i < len(v) else 9999
    def put(self, x, s, last):
        ln = x['e'] - x['t']; f = self.space(s, x['t']); hit = x.get('dr')
        if f < ln:
            c = [(self.space(q, x['t']), q) for q in range(8)]; z = [q for q in c if q[0] >= ln]; held = {q: self.overlap(self.own.get(q, []), [(x['t'], x['e'])]) if q != s else 0 for _, q in z}; z = z if x.get('tune') else [q for q in z if held[q[1]] < .2 * ln]; c = c if x.get('tune') or hit and x['k'] in 'KS' else [(min(a, self.until(q, x['t'])) if q != s else a, q) for a, q in c]
            if z: s = min(z, key=lambda q: (held[q[1]], q[1] != last.get(x['row']), q[0] < 9999 and -q[0], q[1]))[1]
            else:
                m = max(c)
                if f >= .6 * ln and f >= 10: x['e'] = x['t'] + f
                elif m[0] >= max(10 if hit else 12, .45 * ln if not hit else 0): s = m[1]; x['e'] = x['t'] + min(ln, m[0])
                elif hit and x['k'] in 'KSTC' or x.get('tune'):                                       # the softest accompanying note gives way
                    w = [(self.imp(y), q, y) for q in range(8) for y in [self.at(q, x['t'])] if y is not None and not y.get('dr') and not y.get('tune') and y['row'] != 'bass' and x['t'] - y['t'] >= 8]
                    if not w: self.lost[x['row']] += 1; return
                    _, s, y = min(w, key=lambda q: q[:2]); y['e'] = x['t']; f = self.space(s, x['t'])
                    if f < 8: self.lost[x['row']] += 1; return
                    x['e'] = min(x['e'], x['t'] + f); self.lost['cut'] += 1
                else: self.lost[x['row']] += 1; return
        last[x['row']] = s; bisect.insort(self.V[s], x, key=lambda y: y['t'])
    def imp(self, x): return (1 if x.get('copy') else 2) + 10 ** (level(x) / 20)
    def at(self, s, t):
        v = self.V[s]; i = bisect.bisect_right(v, t, key=lambda x: x['t']); return v[i - 1] if i and v[i - 1]['e'] > t else None

    # ---- what the SNES games do with a tune
    def behind(self):
        """a voice that is free for four bars echoes the tune; where none is, the tune echoes itself in its rests"""
        T = sorted((x for v in self.V for x in v if x.get('tune') and not x.get('copy') and not x.get('dr')), key=lambda x: x['t']); self.echoed = 0; w = 4 * self.bt; self.lag = None
        if len(T) < 6: return
        ms = 1000 / self.q; own = self.lags.most_common(1); cand = [d for d in range(8, 97, 2) if 150 <= d * ms <= 420]
        g = np.full(int(max(x['e'] for x in T) // 2) + 60, -1)
        for x in T: g[max(0, int(x['t'] // 2)):int(x['e'] // 2)] = x['key']
        def clash(d, a=0, b=None): u, v = g[d // 2:][a:b], g[:len(g) - d // 2][a:b]; z = (u >= 0) & (v >= 0); i = (u - v) % 12; return float(np.mean(((i == 1) | (i == 11))[z])) if z.any() else 0.
        if own and 110 <= own[0][0] * ms <= 450: self.lag = own[0][0]
        else:
            self.lag = min(cand, key=lambda d: abs(math.log2(d * ms / LAG)) + 5. * clash(d)) if cand else None
        if not self.lag: return
        d = self.lag; din = min((q for q in (12, 16, 24, 32, 48) ), key=lambda q: abs(math.log2(q * ms / INLAG))); nw = int(max(x['t'] for x in T) // w) + 1; self.nsec = nw
        for c in range(-1, nw):
            A = [x for x in T if c * w - 4 <= x['t'] < (c + 1) * w - 4]
            if len(A) < 3: continue
            E = [dict(x, t=x['t'] + d, e=x['e'] + d, tune=False, copy=('echo', d), row='echo') for x in A]
            for x, y in zip(E, E[1:]): x['e'] = min(x['e'], y['t'])
            E = [x for x in E if x['t'] < self.r.s.end - self.lead - 2]; best = max(((sum(self.space(s, x['t']) >= .8 * (x['e'] - x['t']) for x in E) / max(1, len(E)), -s) for s in range(8)), default=(0, 0))
            if best[0] >= .85 and (own and own[0][0] == d or clash(d, max(0, int(c * w // 2)), max(1, int((c + 1) * w // 2))) < .12):
                s = -best[1]
                for x in E:
                    f = self.space(s, x['t'])
                    if f >= 8: x['e'] = min(x['e'], x['t'] + f); bisect.insort(self.V[s], x, key=lambda y: y['t'])
                self.echoed += 1; continue
            for x in A:
                s = next(s for s in range(8) if any(y is x for y in self.V[s])); ln = x['e'] - x['t']; t = x['t'] + din if ln < din + 6 else x['e']; t = max(t, x['e']); f = self.space(s, t)
                if f >= 16 and f < 9999 or f >= 9999 and x is not T[-1]: bisect.insort(self.V[s], dict(x, t=t, e=t + min(f, ln, 40), tune=False, copy=('rest', din), row='echo'), key=lambda y: y['t'])

    # ---- notes for the driver
    def target(self, x):
        """dB against the tune: the usual place of such a part in the SNES songs, moved half of the way to where this song has it, and the note's own accent"""
        if x.get('dr'):
            k = self.ki[(x['k'], x['prog'] if isinstance(x['prog'], str) else tuple(x['prog']))]; md = self.kdb[k]; dev = md - self.tdb - self.base.get('hit ' + x['k'], md - self.tdb); return HIT[x['k']] + float(np.clip(.5 * dev, -4, 4)) + float(np.clip(level(x) - md, -14, 4))
        g = self.G[self.gi[x['g']]]; c = x['copy']; p = x['p']; acc = float(np.clip(level(x) - g.db, -15, 5))
        if x['row'] == 'echo': return LEVEL['echo' if c[0] == 'echo' else 'rest'] + acc
        j = 'tune' if g.job == 'tune' else 'bass' if g.job == 'bass' else 'par' if self.par.get(p) else 'pad' if g.long > .9 else 'back'; key = g.label + ' ' + g.job; dev = g.db - self.tdb - self.base.get(key, g.db - self.tdb); q = LEVEL[j] + float(np.clip(.5 * dev, -4, 4)) + acc
        if c and c[0] == 'oct': q = min(q, LEVEL['oct'] + acc)
        return max(q, -1.5 + acc) if x.get('tune') else q
    def place(self):
        """where the parts stand: the tune in the middle, bass, kick and snare too; the backing to both sides in turn, more where the Pocket song puts it there"""
        back = [p for p in sorted(self.P, key=lambda p: -np.median([x['key'] for x in self.P[p]])) if p != 'bass' and self.share[p] < .5]; self.pan = {p: 0 for p in self.P}; want = {}
        for p in back:
            c = collections.Counter(x.get('pan') for x in self.P[p]).most_common(1)[0][0]; psg = p[:3] != 'pcm'; v = {1: 6, 2: -6}.get(c, 0) if psg else 0 if c is None else (c - 10) * 1.6; want[p] = float(np.clip(v, -14, 14))
        side = 1 if sum(want.values()) <= 0 else -1
        for i, p in enumerate(back):
            if abs(want[p]) >= 2: self.pan[p] = int(round(want[p]))
            else: self.pan[p] = side * (4 if i < 2 else 6); side = -side
        for p in self.P:
            if self.share[p] >= .5: c = collections.Counter(x.get('pan') for x in self.P[p] if x['tune']).most_common(1)[0][0]; self.pan[p] = int(np.clip((c - 10) * 1.0, -8, 8)) if p[:3] == 'pcm' and c is not None else 0
    def notes(self):
        V = self.S['V']; T = [level(x) for v in self.P.values() for x in v if x['tune']]; self.tdb = float(np.median(T)) if T else float(np.median([g.db for g in self.G] or [-6.])); self.kdb = [float(np.median([level(x) for x in n])) for _, n, _ in self.K]; self.place(); F = lambda t: int(round((t + self.lead) / 2)); ms = 1000 / self.q; O = {}; need = []; self.toms = {}
        for i, (d, n, _) in enumerate(self.K): self.toms[i] = float(np.median([x['key'] for x in n]))
        for s, v in enumerate(self.V):
            o = []
            for i, x in enumerate(v):
                nx = v[i + 1]['t'] if i + 1 < len(v) else 10 ** 9; a = F(x['t'])
                if x.get('dr'):
                    k = self.ki[(x['k'], x['prog'] if isinstance(x['prog'], str) else tuple(x['prog']))]; r = self.set.D[k]
                    if r is None: continue
                    src = r['src']; n = src['n']; rec = src['snd']['rec']; e = min(nx, x['t'] + RING[x['k']] * self.q); off = int(np.clip(x['key'] - self.toms[k], -9, 9)) if x['k'] in 'T' and r['k'] == 'T' else 0; en = n['env'] or (None, None); ad = tuple(b if c is None else c for c, b in zip(en, rec[3:5])); full = r['full']; pan = r['pan'] if abs(r['pan']) <= 8 else math.copysign(8, r['pan'])
                    if x['k'] == 'T': pan = float(np.clip(off, -6, 6))
                    y = dict(t=a, e=max(a + 1, F(e)), drum=True, pitch=n['pitch'] + off, tvol=255, snd=dict(h=r['h'], brr=src['snd']['brr'], tune=src['snd']['tune'], adsr=ad, pan=20 + int(round(pan)), att=0), src=src); sl = n.get('slide')
                    if sl: y['slide'] = (sl[0], sl[1], sl[2] - n['raw'] if not n['perc'] else sl[2] - 60, sl[3])
                else:
                    r = self.set.P[self.gi[x['g']]]; src = r['src']; key = x['key']
                    while key > r['cap']: key -= 12
                    p = key - r['root'] - r['tune'] + PITCH; p0 = int(round(p)); det = 0.
                    while p0 < 0: p0 += 12; key += 12
                    while p0 > 94: p0 -= 12; key -= 12
                    c = x['copy']; full = V.loud(r['h'], 3 * round((p0 + r['tune'] - PITCH) / 3), r['adsr']); pan = self.pan[x['p']]
                    if x['row'] == 'echo' and c[0] == 'echo': det = DETUNE; pan = pan + (-4 if pan > 0 else 4) if abs(pan) < 8 else -pan // 2
                    lg = (x['e'] - x['t']) >= 44; vb = None
                    if lg and (x.get('vib') or x.get('tune') or x['row'] == 'echo'): vb = self.vib(r, 'lead' if self.G[self.gi[x['g']]].job == 'tune' or x.get('tune') else 'back', bool(x.get('vib')))
                    y = dict(t=a, e=max(a + 1, F(x['e'])), pitch=p0 + det, tvol=255, snd=dict(h=r['h'], brr=src['snd']['brr'], tune=r['tune'], adsr=r['adsr'], pan=20 + int(pan), att=0), src=src, pan=20 + int(pan), env=None, rel=r['rel'], vib=vb, rnd=None, port=0, pen=None, echo=int(self.S['echo'] is not None and self.S['eon'][{'tune': 'lead'}.get(self.G[self.gi[x['g']]].job, self.G[self.gi[x['g']]].job)] >= .3)); sl = x.get('slide')
                    if sl and sl[1] and sl[2]:
                        st = sl[2] if sl[2] < 0x8000 else sl[2] - 0x10000; n = max(1, int(math.ceil(abs(sl[1] * 256 / st)))); k2 = p0 + sl[1]
                        if 0 <= k2 <= 94 and k2 + r['tune'] - PITCH <= TOP: y['slide'] = (min(255, sl[0] * 2), min(255, n * 2), sl[1], sl[1] / min(255, n * 2))
                y['db'] = self.target(x) - full; y['x'] = x; o.append(y)
            O[s] = o
        # the tune gets the usual loudness of SNES tunes; nothing may need more than full volume, except a few dB of a drum
        N = [y for o in O.values() for y in o]; top = self.S['lead'] or 62.
        for y in N: need.append((y['db'] - (4. if y.get('drum') else 1.5), y))
        most = max((d for d, _ in need), default=0.); self.ref = ref = min(top, -most) if need else top
        for y in N: y['vel'] = int(np.clip(round(127 * (1 + (ref + y.pop('db')) / DB)), 6, 127)); y['sec'] = 0
        return O
    def vib(self, r, j, sure):
        """the sound's own vibrato in its game, or the game's usual one for this job"""
        c = r['vib'].copy(); none = c.pop(None, 0); n = sum(c.values())
        if n and (sure or j == 'lead') and (sure or n >= .25 * (n + none)): return tuple(c.most_common(1)[0][0])
        v = self.S['vib'].get(j) or self.S['vib'].get('lead'); return tuple(v[0][0]) if v and (sure or none < 8 and j == 'lead') else None

    def events(self):
        self.rows(); self.behind(); E = self.notes(); s = self.r.s; F = lambda t: int(round((t + self.lead) / 2)); looped = self.lb is not None; late = self.late() if looped else 0; end = (s.end - late) // 2 if looped else F(self.nb * self.bt); loop = int(round((s.ls - late) / 2)) if looped else None; O = {}
        for v, N in E.items():
            o = []
            for y in sorted(N, key=lambda y: y['t']):
                if not looped: y['e'] = min(y['e'], end)
                if min(y['e'], end) - y['t'] < 1 or y['t'] < 0: continue
                if o:
                    if y['t'] - o[-1]['t'] < 1: continue
                    o[-1]['e'] = min(o[-1]['e'], y['t'])
                o.append(y)
            O[v] = o
        tp = [(max(0, t // 2), int(round(v * 256 / 125))) for t, v in s.tempo]; d = {}; [d.__setitem__(t, v) for t, v in tp if t < end]; tp = sorted(d.items())
        if not tp or tp[0][0] > 0: tp = [(0, tp[0][1] if tp else 100)] + tp
        return self.seam(O, loop, end, tp) if looped else (O, loop, end, tp)
    def late(self):
        """ticks between a downbeat and the loop point after it, when the song ends with that same downbeat again: then the loop goes back to the downbeat itself"""
        s = self.r.s; d = s.ls - self.lead - self.lb * self.bt; N = [(y['t'], p, y['key']) for p, v in s.parts.items() for y in v] + [(y['t'], 'dr', y['k']) for y in s.drums]
        if d <= 0: return 0
        a, b = ({(t - e, p, q) for t, p, q in N if e - d <= t < e} for e in (s.ls, s.end)); return d if a and len(a & b) >= .6 * len(a) else 0
    def seam(self, E, loop, end, tp):
        """a note that hangs over the loop point would be cut there: the point moves on to the next clean spot (up to two bars), and the song goes on that much longer before it jumps back"""
        body = end - loop; most = min(body, self.bt); N = [(x['t'], x['e'], bool(x.get('drum'))) for v in E.values() for x in v if x['t'] < loop + most and x['e'] > loop + 1]
        over = lambda d, w: sum((w if k else 1) * (e - loop - d) for a, e, k in N if a < loop + d - 1 and e > loop + d + 1); d = next((d for w in (1, 0) for d in range(most + 1) if over(d, w) == 0), None); self.shift = d = min(range(most + 1), key=lambda d: over(d, .1)) if d is None else d
        for s, v in E.items():
            v = v + [dict(x, t=x['t'] + body, e=x['e'] + body) for x in v if loop <= x['t'] < loop + d]
            for x, y in zip(v, v[1:] + [None]): x['e'] = min(x['e'], end + d, y['t'] if y else end + d)
            E[s] = [x for x in v if x['e'] > x['t']]
        if d: at = lambda t: [v for a, v in tp if a <= t][-1]; more = [(end, at(loop))] + [(a + body, v) for a, v in tp if loop < a < loop + d]; tp = tp + [(a, v) for i, (a, v) in enumerate(more) if v != (at(end) if not i else more[i - 1][1])]
        return E, loop + d, end + d, tp
    def text(self):
        o = ['%s  sounds of %s (%.3f; next %s)' % (self.r.id, self.S['title'], self.all[0][0], ' '.join('%d:%.3f' % (i, s) for s, i in self.all[1:4]))]
        for i, g in enumerate(self.G): r = self.set.P[i]; o.append('   %-14s %-5s key %3d (%d-%d) %5d notes -> %s gm %3d fit %.2f used for %s keys %d-%d' % (g.label, g.job, g.med, g.lo, g.hi, len(g.N), r['h'][:6], int(r['P'].argmax()), self.set.fits[0][i], ' '.join('%s %.2f' % q for q in sorted(r['role'].items(), key=lambda q: -q[1])), r['lo'], r['hi']))
        for i, (d, n, _) in enumerate(self.K): r = self.set.D[i]; o.append('   drum %s %5d hits mid %5d len %.2f -> %s' % (d['k'], len(n), d['mid'], d['ln'], r and '%s %s mid %d len %.2f fit %.2f' % (r['h'][:6], r['k'], r['hit']['mid'], r['hit']['ln'], self.set.fits[1][i])))
        o.append('   voices %s  lost %s  echo behind the tune in %s of %s passages, %s ticks = %.0f ms' % (getattr(self, 'home_', {}), dict(self.lost), getattr(self, 'echoed', 0), getattr(self, 'nsec', 0), getattr(self, 'lag', None), 1000 * (getattr(self, 'lag', 0) or 0) / self.q)); return '\n'.join(o)


def usual(R):
    """usual levels against the tune in the Pocket songs: {'label job': dB, 'hit K': dB}. R: [Own-like (groups, hits, tune level)]"""
    C = collections.defaultdict(list)
    for G, K, t in R:
        for a, d in G: C[a].append(d - t)
        for a, d in K: C['hit ' + a].append(d - t)
    return {a: round(float(np.median(v)), 1) for a, v in C.items() if len(v) >= 4}

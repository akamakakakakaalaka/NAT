#!/usr/bin/env python3
"""The arranger: a Nicktoons DS song for the Natsume GBA driver, as its own arrangement.

Every note is the song's own: tune, second lines, chords, bass, drums, form, tempo. The songs of the Natsume games serve as examples for the rest:
  sounds   one game (sounds.py) gives the track its samples, wave shapes and drum kit, chosen by likeness to the song's own sounds and by what each sound is used for there; the set stays the same from the first bar to the last
  habits   which voice has the tune and which the bass, how loud every part is beside the tune, envelopes, the driver's echo, vibrato: the usual values over all songs of the 19 games, not those of any one song

  Own(read, shelves, habits, q=frames a quarter).events() -> {slot: [(start frame, end frame, key, state)]}, loop frame, end frame
The DS plays up to ten notes at once, the GBA driver has four voices with a pitch, the kit and the noise (a fifth pitched voice where the song has no drums). So in every two bars the lines are taken in order of weight:
tune, bass, then what adds most to them (loud, busy, notes that no chosen line has yet); a line keeps its voice as long as it can.
Time: ticks, 48 a quarter. Nothing from any game is stored in this file."""
import bisect, collections, itertools, math
import numpy as np
import music as M, sound, sounds
from ds import top
from sounds import SMP, SQ, WAV, DUTY, heard, held
LIKE = {'K': 'KT', 'T': 'TK', 'S': 'SP', 'P': 'PST', 'H': 'H', 'C': 'CH'}
LOW = {0: 36, 1: 36, 2: 36, 8: 0, 9: 0}                                          # lowest key of a chip voice (C2)
LAG = 251.                                                                      # ms, echo voice
dbl = lambda x: 20 * math.log10(max(.03, x['vel'] * x['vol'])) if 'vel' in x else 0.


class Line:
    """one voice out of a part: its n-th note from above"""
    def __init__(self, p, n, v): self.p, self.n, self.v = p, n, v; self.ts = [x['t'] for x in v]; self.home = None
    def at(self, a, b): return self.v[bisect.bisect_left(self.ts, a):bisect.bisect_left(self.ts, b)]


def split(v, tol=3):
    """a part with chords -> lines, the highest first; notes that start together are ranked, a note that is still held keeps its line"""
    L = []; v = sorted(v, key=lambda x: (x['t'], -x['key'])); i = 0
    while i < len(v):
        j = i
        while j < len(v) and v[j]['t'] - v[i]['t'] <= tol: j += 1
        g = sorted({x['key']: x for x in v[i:j]}.values(), key=lambda x: -x['key']); free = [k for k in range(len(L)) if L[k][-1]['e'] <= v[i]['t'] + 6 or L[k][-1]['e'] - v[i]['t'] < .3 * (L[k][-1]['e'] - L[k][-1]['t'])]
        while len(free) < len(g): L.append([]); free.append(len(L) - 1)
        for k, x in zip(free, g):
            if L[k]: L[k][-1]['e'] = min(L[k][-1]['e'], x['t'])
            L[k].append(dict(x))
        i = j
    return [[x for x in l if x['e'] - x['t'] >= 2] for l in L]


class Own:
    def __init__(self, r, W, S, H, q, home=None, crowd=None, tune=None, bass=None):
        """r: ds.Read, W: build.World (for the DS sounds), S: sounds.load(), H: sounds.habits(), q: frames a quarter, tune: {bar: part letter or None} where the search for the tune is overruled"""
        self.r, self.W, self.S, self.H, self.q = r, W, S, H, q; s = r.s; self.nb = r.nb; self.lead = r.lead; self.lb = None if s.loop is None else int(round((s.ls - r.lead) / 192)); self.g = r.id[:2]; self.bank = s.r.get('bank') if s.r else None; self.log = []; self.lost = collections.Counter()
        self.names = {chr(65 + i): p for i, p in enumerate(sorted(r.P, key=lambda p: -np.median([x['key'] for x in r.P[p]])))}; self.letter = {p: k for k, p in self.names.items()}
        ph = r.path(); self.tune = [ph[b // 2] for b in range(self.nb)]
        for b, k in (tune or {}).items(): self.tune[b] = self.names[k] if k else None
        self.bass = bass if bass is not None else r.bass; self.step = 2 if self.nb > 8 else 1; self.lines(); self.pick(); self.groups(); self.drums(); self.choose(home, crowd); self.place()

    # ---- the DS song: lines, and which of them are heard in every two bars
    def lines(self):
        self.L = []; self.med = {p: float(np.median([x['key'] for x in v])) for p, v in self.r.P.items()}; A = [dbl(x) for v in self.r.P.values() for x in v]; self.mid = float(np.median(A)) if A else 0.
        for p, v in self.r.P.items():
            for n, l in enumerate(split(v)):
                if l: self.ring(p, l); self.L.append(Line(p, n, l))
        self.blk = [(b * 192 - (999 if b == 0 else 4), min(self.nb, b + self.step) * 192 - 4, b) for b in range(0, self.nb, self.step)]
    def ring(self, p, l):
        """a note of the DS rings on after its end, a note of this driver doesn't: the time its sound takes to fall by 12 dB is added (at most .15 s), and a tap gets at least 6 frames, where the next note leaves the room"""
        z = self.W.Q.reg(self.g, self.bank, p[1], int(self.med[p]))[1] if self.bank is not None else None; more = min(.15, 12 / max(1., sound.fall(z[8]))) * sounds_fps * 48 / self.q if z else 0.; least = 6 * 48 / self.q
        for x, y in zip(l, l[1:] + [None]): e = max(x['e'] + more, x['t'] + least); x['e'] = max(x['e'], min(e, y['t'] if y else self.nb * 192))
    def pick(self):
        """self.use[block] = [(line, 'tune' | 'bass' | 'back' | 'par', weight)], the heaviest first"""
        self.use = []; self.free9 = []
        for a, b, b0 in self.blk:
            T = self.tune[b0]; self.free9.append(not any(a <= x['t'] < b for x in self.r.D) and not any(a <= x['t'] < b for x in self.r.D)); C = []; span = b - max(a, 0)
            for l in self.L:
                v = l.at(a, b)
                if not v: continue
                on = {}; [on.setdefault(round(x['t'] / 4), x) for x in v]; loud = float(np.mean([10 ** ((dbl(x) - self.mid) / 20) for x in v])); long = sum(min(96, x['e'] - x['t']) for x in v) / span; busy = min(1., len(v) / (4. * self.step)); C.append(dict(l=l, v=v, on=on, w=min(1.6, loud) * (.35 + .4 * min(1, long) + .35 * busy), m=float(np.median([x['key'] for x in v]))))
            O = []; t = next((c for c in C if c['l'].p == T and c['l'].n == 0), None) if T else None; bs = next((c for c in sorted(C, key=lambda c: c['m']) if c['l'].p == self.bass), None)
            if bs is None: bs = min((c for c in C if c is not t and c['m'] < 53 and c['w'] > .25), key=lambda c: c['m'], default=None)
            for c, j in ((t, 'tune'), (bs, 'bass')):
                if c is not None: O.append((c, j)); C = [x for x in C if x is not c]
            if t is None and bs is None and not C: self.use.append([]); continue
            while C and len(O) < 8:
                best = None
                for c in C:
                    same = oct = ech = new = 0; n = len(c['v'])
                    for x in c['v']:
                        k = round(x['t'] / 4); hit = [y for d, _ in O for y in (d['on'].get(k), d['on'].get(k - 1), d['on'].get(k + 1)) if y]; same += any(y['key'] == x['key'] for y in hit); oct += any((y['key'] - x['key']) % 12 == 0 for y in hit)
                        on = {y['key'] % 12 for d, _ in O for y in d['v'] if y['t'] < x['t'] + 12 and y['e'] > x['t'] + 2}; new += x['key'] % 12 not in on
                        ech += any(0 < x['t'] - y['t'] <= 80 and (y['key'] - x['key']) % 12 == 0 for d, j in O if j == 'tune' for y in d['v'])
                    if same >= .7 * n: w = -1.
                    else: w = c['w'] * (.45 + .55 * new / n) * (.55 if oct >= .7 * n else 1.) * (.5 if T and ech >= .8 * n and oct < .5 * n else 1.) * (1.15 if c['l'].n == 0 else 1.) * (1. + .25 * max(0, min(1, self.r.tune(c['l'].p, b0) - 1.2)) if c['l'].n == 0 else 1.)
                    if best is None or w > best[0]: best = (w, c)
                w, c = best; C = [x for x in C if x is not c]
                if w < .08: continue
                hit = np.mean([any((t['on'].get(round(x['t'] / 4) + d)) is not None for d in (-1, 0, 1)) for x in c['v']]) if t else 0; O.append((c, 'par' if hit > .72 and len(c['v']) > 3 else 'back')); c['w2'] = w
            self.use.append([(c['l'], j, c.get('w2', 9.), c['v']) for c, j in O])

    # ---- sounds
    def dstone(self, p, key): return self.W.Q.tone(self.g, self.bank, p[1], int(round(key))) if self.bank is not None else None
    def groups(self):
        """the DS sounds in use, each with its job: {(program, job): numbers}"""
        G = {}
        for o in self.use:
            for l, j, w, v in o: g = G.setdefault((l.p[1], j if j in ('tune', 'bass') else 'back'), dict(key=[], ln=[], p=collections.Counter())); g['key'] += [x['key'] for x in v]; g['ln'] += [x['e'] - x['t'] for x in v]; g['p'][l.p] += len(v)
        for (pr, j), g in G.items():
            w = np.minimum(96, g['ln']).astype(float); g['w'] = float(w.sum()) ** .6 * dict(tune=1.8, bass=1.2, back=1.)[j]; k = np.array(g['key']); g['med'] = float(np.median(k)); g['lo'], g['hi'] = np.percentile(k, (4, 96)); p = g['p'].most_common(1)[0][0]; g['long'] = float(np.average(np.minimum(1, np.array(g['ln']) * self.q / 48 / 54), weights=w + 1e-6))
            g['tone'] = [(x, self.dstone(p, x)) for x in sorted({round(float(y)) for y in np.percentile(k, (20, 50, 80))})]; g['tone'] = [(x, t) for x, t in g['tone'] if t is not None]; t = g['tone'][len(g['tone']) // 2][1] if g['tone'] else None; g['up'] = 12 if t is not None and max(t[0], t[2], t[4]) < -18 and t[1] > -3 else 0; g['fall'] = float(-t[12]) if t is not None else 3.
        self.G = G
    def fit(self, S, z, g, job):
        """how well sound z of a game suits the DS sound g, 0..1"""
        N = [sound.near(t, S.tone(z['id'], x, z['off'])) for x, t in g['tone'] if z['id'][0] == 'p' or x >= 24]; like = float(np.mean(N)) if N else .5; J = z['share']; own = dict(tune=('tune',), bass=('bass',), back=('stab', 'arp', 'own', 'par', 'pad', 'double', 'echo'))[job]; role = sum(J.get(j, 0) for j in own); role = min(1., role + (.5 * J.get('tune', 0) if job == 'back' else .5 * sum(J.get(j, 0) for j in ('own', 'par', 'pad', 'arp', 'stab')) if job == 'tune' else 0))
        far = max(0, g['hi'] - z['hi'] - 4) / 12 + max(0, z['lo'] - g['lo'] - 4) / 12 if z['id'][0] == 'p' else max(0, 36 - g['lo']) / 12; fade = 0
        if z['id'][0] == 'p': t = S.tone(z['id'], g['med'], z['off']); fade = max(0., min(12., -6 - t[12])) / 12 * g['long'] * (g['fall'] < 10)
        duty = .3 * self.H['duty'][job][z['id'][1]] - .1 if z['id'][0] == 'q' else 0; return .55 * like + duty + .25 * role + .10 * min(1, math.log10(max(1, z['n'])) / 3) + .10 * min(1, len(z['songs']) / 4) - .2 * far - .25 * fade
    def drums(self):
        """the DS drums: {(program, key): numbers, hits, loudness}"""
        K = {}
        for x in self.r.D:
            d = self.W.Q.drum(self.g, self.bank, x['prog'], x['key']) if self.bank is not None else dict(k={36: 'K', 38: 'S', 42: 'H'}[x['key']], mid={36: 80., 38: 900., 42: 8000.}[x['key']], ln={36: .2, 38: .2, 42: .06}[x['key']], lo=.9 if x['key'] == 36 else 0., hi=.9 if x['key'] == 42 else .1)
            if d: k = K.setdefault((x['prog'], x['key']), dict(d=d, n=0, db=[])); k['n'] += 1; k['db'].append(dbl(x))
        T = collections.defaultdict(list); [T[round(x['t'] / 4)].append((x['prog'], x['key'])) for x in self.r.D if (x['prog'], x['key']) in K]; M = collections.Counter()
        for q in T.values():
            for k in set(q): M[k] += any(K[o]['d']['k'] in 'KST' and K[o]['d']['k'] != K[k]['d']['k'] for o in q if o != k)
        for k, v in K.items(): v['with'] = M[k] / v['n']                                # how often it falls together with a kick, snare or tom
        self.K = K; self.dmid = float(np.median([v for k in K.values() for v in k['db']])) if K else 0.
    def kit(self, S):
        """every DS drum -> the likest one of the kit: hats and cymbals on the noise voice where the game has them there"""
        O = {}; s = n = 0
        for k, v in self.K.items():
            best = (0., None)
            for e in S.D9:
                if e['k'] not in LIKE[v['d']['k']]: continue
                a = .6 * sound.alike(v['d'], e) + (.25 if e['k'] == v['d']['k'] else 0) + .08 * min(1, math.log10(e['n']) / 3) + .07 * min(1, len(e['songs']) / 4) + (.15 + .35 * v['with'] if v['d']['k'] in 'HC' and e['id'][0] == 3 else -.1 if e['id'][0] == 3 else 0) - (.05 if any(q == e['id'] for q in O.values()) else 0); best = max(best, (a, e['id']))
            O[k] = best[1]; w = v['n'] ** .5; s += w * best[0]; n += w
        return O, s / n if n else .7
    def choose(self, home, crowd):
        """the game whose sounds the track gets, and which voices have the tune and the bass"""
        R = []
        for g, S in self.S.items():
            if home and g != home: continue
            K, ks = self.kit(S); tot = sum(n for n in S.lay.values()); ly = collections.Counter(); [ly.update({(8 if a >= 8 else a if a == 2 else 1, 8 if b is not None and b >= 8 else 2 if b == 2 else 1): n}) for (a, b), n in S.lay.items()]
            for (a, b), n in ly.items():
                if a == b or n / tot < .1 or (1 in (a, b)) + (2 in (a, b)) + (8 in (a, b)) != 2: continue
                F = {}; s = z = 0
                for (pr, j), v in self.G.items():
                    kinds = {'tune': a, 'bass': b}.get(j); kinds = {8: 'p', 2: 'w', 1: 'q'}[kinds] if kinds else 'qw'; c = sorted(((self.fit(S, x, v, j), i) for i, x in enumerate(S.P) if x['id'][0] in kinds), reverse=True)
                    if not c: break
                    F[(pr, j)] = S.P[c[0][1]]; s += v['w'] * c[0][0]; z += v['w']
                else: R.append((s / max(z, 1e-6) + .45 * ks + .06 * math.log10(n / tot * 10) - (crowd or {}).get(g, 0), g, (a, b), F, K))
        R.sort(key=lambda x: -x[0]); self.all = [(round(x[0], 4), x[1], x[2]) for x in R]; self.score, self.home, self.lay, self.F, self.kitmap = R[0]; self.Sh = self.S[self.home]
    def sound(self, p, job, kind):
        """the sound for a part on a kind of voice; the same one every time"""
        m = self.__dict__.setdefault('mem', {}); job = job if job in ('tune', 'bass') else 'back'; k = (p[1], job, kind)
        if k not in m:
            g = self.G.get((p[1], job)) or next(v for (a, _), v in self.G.items() if a == p[1]); z = self.F.get((p[1], job)); m[k] = z if z and z['id'][0] == kind else max((x for x in self.Sh.P if x['id'][0] == kind), key=lambda x: self.fit(self.Sh, x, g, job), default=None) or dict(id=('q', 1) if kind == 'q' else ('w', 0), off=0 if kind == 'q' else 0, lev=15, st=collections.Counter(), lo=36, hi=96, n=0)
        return m[k]

    # ---- voices
    def place(self):
        """self.seat[block] = {slot: (line, job)}: a line stays on its voice; what has no voice left in a block is left out there"""
        tu, ba = self.lay; self.slots = {'tune': tu if tu != 1 else 0 if ba == 1 else 1, 'bass': ba}; rest = [s for s in (0, 1, 2, 8) if s not in self.slots.values()]; self.seat = []; last = {}; fav = {}; W = collections.Counter()
        for o in self.use:
            for l, j, w, v in o: W[l] += w if w < 9 else 0
        for i, o in enumerate(self.use):
            D = {}; cand = [(l, j, w) for l, j, w, v in o]; free = list(rest) + ([9] if self.free9[i] else []); roles = {j for _, j, _ in cand}
            for l, j, w in cand:
                if j in ('tune', 'bass'): D[self.slots[j]] = (l, j)
            free += [self.slots[j] for j in ('bass', 'tune') if j not in roles]; back = [(l, j, w) for l, j, w in cand if j not in ('tune', 'bass')][:len(free)]
            def suit(l, j, s): kind = 'p' if s >= 8 else 'w' if s == 2 else 'q'; return 1. * (last.get(l) == s) + .3 * (fav.get(l, s) == s) - (.15 if kind == 'p' and s == 8 else 0) + (.12 if s == 0 else 0) + (.1 if s == 9 else 0) + (.1 if s == 2 and l.n == 0 else 0)
            best = max(itertools.permutations(free, len(back)), key=lambda P: sum(w * (1 + suit(l, j, s)) for (l, j, w), s in zip(back, P)), default=())
            for (l, j, w), s in zip(back, best): D[s] = (l, j); last[l] = s; fav.setdefault(l, s)
            for l, j, w, v in o:
                if all(l is not x for x, _ in D.values()): self.lost[self.letter[l.p]] += len(v)
            self.seat.append(D)

    # ---- notes
    def usual(self, what, kind, job):
        c = self.H[what].get((kind, job)) or self.H[what].get((kind, 'own')) or collections.Counter({None: 1}); return c
    def state(self, l, job, s):
        """settings of a line on a voice: envelope, echo of the driver and vibrato as usual for this job; a sound that dies away on the DS dies away here"""
        kind = 'p' if s >= 8 else 'w' if s == 2 else 'q'; z = self.sound(l.p, job, kind); j = {'back': 'own', 'par': 'par'}.get(job, job); st = dict(level=15, duty=2, env=None, ins=0, transpose=0, opt=0, pan=3, p7=0, fine=0, vib=(0, 0), mode=0, envon=True, d=self.Sh.D)
        if kind == 'p': st['ins'] = z['id'][1]; e = collections.Counter(); [e.update({(dict(k).get('env'), dict(k).get('envon')): n}) for (_, k), n in z['st'].items()]; st['env'], st['envon'] = e.most_common(1)[0][0] if e else (None, True); return z, st
        if kind == 'w': st['ins'] = z['id'][1]
        else: st['duty'] = z['id'][1]
        st['env'] = self.usual('env', kind, j).most_common(1)[0][0]; o = self.usual('opt', kind, j); on = {k: n for k, n in o.items() if k}; gaps = [b['t'] - a['e'] for a, b in zip(l.v, l.v[1:])]
        if sum(on.values()) > .3 * sum(o.values()) and np.mean([g * self.q / 48 > 8 for g in gaps] or [0]) > .3: st['opt'] = min((k for k, n in on.items() if 4 <= k <= 12 and n > .03 * sum(on.values())), key=lambda k: abs(math.log2(k / (self.q / 4))), default=8)
        return z, st
    def echo(self, T, i):
        """notes of the tune again, later and softer, for a voice that has nothing to do"""
        ms = self.q / 48 * 1000 / sounds_fps; d = min((6 * k for k in range(2, 17)), key=lambda d: abs(math.log2(d * ms / LAG)) + .25 * (d % 12 != 0)); return d, [dict(x, t=x['t'] + d, e=x['e'] + d) for x in T]
    def events(self):
        H = self.H; q = self.q; F = lambda t: int(round((t + self.lead) * q / 48)); loop = None if self.lb is None else F(self.lb * 192); end = F(self.nb * 192 if loop is None else self.lb * 192 + 6 * round((self.r.s.end - self.r.s.ls) / 6));          # the loop is as long as the DS song's, whole bars or not
        self.out = {s: [] for s in (0, 1, 2, 3, 8, 9)}; lev = {}; self.echoed = 0
        dyn = [np.mean([10 ** (dbl(x) / 10) for l, j, w, v in o for x in v]) if o else None for o in self.use]; ref = np.median([d for d in dyn if d]) if any(dyn) else 1.
        for i, (D, (a, b, b0)) in enumerate(zip(self.seat, self.blk)):
            up = float(np.clip(.5 * 10 * math.log10(dyn[i] / ref), -4, 3)) if dyn[i] else 0.
            for s, (l, j) in D.items():
                v = l.at(a, b); z, st = self.state(l, j, s); g = self.G.get((l.p[1], j if j in ('tune', 'bass') else 'back'), dict(up=0)); db = 0. if j == 'tune' else H['db'].get({'back': 'own'}.get(j, j), -3.)
                self.put(s, v, z, st, H['tune'] + up + db, l, j, g.get('up', 0))
            T = next(((l, l.at(a, b)) for l, j in D.values() if j == 'tune'), None); idle = [s for s in (0, 1) if s not in D and s not in self.slots.values()]
            if T and idle and len(T[1]) > 2 and np.mean([x['e'] - x['t'] for x in T[1]]) * q / 48 > 7:
                d, E = self.echo(T[1], i); z = self.sound(T[0].p, 'back', 'q'); st = dict(level=5, duty=z['id'][1], env=self.usual('env', 'q', 'par').most_common(1)[0][0], ins=0, transpose=0, opt=0, pan=3, p7=0, fine=0, vib=(0, 0), mode=0, envon=True, d=self.Sh.D); self.put(idle[0], E, z, st, H['tune'] + up + H['db']['echo'], T[0], 'echo', self.G[(T[0].p[1], 'tune')].get('up', 0)); self.echoed += 1
        self.beat(); E = {}
        for s, v in self.out.items():
            v = sorted(v, key=lambda x: (x['t'], x['pr'])); o = []
            for x in v:
                if o and x['t'] - o[-1]['t'] < 2: continue
                if o: o[-1]['e'] = min(o[-1]['e'], x['t'])
                o.append(x)
            self.out[s] = o; R = []
            for x in o:
                f0, f1 = F(x['t']), min(end, F(x['e']))
                if loop and loop - 3 <= f0 < loop: f0 = loop                                # a note a hair before the loop point belongs to the loop
                if f0 >= end - 2 or R and f0 <= R[-1][0]: continue
                if R and R[-1][1] > f0: R[-1] = (R[-1][0], f0, *R[-1][2:])
                if f1 - f0 >= 1: R.append((f0, f1, x['k'], x['st']))
            E[s] = R
        self.ev = E; return E, loop, end
    def put(self, s, v, z, st, want, l, job, up):
        """notes on a voice at the loudness they should have"""
        if not v: return
        kind = z['id'][0]; m = float(np.median([x['key'] for x in v])); low = LOW[s]; key = [x['key'] + up for x in l.v]; sh = 0
        while np.mean([k + sh < low for k in key]) > .12: sh += 12
        base = float(np.median([dbl(x) for x in v]))
        for x in v:
            k = x['key'] + up + sh
            while k < low: k += 12
            while k > (95 if s < 3 else 115): k -= 12
            t = self.Sh.tone(z['id'], k, z['off']); acc = float(np.clip(.6 * (dbl(x) - base), -4, 2)); q = dict(st)
            if kind == 'p':
                full = heard(t, k, self.Sh.rms(z['id'], k, z['off'], 15)); d = round((want - full) / 2) * 2; d = min(d, 4)
                if d <= -6: q['level'] = 1; d += 6
                if d: q['gain'] = round(10 ** (d / 20), 3)
                q['acc'] = 0
            else:
                one = heard(t, k, self.Sh.rms(z['id'], k, z['off'], 1)); L = 10 ** ((want + acc - one) / 20); e = st['env'] or (0, 0, 0, 0); L += (e[1] >> 4) * (e[1] & 15) - (e[0] >> 4) * (e[0] & 15); q['level'] = int(np.clip(round(L), 2 if job != 'echo' else 1, 15)); n = (x['e'] - x['t']) * self.q / 48; g = self.G.get((l.p[1], job if job in ('tune', 'bass') else 'back'))
                if g and g['fall'] > 9 and n > 9 and job != 'echo': f = max(1, min(15, round(.4 * 59.7 * 6.02 / g['fall'] / max(1, q['level'] / 2)))); q['env'] = (*e[:2], 255, f << 4 | min(15, max(1, q['level'] - 1)))           # plucked: falls from the start
                elif n >= 30 and job in ('tune', 'par') and s != 8: q['vib'] = self.wave(kind, job)
            self.out[s].append(dict(t=x['t'], e=x['e'], key=k, k=k - (z['off'] if kind == 'p' else 0) + (12 if kind == 'w' and self.Sh.D.wave_off(z['id'][1]) == -12 else 0), st=q, pr=0 if job != 'echo' else 1, job=job, src=l.p, true=x['key'], t0=x['t']))
    def wave(self, kind, job):
        c = collections.Counter({k: n for k, n in self.usual('vib', kind, job).items() if k and k != (0, 0)}); return c.most_common(1)[0][0] if c else (0, 0)
    def beat(self):
        """the drums: one hit at a time on the kit, hats and cymbals on the noise voice; a second sample at the same moment gives way to the louder one"""
        B = collections.defaultdict(list); S = self.Sh
        for x in self.r.D:
            id = self.kitmap.get((x['prog'], x['key']))
            if id is None: self.lost['drum'] += 1 if (x['prog'], x['key']) in self.K else 0; continue
            k = self.K[(x['prog'], x['key'])]['d']['k']; B[id[0]].append((x['t'], dict(K=0, S=0, C=1, T=1, P=2, H=3)[k], -dbl(x), id, k, x))
        for s, v in B.items():
            v.sort(key=lambda y: (round(y[0] / 3), y[1], y[2])); o = []
            for y in v:
                if o and y[0] - o[-1][0] < 3:
                    if s == 9 and len(o[-1]) == 6 and o[-1][3] != y[3] and (o[-1][4] != y[4]): o[-1] += (y,)         # two drums at once: one sample made of both
                    else: self.lost['hit'] += 1
                    continue
                if o and s == 3 and o[-1][4] == 'C' and y[4] == 'H' and y[0] - o[-1][0] < 20: self.lost['hat'] += 1; continue
                o.append(y)
            # two drums in one sample: seen in Harukanaru (snare + hat, 17 times in one song) and Telefang 2 (snare + kick, 54 times), so only for a pair that keeps coming back, and one sample for each pair
            P = collections.Counter((y[3], y[6][3]) for y in o if len(y) > 6); pair = {p for p, n in P.most_common(3) if n >= 8}; G = {p: [float(np.median(v)) for v in zip(*[(self.bang(y), self.bang(y[6])) for y in o if len(y) > 6 and (y[3], y[6][3]) == p])] for p in pair}
            for i, y in enumerate(o):
                if len(y) > 6 and (y[3], y[6][3]) not in pair: o[i] = y[:6]; self.lost['hit'] += 1
            base = {id: min(6, 3 * round(float(np.median([self.bang(y) for y in o if y[3] == id])) / 3)) for id in {y[3] for y in o}}
            for y, z in zip(o, o[1:] + [(self.nb * 192,)]):
                x = y[5]; k = y[4]; ln = max(24, min(96, max(S.N.drum(*w[3])['ln'] for w in (y, *y[6:])) * 59.7 / self.q * 48 * 1.3)); st = dict(level=15, duty=2, env=None, ins=0, transpose=0, opt=0, pan=3, p7=0, fine=0, vib=(0, 0), mode=2, envon=True, d=S.D); d = self.bang(y)
                if s == 9:
                    d = min(d, 6)
                    if len(y) > 6: d, d2 = (min(6, 3 * round(v / 3)) for v in G[(y[3], y[6][3])]); st['mix'] = (y[6][3][1], round(10 ** (d2 / 20), 3)); k += y[6][4]; st['gain'] = round(10 ** (d / 20), 3)
                    else:
                        m = base[y[3]]; st['level'] = 1 if d <= m - 5 else 15
                        if m: st['gain'] = round(10 ** (m / 20), 3)                         # one recording of each drum, the soft hits at the driver's half volume
                else: st['dim'] = int(min(3, d))
                self.out[s].append(dict(t=x['t'], e=min(z[0], x['t'] + ln), key=y[3][1], k=y[3][1], st=st, pr=-1, drum=1, job='drum', kind=k, src=None, t0=x['t']))
    def bang(self, y):
        """dB (in steps of 3) that bring a hit to its usual loudness, softer and louder as the song has it"""
        off = float(np.clip(.7 * (dbl(y[5]) - self.dmid), -6, 3)); return round((self.H['tune'] + self.H['db'].get('hit ' + y[4], 0.) + off - self.Sh.bang(y[3], 15)) / 3) * 3
    def text(self):
        L = ['%s  sounds of %s (%.3f; next %s)  tune on %s, bass on %s  echo voice in %d of %d  lost %s' % (self.r.id, self.home, self.score, next(('%s %.3f' % (g[:16], s) for s, g, _ in self.all if g != self.home), ''), *({8: 'sample', 2: 'wave', 1: 'square', 0: 'square'}[self.slots[j]] for j in ('tune', 'bass')), self.echoed, len(self.seat), dict(self.lost))]
        for (pr, j, kind), z in sorted(self.mem.items(), key=str): g = self.G.get((pr, j)); L.append('   prog %-6s %-5s key %3d (%d-%d) %4d notes -> %s%s fit %.2f used %s keys %d-%d' % (pr, j, g['med'], g['lo'], g['hi'], len(g['key']), kind, z['id'][1], self.fit(self.Sh, z, g, j), ' '.join('%s %.2f' % k for k in sorted(z.get('share', {}).items(), key=lambda k: -k[1])[:3]), z['lo'], z['hi'])) if g else None
        for k, id in self.kitmap.items(): L.append('   drum %s %4d x -> %s' % (self.K[k]['d']['k'] + ' mid %d len %.2f' % (self.K[k]['d']['mid'], self.K[k]['d']['ln']), self.K[k]['n'], id and '%s %d %s mid %d len %.2f' % ('noise' if id[0] == 3 else 'kit', id[1], *(self.Sh.N.drum(*id)[q] for q in ('k', 'mid', 'ln')))))
        return '\n'.join(L)
from host import FPS as sounds_fps

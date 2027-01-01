#!/usr/bin/env python3
"""The arranger: a Power Pro Kun Pocket song laid over the bars of songs of Konami's SNES games on the same driver.

Every four bars of the Pocket song get four bars of a model song. From those bars come, as they are: the drum voices with their kit, and for every other voice its rhythm, figure, register, instrument, envelope,
panning, level, vibrato and glides. The pitched figures are carried from the model's chords to the Pocket song's chords, note by note (chord tone to chord tone). The voice that has the tune in the model gets
the Pocket tune, with the settings of the model's lead; voices that echo, double or accompany the model's lead do the same with the Pocket tune.

  Block(model, bar, n)       what every voice does in n bars of a model song: who leads, who echoes it at which distance, who doubles it, who moves in parallel, who has a figure of its own, who drums
  Arr(read, spec)            .events() -> {voice: [note for pack.py]}, loop tick, end tick, tempo list
Any of the eight voices can do any of these jobs, and a voice can play drums and notes by turns: that is how the games do it.
Time: 48 ticks a quarter here, 24 in the driver. Nothing from any game is stored in this file. Derived from port/nick_natsume/arr.py."""
import collections, bisect, os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'nick_natsume')]
import music as M, sound
from ds import top
import importlib.util
_s = importlib.util.spec_from_file_location('nick_arr', os.path.join(os.path.dirname(H), 'nick_natsume', 'arr.py')); N = importlib.util.module_from_spec(_s); _s.loader.exec_module(N)
cut, feel, warp, WARP, low = N.cut, N.feel, N.warp, N.WARP, N.low
from kon import PITCH
SOFT = .10                                     # an echo inside a voice is this much softer (the driver's volume scale, 127 steps = 1, about 6 dB an eighth)
TOP = 23.9                                     # a sample can go two octaves up, no further


def snd(x): return (x['h'], x['snd']['rec'][3:5], x['snd']['rec'][1:3])


class Block:
    """n bars of a model song from bar b (0-based): notes of each voice with times from the block's start, and the job of each pitched voice"""
    def __init__(self, m, b, n, lead=None, to=None):
        if lead is None and not hasattr(m, 'usual'): m.usual = None; c = collections.Counter(Block(m, a, 4).lead for a in range(0, max(1, m.nb - 3), 4)); c.pop(None, None); m.usual = {k: v / sum(c.values()) for k, v in c.items()}
        self.m, self.b, self.n = m, b, n; bt = m.bt; W = None
        if to:
            if not hasattr(m, 'feel'): m.feel = feel([x['t'] for v in m.v.values() for x in v])
            W = WARP.get((m.feel, to))
        self.v = {}; self.dr = {}
        if not hasattr(m, 'bars'):
            m.bars = collections.defaultdict(list); [m.bars[int((x['t'] + 3) // bt)].append((s, x)) for s, v in m.v.items() for x in v]
        for k in range(n):
            a = b + k
            if a >= m.nb: a = a % m.nb if m.loop is None or m.nb - m.loop <= 0 else m.loop + (a - m.loop) % (m.nb - m.loop)
            for s, x in m.bars.get(a, ()): y = dict(x, t=max(0, x['t'] - a * bt) + k * bt, m=x['t'], g=m.game); y['e'] = y['t'] + x['e'] - x['t']; y['t'], y['e'] = warp(y['t'], W), warp(y['e'], W); (self.dr if x['drum'] else self.v).setdefault(s, []).append(y)
        self.fx = {s: self.v.pop(s) for s in [s for s, v in self.v.items() if all(x['h'][:6] in FX for x in v)]}
        for s, v in self.v.items(): self.v[s] = [x for x in v if x['h'][:6] not in FX]
        self.med = {s: float(np.median([x['key'] for x in v])) for s, v in self.v.items()}; lo = min(self.med.values(), default=0); self.low = lo
        self.sc = {s: self.leads(s) for s in self.v}; self.sc = {s: x + (.45 * (m.usual or {}).get(s, 0) if lead is None else 0) for s, x in self.sc.items()}; best = max(self.sc, key=self.sc.get, default=None); self.lead = lead if lead is not None else best if best is not None and self.sc[best] > .6 else None; self.job = {}
        for s in self.v:
            if s != self.lead: self.job[s] = self.jobof(s, lo)

    def leads(self, s):
        """how much voice s sounds like the tune"""
        v = [x for x in self.v[s] if not self.soft(s, x)]
        if len(v) < 2: return -1.
        p = np.array([x['key'] for x in v]); t = np.array([x['t'] for x in v]); gap = np.diff(t); L = np.mean([x['lev'] for x in v]); g = gap[gap > 0]; kinds = len(set((p % 12).tolist())); q = 1.5 * L + .6 * min(1, max(0, (np.median(p) - 50) / 20)) - max(0, np.median(p) - 92) * .05
        q += .4 * np.mean(np.abs(np.diff(p)) <= 4) + .5 * min(1, kinds / 5) - 1.6 * max(0, np.mean(np.diff(p) == 0) - .3) + .35 * min(1, len(set(np.round(g / 6).tolist())) / 4)
        pan = np.median([abs((x['n']['pan'] if isinstance(x['n']['pan'], int) else x['snd']['rec'][5]) - 20) for x in v]); q -= .03 * min(10, max(0, pan - 2))      # the tune sits in the middle more often than not
        if np.median(p) < 52 and np.median(p) <= min(self.med.values()) + 1: q -= 2.
        if len(g) and np.median(g) <= 26 and np.std(g) < 4 and len(v) >= 8 * self.n: q -= .8                # an even run: a figure
        if len(v) < 1.5 * self.n: q -= .5
        return q
    def soft(self, s, x):
        """an echo note inside the voice itself: much softer than the voice's usual level"""
        u = self.__dict__.setdefault('use', {})
        if s not in u: c = collections.Counter(); [c.update({round(y['lev'] * 20): min(96, y['e'] - y['t'])}) for y in self.v[s]]; u[s] = max((l for l in c if c[l] >= .18 * sum(c.values())), default=max(c)) / 20
        return x['lev'] <= u[s] - SOFT - .025

    def jobof(self, s, low):
        A = self.v[s]; n = len(A)
        if self.lead is not None:
            L = self.v[self.lead]; on = {}; [on.setdefault(round(x['t'] / 3), x) for x in L]; near = lambda t: next((on[q] for q in (round(t / 3), round(t / 3) - 1, round(t / 3) + 1) if q in on), None)
            hit = [(x, near(x['t'])) for x in A]; same = [(x, y) for x, y in hit if y]; ts = [x['t'] for x in L]; un = [(x, y) for x, y in same if (x['key'] - y['key']) % 12 == 0]
            if len(un) >= .7 * n and n >= 2: return 'double', int(np.median([x['key'] - y['key'] for x, y in un]))
            c = collections.Counter()
            for x in A:
                for k in range(bisect.bisect_left(ts, x['t'] - 100), bisect.bisect_left(ts, x['t'] - 4)):
                    if (L[k]['key'] - x['key']) % 12 == 0: c[int(round((x['t'] - L[k]['t']) / 2)) * 2] += 1
            if c and n >= 4:
                d, h = c.most_common(1)[0]
                if h >= .66 * n and len({x['key'] for x in L}) >= 3 and self.med[s] > 50 and np.median([x['lev'] for x in A]) <= np.median([x['lev'] for x in L]) + .04: return 'echo', d
            iv = np.array([x['key'] - y['key'] for x, y in same])
            if len(same) >= .72 * n and len(same) >= .6 * sum(not self.soft(self.lead, x) for x in L) and n >= 3 and self.med[s] > 48 and np.std(iv) <= 2.6 and np.mean(np.diff([y['key'] for _, y in same]) == 0) < .6: return 'par', int(np.clip(np.median(iv), -16, 16))
        p = np.array([x['key'] for x in A]); g = np.diff([x['t'] for x in A]); ln = np.array([x['e'] - x['t'] for x in A])
        if self.med[s] <= low + .5 and self.med[s] < 56: return 'bass', 0
        if n >= 5 * self.n and len(set(p.tolist())) >= 3 and np.median(g) <= 25 and np.mean(np.diff(p) == 0) < .4: return 'arp', 0
        if np.median(ln) >= 84: return 'pad', 0
        return ('stab', 0) if n > 1 and np.mean(np.diff(p) == 0) >= .4 else ('own', 0)
    def text(self): return ' '.join('%d%s' % (s, '=LEAD' if s == self.lead else ':%s%s' % (j[0], '%+d' % j[1] if j[1] else '')) for s, j in sorted({**self.job, **({self.lead: ('', 0)} if self.lead is not None else {})}.items())) + ' dr ' + ' '.join('%d:%d' % (s, len(v) / self.n) for s, v in sorted(self.dr.items()))


# sounds that are always played at one or two keys and are no instruments (ball, crowd, effects): left out of the arrangements
FX = set('08c159 881acd ad33aa 192d89 832f1f 4d48ee a1d26e ce0256 dabcf3 426842 25d2cb 5d3617 24e6b1 768972 573016 8be9cd ea6c78 bd7724'.split())


class Arr(N.Arr):
    """r: ppk.Read; sp: dict(sec=[dict(b0, b1 (bars, 0-based, b1 not included), m=Model, mb=bar of the model, tune, second, more, bass='model' or a part)])"""
    def __init__(self, r, sp):
        self.r, self.sp = r, sp; s = r.s; self.bt, self.beats = r.bt, r.beats; self.nb = r.nb; self.lead = r.lead; self.lb = None if s.loop is None else int(round((s.ls - r.lead) / r.bt)); self.out = {v: [] for v in range(8)}; self.q = 3600 / (s.rate() * 60 / 24)
        self.names = {chr(65 + i): p for i, p in enumerate(sorted(r.P, key=lambda p: -np.median([x['key'] for x in r.P[p]])))}; n = self.nb * self.beats; self.H = np.zeros((n + 4, 12))
        for v in r.P.values():
            for x in v:
                w = (x['vel'] * x['vol']) ** .5
                for b in range(max(0, int(x['t'] // 48)), min(n, int((x['e'] - 1) // 48) + 1)): self.H[b, x['key'] % 12] += w * max(0, min(x['e'], b * 48 + 48) - max(x['t'], b * 48)) / 48
        self.log = []; self.feel = feel([x['t'] for v in list(r.P.values()) + [r.D] for x in v])
    def ch(self, beat):
        n = len(self.r.ch); beat = int(beat)
        if beat >= n: beat = (self.lb or 0) * self.beats + beat - n if self.lb is not None else n - 1
        return self.r.ch[max(0, min(n - 1, beat))]
    def line(self, k, b0, b1, up=True):
        v = self.r.P[self.names[k] if k in self.names else k]; lo = b0 * self.bt - (4 if b0 else 999); T = top(v) if up else [dict(x, key=x['key']) for x in low(v)]
        return [dict(x) for x in T if lo <= x['t'] < b1 * self.bt - 4]
    def pedal(self, beat):
        c = self.ch(beat); b = int(beat)
        while b > 0 and b % self.beats and self.ch(b - 1)[:2] == c[:2]: b -= 1
        return self.ch(b)[2] == c[2]

    def figure(self, B, s, sec, job):
        """a voice of the model with a figure of its own -> the same figure on the Pocket song's chords"""
        m = B.m; o = []; prev = None; t0 = sec['b0'] * self.bt; end = sec['b1'] * self.bt; bass = job == 'bass'; V = B.v[s]
        for i, x in enumerate(V):
            a = t0 + x['t']; e = a + x['e'] - x['t']
            if a >= end: break
            tm = x['m']; cm = m.chord(tm + 1); beat = (a + 2) // 48; nx = m.chord(min(tm + 49, len(m.ch) * 48 - 1)); off = tm % 48
            if (x['key'] - cm[0]) % 12 not in M.KINDS[cm[1]] and 20 <= off and x['e'] - x['t'] > 48 - off + 4 and (x['key'] - nx[0]) % 12 in M.KINDS[nx[1]]: cm = nx; beat += 1       # ahead of the chord it belongs to
            cd = self.ch(beat)
            if bass and cd[2] is not None and cd[2] != cd[0] and (x['key'] - cm[0]) % 12 == 0 and self.pedal(beat): k = cd[2]
            else: k = self.carry(x['key'], cm, cd, m.scale, bass)
            k = self.place(k, x['key'], prev); prev = (x['key'], k); segs = [[a, e, k]]
            for b in range(int(beat) + 1, int(-(-e // 48))):                        # a held note over a change of chord
                c1 = self.ch(b)
                if c1[:2] == cd[:2] or b * 48 - a < 10 or e - b * 48 < 6: continue
                cd = c1
                if (segs[-1][2] - c1[0]) % 12 in M.KINDS[c1[1]] and not bass: continue
                k = self.place(self.carry(x['key'], cm, c1, m.scale, bass), x['key'], prev)
                if k != segs[-1][2]: segs[-1][1] = b * 48; segs.append([b * 48, e, k]); prev = (x['key'], k)
            for j, (a1, e1, k) in enumerate(segs):
                if a1 >= end: break
                if not bass: k = self.fits(k, a1, e1)
                o.append(dict(t=a1, e=e1, key=k, src=x, sl=j == len(segs) - 1 and len(segs) == 1))
        return o

    def wear(self, v, B, s, up=0, soft=False, vol=True, home=None):
        """Pocket notes -> the settings, octave and habits of the model's voice s"""
        S = [x for x in (B.v.get(s) or []) if not B.soft(s, x)] or [dict(x, g=B.m.game, m=x['t']) for x in B.m.v.get(s) or [] if not x['drum'] and x['h'][:6] not in FX] or home or []
        if not v or not S: return []
        c = collections.Counter(); [c.update({snd(x): min(96, x['e'] - x['t'])}) for x in S]; w = c.most_common(1)[0][0]; S = [x for x in S if snd(x) == w]; med = np.median([x['key'] for x in S]); lo, hi = min(x['key'] for x in S), max(x['key'] for x in S); cap = int(S[0]['true'] - S[0]['n']['pitch'] - S[0]['snd']['tune'] + PITCH + TOP)
        mk = np.median([x['key'] for x in v]); mx = max(x['key'] for x in v); mn = min(x['key'] for x in v); sh = min(range(-60, 61, 12), key=lambda d: abs(mk + d - med) + .8 * max(0, mx + d - hi - 5) + .8 * max(0, lo - 7 - mn - d) + .22 * abs(d) + (.1 if d < 0 else 0) + 40 * (mx + d > cap)) + 12 * up; o = []; q = self.q; ms = B.m.fq * 60 / 48
        gv = np.mean([x['vel'] * x['vol'] for x in v]) if 'vel' in v[0] else 0
        for i, x in enumerate(v):
            ln = (x['e'] - x['t']) * q / 48; src = min(S, key=lambda y: (abs(np.log(max(.5, (y['e'] - y['t']) * ms) / max(ln, .5))) + .04 * abs(y['key'] - x['key'] - sh) + .5 * (y['lev'] < .6 * B.use.get(s, 0) if s in getattr(B, 'use', {}) else 0))); dl = 0
            if gv and vol: dl = int(np.clip(round(18 * np.log2(max(.05, x['vel'] * x['vol'] / gv))), -12, 4))
            o.append(dict(t=x['t'], e=x['e'], key=x['key'] + sh, src=src, dl=dl, ds=1))
        # echoes inside the voice, where the model has them
        E = [x for x in (B.v.get(s) or []) if B.soft(s, x)]
        if len(E) >= .15 * len(B.v.get(s) or [1]) and not soft:
            L = sorted((x for x in B.v[s] if not B.soft(s, x)), key=lambda x: x['t']); d = collections.Counter(int(round((y['t'] - x['t']) / 6)) * 6 for y in E for x in L if 6 <= y['t'] - x['t'] <= 120 and x['key'] == y['key'])
            if d:
                d = d.most_common(1)[0][0]; new = []
                for a, b in zip(o, o[1:] + [dict(t=o[-1]['e'] + 96)]):
                    if b['t'] - a['e'] >= 10 or b['t'] - a['t'] > d + 10: t = max(a['e'], a['t'] + d) if a['e'] - a['t'] < d + 6 else a['e']; e = min(b['t'], t + min(48, a['e'] - a['t'])); new += [dict(a, t=t, e=e, src=min(E, key=lambda y: abs(y['e'] - y['t'] - (e - t))), dl=0)] if e - t >= 6 else []
                o = sorted(o + new, key=lambda x: x['t'])
        return o

    def section(self, sec):
        bt = self.bt; B = Block(sec['m'], sec['mb'], sec['b1'] - sec['b0'], sec.get('lead'), self.sp.get('feel') or self.feel); self.first = getattr(self, 'first', B); t0, t1 = sec['b0'] * bt, sec['b1'] * bt; V = {}
        if self.sp.get('direct'): return self.plain(sec, B)
        self.blocks = getattr(self, 'blocks', []) + [(t0, t1, B)]
        tune = sec.get('tune'); T = self.line(tune, sec['b0'], sec['b1']) if tune else []; ld = B.lead; used = set()
        if tune and ld is None: c = self.leadsof(sec['m']); ld = max(c, key=c.get); B.job.pop(ld, None)
        two = self.line(sec['second'], sec['b0'], sec['b1']) if sec.get('second') else []
        if ld is not None and T: V[ld] = self.wear(T, B, ld, sec.get('up', 0))
        base = {round(x['t']): x['key'] for x in V.get(ld, [])}; rest = list(B.job); par = two and T and np.mean([any(abs(x['t'] - y['t']) < 5 for y in T) for x in two]) > .7
        # the Pocket song's second line goes to the voice best suited for it: a parallel one, then a free line, then the echo of the tune; a third one only takes a voice that would repeat the tune, or a free one
        jobs = ('own', 'par', 'echo', 'double', 'pad', 'stab'); drums = set(B.dr)
        for i, w in enumerate([two if not par else []] + [self.line(k, sec['b0'], sec['b1']) for k in sec.get('more') or ()]):
            if not w: continue
            c = sorted((s for s in rest if s not in used and s not in drums and B.job[s][0] in (jobs if i == 0 and w is two else jobs[1:4])), key=lambda s: (jobs.index(B.job[s][0]), -B.med[s])); free = [s for s in range(8) if s not in B.v and s not in V and s not in drums]
            if i == 0 and w is two and free and len(B.job) >= 1:                                          # a voice of its own beside everything the model plays, dressed like the model's most melodic other voice
                z = max((s for s in B.job if B.job[s][0] != 'bass'), key=lambda s: B.sc.get(s, -9), default=None)
                if z is not None: h = [x for x in B.v[z] if not B.soft(z, x)]; V[free[0]] = [dict(x, dl=x['dl'] - 4) for x in self.wear(w, B, free[0], soft=True, home=h)]; used.add(free[0]); continue
            if c: V[c[0]] = self.wear(w, B, c[0]); used.add(c[0])
            elif free and ld is not None and B.v.get(ld): V[free[0]] = [dict(x, dl=x['dl'] - 10) for x in self.wear(w, B, free[0], soft=True, home=B.v[ld])]; used.add(free[0])
        for s in rest:
            if s in used: continue
            j, d = B.job[s]
            if j in ('echo', 'double', 'par') and not T: continue
            if j == 'echo': w = self.wear([dict(x, t=x['t'] + d, e=x['e'] + d) for x in T], B, s, vol=False, soft=True); V[s] = [x for x in w if x['t'] < t1]
            elif j == 'double': V[s] = self.wear(T, B, s, vol=False)
            elif j == 'par': V[s] = self.wear(self.below([dict(x, key=base.get(round(x['t']), x['key'])) for x in T], d, two if par else None), B, s, vol=False)
            elif j == 'bass' and sec.get('bass', 'model') != 'model': V[s] = self.wear(self.line(sec['bass'], sec['b0'], sec['b1'], False), B, s, vol=False)
            else: V[s] = self.figure(B, s, sec, j)
        for s, v in B.dr.items():
            D = [dict(t=t0 + x['t'], e=min(t1, t0 + x['e']), key=x['key'], src=x, drum=1) for x in v if t0 + x['t'] < t1]
            if s in V:                                                              # drums and notes in one voice: the drum keeps its place, the note gives way
                on = sorted(x['t'] for x in D); k = []
                for x in cut(V[s]):
                    i = bisect.bisect_left(on, x['t'] - 1)
                    if i < len(on) and on[i] < x['t'] + 2: continue
                    if i < len(on): x = dict(x, e=min(x['e'], on[i]))
                    k.append(x)
                V[s] = k + D
            else: V[s] = D
        for s in list(V):
            v = [x for x in cut(V[s])]
            for x in v:
                if x['e'] > t1 and s != ld and not x.get('ds'): x['e'] = t1
            for x in v: x['sec'] = len(self.log)
            self.out[s] += v
        self.log.append('%3d-%-3d %-34s bar %3d  tune %s second %s%s | %s' % (sec['b0'] + 1, sec['b1'], B.m.name()[:34], sec['mb'] + 1, sec.get('tune') or '-', sec.get('second') or '-', ''.join(sec.get('more') or ()), B.text()))
    def leadsof(self, m):
        if not hasattr(m, 'lcount'):
            c = collections.Counter(); [c.update({k.lead: 1}) for k in (Block(m, b, 4) for b in range(0, m.nb, 4)) if k.lead is not None]
            if not c: P = {s: [x['key'] for x in v if not x['drum']] for s, v in m.v.items()}; c[max((s for s in P if P[s]), key=lambda s: np.median(P[s]), default=0)] = 1
            m.lcount = c
        return m.lcount

    def kit(self):
        """models from several games: the drums of all of them are played on the kit of the one with the most bars. -> f(note of a model) = the note whose sound is used"""
        c = collections.Counter()
        for x in self.sp['sec']: c[x['m'].game] += x['b1'] - x['b0']
        home = c.most_common(1)[0][0]; self.home = home
        if len(c) < 2: return lambda x: x
        use = {}; cnt = collections.Counter()
        for m in {id(q['m']): q['m'] for q in self.sp['sec'] if q['m'].game == home}.values():
            for v in m.v.values():
                for x in v:
                    if x['drum']: k = dkey(x); use.setdefault(k, x); cnt[k] += 1
        like = {'K': 'KT', 'T': 'TK', 'S': 'SP', 'P': 'PS', 'H': 'H', 'C': 'C'}; memo = {}
        def f(x):
            if x['g'] == home: return x
            k = dkey(x)
            if k not in memo:
                b = max(((sound.alike(x['hit'], y['hit']) + .1 * (y['drum'] == x['drum']) + .05 * min(1, cnt[q] / 16), q) for q, y in use.items() if y['drum'] in like[x['drum']]), default=(0, None)); memo[k] = use[b[1]] if b[0] >= .5 else None
            y = memo[k]; return x if y is None else dict(x, h=y['h'], snd=y['snd'], hit=y['hit'], n=dict(x['n'], pitch=y['n']['pitch'], env=y['n']['env'], slide=None))
        return f

    def events(self):
        """-> {voice: [note]}, loop tick, end tick, [(tick, tempo value)], in driver ticks"""
        for sec in self.sp['sec']: self.section(sec)
        self.opening(); self.pickup(); self.breaks(); self.close(); kit = self.kit(); self.moved = self.rub(); F = lambda t: int(round((t + self.lead) / 2)); looped = self.lb is not None; end = (self.r.s.end - self.late()) // 2 if looped else F(self.nb * self.bt); loop = int(round((self.r.s.ls - self.late()) / 2)) if looped else None; E = {}
        for s, v in self.out.items():
            v = cut(v); o = []
            for i, x in enumerate(v):
                src = x['src']; a, b = F(x['t']), F(x['e']) if looped else min(F(x['e']), end)
                if min(b, end) - a < 1 or a < 0: continue
                if x.get('drum'): src = kit(src)
                o.append(self.note(x, src, a, b))
            E[s] = o
        tp = [(max(0, t // 2), int(round(v * 256 / 125))) for t, v in self.r.s.tempo]; d = {}; [d.__setitem__(t, v) for t, v in tp if t < end]; tp = sorted(d.items())
        if not tp or tp[0][0] > 0: tp = [(0, tp[0][1] if tp else 100)] + tp
        return self.seam(E, loop, end, tp) if looped else (E, loop, end, tp)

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

    def strike(self, D, B, stop):
        """drum hits of the Pocket song, each on the model's most similar drum, in the voice that plays it there (or a free one)"""
        m = B.m; C = collections.defaultdict(list); like = {'K': 'KTP', 'T': 'TKSP', 'S': 'SPT', 'P': 'PSHT', 'H': 'HPCS', 'C': 'CHS'}; z = np.median([x['vel'] * x['vol'] for x in self.r.D])
        for w, src in [(2., [(s, x) for s, v in B.dr.items() for x in v]), (1., [(s, dict(x, g=m.game, m=x['t'])) for s, v in m.v.items() for x in v if x['drum']])]:
            for s, x in src: C[x['drum']].append((w, s, x))
        pick = {}
        for k in {x['k'] for x in D}:
            for q in like[k]:
                if C.get(q): w = max(c[0] for c in C[q]); n = collections.Counter((c[1], dkey(c[2])) for c in C[q] if c[0] == w).most_common(1)[0][0]; pick[k] = max(((c[1], c[2]) for c in C[q] if c[0] == w and (c[1], dkey(c[2])) == n), key=lambda c: c[1]['lev']); break
        on = {}; ts = sorted({x['t'] for x in D})
        for x in sorted(D, key=lambda x: 'SCTKPH'.index(x['k'])):
            if x['k'] not in pick: continue
            s, src = pick[x['k']]; t = x['t']; full = lambda q: any(abs(t - y) < 3 for y in on.get(q, ())) or any(y['t'] <= t + 3 and y['e'] > t and not y.get('hit') for y in self.out[q])
            if full(s): s = next((q for q in (*B.dr, *range(8)) if not full(q)), None)
            if s is None: continue
            on.setdefault(s, []).append(t); self.out[s].append(dict(t=t, e=min(stop, t + (96 if x['k'] == 'C' else 24)) if t < stop - 6 else stop, key=src['key'], src=src, drum=1, hit=1, dl=int(np.clip(round(12.5 * np.log2(max(.05, x['vel'] * x['vol'] / z))), -12, 4))))
        for s in on:
            v = self.out[s] = sorted(self.out[s], key=lambda x: x['t'])
            for x, y in zip(v, v[1:]): x['e'] = min(x['e'], max(x['t'] + 2, y['t']))

    def opening(self):
        """a drum fill of up to five beats before the first pitched note: the Pocket song's own fill, on the model's kit"""
        if self.sp.get('direct') or not self.r.P: return
        a = -self.lead; b = min(x['t'] for v in self.r.P.values() for x in v); D = [x for x in self.r.D if max(a, 0) - 3 <= x['t'] < b - 3]; self.fill = None
        if b < 12 or not 18 <= b - a <= 1.3 * self.bt or len(D) < 2: return
        for v in self.out.values():
            v[:] = [x for x in v if x['e'] > b + 12 and x['t'] > b - 30 and not x.get('drum') or x['t'] >= b - 5]
            for x in v: x['t'] = max(x['t'], b)
        self.strike(D, self.first, b); self.fill = (a, b, len(D))

    def pickup(self):
        """what the Pocket song plays before its first bar line: its drums on the model's kit, its bass on the model's bass"""
        B = self.first
        if self.sp.get('direct'): return
        D = [x for x in self.r.D if x['t'] < -3]; L = [x for x in self.line(self.r.bass, 0, 1, False) if x['t'] < -3] if self.r.bass else []
        if L:
            s = next((s for s, j in B.job.items() if j[0] == 'bass'), None)
            if s is not None and not any(x['t'] < -3 for x in self.out[s]): self.out[s] = [dict(x, e=min(x['e'], 0)) for x in self.wear(L, B, s)] + self.out[s]
        if D: self.strike(D, B, 0)

    def plain(self, sec, B):
        """a sting, a drum solo or a single line: every part as the Pocket song has it, in the voices, sounds and settings of the model"""
        t1 = sec['b1'] * self.bt; free = list(range(8)); jobs = dict(B.job); med = B.med; done = []; P = self.r.P; lo = self.r.bass; nt = lambda k: {(round(x['t'] / 6), x['key'] % 12) for x in P[k]}; order = [k for k in (self.names.get(sec.get('tune')), lo) if k] ; order += sorted((k for k in P if k not in order), key=lambda k: -np.mean([x['vel'] * x['vol'] for x in P[k]]) * min(1, len(P[k]) / 4)); drums = [x for x in self.r.D if sec['b0'] * self.bt - (4 if sec['b0'] else 999) <= x['t'] < t1 - 4]; most = 8 - min(3, max([sum(1 for y in drums if abs(y['t'] - x['t']) < 3) for x in drums], default=0))
        for k in order:
            L = self.line(k, sec['b0'], sec['b1'], k != lo); n = nt(k)
            if not L or len(done) >= most or any(len(n & q) > .8 * len(n) for q in done): continue
            m = np.median([x['key'] for x in L]); c = [s for s in B.v if s in free]; src = B.lead if k == order[0] and B.lead in c else next((s for s in c if jobs.get(s, ('', 0))[0] == 'bass'), None) if k == lo else None
            if src is None: src = min((s for s in c if k == lo or jobs.get(s, ('', 0))[0] != 'bass'), key=lambda s: abs(med[s] - m), default=None)
            if src is not None: s = src; home = None
            else:
                z = min((q for q in B.v if jobs.get(q, ('', 0))[0] != 'bass' or len(B.v) == 1), key=lambda q: abs(med[q] - m), default=None)
                if z is None: continue
                s = free[-1]; home = [x for x in B.v[z] if not B.soft(z, x)]
            v = self.wear(L, B, s, soft=True, home=home)
            if v: free.remove(s); done.append(n); self.out[s] += v
        for s in self.out:
            for x in self.out[s]: x['sec'] = len(self.log)
        if drums: self.strike(drums, B, t1)
        self.log.append('%3d-%-3d %-34s bar %3d  plain: %d parts, %d hits' % (sec['b0'] + 1, sec['b1'], B.m.name()[:34], sec['mb'] + 1, len(done), len(drums)))

    def breaks(self):
        """where the whole Pocket song stops for a beat or longer, everything stops"""
        n = self.nb * self.beats * 4; on = np.zeros(n + 1, bool); self.stops = []
        for v in self.r.P.values():
            for x in v: on[max(0, int((x['t'] + 2) // 12)):max(0, int(-(-(x['e'] - 2) // 12)))] = True
        for x in self.r.D: on[max(0, min(n, int((x['t'] + 2) // 12)))] = True; on[max(0, min(n, int((x['t'] + 2) // 12) + 1))] = True
        q = 0
        while q < n:
            if on[q]: q += 1; continue
            z = q
            while z < n and not on[z]: z += 1
            if z - q >= 4 and (self.r.s.loop is not None or z < n) and q: self.stops.append((q * 12, z * 12))
            q = z
        on = np.zeros(n + 1, bool); q = 0; solo = []
        for v in self.r.P.values():
            for x in v: on[max(0, int((x['t'] + 2) // 12)):max(0, int(-(-(x['e'] - 2) // 12)))] = True
        while q < n:                                                              # a bar or more of drums alone stays one
            if on[q]: q += 1; continue
            z = q
            while z < n and not on[z]: z += 1
            if z - q >= self.beats * 4: solo.append((q * 12, z * 12))
            q = z
        for L, all_ in ((self.stops, True), (solo, False)):
            for a, b in L:
                for v in self.out.values():
                    v[:] = [x for x in v if x.get('ds') or not all_ and x.get('drum') or not a - 3 <= x['t'] < b - 5]
                    for x in v:
                        if x['t'] < a < x['e'] and (all_ or not x.get('drum')): x['e'] = max(x['t'] + 6, a)
        for a, b in solo:                                                         # up to two bars: a solo, hit for hit, on the model's kit
            D = [x for x in self.r.D if a - 3 <= x['t'] < b - 3]; B = next(((i, q[2]) for i, q in enumerate(getattr(self, 'blocks', [])) if q[0] <= a < q[1]), None)
            if B is None or b - a > 2.1 * self.bt or len(D) < 6 or getattr(self, 'fill', None) and a < self.fill[1]: continue
            for v in self.out.values():
                v[:] = [x for x in v if not (x.get('drum') and a - 3 <= x['t'] < b - 3)]
                for x in v:
                    if x['t'] < a < x['e']: x['e'] = a
            old = {id(x) for v in self.out.values() for x in v}; self.strike(D, B[1], b); self.solos = getattr(self, 'solos', []) + [(a, b, len(D))]
            for v in self.out.values():
                for x in v:
                    if id(x) not in old: x['sec'] = B[0]

    def close(self):
        """a song that ends: the last chord of the Pocket song is the last one of every voice, and it rings on"""
        if self.r.s.loop is not None or self.sp.get('direct'): return
        P = self.r.P; c = collections.Counter(); ln = self.sp['sec'][-1]; T = self.names.get(ln.get('tune')); L = [x for v in P.values() for x in v]
        for v in P.values(): c.update({round(x['t'] / 6) for x in v})
        two = max((t * 6 for t, k in c.items() if k >= 2), default=-1); last = max((x['t'] for x in P.get(T, [])), default=-1); tl = max(two, last)
        if tl < 0 or not L: return
        end = self.nb * self.bt; te = min(end, max([x['e'] for x in L if x['t'] >= tl - 6] + [tl + 48])); cd = self.ch(int((tl + 4) // 48)); S = set(M.KINDS[cd[1]]); used = {x['key'] % 12 for v in self.out.values() for x in v if x.get('ds') and x['t'] <= tl + 4 < x['e']}; low = None; self.closed = tl, te
        for s in sorted(self.out, key=lambda s: np.median([x['key'] for x in self.out[s] if not x.get('drum')] or [999])):
            v = self.out[s]; own = [x for x in v if not x.get('ds') and not x.get('drum') and x['t'] <= tl + 4]; busy = any(x.get('ds') and x['e'] > tl - 4 for x in v); v[:] = [x for x in v if x.get('ds') or x['t'] < tl - 5]
            for x in v:
                if not x.get('ds') and x['e'] > tl: x['e'] = tl
            if not own or busy or tl - own[-1]['t'] > 2 * self.bt: continue
            x = own[-1]; k0 = x['key']
            if low is None and k0 < 57: low = s; w = cd[2] if cd[2] is not None else cd[0]; k = min((q for q in range(24, 72) if q % 12 == w), key=lambda q: abs(q - k0))
            else: k = min((q for q in range(max(24, k0 - 9), k0 + 10) if (q - cd[0]) % 12 in S), key=lambda q: abs(q - k0) + 4 * (q % 12 in used), default=k0)
            used.add(k % 12); src = max((y['src'] for y in own if y['src']['h'] == x['src']['h']), key=lambda y: min(96, y['e'] - y['t']) + 20 * y['lev']); v.append(dict(t=tl, e=te, key=k, src=src))
        D = [(s, x['src']) for s, v in self.out.items() for x in v if x.get('drum') and x['t'] > tl - 2 * self.bt]; kinds = collections.defaultdict(list); [kinds[x['drum']].append((x['lev'], s, x)) for s, x in D]; got = set()
        for k in 'CKS':                                                          # the last beat: a cymbal and a kick, each in the voice that plays them
            if k not in kinds or k == 'S' and got: continue
            _, s, x = max(kinds[k], key=lambda q: q[0])
            if s in got or any(y['t'] <= tl < y['e'] and (y.get('ds') or not y.get('drum')) for y in self.out[s]): continue
            got.add(s); self.out[s].append(dict(t=tl, e=te if k == 'C' else min(te, tl + 24), key=x['key'], src=x, drum=1))
        for v in self.out.values(): v.sort(key=lambda x: x['t'])

    def note(self, x, src, a, b):
        n = src['n']; r = src['snd']['rec']; S = dict(h=src['h'], brr=src['snd']['brr'], tune=src['snd']['tune'], adsr=tuple(r[3:5]), pan=r[5], att=r[6]); g = self.sp.get('gain') if self else None; vel = max(1, min(127, n['vel'] + n['lv'] + (g[x.get('sec', 0 if a * 2 < self.bt else -1)] if g else 0))); tv = n['tvol'] if n['tvol'] is not None else 255; o = dict(t=a, e=b, snd=S, vel=vel, tvol=tv, src=src, sec=x.get('sec'))
        if x.get('drum'):
            o.update(drum=True, pitch=n['pitch'], vel=max(1, min(127, vel + x.get('dl', 0)))); e = n['env'] or (None, None); S['adsr'] = tuple(y if z is None else z for z, y in zip(e, S['adsr'])); S['pan'] = n['pan'] if isinstance(n['pan'], int) else S['pan']; sl = n.get('slide')
            if sl: o['slide'] = (sl[0], sl[1], sl[2] - n['raw'] if not n['perc'] else sl[2] - 60, sl[3])
            return o
        k = x['key']; d = k - src['key']; p = n['pitch'] + d; lim = PITCH - src['snd']['tune'] + TOP
        while p > lim or p > 94: p -= 12
        while p < 0: p += 12
        o.update(pitch=p, vel=max(1, min(127, vel + x.get('dl', 0))), pan=n['pan'], env=n['env'], rel=n['rel'], vib=n['vib'], rnd=n['rnd'], port=n['port'], pen=n['pen'], echo=int(n['echo'] == 1 or isinstance(n['echo'], tuple) and bool(n['echo'][1])))
        sl = n.get('slide')
        if sl and not x.get('ds') and x.get('sl') and b - a >= .8 * (src['e'] - src['t']) / 2 and abs(sl[2] - n['raw']) <= 24: o['slide'] = (sl[0], sl[1], sl[2] - n['raw'], sl[3])
        return o


def dkey(x): e = x['n']['env'] or (None, None); return x['h'], int(round(x['n']['pitch'] + x['snd']['tune'])), e

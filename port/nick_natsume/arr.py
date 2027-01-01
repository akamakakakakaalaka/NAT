#!/usr/bin/env python3
"""The arranger: a DS song laid over the bars of songs of the Natsume GBA driver.

Every four bars of the DS song get four bars of a model song. From those bars come, as they are: the drum kit and noise patterns with their sounds, and for every other voice its rhythm, figure, register,
instrument, envelope, echo setting and level. The pitched figures are carried from the model's chords to the DS song's chords, note by note (chord tone to chord tone). The voice that has the tune in the
model gets the DS tune, dressed like the model's lead; voices that echo, double or accompany the model's lead do the same with the DS tune.

  Block(model, bar, n)       what every voice does in n bars of a model song: who leads, who echoes it at which distance, who doubles it, who moves in parallel, who has a figure of its own
  Arr(read, spec, models)    .events() -> {slot: [(start frame, end frame, key, state)]}, loop frame, end frame

Time: ticks, 48 a quarter. Nothing from any game is stored in this file."""
import collections, bisect, re
import numpy as np
import music as M, sound
from ds import top
PSG = (36, 95)


def lev(st): return st['level'] if st is not None else 0
def cut(v):
    """one voice: every note ends where the next one starts"""
    v = sorted(v, key=lambda x: x['t']); o = []
    for x in v:
        if o and x['t'] - o[-1]['t'] < 1: continue
        if o: o[-1]['e'] = min(o[-1]['e'], x['t'])
        o.append(x)
    return o


def feel(v):
    """how the quarter is divided: 's8' swung eighths, 's16' swung sixteenths, 'st' straight. v: start times in ticks"""
    c = collections.Counter(int(round((t % 48) / 4)) % 12 * 4 for t in v); n = max(1, sum(c.values())); st, tr, sw, h = c[12] + c[36], c[16] + c[32], c[16] + c[40], c[24]
    if tr > .12 * n and tr > 1.5 * (st + h) or (c[32] > .1 * n and c[32] > 2 * (c[36] + h)): return 's8'
    return 's16' if sw > .1 * n and sw > 1.8 * st else 'st'
WARP = {('st', 's16'): ((12, 16), (24, 24), (36, 40)), ('s16', 'st'): ((16, 12), (24, 24), (40, 36)), ('st', 's8'): ((12, 16), (24, 32), (36, 40)), ('s8', 'st'): ((16, 12), (32, 24), (40, 36)), ('s16', 's8'): ((16, 16), (24, 32), (40, 40)), ('s8', 's16'): ((16, 16), (32, 24), (40, 40))}
def warp(t, w):
    """a time moved from one division of the quarter to another"""
    if not w: return t
    q = t % 48; a = ((0, 0),) + w + ((48, 48),); i = next(i for i in range(len(a) - 1) if a[i][0] <= q < a[i + 1][0]); (x0, y0), (x1, y1) = a[i], a[i + 1]; return t - q + y0 + (q - x0) * (y1 - y0) / (x1 - x0)


class Block:
    """n bars of a model song from bar b (0-based): notes of each slot with times from the block's start, and the job of each pitched voice"""
    def __init__(self, m, b, n, lead=None, to=None):
        if lead is None and not hasattr(m, 'usual'): m.usual = None; c = collections.Counter(Block(m, a, 4).lead for a in range(0, max(1, m.nb - 3), 4)); c.pop(None, None); m.usual = {k: v / sum(c.values()) for k, v in c.items()}
        self.m, self.b, self.n = m, b, n; bt = m.bt; W = None
        if to:
            if not hasattr(m, 'feel'): m.feel = feel([x['t'] for v in m.v.values() for x in v])
            W = WARP.get((m.feel, to))
        self.v = {}; self.dr = {3: [], 9: []}
        for s, v in m.v.items():
            for x in v:
                for k in range(n):
                    a = (b + k) % m.nb if b + k >= m.nb else b + k
                    if a * bt - 3 <= x['t'] < (a + 1) * bt - 3:
                        y = dict(x, t=max(0, x['t'] - a * bt) + k * bt, m=x['t'], g=m.game); y['e'] = y['t'] + x['e'] - x['t']; y['t'], y['e'] = warp(y['t'], W), warp(y['e'], W); (self.dr[s] if x['drum'] or s == 3 else self.v.setdefault(s, [])).append(y)
        self.v = {s: v for s, v in self.v.items() if v}; self.med = {s: float(np.median([x['key'] for x in v])) for s, v in self.v.items()}; low = min(self.med.values(), default=0)
        self.sc = {s: self.leads(s) for s in self.v}; self.sc = {s: x + (.45 * (m.usual or {}).get(s, 0) if lead is None else 0) for s, x in self.sc.items()}; best = max(self.sc, key=self.sc.get, default=None); self.lead = lead if lead is not None else best if best is not None and self.sc[best] > .6 else None; self.job = {}
        for s in self.v:
            if s != self.lead: self.job[s] = self.jobof(s, low)

    def leads(self, s):
        """how much voice s sounds like the tune"""
        v = [x for x in self.v[s] if not self.soft(s, x)]
        if len(v) < 2: return -1.
        p = np.array([x['key'] for x in v]); t = np.array([x['t'] for x in v]); gap = np.diff(t); L = np.mean([lev(x['st']) if s < 8 else 15 if lev(x['st']) > 7 else 12 for x in v]) / 15; g = gap[gap > 0]; kinds = len(set((p % 12).tolist())); q = 1.1 * L * (1.25 if s in (8, 9) else 1.); q += .6 * min(1, max(0, (np.median(p) - 50) / 20)) - max(0, np.median(p) - 90) * .05
        q += .4 * np.mean(np.abs(np.diff(p)) <= 4) + .5 * min(1, kinds / 5) - 1.6 * max(0, np.mean(np.diff(p) == 0) - .3) + .35 * min(1, len(set(np.round(g / 6).tolist())) / 4)
        if np.median(p) < 52 and np.median(p) <= min(self.med.values()) + 1: q -= 2.
        if len(g) and np.median(g) <= 26 and np.std(g) < 4 and len(v) >= 8 * self.n: q -= .8                # an even run: a figure
        if len(v) < 1.5 * self.n: q -= .5
        return q
    def soft(self, s, x):
        """an echo note inside the voice itself: much softer than the voice's usual level"""
        u = self.__dict__.setdefault('use', {})
        if s not in u: c = collections.Counter(); [c.update({lev(y['st']): min(96, y['e'] - y['t'])}) for y in self.v[s]]; top = max(c); u[s] = max((l for l in c if c[l] >= .18 * sum(c.values())), default=top)
        return lev(x['st']) <= u[s] - 3

    def jobof(self, s, low):
        A = self.v[s]; n = len(A)
        if self.lead is not None:
            L = self.v[self.lead]; on = {}; [on.setdefault(round(x['t'] / 3), x) for x in L]; near = lambda t: next((on[q] for q in (round(t / 3), round(t / 3) - 1, round(t / 3) + 1) if q in on), None)
            hit = [(x, near(x['t'])) for x in A]; same = [(x, y) for x, y in hit if y]; ts = [x['t'] for x in L]
            un = [(x, y) for x, y in same if (x['key'] - y['key']) % 12 == 0]
            if len(un) >= .7 * n and n >= 2: return 'double', int(np.median([x['key'] - y['key'] for x, y in un]))
            c = collections.Counter()
            for x in A:
                for k in range(bisect.bisect_left(ts, x['t'] - 100), bisect.bisect_left(ts, x['t'] - 4)):
                    if (L[k]['key'] - x['key']) % 12 == 0: c[int(round((x['t'] - L[k]['t']) / 3)) * 3] += 1
            if c and n >= 4:
                d, h = c.most_common(1)[0]
                if h >= .66 * n and len({x['key'] for x in L}) >= 3 and self.med[s] > 50 and lev(A[n // 2]['st']) <= lev(L[len(L) // 2]['st']) + (8 if self.lead in (8, 9) else 0): return 'echo', d
            iv = np.array([x['key'] - y['key'] for x, y in same])
            if len(same) >= .72 * n and len(same) >= .6 * sum(not self.soft(self.lead, x) for x in L) and n >= 3 and self.med[s] > 48 and np.std(iv) <= 2.6 and np.mean(np.diff([y['key'] for _, y in same]) == 0) < .6: return 'par', int(np.clip(np.median(iv), -16, 16))
        p = np.array([x['key'] for x in A]); g = np.diff([x['t'] for x in A]); ln = np.array([x['e'] - x['t'] for x in A])
        if self.med[s] <= low + .5 and self.med[s] < 56: return 'bass', 0
        if n >= 5 * self.n and len(set(p.tolist())) >= 3 and np.median(g) <= 25 and np.mean(np.diff(p) == 0) < .4: return 'arp', 0
        if np.median(ln) >= 84: return 'pad', 0
        return ('stab', 0) if n > 1 and np.mean(np.diff(p) == 0) >= .4 else ('own', 0)

    def text(self): return ' '.join('%d%s' % (s, '=LEAD' if s == self.lead else ':%s%s' % (j[0], '%+d' % j[1] if j[1] else '')) for s, j in sorted({**self.job, **({self.lead: ('', 0)} if self.lead is not None else {})}.items())) + ' dr%d/%d' % (len(self.dr[9]) / self.n, len(self.dr[3]) / self.n)


class Arr:
    """r: ds.Read; sp: dict(q=frames a quarter, sec=[dict(b0, b1 (bars of the DS song, 0-based, b1 not included), m=Model, mb=bar of the model, tune, second, bass='model' or a part, put={slot: part}, mute=(slots), lead=slot, up=octaves)])"""
    def __init__(self, r, sp):
        self.r, self.sp, self.q = r, sp, sp['q']; self.nb = r.nb; s = r.s; self.lead = r.lead; self.lb = None if s.loop is None else int(round((s.ls - r.lead) / 192)); self.out = {s: [] for s in (0, 1, 2, 3, 8, 9)}; self.names = {chr(65 + i): p for i, p in enumerate(sorted(r.P, key=lambda p: -np.median([x['key'] for x in r.P[p]])))}
        n = self.nb * 4; self.H = np.zeros((n + 4, 12))
        for v in r.P.values():
            for x in v:
                w = (x['vel'] * x['vol']) ** .5
                for b in range(max(0, int(x['t'] // 48)), min(n, int((x['e'] - 1) // 48) + 1)): self.H[b, x['key'] % 12] += w * max(0, min(x['e'], b * 48 + 48) - max(x['t'], b * 48)) / 48
        self.log = []; self.feel = feel([x['t'] for v in list(r.P.values()) + [r.D] for x in v])

    # ---- the DS side
    def ch(self, beat):
        n = len(self.r.ch); beat = int(beat)
        if beat >= n: beat = (self.lb or 0) * 4 + beat - n if self.lb is not None else n - 1
        return self.r.ch[max(0, min(n - 1, beat))]
    def sup(self, a, b):
        """weight of the pitch classes sounding in the DS between two ticks"""
        i, j = max(0, int(a // 48)), max(1, int(-(-b // 48))); return self.H[i:max(i + 1, min(j, i + 8))].sum(0)
    def line(self, k, b0, b1, up=True):
        """a part's upper line in bars b0..b1"""
        v = self.r.P[self.names[k] if isinstance(k, str) else k]; lo = b0 * 192 - (4 if b0 else 999); T = top(v) if up else [dict(x, key=x['key']) for x in low(v)]
        return [dict(x) for x in T if lo <= x['t'] < b1 * 192 - 4]

    # ---- a pitch of the model on the DS song's chord
    def carry(self, key, cm, cd, sm, bass=False):
        """key in chord cm -> the pitch with the same job in chord cd, within an octave (the caller chooses the octave)"""
        rm, km = cm[0], M.KINDS[cm[1]]; rd, kd = cd[0], M.KINDS[cd[1]]; iv = (key - rm) % 12; job = lambda i, k: ('1' if i == 0 else '3' if i in (2, 3, 4, 5) else '5' if i in (6, 7, 8) else '7'); D = {job(i, 0): i for i in kd}
        if iv in km:
            j = job(iv, 0); to = D.get(j, None)
            if to is None: to = {'3': D.get('5', 0), '7': 0, '5': 0}.get(j, 0)
            return rd + to
        # between chord tones: the same distance from the chord tone below, on the DS song's scale when the note was on the model's
        lo = max((i for i in km if i <= iv), default=0); base = D.get(job(lo, 0), 0); t = rd + base + iv - lo
        if key % 12 in sm:
            sc = self.r.scale | {(rd + i) % 12 for i in kd}
            if t % 12 not in sc: t = next((t + d for d in (-1, 1) if (t + d) % 12 in sc and (t + d - rd) % 12 != base % 12), t)
        return t

    def figure(self, B, s, sec, job):
        """a voice of the model with a figure of its own -> the same figure on the DS song's chords"""
        m = B.m; o = []; prev = None; t0 = sec['b0'] * 192; end = sec['b1'] * 192; bass = job == 'bass'; V = [x for x in B.v[s]]
        for i, x in enumerate(V):
            a = t0 + x['t'] * 192 // m.bt if m.bt != 192 else t0 + x['t']; e = a + x['e'] - x['t']
            if a >= end: break
            tm = x['m']; cm = m.chord(tm + 1); beat = (a + 2) // 48; nx = m.chord(min(tm + 49, len(m.ch) * 48 - 1)); off = tm % 48
            if (x['key'] - cm[0]) % 12 not in M.KINDS[cm[1]] and 20 <= off and x['e'] - x['t'] > 48 - off + 4 and (x['key'] - nx[0]) % 12 in M.KINDS[nx[1]]: cm = nx; beat += 1       # ahead of the chord it belongs to
            cd = self.ch(beat); nk = V[i + 1]['key'] if i + 1 < len(V) else None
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
                o.append(dict(t=a1, e=e1, key=k, src=x, grace=(k + x['grace'] - x['key']) if x['grace'] is not None and j == 0 else None))
        return o
    def pedal(self, beat):
        """the DS bass really stands on another note than the root here: at the start of the chord"""
        c = self.ch(beat); b = int(beat)
        while b > 0 and b % 4 and self.ch(b - 1)[:2] == c[:2]: b -= 1
        return self.ch(b)[2] == c[2]
    def place(self, k, key, prev):
        """the octave of pitch class k near the model's note that keeps the shape of the line"""
        c = [k % 12 + 12 * i for i in range(1, 9)]; return min(c, key=lambda v: .5 * abs(v - key) + (.7 * abs(v - prev[1] - (key - prev[0])) if prev else 0) + (.2 if v > key else 0))
    def fits(self, k, a, e):
        """a note that rubs against what the DS really plays there moves to the nearest pitch that sounds"""
        h = self.sup(a, max(e, a + 24)); w = h.sum()
        if w <= 0 or h[k % 12] >= .04 * w or max(h[(k + 1) % 12], h[(k - 1) % 12]) < .1 * w: return k
        cd = self.ch(a // 48); ok = [p for p in range(12) if h[p] >= .1 * w or ((p - cd[0]) % 12 in M.KINDS[cd[1]] and max(h[(p + 1) % 12], h[(p - 1) % 12]) < .1 * w)]
        return min((k + d for d in range(-5, 6) if (k + d) % 12 in ok), key=lambda v: (abs(v - k), v), default=k)

    # ---- the DS side in the model's clothes
    def wear(self, v, B, s, up=0, soft=False, base=None, vol=True):
        """DS notes -> the settings, octave and gestures of the model's voice s. base: take the settings from another block when this one has too few notes"""
        S = [x for x in (B.v.get(s) or []) if not B.soft(s, x)] or [dict(x, g=B.m.game) for x in B.m.v.get(s) or (B.m.v.get(1 - s) if s < 2 else None) or [] if not x['drum']]
        if not v or not S: return []
        c = collections.Counter(); kind = lambda x: (x['st']['mode'], x['st']['ins'] if s in (2, 8, 9) else x['st']['duty'], x['st'].get('opt', 0)); [c.update({kind(x): min(96, x['e'] - x['t'])}) for x in S]; w = c.most_common(1)[0][0]; S = [x for x in S if kind(x) == w]; med = np.median([x['key'] for x in S]); lo, hi = min(x['key'] for x in S), max(x['key'] for x in S)
        mk = np.median([x['key'] for x in v]); sh = min(range(-60, 61, 12), key=lambda d: abs(mk + d - med) + .8 * max(0, max(x['key'] for x in v) + d - hi - 5) + .8 * max(0, lo - 7 - min(x['key'] for x in v) - d) + (.1 if d < 0 else 0)) + 12 * up; o = []; q = self.q; gr = [x for x in S if x['grace'] is not None]; ms = B.m.fq / 48
        gv = np.mean([x['vel'] * x['vol'] for x in v]) if 'vel' in v[0] else 0
        for i, x in enumerate(v):
            ln = (x['e'] - x['t']) * q / 48; src = min(S, key=lambda y: (abs(np.log((y['e'] - y['t']) * ms / max(ln, 1))), abs(y['key'] - x['key'] - sh))); dl = 0
            if gv and vol and s not in (8, 9): dl = int(np.clip(round((x['vel'] * x['vol'] / gv - 1) * 7), -3, 1))
            g = None
            if gr and len(gr) >= .12 * len(S) and ln >= 9 and (i == 0 or x['t'] - v[i - 1]['e'] > 6 or abs(x['key'] - v[i - 1]['key']) >= 3): d = gr[i % len(gr)]; g = x['key'] + sh + d['grace'] - d['key']
            o.append(dict(t=x['t'], e=x['e'], key=x['key'] + sh, src=src, dl=dl, grace=g, ds=1))
        # echoes inside the voice, where the model has them
        E = [x for x in (B.v.get(s) or []) if B.soft(s, x)]
        if len(E) >= .15 * len(B.v.get(s) or [1]) and not soft:
            L = sorted((x for x in B.v[s] if not B.soft(s, x)), key=lambda x: x['t']); d = collections.Counter(int(round((y['t'] - x['t']) / 6)) * 6 for y in E for x in L if 6 <= y['t'] - x['t'] <= 120 and x['key'] == y['key'])
            if d:
                d = d.most_common(1)[0][0]; new = []
                for a, b in zip(o, o[1:] + [dict(t=o[-1]['e'] + 96)]):
                    if b['t'] - a['e'] >= 10 or b['t'] - a['t'] > d + 10: t = max(a['e'], a['t'] + d) if a['e'] - a['t'] < d + 6 else a['e']; e = min(b['t'], t + min(48, a['e'] - a['t'])); new += [dict(a, t=t, e=e, src=min(E, key=lambda y: abs(y['e'] - y['t'] - (e - t))), dl=0, grace=None)] if e - t >= 6 else []
                o = sorted(o + new, key=lambda x: x['t'])
        return o
    def below(self, v, iv, other=None):
        """a second voice to the tune: the DS song's own second voice where it has one, else the chord tone nearest to the model's distance"""
        O = {round(x['t'] / 4): x for x in (other or [])}; o = []; d0 = iv if abs(iv) % 12 >= 3 else -4 if iv <= 0 else 4; last = None
        for x in v:
            y = next((O[k] for k in (round(x['t'] / 4), round(x['t'] / 4) - 1, round(x['t'] / 4) + 1) if k in O), None)
            if y and (y['key'] - x['key']) % 12: k = y['key'] - x['key']; k = k % 12 - (12 if d0 < 0 else 0)
            else:
                h = self.sup(x['t'], x['e']); cd = self.ch((x['t'] + 2) // 48); pc = {(cd[0] + i) % 12 for i in M.KINDS[cd[1]]}; w = h.sum() or 1; c = [d for d in range(min(d0, 0) - 6, max(d0, 0) + 7) if d % 12 not in (0, 1, 2, 11, 10) and (d < 0) == (d0 < 0) and (x['key'] + d) % 12 in pc]
                c = c or [d for d in range(min(d0, 0) - 6, max(d0, 0) + 7) if d % 12 in (3, 4, 5, 7, 8, 9) and (d < 0) == (d0 < 0) and (x['key'] + d) % 12 in self.r.scale] or [-12]; k = min(c, key=lambda d: abs(d - d0) + (.25 * abs(x['key'] + d - last) if last else 0) - .8 * (h[(x['key'] + d) % 12] / w))
            last = x['key'] + k; o.append(dict(x, key=last))
        return o

    # ---- everything together
    def section(self, sec):
        B = Block(sec['m'], sec['mb'], sec.get('mn') or sec['b1'] - sec['b0'], sec.get('lead'), self.sp.get('feel') or self.feel); t0, t1 = sec['b0'] * 192, sec['b1'] * 192; put = dict(sec.get('put') or {}); mute = set(sec.get('mute') or ()); V = {}; tune = sec.get('tune'); T = self.line(tune, sec['b0'], sec['b1']) if tune else []; ld = B.lead; used = set()
        if sec.get('tune2'): T = cut(T + [x for x in self.line(sec['tune2'], sec['b0'], sec['b1']) if not any(y['t'] - 2 < x['e'] and y['e'] > x['t'] + 2 for y in T)])
        if tune and ld is None: ld = max(self.leadsof(sec['m']).items(), key=lambda x: x[1])[0]; B.job.pop(ld, None)
        two = self.line(sec['second'], sec['b0'], sec['b1']) if sec.get('second') else []
        if ld is not None and T: V[ld] = self.wear(T, B, ld, sec.get('up', 0))
        base = {round(x['t']): x['key'] for x in V.get(ld, [])}
        for s, k in put.items(): V[s] = self.wear(self.line(k, sec['b0'], sec['b1']), B, s, sec.get('pup', {}).get(s, 0)); used.add(s)
        rest = [s for s in B.job if s not in put]; par = two and T and np.mean([any(abs(x['t'] - y['t']) < 5 for y in T) for x in two]) > .7
        # the DS song's second line goes to the voice best suited for it: a parallel one, then a free line, then the echo of the tune; a third one only takes a voice that would repeat the tune, or a free slot
        jobs = ('own', 'par', 'echo', 'double', 'pad', 'stab')
        for i, w in enumerate([two if not par else []] + [self.line(k, sec['b0'], sec['b1']) for k in sec.get('more') or ()]):
            if not w: continue
            c = sorted((s for s in rest if s not in used and B.job[s][0] in (jobs if i == 0 and w is two else jobs[1:4])), key=lambda s: (jobs.index(B.job[s][0]), -B.med[s]))
            free = [s for s in (0, 1, 2) if s not in B.v and s not in V and (B.m.v.get(s) or s < 2 and B.m.v.get(1 - s))]
            if c: V[c[0]] = self.wear(w, B, c[0]); used.add(c[0])
            elif free: V[free[0]] = self.wear(w, B, free[0], soft=True); used.add(free[0])
        for s in rest:
            if s in used: continue
            j, d = B.job[s]
            if j in ('echo', 'double', 'par') and not T: continue
            if j == 'echo': w = self.wear([dict(x, t=x['t'] + d, e=x['e'] + d) for x in T], B, s, vol=False, soft=True); V[s] = [x for x in w if x['t'] < t1 or sec.get('tail')]
            elif j == 'double': V[s] = self.wear(T, B, s, vol=False)
            elif j == 'par': V[s] = self.wear(self.below([dict(x, key=base.get(round(x['t']), x['key'])) for x in T], d, two if par else None), B, s, vol=False)
            elif j == 'bass' and sec.get('bass', 'model') != 'model': V[s] = self.wear(self.line(sec['bass'], sec['b0'], sec['b1'], False), B, s, sec.get('bup', 0), vol=False)
            else: V[s] = self.figure(B, s, sec, j)
        for s in list(V):
            if s in mute: del V[s]; continue
            v = [x for x in cut(V[s])]
            for x in v:
                if x['e'] > t1 and s != ld and not x.get('ds'): x['e'] = t1
            self.out[s] += [dict(x, vol=sec.get('vol', 0)) for x in v]
        for s in (3, 9):
            if s in mute or 'dr' in mute: continue
            if s == 9 and 9 in V: continue
            self.out[s] += [dict(t=t0 + x['t'], e=min(t1, t0 + x['e']), key=x['key'], src=x, drum=1, vol=sec.get('vol', 0)) for x in B.dr[s] if t0 + x['t'] < t1]
        self.log.append('%3d-%-3d %-22s bar %3d  tune %s second %s%s | %s%s' % (sec['b0'] + 1, sec['b1'], B.m.game[:16] + ' %d' % B.m.n, sec['mb'] + 1, sec.get('tune') or '-', sec.get('second') or '-', ''.join(sec.get('more') or ()), B.text(), ' put %s' % put if put else ''))
    def leadsof(self, m):
        c = collections.Counter()
        for b in range(0, m.nb, 4):
            k = Block(m, b, 4)
            if k.lead is not None: c[k.lead] += 1
        return c or {0: 1}

    def rub(self):
        """semitone rubs against the tune that last: the accompanying note moves to the nearest sounding pitch"""
        n = 0; T = [x for s in self.out for x in self.out[s] if x.get('ds')]; T.sort(key=lambda x: x['t']); ts = [x['t'] for x in T]
        for s, v in self.out.items():
            for x in v:
                if x.get('ds') or x.get('drum'): continue
                for y in T[max(0, bisect.bisect_left(ts, x['t'] - 200)):bisect.bisect_left(ts, x['e'])]:
                    ov = (min(x['e'], y['e']) - max(x['t'], y['t'])) * self.q / 48
                    if ov > 6 and (x['key'] - y['key']) % 12 in (1, 11):
                        cd = self.ch(x['t'] // 48); on = [z['key'] for z in T if z['t'] < x['e'] and z['e'] > x['t'] and (min(x['e'], z['e']) - max(x['t'], z['t'])) * self.q / 48 > 6]; c = [x['key'] + d for d in range(-7, 8) if (x['key'] + d - cd[0]) % 12 in M.KINDS[cd[1]] and all((x['key'] + d - z) % 12 not in (1, 11) for z in on)]
                        if x['key'] < 52: c = [k for k in c if (k - cd[0]) % 12 in (0, 7)]
                        if c: x['key'] = min(c, key=lambda k: abs(k - x['key'])); n += 1
                        break
        return n

    def band(self):
        """models from several games: the drums of all of them are played on the kit of the one with the most bars. -> f(slot, game, key) = (game, key)"""
        c = collections.Counter(); N = self.sp.get('nat')
        for x in self.sp['sec']: c[x['m'].game] += x['b1'] - x['b0']
        if not N or len(c) < 2: return lambda s, g, k: (g, k)
        home = c.most_common(1)[0][0]; use = {s: collections.Counter(x['key'] for v in (self.out[s],) for x in v if x.get('drum') and x['src']['g'] == home) for s in (3, 9)}; like = {'K': 'KT', 'T': 'KT', 'S': 'SP', 'P': 'SP', 'H': 'H', 'C': 'C'}; memo = {}
        every = {s: {x['key'] for m in {id(q['m']): q['m'] for q in self.sp['sec'] if q['m'].game == home}.values() for x in m.v.get(s, []) if x['drum'] or s == 3} | set(use[s]) for s in (3, 9)}
        def f(s, g, k):
            if g == home: return g, k
            if (s, g, k) not in memo:
                d = N[g].drum(s, k); best = (0, None)
                for q in every[s]:
                    e = N[home].drum(s, q)
                    if d and e and e['k'] in like[d['k']]: best = max(best, (sound.alike(d, e) + (.1 if use[s][q] else 0), q))
                memo[(s, g, k)] = (home, best[1]) if best[0] >= .5 else (g, k); self.log.append('      kit %d: %s %d -> %s (%.2f)' % (s, g[:14], k, best[1] if best[0] >= .5 else 'stays', best[0]))
            return memo[(s, g, k)]
        return f

    def events(self):
        for sec in self.sp['sec']: self.section(sec)
        kit = self.band()
        self.moved = self.rub(); q = self.q; F = lambda t: int(round((t + self.lead) * q / 48)); end = F(self.nb * 192); loop = None if self.lb is None else F(self.lb * 192); E = {}
        for s, v in self.out.items():
            v = cut(v); o = []
            for i, x in enumerate(v):
                src = x['src']; a, b = F(x['t']), F(x['e']); b = min(b, end); g, k = (kit(s, src['g'], x['key']) if x.get('drum') or src['drum'] else (src['g'], 0)); st = dict(src['st'], d=self.sp['donor'][g])
                if x.get('drum') or src['drum']: pass
                else:
                    if x.get('dl'): st['level'] = max(1, min(15, st['level'] + x['dl']))
                    k = x['key'] - src['off'] - st['transpose']; lo, hi = (PSG if s < 3 else (12, 115)); tr = st['transpose']
                    while k + tr < lo: k += 12
                    while k + tr > hi: k -= 12
                if b - a < 1: continue
                if x.get('vol'):                                                # this stretch louder or softer, in dB: the samples as a copy at that volume, the chip voices by their level
                    if s >= 8: st['gain'] = round(10 ** (x['vol'] / 20), 3)
                    else: st['level'] = max(1, min(15, round(st['level'] * 10 ** (x['vol'] / 20)))) if st['level'] else 0
                if b - a < src['len'] and not src['drum']:                    # shorter than the model's note: its gate and its echo would eat it
                    if s >= 8 and st.get('env') and st['env'][3] > (b - a) // 4: st['env'] = (*st['env'][:3], (b - a) // 4)
                    if s < 3 and st.get('opt') and b - a <= 6: st['opt'] = 0
                g = x.get('grace')
                if g is not None and b - a >= 6 and not src['drum']: gk = k + g - x['key']; o.append((a, a + 2, gk, st)) if 0 <= gk + st['transpose'] < 120 else None; a += 2
                o.append((a, b, k, st))
            E[s] = o
        return E, loop, end


def low(v, tol=3):
    """the lower line of a part"""
    d = {}
    for x in sorted(v, key=lambda x: x['t']):
        k = next((q for q in d if abs(q - x['t']) <= tol), x['t'])
        if k not in d or x['key'] < d[k]['key']: d[k] = dict(x, t=k)
    o = [d[k] for k in sorted(d)]
    for a, b in zip(o, o[1:]): a['e'] = min(a['e'], b['t'])
    return o

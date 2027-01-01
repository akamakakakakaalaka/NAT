#!/usr/bin/env python3
"""What the songs of the Natsume GBA driver have in common, and the sounds of every game: examples for the arranger (own.py), never patterns.

  Shelf(game, donor, Nat, songs)   .P  pitched sounds: sample voice 'p' (instrument), wave voice 'w' (shape), squares 'q' (duty): which jobs they do, range, usual settings, loudness
                                   .D  drums of the kit and the noise voice: kind, length, loudness, how often
                                   .lay  which voice has the tune and which the bass, with their shares
  habits(shelves)                  over all songs: loudness of every job beside the tune, usual envelopes, echo settings, vibrato
Loudness: effective value of the emulated GBA's output (a square of 50 % at level 1 = 190.4, a sample of effective value 1 at full volume = 93.3, measured), every overtone weighted by half the A curve, in dB.
Nothing from any game is stored in this file."""
import collections, functools, math, os, pickle
import numpy as np
import arr, sound
SQ, SMP, WAV = 190.4, 93.3, 186.1
DUTY = (.661, .866, 1., .866)


def aw(f): f2 = f * f; r = 12194 ** 2 * f2 * f2 / ((f2 + 20.6 ** 2) * (f2 + 12194 ** 2) * math.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2))); return 20 * math.log10(max(r, 1e-6)) + 2
def heard(tone, key, rms):
    """loudness of a sound with these overtones at this pitch"""
    hz = 440 * 2 ** ((key - 69) / 12); p = [10 ** (o / 10) for o in tone[:10]]; w = [10 ** (.05 * aw(min(16000, hz * (i + 1)))) for i in range(10)]; return 20 * math.log10(max(rms, 1e-3)) + 10 * math.log10(sum(a * b for a, b in zip(p, w)) / sum(p))
def held(level, env):
    """level of a chip voice during the note: after the accent of its envelope"""
    if not env: return level
    a, d = env[:2]; return max(1, min(15, level + (a >> 4) * (a & 15)) - (d >> 4) * (d & 15))
def vol(level): return 1. if level >= 8 else .5


class Shelf:
    def __init__(self, game, D, N, MS):
        self.game, self.D, self.N = game, D, N; Z = {}; K = {}; self.lay = collections.Counter(); self.loud = collections.defaultdict(list); self.nb = 0; self.has = collections.Counter()
        for m in MS:
            for b in range(0, max(1, m.nb - 3), 4):
                try: B = arr.Block(m, b, min(4, m.nb))
                except (KeyError, ZeroDivisionError): continue
                self.nb += 1; bass = next((s for s, j in B.job.items() if j[0] == 'bass'), None); L = {}
                if B.lead is not None: self.lay[(B.lead, bass)] += 1
                for s, v in B.v.items():
                    j = 'tune' if s == B.lead else B.job[s][0]; q = []
                    for x in v:
                        if B.soft(s, x): continue
                        st = x['st']; id = ('p', st['ins']) if s >= 8 else ('w', st['ins']) if s == 2 else ('q', st['duty']); z = Z.setdefault(id, dict(id=id, n=0, job=collections.Counter(), songs=set(), keys=[], st=collections.Counter(), off=x['off'], lev=[])); ln = min(96, x['e'] - x['t'])
                        z['n'] += 1; z['job'][j] += ln; z['songs'].add(m.n); z['keys'].append(x['key']); z['st'][(j, tuple((k, st.get(k)) for k in ('env', 'envon', 'opt', 'p7', 'vib', 'mode')))] += ln; z['lev'].append(st['level']); q.append((self.level(s, x), ln))
                    if q: L[j] = float(np.average([a for a, _ in q], weights=[w + 1 for _, w in q]))
                for s in (3, 9):
                    for x in B.dr[s]: d = K.setdefault((s, x['key']), [0, set(), []]); d[0] += 1; d[1].add(m.n); d[2].append(x['st']['level'])
                if 'tune' in L: [self.loud[j].append(l - L['tune']) for j, l in L.items() if j != 'tune']; self.loud['tune'].append(L['tune'])
                if 'tune' in L:
                    for k in {(s, x['key']) for s in (3, 9) for x in B.dr[s]}:
                        d = N.drum(*k)
                        if d: self.loud['hit ' + d['k']].append(self.bang(k, next(x['st']['level'] for x in B.dr[k[0]] if x['key'] == k[1])) - L['tune'])
        for z in Z.values(): z['lo'], z['med'], z['hi'] = np.percentile(z['keys'], (2, 50, 98)); z['share'] = {j: v / sum(z['job'].values()) for j, v in z['job'].items()}; z['lev'] = int(np.median(z['lev']))
        self.P = [z for z in Z.values() if z['n'] >= 8 and not (z['id'][0] == 'p' and (not D.ins(z['id'][1]) or D.true(D.ins(z['id'][1]))[1] < .5))]; self.D9 = [dict(id=k, n=n, songs=s, lev=int(np.median(l)), **N.drum(*k)) for k, (n, s, l) in K.items() if N.drum(*k) and n >= 3]

    def tone(self, id, key, off=0):
        t, i = id; return self.N._tone(8 if t == 'p' else 2 if t == 'w' else 0, i if t != 'q' else 0, i if t == 'q' else 0, int(round(key - (off if t == 'p' else 0))))
    def __getstate__(self): return {k: v for k, v in self.__dict__.items() if k not in 'DN'}
    @functools.lru_cache(None)
    def size(self, ins, key):
        """effective value of a sample in the first .3 s at this pitch"""
        x, r, root, lp = self.D.pcm(self.D.ins(ins)); n = int(.3 * r * 2 ** ((key - root) / 12)); y = x[:max(64, n)].astype(float); return float(np.sqrt((y ** 2).mean()))
    @functools.lru_cache(None)
    def wsize(self, ins): c = np.array(self.D.cycle(ins), float); return float((c - c.mean()).std() / 7.5)
    def rms(self, id, key, off, level, env=None):
        t, i = id; return self.size(i, int(round(key - off))) * SMP * vol(level) if t == 'p' else WAV * self.wsize(i) * held(level, env) if t == 'w' else SQ * DUTY[i & 3] * held(level, env)
    def level(self, s, x):
        st = x['st']; id = ('p', st['ins']) if s >= 8 else ('w', st['ins']) if s == 2 else ('q', st['duty'])
        if s >= 8 and not self.D.ins(st['ins']): return 50.
        t = self.tone(id, x['key'], x['off']); return heard(t, x['key'], self.rms(id, x['key'], x['off'], st['level'], st.get('env') if st.get('envon', True) else None))
    @functools.lru_cache(None)
    def bang(self, k, level):
        """loudness of a drum: its loudest twentieth of a second"""
        s, key = k; d = self.N.drum(s, key)
        if s == 9: x, r, root, lp = self.D.pcm(self.D.drum(key)); r *= 2 ** ((key - root) / 12); x = x.astype(float); h = max(16, int(.05 * r)); v = max(np.sqrt((x[i:i + h] ** 2).mean()) for i in range(0, max(1, len(x) - h), h)) * SMP * vol(level)
        else: v = SQ * max([b & 15 for b in ops(self.D.noise(key))] or [8]) * .8
        return 20 * math.log10(max(v, 1)) + .5 * aw(min(9000., max(50., d['mid'])))


def ops(s):
    """the level bytes of a noise script"""
    o = []; i = 0
    while i < len(s):
        b = s[i]
        if b in (0xE1, 0xE2): i += 2; continue
        if b == 0xFF: break
        if b & 0xF0 == 0xD0: o.append(b)
        i += 1
    return o


def habits(S):
    """-> dict(db={job: loudness beside the tune}, tune=loudness of the tune, env / opt / vib = {(voice kind, job): Counter})"""
    L = collections.defaultdict(list); H = dict(env={}, opt={}, vib={}); [L[j].extend(v) for s in S.values() for j, v in s.loud.items()]
    for s in S.values():
        for z in s.P:
            if z['id'][0] == 'p': continue
            for (j, st), n in z['st'].items():
                d = dict(st); n = n / 48
                if d['envon'] is False: continue
                for k in H: H[k].setdefault((z['id'][0], j), collections.Counter())[tuple(d[k]) if isinstance(d[k], (list, tuple)) else d[k]] += n
    D = {j: collections.Counter() for j in ('tune', 'bass', 'back')}; [D[j if j in D else 'back'].update({z['id'][1]: n}) for s in S.values() for z in s.P if z['id'][0] == 'q' for j, n in z['job'].items()]; H['duty'] = {j: {d: c[d] / max(1, sum(c.values())) for d in range(4)} for j, c in D.items()}
    H['db'] = {j: float(np.median(v)) for j, v in L.items() if j != 'tune' and len(v) >= 10}; H['tune'] = float(np.median(L['tune'])); H['spread'] = {j: [round(float(x), 1) for x in np.percentile(v, (25, 50, 75))] for j, v in L.items()}; return H


def load(W, f=None):
    """{game: Shelf}; f: pickle to keep the counts in"""
    if f and os.path.exists(f): S = pickle.load(open(f, 'rb')); [s.__dict__.update(D=W.D[g], N=W.N[g]) for g, s in S.items()]; return S
    MS = collections.defaultdict(list); [MS[m.game].append(m) for m in W.MS.values()]; S = {g: Shelf(g, D, W.N[g], MS[g]) for g, D in W.D.items()}
    if f: pickle.dump(S, open(f, 'wb'))
    return S


if __name__ == '__main__':
    import json, sys, build
    W = build.World(json.load(open(sys.argv[1]))); S = load(W); H = habits(S); print('tune %.1f dB' % H['tune']); print(H['spread'])
    for k in ('env', 'opt', 'vib'): [print(k, j, c.most_common(4)) for j, c in sorted(H[k].items()) if sum(c.values()) > 300]
    for g, s in S.items(): print('%-28s blocks %3d  layouts (tune, bass) %s  sounds %s  drums %s' % (g[:28], s.nb, s.lay.most_common(4), dict(collections.Counter(z['id'][0] for z in s.P)), dict(collections.Counter('%s%d' % (d['k'], d['id'][0]) for d in s.D9))))

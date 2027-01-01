#!/usr/bin/env python3
"""The Power Pro Kun Pocket songs (GBA) in bars, as the arranger needs them.

  load(k, n)      listed track n (from 1) of game k ('12', '3' ... '7', 'D') -> Song
  Read(song)      its bars: chords, key, the part with the tune in every bar, the bass line, the other lines
Times are ticks, 48 a quarter. Run from the directory that holds listed.json, verid.json, inst.pkl and the unpacked images (see port/ppk_gbc). Nothing from any game is stored in this file."""
import collections, functools, json, os, sys, math
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [H, P + '/nick_natsume', P + '/ppk_gbc']
import music as M, ref, voices
from ds import top
GAMES = ('12', '3', '4', '5', '6', '7', 'D')
NAME = {'12': 'Power Pro Kun Pocket 1&2', 'D': 'Pawa Poke Dash', **{k: 'Power Pro Kun Pocket ' + k for k in '34567'}}
DK = dict(kick='K', snare='S', snare2='S', tom='T', crash='C', ride='C', perc='P')
CALLS = 62.45                       # driver calls a second; Pocket 3 has a speed of its own in every song (rate3.json)
R3 = json.load(open(P + '/ppk_gbc/rate3.json'))


class Song:
    def __init__(self, k, n, z=1):
        """z=2: written in double time (slow songs whose beat is really an eighth)"""
        r = voices.load(k, ref.ids(k, n)); self.k, self.n, self.id = k, n, '%s:%02d' % (k, n); self.sec = ref.L[k][n - 1]['sec']; self.label = ref.L[k][n - 1]['label']; self.ok = r is not None
        if not self.ok: return
        cps = R3[str(n)] if k == '3' else CALLS; self.z = z; z *= 2; self.parts = {}; self.drums = []; self.loop = r.loop; self.end = r.end * z; self.ls = (r.loop or 0) * z; self.tempo = [(t * z, v * cps / 256 * z / 2) for t, v in r.tempo]             # ticks (24 a quarter) a second
        for t, N in r.tr.items():
            v = []; psg = t[:3] != 'pcm'
            for x in N:
                g = x.gate if x.gate else x.len; g = min(g, x.len) if g < 250 else x.len
                if x.net <= 0 or x.t >= r.end or x.t < 0: continue
                v.append(dict(t=x.t * z, e=max(x.t * z + 2, (x.t + g) * z), key=int(round(x.midi)), vel=(x.net / 15) ** .5, vol=(x.net / 15) ** .5 * (.62 if psg else 1.), trk=t, prog=x.inst[:2] if x.inst else t, sec=x.sec, ln=x.len * z, slide=x.slide, vib=x.vib, pan=x.pan))
            if v: self.parts[t] = sorted(v, key=lambda x: x['t'])
        for x in r.drums:
            if 0 <= x.t < r.end: lv = max(.2, min(1, (x.vol * 8 + (x.dvol or 0)) * (x.inst[2] or 0) / 127 / 8 / 12)); self.drums.append(dict(t=x.t * z, e=x.t * z + 12, k=DK[x.sec], vel=lv, vol=1., key=x.pitch, prog=x.inst[:2]))
        for x in r.hats:
            lv = x.net if x.net is not None else max(0, x.vol - x.att)
            if 0 <= x.t < r.end and (x.vol - x.att > 0 or x.henv): self.drums.append(dict(t=x.t * z, e=x.t * z + 6, k='H', vel=min(1, max(.2, (x.vol - (x.att or 0)) / 12)), vol=.8, key=0, prog='noise'))
        self.drums.sort(key=lambda x: x['t']); self.meter()
    def meter(self):
        """beats a bar (how well a bar repeats, whether the loop is whole bars) and where the bars start"""
        on = collections.defaultdict(set); w = collections.Counter()
        for x in self.drums: on[x['t']].add(('d', x['k'])); w[x['t']] += dict(K=1., C=2.5, S=.1).get(x['k'], 0)
        for p, v in self.parts.items():
            lo = np.median([x['key'] for x in v])
            for x in v: on[x['t']].add((p, x['key'])); w[x['t']] += .25 + (1. if lo < 50 else 0) * min(1.5, (x['e'] - x['t']) / 48) + .25 * min(2, (x['e'] - x['t']) / 96)
        span = self.end - self.ls if self.loop is not None else None; best = None; z = sum(w.values()) or 1; hi = self.end
        for n in (4, 3):
            B = 48 * n; h = [len(on[t] & on.get(t + B, set())) / len(on[t]) for t in on if t + B < hi]; rep = float(np.mean(h)) if len(h) > 4 else .3; F = collections.Counter(); [F.update({t % B: c}) for t, c in w.items()]; c = {self.ls % B if self.loop is not None else 0, 0} | {o for o, _ in F.most_common(3)}
            for o in c:
                s = rep * 1.2 + 1.6 * (F[o] + F[(o - 2) % B] * .5) / z + (.35 if self.loop is not None and (self.ls - o) % B == 0 else 0) + (.12 if o == 0 else 0) + (.35 if span and span % B == 0 else 0) + (.15 if span and span % (4 * B) == 0 else 0) + (.25 if n == 4 else 0)
                if best is None or s > best[0]: best = (s, n, o, rep)
        self.score, self.beats, self.phase, self.rep = best; self.bt = 48 * self.beats
    def rate(self, t=None):
        """ticks (24 a quarter) a second: at tick t, or the usual one"""
        if t is not None: return [v for a, v in self.tempo if a <= t][-1]
        T = self.tempo + [(self.end, 0)]; c = collections.Counter(); [c.update({a[1]: max(0, b[0] - a[0])}) for a, b in zip(T, T[1:])]; return c.most_common(1)[0][0]


# ---------------------------------------------------------------- the tune
def model(hand, l2=3.):
    """lead choice learned from melody tracks read by hand in these games (ppk_gbc/hand.py)"""
    import hand as HD, model as MD
    X = []; Y = []
    for k, p, w0, good in HD.parse(hand):
        r = voices.load(k, ref.ids(k, p)); ph = (96 - (r.loop or 0) % 96) % 96; shift(r, ph); r.end += ph; F, REL, D = MD.features(r); s = ph > 0
        for w in (w0 + s, w0 + 1 + s):
            if not any(D[g][w] for g in good if g in D and w < len(D[g])): continue
            for t in D:
                if (w, t) not in F or t[:3] != 'pcm': continue
                d = max([0] + [max(REL[w].get((g, t), (0, 0))[0], REL[w].get((t, g), (0, 0))[0]) for g in good if g != t]); X.append(pick(F[w, t])); Y.append(float(t in good or d > .7))
    X = np.array(X); mu, sd = X.mean(0), X.std(0) + 1e-6; mu[0], sd[0] = 0, 1; return mu, sd, MD.fit((X - mu) / sd, np.array(Y), np.ones(len(Y)), l2)
def pick(f): return np.nan_to_num(f)
def shift(r, d):
    for N in r.tr.values():
        for n in N: n.t += d


class Read:
    """a song in bars: parts (P), drums (D), chords, and in F the numbers of every part in every bar. P['bass'] is the lowest line wherever it is played"""
    def __init__(self, s):
        self.s = s; self.id = s.id; self.beats = s.beats; self.bt = bt = s.bt; lead = s.phase; lead = lead - bt if lead > bt // 2 and min([x['t'] for v in s.parts.values() for x in v] + [x['t'] for x in s.drums] or [0]) < lead - 2 else lead; self.lead = lead
        self.nb = max(1, int(np.ceil((s.end - lead) / bt - .05))); P = {k: [dict(x, t=x['t'] - lead, e=x['e'] - lead) for x in v] for k, v in s.parts.items()}; self.D = [dict(x, t=x['t'] - lead, e=x['e'] - lead) for x in s.drums]
        pit = [(x['t'], x['e'], x['key'], (x['vel'] * x['vol']) ** .5) for v in P.values() for x in v]; self.key = M.key_of(pit) if pit else (0, False); self.scale = {(self.key[0] + i) % 12 for i in (M.MINOR if self.key[1] else M.MAJOR)}; self.bassline(P)
        self.ch = M.chords(pit, self.nb * self.beats, beats=self.beats, scale=self.scale); self.F = {k: self.bars(v) for k, v in self.P.items()}
    def bassline(self, P):
        """the lowest line of every bar becomes one part of its own"""
        nb, bt = self.nb, self.bt; K = list(P); X = np.full((nb, len(K) + 1), -1.2); X[:, -1] = -.6; has = np.zeros((nb, len(K)), bool)
        for b in range(nb):
            q = {k: [x for x in P[k] if b * bt - 4 <= x['t'] < (b + 1) * bt - 4] for k in K}; md = {k: np.median([x['key'] for x in v]) for k, v in q.items() if v}; lo = min(md.values(), default=0)
            for j, k in enumerate(K):
                if k not in md: continue
                has[b, j] = True; l = np.mean([x['vel'] * x['vol'] for x in q[k]]); fam = collections.Counter(x['sec'] for x in q[k]).most_common(1)[0][0]; X[b, j] = (1.2 if md[k] <= lo + .5 else -.05 * (md[k] - lo)) - .09 * max(0, md[k] - 50) + .5 * (fam == 'bass') + .5 * l + .1 * (k[:3] == 'pcm')
        D = X[0].copy(); T = np.zeros((nb, len(K) + 1), int)
        for b in range(1, nb): j = int(D.argmax()); c = .9 if b % 4 else .6; s = D >= D[j] - c; T[b] = np.where(s, np.arange(len(K) + 1), j); D = np.where(s, D, D[j] - c) + X[b]
        o = [int(D.argmax())]
        for b in range(nb - 1, 0, -1): o.append(T[b][o[-1]])
        o = o[::-1]; self.P = {k: [] for k in K}; B = []
        for j, k in enumerate(K):
            for x in P[k]: b = min(nb - 1, max(0, int((x['t'] + 4) // bt))); (B if o[b] == j else self.P[k]).append(x)
        self.P = {k: v for k, v in self.P.items() if v}; self.bass = None
        if B: self.P['bass'] = sorted(B, key=lambda x: x['t']); self.bass = 'bass'
        self.bpath = [K[j] if j < len(K) else None for j in o]
    def bars(self, v):
        bt = self.bt; T = top(v); f = []
        for b in range(self.nb):
            q = [x for x in T if b * bt - 4 <= x['t'] < (b + 1) * bt - 4]
            if not q: f.append(None); continue
            p = np.array([x['key'] for x in q]); t = np.array([x['t'] for x in q]); f.append(dict(n=len(q), poly=1., med=float(np.median(p)), kinds=len(set(p.tolist())), step=float(np.mean(np.abs(np.diff(p)) <= 4)) if len(p) > 1 else 0., rep=float(np.mean(np.diff(p) == 0)) if len(p) > 1 else 0., even=float(np.std(np.diff(t))) if len(t) > 2 else 99., gap=float(np.median(np.diff(t))) if len(t) > 1 else bt, ln=float(np.mean([x['e'] - x['t'] for x in q])), loud=float(np.mean([x['vel'] * x['vol'] for x in q])), low=float(p.min())))
        return f
    def tune(self, k, b):
        """how much part k sounds like the tune in bar b (rules only; path() uses the learned choice)"""
        f = self.F[k][b]
        if f is None or k == self.bass: return -1.
        s = 1.2 * min(1, f['loud'] / .6) + .7 * min(1, max(0, (f['med'] - 52) / 20)) - max(0, f['med'] - 92) * .05 + .5 * f['step'] + .35 * min(1, f['kinds'] / 4) - .8 * max(0, f['rep'] - .35)
        if f['gap'] <= 26 and f['even'] < 3 and f['n'] >= 10: s -= .7
        if f['n'] <= 1: s -= .5
        elif f['n'] <= 2 and f['ln'] > 80: s -= .3
        return s + (.25 if k[:3] == 'pcm' else -.25)
    def path(self, step=2, stay=1.3, least=-3.):
        """the part with the tune in every `step` bars (None: nobody), by a search that dislikes changes"""
        if hasattr(self, '_path'): return self._path
        mu, sd, be = learned(); import model as MD; z = 2 * self.s.z
        r = voices.load(self.s.k, ref.ids(self.s.k, self.s.n)); d = int(-self.lead / z) % 96 if self.beats == 4 else 0; shift(r, d); r.end += d; F, REL, D = MD.features(r); off = (d + self.lead / z) / 96; K = [k for k in self.P if k != 'bass'] + [None]; n = -(-self.nb // step); X = np.zeros((n, len(K)))
        pcm = [any(self.F[k][b] and k[:3] == 'pcm' and self.F[k][b]['med'] >= 52 and sum(1 for _ in [0]) for k in K if k) for b in range(self.nb)]; wn = lambda b: int(math.floor(b * self.bt / z / 96 + off + .01))
        for i in range(n):
            bs = range(i * step, min(self.nb, i * step + step))
            for j, k in enumerate(K):
                v = []
                for b in bs:
                    if k is None: v.append(least + (1.5 if not any(self.F[q][b] for q in K if q) else 0)); continue
                    w = wn(b); f = F.get((w, k)); g = self.F[k][b]
                    if g is None: v.append(least - .3 if any(self.F[q][b] for q in K if q) else -1.6); continue
                    s = float(np.clip((pick(f) - mu) / sd @ be, -5, 5)) * .7 + 1.1 * (self.tune(k, b) - 1.6) if f is not None else 1.1 * (self.tune(k, b) - 1.6)
                    if k[:3] != 'pcm' and any(pcm[max(0, b - 1):b + 2]): s -= 4
                    v.append(s)
                X[i, j] = np.mean(v)
        D2 = X[0].copy(); T = np.zeros((n, len(K)), int)
        for i in range(1, n): j = int(D2.argmax()); c = stay * (.6 if i * step % 4 == 0 else 1); s = D2 >= D2[j] - c; T[i] = np.where(s, np.arange(len(K)), j); D2 = np.where(s, D2, D2[j] - c) + X[i]
        o = [int(D2.argmax())]
        for i in range(n - 1, 0, -1): o.append(T[i][o[-1]])
        self._path = [K[j] for j in o[::-1]]; return self._path


SRC = None
@functools.lru_cache(None)
def learned():
    import hand as HD; return model(SRC or HD.DEV + '|' + HD.TEST)
@functools.lru_cache(4)
def load(k, n): return Song(k, n)


if __name__ == '__main__':
    import hand as HD
    if sys.argv[1:] == ['test']:
        for a, b in ((HD.DEV, HD.TEST), (HD.TEST, HD.DEV)):
            SRC = a; learned.cache_clear(); ok = tot = 0; bad = []; rl = 0
            for k, p, w0, good in HD.parse(b):
                s = Song(k, p); r = Read(s); pa = r.path(); t0 = ((s.loop or 0) % 96) * 2 + w0 * 192 - r.lead
                for w in (0, 1):
                    b0 = int(round((t0 + w * 192) / r.bt)); 
                    if b0 >= r.nb: continue
                    N = lambda t: {(round(x['t'] / 6), x['key'] % 12) for x in (r.P.get(t) or []) if b0 * r.bt - 4 <= x['t'] < (b0 + 1) * r.bt - 4}
                    G = set().union(*[N(g) for g in good])
                    if not G: continue
                    t = pa[min(len(pa) - 1, b0 // 2)]; T = N(t) if t else set(); h = max([np.mean([(a + d, q) in G for a, q in T]) if T else 0 for d in range(-3, 4)]); tot += 1
                    if t in good or h > .7: ok += 1
                    else: bad.append('%s:%d bar %d %s not %s' % (k, p, b0, t, '/'.join(good)))
            print('%d of %d bars' % (ok, tot), bad[:20])

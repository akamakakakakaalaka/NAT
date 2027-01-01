#!/usr/bin/env python3
"""fit.py <config.json> [sequence ...] [-o plan.json] [-v] [-try N]: how many songs of the Natsume GBA driver each DS track needs as models, which ones, and where.

Every passage of a DS song (songs.units: 4 bars, with a letter for its music) is compared with every 4-bar passage of every reference song:
  drums    the same hits on the same sixteenths (low drums, snares, hats and cymbals apart), and sounds of the same kind
  bass     the same rhythm            comp   the same rhythm of the backing          harm  the same chord progression in any key
  busy     as many notes a bar        voic   as many voices at once                  tune  a lead where the DS has a tune, as quick as the tune, with a sound like it
  time     close to the song's own tempo, the same swing
The plan of a track names a passage for every passage of the DS song. Its value:
  + what the passages score                                       + GOON where a model simply goes on
  - CON where the DS song changes its backing and the models don't, or the other way round (the form of the song: a verse and a chorus have to stay two different things)
  - SWAP for a change of model, more inside a section than between two, more again when the same tune gets another sound      - TIE when a section comes back on another song
  - MIX for every further game the models come from                - AGAIN for every pair of places with the same four bars
  - PRICE for every further model song
So a model song has to earn its place, and the number of songs is where one more stops paying. The best plans of every track are then really arranged (arr.py), and the chords, rubs and voices that come out
decide between them. A track with two sections or more gets at least two model songs."""
import collections, glob, json, math, os, sys, pickle
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import build, songs, ds, arr, sound, check, music as M
PRICE, GOON, SWAP, CON, TIE, MIX, AGAIN = .20, .22, .20, 2.2, .35, .25, .05
WT = dict(drums=1.3, kit=.35, bass=.8, comp=.5, harm=1.1, busy=.7, voic=.35, tune=.9, lead=.7, time=.9, form=.35, rich=.35)
OUT = ('Gundam',); FIG = ('hits', 'bass', 'back', 'busy', 'tune', 'chord', 'rub', 'voices', 'voicem', 'model')
LEADLEN = 4


def tpl(c): v = np.zeros(12); iv = M.KINDS[c[1]]; v[[(c[0] + i) % 12 for i in iv]] = (1., .8, .7, .6)[:len(iv)]; v[c[2] if c[2] is not None else c[0]] += .35; return v / np.linalg.norm(v)
def grid(ev, n=4):
    """[(tick, weight)] -> sixteenths"""
    g = np.zeros(16 * n)
    for t, w in ev:
        i = int(round(t / 12))
        if 0 <= i < 16 * n: g[i] = max(g[i], w)
    return g
def hits(ev, n=4):
    """[(tick, kind, weight)] -> sixteenths x (low, snare, high, cymbal)"""
    G = np.zeros((16 * n, 4)); low = {int(round(t / 12)) for t, k, w in ev if k == 'K'}
    for t, k, w in ev:
        i = int(round(t / 12))
        if not 0 <= i < 16 * n: continue
        c, f = {'K': (0, 1.), 'T': (0, .7), 'S': (1, 1.), 'P': (1, .5), 'H': (2, .55), 'C': (3, .7)}[k]; G[i, c] = max(G[i, c], f * w)
    return G


class Block:
    """four bars of a reference song as numbers"""
    def __init__(self, m, b, N, to):
        B = arr.Block(m, b, 4, None, to); self.m, self.b, self.B = m, b, B; k = 192 / m.bt; D = []
        for s in (9, 3):
            for x in B.dr[s]:
                d = N.drum(s, x['key'])
                if d and not (s == 3 and d['k'] == 'S' and any(t == x['t'] * k and q == 'K' for t, q, _, _ in D)): D.append((x['t'] * k, d['k'], min(1, (arr.lev(x['st']) + 5) / 15), d))
        self.dr = hits([d[:3] for d in D]); self.kit = {q: max((d for _, k2, _, d in D if k2 == q), key=lambda d: d['ln'], default=None) for q in 'KSHC'}; lead = B.lead; jobs = B.job; ev = lambda s: [(x['t'] * k, x) for x in B.v[s]]
        self.bass = grid([(t, 1.) for s, j in jobs.items() if j[0] == 'bass' for t, _ in ev(s)]); own = [s for s, j in jobs.items() if j[0] in ('own', 'arp', 'stab', 'pad', 'par')]; self.comp = grid([(t, 1.) for s in own for t, _ in ev(s)]); self.ch = np.array([tpl(m.chord(b * m.bt + (i + .01) * 48)) for i in range(16)])
        self.n = np.array([sum(1 for s in B.v if s != lead for x in B.v[s] if q * m.bt <= x['t'] < (q + 1) * m.bt) for q in range(4)], float); self.nd = np.array([sum(1 for d in D if q * 192 <= d[0] < q * 192 + 192) for q in range(4)], float)
        self.vo = np.array([sum(min(x['e'], (q + 1) * m.bt) - max(x['t'], q * m.bt) for s in B.v for x in B.v[s] if x['t'] < (q + 1) * m.bt and x['e'] > q * m.bt) / m.bt for q in range(4)]); L = [x for x in B.v.get(lead, []) if not B.soft(lead, x)] if lead is not None else []
        self.ln = np.array([sum(1 for x in L if q * m.bt <= x['t'] < (q + 1) * m.bt) for q in range(4)], float); self.tone = tone(N, lead, L); self.btone = next((tone(N, s, B.v[s]) for s, j in jobs.items() if j[0] == 'bass'), None); self.ctone = next((tone(N, s, B.v[s]) for s in own), None); self.nv = len(B.v); self.rich = min(1., (len(B.v) + bool(B.dr[9]) + bool(B.dr[3])) / 6); self.fq = m.fq; self.feel = m.feel; del self.m, self.B


def tone(N, s, v):
    if not v: return None
    c = collections.Counter(); [c.update({(x['st']['ins'] if s in (2, 8, 9) else x['st']['duty']): x['e'] - x['t']}) for x in v]; w = c.most_common(1)[0][0]; v = [x for x in v if (x['st']['ins'] if s in (2, 8, 9) else x['st']['duty']) == w]; v = sorted(v, key=lambda x: x['key']); return N.tone(s, v[len(v) // 2])


class Ref:
    """all passages of all reference songs, for one swing"""
    def __init__(self, W, feel):
        N = W.N; self.B = []; inv = {v: k for k, v in songs.GAMES.items()}
        for (g, n), m in W.MS.items():
            if any(o in g for o in OUT) or m.beats != 4 or m.nb < LEADLEN or g not in inv or any(x['drum'] for x in m.v.get(8, [])): continue
            if not hasattr(m, 'feel'): m.feel = arr.feel([x['t'] for v in m.v.values() for x in v])
            lp = m.loop or 0; st = sorted({b for b in range(lp % 4, m.nb - 3, 4)} | {b for b in range(lp, m.nb - 3, 4)}) or [0]
            for b in st:
                if b + 4 > m.nb: continue
                x = Block(m, b, N[g], feel); nv = x.nv; x.id = inv[g] + str(n); x.intro = bool(m.loop) and b < lp; x.edge = bool(m.loop) and b + 4 == lp
                if sum(x.n) + sum(x.nd) + sum(x.ln) >= 6 and nv >= 2: self.B.append(x)
        a = lambda k: np.array([getattr(x, k) for x in self.B]); self.dr, self.bass, self.comp, self.ch, self.n, self.nd, self.vo, self.ln = (a(k) for k in ('dr', 'bass', 'comp', 'ch', 'n', 'nd', 'vo', 'ln')); self.fq = np.array([x.fq for x in self.B]); self.feel = [x.feel for x in self.B]; self.rich = np.array([x.rich for x in self.B]); self.ids = [x.id for x in self.B]; self.song = np.unique(self.ids, return_inverse=True); self.at = np.array([x.b for x in self.B]); self.intro = a('intro'); self.edge = a('edge')


def cos(A, b, ax): return (A * b).sum(ax) / (np.sqrt((A * A).sum(ax) * (b * b).sum()) + 1e-9)


class Unit:
    """a passage of the DS song as numbers"""
    def __init__(self, A, W, Q, b, n):
        r = A.r; s = r.s; g = A.r.id[:2]; self.b, self.n = b, n; t0 = b * 192; t1 = t0 + n * 192; bank = s.r.get('bank') if s.r else None; sec = [x for x in A.sp['sec'] if b <= x['b0'] < b + n]; T = []; self.part = None
        for x in sec:
            if x['tune']: T += A.line(x['tune'], x['b0'], x['b1'])
        part = collections.Counter(x['tune'] for x in sec if x['tune']); self.part = part.most_common(1)[0][0] if part else None; tp = {A.names[x['tune']] for x in sec if x['tune']}; inb = lambda v: [x for x in v if t0 - 4 <= x['t'] < t1 - 4]; D = []
        for x in inb(r.D):
            d = Q.drum(g, bank, x['prog'], x['key']) if bank is not None else dict(k={36: 'K', 38: 'S', 42: 'H'}[x['key']], mid={36: 90., 38: 450., 42: 7000.}[x['key']], ln={36: .1, 38: .2, 42: .06}[x['key']], lo=.9 if x['key'] == 36 else .05, hi=.9 if x['key'] == 42 else .1)
            if d: D.append((x['t'] - t0, d['k'], min(1, .35 + .8 * x['vel'] * x['vol']), d))
        self.dr = hits([d[:3] for d in D], n); self.kit = {q: collections.Counter() for q in 'KSHC'}; self.ks = {}
        for _, k, w, d in D: k = 'K' if k == 'T' else 'S' if k == 'P' else k; self.kit[k][id(d)] += w; self.ks[id(d)] = d
        self.kit = {q: self.ks[c.most_common(1)[0][0]] if c else None for q, c in self.kit.items()}; R = {k: inb(v) for k, v in r.P.items()}; self.bass = grid([(x['t'] - t0, 1.) for x in ds.top(R.get(r.bass, []))], n); rest = [k for k in R if k not in tp and k != r.bass and R[k]]; self.comp = grid([(x['t'] - t0, .4 + .6 * min(1, x['vel'] * x['vol'] / .5)) for k in rest for x in R[k]], n)
        self.ch = np.array([tpl(r.ch[min(len(r.ch) - 1, b * 4 + i)]) for i in range(4 * n)]); bar = lambda v: np.array([sum(1 for x in v if q * 192 - 4 <= x['t'] - t0 < q * 192 + 188) for q in range(n)], float); self.nacc = bar([x for k in rest + [r.bass] for x in ds.top(R.get(k, []))]); self.nd = bar([dict(t=d[0] + t0) for d in D]); self.ln = bar(T); self.quiet = not D and not T
        self.vo = np.array([min(4., sum(max(0, min(x['e'], t0 + q * 192 + 192) - max(x['t'], t0 + q * 192)) for k in R for x in R[k] if x['t'] < t0 + q * 192 + 192 and x['e'] > t0 + q * 192) / 192) for q in range(n)]); tn = lambda k, v: Q.tone(g, bank, k[1], int(np.median([x['key'] for x in v]))) if bank is not None and v else None
        k = A.names[self.part] if self.part else None; self.tone = tn(k, R[k]) if k else None; self.btone = tn(r.bass, R.get(r.bass)); q = max(rest, key=lambda k: len(R[k]), default=None); self.ctone = tn(q, R[q]) if q else None


class Track:
    def __init__(self, W, Q, ref, k, used=None, now=()):
        self.k, self.W = k, W; A = W.plan(k); self.A = A; r = A.r; s = r.s; self.lb = 0 if s.loop is None else max(0, int(round((s.ls - r.lead) / 192))); st, lab = songs.passages(r, self.lb); self.feel = A.feel; self.ref = R = ref[A.feel]
        lab = self.split(st, lab); self.st, self.lab = st, lab; self.U = [Unit(A, W, Q, b, n) for b, n in st]; self.q = songs.frames(s.bpm); self.X = np.array([self.score(u) for u in self.U]); ids, inv = R.song; self.ids = ids; self.inv = inv; u = np.array([(used or {}).get(i, 0) for i in ids]) * -.04 + np.array([.15 * (i in now) for i in ids]); self.bias = u; self.now = set(now); S = np.full((len(st), len(ids)), -9.); [np.maximum.at(S[i], inv, self.X[i]) for i in range(len(st))]; self.S = S; self.w = np.array([n / 4 for _, n in st]) * (2 if r.nb <= 8 else 1)
    def split(self, st, lab):
        """a track that is one and the same section all through: the repeats count as sections of their own (the music grows from one to the next)"""
        if len(set(lab)) >= 3 or len(st) < 4: return lab
        return [z * 100 + (i // 2 if len(st) >= 8 else i // max(1, len(st) // 2)) for i, z in enumerate(lab)]

    def score(self, u):
        R = self.ref; n = u.n; s = {}; f = 16 * n; N = len(R.B); has = u.dr.sum() > 0
        if has: a = R.dr[:, :f]; w = np.array([1.2, 1.2, .8, .5]); A, B = a * w, u.dr * w; per = [cos(A[:, i * 16:i * 16 + 16], B[i * 16:i * 16 + 16], (1, 2)) if B[i * 16:i * 16 + 16].sum() else (A[:, i * 16:i * 16 + 16].sum((1, 2)) < 1) * .8 for i in range(n)]; s['drums'] = .5 * cos(A, B, (1, 2)) + .5 * np.mean(per, 0)
        else: s['drums'] = .75 * np.exp(-R.nd[:, :n].mean(1) / 5)
        s['bass'] = cos(R.bass[:, :f], u.bass, 1) if u.bass.sum() else .5 * np.exp(-R.bass[:, :f].sum(1) / 8 / n); s['comp'] = cos(R.comp[:, :f], u.comp, 1) if u.comp.sum() else np.full(N, .4)
        C = R.ch[:, :4 * n]; h = np.max([(np.roll(C, k, 2) * u.ch).sum(2).mean(1) for k in range(12)], 0); s['harm'] = np.clip((h - .45) / .5, 0, 1); rat = lambda a, b, c: np.exp(-np.abs(np.log2((a + c) / (b + c))) * .9); s['busy'] = .6 * rat(R.n[:, :n].mean(1), min(40, u.nacc.mean()), 3) + .4 * rat(R.nd[:, :n].mean(1), u.nd.mean(), 3)
        s['voic'] = np.exp(-np.abs(R.vo[:, :n].mean(1) - min(3.6, u.vo.mean())) * .6); l = R.ln[:, :n].mean(1); s['tune'] = np.where(l > 0, .35 + .65 * rat(l, u.ln.mean(), 1.5), .0) if u.ln.sum() else np.where(l > 0, .25, 1.)
        s['lead'] = np.array([(.6 * sound.near(x.tone, u.tone) if u.ln.sum() else .3) + .25 * sound.near(x.btone, u.btone) + .15 * sound.near(x.ctone, u.ctone) for x in R.B]); s['kit'] = np.array([np.mean([sound.alike(x.kit[q], u.kit[q]) if x.kit[q] else .2 for q in 'KSHC' if u.kit[q]]) for x in R.B]) if has else np.full(N, .5)
        o = np.abs(np.log2(R.fq / self.q)); fl = np.array([0. if x == self.feel else -.9 if 's8' in (x, self.feel) else -.45 for x in R.feel]); s['time'] = 1 - np.minimum(1.6, np.maximum(0, o - .06) * 2.6) + fl
        s['form'] = np.where(R.edge, 1., np.where(R.intro, .7, .3)) if u.b < self.lb else np.where(R.intro, .1, .6); s['rich'] = R.rich; u.parts = s; return sum(WT[k] * v for k, v in s.items())

    # ---- the plan: one passage (index into J) for every passage of the DS song
    def ready(self, top=24, per=14):
        """the passages worth looking at, and how they get on with one another"""
        R = self.ref; W = self.w[:, None]; C = set(np.argsort(-((self.S * W).sum(0) + self.bias))[:top].tolist())
        for z in set(self.lab): g = np.array(self.lab) == z; C |= set(np.argsort(-((self.S[g] * W[g]).sum(0) + self.bias))[:per].tolist())
        C |= {i for i, x in enumerate(self.ids) if x in self.now}; J = np.flatnonzero(np.isin(self.inv, list(C))); self.J = J; self.X2 = self.X[:, J] * W; self.sj = self.inv[J]; self.aj = R.at[J]; n = len(J); self.gj = np.array([self.ids[s][:2] for s in self.sj]); gj = np.unique(self.gj, return_inverse=True)[1]
        f = lambda dr, bs, cp: np.concatenate([(dr * np.array([1.2, 1.2, .8, .5])).reshape(len(dr), -1) * .8, bs * 1.1, cp * .8], 1); F = f(R.dr[J], R.bass[J], R.comp[J]); F /= np.linalg.norm(F, axis=1, keepdims=True) + 1e-9; self.cm = 1 - F @ F.T
        def like(k): T = np.array([x if x is not None else np.full(14, np.nan) for x in (getattr(R.B[j], k) for j in J)]); H, E = np.maximum(T[:, :10], -30), T[:, 10:]; return np.nan_to_num(np.exp(-(np.abs(H[:, None] - H[None]).mean(2) / 14 + np.abs(E[:, None] - E[None]).mean(2) / 22)), nan=.5)
        self.tn = like('tone'); self.bn = like('btone'); dg = gj[:, None] != gj[None]; ds_ = self.sj[:, None] != self.sj[None]
        self.link = []; m = len(self.U); L = self.lab
        for i in range(1, m): c = SWAP * (.35 if L[i] != L[i - 1] and self.st[i][0] % 8 in (self.lb % 8, (self.lb + 4) % 8) else 1); pt = self.U[i].part and self.U[i].part == self.U[i - 1].part; self.link.append(np.where(ds_, -(c + .15 * dg + (.3 * (1 - self.tn) if pt else 0) + .2 * (1 - self.bn)), GOON * (self.aj[None] == self.aj[:, None] + self.st[i - 1][1])))
        pad = lambda v, k: np.concatenate([v, np.tile(v, (4, 1) if v.ndim > 1 else 4)])[:k]; G = f(np.array([pad(u.dr, 64) for u in self.U]), np.array([pad(u.bass, 64) for u in self.U]), np.array([pad(u.comp, 64) for u in self.U])); G /= np.linalg.norm(G, axis=1, keepdims=True) + 1e-9; self.cd = 1 - G @ G.T
        q = np.array([[0 if i == k or L[i] == L[k] else 3. if abs(i - k) == 1 else 1. for k in range(m)] for i in range(m)]); q = q / np.maximum(1, q.sum(1, keepdims=True)) * self.w[:, None]; self.qd = (q + q.T) / 2 * CON; self.same = [[k for k in range(m) if k != i and L[k] == L[i]] for i in range(m)]
    def pen(self, c, d): return np.maximum(0, .85 * d - c) + .5 * np.maximum(0, c - d - .25)
    def vec(self, i, L):
        """value of every passage in place i while the others stay"""
        v = self.X2[i].copy(); m = len(L)
        if i: v += self.link[i - 1][L[i - 1]]
        if i + 1 < m: v += self.link[i][:, L[i + 1]]
        for k in range(m):
            if self.qd[i, k]: v -= self.qd[i, k] * self.pen(self.cm[L[k]], self.cd[i, k])
        for k in self.same[i]: v -= TIE * (self.sj != self.sj[L[k]])
        o = [L[k] for k in range(m) if k != i]; np.subtract.at(v, o, AGAIN); u = {self.sj[x] for x in o}; new = ~np.isin(self.sj, list(u)); return v + new * self.bias[self.sj] - MIX * ~np.isin(self.gj, list({self.gj[x] for x in o}))
    def raw(self, L):
        m = len(L); L = np.asarray(L); v = self.X2[np.arange(m), L].sum() + sum(self.link[i - 1][L[i - 1], L[i]] for i in range(1, m)); C = self.pen(self.cm[L][:, L], self.cd); v -= (self.qd * C).sum() / 2; v -= TIE * sum(self.sj[L[i]] != self.sj[L[k]] for i in range(m) for k in self.same[i] if k > i); v -= AGAIN * sum(n * (n - 1) / 2 for n in collections.Counter(L.tolist()).values()) + MIX * (len({self.gj[x] for x in L}) - 1); return float(v + sum(self.bias[s] for s in {self.sj[x] for x in L}))
    def settle(self, L, S):
        """passages of the songs S only, one place after the other until nothing gets better"""
        ok = np.isin(self.sj, list(S)); L = list(L)
        for _ in range(6):
            o = list(L)
            for i in range(len(L)): v = np.where(ok, self.vec(i, L), -99); L[i] = int(v.argmax())
            if o == L: break
        return L
    def curve(self, starts=3, most=8):
        """plans for every number of songs: {n: [(value, plan, value without the price of the songs)]}"""
        self.ready(); m = len(self.U); out = collections.defaultdict(dict); full = np.full((m, len(self.ids)), -99.); [np.maximum.at(full[i], self.sj, self.X2[i]) for i in range(m)]; Z = sorted(set(self.lab)); G = {z: [i for i in range(m) if self.lab[i] == z] for z in Z}
        def keep(L): n = len({self.sj[x] for x in L}); v = self.raw(L); out[n][tuple(L)] = (v - PRICE * (n - 1), L, v)
        for s in np.argsort(-(full.sum(0) + self.bias))[:starts]:
            L = [int(np.where(self.sj == s, self.X2[i], -99).argmax()) for i in range(m)]; L = self.settle(L, {s}); keep(L)
            for K in range(2, min(most, len(Z)) + 1):
                S = {self.sj[x] for x in L}; C = []; V = [self.vec(i, L) for i in range(m)]
                for z, g in G.items():                                           # one section to a new song
                    a = np.zeros(len(self.ids)); [a.__iadd__(b) for b in ()]
                    for i in g: b = np.full(len(self.ids), -99.); np.maximum.at(b, self.sj, V[i]); a += b - V[i][L[i]]
                    a[list(S)] = -99; C += [(float(a[c]), c, g) for c in np.argsort(-a)[:3]]
                for i in range(1, m):                                            # two neighbours together
                    if self.lab[i] != self.lab[i - 1]:
                        g = sorted(set(G[self.lab[i]] + G[self.lab[i - 1]])); a = np.zeros(len(self.ids))
                        for k in g: b = np.full(len(self.ids), -99.); np.maximum.at(b, self.sj, V[k]); a += b - V[k][L[k]]
                        a[list(S)] = -99; C += [(float(a[c]) + .3, c, g) for c in np.argsort(-a)[:2]]
                best = None
                for v, c, g in sorted(C, key=lambda x: -x[0])[:10]:
                    Q = list(L)
                    for i in g: Q[i] = int(np.where(self.sj == c, self.vec(i, Q), -99).argmax())
                    P = Q; Q = self.settle(Q, S | {c}); Q = Q if len({self.sj[x] for x in Q}) >= 2 else P; n = len({self.sj[x] for x in Q}); v = self.raw(Q); keep(Q)
                    if n >= 2 and (best is None or v > best[0]): best = (v, Q)
                if best is None: break
                L = best[1]
        return {n: sorted(d.values(), key=lambda x: -x[0]) for n, d in out.items()}
    def hear(self, a, own=()):
        """a plan really arranged -> (value, plan, passages, figures of check.py, settings). own: passages that keep the DS song's own bass line"""
        R = self.ref; L = [int(self.J[x]) for x in a]; P = [(R.ids[j], int(R.at[j])) for j in L]; t = self.W.T[self.k]; G = []
        for i in own:
            b, n = self.st[i]
            if G and G[-1][1] == b: G[-1][1] = b + n
            else: G.append([b, b + n])
        opt = [o for o in t['opt'] if o[0] != 'b'] + ['b%d-%d=ds' % (x + 1, y) for x, y in G]; self.W.T[self.k] = dict(t, opt=opt, **songs.plan(songs.text(P)))
        try: A, q = check.look(self.W, self.k, True)
        finally: self.W.T[self.k] = t
        n = len({m for m, _ in P}); v = (self.raw(a) - PRICE * (n - 1)) / self.w.sum(); g = lambda k, w, d=.5: w * (q[k] if np.isfinite(q[k]) else d)
        return v + 1.5 * q['chord'] - 4 * max(0, q['rub'] - .012) - .35 * max(0, min(3., q['voicem']) - q['voices']) + .6 * q['model'] + g('hits', 1.) + g('bass', .7) + g('back', .7) + g('busy', .6), P, L, q, opt

_R = None
TRY = 14                 # plans of a track that are really arranged (-try N)
def job(a):
    k, used, now = a; W, Q, ref = _R; t = Track(W, Q, ref, k, used, now); c = t.curve(3 if TRY < 20 else 12); more = len(set(t.lab)) > 1 and len(c) > 1; C = sorted((x for n, v in c.items() if n > 1 or not more for x in v[:max(5, TRY // 3)]), key=lambda x: -x[0])[:TRY]; H = []
    for x in C:
        H.append((*t.hear(x[1]), x[1])); low = [i for i, (j, u) in enumerate(zip(x[1], t.U)) if u.parts['bass'][t.J[j]] < .45 and u.bass.sum() >= 2 * u.n]
        if low: H.append((*t.hear(x[1], low), x[1]))
    v, P, L, q, opt, a = max(H, key=lambda x: x[0]); n = len({m for m, _ in P}); W2 = t.w.sum(); real = collections.defaultdict(float); [real.__setitem__(len({m for m, _ in h[1]}), max(real[len({m for m, _ in h[1]})], round(float(h[0]), 3))) for h in H]
    return k, dict(n=n, curve={n: round(float(max(x[2] for x in v) / W2), 3) for n, v in c.items()}, real=dict(real), plan=[(b, n, m, at) for (b, n), (m, at) in zip(t.st, P)], opt=opt, lab=t.lab, parts=[{k: round(float(v[j]), 2) for k, v in u.parts.items()} for u, j in zip(t.U, L)], score=float(np.average([t.X[i][j] for i, j in enumerate(L)], weights=t.w)), fig={k: round(float(q[k]), 3) for k in FIG}, heard=len(H), value=round(float(v), 3))


def prepare(cfg):
    global _R
    W = build.World(cfg); Q = W.Q; F = sorted({arr.Arr(ds.Read(W.ds[k]), dict(q=30, sec=[], donor=W.D)).feel for k in W.T if k in W.ds}); _R = (W, Q, None)
    with Pool(len(F)) as p: ref = dict(zip(F, p.map(_ref, F)))
    _R = (W, Q, ref); return _R
def _ref(f): return Ref(_R[0], f)


def show(W, r, v=False):
    for k, x in r.items():
        use = collections.Counter(i for _, _, i, _ in x['plan']); print('%-10s %-26s %2d sections %2d songs  hits %.2f bass %.2f back %.2f busy %.2f chord %.2f rub %.2f voices %.1f own %.2f  %s | by number of songs: %s' % (k, W.T[k]['title'][:26], len(set(x['lab'])), len(use), *(x['fig'][q] for q in ('hits', 'bass', 'back', 'busy')), x['fig']['chord'], x['fig']['rub'], x['fig']['voices'], x['fig']['model'], ' '.join('%s(%d)' % kv for kv in use.most_common()), ' '.join('%d: %.2f' % (n, c) for n, c in sorted(x['curve'].items()))))
        if v:
            for (b, n, i, a), z, p in zip(x['plan'], x['lab'], x['parts']): print('     %3d-%-3d %s  %-6s bar %3d  ' % (b + 1, b + n, chr(65 + z) if z < 26 else z, i, a + 1) + ' '.join('%s %.2f' % kv for kv in p.items()))


def main():
    global TRY
    a = sys.argv[2:]
    if '-try' in a: i = a.index('-try'); TRY = int(a[i + 1]); del a[i:i + 2]
    W, Q, ref = prepare(json.load(open(sys.argv[1]))); o = a[a.index('-o') + 1] if '-o' in a else None; want = [x for x in a if x[0] != '-' and x != o]; K = [k for k in W.T if k in W.ds and (not want or any(k.startswith(w) for w in want))]; used = {}
    if '-1' in a: main.own = {k: set(t['models']) for k, t in W.T.items()}; used = collections.Counter(i for v in main.own.values() for i in v)            # one more round from the plans that songs.py has
    for rnd in range(1 if want or '-1' in a else 2):
        with Pool(4) as p: r = dict(p.map(job, [(k, {i: n - (i in own.get(k, ())) for i, n in used.items()} if used else {}, W.T[k]['models']) for own in [getattr(main, 'own', {})] for k in K], chunksize=2))
        r = {k: r[k] for k in K}; main.own = {k: {i for _, _, i, _ in x['plan']} for k, x in r.items()}; used = collections.Counter(i for v in main.own.values() for i in v)
    show(W, r, '-v' in a); n = [len(v) for v in main.own.values()]; print('means', {q: round(float(np.nanmean([x['fig'][q] for x in r.values()])), 3) for q in FIG}); print('songs a track', np.mean(n).round(2), sorted(collections.Counter(n).items()), 'different songs', len(used), 'mean score', np.mean([x['score'] for x in r.values()]).round(3))
    if o: json.dump(r, open(o, 'w'))


if __name__ == '__main__': main()

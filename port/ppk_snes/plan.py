#!/usr/bin/env python3
"""plan.py [game:track ...] [-o plans.json] [-try N]: how many songs of Konami's SNES games every Pocket track needs as models, which ones, and where.

Every passage of a Pocket song (4 bars, with a letter for its music) is compared with every 4-bar passage of every reference song:
  drums    the same hits on the same sixteenths (low drums, snares, hats and cymbals apart), and sounds of the same kind
  bass     the same rhythm            comp   the same rhythm of the backing          harm  the same chord progression in any key
  busy     as many notes a bar        voic   as many voices at once                  tune  a lead where the original has a tune, as quick as the tune, with a sound like it
  time     close to the song's own tempo, the same swing                             rich  many voices at work
The plan of a track names a passage for every passage of the song. Its value:
  + what the passages score                                       + GOON where a model simply goes on
  - OUTSIDE for a passage from a game whose driver differs in a command or more from the one that plays the songs (world.MAIN are the six that don't)
  - CON where the song changes its backing and the models don't, or the other way round
  - SWAP for a change of model, more inside a section than between two, more again when the same tune gets another sound      - TIE when a section comes back on another song
  - MIX for every further game the models come from                - AGAIN for every pair of places with the same four bars
  - PRICE for every further model song
  - HERE, ALL, SPOT for models that other tracks already have: the tracks are planned in turns, each knowing what the others took, and then all once more
So a model song has to earn its place, and the number of songs is where one more stops paying. The best plans of every track are then really arranged (arrange.py), and the chords, rubs, rhythm and voices that
come out decide between them. Derived from port/nick_natsume/fit.py."""
import collections, json, math, os, sys, pickle
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from multiprocessing import Pool
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import arrange as arr, world, look, ppk, pocket, sound, ref, music as M
from world import tpl, grid, hits
from ds import top
PRICE, GOON, SWAP, CON, TIE, MIX, AGAIN, OUTSIDE = .20, .22, .20, 2.2, .35, .30, .05, .9
HERE, ALL, SPOT, MOST = .13, .012, .05, .85            # a passage loses this much for every other track of the same Pocket game modelled on its song, for every other track at all, for every other use of the same four bars; at most MOST
WT = dict(drums=1.3, kit=.35, bass=.8, comp=.5, harm=1.1, busy=.7, voic=.35, tune=.9, lead=.7, time=.9, form=.35, rich=.35)
FIG = ('hits', 'bass', 'back', 'busy', 'tune', 'chord', 'rub', 'rubds', 'voices', 'voicem', 'model')


# ---------------------------------------------------------------- the form of a song
def units(r, lb):
    """blocks of 4 bars counted from the loop point (the intro before it, the rest at the end), each with a label: the same label means the same music"""
    st = []; b = lb % 4
    if b: st.append((0, b))
    while b < r.nb: st.append((b, min(4, r.nb - b, (lb - b) if b < lb else 99))); b += st[-1][1]
    sig = []
    for a, n in st:
        s = set()
        for k, v in r.P.items():
            for x in v:
                if a * r.bt - 4 <= x['t'] < (a + n) * r.bt - 4: s.add((k, round((x['t'] - a * r.bt) / 12), x['key'] % 12))
        sig.append(s)
    lab = []; rep = []
    for i, s in enumerate(sig):
        best = max(((len(s & sig[j]) / max(1, len(s | sig[j])), j) for j in rep if st[j][1] == st[i][1]), default=(0, None))
        if best[0] >= .62: lab.append(lab[best[1]])
        else: lab.append(len(rep)); rep.append(i)
    return st, lab
def passages(r, lb):
    """the units that get a passage of a model each: short tracks go in steps of two bars"""
    st, lab = units(r, lb)
    if 4 < r.nb <= 8 and all(n == 4 for _, n in st): st = [(b + d, 2) for b, n in st for d in (0, 2)]; lab = [10 * z + d for z in lab for d in (0, 1)]
    return st, lab
def seconds(r, tune, b0, b1, n=3):
    """the most tuneful other lines, best first, none of them the tune or one another again: [part]"""
    bt = r.bt; N = lambda k: [(round(x['t'] / 6), x['key'] % 12) for x in r.P[k] if b0 * bt - 4 <= x['t'] < b1 * bt - 4]; taken = [set(N(tune))] if tune else []; C = []; out = []
    for k in r.P:
        f = [r.F[k][b] for b in range(b0, b1)]
        if k in (tune, r.bass) or sum(1 for x in f if x) < max(1, (b1 - b0) * .5): continue
        C.append((np.mean([r.tune(k, b) + .4 * (x['loud'] - .5) for b, x in zip(range(b0, b1), f) if x]), k))
    for s, k in sorted(C, reverse=True):
        v = N(k)
        if s <= 1.35 or not v or any(np.mean([any((t + d, p) in T for d in range(0, 5)) for t, p in v]) > .6 for T in taken): continue      # a double or an echo
        out.append(k); taken.append(set(v))
        if len(out) == n: break
    return out
def layout(r, P, st, own=()):
    """P: a (Model, bar) for every passage; own: passages that keep the original bass line -> the plan for arrange.Arr"""
    ph = r.path(); L = {p: chr(65 + i) for i, p in enumerate(sorted(r.P, key=lambda p: -np.median([x['key'] for x in r.P[p]])))}; sec = []
    for i, ((b, n), (m, mb)) in enumerate(zip(st, P)):
        cuts = [b] + [c for c in range(b + 1, b + n) if c % 2 == 0 and ph[c // 2] != ph[(c - 1) // 2]]
        for c, e in zip(cuts, cuts[1:] + [b + n]):
            t = ph[c // 2]; key = (t, c, e)
            if not hasattr(r, 'sec2'): r.sec2 = {}
            if key not in r.sec2: r.sec2[key] = seconds(r, t, c, e)
            w = [L[k] for k in r.sec2[key]]; sec.append(dict(b0=c, b1=e, m=m, mb=mb + c - b, tune=L[t] if t else None, second=w[0] if w else None, more=w[1:], bass=L['bass'] if i in own and 'bass' in L else 'model'))
    d = direct(r)
    return dict(sec=sec, direct=d)
def direct(r):
    """stings of a few seconds, drums alone, a single line, a drone: no backing patterns"""
    s = r.s; secs = s.end / 2 / s.rate(); return not r.P or len(r.P) == 1 and not r.D or s.loop is None and secs < 3.6 or held(r)
def held(r):
    """a drone: three parts or more that hold their notes for two bars"""
    return not r.D and sum(sum(x['e'] - x['t'] for x in v if x['e'] - x['t'] >= 1.8 * r.bt) > .6 * r.nb * r.bt for v in r.P.values()) >= 3
def dies(W, k, n, p):
    """share of the half bars with notes in which a plan is (nearly) silent: sounds that fade under long notes"""
    import build, gaps, tempfile
    q = build.make(W, k, n, p)
    with tempfile.NamedTemporaryFile(suffix='.spc', dir='/dev/shm') as f: f.write(q['spc']); f.flush(); x, m, bad = gaps.one(((k, n), p['z'], dict(q, file=f.name, rep=0, loop=None)))
    return len(bad) / max(1, m)


# ---------------------------------------------------------------- how well a passage fits
class Ref:
    def __init__(self, B, main):
        self.B = B; a = lambda k: np.array([getattr(x, k) for x in B]); self.dr, self.bass, self.comp, self.ch, self.n, self.nd, self.vo, self.ln = (a(k) for k in ('dr', 'bass', 'comp', 'ch', 'n', 'nd', 'vo', 'ln')); self.fq = a('fq'); self.feel = [x.feel for x in B]; self.rich = a('rich'); self.ids = [x.id for x in B]; self.at = a('b'); self.intro = a('intro'); self.edge = a('edge'); u = sorted(set(self.ids)); d = {x: i for i, x in enumerate(u)}; self.song = u, np.array([d[x] for x in self.ids]); self.out = np.array([x[0] not in main for x in u]) * OUTSIDE
def cos(A, b, ax): return (A * b).sum(ax) / (np.sqrt((A * A).sum(ax) * (b * b).sum()) + 1e-9)


class Unit:
    """a passage of the Pocket song as numbers"""
    def __init__(self, A, b, n):
        r = A.r; k0 = r.s.k; bt = r.bt; be = r.beats; S = 4 * be * n; self.b, self.n = b, n; t0 = b * bt; t1 = t0 + n * bt; ph = r.path(); tp = collections.Counter(ph[c // 2] for c in range(b, b + n) if ph[c // 2]); self.part = tp.most_common(1)[0][0] if tp else None; inb = lambda v: [x for x in v if t0 - 4 <= x['t'] < t1 - 4]; D = [(x['t'] - t0, x['k'], min(1, .35 + .8 * x['vel'] * x['vol']), x) for x in inb(r.D)]; self.dr = hits([d[:3] for d in D], S); T = [x for c in range(b, b + n) if ph[c // 2] for x in top(r.P[ph[c // 2]]) if c * bt - 4 <= x['t'] < (c + 1) * bt - 4]
        kit = {q: collections.Counter() for q in 'KSHC'}; ks = {}
        for _, k, w, x in D: k = 'K' if k == 'T' else 'S' if k == 'P' else k; kit[k][str(x['prog'])] += w; ks[(k, str(x['prog']))] = x
        self.kit = {q: pocket.drum(k0, ks[(q, c.most_common(1)[0][0])]) if c else None for q, c in kit.items()}; R = {k: inb(v) for k, v in r.P.items()}; self.bass = grid([(x['t'] - t0, 1.) for x in top(R.get(r.bass, []))], S); rest = [k for k in R if k not in tp and k != r.bass and R[k]]; self.comp = grid([(x['t'] - t0, .4 + .6 * min(1, x['vel'] * x['vol'] / .5)) for k in rest for x in R[k]], S)
        self.ch = np.array([tpl(r.ch[min(len(r.ch) - 1, b * be + i)]) for i in range(be * n)]); bar = lambda v: np.array([sum(1 for x in v if q * bt - 4 <= x['t'] - t0 < q * bt + bt - 4) for q in range(n)], float); self.nacc = bar([x for k in rest + [r.bass] for x in top(R.get(k, []))]); self.nd = bar([dict(t=d[0] + t0) for d in D]); self.ln = bar(T); self.quiet = not D and not T
        self.vo = np.array([min(4., sum(max(0, min(x['e'], t0 + q * bt + bt) - max(x['t'], t0 + q * bt)) for k in R for x in R[k] if x['t'] < t0 + q * bt + bt and x['e'] > t0 + q * bt) / bt) for q in range(n)]); tn = lambda v: pocket.tone(k0, v); self.tone = tn(R[self.part]) if self.part else None; self.btone = tn(R.get(r.bass)); q = max(rest, key=lambda k: len(R[k]), default=None); self.ctone = tn(R[q]) if q else None


class Track:
    def __init__(self, W, refs, k, n, z=1, used=None):
        self.id = '%s:%02d' % (k, n); self.W = W; s = ppk.Song(k, n, z); r = self.r = ppk.Read(s); self.lb = 0 if s.loop is None else max(0, int(round((s.ls - r.lead) / r.bt))); st, lab = passages(r, self.lb); A = arr.Arr(r, dict(sec=[])); self.feel = A.feel; self.ref = R = refs[(A.feel, r.beats)]; lab = self.split(st, lab); self.st, self.lab = st, lab; self.U = [Unit(A, b, n) for b, n in st]; self.q = 60 / (s.rate() * 60 / 24); self.X = np.array([self.score(u) for u in self.U]); ids, inv = R.song; self.ids = ids; self.inv = inv
        if used: a, b, c = used; pen = np.array([HERE * a.get(i, 0) + ALL * b.get(i, 0) for i in ids])[inv] + SPOT * np.array([c.get((i, int(t)), 0) for i, t in zip(R.ids, R.at)]); self.pen0 = np.minimum(MOST, pen); self.X = self.X - self.pen0
        self.bias = np.zeros(len(ids)); S = np.full((len(st), len(ids)), -9.); [np.maximum.at(S[i], inv, self.X[i]) for i in range(len(st))]; self.S = S; self.w = np.array([n / 4 for _, n in st]) * (2 if r.nb <= 8 else 1)
    def split(self, st, lab):
        """a track that is one and the same section all through: the repeats count as sections of their own (the music grows from one to the next)"""
        if len(set(lab)) >= 3 or len(st) < 4: return lab
        return [z * 100 + (i // 2 if len(st) >= 8 else i // max(1, len(st) // 2)) for i, z in enumerate(lab)]
    def score(self, u):
        R = self.ref; n = u.n; s = {}; be = self.r.beats; B4 = 4 * be; f = B4 * n; N = len(R.B); has = u.dr.sum() > 0
        if has: a = R.dr[:, :f]; w = np.array([1.2, 1.2, .8, .5]); A, B = a * w, u.dr * w; per = [cos(A[:, i * B4:i * B4 + B4], B[i * B4:i * B4 + B4], (1, 2)) if B[i * B4:i * B4 + B4].sum() else (A[:, i * B4:i * B4 + B4].sum((1, 2)) < 1) * .8 for i in range(n)]; s['drums'] = .5 * cos(A, B, (1, 2)) + .5 * np.mean(per, 0)
        else: s['drums'] = .75 * np.exp(-R.nd[:, :n].mean(1) / 5)
        s['bass'] = cos(R.bass[:, :f], u.bass, 1) if u.bass.sum() else .5 * np.exp(-R.bass[:, :f].sum(1) / 8 / n); s['comp'] = cos(R.comp[:, :f], u.comp, 1) if u.comp.sum() else np.full(N, .4)
        C = R.ch[:, :be * n]; h = np.max([(np.roll(C, k, 2) * u.ch).sum(2).mean(1) for k in range(12)], 0); s['harm'] = np.clip((h - .45) / .5, 0, 1); rat = lambda a, b, c: np.exp(-np.abs(np.log2((a + c) / (b + c))) * .9); s['busy'] = .6 * rat(R.n[:, :n].mean(1), min(40, u.nacc.mean()), 3) + .4 * rat(R.nd[:, :n].mean(1), u.nd.mean(), 3)
        s['voic'] = np.exp(-np.abs(R.vo[:, :n].mean(1) - min(3.6, u.vo.mean())) * .6); l = R.ln[:, :n].mean(1); s['tune'] = np.where(l > 0, .35 + .65 * rat(l, u.ln.mean(), 1.5), .0) if u.ln.sum() else np.where(l > 0, .25, 1.)
        s['lead'] = np.array([(.6 * sound.near(x.tone, u.tone) if u.ln.sum() else .3) + .25 * sound.near(x.btone, u.btone) + .15 * sound.near(x.ctone, u.ctone) for x in R.B]); s['kit'] = np.array([np.mean([sound.alike(x.kit[q], u.kit[q]) if x.kit[q] else .2 for q in 'KSHC' if u.kit[q]]) for x in R.B]) if has else np.full(N, .5)
        o = np.abs(np.log2(R.fq / self.q)); fl = np.array([0. if x == self.feel else -.9 if 's8' in (x, self.feel) else -.45 for x in R.feel]); s['time'] = 1 - np.minimum(1.6, np.maximum(0, o - .06) * 2.6) + fl
        s['form'] = np.where(R.edge, 1., np.where(R.intro, .7, .3)) if u.b < self.lb else np.where(R.intro, .1, .6); s['rich'] = R.rich; u.parts = s; return sum(WT[k] * v for k, v in s.items()) - R.out[R.song[1]]

    # ---- the plan: one passage (index into J) for every passage of the song
    def ready(self, top=24, per=14):
        R = self.ref; W = self.w[:, None]; C = set(np.argsort(-((self.S * W).sum(0) + self.bias))[:top].tolist())
        for z in set(self.lab): g = np.array(self.lab) == z; C |= set(np.argsort(-((self.S[g] * W[g]).sum(0) + self.bias))[:per].tolist())
        J = np.flatnonzero(np.isin(self.inv, list(C))); best = (self.X[:, J]).max(0)
        if len(J) > 900: J = np.sort(J[np.argsort(-best)[:900]])
        self.J = J; self.X2 = self.X[:, J] * W; self.sj = self.inv[J]; self.aj = R.at[J]; n = len(J); self.gj = np.array([self.ids[s][0] for s in self.sj]); ng = lambda a: a[:, None] != a[None]; be = self.r.beats; f = lambda dr, bs, cp: np.concatenate([(dr * np.array([1.2, 1.2, .8, .5])).reshape(len(dr), -1) * .8, bs * 1.1, cp * .8], 1); F = f(R.dr[J], R.bass[J], R.comp[J]); F /= np.linalg.norm(F, axis=1, keepdims=True) + 1e-9; self.cm = 1 - F @ F.T
        def like(k): T = np.array([x if x is not None else np.full(14, np.nan) for x in (getattr(R.B[j], k) for j in J)]); Hh, E = np.maximum(T[:, :10], -30), T[:, 10:]; return np.nan_to_num(np.exp(-(sum(np.abs(Hh[:, i, None] - Hh[None, :, i]) for i in range(10)) / 140 + sum(np.abs(E[:, i, None] - E[None, :, i]) for i in range(4)) / 88)), nan=.5)
        self.tn = like('tone'); self.bn = like('btone'); dg = ng(self.gj); ds_ = ng(self.sj); self.link = []; m = len(self.U); L = self.lab
        for i in range(1, m): c = SWAP * (.35 if L[i] != L[i - 1] and self.st[i][0] % 8 in (self.lb % 8, (self.lb + 4) % 8) else 1); pt = self.U[i].part and self.U[i].part == self.U[i - 1].part; self.link.append(np.where(ds_, -(c + .15 * dg + (.3 * (1 - self.tn) if pt else 0) + .2 * (1 - self.bn)), GOON * (self.aj[None] == self.aj[:, None] + self.st[i - 1][1])))
        full = 16 * be; pad = lambda v: np.concatenate([v] + [v] * 4)[:full] if len(v) else np.zeros((full,) + v.shape[1:]); G = f(np.array([pad(u.dr) for u in self.U]), np.array([pad(u.bass) for u in self.U]), np.array([pad(u.comp) for u in self.U])); G /= np.linalg.norm(G, axis=1, keepdims=True) + 1e-9; self.cd = 1 - G @ G.T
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
                    a = np.zeros(len(self.ids))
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
        """a plan really arranged -> (value, [(song, bar)], passages, figures of look.py, passages with the original bass)"""
        R = self.ref; L = [int(self.J[x]) for x in a]; P = [(R.ids[j], int(R.at[j])) for j in L]; A = arr.Arr(self.r, layout(self.r, [(self.W.M[i], b) for i, b in P], self.st, own)); A.events(); q = look.look(A, (grid, hits)); n = len({m for m, _ in P}); v = (self.raw(a) - PRICE * (n - 1)) / self.w.sum(); g = lambda k, w, d=.5: w * (q[k] if np.isfinite(q[k]) else d)
        return v + 1.5 * q['chord'] - 4 * max(0, q['rub'] - .012) - 12 * max(0, q['rub'] - q['rubds'] - .03) - .35 * max(0, min(3.5, q['voicem']) - q['voices']) + .6 * q['model'] + g('hits', 1.) + g('bass', .7) + g('back', .7) + g('busy', .6), P, L, q, list(own)


_R = None
TRY = 12
def job(a):
    k, n, used = a; W, refs = _R; best = None
    try:
        bpm = ppk.Song(k, n).rate() * 60 / 24; Z = (1, 2) if bpm < 80 else (1,)
        for z in Z:
            t = Track(W, refs, k, n, z, used); c = t.curve(most=1 if direct(t.r) else 8); more = len(set(t.lab)) > 1 and len(c) > 1; C = sorted((x for q, v in c.items() if q > 1 or not more for x in v[:max(4, TRY // 3)]), key=lambda x: -x[0])[:TRY]; Hh = []; slow = direct(t.r) and t.r.P and np.median([x['e'] - x['t'] for v in t.r.P.values() for x in v if x['vel'] * x['vol'] > .4] or [0]) >= 96
            if slow:                                                              # long notes: does the sound last? the best passage of each of many songs
                t.ready(160, 60); o = np.argsort(-t.X2.sum(0)); f = [int(o[i]) for i in sorted(np.unique(t.sj[o], return_index=True)[1])][:130]; C = [(0, (j,) * len(t.U), 0) for j in f]
            for x in C:
                Hh.append((*t.hear(x[1]), x[1])); low = [i for i, (j, u) in enumerate(zip(x[1], t.U)) if u.parts['bass'][t.J[j]] < .5 and u.bass.sum() >= 2 * u.n]
                if low: Hh.append((*t.hear(x[1], low), x[1]))
            if slow: Hh = [(h[0] - 6 * dies(W, k, n, dict(z=z, own=h[4], plan=[(b, m, '%d:%d' % i, at) for (b, m), (i, at) in zip(t.st, h[1])])), *h[1:]) for h in Hh]
            v, P, L, q, own, a = max(Hh, key=lambda x: x[0])
            if best is None or v > best['value'] + .1: best = dict(value=round(float(v), 3), z=z, n=len({m for m, _ in P}), plan=[(b, m, '%d:%d' % i, at) for (b, m), (i, at) in zip(t.st, P)], own=own, lab=t.lab, parts=[{k2: round(float(v2[j]), 2) for k2, v2 in u.parts.items()} for u, j in zip(t.U, L)], score=float(np.average([t.X[i][j] for i, j in enumerate(L)], weights=t.w)), fig={f: round(float(q[f]), 3) for f in FIG}, heard=len(Hh), bpm=round(bpm * z, 1), beats=t.r.beats)
    except Exception as e:
        import traceback; return (k, n), dict(err=repr(e) + traceback.format_exc()[-600:])
    return (k, n), best
def prepare(sets=world.MAIN + world.OTHER):
    global _R
    W = world.World(sets); _R = (W, {k: Ref(v, world.MAIN) for k, v in W.R.items()}); return _R


def main():
    """-o file: where the plans go (tracks that are not planned now keep theirs, and count); -rounds N: how often every track is planned (default 2); -direct: only the stings"""
    global TRY
    a = sys.argv[1:]; opt = {}
    for k, d in (('-try', TRY), ('-rounds', 2), ('-o', None)):
        if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
        else: opt[k] = d
    lone = '-direct' in a; a = [x for x in a if x != '-direct']; TRY = int(opt['-try']); o = opt['-o']; J = [(k, i + 1) for k in ppk.GAMES for i in range(len(ref.L[k]))]; J = [(k, n) for k, n in J if not a or '%s:%d' % (k, n) in a or k in a]; prepare(); ppk.learned(); res = {}; J = [x for x in J if direct(ppk.Read(ppk.Song(*x)))] if lone else J
    own = {(x.split(':')[0], int(x.split(':')[1])): v for x, v in json.load(open(o)).items() if 'plan' in v} if o and os.path.exists(o) else {}
    [own.pop(x, None) for x in J]; use = lambda v: ({tuple(map(int, q[2].split(':'))) for q in v['plan']}, {(tuple(map(int, q[2].split(':'))), q[3]) for q in v['plan']})
    def used(x):
        here, every, spot = collections.Counter(), collections.Counter(), collections.Counter()
        for (g, n), v in own.items():
            if (g, n) == x: continue
            m, p = use(v); every.update(m); spot.update(p)
            if g == x[0]: here.update(m)
        return here, every, spot
    order = sorted(J, key=lambda x: (x[1] * .6180339 % 1, x[0])); step = 24                  # all games side by side, 24 tracks at a time
    with Pool(4) as p:
        for turn in range(int(opt['-rounds'])):
            for i in range(0, len(order), step):
                for x, r in p.imap_unordered(job, [(*x, used(x)) for x in order[i:i + step]]):
                    res[x] = r
                    if 'err' in r: print(x, r['err'], flush=True)
                    else: own[x] = r
                print('round', turn + 1, min(len(order), i + step), 'of', len(order), file=sys.stderr, flush=True)
    R = {'%s:%d' % x: res[x] for x in J}; ok = [r for r in R.values() if 'plan' in r]; print('tracks', len(ok), 'means', {q: round(float(np.nanmean([x['fig'][q] for x in ok])), 3) for q in FIG}, 'value', round(np.mean([x['value'] for x in ok]), 3), 'score', round(np.mean([x['score'] for x in ok]), 3))
    c = collections.Counter(p[2] for x in ok for p in x['plan']); g = collections.Counter(); [g.update({int(i.split(':')[0]): n}) for i, n in c.items()]; z = sum(g.values()); print('songs a track', collections.Counter(x['n'] for x in ok), 'different songs', len(c), 'double time', sum(x['z'] == 2 for x in ok)); print('games', {world.SHORT[i]: round(n / z, 3) for i, n in g.most_common()}, 'from the six %.3f' % (sum(n for i, n in g.items() if i in world.MAIN) / z))
    if len(J) <= 12:
        for x, r in R.items(): print(x, {k: v for k, v in r.items() if k not in ('parts', 'plan')}); [print('   %3d-%-3d' % (p[0] + 1, p[0] + p[1]), l, p[2], p[3] + 1, q) for p, l, q in zip(r.get('plan', []), r.get('lab', []), r.get('parts', []))]
    if o: old = json.load(open(o)) if os.path.exists(o) else {}; old.update(R); json.dump(old, open(o, 'w'))


if __name__ == '__main__': main()

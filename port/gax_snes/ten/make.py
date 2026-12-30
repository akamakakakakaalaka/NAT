"""GAX songs arranged for the SNES sound chip each game with the sounds and habits of its own ten SNES games (picks.json, pal.py).
usage: make.py <work dir> <game part> [song part] [-o out dir]      one game (or song) -> MP3 files and a log
The tune, the chords, the bass line, the beat and every note's attack, decay and release come from the GBA; sounds, stereo picture, echo, grooves, fills, comping figures, bass rhythms and vibrato from the SNES games."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import sys, json, math, pickle, glob, ctypes, zlib, collections, subprocess, re, types, numpy as np
H0 = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(H0), H0]
import env as EN, notes as NT, snd as SN, parts as PT, ride as RD
import restyle as RS
from pat import grp
from aff import A as AF, SUST
FPS = 59.7275; FS = 32000; SPT = FS / FPS
NAME = {int(i): n for i, n in json.load(open(H0 + '/picks.json'))['names'].items()}
KEYS = dict(K=36, S=38, H=42, O=46, C=49, R=51, T=45)


class Palette:
    """sounds, bars and echo of a game's own ten SNES games (pal.py)"""
    def __init__(p, W, game):
        q = pickle.load(open(W + '/ten/pal/%s.pkl' % game, 'rb')); p.game = game; p.ten = q['ten']; p.S = q['S']; p.map = q['map']; p.E = q['E']; p.kit = {k: v[0] for k, v in q['kit'].items()}; p.sure = {k: v[1] for k, v in q['kit'].items()}; p.pad = q['pad']; p.X = {}; p.L = {}; p.full = {}
        RS.PAT = q['pat']; RS.HOME = {}; p.pat = [dict(g, home=i) for i in p.ten for g in RS.pats(i)]; e = q['echo'] or (4, 58, 34)
        d, f, v = float(np.clip(e[0], 2.6, 6)), float(np.clip(e[1], 34, 76)), float(np.clip(e[2], 20, 46)); p.echo = {m: (int(round(np.clip(d + a, 2, 7))), int(np.clip(f * b, 24, 84)), int(np.clip(v * c, 16, 54))) for m, a, b, c in (('slow', .8, 1.22, 1.28), ('mid', 0, 1, 1), ('busy', -.8, .78, .72))}
        p.dsp = ctypes.CDLL(W + '/ten/dsp.so'); p.dsp.render.restype = ctypes.c_int
    def pcm(p, h):
        if h not in p.X:
            x, ls = SN.unroll(p.S[h]['brr'], p.S[h]['loop']); m = abs(x.astype(int)).max() or 1; p.X[h] = ((x * (30000 / m)).astype(np.int16), ls)       # as if packed at full scale
        return p.X[h]
    def loud(p, h, k, a):
        """loudness of a sample at a key through an envelope, full volume"""
        q = (h, int(round(k / 2)), a)
        if q not in p.L:
            x, ls = p.pcm(h); r = lambda k: min(4., 2 ** ((k - p.S[h]['m0']) / 12)); ar, a2 = a; t = EN.ATT[ar & 15]; t = t if t > .003 else 0.; y = SN.play(x, len(x), ls, 4096 * r(q[1] * 2), int(14000 + t * FS)).astype(float) / 32768; z = np.arange(len(y)) / FS
            c = np.interp((z - t) * FPS, np.arange(EN.T) + .5, 10 ** (EN.DB[EN.ENV.index((ar & 0xf0, a2))] / 20)) * (np.minimum(1, (z + 1 / FS) / t) if t else 1)          # the decay starts when the attack is up
            if h not in p.full: p.full[h] = NT.loud(SN.play(x, len(x), ls, 4096, 14000).astype(float) / 32768, FS)
            p.L[q] = max(NT.loud(y * c, FS), .1 * p.full[h])                                     # no sound is turned up by more than 20 dB
        return p.L[q]


LONG = 10 ** 6; HOLD = 200                                                # a held note stays at the level it has after this many ticks


class Voice:
    """an instrument of the song on its SNES sample"""
    def __init__(v, P, x, e, h, shift, drum):
        v.P = P; v.x = x; v.e = e; v.h = h; v.drum = drum; s = P.S[h]; v.s = s; v.native = s['m0'] + 12 * math.log2(s['med'] / 4096) + shift; v.c = {}; v.gm = int(e['P'][:128].argmax()); v.dk = int(e['P'][128:].argmax()); v.scaled = x.env is None
    def shape(v, k, n):
        """envelope for a note at key k, n ticks long: adsr, software steps, last audible tick (LONG: it sounds as long as it is held), error in dB"""
        b = int(round(k / 4)); q = (b, 24 if n <= 24 else 60 if n <= 60 else 120 if n <= 120 else 200)
        if q not in v.c:
            r = 2 ** ((k - v.s['key']) / 12) if not v.drum else 2 ** ((k - (v.s['m0'] + 12 * math.log2(v.s['med'] / 4096))) / 12); raw = EN.stretch(v.s['raw'].astype(float), r, v.s['loop'] >= 0); w = np.asarray(v.x.shape, float)
            if v.scaled and not v.drum: d = 2 ** (np.clip(k - v.x.midi, -18, 18) / 12); w = np.interp(np.arange(EN.T) * d, np.arange(len(w)), w)
            a1, a2, c, err = EN.fit(w, raw, q[1]); z = EN.db(w, -60); i = np.nonzero(z > -36)[0]; aud = int(i[-1]) + 1 if len(i) else 6; m = max(3, len(z) // 4); e = z[-m:].mean(); f = max(0., (z[-2 * m:-m].mean() - e) / m)
            if e > -34: aud = LONG if f * FPS < 1.5 else int(min(LONG - 1, len(z) + (36 + e) / f))                          # still sounding when the measurement ended
            y = EN.db(raw, -60) if v.s['loop'] < 0 else None
            if y is not None: i = np.nonzero(y > -45)[0]; aud = min(aud, int(i[-1]) + 2 if len(i) else 6)
            v.c[q] = ((a1, a2), EN.soften(c, q[1]) if err > 1.6 else [], aud, err)
        return v.c[q]


def tune(N, X):
    """every instrument on the song's own semitone grid, A = 440 Hz: samples of the GBA games are often some cents out"""
    by = collections.defaultdict(list)
    for n in N: by[n['u']].append(n)
    F = {}
    for u, L in by.items():
        w = np.array([n['a'] * min(60, n['z'] - n['t']) for n in L]); z = (w * np.exp(2j * np.pi * np.array([n['k'] for n in L]))).sum() / w.sum(); F[u] = (float(np.angle(z) / 2 / np.pi), float(w.sum()), abs(z))
    c = sum(w * np.exp(2j * np.pi * f) * (.2 + X[u].u['clear']) for u, (f, w, z) in F.items()); g = float(np.angle(c) / 2 / np.pi); H = np.zeros(12); amb = []
    for u, L in by.items():
        d = (F[u][0] - g + .5) % 1 - .5; F[u] = d
        if abs(d) > .34: amb.append(u); continue
        for n in L: n['k0'] = n['k']; n['k'] = float(round(n['k'] - g - d)); H[int(n['k']) % 12] += n['a'] * min(60, n['z'] - n['t'])
    for u in amb:                                                        # half-way between two keys: the one that fits the rest of the song
        L = by[u]; o = []
        for s in (-1, 1):
            ks = [round(n['k'] - g - F[u]) + (1 if s > 0 and F[u] > 0 else -1 if s < 0 and F[u] < 0 else 0) for n in L]; o.append((sum(H[k % 12] * n['a'] * min(60, n['z'] - n['t']) for k, n in zip(ks, L)) * (1 + .15 * (abs(F[u]) < .45 and ((s < 0) == (F[u] > 0)))), s, ks))
        ks = max(o)[2]
        for k, n in zip(ks, L): n['k0'] = n['k']; n['k'] = float(k)
    return g


def roles(N, V, end):
    """bass, lead, backing, copies: {instrument: role}, weight"""
    by = collections.defaultdict(list)
    for n in N: by[n['u']].append(n)
    I = {}
    for u, L in by.items():
        on = collections.Counter(int(n['t']) // 2 for n in L); k = np.array([n['k'] for n in L]); d = np.array([min(48, n['z'] - n['t']) for n in L]); a = np.array([n['a'] for n in L]); T = np.zeros(int(end) // 30 + 2, bool)
        for n in L: T[int(n['t']) // 30:int(min(n['z'], end)) // 30 + 1] = True
        I[u] = dict(n=len(L), med=float(np.median(k)), poly=len(L) / len(on), w=float((a ** .7 * d).sum()), T=T, a=float(np.median(a)))
    R = {}; tot = sum(i['w'] for i in I.values()) or 1; low = [u for u, i in I.items() if i['med'] < 51 and i['poly'] < 1.35 and i['n'] >= 4]; wb = max([I[u]['w'] for u in low], default=0)
    for u in low:
        if I[u]['w'] > .15 * wb or I[u]['med'] < 45: R[u] = 'bass'
    s = lambda u: I[u]['w'] * (1 + .03 * (min(I[u]['med'], 84) - 60)) / I[u]['poly'] ** 1.5; C = sorted([u for u in I if u not in R], key=lambda u: -s(u)); cov = np.zeros(int(end) // 30 + 2, bool)
    for u in C:
        if I[u]['poly'] < 1.5 and I[u]['med'] >= 50 and (not cov.any() or (s(u) > .3 * s(C[0]) and (I[u]['T'] & cov).sum() < .35 * I[u]['T'].sum())): R[u] = 'lead'; cov |= I[u]['T']
        else: R[u] = 'back'
    if C and 'lead' not in R.values(): R[C[0]] = 'lead'
    return R, I, tot


def echoes(N):
    """notes of tracker echo channels: a channel that repeats another one later and softer; doublings at the same moment -> marks n['cp']"""
    C = collections.defaultdict(list)
    for n in N: C[n['ch']].append(n)
    K = list(C); gone = set(); info = []
    for b in K:
        if len(C[b]) < 5: continue
        for a in K:
            if a == b or a in gone: continue
            at = collections.defaultdict(list)
            for n in C[a]: at[(n['k'], n['u'])].append(n['t']); at[n['k']].append(n['t'])
            cnt = collections.Counter(); same = 0
            for n in C[b]:
                for t in at.get(n['k'], ()):
                    if -.5 <= n['t'] - t <= 48: cnt[round(n['t'] - t)] += 1
            if not cnt: continue
            d = cnt.most_common(1)[0][0]; near = sum(v for k, v in cnt.items() if abs(k - d) <= (1 if d < 5 else 2)); la = np.median([n['a'] for n in C[a]]); lb = np.median([n['a'] for n in C[b]])
            if near < .8 * len(C[b]) or lb > la * 1.03 or (abs(lb - la) <= .03 * la and str(b) < str(a) and d < 2): continue
            gone.add(b); info.append(d); own = np.mean([(n['k'], n['u']) in at for n in C[b]]) > .7
            for n in C[b]: n['cp'] = 'echo' if d >= 2 else 'twin' if own else 'layer'
            break
    return info


def view(N, D, V, R):
    """the song in the terms of the older helpers: notes with class c, drums (tick, GM key, level)"""
    M = [dict(t=n['t'], z=n['z'], k=n['k'], c=V[n['u']].gm if V[n['u']].gm < 112 else 48, e=n['u'], a=n['a']) for n in N if not n.get('cp')]
    return M, sorted((d['t'], KEYS[d['cls']] if d['cls'] else V[d['u']].dk, d['a']) for d in D)


def note(t, z, k, a, h, prio, pan, role, rel=6., **q): return dict(dict(t=t, z=z, k=float(k), a=a, h=h, prio=prio, pan=pan, role=role, rel=rel, bend=[], vol=[(t, 1.)], lim=1e9, add=1), **q)


class Extra:
    """what the ten games would add: hats and shakers over a bare beat, fills, comping figures, pads, bass rhythms"""
    def __init__(x, P, song, N, D, V, R, I, seed):
        x.P = P; x.info = {}; x.end = song['end']; M, B = view(N, D, V, R); x.M = M; x.B = B; b = [u for u in R if R[u] == 'bass']; bu = max(b, key=lambda u: I[u]['w']) if b else None; x.bu = bu; x.seed = seed
        try: x.G = RS.Grid(dict(rows=song['rows']), M, B, song['end'], (V[bu].gm if bu and V[bu].gm < 112 else 48, bu, 0) if bu else None) if len(M) + len(B) > 20 else types.SimpleNamespace(ok=False)
        except Exception as e: x.G = types.SimpleNamespace(ok=False); x.info['grid'] = repr(e)[:60]
        x.ok = x.G.ok and .9 < getattr(x.G, 'dur', 0) < 6
        if x.ok: x.ch = PT.chords(M, song['end'], x.G.dur * FPS / 4) if M else []; x.chd = x.G.chord(x.ch); x.nb = x.G.pos(song['end'] - 1)[0] + 1; x.info.update(bar=round(x.G.dur, 2), S=x.G.S)
        x.bars = collections.defaultdict(list)
        if x.ok:
            for t, k, a in B: q, s = x.G.pos(t); x.bars[q].append((s, grp(k), k, a, t))
        x.alive = np.zeros(int(song['end']) + 8)
        for n in N: x.alive[int(n['t']):int(min(n['z'], song['end']))] += 1
    def match(x):
        """the SNES song whose kick and snare bars come closest"""
        if not x.ok or not x.bars: return None
        c = collections.Counter(frozenset((s, g) for s, g, *_ in L if g in 'KS') for L in x.bars.values()); c = {q: n for q, n in c.items() if len(q) >= 2}
        if not c or not any(g == 'K' for q in c for _, g in q): return None
        best = None
        for g in x.P.pat:
            if g['S'] != x.G.S or not .6 < g['dur'] / x.G.dur < 1.65 or not g['db']: continue
            pick = {}; tot = 0
            for q, n in c.items():
                o = []
                for j, (m, p, ev) in enumerate(g['db']):
                    k = frozenset(y for y in p if y[1] in 'KS')
                    if not k: continue
                    d = (len(q - k) + .7 * len(k - q)) / (len(q) + len(k)); top = sum(y[1] in 'HORP' for y in p); o.append((d - .02 * math.log(m + 1) - .02 * min(8, top), j))
                if not o: break
                pick[q] = min(o); tot += n * pick[q][0]
            else:
                e = tot / sum(c.values()) + .25 * abs(math.log(g['dur'] / x.G.dur))
                if best is None or e < best[0]: best = (e, g, pick)
        return best
    def groove(x, V):
        """hats, shakers, rides from the SNES song's own bars where the GBA beat is only kick and snare; fills and a crash at the turn of eight bars"""
        m = x.match(); o = []
        if not m: return o
        e, g, pick = m; ks = [L for L in x.bars.values() if any(s[1] in 'KS' for s in L)]; bare = np.mean([sum(s[1] in 'HORP' for s in L) < 3 for L in ks]); ref = np.median([s[3] for L in ks for s in L if s[1] in 'KS']); x.info.update(groove=g['song'], home=NAME[g['home']], gfit=round(e, 2), bare=round(float(bare), 2)); lv = {}
        for _, _, ev in g['db']:
            for s, k, h, p, l in ev: lv.setdefault(grp(k), []).append(l)
        lv = {k: float(np.median(v)) for k, v in lv.items()}; AMP = dict(H=.36, O=.36, R=.33, P=.33, T=.75, S=.8, C=.7)
        hit = lambda t, h, p, r, a, pan: note(t, t + 40, x.P.S[h]['m0'] + 12 * math.log2((p if p > x.P.S[h]['med'] / 8 else x.P.S[h]['med']) / 4096), a, h, 1.6 if r in 'HORP' else 3., pan, 'drum', drum=1, g=r)
        if e < .42 and bare > .5:
            for b, L in x.bars.items():
                q = frozenset((s, w) for s, w, *_ in L if w in 'KS')
                if q not in pick or sum(s[1] in 'HORP' for s in L) >= 3: continue
                for s, k, h, p, l in g['db'][pick[q][1]][2]:
                    r = grp(k); t = x.G.tick(b, s)
                    if r in 'HORP' and h in x.P.S and 0 <= t < x.end: o.append(hit(t, h, p, r, ref * AMP[r] * float(np.clip(l / lv[r], .5, 1.3)), .45 if r in 'HO' else -.5)); x.info['hats'] = x.info.get('hats', 0) + 1
        F = []                                                           # fills: bars that end in toms or snares and are rare in their song
        for gg in x.P.pat:
            if gg['S'] != x.G.S or not .6 < gg['dur'] / x.G.dur < 1.65: continue
            for n, p, ev in gg['db']:
                q = [y for y in ev if y[0] >= x.G.S * 3 // 4 and grp(y[1]) in 'TS' and y[2] in x.P.S]
                if n <= 2 and 3 <= len(q) <= 7 and len({y[2] for y in q}) >= 2: F.append((abs(math.log(gg['dur'] / x.G.dur)), len(F), q))
        F = [f[2] for f in sorted(F)[:6]]; own = np.mean([any(s[1] == 'T' for s in L) for L in ks]); c = max(('C', 'R'), key=lambda r: 0 if r != 'C' else 1)
        if F and own < .3 and x.nb >= 12:
            q0 = min(x.bars); f = F[x.seed % len(F)]
            for b in range(q0 + 7, x.nb, 8):
                if b in x.bars and b + 1 in x.bars and not any(s[1] == 'T' for s in x.bars[b]) and len(x.bars[b]) >= 3:
                    for s, k, h, p, l in f: o.append(hit(x.G.tick(b, s), h, p, 'T', ref * .62 * float(np.clip(l / lv.get(grp(k), 1.), .6, 1.2)), float(np.clip((60 - k) / 14 * .4, -.4, .4))))
                    x.info['fills'] = x.info.get('fills', 0) + 1
                    if x.P.sure['C'] > .15 and not any(s[1] == 'C' for s in x.bars[b + 1]): h = x.P.kit['C']; o.append(hit(x.G.tick(b + 1, 0), h, x.P.S[h]['med'], 'C', ref * .5, -.3))
        return o
    def figure(x, V, R, ref):
        """a comping figure of one of the ten games on the song's own chords, where the GBA track leaves room"""
        if not x.ok or x.nb < 8 or not x.ch: return []
        sure = np.mean([c[4] > .66 and c[5] >= 2 for c in x.ch]); x.info['chords'] = round(float(sure), 2); act = float(x.alive[:int(x.end)].mean()); x.info['voices'] = round(act, 1)
        if sure < .4 or act > 4.2: return []
        C = []
        for g in x.P.pat:
            if g['S'] != x.G.S or not .65 < g['dur'] / x.G.dur < 1.55: continue
            for v in g['back']:
                h = v['h']
                if v['lead'] or v['inn'] < .8 or v['n'] < max(4, .3 * g['nb']) or not 50 <= v['med'] <= 82 or h not in x.P.S or not x.P.S[h]['pitched'] or x.P.S[h]['clear'] < .8 or v['poly'] > 3.2: continue
                C.append((v['inn'] + .3 * min(1, v['n'] / g['nb']) - .5 * abs(math.log(g['dur'] / x.G.dur)) - .05 * max(0, v['ons'] - 8), len(C), g, v))
        C = sorted(C, reverse=True)[:6]
        if not C: return []
        _, _, g, v = C[x.seed % len(C)]; bl = [v['bars'][b] for b in sorted(v['bars'])]; bl = bl[:len(bl) // 4 * 4][:8] or bl; lm = float(np.median([y[4] for b in bl for y in b])) or 1; o = []; busy = np.array([x.alive[max(0, x.G.tick(b, 0)):max(1, x.G.tick(b + 1, 0))].mean() if x.G.tick(b, 0) < x.end else 9 for b in range(x.nb)])
        for b in range(x.nb):
            if not .5 < busy[b] <= 4.6: continue
            for s, d, dg, ky, l, c in bl[b % len(bl)]:
                t = x.G.tick(b, s); z = x.chd(t + 1)
                if not 0 <= t < x.end or not z or z[4] < .66 or z[5] < 2 or dg >= 3: continue
                pc = (z[2] + (PT.MAJ if z[3] == 'maj' else PT.MIN)[dg]) % 12; kk = min((pc + 12 * e for e in range(3, 8)), key=lambda q: abs(q - min(ky, 76)))
                o.append(note(t, max(t + 3, min(x.end, x.G.tick(b, s + min(d, x.G.S)))), kk, ref * .36 * float(np.clip(l / lm, .6, 1.3)), v['h'], 1.2, (-1) ** x.seed * .65, 'fig', rel=8., layer=1))
        if o: x.info.update(figure=g['song'], fhome=NAME[g['home']], fnotes=len(o))
        return o
    def pad(x, V, R, ref):
        """soft strings on the chords when nothing in the song is held"""
        if not x.ok or x.nb < 6 or not x.ch: return []
        held = sum((n['z'] - n['t']) for n in x.M if n['c'] in SUST and n['z'] - n['t'] > 40) / max(1, x.end)
        if held > .5 or np.mean([c[4] > .7 and c[5] >= 2 for c in x.ch]) < .5 or x.alive[:int(x.end)].mean() > 3.6: return []
        h = x.P.pad; o = []; run = []
        if h is None: return []
        for c in x.ch:
            if c[4] < .66 or c[5] < 2: run.append(None); continue
            if run and run[-1] and run[-1][2:4] == c[2:4] and run[-1][1] >= c[0] - 1: run[-1] = (run[-1][0], c[1]) + run[-1][2:]
            else: run.append(tuple(c[:4]))
        last = [64, 69]
        for c in run:
            if not c: continue
            t0, t1, r, q = c; pcs = [(r + i) % 12 for i in (PT.MAJ if q == 'maj' else PT.MIN)]; o2 = []
            for p, pc in zip(last, (pcs[1], pcs[2])): k = min((pc + 12 * e for e in range(4, 7)), key=lambda q: abs(q - p)); o2.append(k)
            if len(set(o2)) < 2: o2[1] += 12
            last = [min(max(k, 58), 76) for k in o2]
            for j, k in enumerate(o2): o.append(note(t0, max(t0 + 4, t1 - 2), k, ref * .24, h, 1., (-.7, .7)[j], 'pad', rel=14., layer=1, slow=1))
        if o: x.info['pad'] = len(o)
        return o
    def bass(x, N, V):
        """a bass note held through the bar over a beat is struck again in a bass rhythm of the ten games that sits on the kick"""
        if not x.ok or x.bu is None: return N
        L = sorted([n for n in N if n['u'] == x.bu and not n.get('cp')], key=lambda n: n['t']); bar = x.G.dur * FPS; C = [q for g in x.P.pat if g['S'] == x.G.S and .6 < g['dur'] / x.G.dur < 1.6 for n, q, l in g['bass'] if 2 <= len(q) <= 6 and q[0][0] == 0 and all(y[2] in (0, 12) for y in q)]; done = 0; out = []; ids = set()
        if not C or not L: return N
        for n in L:
            b, s = x.G.pos(n['t']); K = {y[0] for y in x.bars.get(b, ()) if y[1] == 'K'}
            if n['z'] - n['t'] < .7 * bar or s != 0 or len(K) < 2 or n['bend'] and max(abs(v) for _, v in n['bend']) > .4 or V[n['u']].shape(n['k'], 100)[2] < 30: continue
            q = max(C, key=lambda q: (len({y[0] for y in q} & K) - .6 * len({y[0] for y in q} - K), -len(q))); hit = len({y[0] for y in q} & K) - .6 * len({y[0] for y in q} - K)
            if hit < 1.4: continue
            ids.add(id(n)); done += 1; t1 = n['z']
            for bb in range(b, b + 1 + int((t1 - n['t'] - 2) // bar)):
                for i, (st, d, iv) in enumerate(q):
                    t = x.G.tick(bb, st); nx = x.G.tick(bb, q[i + 1][0]) if i + 1 < len(q) else x.G.tick(bb + 1, 0)
                    if t < t1 - 3: out.append(dict(n, t=t, z=min(t1, max(t + 4, min(nx - 1, x.G.tick(bb, st + d)))), k=n['k'] + (iv if n['k'] + iv < 60 else 0), a=n['a'] * (1. if i == 0 else .9), vol=[(t, 1.)], bend=[], rel=min(n['rel'], 5.), lim=1e9))
        if done: x.info['bassbars'] = done
        return [n for n in N if id(n) not in ids] + out


def cast(P, game, X, N, D, I):
    """a sample of the palette for every instrument; two different sounds of a song do not share one if another fits nearly as well"""
    V = {}; used = {}; W = collections.Counter()
    for n in N: W[n['u']] += n['a'] ** .7 * min(48, n['z'] - n['t'])
    for d in D: W[d['u']] += d['a'] ** .7 * 10
    for u, _ in W.most_common():
        e = P.E[(game, u)]; L = P.map[(game, u)]
        if not X[u].drum:                                   # a sample cannot be read more than four times as fast: one that reaches the notes goes first
            K = np.array([n['k'] for n in N if n['u'] == u]); L = sorted(L, key=lambda c: -(c[1] - .3 * float((K - P.S[c[0]]['m0'] > 23.9).mean()))) if len(K) else L
        b = L[0]
        for c in L:
            if c[1] < L[0][1] - .06: break
            o = used.get(c[0])
            if o is None or float(P.E[(game, o)]['P'][:216] @ AF[:216, :216] @ e['P'][:216]) > .55: b = c; break
        used.setdefault(b[0], u); V[u] = Voice(P, X[u], e, b[0], b[2], X[u].drum)
    return V


def vibrato(n, k0):
    """delayed vibrato on a held note of the tune, as the ten games play it: 5.7 Hz, 15 cents"""
    t = n['t']; o = []
    for i in range(14, int(n['z'] - t)): o.append((t + i, .15 * min(1, (i - 14) / 14) * math.sin(2 * math.pi * 5.7 * (i - 14) / FPS)))
    return o


def arrange(P, g, X, s):
    """one song -> list of chip notes over the whole performance"""
    s = trim(s); r = NT.song(g, X, s); N, D = r['N'], r['D']; game = g['game']; seed = zlib.crc32((game + s['title']).encode()); info = dict(title=s['title'], file=s['file'])
    if not N and not D: return None, info
    info['tune'] = round(tune(N, X), 2) if N else 0; V = cast(P, game, X, N, D, None); R, I, tot = roles([n for n in N], V, r['end']) if N else ({}, {}, 1); info['echo'] = echoes(N)
    x = Extra(P, dict(rows=r['rows'], end=r['end']), N, D, V, R, I, seed); info['ext'] = x.info; N = x.bass(N, V); ref = float(np.median([n['a'] for n in N if R.get(n['u']) == 'lead' and not n.get('cp')] or [n['a'] for n in N] or [d['a'] for d in D])); act = x.alive[:int(r['end'])].mean(); o = []
    bk = sorted([u for u in R if R[u] == 'back'], key=lambda u: -I[u]['w']); PAN = {u: (-.6, .6, -.35, .35, -.75, .75)[i % 6] * (1 if seed & 1 else -1) for i, u in enumerate(bk)}; LP = {u: (0, .3, -.3)[i % 3] for i, u in enumerate([u for u in R if R[u] == 'lead'])}
    tail = []                                                            # a phrase sample still running when the song jumps back goes on over the start of the loop
    for n in r['tail']:
        L = [m['k'] - m['k0'] for m in N if m['u'] == n['u'] and 'k0' in m]
        if L: tail.append(dict(n, k=float(round(n['k'] + np.median(L)))))
    for n in N + tail:
        u = n['u']; role = R[u]; v = V[u]; pan = 0. if role == 'bass' else LP[u] if role == 'lead' else PAN[u]; pr = dict(bass=4.5, lead=5., back=3.)[role]; cp = n.get('cp')
        if cp == 'echo': pr = 1.4; pan = -pan if abs(pan) > .1 else .7
        elif cp: pr = .8 if cp == 'twin' else 2.; pan = -pan if abs(pan) > .1 else pan
        if role == 'back' and n['a'] > ref * 1.6 and act > 2: n['a'] = ref * 1.6
        q = dict(n, h=v.h, prio=pr, pan=pan, role=role, v=v)
        if role == 'lead' and not cp and v.gm in SUST and not 16 <= v.gm <= 20 and n['z'] - n['t'] > 26 and not any(abs(b) > .08 for _, b in n['bend']): q['bend'] = vibrato(n, n['k'])
        o.append(q)
    at = collections.defaultdict(list)                                   # the same key struck at the same moment by several channels: one of them carries it
    for q in o: at[(int(round(q['t'])), q['k'])].append(q)
    for L in at.values():
        L.sort(key=lambda q: (-q['prio'], -q['a']))
        for q in L[1:]:
            if not q.get('cp'): q['cp'] = 'twin'; q['prio'] = .8
    cl = {}
    for d in D + [d for d in r['tail hits'] if d['u'] in V]:
        v = V[d['u']]; k = grp(KEYS[d['cls']] if d['cls'] else v.dk); h = P.kit[d['cls']] if d['cls'] else v.h; key = P.S[h]['m0'] + 12 * math.log2(P.S[h]['med'] / 4096) if d['cls'] else v.native + (float(np.clip(d['k'] - v.x.midi, -14, 14)) if v.x.u['midi'] is not None and not v.x.u['fixed'] else 0)
        if v.e['P'][128:].sum() < .3 and not d['cls']: k = 'P'
        pan = dict(K=0., S=0., H=.45, O=.45, C=-.5, R=-.5, T=float(np.clip((v.native - key) / 12, -.5, .5)), P=(-.55, .55, .3)[zlib.crc32(repr(d['u']).encode()) % 3])[k]; q = (int(round(d['t'])), h)
        n = note(d['t'], d['t'] + min(d['room'], max(200, d['aud'])), key, d['a'], h, dict(K=4.6, S=4.7, H=2.2, O=2.4, C=3.2, R=2.3, T=3.4, P=2.1)[k], pan, 'drum', drum=1, g=k, v=v if not d['cls'] else None, add=0, lim=d['t'] + d['room'], ch=None, gch=d.get('ch'))
        if q in cl:
            if cl[q]['a'] < n['a']: cl[q].update(n)
            continue
        cl[q] = n; o.append(n)
    add = x.groove(V) if D else []; fig = x.figure(V, R, ref) if N else []; pad = x.pad(V, R, ref) if N and not fig else []; o += add; lay = fig + pad
    if act <= 4.4 and N:                                                 # the tune doubled a little out of tune, a moment later, from the other side
        for n in [n for n in o if n['role'] == 'lead' and not n.get('cp')]:
            t = n['t'] + 1.5
            if n['z'] - t > 3: lay.append(dict(n, t=t, det=.07, a=n['a'] * .4, prio=.6, pan=-.8 if n['pan'] >= 0 else .8, vol=[(max(t, a), b) for a, b in n['vol']], layer=1))
        info['double'] = 1
    # performance: the song, then its loop once or more (from the loop point the game has); what the SNES games add on top comes in the second time
    E = r['end']; LS, once = form(s, N, D, E); o = [n for n in o if n['t'] < E or not once]; times = 1; sec = E / FPS; fade = 0 if once else 7.; full = min(E, max([n['z'] for n in o] + [0]) + 40) if once else E
    if not once:
        ls = (E - LS) / FPS; times = 1 if sec > 100 else 1 + max(1, int(math.ceil((32 if sec < 28 else 20) / ls - .2))) if ls < 28 else 2; full = E + (times - 1) * (E - LS) + fade * FPS
    info.update(once=bool(once), times=times, sec=round(sec, 1), loop=round(LS / FPS, 1), act=round(float(act), 1), roles={str(k): v for k, v in R.items()}); Q = []; c = 0
    on = {}                                                              # a note still held when the song jumps back goes on until its channel has the next one
    for n in s['notes']:
        if n['t'] >= LS - 1: on[n['ch']] = min(n['t'], on.get(n['ch'], 1e9))
    for n in o:
        ch = n.get('gch', n.get('ch')) if n['role'] == 'drum' else n.get('ch')
        if not once and ch is not None and n['t'] < E and n['src' if 'src' in n else 'role'] != 'riff' and n['z'] >= E - 1.5 and n['z'] - n['t'] > 30 and not (n['role'] == 'drum' and n.get('add')):
            x = (on[ch] - LS) if ch in on else full
            if x > 3: n['z'] = E + x; n['lim'] = n['z'] + 3
    while c * (E - LS) + (LS if c else 0) < full and c < 60:
        t0 = c * (E - LS)
        for n in o + (lay if c > 0 or times == 1 else []):
            if n.get('layer') and times == 1 and n['t'] < min(E / 3, 900): continue
            if c and n['t'] < LS - 1 or t0 + n['t'] >= full: continue
            m = dict(n); m['t'] += t0; m['z'] += t0; m['lim'] = n['lim'] + t0; m['bend'] = [(a + t0, b) for a, b in n['bend']]; m['vol'] = [(a + t0, b) for a, b in n['vol']]; Q.append(m)
        c += 1
        if once: break
    info['kits'] = sorted({v.h[:6] for v in V.values()}); info['err'] = round(float(np.mean([v.shape(v.x.midi, 40)[3] for v in V.values() if not v.drum] or [0])), 1)
    slow = not D or act < 3 and len(o) / sec < 7; busy = len(o) / sec > 16; info['set'] = 'slow' if slow else 'busy' if busy else 'mid'
    return dict(Q=Q, full=full + (0 if fade else 90), fade=fade, once=once, mood=info['set'], V=V), info


FIR = [12, 33, 43, 43, 19, -2, -13, -7]; WET = dict(lead=1, back=1, fig=1, pad=1, bass=0, drum=0)


def perform(P, A):
    """eight voices: who plays what, as register writes; -> stereo samples, statistics"""
    Q = sorted(A['Q'], key=lambda n: (round(n['t'], 1), -n['prio'])); vc = [dict(z=-1e9, end=-1e9, n=None) for _ in range(8)]; ev = []; H = {}; st = collections.Counter(); T0 = 400
    for n in Q:
        h = n['h']; s = P.S[h]; n['tt'] = max(0, n['t']); v = n.get('v'); d = n['z'] - n['t']; k = n['k']
        while 2 ** ((k - s['m0']) / 12) > 3.99: k -= 12
        n['key'] = k
        if v is not None and v.h == h: a, sw, aud, err = v.shape(k, max(d, 8))
        elif n.get('drum'): a, sw, aud = (0x8f, 0xe0), [], (min(200, s['life'][2] + 6))
        else:
            c = collections.Counter(); [c.update({y[0]: y[1]}) for u in s['uses'].values() for y in u['adsr']]; (a1, a2, _), _ = c.most_common(1)[0]
            a = (a1 | 0x80, a2) if a1 & 128 else (0x8f, 0xe0); a = (a[0] & 0xf0 | (max(a[0] & 15, 13) if not n.get('slow') else min(a[0] & 15, 9)), a[1]); sw, aud = [], 240 if s['loop'] < 0 else LONG
            if (a[0] & 0xf0, a[1]) not in EN.ENV: a = (0x8f, 0xe0)
        n['adsr'] = a; n['sw'] = sw; n['hold'] = aud == LONG and v is not None and v.h == h; n['z'] = min(n['z'], n['t'] + aud); n['fin'] = min(n['z'] + n['rel'], max(n['lim'], n['z'] + 1.5)); n['lo'] = n['a'] / P.loud(h, k, a)
    # allocation
    for n in Q:
        t = n['tt']; best = None
        for i, w in enumerate(vc):
            m = w['n']
            if m is None or w['end'] <= t + .3: c = (0, 0 if m is not None and m['h'] == h_(n) and m.get('ch') == n.get('ch') else 1, w['end'])
            elif w['z'] <= t + .3: c = (1, m['prio'], -(t - w['z']) / max(1, w['end'] - w['z']))
            elif m['prio'] < n['prio'] or (m['prio'] == n['prio'] and t - m['t'] > 20): c = (2, m['prio'], -(t - m['t']))
            else: continue
            if best is None or c < best[0]: best = (c, i)
        st['notes'] += 1
        if best is None: st['drop'] += 1; st['drop ' + n['role']] += 1; continue
        i = best[1]; w = vc[i]; m = w['n']
        if m is not None and w['end'] > t:
            if best[0][0] == 2: st['steal'] += 1; st['steal ' + m['role']] += 1
            m['fin'] = min(m['fin'], t); m['z'] = min(m['z'], t)
        n['i'] = i; vc[i] = dict(z=n['z'], end=n['fin'], n=n)
    P2 = [n for n in Q if 'i' in n]; G = 96 / max(1e-9, np.percentile([n['lo'] for n in P2], 97)); hs = sorted({n['h'] for n in P2}); ix = {h: j for j, h in enumerate(hs)}; pc = [P.pcm(h) for h in hs]; off = np.cumsum([0] + [len(p[0]) for p in pc])[:-1].astype(np.int32); ln = np.array([len(p[0]) for p in pc], np.int32); lp = np.array([p[1] for p in pc], np.int32); pcm = np.concatenate([p[0] for p in pc]); nn = int((A['full']) * SPT) + T0
    last = {}
    for n in P2: n['prev'] = last.get(n['i']); last[n['i']] = n
    def build(G):
        E = []
        for n in P2:
            i = n['i']; tk = lambda t: int(T0 + t * SPT); t0 = tk(n['tt']); pan = n['pan']; vl = min(1, 1 - pan); vr = min(1, 1 + pan); nrm = 1 / math.sqrt((vl * vl + vr * vr) / 2) ; base = n['lo'] * G * min(1.15, nrm); m = n['prev']
            if m is not None and tk(m['fin']) > t0 - 262: E.append((t0 - 262, 0, i, 5, 0, 0))
            p0 = 4096 * 2 ** ((n['key'] + n.get('det', 0) - P.S[n['h']]['m0']) / 12); E.append((t0, 1, i, 1, int(round(p0)), 0)); L = lambda g: (int(np.clip(round(base * vl * g), 0, 127)), int(np.clip(round(base * vr * g), 0, 127))); wet = WET[n['role']] or (n['role'] == 'drum' and n.get('g') in 'SCP' and A['mood'] == 'slow'); a = n['adsr']; cur = {}
            sw = [(n['tt'] + t, 10 ** (g / 20)) for t, g in n['sw']]; vv = [(t, g) for t, g in n['vol']]; pts = sorted({t for t, _ in sw} | {t for t, _ in vv} | {n['tt']}); pv = None
            for t in pts:
                if t >= n['z'] and t > n['tt']: break
                g1 = [g for q, g in sw if q <= t]; g2 = [g for q, g in vv if q <= t]; x = L((g1[-1] if g1 else 1.) * (g2[-1] if g2 else vv[0][1] if vv else 1.))
                if x != pv: E.append((tk(t), 2, i, 2, *x)); pv = x
            E += [(t0, 3, i, 3, a[0] | a[1] << 8, 0), (t0, 4, i, 6, int(bool(wet)), 0), (t0, 5, i, 0, ix[n['h']], 0)]; pb = None
            if n['hold'] and n['z'] - n['tt'] > HOLD: E.append((tk(n['tt'] + HOLD), 6, i, 3, a[0] | (a[1] & 0xe0) << 8, 0))         # sustain rate 0
            for t, b in n['bend']:
                if n['tt'] < t < n['fin']:
                    p = int(round(p0 * 2 ** (b / 12)))
                    if p != pb: E.append((tk(t), 6, i, 1, p, 0)); pb = p
                elif t <= n['tt'] and b: E.append((t0, 6, i, 1, int(round(p0 * 2 ** (b / 12))), 0))
            r = EN.release(max(1., n['rel'])) if n['fin'] > n['z'] + 1 else None; z = tk(n['z']); E.append((z, 7, i, 4, r, 0) if r else (max(t0 + 64, z - 200), 7, i, 5, 0, 0))
        E.sort(); return np.array([(max(0, t), i, op, a, b) for t, _, i, op, a, b in E], np.int32)
    e = P.echo[A['mood']]; ec = np.array([e[0], e[1], e[2], e[2]] + FIR, np.int32); C = ctypes.c_void_p; q = lambda a: a.ctypes.data_as(C)
    for _ in range(4):
        E = build(G); out = np.zeros(nn * 2, np.int16); clip = P.dsp.render(q(pcm), q(off), q(ln), q(lp), q(E), len(E), nn, 127, q(ec), 255, q(out), None); pk = abs(out.astype(int)).max()
        if clip > 3 or pk > 31500: G *= .72 if clip > 200 else .86; continue
        if pk < 17000 and _ < 2: G *= min(2.2, 26000 / max(1, pk)); continue
        break
    st['clip'] = clip; st['samples'] = len(hs); st['kb'] = int(sum(len(P.S[h]['brr']) for h in hs) / 1024); return out.reshape(-1, 2), dict(st)


def h_(n): return n['h']


def master(y, A):
    """fade, even loudness between tracks, peaks held under -1 dB"""
    y = y.astype(float) / 32768
    if A['fade']: k = int(A['fade'] * FS); y[-k:] *= (np.cos(np.linspace(0, math.pi, k)) * .5 + .5)[:, None] ** 1.2
    e = np.nonzero(np.abs(y).max(1) > .002)[0]
    if not len(e): return None
    y = y[max(0, e[0] - 400):e[-1] + int(.25 * FS)]; m = y.mean(1); c = np.concatenate([[0], np.cumsum(m ** 2)]); K = FS * 2 // 5; w = ((c[K:] - c[:-K]) / K)[::1600] if len(m) > FS else np.array([(m ** 2).mean()]); l = w[w > w.max() * .01]; r = math.sqrt(l.mean()); g = min(.16 / r, 1.35 / np.percentile(np.abs(y), 99.98)); y = y * g; p = np.abs(y).max(1); lim = .89
    if p.max() > lim:                                                    # soft limiter: 4 ms ahead, 60 ms back
        from scipy.ndimage import maximum_filter1d; q = maximum_filter1d(p, 257); g = np.minimum(1, lim / np.maximum(q, 1e-9)); a = math.exp(-1 / (.06 * FS)); from scipy.signal import lfilter; g = 1 - np.maximum(1 - g, lfilter([1 - a], [1, -a], 1 - g)); y = np.clip(y * np.convolve(g, np.hanning(65) / np.hanning(65).sum(), 'same')[:, None], -.98, .98)
    return y


def mp3(y, o, tags):
    a = ['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', '32000', '-ac', '2', '-i', '-', '-c:a', 'libmp3lame', '-q:a', '1']
    for k, v in tags.items(): a += ['-metadata', '%s=%s' % (k, v)]
    subprocess.run(a + [o], input=(y * 32767).astype('<i2').tobytes(), check=True)


def trim(s):
    """a song followed by empty patterns (the game stops or restarts it before): it ends with the pattern of its last note"""
    N = s['notes']; R = s['rows']; E = s['end']
    if len(N) < 30: return s
    l = max(n['t'] for n in N); b = [x[2] for i, x in enumerate(R) if i and x[0] != R[i - 1][0]]; e = next((t for t in b if t >= l + 1), E)
    if E - l < 8 * FPS or E - e < 8 * FPS or e < 20 * FPS or s.get('loop', 0) >= e: return s
    m = re.match(r'(?:(\d+):)?(\d+(?:\.\d+)?)', str(s['length'] or '')); tag = (int(m[1] or 0) * 60 + float(m[2])) if m else 0
    if tag and tag < l / FPS + 5: return dict(s, once=True)
    return dict(s, end=e, rows=[x for x in R if x[2] < e], notes=[dict(n, z=min(n['z'], e + 30), aud=min(n['aud'], e + 30)) for n in N])


def form(s, N, D, E):
    """loop point in ticks, and whether the piece plays only once (a jingle: nothing new after the loop point, a long silence at the end, or a length tag that says so)"""
    LS = float(s.get('loop') or 0); LS = LS if 0 < LS < E - 60 else 0.; T = sorted([n['t'] for n in N] + [d['t'] for d in D]); sec = E / FPS
    if not T: return LS, True
    if s.get('once') or (LS and not any(t >= LS - 1 for t in T)): return 0., True
    last = max([min(n['z'], E) for n in N] + [d['t'] + 12 for d in D]); m = re.match(r'(?:(\d+):)?(\d+(?:\.\d+)?)', str(s['length'] or '')); tag = (int(m[1] or 0) * 60 + float(m[2])) if m else 2 * sec
    if tag and tag < last / FPS + 4 and E - last > 1.5 * FPS: return 0., True                                          # the end is silence, and the tag knows
    return LS, bool(sec < 40 and (tag < 1.45 * sec or (sec < 11 and re.search(r'jingle|fanfare|victory|timeout|cunning|stage clear|level complete', s['title'], re.I)) or (sec < 26 and last < .8 * E and T[-1] < .7 * E) or len(set(T)) < 3))


def nice(S):
    """file names: as in the set if its files are named "01. Title", otherwise the track's own number or its place in the game"""
    F = [re.sub(r'\.(mini)?gsf$', '', s.get('file') or '') for s in S]
    if S and sum(bool(re.match(r'\d{2,3}\. \S', f)) for f in F) > .9 * len(F) and len(set(F)) == len(F): return F
    own = sum(bool(re.match(r'\d{1,3}\b', s['title'])) for s in S) > .7 * len(S); w = max(2, len(str(len(S)))); seen = set(); o = []
    for i, s in enumerate(S):
        a = re.sub(r'[\\/:*?"<>|\x00-\x1f]', '_', s['title']).strip() or 'Track'; n = a if own and re.match(r'\d{1,3}\b', a) else '%0*d %s' % (w, i + 1, a)
        if n.lower() in seen: n = '%s (%d)' % (n, i + 1)
        seen.add(n.lower()); o.append(n[:120].strip(' .'))
    return o


def game(W, name, out, part='', wav=False, every=1, only=None):
    P = Palette(W, name); g, X = NT.sounds(W, name, P.E); d = '%s/%s' % (out, name); os.makedirs(d, exist_ok=True); log = []; nm = nice(g['songs'])
    for i, s in enumerate(g['songs']):
        if (part and part.lower() not in s['title'].lower()) or i % every or (only is not None and i not in only): continue
        try:
            A, info = arrange(P, g, X, s); info['name'] = nm[i]; info['i'] = i
            if A is None: info['empty'] = 1; log.append(info); continue
            y, st = perform(P, A); info['st'] = st; y, info['ride'] = RD.ride(y, W, s['path'], A['fade'] or 4); y = master(y, A)
            if y is None: info['empty'] = 1; log.append(info); continue
            info['len'] = round(len(y) / FS, 1); f = '%s/%s.mp3' % (d, nm[i]); mp3(y, f + '.t.mp3', dict(title=s['title'], album=g['game'] + ' (SNES arrangement)', track=i + 1)); os.replace(f + '.t.mp3', f)
            if wav: np.save(f[:-4] + '.npy', (y * 32767).astype(np.int16))
        except Exception as e:
            import traceback; info = dict(title=s['title'], i=i, name=nm[i], fail=repr(e)[:200], tb=traceback.format_exc()[-900:])
        log.append(info)
    if not part and only is None: json.dump(log, open(d + '.json', 'w'), default=str)
    return log


if __name__ == '__main__':
    a = sys.argv[1:]; out = 'out/try'; wav = '-w' in a; a = [q for q in a if q != '-w']
    if '-o' in a: j = a.index('-o'); out = a[j + 1]; a = a[:j] + a[j + 2:]
    W = os.path.abspath(a[0]); os.chdir(os.path.dirname(W))
    for p in sorted(glob.glob(W + '/gba/*.pkl')):
        n = os.path.basename(p)[:-4]
        if a[1].lower() in n.lower():
            for r in game(W, n, out, a[2] if len(a) > 2 else '', wav): print(json.dumps({k: v for k, v in r.items() if k not in ('roles', 'kits')}, default=str)[:900])

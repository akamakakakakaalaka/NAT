"""Streamed music (one recording, no notes in the game) as songs with instruments: beat, stems written out as notes, a sound per stem with its measured attack, decay and release.
usage: stream.py <work dir> <game name> <file per song: stems .npz (st: 6 x n, 44.1 kHz; L: loop length)>=<title>=<path of the original> ...
Writes gba/<game>.pkl and ten/heard/<game>.pkl like the games with note data; the arranger then treats them the same way."""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, math, pickle, hashlib, collections, numpy as np
from scipy.signal import resample_poly
from multiprocessing import Pool
H0 = os.path.dirname(os.path.abspath(__file__)); R0 = os.path.dirname(os.path.dirname(os.path.dirname(H0))); sys.path[:0] = [H0, R0 + '/gax/gm', R0 + '/gax']
import bp, feats as F, heard as HD, phrase as PH
SR = 44100; S2 = 22050; FPS = 59.7275; STEMS = 'drums bass other vocals guitar piano'.split()


def level(y):
    """level per tick (22 ms window)"""
    c = np.concatenate([[0], np.cumsum(y.astype(float) ** 2)]); w = SR / FPS; n = int(len(y) / w); a = np.clip(((np.arange(n) - .15) * w).astype(int), 0, len(y)); b = np.clip(((np.arange(n) + 1.15) * w).astype(int), 0, len(y)); return np.sqrt((c[b] - c[a]) / np.maximum(1, b - a))


def flux(y, hop=220):
    """attack strength of the whole mix, 100 values a second"""
    w = 1024; z = np.pad(resample_poly(y, 1, 2), (w // 2, w)); n = int(len(y) / 2 / hop); A = np.abs(np.fft.rfft(np.lib.stride_tricks.sliding_window_view(z, w)[::hop][:n] * np.hanning(w), axis=1)); L = np.log1p(200 * A / A.max()); d = np.maximum(0, L[2:] - L[:-2]).mean(1); d = np.concatenate([[0, 0], d]); k = np.hanning(9); d = np.convolve(d, k / k.sum(), 'same'); m = np.convolve(d, np.ones(200) / 200, 'same'); return np.maximum(0, d - m) / (d.std() + 1e-9)


def beat(e, fps=S2 / 220):
    """beats of a played, slightly drifting tempo: strongest period, then the best chain of attacks (dynamic programming)"""
    n = len(e); f = np.fft.rfft(e, 4 * n); ac = np.fft.irfft(np.abs(f) ** 2)[:int(4 * fps)]; best = None; at = lambda p: float(np.interp(p, np.arange(len(ac)), ac)) / ac[0]; C = []
    for bpm in np.arange(62, 176, .25):
        p = 60 / bpm * fps; C.append(((at(p) + .5 * at(2 * p) + .5 * at(p / 2) + .4 * at(4 * p) + .4 * at(p / 4)) * math.exp(-.5 * (math.log2(bpm / 104) / .7) ** 2), bpm))
    C.sort(reverse=True); pick = []
    for q, b in C:
        if all(abs(math.log2(b / c)) > .04 for c in pick): pick.append(b)
        if len(pick) == 3: break
    for b in pick:
        p = 60 / b * fps; D = e.copy(); prev = np.full(n, -1); lo = int(p * .75); hi = int(p * 1.33); lag = np.arange(lo, hi); pen = -60 * np.log2(lag / p) ** 2
        for t in range(hi, n): c = D[t - lag] + pen; j = int(c.argmax()); D[t] += c[j]; prev[t] = t - lag[j]
        t = int(n - int(p * 1.5) + D[n - int(p * 1.5):].argmax()); B = [t]
        while prev[B[-1]] >= 0: B.append(prev[B[-1]])
        B = np.array(B[::-1]) / fps; q = float(np.mean([e[max(0, int(x * fps) - 1):int(x * fps) + 2].max() for x in B])) * (.55 + .45 * math.exp(-.5 * (math.log2(b / 104) / .6) ** 2)); h = [e[max(0, int(x * fps) - 1):int(x * fps) + 2].max() for x in (B[1:] + B[:-1]) / 2]
        if best is None or q > best[0]: best = (q, B, b, float(np.mean(h)))
    return best


def laid(e, grid, fps=S2 / 220):
    """beats of a song put together from recorded loops: long loops hold whole beats, cuts at least half or quarter ones; the best tempo that divides all of them"""
    g = np.asarray(grid, float); d = np.diff(g); n = len(e); f = np.fft.rfft(e, 4 * n); ac = np.fft.irfft(np.abs(f) ** 2)[:int(4 * fps)]; at = lambda p: float(np.interp(p, np.arange(len(ac)), ac)) / ac[0]; C = []; big = np.median(d[d > .75 * d.max()])
    for k in range(1, 257):
        p = big / k
        if not 60 / 180 <= p <= 60 / 58: continue
        q = d / p; r = np.where(q > 1.6, np.abs(q - np.round(q)), 2 * np.abs(q * 2 - np.round(q * 2)) / 2 + .02 * (np.abs(q - np.round(q)) > .1)); fit = float((r * np.sqrt(d)).sum() / np.sqrt(d).sum()); P = p * fps; v = (.35 + at(P) + .5 * at(2 * P) + .5 * at(P / 2) + .4 * at(4 * P) + .4 * at(P / 4)) * math.exp(-.5 * (math.log2(60 / p / 104) / .6) ** 2) * (1.25 if k in (4, 8, 16, 32) else 1. if k % 4 == 0 else .75) * math.exp(-(fit / .07) ** 2)
        C.append((v, p, k, round(fit, 3)))
    C.sort(reverse=True); p = C[0][1]; c = np.concatenate([[0], np.cumsum(np.maximum(.25, np.round(d / p * 4) / 4))]); m = int(round(c[-1])); c = c * m / c[-1] if m else c; return np.interp(np.arange(m + 1), c, g), float(p), [(round(60 / x[1], 1), x[2], round(x[0], 2), x[3]) for x in C[:3]]


def bars(P, T, fps):
    """rolls (time x keys) of like bars averaged: what comes back every time is music, the rest separation noise; T: bar lines in seconds"""
    n = len(P[0]); e = np.asarray(T) * fps; nb = len(e) - 1
    if nb < 2: return [p.copy() for p in P], [1]
    m = int(np.median(np.diff(e))); ix = [np.clip((e[b] + np.arange(m) / m * (e[b + 1] - e[b])).astype(int), 0, n - 1) for b in range(nb)]; A = [np.stack([p[i] for i in ix]) for p in P]; k = np.hanning(7); V = A[0].copy(); V = np.maximum(0, V - .2); V = np.apply_along_axis(lambda v: np.convolve(v, k, 'same'), 1, V); on = V.reshape(nb, -1).sum(1) > 1; V = V.reshape(nb, -1); V = V - V.mean(1, keepdims=True); V = V / (np.linalg.norm(V, axis=1, keepdims=True) + 1e-3); C = V @ V.T; out = [p.copy() for p in P]; R = []
    for b in range(nb):
        L = [c for c in range(nb) if on[b] and on[c] and C[b, c] > .55 or c == b]; R.append(len(L)); w = np.array([1.5 if c == b else 1. for c in L]); w /= w.sum()
        i = np.arange(max(0, int(e[b])), min(n, int(e[b + 1]))); j = np.clip(((i - e[b]) / (e[b + 1] - e[b]) * m).astype(int), 0, m - 1)
        for o, a in zip(out, A): o[i] = np.tensordot(w, a[L], 1)[j]
    return out, R


def song(a):
    j, p, title, path = a; d = np.load(p); st = d['st'].astype(float) / 32768; mix = d['x'].astype(float) / 32768; sec = st.shape[1] / SR; tot = np.sqrt((mix ** 2).mean()); info = dict(title=title)
    grid = d['grid'].tolist() if 'grid' in d else None; once = bool(d['once']) if 'once' in d else False
    if grid is None:                                    # an excerpt that fades in and out, three seconds each: undone, the arrangement has its own ending
        w = np.arange(len(mix)) / SR; g = np.clip(np.minimum(w, sec - w) / 3., .08, 1.); st = st / g; mix = mix / g
    if grid and len(grid) > 1: BT, P0, info['tempo'] = laid(flux(mix), grid); info['grid'] = len(grid) - 1
    else:
        _, BT, bpm, half = beat(flux(mix)); P0 = float(np.median(np.diff(BT)))
        while BT[0] > P0: BT = np.concatenate([[BT[0] - P0], BT])
        while BT[-1] < sec - P0 * .3: BT = np.concatenate([BT, [BT[-1] + P0]])
    pos = lambda t: np.interp(t, BT, np.arange(len(BT))) * 4 if BT[0] <= t <= BT[-1] else (t - BT[0]) / P0 * 4 if t < BT[0] else (len(BT) - 1 + (t - BT[-1]) / P0) * 4
    tim = lambda x: float(np.interp(x / 4, np.arange(len(BT)), BT)) if x / 4 <= len(BT) - 1 else float(BT[-1] + (x / 4 - len(BT) + 1) * P0); dr = st[0]; O = HD.onsets(resample_poly(dr, 1, 2)); G = {}; rd = math.sqrt((dr ** 2).mean()) / tot
    for k, n in enumerate(STEMS):
        if n == 'drums': continue
        y = st[k]; r = math.sqrt((y ** 2).mean())
        if r < .05 * tot: continue
        R = bp.raw(y / np.abs(y).max() * .7, SR); G[n] = (y, R[0], R[1])
    D = []; md = np.percentile([o[1] for o in O], 85) if O else 1
    for o in O:
        t, s, lo, mi, hi = o; c = set()
        if s < .12 * md: continue
        if lo > .2 and lo > .4 * max(mi, hi): c.add('K')
        if mi > .28 and hi > .22 and mi > .8 * lo: c.add('S')
        elif hi > .05 and hi > .5 * lo and 'K' not in c: c.add('H')
        elif hi > .3 and 'K' in c: c.add('H')
        for v in c: D.append((pos(t), v, min(1.2, s / md), o))
    w = np.zeros((16, 3)); ch = np.zeros(16)                                                                       # bar line: kicks on 1 and 3, snares on 2 and 4, chords and bass change on 1
    for x, v, s, _ in D: w[int(round(x)) % 16, 'KSH'.index(v)] += s
    w /= np.maximum(w.sum(0), 1); TR = {n: bp.track(f, o) for n, (y, f, o) in G.items()}
    for n, L in TR.items():
        for t, e, k, s, q in L:
            if e - t > 20: ch[int(round(pos(t / bp.FPS))) % 16] += s * (2 if n == 'bass' else 1)
    ch /= max(1, ch.sum()); score = lambda r: w[r % 16, 0] * 1.2 + w[(r + 8) % 16, 0] * .6 + (w[(r + 4) % 16, 1] + w[(r + 12) % 16, 1]) - .8 * (w[r % 16, 1] + w[(r + 8) % 16, 1]) + 1.5 * ch[r % 16]; sh = max(range(0, 16, 4), key=lambda r: score(r) + (.7 if grid and r == 0 else 0))
    x0 = min([pos(o[0]) for o in O] + [pos(L[0][0] / bp.FPS) for L in TR.values() if L]); b0 = sh + 16 * math.floor((x0 - sh + 1) / 16); b0 = b0 if b0 >= 0 else b0 + 16; nb = max(1, int(math.ceil((pos(sec) - b0) / 16 - .05)) if once else int((min(pos(sec - 1.2), len(BT) * 4) - b0) // 16)) if not grid else int(math.ceil((len(BT) - 1) * 4 / 16 - 1e-6)); b0 = 0 if grid else b0; lines = [tim(b0 + 16 * b) for b in range(nb + 1)]; T0 = lines[0]; end = int(round((lines[-1] - T0) * FPS)); I = {}
    odd = [x - round(x) for x, v, s, _ in D if round(x) % 2]; sw = float(np.clip(np.median(odd), -.05, .34)) if len(odd) > 12 else 0.
    def snap(x):
        r = round(x); o = r + (sw if r % 2 else 0)
        if abs(x - o) < .3: return o
        h = round(x * 2) / 2; return h if abs(x - h) < .2 else round(x * 1.5) / 1.5
    V = collections.defaultdict(dict)                                                                              # hits: like bars vote
    for x, v, s, _ in D: q = round((snap(x) - b0) * 2) / 2; V[v][q] = max(V[v].get(q, 0), s)
    A = np.zeros((nb, 32 * 3))
    for i, v in enumerate('KSH'):
        for q, s in V[v].items():
            if 0 <= q < 16 * nb: A[int(q // 16), i * 32 + int(q % 16 * 2)] = min(1, s) ** .5
    U = A / (np.linalg.norm(A, axis=1, keepdims=True) + 1e-3); C = U @ U.T; Z = A.copy()
    for b in range(nb):
        L = [c for c in np.argsort(-C[b])[:6] if C[b, c] > .6]
        if len(L) >= 3: m = (A[L] > 0).mean(0); Z[b] = np.where((m > .5) & (A[b] == 0), A[L].mean(0), np.where((m < .3) & (A[b] < .5), 0, A[b]))
    info['hits'] = {v: len(V[v]) for v in 'KSH'}; info['like drum bars'] = round(float(np.mean([(C[b] > .6).sum() for b in range(nb)])), 1)
    if rd > .08:
        for i, v in enumerate('KSH'):
            L = [(b * 16 + q / 2 + (sw if q % 4 == 2 else 0), Z[b, i * 32 + q] ** 2) for b in range(nb) for q in range(32) if Z[b, i * 32 + q] > 0]
            if len(L) < 6: continue
            on = [o for x, q, s, o in D if q == v and (v != 'K' or o[4] < .75) and (v != 'S' or o[2] < .7) and (v != 'H' or o[2] < .15 and o[3] < .35)] or [o for x, q, s, o in D if q == v]; on = sorted(on, key=lambda o: -o[1])[:max(1, len(on) // 2)]; gap = lambda o: min([b[0] - o[0] for b in O if b[0] > o[0] + .02], default=1.); o = max(on, key=lambda o: min(gap(o), .5) + .3 * o[1]); n = int(min(gap(o) - .012, .6) * SR); k = int(max(0, o[0] - .008) * SR); y = np.pad(dr[k:k + max(1500, n)], (0, 600)); y[-600:] *= np.linspace(1, 0, 600); I[('drums', v)] = (y, None, None, None, [(q, .5, 60., s * md / o[1]) for q, s in L])
    for n, (y, f, o) in G.items():
        (f, o), like = bars([f, o], lines, bp.FPS); info[n] = round(float(np.mean(like)), 1); L = [(t / bp.FPS, e / bp.FPS, k, a, q) for t, e, k, a, q in bp.track(f, o, .42, .3, 6) if T0 - .05 <= t / bp.FPS < lines[-1] - .05]; L = PH.clean(L); mx = np.percentile([x[3] for x in L], 90) if L else 0; L = [x for x in L if x[3] > .55 * mx and x[1] - x[0] > .05]; lv = level(y); on = lambda x: float(lv[int(x[0] * FPS):int(x[0] * FPS) + 8].max(initial=0)); ql = np.percentile([on(x) for x in L], 75) if L else 0; L = [x for x in L if on(x) > .15 * ql]
        if len(L) < 6: continue
        low = 'bass' not in G; parts = collections.defaultdict(list)
        for x in L: parts['bass' if n == 'bass' or (low and x[2] < 48) else n].append(x)
        for pn, L in parts.items():
            if len(L) < 6: continue
            if pn == 'bass':                                                                                    # one voice, the lower of two octaves
                L.sort(); o2 = []
                for x in L:
                    if x[2] > 57: continue
                    if o2 and x[0] < o2[-1][0] + .07:
                        if (x[2] < o2[-1][2] and x[3] > .6 * o2[-1][3]) or x[3] > 1.6 * o2[-1][3]: o2[-1] = x
                        continue
                    if o2 and o2[-1][1] > x[0]: o2[-1] = (o2[-1][0], x[0]) + tuple(o2[-1][2:])
                    o2.append(x)
                L = o2
            # the sound of the part: level curves of its notes one over the other, and its longest clear note
            cur = []; rl = []
            for x in L:
                a0 = int(round(x[0] * FPS)); a1 = int(round(x[1] * FPS)); s = lv[a0:min(len(lv), a1)]
                if len(s) > 4 and s[:6].max() > 1e-4: cur.append(s / s[:8].max())
                nx = min([z[0] for z in L if z[0] > x[0] + .03], default=sec) * FPS; e = lv[a1:int(min(a1 + 30, nx - 1))]
                if a1 - a0 > 4 and len(e) > 5 and lv[a1 - 2] > 1e-4: rl.append(e / lv[max(a0, a1 - 3):a1].max())
            if len(cur) < 3: continue
            M = max(map(len, cur)); h = [np.median([c[i] for c in cur if len(c) > i]) if sum(len(c) > i for c in cur) >= max(3, .05 * len(cur)) else np.nan for i in range(min(M, 120))]; h = np.array(h); k = max(3, int((~np.isnan(h)).sum())); k = min(k, 90); h = np.nan_to_num(h[:k], nan=.5); sl = np.polyfit(np.arange(k)[min(4, k - 3):], np.log(np.maximum(h, 1e-3))[min(4, k - 3):], 1)[0] if k > 8 else -.05; sl = min(0, max(sl, -.2)); h = np.minimum(1.05, np.concatenate([h, h[-1] * np.exp(sl * np.arange(1, 121 - k))]))
            rr = [next((i for i, v in enumerate(e) if v < .1), None) for e in rl]; rr = [r for r in rr if r is not None]; rel = float(np.median(rr)) if len(rr) > 4 else 5.; rel = min(max(rel, 1.5), 30.)
            ov = lambda x: sum(max(0, min(x[1], z[1]) - max(x[0], z[0])) for z in L if z is not x) / (x[1] - x[0]); c = max(L, key=lambda x: min(x[1] - x[0], .8) * x[3] * min(1, on(x) / ql) / (1 + 2 * ov(x))); i = int(max(0, c[0] - .01) * SR); y2 = y[i:int((c[1] + .02) * SR)].copy(); y2[-400:] *= np.linspace(1, 0, 400) if len(y2) > 400 else 1; l0 = lv[int(c[0] * FPS):int(c[0] * FPS) + 8].max() + 1e-6; E = []
            for x in L:
                l = lv[int(x[0] * FPS):int(x[0] * FPS) + 8].max(initial=1e-6) / l0; m = [z[3] for z in L if abs(z[0] - x[0]) < .05]; q = snap(pos(x[0])) - b0; E.append((max(0, q), max(.4, pos(x[1]) - pos(x[0])), float(x[2]), min(1.6, l) * x[3] / math.sqrt(sum(v * v for v in m))))
            I[(n, pn)] = (y2, c[2], h, rel, E)
    ml = np.convolve(level(mix), np.ones(30) / 30, 'same'); w = ml[30:-30] if len(ml) > 120 else ml
    few = sum(len(v[4]) for v in I.values()) < sec / 2 and sec > 30                                                # hardly a note in half a minute: water, wind
    if few or not any(k[0] != 'drums' for k in I) and np.percentile(w, 5) > .4 * np.percentile(w, 95):                       # a rumble: neither tune nor beat -> a held low cluster that swells as it does
        z = mix[:int(60 * SR)]; S = np.abs(np.fft.rfft(z * np.hanning(len(z)))); f = np.fft.rfftfreq(len(z), 1 / SR); S[(f < 55) | (f > 220)] = 0; pk = []
        while len(pk) < 3: i = int(S.argmax()); m = round(12 * math.log2(f[i] / 440) + 69); pk.append(m); S[(f > f[i] * .82) & (f < f[i] * 1.22)] = 0
        I.clear(); T = np.arange(int(1.6 * SR)) / SR; tot = (len(BT) - 1) * 4 if grid else 16 * nb
        for m, nm in zip(sorted(pk), ('bass', 'other', 'other2')):
            hz = 440 * 2 ** ((m - 69) / 12); y2 = sum(np.sin(2 * np.pi * hz * h * T * (1 + .002 * d)) / h ** 1.6 for h in range(1, 9) for d in (-1, 1)).astype(np.float32) * .12 * np.minimum(1, T / .15)
            I[(nm, nm)] = (y2, float(m), np.minimum(1, np.arange(120) / 9 + .1), 20., [(q, 8.6, float(m), float(ml[int(tim(b0 + q) * FPS):int(tim(b0 + q + 8) * FPS)].mean() / np.percentile(w, 95))) for q in range(0, tot, 8)])
        info['rumble'] = pk
    n16 = (len(BT) - 1) * 4 if grid else 16 * nb; xs = [tim(b0 + i) - T0 for i in range(n16 + 1)]; tk = [int(round(t * FPS)) for t in xs]; end = tk[-1]; rows = [(i // 64, i % 64, tk[i], tk[i + 1] - tk[i]) for i in range(n16)]
    info.update(bpm=round(60 / P0, 1), drift=round(float(np.std(np.diff(BT)) / P0), 3), swing=round(sw, 2), first=round(T0, 2), bars=nb); return j, I, dict(rows=rows, end=end, xs=xs, step=P0 / 4, loop=float(d['loop']) * FPS if 'loop' in d else 0, once=once), info


HABIT = dict(K=6., S=0., H=-13., bass=4., lead=0., back=-5.)


def balance(I):
    """levels of the parts moved most of the way to the mix the ten SNES games have (dB against the tune)"""
    from notes import loud
    L = {k: 20 * math.log10(loud(resample_poly(v[0], 1, 2), S2) * np.median([e[3] for e in v[4]]) + 1e-9) for k, v in I.items()}; mel = sorted([k for k in I if k[0] != 'drums' and k[1] != 'bass'], key=lambda k: -L[k] - 2 * math.log2(len(I[k][4]))); want = {k: HABIT[k[1]] if k[0] == 'drums' or k[1] == 'bass' else HABIT['lead' if k == mel[0] else 'back'] for k in I}
    c = np.mean([L[k] - want[k] for k in I])
    for k, v in I.items(): g = 10 ** (.75 * (want[k] + c - L[k]) / 20); v[4][:] = [(x, d, q, a * g) for x, d, q, a in v[4]]


def main(W, game, J):
    """a game all of whose songs are recordings is written new; in a game that has others the songs with the same file are replaced"""
    inst = {}; heard = {}; songs = []; old = None; q = '%s/gba/%s.pkl' % (W, game); names = {os.path.basename(x[2]) for x in J}
    if os.path.exists(q):
        old = pickle.load(open(q, 'rb')); oh = pickle.load(open('%s/ten/heard/%s.pkl' % (W, game), 'rb')) if os.path.exists('%s/ten/heard/%s.pkl' % (W, game)) else {}
        if {s['file'] for s in old['songs']} <= names: old = None
    with Pool(4) as p: R = p.map(song, [(j, *x) for j, x in enumerate(J)], chunksize=1)
    for j, I, s, info in R:
        balance(I)
        print({k: (v if not isinstance(v, list) else '%.1f alike' % np.mean(v)) for k, v in info.items()}); N = []; end = s['end']
        for ch, (key, (y, m, h, rel, E)) in enumerate(sorted(I.items(), key=lambda x: str(x[0]))):
            k = ('s%s' % (os.path.basename(J[j][2])[:3] if old else j),) + key; z = resample_poly(y, 1, 2).astype(np.float32); clip = np.pad(z, (0, max(0, F.N - len(z))))[:F.N]; drum = m is None; lv = level(y); held = np.concatenate([lv, np.zeros(120)])[:120] if drum else np.asarray(h) * lv[:8].max(); hz = 0 if drum else 440 * 2 ** ((m - 69) / 12); ks = collections.Counter(int(x[2]) for x in E); d = [x[1] * s['step'] * FPS for x in E]; g = 90; re = held.copy()
            if not drum: re[g:] = re[g - 1] * 10 ** (-np.arange(len(re) - g) / rel)
            hs = hashlib.sha1(clip.tobytes()).hexdigest()[:12]; low = np.mean([x[2] < 50 for x in E])
            inst[k] = dict(clip=clip, whole=z, held=held, rel=re, gate=g, n=len(E), songs=1, keys=dict(ks) if not drum else {60: len(E)}, med=float(m) if not drum else 60., fixed=drum, midi=None if drum else float(m), off=0., clear=.2 if drum else .95, hz=hz, fs=S2, role=dict(n=len(E), poly=0 if drum else int(.5 * len(E)), bass=0 if drum else int(low * len(E)), top=0 if drum else int((1 - low) * .5 * len(E)), alone=0), dur=float(np.mean(d)), gates=[float(v) for v in np.percentile(d, [25, 50, 90])], offs=0., bends=0., steps=None, speed=0, h=hs, data=z, slot=dict(start=0, ls=0, le=0, bidir=0, data=None), slots=[1], env=None, ins=None, word='%s of the recording' % key[0])
            heard[k] = dict(x=F.feats(clip, hz), rec=hs, sec=len(z) / S2, loop=False, on=[], bp=[], sl=None, peak=float(np.abs(z).max()))
            for x, dd, kk, a in E:
                if x >= len(s['xs']) - 1: continue
                t = int(round(np.interp(x, np.arange(len(s['xs'])), s['xs']) * FPS)); q = min(end, max(t + 3, int(round(t + dd * s['step'] * FPS)))); N.append(dict(ch='%s%d' % (key[0], int(kk)) if not drum else key[1], t=t, off=None if drum else q, z=min(end, q + 40) if not drum else end, ins=k, k=kk, vol=255. * a, vols=[], bend=[], cut=False, aud=min(end, q + 30) if not drum else min(end, t + 60)))
        N.sort(key=lambda n: n['t']); songs.append(dict(title=J[j][1], name=J[j][1], file=os.path.basename(J[j][2]), path=J[j][2], rows=s['rows'], end=end, loop=s['loop'], once=s['once'], nch=len(I), notes=N, echo=None, ver='stream', length=None)); print('   ', len(N), 'notes', {'/'.join(k): len(v[4]) for k, v in I.items()})
    if old:
        by = {s['file']: s for s in songs}; songs = [by.get(s['file'], s) for s in old['songs']]; use = {n['ins'] for s in songs for n in s['notes']}; inst = {k: v for k, v in {**old['inst'], **inst}.items() if k in use or k in inst}; heard = {k: v for k, v in {**oh, **heard}.items() if k in inst}
    else: songs.sort(key=lambda s: s['file'])
    pickle.dump(dict(game=game, inst=inst, songs=songs), open('%s/gba/%s.pkl' % (W, game), 'wb'), 4); pickle.dump(heard, open('%s/ten/heard/%s.pkl' % (W, game), 'wb'), 4)


if __name__ == '__main__': main(os.path.abspath(sys.argv[1]), sys.argv[2], [tuple(x.split('=')) for x in sys.argv[3:]])

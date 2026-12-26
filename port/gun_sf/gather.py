"""gather.py <out.pkl> <raw.pkl>…: the games read by capture.py as one body of songs, in the layout of port/natq_sf/gm/roles.py, for port/natq_sf/gm/sounds.py
Copies of a recording (the same bytes, or the same sound converted again at another rate or level) count as one, shown by its fullest copy. Loudness courses of a sound channel that run alike are one setting. The 2001 and 2002 builds give a melody one recording per note, so a part may run over several recordings."""
import os, sys, pickle, collections, hashlib, importlib.util
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.signal import resample_poly
from fractions import Fraction
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H))
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
NR = module('natq_roles', R + '/port/natq_sf/gm/roles.py'); LR = 8000; FPS = 59.7275; RATES = (10005., 15768.1, 19996.7, 21024.1)                       # the mixer's four rates: timer periods of 1677, 1064, 839 and 798 cycles


def cut_blank(x, loop):
    """the rips blank what no song reads: a long run of zeros at the end (or a hole) ends the recording"""
    z = np.concatenate([[0], (x == 0).astype(int), [0]]); e = np.flatnonzero(np.diff(z)); gap = [(int(a), int(b)) for a, b in zip(e[::2], e[1::2]) if b - a >= 160 and a > 0 and (b == len(x) or abs(int(x[a - 1])) > 3)]
    if not gap: return x, loop, False
    a, b = gap[0]
    if loop and b >= len(x) and a >= len(x) - 32: return x, loop, False
    return x[:max(a, 1)], None if loop and a < loop[1] - 8 else loop, True


def prepare(a):
    k, rate, ls, ln, b = a; x = np.frombuffer(b, np.int8).copy(); loop = (ls, ln) if ls is not None and ln - ls > 8 else None; x, loop, cut = cut_blank(x, loop)
    if len(x) < 40 or not np.abs(x.astype(int)).max(): return k, None
    fr = Fraction(LR / rate).limit_denominator(200); n = int(.35 * rate) + 64; y = resample_poly(np.concatenate([x[:n].astype(float), np.zeros(32)]), fr.numerator, fr.denominator)[:2048]; y = np.concatenate([y, np.zeros(2048 - len(y))]); y -= y.mean(); m, c = NR.true_pitch(x.astype(float) / 128, rate, loop)
    if m and c > .5: m += NR.chord(x.astype(float), rate, loop, m)
    return k, dict(pcm=x.astype(np.float32), rate=rate, loop=loop, cut=cut, fp=(y / (np.linalg.norm(y) + 1e-9)).astype(np.float32), midi=m, clear=c, short=len(x) / rate)


FP = None; JOIN = None
def near(i):
    F = np.conj(np.fft.rfft(FP[i], 4096)); r = np.fft.irfft(np.fft.rfft(FP[i + 1:], 4096, axis=1) * F, 4096, axis=1); r = np.maximum(r[:, :200].max(1), r[:, -200:].max(1)); return [(i, i + 1 + int(j), float(r[j])) for j in np.flatnonzero(r > .8)]


def setkey(n): return tuple(n)


def wobble(x):
    """(1,) when the pitch of a held note swings: vibrato, by its trace (20 steps a semitone)"""
    if len(x) < 24: return None
    y = x[len(x) // 3:].astype(float); y = y - y.mean(); return (1,) if 3 <= np.ptp(y) <= 60 and np.count_nonzero(np.diff(np.sign(y[np.abs(y) > .2 * np.abs(y).max()]))) >= 3 else None


def shapes(N, tr):
    """courses of loudness of one sound channel's notes, gathered: longest first, each joins the first course it follows within 2.2 dB on average"""
    C = []; out = {}
    for i in sorted(range(len(N)), key=lambda i: -N[i][2]):
        v = tr[N[i][6]][:N[i][2]].astype(float); v = 20 * np.log10(np.maximum(v, .5) / v.max()); best = None
        for j, (c, n) in enumerate(C):
            m = min(len(v), len(c), 90); e = float(np.abs(v[:m] - c[:m]).mean()) + (.02 * (m < 6))
            if best is None or e < best[0]: best = (e, j)
        if best and best[0] < 2.2 or len(C) >= 60: out[i] = best[1]; C[best[1]][1] += 1
        else: out[i] = len(C); C.append([v, 1])
    return out


def main(out, raws):
    global FP
    RAW = [q for f in raws for q in pickle.load(open(f, 'rb'))]; K = collections.defaultdict(list); REC = {}; WAV = {}
    for g, f, r in RAW:
        if r['K']: K[g].append(r['K'])
    K = {g: float(np.median(v)) for g, v in K.items()}; K = {g: min(RATES, key=lambda r: abs(np.log(r / (v * (4096 if v < 1 else 1) * FPS)))) / FPS / (4096 if v < 1 else 1) for g, v in K.items()}; print('mixing rate:', {g: round(v * (4096 if v < 1 else 1) * FPS) for g, v in K.items()})
    for g, f, r in RAW:
        for i, (r0, ls, ln, b) in r['rec'].items(): REC[g, i] = ((g, i), r0 * K[g] * FPS, ls, ln, b)
        for w, c in r['waves'].items(): WAV.setdefault(w[5:], dict(cyc=c, at=collections.Counter()))['at'][g] += 1
    uniq = {}; same = {}
    for k, v in REC.items(): h = (round(np.log2(v[1]) * 300), v[2], v[4].rstrip(b'\0')); same[k] = uniq.setdefault(h, k)
    with ProcessPoolExecutor(4) as ex: P = {k: q for k, q in ex.map(prepare, [REC[k] for k in uniq.values()], chunksize=16) if q}
    ids = sorted(P); FP = np.stack([P[k]['fp'] for k in ids]); par = list(range(len(ids)))
    def root(i):
        while par[i] != i: i = par[i]
        return i
    with ProcessPoolExecutor(4) as ex:
        for L in ex.map(near, range(len(ids) - 1), chunksize=16):
            for i, j, r in L:
                a, b = P[ids[i]], P[ids[j]]; lim = .93 if bool(a['midi'] and a['clear'] > .8) else .87                                                       # clear tones resemble one another
                if r < lim or bool(a['loop']) != bool(b['loop']) or a['midi'] and b['midi'] and a['clear'] > .7 and b['clear'] > .7 and abs(a['midi'] - b['midi']) > .5 or not .4 < a['short'] / b['short'] < 2.5: continue
                par[root(j)] = root(i)
    grp = collections.defaultdict(list)
    for i, k in enumerate(ids): grp[root(i)].append(k)
    use = collections.Counter(same[g, z[4][4:]] for g, f, r in RAW for z in r['notes'] if z[4].startswith('rec ')); PCM = {}; at = {}
    for v in grp.values():
        best = max(v, key=lambda k: (min(P[k]['rate'], 22000) / 1000 * (.6 if P[k]['cut'] else 1) * min(1.5, .5 + P[k]['short'] / max(P[q]['short'] for q in v)), use[k])); p = P[best]; h = hashlib.md5(p['pcm'].tobytes() + b'%d' % p['rate']).hexdigest()[:10]; PCM[h] = dict(pcm=p['pcm'], size=len(p['pcm']), rate=p['rate'], loop=p['loop'], cut=p['cut'], holes=0., run=0, at={}, roots=collections.Counter({60: 1}), drum=collections.Counter(), nominal=60, midi=p['midi'], clear=p['clear'], root=p['midi'] if p['midi'] and p['clear'] > .5 else 60., copies=len(v), tonal=bool(p['midi'] and p['clear'] > .7 and p['short'] > .06))
        for k in v: at[k] = h
    keys = collections.defaultdict(collections.Counter)
    for g, f, r in RAW:
        for z in r['notes']:
            if z[4].startswith('rec '):
                h = at.get(same[g, z[4][4:]])
                if h: keys[h][round(z[3])] += 1; PCM[h]['at'][g] = z[4][4:]
    DR = {h for h, p in PCM.items() if not p['loop'] and (not p['midi'] or p['clear'] < .55) and len([1 for c in keys[h].values() if c > .03 * sum(keys[h].values())]) <= 4}
    many = splits(RAW, at, same, PCM) if JOIN else {}; kits = JOIN[2] if JOIN else ()
    SONGS = []; NOTES = []; E = {}
    for g, f, r in RAW:                                                                                       # settings: courses of loudness per game and sound
        for i, z in enumerate(r['notes']):
            if z[0] < 3: E.setdefault((g, z[4]), []).append((r, z))
    sett = {}
    for (g, s), v in E.items():
        T = [r['traces'][z[6]] for r, z in v]; q = shapes([(None,) * 2 + (z[2],) + (None,) * 3 + (i,) for i, (r, z) in enumerate(v)], T)
        for i, (r, z) in enumerate(v): sett[id(z)] = (g[:14] + s, q[i])
    hit = lambda r, z: (r['traces'][z[8]][:z[2]].tobytes(), r['traces'][z[6]][:z[2]].tobytes()); U = collections.Counter(hit(r, z) for g, f, r in RAW for z in r['notes'] if z[0] == 3); nz = collections.defaultdict(list); NK = {}
    for (q, v), n in U.most_common(): nz[tuple(x for i, x in enumerate(np.frombuffer(q, np.uint16)) if i == 0 or np.frombuffer(q, np.uint16)[i - 1] != x)[:4]].append((q, v))                          # a noise drum is a register run and a course of loudness: the hats, shakers and cymbals share registers
    for run, L in nz.items():
        C = []                                                                                                # courses heard often first; one joins the nearest within 3 dB on average, silence counting as -30 dB
        for k in L:
            x = np.frombuffer(k[1], np.uint8).astype(float); x = np.concatenate([x / x.max(), np.zeros(70)])[[0, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 19, 24, 32, 45, 65]]; x = np.maximum(20 * np.log10(np.maximum(x, 1e-3)), -30); e = [float(np.abs(x - c).mean()) for c in C]
            if e and (min(e) < 3 or len(C) >= 24): NK[k] = int(np.argmin(e))
            else: NK[k] = len(C); C.append(x)
    for g, f, r in RAW:
        si = len(SONGS); N = []; S = {}
        for z in r['notes']:
            ch, fr, L, m, snd, lev, v, p, q, pan, tick, key, win, _, _ = z; dr = False
            if snd.startswith('rec '):
                h = at.get(same[g, snd[4:]])
                if h is None: continue
                if (g, z[14], h) in many: q1, up = many[g, z[14], h]; m += up; h = q1                              # one of several recordings of an instrument
                snd = 'pcm ' + h; dr = h in DR or (g, z[14]) in kits; PCM[h]['drum'][key] += dr; e = 'x'
            else: e = sett[id(z)] if ch < 3 else 'n'
            st = S.setdefault((('env', e), ('vib', wobble(r['traces'][p][:L]) if ch != 3 else None), ('voice', 0)), len(S)); N.append((si, ch, fr, L, m, snd, lev, v, p, q, pan, 0, None, NK[hit(r, z)] if ch == 3 else key, win, dr, st))
        if not N: continue
        SONGS.append(dict(game=g, n=f, traces=r['traces'], sts=list(S), end=r['end'], loop=None, match=1., bt=NR.beat(np.array(sorted({z[2] for z in N}))))); NOTES.append(N)
    with ProcessPoolExecutor(4) as ex: Z = [z for v in ex.map(parts, [(N, SONGS[i]['bt'], {h: PCM[h]['root'] for h in {z[5][4:] for z in N if z[1] >= 4}}) for i, N in enumerate(NOTES)], chunksize=8) for z in v]
    pickle.dump(dict(kind='gun', notes=Z, songs=SONGS, pcm=PCM, wav=WAV), open(out, 'wb'))
    for g in dict.fromkeys(s['game'] for s in SONGS): ix = {i for i, s in enumerate(SONGS) if s['game'] == g}; q = [z for z in Z if z[0] in ix]; print('%-36s songs %3d notes %6d (squares %d %d, wave %d, noise %d)  recordings %d' % (g, len(ix), len(q), *[sum(z[1] == c for z in q) for c in range(4)], sum(g in p['at'] for p in PCM.values())))
    print(len(REC), 'recordings,', len(uniq), 'different,', len(PCM), 'after joining copies;', len(DR), 'struck;', sum(bool(p['loop']) for p in PCM.values()), 'looped;', sum(p['cut'] for p in PCM.values()), 'cut;', len(WAV), 'waves')


def splits(RAW, at, same, PCM):
    """instruments made of several recordings (JOIN: their keys by game and program, the composers' roots, the kits): the most played recording stands for all, PCM[...]['zones'] lists them as (recording, root, lowest, highest sounding key)
    -> {(game, program, recording): (the one that stands for it, semitones between their roots)}"""
    sp, own, _ = JOIN; n = collections.Counter((g, z[14], z[4]) for g, f, r in RAW for z in r['notes']); out = {}
    for (g, p), rec in sorted(sp.items(), key=lambda q: -sum(n[q[0] + (x,)] for x in q[1])):
        v = [(at[same[g, x[4:]]], float(own[g, x[4:]].most_common(1)[0][0]), ks, n[g, p, x]) for x, ks in rec.items() if ks and at.get(same[g, x[4:]])]; q = []
        if len({h for h, *_ in v}) < 2: continue
        d = [round((PCM[h]['midi'] - rt) / 12) * 12 for h, rt, ks, c in v for _ in range(c) if PCM[h]['midi'] and PCM[h]['clear'] > .7]; up = float(np.median(d)) if d else 0.; up = round(up / 12) * 12.
        for h, rt, ks, c in v:
            r = rt + up; e = ((PCM[h]['midi'] or r) - r + 6) % 12 - 6; q.append([h, r + (e if PCM[h]['clear'] > .7 and abs(e) < .5 else 0), ks[0] + up, ks[-1] + up, c])       # the measured pitch, in the octave the composer's keys ask for
        q.sort(key=lambda z: z[2] + z[3]); main = max(q, key=lambda z: z[4]); M = PCM[main[0]]
        if 'zones' not in M: M['root'] = main[1]; M['zones'] = [tuple(z[:4]) for z in q]
        for z in q: out[g, p, z[0]] = (main[0], z[1] - main[1])
    return out


def parts(a):
    """the part each stretch of notes plays, as in port/natq_sf/gm/roles.py; a stretch may change recordings"""
    N, bt, root = a; ROL = {}; ch = collections.defaultdict(list)
    for i, z in enumerate(N):
        if z[1] == 3 or z[15]: continue
        ch[z[1]].append((z[2], z[2] + z[3], z[4] + (root[z[5][4:]] if z[1] >= 4 else 0), z[6], i))
    A = {c: tuple(np.array(q) for q in zip(*sorted(v))) for c, v in ch.items()}; kind = lambda i: N[i][5] if N[i][1] < 4 else 'pcm'
    for c, (on, en, mid, lev, ix) in A.items():
        ix = ix.astype(int); ln = en - on; a = 0; lim = 4 * (bt or 40)
        while a < len(on):
            b = a + 1
            while b < len(on) and b - a < 32 and kind(ix[b]) == kind(ix[a]) and on[b] - en[b - 1] < lim: b += 1
            if len(on) - b < 6 and all(kind(ix[k]) == kind(ix[a]) for k in range(b, len(on))): b = len(on)
            r, _ = NR.role(on[a:b], ln[a:b], mid[a:b], lev[a:b], [o[:4] for d, o in A.items() if d != c], bt) if b - a >= 3 else (None, None)
            for k in range(a, b): ROL[ix[k]] = r
            a = b
    return [z + (ROL.get(i),) for i, z in enumerate(N)]


if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])

"""capture.py <out.pkl> <GSFs folder>: every song of the three games once through, as notes and recordings for gather.py; capture.py check <GSFs folder>: the same songs against the running driver
The songs are MIDI data (bank.py), so the notes are read, not guessed: this plays them through the driver's own rules for voices (a limit for each channel, 24 in all, the 8 or 10 loudest mixed, choking, note-offs, releases, the end of a recording) and writes down what sounds.
One note: [channel + 4, frame, frames held, semitones against the recording as stored, recording, level, loudness course, pitch course, 0, pan, None, key written, None, False, instrument]"""
import os, sys, glob, pickle, collections, subprocess, tempfile
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/analysis/drvstats', R + '/tools/trace']
import extract as X, bank as K
FPS = X.FPS; PER = 704; FALL = PER / 256                                       # samples mixed a frame; a voice loses release speed x this a frame, of 32258
GAMES = {'Tron 2.0 - Killer App': (0, 0x3004000, 8), 'Ultimate Brain Games': (0x3003534, 0, 10), 'Ultimate Card Games': (0x3001b6c, 0, 10)}            # where the driver keeps its voices: a pointer, or the place; voices it mixes


def number(f): n = os.path.basename(f)[:-8].split(' - '); return int(n[1][5:]) if n[1].startswith('Song') else int(n[0])


def play(b, o, a, mixed):
    """-> voices [channel, start, let go, end (seconds), key played, recording, level of 32258, key written, instrument, CC 7 course], length"""
    ch, E, T = K.song(b, a); S = K.samples(b, o); I = K.instruments(b, o); up = [[] for _ in range(16)]; out = []; cc = [100] * 16; cut = collections.Counter()
    def drop(c, v, t): v[3] = min(v[3], t); v[2] = min(v[2], v[3]); up[c].remove(v)
    def let(c, v, t):
        r = I[v[8]]['rel']
        if r == 0: drop(c, v, t)
        elif v[2] > t: v[2] = t; v[3] = min(v[3], t + v[6] / (r * FALL) / FPS)
    for t, k, c, x, y in E:
        for q in range(16):
            for v in [v for v in up[q] if v[3] <= t]: up[q].remove(v)
        on = [v for q in up for v in q]
        if len(on) > mixed:                                                    # only the first voices by priority and level are mixed; one further back that has been let go is gone at once
            now = lambda v: v[6] if v[2] >= t else v[6] - (t - v[2]) * FPS * FALL * I[v[8]]['rel']
            for v in sorted(on, key=lambda v: (-(S[v[5]]['flags'] & 3), -(now(v) // 1024)))[mixed:]:
                if v[2] < t: drop(v[0], v, t)
        if k == 'cc':
            if x == 7: cc[c] = y; [v[9].append((t, y)) for v in up[c]]
            elif x == 121: cc[c] = 100
            elif x == 120: [drop(c, v, t) for v in list(up[c])]
            continue
        n = ch[c]
        if n >= len(I): n = 0
        i = I[n]; key, s = K.hit(b, o, i, x); s = S[s]
        if k == 'off':
            if not s['flags'] & 16:
                v = next((v for v in reversed(up[c]) if v[4] == key and v[2] > t), None)
                if v: let(c, v, t)
            continue
        if s['choke']:
            for v in list(up[c]): (drop if s['choke'] == 1 else let)(c, v, t)
        if len(up[c]) >= i['voices'] and up[c]: drop(c, up[c][0], t); cut['channel limit'] += 1
        if sum(map(len, up)) >= 24: cut['all 24 in use'] += 1
        at = i['start'] * y if i['kind'] & 2 else 0; end = 1e9 if s['ll'] else t + max(0, s['n'] - at) / (s['hz'] * 2 ** ((key - 60) / 12)); v = [c, t, 1e9, end, key, s['i'], i['vol'] * (256 if i['kind'] & 2 else 2 * y), x, n, [(t, cc[c])]]; out.append(v); up[c].append(v)
    for v in out: v[3] = min(v[3], T); v[2] = min(v[2], v[3])
    return out, T, cut


def one(a):
    f, g = a; b = bytes(X.rom_image(f)); o = K.find(b); S = K.samples(b, o); V, T, cut = play(b, o, K.songs(b, o)[number(f)], GAMES[g][2]); tr = {}; TR = []; N = []; rec = {}; c = collections.Counter(cut)
    def I(x):
        k = x.dtype.str, x.tobytes()
        if k not in tr: tr[k] = len(TR); TR.append(x)
        return tr[k]
    for ch, t0, t1, t2, key, s, lev, x, ins, cc in V:
        z = S[s]; fr = int(round(t0 * FPS)); n = max(1, int(np.ceil((t2 - t0) * FPS))); L = max(1, min(n, int(round((t1 - t0) * FPS))))
        if z['n'] < 40 or lev == 0 or cc[0][1] == 0 and len(cc) == 1: c['dummy'] += 1; continue
        q = np.arange(n) / FPS + t0; w = np.interp(q, [t1, t1 + lev / (max(1, ins_rel(b, o, ins)) * FALL) / FPS], [1, 0]) if t1 < t2 else np.ones(n); v = np.array([y for _, y in cc], float)[np.searchsorted([u for u, _ in cc], q, 'right') - 1] / 127 * w; top = float(v.max())
        if top <= 0: c['dummy'] += 1; continue
        rid = '%d' % s; rec.setdefault(rid, (z['hz'] / (PER * FPS), z['n'] - z['ll'] if z['ll'] else None, z['n'], K.pcm(b, z).tobytes()))
        N.append([4 + ch, fr, L, float(key - 60), 'rec ' + rid, lev / 32258 * top, I(np.clip(np.round(v / top * 255), 0, 255).astype(np.uint8)), I(np.zeros(n, np.int16)), 0, 0, None, x, None, False, ins]); c['heard'] += 1
    return g, os.path.basename(f), dict(notes=sorted(N, key=lambda z: (z[1], z[0])), traces=TR, rec=rec, waves={}, K=PER, end=int(T * FPS), sec=T, count=c)


def ins_rel(b, o, i): return K.u16(b, o + K.u32(b, o + 0x14) + 16 * i + 12)


def check(a):
    """frame by frame: the voices the driver has (recording, key, level) and the ones play() says, for the first loop"""
    f, g = a; b = bytes(X.rom_image(f)); o = K.find(b); V, T, _ = play(b, o, K.songs(b, o)[number(f)], GAMES[g][2]); N = int(min(T, 240) * FPS) + 60; p, q, _ = GAMES[g]
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t: subprocess.run([X.G2W, '--probe', f, t.name, str(N), hex(p), hex(q), '4', '208'], check=True, stdout=subprocess.DEVNULL); v = np.fromfile(t.name, np.uint8).reshape(N, 26, 32)
    u = lambda k: v[:, :, k:k + 4].copy().view('<u4')[:, :, 0].astype(np.int64); sp = (u(12) - 0x8000000 - o - 0x1c) // 16; lv = v[:, :, 4:6].copy().view('<u2')[:, :, 0].astype(int); key = v[:, :, 6]; D = []
    for t in range(N):
        L = []; i = int(v[t, 0, 0])
        for _ in range(26):                                                    # the list of voices in use
            if i < 2 or i > 25: break
            L.append((int(sp[t, i]), int(key[t, i]), int(lv[t, i]))); i = int(v[t, i, 0])
        D.append(L)
    M = [[] for _ in range(N)]; 
    for c, t0, t1, t2, k, s, lev, x, ins, cc in V:
        for j in range(int(np.ceil(t0 * FPS)), min(N, int(np.ceil(t2 * FPS)))): M[j].append((s, k, lev if j / FPS <= t1 else max(0, lev - ins_rel(b, o, ins) * FALL * (j - t1 * FPS))))
    def fit(d):
        h = n = e = lo = 0
        for t in range(60, N - 60):
            A = collections.Counter(x[:2] for x in D[t + d] if x[2] > 300); B = collections.Counter(x[:2] for x in M[t] if x[2] > 300); w = sum((A & B).values()); h += w; n += max(sum(A.values()), sum(B.values()))
            if A == B: p1, p2 = [sorted(x for x in Q if x[2] > 300) for Q in (D[t + d], M[t])]; e += sum(abs(x[2] - y[2]) for x, y in zip(p1, p2)); lo += len(p1)
        return h / max(n, 1), e / max(lo, 1) / 32258
    d = max(range(-4, 30), key=lambda d: fit(d)[0]) if N < 3000 else max(range(-4, 30), key=lambda d: sum(sum((collections.Counter(x[:2] for x in D[t + d]) & collections.Counter(x[:2] for x in M[t])).values()) for t in range(60, 2000, 7))); return g, os.path.basename(f), d, *fit(d)


def main(*a):
    J = [(f, g) for g in GAMES for f in sorted(glob.glob(glob.escape(os.path.join(a[1], g)) + '/*.minigsf'))]
    with ProcessPoolExecutor(4) as ex:
        if a[0] == 'check':
            for r in ex.map(check, J): print('%-24s %-28s shift %3d  same voices %.3f  level off by %.4f' % r)
            return
        RAW = list(ex.map(one, J))
    pickle.dump(RAW, open(a[0], 'wb')); T = collections.defaultdict(collections.Counter)
    for g, f, r in RAW: T[g].update(songs=1, **r['count'])
    for g, c in T.items(): print(g, dict(c), 'recordings', len({x for h, _, r in RAW if h == g for x in r['rec']}))


if __name__ == '__main__': main(*sys.argv[1:])

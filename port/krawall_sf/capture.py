"""capture.py <out.pkl> <Tracks.csv folder>…: every song of the Krawall rips once through, as the notes, songs and recordings that port/gun_sf/gather.py reads
Works on the games' own rips and on music data put on the published player alike: the player's state (its place in the song, then one record a channel) and the mixer's voices are found in the running program by their form, whatever the build:
  player   +8 module   +c tempo, row   +10 speed, tick, order (first releases: +c tempo, speed, tick   +10 row, order)   +1d volume   +34 channels, 100 bytes each (96 in the first releases)
  channel  +0 the voice's handle (number << 8 | place), new with every stroke   +c note (+a in the first releases)   +14 sample (+10)   +5b let go
  voice    volume, pan, on, loop   +4 start, place, end, loop length   +14 step (16 bits of fraction)   +18 handle; 44 bytes each (40 in the published player)
Everything is read after every video frame, until the song comes back to a row it has played, stops, or ends by the rip's length."""
import os, sys, glob, csv, pickle, subprocess, tempfile, collections, hashlib
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/analysis/drvstats', R + '/tools/trace']
import extract as X
from bank import sample, BASE
from psf import load
RATE = 16384.; MAX = 300.; HEAR = .003; AB = [(0x02000000, 65536), (0x03000000, 8192)]


def probe(f, N, groups):
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
        subprocess.run([X.G2W, '--probe', f, t.name, str(N)] + [str(int(x)) for g in groups for x in (0, *g)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=1200); return np.fromfile(t.name, '<u4').reshape(N, -1).astype(np.int64)


def whole(f, n):
    """all of work RAM after n frames: {address of a word: value} as one array with its addresses"""
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
        subprocess.run([X.G2W, '--probe', f, t.name, str(n)] + [str(x) for a, c in AB for x in (0, a, 4, c)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600); t.seek((n - 1) * 73728 * 4); m = np.frombuffer(t.read(73728 * 4), '<u4').astype(np.int64)
    return m, np.concatenate([a + 4 * np.arange(c) for a, c in AB])


def places(f, frames=(30, 60, 90, 140, 200, 300, 400, 600)):
    """where this build keeps its things: (player, bytes a channel, voices, bytes a voice), or None. Only voices after the first tell the size of a voice"""
    S = collections.Counter()
    for n in frames:
        m, ad = whole(f, n); rom = (m >= BASE) & (m < BASE + 0x2000000); i = np.arange(len(m) - 200); w = lambda j: m[i + j]
        c = np.flatnonzero((w(0) < 16) & (w(1) == 2) & rom[i + 2] & rom[i + 5] & rom[i + 9] & rom[i + 10] & (w(9) & 1 == 1) & (w(10) & 1 == 1) & rom[i + 12] & (w(3) & 0xffff >= 32) & (w(3) & 0xffff < 256))
        for p in c:
            for size in (25, 24):
                h = m[p + 13:p + 13 + 16 * size:size]; q = m[p + 13 + (5 if size == 25 else 4):][:16 * size:size]; h = [int(x) for x, s in zip(h, q) if x > 255 and 0 < x & 255 < 32 and BASE <= s < BASE + 0x2000000]
                for x in set(h):
                    for z in np.flatnonzero(m == x):
                        for vs in (11, 10):
                            a = z - 6 - (x & 255) * vs
                            if a >= 0 and not p <= z < p + 13 + 32 * size and rom[z - 5] and rom[z - 3]: S[int(ad[p]), size * 4, int(ad[a]), vs * 4, x & 255] += 1
        V = collections.Counter(k[:4] for k in S).most_common(2)                                                              # by how many different voices it holds
        if V and V[0][1] >= 3 and (len(V) < 2 or V[0][1] >= V[1][1] + 2): return V[0][0]
    return V[0][0] if V else None


def seconds(s):
    t = 0.
    for x in str(s).replace(',', '.').split(':'): t = t * 60 + float(x or 0)
    return t


class Song:
    def __init__(s): s.T = {}; s.tr = []; s.N = []
    def I(s, x):
        k = (x.dtype.str, x.tobytes())
        if k not in s.T: s.T[k] = len(s.tr); s.tr.append(x)
        return s.T[k]


def recording(b, s):
    """a sample as (loop start, end, signed bytes); a loop there and back is written out once in both directions"""
    x = np.frombuffer(b[s['p']:s['p'] + s['n']], np.uint8); y = (x.astype(np.int16) - 128).astype(np.int8); z = np.concatenate([[0], (x == 0).astype(np.int8), [0]]); e = np.flatnonzero(np.diff(z))
    for u, v in zip(e[::2], e[1::2]):
        if v - u >= 64: y = y.copy(); y[u:v] = 0                                                                          # blanked by the rip: nothing reads it
    ls = s['n'] - s['ll'] if s['loop'] and s['ll'] > 1 else None
    if s['loop'] == 2 and ls is not None: y = np.concatenate([y, y[ls:][::-1]])
    return ls, len(y), y.tobytes()


def once(P, new):
    """frames until the song stops or comes back to a row it has played (loops inside a pattern do not count)"""
    o = P[:, 4] >> (16 if new else 8) & 255; r = P[:, 3] >> 16 if new else P[:, 4] & 255; on = P[:, 1] == 2; go = np.flatnonzero(on)
    if not len(go): return 0, 0
    t0 = int(go[0]); q = np.flatnonzero(~on[t0:]); end = t0 + int(q[0]) if len(q) else len(P); seen = set(); last = None
    for t in range(t0, end):
        k = int(o[t]), int(r[t])
        if k == last: continue
        if k in seen and not P[t, 6] >> 24 & 255 and not P[t, 7] & 255 and (last is None or k[0] != last[0] or k[1] < last[1]) and t - t0 > 60: return t0, t
        seen.add(k); last = k
    return t0, end


def one(a):
    f, length, at = a
    try:
        b = bytes(X.rom_image(f)); p, cs, v, vs = at; new = cs == 100; N = int(min(MAX, length + 2) * X.FPS); q = 5 if new else 4; g = [(p, 4, 8)] + [(p + 0x34 + d, cs, 20 if not new else 32) for d in (0, 12 if new else 8, 4 * q, 4 * q + 4, 88)] + [(v + d, vs, 32) for d in (0, 4, 8, 20, 24)]
        A = probe(f, N, g); P = A[:, :8]; cuts = np.cumsum([8] + [n for _, _, n in g[1:]])[:-1]; C = [A[:, c:c + n] for c, (_, _, n) in zip(cuts, g[1:])]; hand, note, smp, ins, let = C[:5]; mv, start, place, step, vid = C[5:]; t0, end = once(P, new)
        if end - t0 < 30: return f, None, 'does not start'
        mod = int(P[t0 + 2, 2]) - BASE; ch = b[mod]; gv = b[mod + 355] / 128.; gl = (P[:, 7] >> 8 & 255) / 64. * gv; o = Song(); rec = {}; own = {}; c = collections.Counter(); K = []
        for k in range(min(ch, hand.shape[1])):
            h = hand[:end, k]; on = np.flatnonzero((h > 255) & (np.diff(h, prepend=0) != 0)); on = on[on >= t0]
            for j, t in enumerate(on):
                z = int(on[j + 1]) if j + 1 < len(on) else end; x = int(h[t]); vo = x & 255; c['strokes'] += 1
                if vo > 31: continue
                e = np.arange(t, z); live = (vid[e, vo] == x) & (mv[e, vo] >> 16 & 255 == 1); n = len(live) if live.all() else int(np.argmin(live))
                if not n: c['covered'] += 1; continue
                e = e[:n]; s = sample(b, int(start[t, vo]) - BASE - 18)
                if s is None or s['n'] < 16: c['empty'] += 1; continue
                lv = (mv[e, vo] & 255) / 64. * gl[e]; heard = np.flatnonzero(lv > HEAR)
                if not len(heard): c['silent'] += 1; continue
                e = e[:heard[-1] + 1]; lv = lv[:len(e)]; w = note[t, k]; w = int((w & 0xffff) if new else (w >> 16)); w = w - 65536 if w > 32767 else w; L = len(e)
                if new and b[mod + 358]: off = np.flatnonzero(let[e, k] >> 24 & 1); L = max(1, int(off[0])) if len(off) else L
                st = step[e, vo] & 0xffffffff; st = np.where(st >= 1 << 31, (1 << 32) - st, st).astype(float); K.append((w, s['fine'], st[min(1, len(st) - 1)])); key = w + 1 - s['rel']; ls, n, raw = recording(b, s); rid = hashlib.md5(raw + bytes([ls is not None]) + repr((ls, s['rel'], s['fine'])).encode()).hexdigest()[:12]
                base = 8363 * 2 ** ((s['rel'] + s['fine'] / 128) / 12); m = float(key - 49); vel = float(lv.max()); c['heard'] += 1
                o.N.append([4 + k, int(t - t0), L, m, 'rec ' + rid, vel, o.I(np.clip(np.round(lv / vel * 255), 1, 255).astype(np.uint8)), (st, m, base), 0, 3, None, key + 11, None, False, s['p']])
                if rid not in rec: rec[rid] = (base / RATE, ls, n, raw); own[rid] = collections.Counter({(base, 60., 3 if s['loop'] == 2 else 2 if ls is not None else 1, s['ll'], n): 1})
        o.N.sort(key=lambda z: (z[1], z[0]))
        if not o.N: return f, None, 'silent'
        # the mixing rate of this build: the step a note has against the rate its key asks for
        ra = np.array([8363 * 2 ** ((w - 48 + fi / 128) / 12) * 65536 / s for w, fi, s in K if s > 0]); lo = np.log2(ra); hi, ed = np.histogram(lo, np.arange(12, 16.5, .02)); i = int(hi.argmax()); mix = float(2 ** np.median(lo[np.abs(lo - ed[i] - .01) < .03])); c['on pitch'] = int((np.abs(lo - np.log2(mix)) < .05).sum())
        for z in o.N:
            st, m, base = z[7]; cn = 12 * np.log2(np.maximum(st / 65536. * mix, 1) / base) - m; z[7] = o.I(np.clip(np.round(cn * 20), -32000, 32000).astype(np.int16))
        return f, dict(notes=o.N, traces=o.tr, waves={}, end=end - t0, K=RATE / X.FPS, rec=rec, own=own, count=c, voices=ch, mix=mix, module=mod, inst=b[mod + 358], sec=(end - t0) / X.FPS, cut=end < N), None
    except Exception: import traceback; return f, None, traceback.format_exc()[-600:]


def find(a):
    g, F = a
    for f in F[:6]:
        r = places(f)
        if r: return g, r
    return g, None


def main(out, *dirs):
    J = collections.defaultdict(list)
    for d in dirs:
        for r in csv.DictReader(open(d + '/Tracks.csv', encoding='utf-8-sig')): J[r['Game'], r['Source type'].startswith('Native')].append((d + '/' + r['File'], r))
    only = os.environ.get('ONLY'); J = {k: v for k, v in J.items() if not only or any(x in k[0] for x in only.split('|'))}; RAW = []; T = collections.defaultdict(collections.Counter); mixes = collections.defaultdict(collections.Counter); bad = []
    with ProcessPoolExecutor(int(os.environ.get('JOBS', '4'))) as ex:
        AT = dict(ex.map(find, [(k, [f for f, _ in v]) for k, v in J.items()])); fall = collections.Counter(a for k, a in AT.items() if a and not k[1]).most_common(1); W = []
        for k, v in J.items():
            at = AT[k] if k[1] or not fall else fall[0][0]                                                                       # the published player is one program: the place most games point to
            print(k[0].ljust(66), 'own rip' if k[1] else 'published player', len(v), at and [hex(x) for x in at], flush=True)
            for f, r in v:
                sec = seconds(r['Length']) if r['Length'] else MAX
                if at: W.append((f, sec, at))
        meta = {f: (k[0], r) for k, v in J.items() for f, r in v}; W.sort(key=lambda w: -w[1])
        for f, r, e in ex.map(one, W):
            g, q = meta[f]; T[g]['files'] += 1
            if e: bad.append((g, os.path.basename(f), e)); T[g]['failed'] += 1; continue
            r['source'] = q['Source type']; RAW.append((g, os.path.basename(f), r)); T[g].update(songs=1, **r['count']); T[g]['voices'] = max(T[g]['voices'], r['voices']); mixes[g][round(r['mix'], -1)] += 1
    RAW.sort(key=lambda q: q[:2]); pickle.dump(RAW, open(out, 'wb'))
    for b in bad: print('--', *b)
    for g, c in sorted(T.items()): print(g.ljust(66), dict(c), 'recordings', len({q for h, _, r in RAW if h == g for q in r['rec']}), 'mix', dict(mixes[g]))


if __name__ == '__main__': main(sys.argv[1], *sys.argv[2:])

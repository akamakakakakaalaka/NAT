"""capture.py <out.pkl> <set dir>…: every song of Brownie Brown's GBA driver once through, as the notes, songs, recordings and waves that port/natq_sf/gm/sounds.py reads (the layout of port/natq_sf/gm/roles.py)
Notes from the bytecode (seqs.py); loudness from the driver's channel records and the sound registers of an emulated run. A set of recordings (Sword of Mana: one instrument on up to twelve semitones) counts as one instrument, shown by its most used recording that the rip holds in full; the sounds in a set that are struck and stay at one key count one by one."""
import os, sys, glob, pickle, subprocess, tempfile, collections, hashlib, importlib.util, struct
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/analysis/drvstats']
import seqs as Q, extract as X
from psf import load
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
AD = module('adream_capture', R + '/port/adream_sf/capture.py'); NR = AD.NR; Song = AD.Song; psg = AD.psg; MAX = 60 * 150; TAIL = 90; WORDS = 14 * 13
SINGLE = {'AVSE': {11: (4, 5, 6), 12: (8, 9, 10, 11)}}                                    # drums inside the sets
DOWN = {'AVSE': {8: (8, 9, 10, 11), 11: (9, 10, 11)}}                                     # recordings that lie an octave under their place in the set


def run(f, N, rec):
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
        subprocess.run([X.G2W, f, '/dev/null', '32000', '%.2f' % (N / 59.7275 + 1), '0', '--deep', t.name], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900); d = np.fromfile(t.name, X.DT)
        subprocess.run([X.G2W, '--probe', f, t.name, str(N), '0', hex(rec), '4', str(WORDS)], check=True, stdout=subprocess.DEVNULL); return d, np.fromfile(t.name, '<u4').reshape(-1, 13, 14)


def one(a):
    f, code = a; G = Q.GAMES[code]
    try:
        img = X.rom_image(f); n = load(f)[2][0]; r = Q.song(img, G, n, MAX)
        if not r or not any(r[0].values()): return f, None, 'empty'
        E, end, loop = r; N = int(min(end, MAX)) + TAIL; d, P = run(f, N + 60, G['rec']); N = min(len(d), len(P)); d = d[:N]; P = P[:N]; p = d['psg'].astype(int); hw = d['hw'].astype(int); lv = hw[:, :4]
        left = (P[..., 0] >> 8 & 255).astype(int); freq = (P[..., 8] & 0xffff).astype(int); start = P[..., 5].astype(np.int64); vol = (P[..., 9] >> 8 & 255).astype(np.uint8); cut = (P[..., 0] >> 16 & 255).astype(int); o = Song(); rec = {}; best = (-1, 0)
        ev = [(c, x) for c in E for x in E[c]][:]; ev.sort(key=lambda q: q[1]['f']); ev = ev[:500]                                    # when the song starts: the counters are set anew at every note
        for q in range(0, 60):
            h = sum(1 for c, x in ev if 0 < x['f'] + q < N and left[x['f'] + q, c] == x['L0'] and (x['L0'] == 1 or left[x['f'] + q - 1, c] == 1 or x['f'] == 0))
            if h > best[0]: best = (h, q)
        off = best[1]; first = {(x['f'], x['key'], x['rec']) for x in E.get(8, ())} if not G['som'] else ()
        for c, v in E.items():
            if 4 <= c < 8 and not G['som']: continue
            for j, x in enumerate(v):
                f0 = x['f'] + off; L = max(1, x['rel'][0] if x['rel'] else x['len']); nx = v[j + 1]['f'] + off if j + 1 < len(v) else N
                if f0 >= N or x['f'] > MAX or x['len'] < 1: continue
                env = Q.envelope(img, G, x['env'], c); s = dict(env=(x['env'],) + ((x['rel'][1],) if x['rel'] else ()) if c >= 8 else (x['env'], x['duty'] if c % 4 == 3 else 0), vib=None, voice=x['rec'])
                if c < 8: psg(o, c & 3, f0, L, nx, x['key'] + 36, s, x['vol'], None, False, d, p, lv, hw, N, x['key']); continue
                if c == 9 and (x['f'], x['key'], x['rec']) in first: continue                                                          # the right ear's copy of the note on the left
                b0 = min(N, nx, f0 + L + 60, f0 + 600)
                if G['som']:
                    k = min(x['key'], 47) if x['key'] & 0xc0 else x['key']; k = min(k, 47) if x['key'] >= 48 else k; semi = k % 12; rate = 16384 / (8, 4, 2, 1)[k // 12] if k < 48 else 16384
                    if x['key'] >= 48: semi = x['key'] - 36
                    r = Q.recording(img, G, x['rec'], semi) if semi < 12 else None; rid = (x['rec'], semi)
                else: r = Q.recording(img, G, x['rec']); w = struct.unpack_from('<H', img, G['timer'] + 2 * (x['key'] * 12 + x['fine']))[0]; w = w or int(freq[min(N - 1, f0 + 1), c]); rate = 16777216 / (65536 - w); rid = (x['rec'], 0)
                if not r: continue
                w = vol[f0:b0, c].copy(); z = np.arange(len(w))
                if j + 1 < len(v) or x['cut']: w[max(L, x['len']):] = 0
                if r[2] >= r[1]: w[int(np.ceil((r[1] - r[0]) / rate * 59.7275)):] = 0
                if not w[:max(2, L)].any(): continue
                m = 12 * float(np.log2(rate / 16384)); o.N.append([4 + c - 8, f0, L, m, 'rec %d %d' % rid, float(w[:max(2, L)].max()) / 255, o.I(w.astype(np.uint8)), o.I(np.zeros(len(w), np.int16)), 0, x['pan'] or 0, None, x['key'], None, False, o.S(s)]); rec[rid] = r
        return f, dict(notes=o.N, traces=o.tr, sts=[list(q) for q in o.sts], waves=o.use, loop=loop, end=end, off=off, match=best[0] / max(1, len(ev)), bt=None, rec={k: (r[2] - r[0], r[1] - r[0], bytes(img[r[0]:r[1]])) for k, r in rec.items()}), None
    except Exception as e: import traceback; return f, None, traceback.format_exc()[-600:]


def recordings(code, C, use):
    """{(id, semitone): (loop start, length, data)} -> {(id, semitone): (hash, semitones of the stand-in above it)}, {hash: entry}"""
    G = Q.GAMES[code]; D = {}; to = {}; P = {}
    for k, (ls, ln, b) in C.items():
        x = np.frombuffer(b, np.int8).astype(np.float32); z = np.concatenate([[0], (x == 0).astype(int), [0]]); e = np.flatnonzero(np.diff(z)); gap = [(int(q), int(w)) for q, w in zip(e[::2], e[1::2]) if w - q > 200]; loop = (ls, ln) if ln - ls > 8 else None
        if not loop and gap and gap[-1][1] == len(x): x = x[:gap[-1][0]]; gap = gap[:-1]                                                  # silence, or a tail no song reaches
        m, c = NR.true_pitch(x / 128, 16384, loop) if not gap else (None, 0); D[k] = (x, loop, gap, m, c)
    sets = collections.defaultdict(list)
    for i, s in D: sets[(i, s) if s in SINGLE.get(code, {}).get(i, ()) else (i,)].append(s)
    for g, S in sets.items():
        low = lambda s: s - 12 * (s in DOWN.get(code, {}).get(g[0], ())); ok = [s for s in S if not D[g[0], s][2]] or S; best = max(ok, key=lambda s: use[g[0], s] * (1 + .5 * bool(D[g[0], s][1]))); x, loop, gap, m, c = D[g[0], best]
        if gap: x = x[:gap[0][0]]; loop = None
        q = [D[g[0], s][3] - low(s) for s in ok if D[g[0], s][3] and D[g[0], s][4] > .55]; root = float(np.median(q)) + low(best) if q else None; h = hashlib.md5(x.astype(np.int8).tobytes()).hexdigest()[:10]
        P[h] = dict(pcm=x, size=len(x), rate=16384., loop=loop, cut=bool(gap), holes=0., run=0, at={G['name']: '%d' % g[0] + (' %d' % best if G['som'] else '')}, roots=collections.Counter({60: 1}), drum=collections.Counter(), nominal=60, midi=root, clear=float(np.median([D[g[0], s][4] for s in ok])), root=root if root is not None else 60, members=sorted(S))
        for s in S: to[g[0], s] = (h, low(s) - low(best))
    return to, P


def parts(NOTES, SONGS, PCM):
    """the part each stretch of notes plays: as in port/natq_sf/gm/roles.py"""
    out = []
    for si, N in enumerate(NOTES):
        bt = SONGS[si]['bt']; ROL = {}; ch = collections.defaultdict(list)
        for i, z in enumerate(N):
            if z[1] == 3 or z[15]: continue
            ch[z[1]].append((z[2], z[2] + z[3], z[4] + (PCM[z[5][4:]]['root'] if z[1] >= 4 else 0), z[6], i))
        A = {c: tuple(np.array(q) for q in zip(*sorted(v))) for c, v in ch.items()}
        for c, (on, en, mid, lev, ix) in A.items():
            ix = ix.astype(int); ln = en - on; a = 0; lim = 4 * (bt or 40)
            while a < len(on):
                b = a + 1
                while b < len(on) and b - a < 32 and N[ix[b]][5] == N[ix[a]][5] and on[b] - en[b - 1] < lim: b += 1
                if len(on) - b < 6 and all(N[ix[k]][5] == N[ix[a]][5] for k in range(b, len(on))): b = len(on)
                r, _ = NR.role(on[a:b], ln[a:b], mid[a:b], lev[a:b], [o[:4] for d, o in A.items() if d != c], bt) if b - a >= 3 else (None, None)
                for k in range(a, b): ROL[ix[k]] = r
                a = b
        out += [z + (ROL.get(i),) for i, z in enumerate(N)]
    return out


def main(out, dirs):
    J = []
    for D in dirs: F = sorted(glob.glob(glob.escape(D) + '/*.minigsf')); code = next(c for c in Q.GAMES if any(c in os.path.basename(g) for g in os.listdir(D))); J += [(f, code) for f in F]
    S = list(ProcessPoolExecutor(int(os.environ.get('JOBS', '4'))).map(one, J)); C = collections.defaultdict(dict); use = collections.defaultdict(collections.Counter); WAV = {}; RAW = []
    for (f, r, e), (_, code) in zip(S, J):
        g = Q.GAMES[code]['name']
        if e: print('!!', g, os.path.basename(f), e); continue
        C[code].update(r['rec'])
        for z in r['notes']:
            if z[4].startswith('rec '): use[code][tuple(map(int, z[4].split()[1:]))] += 1
        for w, c in r['waves'].items(): WAV.setdefault(w[5:], dict(cyc=c, at=collections.Counter()))['at'][g] += 1
        RAW.append((code, g, os.path.basename(f), r))
    AT = {}; PCM = {}
    for code in C: to, P = recordings(code, C[code], use[code]); AT[code] = to; PCM.update(P)
    SONGS = []; NOTES = []
    for code, g, f, r in RAW:
        si = len(SONGS); N = []
        for ch, fr, L, m, snd, lev, v, p, q, pan, tick, key, win, drum, st in r['notes']:
            if snd.startswith('rec '):
                i = tuple(map(int, snd[4:].split())); h, up = AT[code][i]; snd = 'pcm ' + h; m += up; drum = i[1] in SINGLE.get(code, {}).get(i[0], ())
                PCM[h]['drum'][key] += drum
            if snd == 'noise': s = dict(r['sts'][st]); key = key + 1000 * (int(hashlib.md5(repr(s['env']).encode()).hexdigest()[:4], 16) % 997)
            N.append((si, ch, fr, L, m, snd, lev, v, p, q, pan, 0, None, key, win, drum, st))
        SONGS.append(dict(game=g, n=f, traces=r['traces'], sts=[[tuple(a) for a in s] for s in r['sts']], end=r['end'], loop=r['loop'], match=r['match'], off=r['off'], bt=NR.beat(np.array(sorted({z[2] for z in N}))) if N else None)); NOTES.append(N)
    n = parts(NOTES, SONGS, PCM); pickle.dump(dict(kind='bb', notes=n, songs=SONGS, pcm=PCM, wav=WAV), open(out, 'wb'))
    for g in dict.fromkeys(s['game'] for s in SONGS):
        ix = {i for i, s in enumerate(SONGS) if s['game'] == g}; Z = [z for z in n if z[0] in ix]; m = [SONGS[i]['match'] for i in ix]; print('%-20s songs %3d notes %6d (squares %d %d, wave %d, noise %d, samples %d)  recordings %d  in place: median %.3f, least %.3f  starts %s' % (g, len(ix), len(Z), *[sum(z[1] == c for z in Z) for c in range(4)], sum(z[1] > 3 for z in Z), sum(g in p['at'] for p in PCM.values()), np.median(m), min(m), collections.Counter(SONGS[i]['off'] for i in ix)))
    for h, p in PCM.items(): print(h, p['at'], p['members'], '%.2fs' % (p['size'] / p['rate']), p['loop'], 'root', round(p['root'], 2), round(p['clear'], 2), 'drum' if p['drum'] and sum(p['drum'].values()) else '')
    print(len(WAV), 'waves', {k: dict(v['at']) for k, v in WAV.items()})


if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])

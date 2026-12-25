"""capture.py <out.pkl> <set dir>…: every song of AlphaDream's GBA games once through (their own driver, and the MP2000 of Tomato Adventure), as the notes, songs, recordings and waves that port/natq_sf/gm/sounds.py reads (the layout of port/natq_sf/gm/roles.py)
AlphaDream driver: notes from the bytecode (seqs.py), loudness and pitch from the mixer's records and the sound registers of an emulated run. MP2000: notes, loudness and pitch from its channel records."""
import os, sys, glob, pickle, subprocess, tempfile, collections, hashlib, importlib.util, struct
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/tools/trace', R + '/analysis/drvstats']
import seqs as Q, extract as X
from psf import load
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
NR = module('natq_roles', R + '/port/natq_sf/gm/roles.py'); MAX = 60 * 150; TAIL = 90; LIB = {}


def run(f, N, rec=None):
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
        subprocess.run([X.G2W, f, '/dev/null', '32000', '%.2f' % (N / 59.7275 + 1), '0', '--deep', t.name], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900); d = np.fromfile(t.name, X.DT)
        if not rec: return d, None
        subprocess.run([X.G2W, '--probe', f, t.name, str(N), '0', hex(rec), '4', '32'], check=True, stdout=subprocess.DEVNULL); return d, np.fromfile(t.name, '<u4').reshape(-1, 8, 4)


class Song:
    def __init__(s): s.T = {}; s.tr = []; s.sts = {}; s.N = []; s.use = {}
    def I(s, x):
        k = (x.dtype.str, x.tobytes())
        if k not in s.T: s.T[k] = len(s.tr); s.tr.append(x)
        return s.T[k]
    def S(s, d): return s.sts.setdefault(tuple(sorted(d.items())), len(s.sts))


def psg(o, slot, f, L, nx, key, st, vel, tick, slur, d, p, lv, hw, N, sound):
    """one note of a sound channel, from the registers"""
    b0 = min(N, nx, f + L + 60, f + 600); v = lv[f:b0, slot].astype(np.uint8)
    if not v[:max(1, L)].any(): return
    lead = int(np.flatnonzero(v)[0]); lead = lead if lead <= 2 else 0; lev = float(v[lead:lead + 4].max()) / 15; m = float(key)
    if slot == 3: q = p[f:b0, 10].astype(np.uint16); pt = np.zeros(0, np.int16); snd = 'noise'
    else:
        pit = X.psg_pitch(p[f:b0], slot); e = key - (12 if slot == 2 else 0); pt = np.clip(np.round((pit - e) * 20), -32000, 32000).astype(np.int16); a = pt[lead:L] if L > lead else pt[:1]; m = e + (float(np.median(a[len(a) // 3:])) / 20 if len(a) else 0)
        if slot == 2:
            w = X.wave_cycle(p, min(f + min(3, L - 1), N - 1)); c = np.round(w[0] + 7.5).astype(int); m += 12 * float(np.log2(max(1, w[1]))); q = np.zeros(0, np.uint8); c = min(np.roll(c, -i).tolist() for i in range(len(c))); h = hashlib.md5(bytes(c)).hexdigest()[:8]; o.use['wave ' + h] = c; snd = 'wave ' + h
        else: q = hw[f:b0, 8 + slot].astype(np.uint8); snd = 'pulse %d' % q[min(lead, len(q) - 1)]
    o.N.append([slot, f, L, m, snd, lev, o.I(v), o.I(pt), o.I(q), int(hw[min(N - 1, f + 1), 4 + slot]), tick, sound, None, False, o.S(st)])


def adream(a):
    f, n, G = a
    try:
        img = X.rom_image(f); r = Q.song(img, G, n, MAX)
        if not r or not any(r[0].values()): return f, None, 'empty'
        E, end, loop = r; N = int(min(end, MAX)) + TAIL; d, P = run(f, N + 60, G['rec']); N = min(len(d), len(P)); d = d[:N]; P = P[:N]; p = d['psg'].astype(int); hw = d['hw'].astype(int); lv = hw[:, :4]; st = P[..., 0] & 255; el = P[..., 0] >> 8 & 255; sm = P[..., 0] >> 16 & 0x7fff; key = (P[..., 2] >> 16).astype(int); best = (-1, 0); tot = 0
        ev = [(c, x) for c in E if c < 8 for x in E[c] if not x['slur']]; V = {k: Q.voice(img, G, *k) for k in {(x['voice'], x['key']) for v in E.values() for x in v}}
        for o in range(0, 60):
            h = sum(1 for c, x in ev[:600] if x['f'] + o < N and st[x['f'] + o, c] and V[x['voice'], x['key']] and sm[x['f'] + o, c] == V[x['voice'], x['key']][0] and st[x['f'] + o, c] in (0x81, 0x82) and (x['f'] + o == 0 or st[x['f'] + o - 1, c] != 0x81))
            if h > best[0]: best = (h, o)
        off = best[1] if ev and best[0] > .3 * min(600, len(ev)) else G['off']; o = Song(); rec = {}; miss = good = 0
        for c, v in E.items():
            for j, x in enumerate(v):
                f0 = x['f'] + off; L = max(1, x['len']); nx = v[j + 1]['f'] + off if j + 1 < len(v) else N
                if f0 >= N or x['f'] > MAX or x['len'] < 1 or not V[x['voice'], x['key']]: continue
                r, fixed, env = V[x['voice'], x['key']]; s = dict(env=env, vib=(x['vib'][0],) if x['vibon'] and x['vib'] else None, voice=x['voice'])
                if c >= 8: psg(o, c - 8, f0, L, nx, x['key'], s, x['vol'], x['tick'], x['slur'], d, p, lv, hw, N, x['key']); continue
                b0 = min(N, nx, f0 + L + 60, f0 + 600); on = (st[f0:b0, c] > 0) & (sm[f0:b0, c] == r); good += bool(on[:2].any()); miss += not on[:2].any(); w = np.where(on, el[f0:b0, c], 0).astype(np.uint8)
                if not w[:max(2, L)].any(): continue
                k = x['key'] + (x['bend'] * x['range'] * 2 / 256) if not fixed else 60; tr = key[f0:b0, c] / 256 if not fixed else np.full(b0 - f0, 60.); m = float(np.median(tr[:L])) if not fixed else 60.; pt = np.clip(np.round((tr - m) * 20), -32000, 32000).astype(np.int16)
                o.N.append([4 + c, f0, L, m - 60, 'rec %d' % r, x['vol'] / 255, o.I(w), o.I(pt), 0, 0, x['tick'], x['key'], None, fixed, o.S(s)]); rec[r] = 1
        return f, dict(notes=o.N, traces=o.tr, sts=[list(q) for q in o.sts], waves=o.use, loop=loop, end=end, off=off, match=good / max(1, good + miss), bt=48 * 75 / max(1, collections.Counter(x['tempo'] for v in E.values() for x in v).most_common(1)[0][0]), rec={r: Q.recording(img, G, r) for r in rec}), None
    except Exception as e: import traceback; return f, None, traceback.format_exc()[-300:]


def mp2k(a):
    f, sec = a
    try:
        img = X.rom_image(f); N = int(sec * 59.7275); d, _ = run(f, N); N = len(d); ch = d['ch']; o = Song(); rec = {}; g = lambda k, a, t: ch[:, k, a:a + np.dtype(t).itemsize].copy().view(t)[:, 0]; p = d['psg'].astype(int); hw = d['hw'].astype(int); lv = hw[:, :4]; psgn = int((lv > 0).any(1).sum())
        for k in range(12):
            st = ch[:, k, 0]; wav = g(k, 0x24, '<u4'); cp = g(k, 0x28, '<u4').astype(np.int64); fq = g(k, 0x20, '<u4').astype(float); vel = ch[:, k, 0x12]; mk = ch[:, k, 0x11]; ev = ch[:, k, 9]; ty = ch[:, k, 1]; trk = g(k, 0x2c, '<u4'); ky = ch[:, k, 8]; gate = ch[:, k, 0x10]; act = (st & 0xc7) != 0
            on = [i for i in range(1, N) if act[i] and (not act[i - 1] or wav[i] != wav[i - 1] or (cp[i] < cp[i - 1] - 64 and cp[i] - wav[i] - 16 < 1200 and (ev[i] >= ev[i - 1] or st[i] & 3 == 3 or st[i] & 0x80) and (st[i] & 0x40) == 0 and cp[i] - wav[i] < cp[i - 1] - wav[i - 1]))]
            for j, i in enumerate(on):
                h = X.rd(img, int(wav[i]), '<HHIII')
                if not h or not 32 < h[4] < 0x400000: continue
                e = i
                nx = on[j + 1] if j + 1 < len(on) else N
                while e < nx and act[e]: e += 1
                r = np.flatnonzero(st[i:e] & 0x40); L = max(1, int(r[0]) if len(r) else e - i); fx = bool(ty[i] & 8); rate = h[2] / 1024; s = 12 * np.log2(np.maximum(fq[i:min(nx, e + 1)], 1) / rate); m = float(np.median(s[:L])); w = ev[i:e].astype(np.uint8); pt = np.clip(np.round((s - m) * 20), -32000, 32000).astype(np.int16); r = 'm%x' % wav[i]
                if not w.any(): continue
                lp = bool(h[1] & 0xC000); rec[r] = (rate, lp, h[3], h[4], bytes((b + 128) & 255 for b in img[int(wav[i]) - 0x08000000 + 16:int(wav[i]) - 0x08000000 + 16 + h[4]]) if (h[0] & 1) == 0 else None)
                o.N.append([4 + k, i, L, m if not fx else 0., 'rec ' + r, vel[i] / 127, o.I(w), o.I(pt), 0, 0, None, int(mk[i]), None, fx or abs(m) < .02 and False, o.S(dict(env=tuple(int(q) for q in ch[i, k, 4:8]), vib=None, voice=0))])
        o.N.sort(key=lambda z: z[1]); return f, dict(notes=o.N, traces=o.tr, sts=[list(q) for q in o.sts], waves={}, loop=None, end=N, off=0, match=1., bt=None, rec=rec, psg=psgn), None
    except Exception as e: import traceback; return f, None, traceback.format_exc()[-300:]


# ---------------------------------------------------------------- recordings: the rips blank every byte no song reads
def holes(x):
    """where a zero is a blanked byte and not a real lowest sample"""
    z = x == 0
    if not z.any(): return z
    i = np.arange(len(x)); k = i[~z]
    if not len(k): return z
    a = np.searchsorted(k, i, 'right') - 1; lo = x[k[np.maximum(a, 0)]]; hi = x[k[np.minimum(a + 1, len(k) - 1)]]; return z & ((lo > 24) | (hi > 24) | (np.minimum(a + 1, len(k)) - a < 1))


def fill(x, bad):
    """blanked bytes between known ones: the smoothest course through the known samples (least curvature, solved in the gaps)"""
    from scipy.sparse import diags, csc_matrix
    from scipy.sparse.linalg import spsolve
    y = x.astype(float) - 128; n = len(y); u = np.flatnonzero(bad)
    if not len(u): return y
    y[u] = 0; D = diags([1., -4., 6., -4., 1.], [0, 1, 2, 3, 4], (n - 4, n), format='csc'); k = np.flatnonzero(~bad); y[u] = spsolve(csc_matrix(D[:, u].T @ D[:, u]) + 1e-9 * diags([1.] * len(u), format='csc'), -(D[:, u].T @ (D[:, k] @ y[k]))); return np.clip(y, -128, 127)


def recordings(C):
    """C = {(game, id): (rate, looped, loop start, length, bytes)} -> {(game, id): hash}, {hash: entry}; copies of one recording in several games complete each other"""
    G = []
    for k, (rate, lp, ls, ln, b) in sorted(C.items(), key=lambda q: -sum(q[1][4][i] != 0 for i in range(0, len(q[1][4]), 7))):
        x = np.frombuffer(b, np.uint8).copy(); bad = holes(x)
        for q in G:
            if len(q['x']) != len(x): continue
            c = ~bad & ~q['bad']
            if c.sum() > 40 and (np.abs(q['x'][c].astype(int) - x[c]) <= 1).mean() > .98 and abs(np.log2(q['rate'] / rate)) < 2:
                t = q['bad'] & ~bad; q['x'][t] = x[t]; q['bad'] &= bad; q['ids'].append(k); break
        else: G.append(dict(x=x, bad=bad, rate=rate, loop=(ls, ln) if lp and ln - ls > 8 else None, ids=[k]))
    for q in G:                                                                                               # the same recording converted anew for another game (other level): its bytes, scaled, fill the blanks
        for o in G if q['bad'].any() else ():
            if o is q or len(o['x']) != len(q['x']): continue
            c = ~q['bad'] & ~o['bad']
            if c.sum() < 200: continue
            a, b = o['x'][c].astype(float), q['x'][c].astype(float)
            if np.corrcoef(a, b)[0, 1] < .97: continue
            k = np.polyfit(a, b, 1); t = q['bad'] & ~o['bad']; q['x'][t] = np.clip(np.round(np.polyval(k, o['x'][t])), 1, 255); q['bad'] &= o['bad']; q['from'] = o['ids'][0]
    at = {}; P = {}
    for q in G:
        if q['rate'] < 500: continue                                                                          # a stand-in of silence
        x, bad = q['x'], q['bad']; k = np.flatnonzero(~bad); e = int(k[-1]) + 1 if len(k) else 0; far = np.flatnonzero(np.diff(k) > 400); cut = False
        if len(far): e = int(k[far[0]]) + 1                                                                   # a stretch no song reaches: the recording ends there
        loop = q['loop']
        if len(x) - e >= 64: loop = None; cut = True
        else: e = len(x)
        if e < 32: continue
        inside = bad[:e].mean(); y = fill(x[:e], bad[:e]); h = hashlib.md5(np.round(y).astype(np.int8).tobytes()).hexdigest()[:10]; P[h] = dict(pcm=y.astype(np.float32), size=len(x), rate=q['rate'], loop=loop, cut=cut, holes=float(inside), run=int(max((len(s) for s in np.split(np.flatnonzero(bad[:e]), np.flatnonzero(np.diff(np.flatnonzero(bad[:e])) > 1) + 1)), default=0)), at={'%s' % g: str(i) for g, i in q['ids']}, roots=collections.Counter({60: 1}), drum=collections.Counter())
        for i in q['ids']: at[i] = h
    return at, P


def main(out, dirs):
    J = []; T = []
    for D in dirs:
        F = sorted(glob.glob(glob.escape(D) + '/*.minigsf')); img = X.rom_image(F[0]); code = bytes(img[0xac:0xb0]).decode('latin1')
        if code in Q.GAMES: J += [(f, load(f)[2][0], dict(Q.GAMES[code], off={'BTLJ': 3, 'A88E': 14, 'B85A': 21, 'A84J': 4}[code])) for f in F]
        else: T += [(f, sum(float(x) * 60 ** i for i, x in enumerate(reversed(load(f)[3].get('length', '1:30').split(':'))))) for f in F]
    ex = ProcessPoolExecutor(int(os.environ.get('JOBS', '4'))); S = list(ex.map(adream, J)) + list(ex.map(mp2k, T)); game = {}; C = {}; SONGS = []; RAW = []; WAV = {}
    for (f, r, e), g in zip(S, [j[2]['name'] for j in J] + ['Tomato Adventure'] * len(T)):
        if e: print('!!', g, os.path.basename(f), e); continue
        for k, q in r['rec'].items():
            if q[4] is None: print('compressed', g, k); continue
            C[g, str(k)] = q
        for w, c in r['waves'].items(): WAV.setdefault(w[5:], dict(cyc=c, at=collections.Counter()))['at'][g] += 1
        RAW.append((g, os.path.basename(f), r))
    at, PCM = recordings(C); NOTES = []
    for g, f, r in RAW:
        si = len(SONGS); N = []
        for z in r['notes']:
            ch, fr, L, m, snd, lev, v, p, q, pan, tick, key, win, drum, st = z
            if snd.startswith('rec '):
                h = at.get((g, snd[4:]))
                if h is None: continue
                snd = 'pcm ' + h; PCM[h]['drum'][key] += drum
            if snd == 'noise': s = dict(r['sts'][st]); key = key + 1000 * (int(hashlib.md5(repr(s['env']).encode()).hexdigest()[:4], 16) % 997)
            N.append((si, ch, fr, L, m, snd, lev, v, p, q, pan, 0, tick * 2 if tick is not None else None, key, win, drum, st))
        SONGS.append(dict(game=g, n=f, traces=r['traces'], sts=[[tuple(a) for a in s] for s in r['sts']], end=r['end'], loop=r['loop'], match=r['match'], bt=r['bt'] or (NR.beat(np.array(sorted({z[2] for z in N}))) if N else None))); NOTES.append(N)
    for h, p in PCM.items():
        p['nominal'] = 60; p['midi'], p['clear'] = NR.true_pitch(p['pcm'] / 128, p['rate'], p['loop'])
        if p['midi'] and p['clear'] > .5: p['midi'] += NR.chord(p['pcm'], p['rate'], p['loop'], p['midi'])
        p['root'] = p['midi'] if p['midi'] and p['clear'] > .5 else 60
    # the part each stretch of notes plays: as in port/natq_sf/gm/roles.py
    out_n = []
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
        out_n += [z + (ROL.get(i),) for i, z in enumerate(N)]
    pickle.dump(dict(kind='ad', notes=out_n, songs=SONGS, pcm=PCM, wav=WAV), open(out, 'wb'))
    for g in dict.fromkeys(s['game'] for s in SONGS):
        ix = {i for i, s in enumerate(SONGS) if s['game'] == g}; Z = [z for z in out_n if z[0] in ix]; m = [SONGS[i]['match'] for i in ix]; print('%-32s songs %3d notes %6d (squares %d %d, wave %d, noise %d)  recordings %d  in place: median %.3f, least %.3f' % (g, len(ix), len(Z), *[sum(z[1] == c for z in Z) for c in range(4)], sum(g in p['at'] for p in PCM.values()), np.median(m), min(m)))
    print(len(PCM), 'recordings', len(WAV), 'waves; with holes', sum(p['holes'] > 0 for p in PCM.values()), 'over 10 %', sum(p['holes'] > .1 for p in PCM.values()), 'longest gap', sorted((p['run'] for p in PCM.values()), reverse=True)[:12], 'cut', sum(p['cut'] for p in PCM.values()))


if __name__ == '__main__': main(sys.argv[1], sys.argv[2:])

"""capture.py <out.pkl> <config.json> <sets dir>…: every song of the rips that use Konami's GUN driver once through, as the notes, songs, recordings and waves that port/natq_sf/gm/sounds.py reads (the layout of port/natq_sf/gm/roles.py)
The builds from 2001 to 2006 store songs in different ways but mix alike, so the notes are read where all builds agree: recordings from the mixer's channel records (address, step, volume, frame by frame), the sound chips from their registers. check.py compares the result with the bytecode of the 2002 builds.
config.json: {set name: {"name", "base", "stride", "n"}} = game name, and address, size and number of the channel records (analysis/drvstats/extract.py describes them)"""
import os, sys, glob, pickle, subprocess, tempfile, collections, hashlib, importlib.util, struct, json
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/analysis/drvstats']
import extract as X
from psf import load
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
AD = module('adream_capture', R + '/port/adream_sf/capture.py'); NR = AD.NR; Song = AD.Song; MAX = 95.; FPS = X.FPS


def run(f, sec, g):
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
        subprocess.run([X.G2W, f, '/dev/null', '32000', '%.2f' % sec, '0', '--deep', t.name], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900); d = np.fromfile(t.name, X.DT)
        subprocess.run([X.G2W, '--probe', f, t.name, str(len(d)), '0', hex(g['base']), '4', str(g['n'] * g['stride'] // 4)], check=True, stdout=subprocess.DEVNULL); return d, np.fromfile(t.name, '<u4').reshape(len(d), -1)


def onsets(lv, pit, duty):
    """first frames of the notes of a sound channel: it starts from silence, moves to another key, or is struck again (louder at once by a good part, after it had faded)"""
    out = []; top = 0
    for t in np.flatnonzero(lv > 0):
        if t == 0 or lv[t - 1] == 0: out.append(t); top = lv[t]; continue
        up = int(lv[t]) - int(lv[t - 1]); jump = abs(pit[t] - pit[t - 1]) >= .6
        if jump and out and t - out[-1] <= 1 and up <= 0: out[-1] = t; continue                       # the pitch follows the volume a frame later
        if jump or up >= 2 and lv[t] >= .6 * top and lv[t - 1] <= .75 * lv[t] and t - out[-1] >= 3: out.append(t); top = lv[t]
        top = max(top, lv[t])
    return out


def chip(o, c, d, p, hw):
    lv = hw[:, c].astype(int); N = len(lv)
    if not lv.any(): return
    if c == 3: q0 = p[:, 10].astype(np.uint16) & 0xff | (hw[:, 11].astype(np.uint16) > 0) << 8; pit = np.zeros(N); lv15 = lv
    else: pit = X.psg_pitch(p, c); q0 = hw[:, 8 + c].astype(np.uint8) if c < 2 else None
    if c == 3:
        on = [t for t in np.flatnonzero(lv > 0) if t == 0 or lv[t - 1] == 0 or lv[t] - lv[t - 1] >= 2 and lv[t - 1] <= .75 * lv[t]]
    else: on = onsets(lv, pit, q0)
    for j, f in enumerate(on):
        nx = on[j + 1] if j + 1 < len(on) else N; z = np.flatnonzero(lv[f:nx] == 0); L = int(z[0]) if len(z) else nx - f; b0 = min(nx, f + 600); v = lv[f:b0].astype(np.uint8); L = min(L, b0 - f)
        if L < 1: continue
        lev = float(v[:4].max()) / (15 if c != 2 else 16)
        if c == 3: o.N.append([3, int(f), L, 0., 'noise', lev, o.I(v), o.I(np.zeros(0, np.int16)), o.I(q0[f:b0]), int(hw[f, 7]), None, int(q0[min(f + 1, f + L - 1)]), None, False, 0]); continue
        a = pit[f:f + L]; m = float(np.median(a[len(a) // 3:])); q = np.zeros(0, np.uint8)
        if c == 2:
            t = min(f + min(3, L - 1), N - 1); w = X.wave_cycle(p, t); k = np.round(w[0] + 7.5).astype(int); up = 12 * float(np.log2(max(1, w[1]))); m += up; k = min(np.roll(k, -i).tolist() for i in range(len(k))); h = hashlib.md5(bytes(k)).hexdigest()[:8]; o.use['wave ' + h] = k; snd = 'wave ' + h
            if len(set(k)) < 2: continue
            pt = pit[f:b0] + up
        else: q = q0[f:b0]; snd = 'pulse %d' % np.bincount(q[:L]).argmax(); pt = pit[f:b0]
        o.N.append([c, int(f), L, float(round(m)) + (m - round(m) if abs(m - round(m)) > .12 else 0), snd, lev, o.I(v), o.I(np.clip(np.round((pt - m) * 20), -32000, 32000).astype(np.int16)), o.I(q), int(hw[f, 4 + c]), None, int(round(m)), None, False, 0])


def table(img):
    """recordings of the 2001 builds: entries of start and (bytes << 16 | step), the end being the next start only where the rip kept the next entry"""
    E, S, L, T = X.gun_maps(img, True); b = getattr(img, 'base', 0x08000000); n = len(img) // 4; w = np.frombuffer(img[:4 * n], '<u4').astype(np.int64); x, q = w[:-1], w[1:]; ln = q >> 16; ok = (x >= b) & (ln >= 64) & ((q & 0xffff) == 0x68d) & (x + ln <= b + len(img))
    E = np.append(E, (x + ln)[ok]); S = np.append(S, x[ok]); o = np.argsort(E, kind='stable'); return E[o], S[o], np.full(len(E), -1), np.zeros(len(E), np.int64)


def mixer(o, img, ram, g, cache, rec):
    """the mixer's notes: a channel starts, or its place in the ROM jumps (extract.gun_pcm); its volume course; its step against the recording's own"""
    st = g['stride']; P, left, step, V, F = X.gun_fields(ram, st); N, K = P.shape; rom = (P >= 0x08000000) & (P < 0x0A000000); on = (F > 0) & rom; adv = np.zeros_like(P); adv[1:] = P[1:] - P[:-1]; end = P + left; slack = 16 if st == 12 else 0; ks = []; lost = 0
    head = ram.reshape(N, K, st // 4)[:, :, 5].astype(np.int64) if st >= 24 else None
    if st == 12: cache['_gun'] = table(img)
    for k in np.flatnonzero((on & (adv != 0)).sum(0) >= 4):
        t = 0; play = on[:, k]
        while t < N:
            if not play[t]: t += 1; continue
            t0 = t; t += 1; pa = 0; A = []
            while t < N and play[t]:
                a = P[t, k] - P[t - 1, k]; same = abs(end[t, k] - end[t - 1, k]) <= slack
                if a < 0 or not same:
                    if a < 0 and same and left[t - 1, k] <= 2 * max(pa, 64): t += 1; continue
                    break
                if a > 0:
                    if pa and a > 4 * max(pa, 16): break
                    pa = int(a); A.append((a, step[t, k]))
                t += 1
            if not A: continue
            s = X.gun_sample(img, int(end[t0, k]), int(P[t0, k]), cache, st == 12)
            if not s: lost += 1; continue
            v = V[t0:t, k].astype(np.uint8); z = np.flatnonzero(v)
            if not len(z): continue
            L = int(z[-1]) + 1; sp = step[t0:t0 + L, k].astype(float); r0 = s['step0'] or 1
            ks += [(a, b if st != 12 else 1) for a, b in A[1:] if b or st == 12]
            if st == 12: sp[:] = 1
            pt = 12 * np.log2(np.maximum(sp, 1) / r0); m = float(np.median(pt)); rid = '%x' % s['start']; pan = 0
            if st >= 20: w = int(ram.reshape(N, K, st // 4)[t0, k, 4]); l, r = w & 255, w >> 8 & 255; pan = 3 if l == r else 1 if r > l else 2
            o.N.append([4 + int(k), t0, L, m, 'rec ' + rid, float(v[:4].max()) / 15, o.I(v), o.I(np.clip(np.round((pt - m) * 20), -32000, 32000).astype(np.int16)), 0, pan, None, int(round(m)) + 60, None, False, 0]); rec[rid] = (r0, s['end'])
    ks = np.array(ks or [(0, 1)], float); return float(ks[:, 0].sum() / ks[:, 1].sum()), lost                                                   # the mixer fills one block more or less from frame to frame: the mean is its rate


def one(a):
    f, g = a
    try:
        img = X.rom_image(f); tg = load(f)[3]; sec = tg.get('length', '1:30'); sec = sum(float(x) * 60 ** i for i, x in enumerate(reversed(sec.split(':')))); d, ram = run(f, min(MAX, sec + 1), g); p = d['psg'].astype(int); hw = d['hw'].astype(int); o = Song(); rec = {}; cache = {}
        for c in range(4): chip(o, c, d, p, hw)
        K, lost = mixer(o, img, ram, g, cache, rec); o.N.sort(key=lambda z: (z[1], z[0]))
        if not o.N: return f, None, 'silent'
        b = getattr(img, 'base', 0x08000000); out = {}
        for r, (r0, e) in rec.items():
            s = int(r, 16); h = struct.unpack_from('<III', img, s - 12 - b) if g['stride'] != 12 else (1, e - s, 0xffffffff); out[r] = (r0, h[2] if h[2] < h[1] else None, e - s, bytes(img[s - b:e - b]))
        return f, dict(notes=o.N, traces=o.tr, waves=o.use, end=len(d), K=K, lost=lost, rec=out), None
    except Exception as e: import traceback; return f, None, traceback.format_exc()[-500:]


def main(out, cfg, dirs):
    C = json.load(open(cfg)); J = []
    for D in dirs:
        g = C[os.path.basename(D.rstrip('/'))]; J += [(f, g) for f in sorted(glob.glob(glob.escape(D) + '/**/*.minigsf', recursive=True))]
    RAW = []; seen = set(); bad = collections.Counter()
    with ProcessPoolExecutor(int(os.environ.get('JOBS', '4'))) as ex:
        for i, ((f, r, e), (_, g)) in enumerate(zip(ex.map(one, J, chunksize=4), J)):
            if i % 100 == 0: print(i, 'of', len(J), g['name'], flush=True)
            if e: bad[g['name'], e[-90:]] += 1; continue
            key = g['name'], hashlib.md5(repr([z[:6] for z in r['notes']]).encode()).hexdigest()
            if key in seen: bad[g['name'], 'twice'] += 1; continue
            seen.add(key); RAW.append((g['name'], os.path.basename(f), r))
    for k, n in bad.items(): print('--', n, *k)
    pickle.dump(RAW, open(out, 'wb')); print(len(RAW), 'songs', sum(len(r['notes']) for *_, r in RAW), 'notes; recordings not found', sum(r['lost'] for *_, r in RAW))


if __name__ == '__main__': main(sys.argv[1], sys.argv[2], sys.argv[3:])

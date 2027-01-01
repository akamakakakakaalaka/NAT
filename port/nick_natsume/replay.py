#!/usr/bin/env python3
"""replay.py <pool.pkl> <work dir> [songs a game]: reference songs written back through host.py and compared with their own rips, frame by frame, on the sound hardware's registers."""
import sys, os, glob, pickle, struct, subprocess, tempfile, importlib.util
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); sys.path[:0] = [H, P + '/hachi_mp2k']
import donor, host, extract as X
from concurrent.futures import ThreadPoolExecutor
_s = importlib.util.spec_from_file_location('hachi_build', P + '/hachi_mp2k/build.py'); hb = importlib.util.module_from_spec(_s); _s.loader.exec_module(hb)


def cap(f, sec, W):
    sec += float(X.load(f)[3].get('skip', 0))                                # a set that boots its game first
    with tempfile.NamedTemporaryFile(dir=W) as t: subprocess.run([X.G2W, f, '/dev/null', '32000', '%.2f' % sec, '0', '--deep', t.name], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return np.fromfile(t.name, X.DT)


def cyc(p, t):
    c = X.wave_cycle(p, t); return c[0] if isinstance(c, tuple) else c


def feats(d, img):
    p16 = d['psg']; hw = d['hw'].astype(int); p = d['psg'].astype(int); lv = hw[:, :4]; o = {'lv%d' % i: lv[:, i] for i in range(4)}
    for s in range(3): o['pit%d' % s] = np.where(lv[:, s] > 0, np.round(X.psg_pitch(p, s) * 20), -1)
    o['duty0'] = np.where(lv[:, 0] > 0, hw[:, 8], -1); o['duty1'] = np.where(lv[:, 1] > 0, hw[:, 9], -1); o['shape'] = np.array([hash(min(tuple(np.roll(c, i)) for i in range(len(c)))) & 0xFFFFFF if v else -1 for v, c in ((lv[t, 2] > 0, np.asarray(cyc(p16, t)) if lv[t, 2] > 0 else None) for t in range(len(d)))]); o['nz'] = np.where(lv[:, 3] > 0, p[:, 10], -1); o['pan'] = hw[:, 14] if False else hw[:, 4] * 64 + hw[:, 5] * 16 + hw[:, 6] * 4 + hw[:, 7]
    for k in (0, 1):
        src = d['d%dsrc' % (k + 1)].astype(np.int64); cnt = (d['d%dcnt' % (k + 1)].astype(int) & 0x8000) > 0; sel = (hw[:, 15] >> (10 + 4 * k)) & 1; tm = np.where(sel, hw[:, 19], hw[:, 17]); o['rate%d' % k] = np.where(cnt, tm, -1); o['vol%d' % k] = np.where(cnt, (hw[:, 15] >> (2 + k)) & 1, -1)
        c = {}; q = {a: (X.nat_sample(img, a, c) or {}).get('hdr') for a in set(src.tolist())}; h = {a: hash(bytes(img[v - 0x08000000 + 16:v - 0x08000000 + 80])) & 0xFFFFFF if v else 0 for a, v in q.items()}; o['on%d' % k] = cnt.astype(int); o['smp%d' % k] = np.where(cnt, [h[a] for a in src.tolist()], -1)
    return o


def main():
    pool = pickle.load(open(sys.argv[1], 'rb')); W = sys.argv[2]; per = int(sys.argv[3]) if len(sys.argv) > 3 else 3; os.makedirs(W, exist_ok=True); J = []; img = {}
    hg = next(g for g in pool if g.startswith(host.HOST)); DH = donor.Donor(hg, pool[hg]['img'], pool[hg]['table']); sel = X.load(sorted(glob.glob(glob.escape(pool[hg]['set']) + '/*.minigsf'))[0])[1]
    for g, r in pool.items():
        if not glob.glob(glob.escape(r['set']) + '/*.minigsf'): continue
        D = donor.Donor(g, r['img'], r['table']); H0 = host.Host(DH); lib = 'replay%d.gsflib' % len(img); F = {int.from_bytes(X.load(f)[2][:2], 'little'): f for f in glob.glob(glob.escape(r['set']) + '/*.minigsf')}; base = (r['table'] - D.songs) // 4
        S = [s for s in r['songs'] if s['end'] > 900 and s['n'] + base in F and sum(len(v) for v in s['T'].values()) > 60]; S = S[:: max(1, len(S) // per)][:per]
        for s in S:
            T = {sl: [(x['f'], x['f'] + x['len'], x['key'], dict(x['st'], d=D)) for x in v] for sl, v in s['T'].items() if sl < 10 and v}; n = H0.song(T, s['loop'][0] if s['loop'] else None, s['end']); J.append((g, s, F[s['n'] + base], n, lib))
        img[lib] = H0.finish(); hb.write_psf(W + '/' + lib, struct.pack('<III', 0x08000000, 0x08000000, len(img[lib])) + img[lib], {})
    def one(j):
        g, s, f, n, lib = j; m = W + '/%s_%03d.minigsf' % (lib[:-7], n); hb.write_psf(m, struct.pack('<III', 0x08000000, sel, 1) + bytes([n]), {'_lib': lib}); sec = min(60, s['end'] / 59.7275 * 1.3) + 1; a = cap(f, sec, W); b = cap(m, sec, W); A = feats(a, X.rom_image(f)); C = feats(b, img[lib]); N = min(len(a), len(b)) - 100; best = None
        for o in range(-96, 97):
            x, y = max(0, o), max(0, -o); h = np.mean([(A[k][x:x + N] == C[k][y:y + N]).mean() for k in ('lv0', 'lv1', 'lv2', 'pit0', 'pit1', 'rate0', 'rate1')])
            if best is None or h > best[0]: best = (h, x, y)
        _, x, y = best                    # sample voices are compared where both sound, their on/off apart
        ok = lambda p, q, k: np.abs(p - q) <= (2 if k[:3] in ('rat', 'pit') else 0); near = lambda p, q, k: ok(p, q, k)[(p != -1) & (q != -1)].mean() if k[:3] in ('rat', 'vol', 'smp') and ((p != -1) & (q != -1)).any() else ok(p, q, k).mean(); bad = np.mean([A[k][x:x + N] != C[k][y:y + N] for k in ('lv0', 'lv1', 'lv2')], 0); w = np.convolve(bad, np.ones(60) / 60, 'valid'); st = int(np.argmax(w > .3)) if (w > .3).any() else -1; return g, s, x - y, {k: near(A[k][x:x + N], C[k][y:y + N], k) for k in A if k != 'pan'}, st
    with ThreadPoolExecutor(4) as ex: R = list(ex.map(one, J))
    for g, s, o, r, reg in R: print('%-22s %3d %5d fr off %3d  ' % (g[:22], s['n'], s['end'], o) + ' '.join('%s %.2f' % (k, v) for k, v in r.items() if v < .97), ' differs from', reg)


if __name__ == '__main__': main()

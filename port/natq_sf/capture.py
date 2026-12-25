"""capture.py <out dir> nat|qt <set dir>…: every song of a rip once through: the notes of its bytecode (seqs.py), and what the sound hardware did during each of them
-> <out dir>/<set>.pkl: dict(game, kind, notes [columns below], traces [interned arrays], songs {number: (file, loop, end, offset, match)}, samples {address: header data})
note = (song, slot, frame, length, key, settings id, level trace, pitch trace (x20 semitones against the key), duty / NR43 / wave trace, pan, sample address, sample rate in Hz, gap to the next note, slurred, tick of 384 to the bar (Quintet))"""
import os, sys, glob, pickle, subprocess, tempfile, collections
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import seqs as Q, extract as X
from psf import load
from concurrent.futures import ProcessPoolExecutor
MAX = 60 * 150; TAIL = 150


def fit(E, p, lv, kind, N):
    """frame offset between bytecode and emulator"""
    M = []
    for ch in (0, 1, 2):
        if not E.get(ch): continue
        m = np.where(lv[:, ch] > 0, X.psg_pitch(p, ch), np.nan) - (0 if kind == 'nat' else 36) + (12 if ch == 2 else 0); e = np.full(N + 400, np.nan)
        for x in E[ch]: e[int(round(x['f'])):int(round(x['f'] + x['len']))] = x['key']
        M.append((m, e))
    best = (-1, 0, 0)
    for o in range(0, min(400, N - 20)):
        h = n = 0
        for m, e in M: q = m[o:] - e[:len(m) - o]; v = np.isfinite(q); h += (np.abs(q[v]) < .7).sum(); n += v.sum()
        if h > best[0]: best = (h, o, h / max(1, n))
    return best


def song(a):
    kind, f, n, tb, OLD = a
    try:
        img = X.rom_image(f); E, loop, end = Q.natsume_events(img, tb, n) if kind == 'nat' else Q.quintet_events(img, tb[n], old=OLD); N = int(min(end, MAX)) + TAIL
        if not any(E.values()): return n, None, 'empty'
        with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
            subprocess.run([X.G2W, f, '/dev/null', '32000', '%.2f' % (N / 59.7275 + 1), '0', '--deep', t.name], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900); d = np.fromfile(t.name, X.DT)
        p = d['psg'].astype(int); hw = d['hw'].astype(int); lv = hw[:, :4]; N = len(d); hit, off, share = fit(E, p, lv, kind, N); T = {}; tr = []; notes = []; sts = {}
        def I(x):
            k = x.tobytes()
            if k not in T: T[k] = len(tr); tr.append(x)
            return T[k]
        def S(s): k = tuple(sorted((a, b) for a, b in s.items())); return sts.setdefault(k, len(sts))
        look = X.nat_sample if kind == 'nat' else X.qt_sample; cache = {}; pcmslot = {8: 0, 9: 1} if kind == 'nat' else {4: 0, 5: 1}
        for slot, ev in E.items():
            if slot in (0, 1, 2, 3):
                pit = X.psg_pitch(p, slot) if slot < 3 else None
                for j, x in enumerate(ev):
                    a0 = off + int(round(x['f']))
                    if a0 >= N or x['f'] > MAX: break
                    nx = off + int(round(ev[j + 1]['f'])) if j + 1 < len(ev) else N; L = max(1, int(round(x['f'] + x['len'])) - int(round(x['f']))); b0 = min(N, nx, a0 + L + 60, a0 + 600); v = lv[a0:b0, slot].astype(np.uint8)
                    if slot == 3: q = p[a0:b0, 10].astype(np.uint16); pt = np.zeros(0, np.int16)
                    else:
                        key = x['key'] + (0 if kind == 'nat' else 36) - (12 if slot == 2 else 0); pt = np.clip(np.round((pit[a0:b0] - key) * 20), -32000, 32000).astype(np.int16)
                        if slot == 2: w = X.wave_cycle(p, min(a0 + min(3, L - 1), N - 1)); q = np.round(np.concatenate([w[0] + 7.5, [w[1]]])).astype(np.uint8)
                        else: q = hw[a0:b0, 8 + slot].astype(np.uint8)
                    notes.append((n, slot, int(round(x['f'])), L, x['key'], S(x['st']), I(v), I(pt), I(q), int(hw[min(N - 1, a0 + 1), 4 + slot]), 0, 0., nx - a0 - L, bool(x.get('slur')), x.get('tick')))
            elif slot in pcmslot:
                k = pcmslot[slot]; src = d['d1src' if k == 0 else 'd2src'].astype(np.int64); cur = d['d1cur' if k == 0 else 'd2cur'].astype(np.int64); en = (d['d1cnt' if k == 0 else 'd2cnt'].astype(int) & 0x8000) > 0
                for j, x in enumerate(ev):
                    a0 = off + int(round(x['f']))
                    if a0 >= N or x['f'] > MAX: break
                    nx = off + int(round(ev[j + 1]['f'])) if j + 1 < len(ev) else N; L = max(1, int(round(x['f'] + x['len'])) - int(round(x['f']))); c = min(N - 1, a0 + min(2, max(0, L - 1))); b0 = min(N, nx, a0 + L + 60, a0 + 600)
                    sel = (hw[c, 15] >> (10 + 4 * k)) & 1; tm = hw[a0:b0, 19 if sel else 17]; pre = hw[c, 20 if sel else 18] & 3; hz = 16777216 / np.maximum(1, 65536 - tm) / (1, 64, 256, 1024)[pre]; c0 = min(len(hz) - 1, c - a0)
                    on = en[a0:b0]; m = look(img, int(src[c]), cache) if en[c] and src[c] else None; m = m if m and 'hdr' in m else None; vb = np.where(on, 1 + ((hw[a0:b0, 15] >> (2 + k)) & 1), 0).astype(np.uint8)
                    if m: st = m['hdr'] + (16 if kind == 'nat' else 6); vb = np.where((cur[a0:b0] >= st) & (cur[a0:b0] <= st + m['size'] + 64), vb, 0).astype(np.uint8)
                    pt = np.clip(np.round(240 * np.log2(hz / hz[c0])), -32000, 32000).astype(np.int16)
                    notes.append((n, slot, int(round(x['f'])), L, x['key'], S(x['st']), I(vb), I(pt), I(np.asarray([min(1 << 20, max(0, int(src[c]) - (m['hdr'] if m else 0)))], np.int32)), int((hw[c, 15] >> (8 + 4 * k)) & 3), m['hdr'] if m else 0, float(hz[c0]), nx - a0 - L, bool(x.get('slur')), x.get('tick')))
        smp = {m['hdr']: {k: m.get(k) for k in ('size', 'loop', 'ls', 'rate', 'root')} for m in cache.values() if isinstance(m, dict) and 'hdr' in m}
        return n, dict(notes=notes, traces=tr, sts=list(sts), loop=loop, end=end, off=off, match=float(share), samples=smp, file=os.path.basename(f)), None
    except Exception as e: return n, None, repr(e)[:200]


def main():
    out, kind = sys.argv[1:3]; ex = ProcessPoolExecutor(int(os.environ.get("JOBS", "2")))
    for D in sys.argv[3:]:
        g = os.path.basename(D.rstrip('/')); F = {}
        for f in sorted(glob.glob(glob.escape(D) + '/**/*.minigsf', recursive=True)): F.setdefault(int.from_bytes(load(f)[2][:2], 'little'), f)
        img = X.rom_image(next(iter(F.values()))); tb, c = Q.natsume_songs(img) if kind == 'nat' else (Q.quintet_songs(img), 0); base = 0
        if kind == 'nat':                                                         # the table may start up to two entries before the run found
            t = [(sum(q[1]['match'] for q in ex.map(song, [(kind, F[n], n, tb - 4 * k, False) for n in sorted(F)[len(F) // 3:len(F) // 3 + 4] if 0 <= n - k < c]) if q[1]), k) for k in range(3)]; base = max(t)[1]; tb -= 4 * base
            J = [(kind, F[n], n, tb, False) for n in sorted(F) if base <= n < base + c]
        else: old = Q.is_old(img, tb); J = [(kind, F[n], n, tb, old) for n in sorted(F) if n < len(tb)]
        R = dict(game=g, kind=kind, table=tb, songs={}, bad=[(n, F[n]) for n in F if n not in {j[2] for j in J}]); err = []
        for n, r, e in ex.map(song, J):
            if r: R['songs'][n] = r
            elif e != 'empty': err.append((n, e))
        pickle.dump(R, open('%s/%s.pkl' % (out, g), 'wb')); m = [r['match'] for r in R['songs'].values() if any(x[1] < 3 for x in r['notes'])]
        print('%-44s base %d songs %3d of %3d files  notes %6d  match median %.2f min %.2f (<.8: %s)  samples %3d  errors %s  outside %d' % (g[:44], base, len(R['songs']), len(F), sum(len(r['notes']) for r in R['songs'].values()), np.median(m or [0]), min(m or [0]), [(n, round(r['match'], 2)) for n, r in R['songs'].items() if r['match'] < .8 and any(x[1] < 3 for x in r['notes'])][:8], len({a for r in R['songs'].values() for a in r['samples']}), err[:3], len(R['bad'])), flush=True)


if __name__ == '__main__': main()

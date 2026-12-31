"""capture.py <out.pkl> <GSFs folder>…: every song of the GBASS rips once through, as notes, songs and recordings for gather.py (one folder a game inside)
The notes come from the driver itself: the bytes each channel's pattern stream has passed since the last video frame tell the note and the instrument, the voice records of the mixer tell what sounds then (sample, place, step, volume, loop), the registers the same for the chips. bank.py describes both.
A song runs until the last of its order lists jumps back, or the length the rip gives is over.
One note: [channel (0-2 squares and wave, 3 noise, 4 and up recordings), frame, frames, semitones against the recording as stored, sound, level, volume course, pitch course, registers' course, pan, key written, instrument]"""
import os, sys, glob, pickle, subprocess, tempfile, collections, hashlib
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(os.path.dirname(H)); sys.path[:0] = [H, R + '/analysis/drvstats', R + '/tools/trace']
import extract as X, bank as K
from psf import load
FPS = X.FPS; MAX = 330.; B0 = K.BASE


def tags(f): return load(f)[3]


def seconds(s):
    t = 0.
    for x in str(s).replace(',', '.').split(':'): t = t * 60 + float(x or 0)
    return t


def run(f, sec, groups):
    with tempfile.NamedTemporaryFile(dir=os.environ.get('TMPDIR')) as t:
        subprocess.run([X.G2W, f, '/dev/null', '32000', '%.2f' % sec, '0', '--deep', t.name], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=900); d = np.fromfile(t.name, X.DT)
        subprocess.run([X.G2W, '--probe', f, t.name, str(len(d))] + [str(int(x)) for g in groups for x in (0, g[0], 4, g[1])], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); a = np.fromfile(t.name, '<u4').reshape(len(d), -1).astype(np.int64)
    return d, np.split(a, np.cumsum([g[1] for g in groups])[:-1], axis=1)


def bank_of(M, b, V):
    """the bank whose samples the voices play (Hardcore Pinball has one for each song)"""
    if len(M) < 2: return M[0]
    q, n = np.unique(V[:, :, 0], return_counts=True); return max(M, key=lambda m: sum(n[q == s['at'] + B0].sum() for s in K.samples(b, m) if s['ok']))


def target(b, o0, o1):
    """the pattern an order list has called on its way from place o0 to o1, or None"""
    r = None
    if o0 < o1 < o0 + 64:
        a = o0
        while a < o1:
            if b[a] in (0x10, 0x60, 0x62, 0x63) and b[a] == 0x10: r = K.u32(b, a + 1) - B0
            a += K.size(b, a)
        if a == o1: return r
    for n in (6, 7):                                                                                     # after a jump: the call stands right before the wait it is on
        if b[o1 - n] == 0x10 and (n == 6 or b[o1 - 2] == 0): r = K.u32(b, o1 - n + 1) - B0; return r if 0 < r < len(b) else None


def events(b, p0, p1, new):
    """what a channel's pattern stream did between two frames: the codes it read up to place p1, from p0 or from the start of a new pattern"""
    a = p0 if new is None else new; o = []
    if not a <= p1 < a + 600: return None
    while a < p1: n = K.size(b, a); o.append((b[a], bytes(b[a + 1:a + n]))); a += n
    return o


class Song:
    def __init__(s): s.T = {}; s.tr = []; s.N = []
    def I(s, x):
        k = (x.dtype.str, x.tobytes())
        if k not in s.T: s.T[k] = len(s.tr); s.tr.append(x)
        return s.T[k]


RAM = {0x2002a54: dict(voices=0x2002a54, pcm=0x2002784, chips=0x2002904, dma=0x3000004)}


def places(m):
    """RAM places of voices and channels; Hardcore Pinball's banks do not name them, its program has them here"""
    return m if m['voices'] else dict(m, **RAM[0x2002a54])


def one(a):
    f, g = a
    try:
        img = X.rom_image(f); b = bytes(img); M = [places(m) for m in K.find(b)]; m = M[0]; tg = tags(f); N = min(MAX, seconds(tg.get('length', '1:30')) + 2)
        np_ = 2 * m['pairs']; d, (V, PC, CH, _) = run(f, N, [(m['voices'], 8 * np_), (m['pcm'], 24 * m['pairs']), (m['chips'], 48), (m['dma'], 1)]); V = V.reshape(len(d), np_, 8); return finish(f, b, bank_of(M, b, V), d, V, PC, CH, g)
    except Exception: import traceback; return f, None, traceback.format_exc()[-700:]


def finish(f, b, m, d, V, PC, CH, game):
    N = len(d); o = Song(); rec = {}; c = collections.Counter(); S = [(s['at'], s['at'] + s['full'], i, s) for i, s in enumerate(K.samples(b, m)) if s['ok']]; I = K.instruments(b, m); hw = d['hw'].astype(int); p = d['psg'].astype(int); nch = 4 + V.shape[1]
    def chan(k):
        A, j = (CH, k) if k < 4 else (PC, k - 4); u = 24 * (j // 2); s = u + 8 * (j % 2); n = u + 16 + 2 * (j % 2); return A[:, s:s + 8], A[:, n:n + 2]                    # streams, note
    st = [chan(k) for k in range(nch)]; back = []; ev = {}; q = np.diff(V[:, :, 2], axis=0) / np.maximum(V[1:, :, 4], 1); q = q[(q > 60) & (q < 300) & (V[1:, :, 0] == V[:-1, :, 0]) & (V[1:, :, 1] > 0)]; per = 256 if len(q) and np.median(q) > 180 else 128                                  # samples mixed a frame
    for k in range(nch):
        q = st[k][0][:, 3] - B0; r = st[k][0][:, 1] - B0; w = st[k][0][:, 2] & 0xffff; E = []; inside = lambda x: 0 < x < len(b) - 8; j = [t for t in range(1, N) if inside(r[t - 1]) and r[t] < r[t - 1]]
        if j: back.append(j[0])
        for t in range(1, N):
            if not inside(q[t]) or q[t] == q[t - 1] and w[t] <= w[t - 1] and r[t] == r[t - 1]: continue
            new = target(b, int(r[t - 1]), int(r[t])) if r[t] != r[t - 1] and inside(r[t]) else None
            if q[t] == q[t - 1] and new is None: continue
            x = events(b, int(q[t - 1]), int(q[t]), new)
            if x is None and new is not None: x = events(b, int(q[t - 1]), int(q[t]), None)
            if x is None: c['lost'] += 1; continue
            for code, val in x:
                if code >> 4 == 2: E.append((t, 'on', code & 15, val[0]))
                elif code == 0x4c: E.append((t, 'off', 0, 0))
        ev[k] = E
    end = max(back) if back and max(back) > 120 else N;                        # every channel once through
    ev = {k: [e for e in E if e[0] < end] for k, E in ev.items()}; c['events'] = sum(e[1] == 'on' for E in ev.values() for e in E); c['loops'] = bool(back)
    for k in range(nch):
        E = ev[k]; note = st[k][1]
        for j, (t, what, n, ins) in enumerate(E):
            if what != 'on' or ins >= m['ni']: continue
            z = E[j + 1][0] if j + 1 < len(E) and E[j + 1][1] == 'on' else min([e[0] for e in E[j + 1:] if e[1] == 'on'][:1] or [end]); off = E[j + 1][0] if j + 1 < len(E) and E[j + 1][1] == 'off' else z
            if z <= t: c['covered'] += 1; continue
            key = 12 * int(note[t, 0] >> 8 & 15) + n if n < 12 else None
            if k >= 4: pcm(o, rec, c, S, V[:, k - 4], t, z, off, key, ins, k, b)
            else: chip(o, c, d, p, hw, t, z, off, key, ins, k)
    o.N.sort(key=lambda x: (x[1], x[0]))
    if not o.N: return f, None, 'silent'
    return f, dict(notes=o.N, traces=o.tr, waves=o.use if hasattr(o, 'use') else {}, rec=rec, end=end, sec=end / FPS, per=per, count=c, bank=m['at'], inst=[(i['kind'], bytes(b[i['at']:i['at'] + 160]) if 0 < i['at'] < len(b) else b'') for i in I]), None


def pcm(o, rec, c, S, v, t, z, off, key, ins, k, b):
    """a note of a sampled channel: from its start to the next one; sections by sample (a script can change it)"""
    q = v[t:z]; at = q[:, 0] - B0; vol = q[:, 1] * (q[:, 6] & 0xffff) / 65280.; one = q[:, 5] == q[:, 4]; done = one & (q[:, 2] >= q[:, 3] - q[:, 4]); vol = np.where(done, 0, vol); hr = np.flatnonzero(vol > .004)
    if not len(hr): c['silent'] += 1; return
    e = int(hr[-1]) + 1; vol = vol[:e]; at = at[:e]; r = int(collections.Counter(at[vol > .004].tolist()).most_common(1)[0][0])
    s = next((x for x in S if x[0] == r), None) or next((x for x in S if x[0] < r < x[1]), None)                # a script can also move the start of the sample
    if s is None: c['no sample'] += 1; return
    _, _, i, s = s; step = q[:e, 4].astype(float) / 65536; ok = (at == r) & (vol > .004); j = np.flatnonzero(ok); step[~ok] = np.interp(np.flatnonzero(~ok), j, step[j]) if len(j) else 1; pt = 12 * np.log2(np.maximum(step, 1e-3)); mm = float(np.median(pt[ok])); mm = round(mm * 20) / 20
    moves = int((np.abs(np.diff(pt[ok])) > .6).sum()); pos = q[:e, 2]; back = int(((np.diff(pos) < 0) & one[1:e] & (vol[1:] > .004) & (at[1:] == at[:-1])).sum()); chg = int((at[1:] != at[:-1]).sum()); looped = bool((~one[:e] & ok).mean() > .5); ll = int(np.median(q[:e, 5][ok & ~one[:e]]) // 65536) if looped else 0; n = int(np.median(q[:e, 3][ok])) >> 16
    rid = '%x%s' % (r, ('l%d.%d' % (ll, n)) if looped else ''); L = max(1, min(e, off - t)); lev = float(vol.max()); pan = 0; c['heard'] += 1; mac = (moves, back, chg)
    if rid not in rec: x = np.frombuffer(b[r:r + max(n, 1)], np.int8); rec[rid] = (n - ll if looped and ll > 1 else None, n, x.tobytes(), i, s['full'])
    o.N.append([k, int(t), int(L), mm, 'rec ' + rid, lev, o.I(np.clip(np.round(vol / lev * 255), 0, 255).astype(np.uint8)), o.I(np.clip(np.round((pt - mm) * 20), -32000, 32000).astype(np.int16)), 0, pan, key, ins, mac])


def chip(o, c, d, p, hw, t, z, off, key, ins, k):
    lv = hw[t:z, k]; hr = np.flatnonzero(lv > 0)
    if not len(hr): c['chip silent'] += 1; return
    e = min(int(hr[-1]) + 1, 1200); s = int(hr[0]) if hr[0] <= 2 else 0; t += s; e -= s; lv = lv[s:s + e]; L = max(1, min(e, off - t)); top = 16 if k == 2 else 15; lev = float(lv[:6].max() or lv.max()) / top; v = lv.astype(np.uint8)
    if k == 3:
        q = p[t:t + e, 10].astype(np.uint16) & 0xff | (hw[t:t + e, 11].astype(np.uint16) > 0) << 8; c['chip'] += 1
        o.N.append([3, int(t), int(L), 0., 'noise', lev, o.I(v), o.I(np.zeros(0, np.int16)), o.I(q), int(hw[t, 7]), key, ins, (0, 0, 0)]); return
    pt = X.psg_pitch(p[t:t + e], k); h = np.flatnonzero(lv > 0); m = float(np.median(pt[h])); up = 0.; q = np.zeros(0, np.uint8)
    if k == 2:
        w = X.wave_cycle(p, min(t + min(3, e - 1), len(p) - 1)); y = np.round(w[0] + 7.5).astype(int); up = 12 * float(np.log2(max(1, w[1]))); y = min(np.roll(y, -i).tolist() for i in range(len(y)))
        if len(set(y)) < 2: return
        i = hashlib.md5(bytes(y)).hexdigest()[:8]; o.__dict__.setdefault('use', {})['wave ' + i] = y; snd = 'wave ' + i
    else: q = hw[t:t + e, 8 + k].astype(np.uint8); snd = 'pulse %d' % np.bincount(q[h]).argmax()
    m += up; c['chip'] += 1; mm = float(round(m)) if abs(m - round(m)) < .12 else m
    o.N.append([k, int(t), int(L), mm, snd, lev, o.I(v), o.I(np.clip(np.round((pt + up - mm) * 20), -32000, 32000).astype(np.int16)), o.I(q), int(hw[t, 4 + k]), key, ins, (int((np.abs(np.diff(pt[h])) > .6).sum()), 0, 0)])


def main(out, *dirs):
    J = [(f, os.path.basename(d.rstrip('/'))) for r in dirs for d in sorted(glob.glob(r + '/*/')) for f in sorted(glob.glob(glob.escape(d) + '*.minigsf'))]; only = os.environ.get('ONLY'); J = [j for j in J if not only or any(x in j[1] for x in only.split('|'))]; RAW = []; T = collections.defaultdict(collections.Counter)
    with ProcessPoolExecutor(int(os.environ.get('JOBS', '4'))) as ex:
        for (f, g), (_, r, e) in zip(J, ex.map(one, J)):
            if e: print('--', g, os.path.basename(f), e); T[g]['failed'] += 1; continue
            RAW.append((g, os.path.basename(f), r)); T[g].update(songs=1, frames=r['end'], **r['count'])
    pickle.dump(RAW, open(out, 'wb'))
    for g, c in T.items(): print(g.ljust(48), dict(c), 'recordings', len({x for h, _, r in RAW if h == g for x in r['rec']}))


if __name__ == '__main__': main(sys.argv[1], *sys.argv[2:])

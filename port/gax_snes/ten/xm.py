"""XM modules of GAX songs -> the same records as gba.py: xm.py <work dir> <game> <folder or files...>

Takes gax2xm.py's modules and GaXM's. Row speed, note cuts, volume and pitch slides are followed tick by tick (linear periods);
key-off runs into the envelope's release and fade-out. Times are given in ticks of 1/59.7275 s like everywhere else."""
import os; os.environ['OPENBLAS_NUM_THREADS'] = '1'
import sys, struct, glob, pickle, collections, hashlib, zipfile, re
import numpy as np
R0 = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path[:0] = [R0 + '/gax/gm', R0 + '/gax', os.path.dirname(os.path.abspath(__file__))]
import pitch as P
FPS = 59.7275


def z(b): return b.split(b'\0')[0].decode('latin1').strip()


def read(b):
    assert b[:17] == b'Extended Module: '
    hs, ln, rs, nch, npat, nins, fl, spd, bpm = struct.unpack('<I8H', b[60:80]); order = list(b[80:80 + ln]); o = 60 + hs; pats = []; ins = []
    for _ in range(npat):
        hl, _, rows, sz = struct.unpack('<IBHH', b[o:o + 9]); o += hl; q = o; o += sz; C = []
        for r in range(rows):
            L = []
            for c in range(nch):
                n = i = v = e = p = 0
                if q < o:
                    x = b[q]
                    if x & 128:
                        q += 1
                        if x & 1: n = b[q]; q += 1
                        if x & 2: i = b[q]; q += 1
                        if x & 4: v = b[q]; q += 1
                        if x & 8: e = b[q]; q += 1
                        if x & 16: p = b[q]; q += 1
                    else: n, i, v, e, p = b[q:q + 5]; q += 5
                L.append((n, i, v, e, p))
            C.append(L)
        pats.append(C)
    for _ in range(nins):
        L = struct.unpack('<I', b[o:o + 4])[0]; nm = z(b[o + 4:o + 26]); ns = struct.unpack('<H', b[o + 27:o + 29])[0]; x = dict(name=nm, smp=[], env=None, fade=0, map=[0] * 96); q = o + L
        if ns:
            sh = struct.unpack('<I', b[o + 29:o + 33])[0]; x['map'] = list(b[o + 33:o + 129]); vp = struct.unpack('<24H', b[o + 129:o + 177]); nv = b[o + 225]; sus, l0, l1 = b[o + 227:o + 230]; vt = b[o + 233]
            x['vib'] = tuple(b[o + 235:o + 239]); x['fade'] = struct.unpack('<H', b[o + 239:o + 241])[0]
            if vt & 1 and nv: x['env'] = dict(pts=[(vp[2 * k], vp[2 * k + 1]) for k in range(nv)], sus=sus if vt & 2 else None, loop=(l0, l1) if vt & 4 else None)
            H = []
            for s in range(ns):
                n, ls, ll, vol, ft, ty, pan, rel = struct.unpack('<IIIBbBBb', b[q:q + 17]); H.append((n, ls, ll, vol, ft, ty, pan, rel, z(b[q + 18:q + 40]))); q += sh
            for n, ls, ll, vol, ft, ty, pan, rel, sn in H:
                w = 2 if ty & 16 else 1; d = np.frombuffer(b[q:q + n // w * w], '<i2' if w == 2 else np.int8); d = np.cumsum(d.astype(np.int64)); d = ((d + (32768 if w == 2 else 128)) % (65536 if w == 2 else 256) - (32768 if w == 2 else 128)) / (32768 if w == 2 else 128); q += n
                lp = ty & 3; x['smp'].append(dict(data=d.astype(np.float32), ls=ls // w if lp else 0, le=(ls + ll) // w if lp else 0, bidir=lp == 2, vol=vol, ft=ft, rel=rel, pan=pan, name=sn))
        ins.append(x); o = q
    return dict(name=z(b[17:37]), order=order, restart=rs, nch=nch, pats=pats, ins=ins, spd=spd, bpm=bpm, linear=fl & 1)


def envelope(env, n, off):
    if not env: return np.ones(n) if off is None else np.where(np.arange(n) < off, 1., 0.) if False else np.ones(n)
    pts = env['pts']; out = np.zeros(n); x = 0; ts = [p[0] for p in pts]; vs = [p[1] / 64 for p in pts]
    for t in range(n):
        out[t] = np.interp(x, ts, vs)
        if env['sus'] is not None and env['sus'] < len(pts) and x == ts[env['sus']] and (off is None or t < off): continue
        if env['loop'] and x == ts[min(env['loop'][1], len(ts) - 1)] and ts[env['loop'][0]] < x: x = ts[env['loop'][0]]; continue
        x += 1
    return out


def gain(x, n, off):
    """level per tick of envelope and fade-out; without an envelope a key-off cuts"""
    e = envelope(x['env'], n, off)
    if off is not None:
        if x['env'] is None: e[off:] = 0
        elif x['fade']: e = e * np.clip(1 - np.maximum(0, np.arange(n) - off) * x['fade'] / 32768, 0, 1)
    return e


def rate(s, note, per=0.): return 8363 * 2 ** ((note - 49 + s['rel'] + s['ft'] / 128 + per) / 12)


def sound(x, s, note, ticks, off, tick, sr=22050):
    n = int(ticks * tick * sr); d = s['data']
    if len(d) < 4: return np.zeros(n, np.float32)
    pos = np.arange(n) * rate(s, note) / sr; ls, le = s['ls'], min(s['le'], len(d))
    if le > ls + 1:
        L = le - ls; past = pos >= le; o = pos - ls
        if s['bidir']: m = np.mod(o, 2 * L); q = np.where(m < L, ls + m, le - 1 - (m - L))
        else: q = ls + np.mod(o, L)
        pos = np.where(past, q, pos)
    y = np.interp(pos, np.arange(len(d)), d, right=0.) if len(d) else np.zeros(n)
    r = rate(s, note)
    if r > sr * 1.05:                                              # keep the top from folding down
        k = max(1, int(round(r / sr * 2))); d2 = np.convolve(d, np.hanning(k + 2)[1:-1] / np.hanning(k + 2)[1:-1].sum(), 'same'); y = np.interp(pos, np.arange(len(d)), d2, right=0.)
    g = gain(x, ticks + 1, off); return (y * np.interp(np.arange(n) / sr / tick, np.arange(ticks + 1), g) * s['vol'] / 64).astype(np.float32)


def play(m):
    """-> rows [(position, row, tick, ticks)], notes per channel, in the module's own ticks"""
    rows = []; T = 0; spd = m['spd']; seen = {}; pos = 0; r = 0; loop = 0; C = [dict(v=None, note=0, per=0., tgt=0., vol=0, ins=0, mem={}) for _ in range(m['nch'])]; N = []; tempo = m['bpm']
    while pos < len(m['order']) and len(rows) < 40000:
        if (pos, r) in seen: loop = seen[(pos, r)]; break
        seen[(pos, r)] = T; pat = m['pats'][m['order'][pos]] if m['order'][pos] < len(m['pats']) else []
        if r >= len(pat): pos += 1; r = 0; continue
        L = pat[r]; jump = None
        for n, i, v, e, p in L:
            if e == 15 and p:
                if p < 32: spd = p
            if e == 13: jump = (pos + 1, (p >> 4) * 10 + (p & 15))
            if e == 11: jump = (p, 0)
        rows.append((pos, r, T, spd))
        for c, (n, i, v, e, p) in zip(C, L):
            ch = C.index(c) if False else None
        for ci, (n, i, v, e, p) in enumerate(L):
            c = C[ci]; dly = p & 15 if e == 14 and p >> 4 == 13 else 0; porta = e in (3, 5) or v >> 4 == 15
            if p and e in (1, 2, 3, 10): c['mem'][e] = p
            q = c['mem'].get(e, 0) if e in (1, 2, 3, 10) else p
            for k in range(spd):
                t = T + k; x = c['v']
                if k == dly:
                    if i: c['ins'] = i
                    if n == 97:
                        if x is not None and x['off'] is None: x['off'] = t
                    elif n and porta and x is not None: c['tgt'] = float(n)
                    elif n and 1 <= c['ins'] <= len(m['ins']) and m['ins'][c['ins'] - 1]['smp']:
                        I = m['ins'][c['ins'] - 1]; s = I['smp'][min(I['map'][min(n - 1, 95)], len(I['smp']) - 1)]
                        if x is not None: x['z'] = t; x['cut'] = True
                        c['per'] = c['tgt'] = float(n); c['vol'] = 64 if False else s['vol']; x = c['v'] = dict(ch=ci, t=t, off=None, z=None, ins=(c['ins'], I['map'][min(n - 1, 95)]), k=float(n), vol=c['vol'], vols=[], bend=[], cut=False); N.append(x)
                    elif i and x is not None and not n: c['vol'] = m['ins'][c['ins'] - 1]['smp'][0]['vol'] if m['ins'][c['ins'] - 1]['smp'] else c['vol']
                    if 0x10 <= v <= 0x50: c['vol'] = v - 16
                    if e == 12: c['vol'] = min(64, p)
                    if x is not None and x['t'] == t: x['vol'] = c['vol']
                if x is None: continue
                per0, vol0 = c['per'], c['vol']
                if k:
                    if e == 1: c['per'] += q / 16
                    if e == 2: c['per'] -= q / 16
                    if porta and c['per'] != c['tgt']:
                        st = (q if e == 3 else c['mem'].get(3, 0)) / 16 if e in (3, 5) else (v & 15) * 1.; c['per'] = min(c['tgt'], c['per'] + st) if c['per'] < c['tgt'] else max(c['tgt'], c['per'] - st)
                    if e in (10, 5, 6): u = q if e == 10 else p; c['vol'] = max(0, min(64, c['vol'] + (u >> 4) - (0 if u >> 4 else u & 15)))
                    if v >> 4 == 6: c['vol'] = max(0, c['vol'] - (v & 15))
                    if v >> 4 == 7: c['vol'] = min(64, c['vol'] + (v & 15))
                if k == 0:
                    if e == 14 and p >> 4 == 10: c['vol'] = min(64, c['vol'] + (p & 15))
                    if e == 14 and p >> 4 == 11: c['vol'] = max(0, c['vol'] - (p & 15))
                    if e == 14 and p >> 4 == 1: c['per'] += (p & 15) / 16
                    if e == 14 and p >> 4 == 2: c['per'] -= (p & 15) / 16
                    if e == 33: c['per'] += ((p & 15) / 64 if p >> 4 == 1 else -(p & 15) / 64 if p >> 4 == 2 else 0)
                if e == 14 and p >> 4 == 12 and k == (p & 15): c['vol'] = 0
                if c['per'] != per0: x['bend'].append((t, c['per']))
                if c['vol'] != vol0 or (x['t'] == t and False): x['vols'].append((t, c['vol']))
        T += spd
        if jump: pos, r = jump
        else: r += 1
        if r >= len(pat) and not jump: pos += 1; r = 0
    for n in N: n['z'] = T if n['z'] is None else n['z']
    if m['restart'] < len(m['order']) and not loop: loop = seen.get((m['restart'], 0), 0)
    return rows, N, T, loop


def level(y, sr, spt):
    n = int(len(y) / spt); c = np.concatenate([[0], np.cumsum(y.astype(np.float64) ** 2)]); return np.array([np.sqrt((c[int(min(len(y), (i + 1.5) * spt))] - c[int(max(0, (i - .5) * spt))]) / (2 * spt)) for i in range(n)], np.float32)


def game(name, files):
    songs = []; inst = {}; use = collections.defaultdict(list); num = {}
    for t, b in files:
        try: m = read(b)
        except Exception as e: print('   unreadable', t, repr(e)[:80]); continue
        rows, N, T, loop = play(m); tk = 2.5 / m['bpm']; f = tk * FPS; conv = lambda x: int(round(x * f))
        if not N: continue
        keys = {}
        for n in N:
            i, si = n['ins']; I = m['ins'][i - 1]; s = I['smp'][min(si, len(I['smp']) - 1)]
            if (i, si) not in keys:
                h = hashlib.sha1(s['data'].tobytes() + repr((s['ls'], s['le'], s['bidir'], s['rel'], s['ft'], I['env'], I['fade'])).encode()).hexdigest()[:12]; keys[(i, si)] = (h, I, s, tk)
            h = keys[(i, si)][0]; k = num.setdefault(h, ('x', len(num))); n['ins'] = k
            n.update(t=conv(n['t']), z=max(conv(n['t']) + 1, conv(n['z'])), off=None if n['off'] is None else conv(n['off']), vol=n['vol'] * 255 / 64, vols=[(conv(a), v * 255 / 64) for a, v in n['vols']], bend=[(conv(a), v) for a, v in n['bend']])
            g = gain(I, int(min(2000, (n['z'] - n['t']) / f + 2)), None if n['off'] is None else int((n['off'] - n['t']) / f)); L = len(g)
            while L > 1 and g[L - 1] <= 0: L -= 1
            a = n['t'] + int(L * f) + 1
            if not s['le'] > s['ls'] + 1: a = min(a, n['t'] + int(len(s['data']) / rate(s, n['k']) * FPS) + 1)
            n['aud'] = min(n['z'], a); use[k].append((len(songs), n)); inst.setdefault(k, keys[(i, si)])
        songs.append(dict(title=t, name=m['name'], file=t, path=None, rows=[(a, b2, conv(c), d) for a, b2, c, d in rows], end=conv(T), loop=conv(loop), nch=m['nch'], notes=N, echo=None, ver='xm', length=None))
    out = {}
    for k, (h, I, s, tk) in inst.items():
        U = [n for _, n in use[k]]; med = float(np.median([n['k'] for n in U])); med = min((n['k'] for n in U), key=lambda x: abs(x - med)); gates = [(n['off'] if n['off'] is not None else n['z']) - n['t'] for n in U]; f = tk * FPS; g = int(np.clip(np.percentile(gates, 75), 4, 300)); sr = 22050; spt = sr / FPS
        L = int(min(420, max(90, g + 60))); y = sound(I, s, med, int(L / f), None, tk); zz = sound(I, s, med, int((g + 90) / f), int(g / f), tk); fs = rate(s, med); F = P.fundamental(s['data'], dict(ls=s['ls'], le=s['le'], bidir=s['bidir'], start=0), fs) if len(s['data']) > 32 and s['data'].any() else dict(P=None, clear=0)
        midi = 69 + 12 * np.log2(fs / F['P'] / 440) if F['P'] else None
        out[k] = dict(clip=y[:int(1.6 * sr)], whole=y[:4 * sr], held=level(y, sr, spt), rel=level(zz, sr, spt), gate=g, n=len(U), songs=len({i for i, _ in use[k]}), keys=dict(collections.Counter(round(n['k']) for n in U)), med=med, fixed=False, midi=midi, off=None if midi is None else midi - med, clear=F['clear'], hz=fs / F['P'] if F['P'] else None, fs=fs,
                      role=roles(k, use, songs), dur=float(np.median([n['aud'] - n['t'] for n in U])), gates=np.percentile(gates, [10, 50, 90]).tolist(), offs=float(np.mean([n['off'] is not None for n in U])), bends=float(np.mean([bool(n['bend']) for n in U])), steps=None, speed=0, h=h, data=s['data'], slot=dict(ls=s['ls'], le=s['le'], bidir=s['bidir'], start=0, pitch=0), slots=[len(s['data'])], env=I['env'], ins=None, word=(I['name'] + ' ' + s['name']).strip())
    return dict(game=name, songs=songs, inst=out, lost=[], extra=0)


def roles(k, use, songs):
    p = n = 0
    for i, x in use[k]:
        n += 1; p += any(j == i and y is not x and abs(y['t'] - x['t']) <= 1 for j, y in use[k][max(0, n - 6):n + 6])
    return dict(n=n, poly=p, bass=0, top=0, alone=0)


def files_of(paths):
    F = []
    for p in paths:
        if os.path.isdir(p): F += [(re.sub(r'\.xm$', '', os.path.basename(f), flags=re.I), open(f, 'rb').read()) for f in sorted(glob.glob(glob.escape(p) + '/**/*.xm', recursive=True))]
        elif p.lower().endswith('.zip'):
            q = zipfile.ZipFile(p); F += [(re.sub(r'\.xm$', '', os.path.basename(n), flags=re.I), q.read(n)) for n in sorted(q.namelist()) if n.lower().endswith('.xm') and '__MACOSX' not in n]
        elif p.lower().endswith('.xm'): F.append((os.path.basename(p)[:-3], open(p, 'rb').read()))
    return F


if __name__ == '__main__':
    W, g = sys.argv[1:3]; r = game(g, files_of(sys.argv[3:])); os.makedirs(W + '/gba', exist_ok=True); pickle.dump(r, open(W + '/gba/%s.pkl' % g, 'wb'), 4)
    print('%-60s %3d songs %6d notes %3d instruments' % (g, len(r['songs']), sum(len(s['notes']) for s in r['songs']), len(r['inst'])))

"""gather.py <out.pkl> <captures folder> <sets folder> [raw.pkl]: the notes capture.py read from the running driver, as one body of songs in the layout of port/natq_sf/gm/roles.py, for port/natq_sf/gm/sounds.py; the work is port/gun_sf/gather.py's.
A PCM note's recording is the sample the voice plays longest (header: length, loop, rate, base key); its pitch is the middle of the playback rate while held, so vibrato is not kept; its loudness course is the voice's volume frame by frame; it is let go when the note's timer runs out.
A song that repeats another one of its title is left out. A macro that plays several recordings at different keys is one instrument; one that plays many short recordings at a key each is a drum kit."""
import os, sys, glob, gzip, pickle, collections, importlib.util, struct, zlib, hashlib, re
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H]
OFF = 1000000; R = os.environ.get('NAT', os.path.dirname(os.path.dirname(H)))
def module(name, path): s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); sys.modules[name] = m; s.loader.exec_module(m); return m
import samples as S
G = module('gun_gather', R + '/port/gun_sf/gather.py'); PER = 100; FPS = G.FPS; G.RATES = (PER * FPS,); G.cut_blank = lambda x, loop: (x, loop, False)               # every sample is whole in these sets: silence is silence


def image(d):
    d2 = open(glob.glob(glob.escape(d) + '/*.gsflib')[0], 'rb').read(); r, c = struct.unpack_from('<II', d2, 4); p = zlib.decompress(d2[16 + r:16 + r + c]); return p[12:12 + struct.unpack_from('<I', p, 8)[0]]


def title(g): return re.sub(r' \[\w+\]$', '', g)


def runs(N, n=6):
    C = collections.defaultdict(list); o = collections.Counter()
    for z in N: C[z[0]].append((z[1], z[11]))
    for v in C.values():
        q = [(x[1], round((y[0] - x[0]) / 3)) for x, y in zip(v, v[1:])]
        for a in range(len(q) - n + 1): o[tuple(q[a:a + n])] += 1
    return o


def song(b, notes, st):
    tr = {}; TR = []; N = []; rec = {}; waves = {}; end = 0
    def I(x):
        k = x.dtype.str, x.tobytes()
        if k not in tr: tr[k] = len(TR); TR.append(x)
        return tr[k]
    for d in sorted(notes, key=lambda d: (d['f0'], d['v'])):
        n = d['n']; f0 = d['f0']; t = d['timer']; L = n
        if 0 <= t < 0x7fffffff: L = max(1, min(n, int(round(t / 65536 * FPS)) + 1))
        vol = d['vol'].astype(float)
        if not vol.max(): st['silent'] += 1; continue
        on = np.flatnonzero(vol); n = int(on[-1]) + 1; vol = vol[:n]; L = min(L, n); end = max(end, f0 + n)
        v = I(np.round(vol / vol.max() * 255).astype(np.uint8))
        if d['kind'] == 0:
            h = d['hdr']; vals, cnt = np.unique(h[:max(L, 1)], return_counts=True); hd = int(vals[np.argmax(cnt)]); o = hd - 0x08000000
            if not 0 <= o < len(b) - 16: st['sample not in ROM'] += 1; continue
            if len(vals) > 1: st['notes on several samples'] += 1
            size, loop = struct.unpack_from('<Ii', b, o); hz, base, flag = struct.unpack_from('<HBB', b, o + 8)
            if flag: st['flag %d' % flag] += 1
            if not 0 < size < len(b) - o or not hz: st['odd header'] += 1; continue
            i = int(np.flatnonzero(h == hd)[0]); ll = int(d['llen'][i]); ls = int(d['loop'][i]) - hd - 16 if ll > 0 else -1
            if not (0 <= ls and ls + ll <= size + 16): ls, ll = (loop, size - loop) if 0 <= loop < size else (-1, 0)
            e = ls + ll if ll > 8 else size; ls = ls if ll > 8 else -1
            rid = 'h%x_%d_%d' % (o, ls, e)
            if rid not in rec: x = b[o + 16:o + 16 + e]; x += bytes(e - len(x)); rec[rid] = (hz / (PER * FPS), ls if ls >= 0 else None, e, x)
            step = d['step'][:n].astype(float); held = step[:L][(h[:L] == hd) & (step[:L] > 0)]
            if not len(held): st['no rate'] += 1; continue
            m = 12 * float(np.log2(np.median(held) * d['rate'] / 4096 / hz)); m = float(round(m)) if abs(m - round(m)) < .12 else m
            ch = 4 + (d['chan'] if d['chan'] < 16 else 16 + d['v'])
            N.append([ch, f0, L, m, 'rec ' + rid, float(vol.max()) / 255, v, I(np.zeros(n, np.int16)), 0, 0, None, int(d['key']), None, False, int(d['macro'])]); st['pcm'] += 1
        else:
            c = d['v']; reg = d['reg'][:n]; pan = d['pan'] or 3
            if c == 3:
                q = (reg.astype(np.uint16) & 0x1ff); N.append([3, f0, L, 0., 'noise', float(vol[:4].max()) / 15, v, I(np.zeros(0, np.int16)), I(q), pan, None, int(q[min(1, len(q) - 1)]), None, False, 0]); st['noise'] += 1; continue
            hz = (65536 if c == 2 else 131072) / np.maximum(1, 2048 - (reg.astype(float) % 2048)); pit = 69 + 12 * np.log2(hz / 440); a = pit[:L]; m = float(np.median(a[len(a) // 3:]))
            if c == 2:
                w = np.frombuffer(d['wave'], np.uint8); k = np.stack([w >> 4, w & 15], 1).ravel().astype(int); k = min(np.roll(k, -i).tolist() for i in range(32))
                if len(set(k)) < 2: st['flat wave'] += 1; continue
                up = 1
                while up < 16 and k == k[32 // (2 * up):] + k[:32 // (2 * up)]: up *= 2
                m += 12 * np.log2(up); pit = pit + 12 * np.log2(up); s = 'wave ' + hashlib.md5(bytes(k)).hexdigest()[:8]; waves[s] = k; q = I(np.zeros(0, np.uint8)); lv = float(vol[:4].max()) / 16
            else:
                duty = d['duty'][:n].astype(np.uint8); q = I(duty); s = 'pulse %d' % np.bincount(duty[:L]).argmax(); lv = float(vol[:4].max()) / 15
            m = float(round(m)) + (m - round(m) if abs(m - round(m)) > .12 else 0)
            N.append([c, f0, L, m, s, lv, v, I(np.clip(np.round((pit - m) * 20), -32000, 32000).astype(np.int16)), q, pan, None, int(round(m)), None, False, 0]); st['psg'] += 1
    return dict(notes=sorted(N, key=lambda z: (z[1], z[0])), traces=TR, rec=rec, waves=waves, K=PER, end=end + 1, sec=end / FPS)


def unplayed(b, banks, heard, st):
    """the samples of a game's sample directories that no song plays, one note each at their own speed: sound effects, speech, instruments left over"""
    N = []; tr = []; rec = {}; t = 0
    for P in banks:
        for i, (h, size, loop, hz, base, flag, full) in enumerate(S.directory(b, P)):
            if h in heard or size < 200 or flag or full < .5: continue
            heard.add(h); k = 'h%x_%d_%d' % (h, loop, size); n = int(np.ceil(size / hz * FPS)); n = max(60, n) if loop >= 0 else max(2, n); rec[k] = (hz / (PER * FPS), loop if loop >= 0 else None, size, b[h + 16:h + 16 + size])
            tr += [np.full(n, 255, np.uint8), np.zeros(n, np.int16)]; N.append([4, t, n, 0., 'rec ' + k, 1., len(tr) - 2, len(tr) - 1, 0, 0, None, 60, None, False, OFF + len(N)]); t += n + 60; st['not played'] += 1
    if N: return dict(notes=N, traces=tr, rec=rec, waves={}, K=PER, end=t, sec=t / FPS)


def join(keep):
    """which macros are instruments of several recordings and which are kits -> G.JOIN"""
    use = collections.defaultdict(lambda: collections.defaultdict(collections.Counter)); own = collections.defaultdict(collections.Counter); sec = {}
    for g, f, r in keep:
        for i, (r0, ls, ln, b) in r['rec'].items(): sec[g, i] = (ln / (r0 * PER * FPS), ls is not None)
        for z in r['notes']:
            if z[0] >= 4: use[g, z[14]]['rec ' + z[4][4:]][z[11]] += 1; own[g, z[4][4:]][round(z[11] - z[3])] += 1
    sp = {}; kits = set()
    for (g, p), v in use.items():
        if len(v) < 2: continue
        short = sum(not sec[g, x[4:]][1] and sec[g, x[4:]][0] < 2.5 for x in v); one = sum(len(k) <= 2 for k in v.values())
        if len(v) >= 3 and short >= .7 * len(v) and one >= .7 * len(v): kits.add((g, p)); continue
        sp[g, p] = {x: sorted(k) for x, k in v.items()}
    return (sp, own, kits)


FT = None
def near(i):
    """gun_sf/gather.py's, with the transforms of all recordings made once in each worker: there are thousands here"""
    global FT
    if FT is None: FT = np.fft.rfft(G.FP, 4096).astype(np.complex64)
    r = np.fft.irfft(FT[i + 1:] * np.conj(FT[i]), 4096, axis=1); r = np.maximum(r[:, :200].max(1), r[:, -200:].max(1)); return [(i, i + 1 + int(j), float(r[j])) for j in np.flatnonzero(r > .8)]


G.near = near


def main(out, caps, sets, raw=None):
    keep = []; seen = collections.defaultdict(set); st = collections.defaultdict(collections.Counter)
    dirs = {os.path.basename(os.path.dirname(f)): os.path.dirname(f) for f in glob.glob(glob.escape(sets) + '/**/*.gsflib', recursive=True)}
    for p in sorted(glob.glob(glob.escape(caps) + '/*.pkl')):
        D = pickle.load(gzip.open(p)); g = D['game']; b = image(dirs[g]); t = title(g); heard = set(); banks = {int(x.group(1), 16) - 0x08000000 for f, info, notes in D['songs'] for x in [re.search(r'P=(\w+)', info)] if x}
        for f, info, notes in D['songs']:
            r = song(b, notes, st[g]); heard |= {int(k[1:].split('_')[0], 16) for k in r['rec']}
            if not r['notes']: st[g]['empty songs'] += 1; continue
            q = runs(r['notes']); inn = sum(v for x, v in q.items() if x in seen[t]) / max(1, sum(q.values()))
            if sum(q.values()) > 8 and inn > .8: st[g]['repeats'] += 1; continue
            seen[t] |= set(q); keep.append((g, f, r))
        r = unplayed(b, sorted(banks | set(S.projects(b))), heard, st[g])
        if r: keep.append((g, 'not played in a song', r))
        print('%-52s %s' % (g[:52], dict(st[g])), flush=True)
    G.JOIN = join(keep); print('instruments of several recordings', len(G.JOIN[0]), 'kits', len(G.JOIN[2]))
    t = raw or out + '.raw'; pickle.dump(keep, open(t, 'wb'), 4); del keep
    G.main(out, [t])
    if not raw: os.remove(t)


if __name__ == '__main__': main(*sys.argv[1:])

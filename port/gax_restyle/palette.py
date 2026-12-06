"""Instrument palette: every GAX 3 instrument of a set of games, with its sound and how the composer used it.

harvest(name, lib) reads a GSF set (song pointers from the minigsfs, or a header scan for sets that patch a
song number) and returns the songs and the raw instruments (struct, envelope, row table, sample data).

features(h) adds per instrument:
  spec      spectral fingerprint of its first sample (log band energies, decay shape, zero crossings, length)
  env       volume envelope on a 96-frame grid (0..1)
  tune      semitone tuning: rel note + slot pitch / 128 + 12 log2(f0 in cycles per sample); a note n sounds
            at n + tune + constant on every GAX 3 game (checked: Sigma Star Saga's 171 pitched instruments
            all land within a quarter tone of one value mod 12)
  perc      unpitched / fixed-note instrument (drums, effects)
  looped    the first sample loops (a sustaining sound)
  macro     the row table changes pitch (arpeggio / pitch macro)
and usage habits from the songs that play it:
  notes, rawnote (median note number), sounding (median n + tune), span (10th-90th percentile range)
  off_rate, off_delay   share of notes cut by a note-off before the next event, and the usual delay in rows
  slide_rate, slide     share of notes followed by a volume slide (effect A/B) while they sound, usual effect
  vol                   median volume (effect C) it is played at; None when the songs never set one
"""
import sys, os, json, glob, struct, zlib, collections, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'ghx_gax'))
import gax3

ROM = 0x08000000
SR = 32768
u32 = lambda b, o: struct.unpack_from('<I', b, o)[0]


def load_lib(path):
    b = open(path, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12])
    d = zlib.decompress(b[16 + rl:16 + rl + pl]); off, n = u32(d, 4) & 0x1FFFFFF, u32(d, 8)
    rom = bytearray(off + n); rom[off:off + n] = d[12:12 + n]
    return bytes(rom)


def minis(lib):
    out = []
    for f in sorted(glob.glob(glob.escape(os.path.dirname(lib)) + '/*.minigsf')):
        b = open(f, 'rb').read(); rl, pl = struct.unpack('<II', b[4:12]); x = zlib.decompress(b[16 + rl:16 + rl + pl])
        n = u32(x, 8); data = x[12:12 + n]
        w = u32(data, 0) if len(data) >= 4 else None
        out.append((os.path.basename(f), w if (w is not None and ROM <= w < ROM + 0x2000000) else None))
    return out


def is_v3(rom, p):
    o = p - ROM
    if not (0 <= o < len(rom) - 0x40): return False
    nch = struct.unpack_from('<H', rom, o)[0]
    return 1 <= nch <= 32 and all(ROM <= u32(rom, o + k) < ROM + len(rom) for k in (0xC, 0x10, 0x14))


def harvest(name, lib):
    rom = load_lib(lib)
    ptrs = [(f, p) for f, p in minis(lib) if p]
    if not ptrs: ptrs = [('scan_%x' % p, p) for p in gax3.scan_headers(rom)]
    songs = []; inst = {}; seen = set()
    for fn, p in ptrs:
        if p in seen or not is_v3(rom, p): continue
        seen.add(p)
        try: s = gax3.song(rom, p)
        except Exception: continue
        s['file'] = fn; s['game'] = name
        for u in s['used_instruments']:
            key = (s['instruments'], u)
            if key in inst: continue
            try: x = gax3.instrument(rom, s['instruments'], u)
            except Exception: x = None
            if not x or 'envelope' not in x: continue
            o = x['addr'] - ROM; ns = max([r['smp'] for r in x['rows']] + [1])
            x['raw'] = rom[o:o + 0x18 + 0x18 * ns]
            x['raw_rows'] = rom[x['rowsptr'] - ROM:x['rowsptr'] - ROM + 8 * x['nrows']] if x['nrows'] else b''
            e = x['env'] - ROM; x['raw_env'] = rom[e:e + 4 + 8 * rom[e]]
            x['blobs'] = []
            for k in range(ns):
                try: x['blobs'].append(gax3.sample_data(rom, s['samples'], x['sidx'][k]))
                except Exception: x['blobs'].append(None)
            if any(b is None for b in x['blobs']): continue
            x['game'] = name; x['iset'] = s['instruments']; x['idx'] = u
            inst[key] = x
        songs.append(s)
    return dict(name=name, songs=songs, inst=inst)


# ---------------------------------------------------------------- sound features
def spec(blob):
    x = np.frombuffer(blob, np.uint8).astype(float) - 128          # GAX samples are unsigned 8-bit
    if len(x) < 16: return None
    x = x - x.mean()
    n = min(len(x), 8192); seg = x[:n]
    if n < 16 or not seg.any(): return None
    S = np.abs(np.fft.rfft(seg * np.hanning(n), 8192)) ** 2
    edges = np.unique(np.geomspace(2, 4096, 25).astype(int))
    bands = np.array([S[a:b].sum() for a, b in zip(edges[:-1], edges[1:])]); bands = np.log10(bands / bands.sum() + 1e-6)
    env = np.array([np.sqrt(np.mean(c ** 2)) if len(c) else 0 for c in np.array_split(x[:min(len(x), 32768)], 8)]); env = env / (env.max() + 1e-9)
    zc = np.mean(np.abs(np.diff(np.sign(seg)))) / 2
    v = np.concatenate([bands / 6, env, [zc * 4, math.log10(len(x)) / 5]])
    return v / np.linalg.norm(v)


def env_curve(e):
    pts = sorted(e['points']) if e and e.get('points') else []
    if not pts: return np.ones(96)
    if len(pts) == 1: return np.full(96, min(255, pts[0][1]) / 255)
    return np.interp(np.arange(96), [p[0] for p in pts], [min(255, p[1]) / 255 for p in pts])


def f0_of(x):
    x = x - x.mean()
    if np.sqrt((x ** 2).mean()) < 30: return None
    n = len(x); X = np.fft.rfft(x, 2 * n); ac = np.fft.irfft(X * np.conj(X))[:n]
    cs = np.cumsum(np.r_[0, x * x]); lags = np.arange(1, n // 2)
    d = np.r_[1, cs[n] + (cs[n] - cs[lags]) - 2 * ac[lags]]
    cm = d * np.arange(len(d)) / np.maximum(np.cumsum(d), 1e-9)
    lo, hi = int(SR / 2000), min(int(SR / 40), len(cm) - 2)
    k = lo + int(np.argmin(cm[lo:hi]))
    for j in range(lo, hi):
        if cm[j] < 0.15 and cm[j] <= cm[j + 1]: k = j; break
    if cm[k] > 0.5: return None
    a, b, c = cm[k - 1], cm[k], cm[k + 1]; k = k + 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
    return SR / k


def tuning(x):
    r = x['rows'][0] if x['rows'] else None
    if r is None: return None
    k = max(r['smp'], 1) - 1
    if k >= len(x['blobs']) or len(x['blobs'][k]) < 600: return None
    blob, sl = x['blobs'][k], x['samples'][k]
    s = (np.frombuffer(blob, np.uint8).astype(float) - 128) * 256
    ls, le = sl['loop_start'], sl['loop_end']
    if le > ls + 256 and le <= len(s): s = s[ls:le]
    else: a = min(len(s) // 8, 2000); s = s[a:a + 8192]
    if len(s) < 4096: s = np.tile(s, 4096 // len(s) + 1)[:4096]
    f = f0_of(s[:8192])
    return None if not f else r['rel'] + sl['pitch'] / 128 + 12 * math.log2(f / SR)


# ---------------------------------------------------------------- usage habits
def flat(s):
    """channel -> sorted [(abs row, note or None, instr, fx, param)]; notes transposed, 1 = note-off"""
    R = s['rows']; out = []
    for pats in s['chans']:
        ev = []
        for i, pt in enumerate(pats):
            for (r, kind, note, ins, fx, par) in pt['rows'] or []:
                n = None if kind == 'fx' else (note + pt['transpose'] if note > 1 else note)
                ev.append((i * R + r, n, ins, fx, par))
        out.append(ev)
    return out


def features(h):
    use = collections.defaultdict(lambda: dict(notes=[], offs=[], gaps=[], slides=[], vols=[]))
    for s in h['songs']:
        for ev in flat(s):
            notes = [k for k, e in enumerate(ev) if e[1] and e[1] > 1]
            for j, k in enumerate(notes):
                row, n, ins, fx, par = ev[k]
                U = use[(s['instruments'], ins)]; U['notes'].append(n)
                if fx == 12: U['vols'].append(par)
                end = ev[notes[j + 1]][0] if j + 1 < len(notes) else row + 64
                U['gaps'].append(end - row)
                off = next((e[0] - row for e in ev[k + 1:] if e[0] < end and e[1] == 1), None)
                U['offs'].append(off); U.setdefault('ratios', []).append(None if off is None else off / max(1, end - row))
                sl = next(((e[3], e[4]) for e in ev[k:] if e[0] < end and e[3] in (10, 11) and e[4]), None)
                U['slides'].append(sl)
    for key, x in h['inst'].items():
        x['spec'] = spec(x['blobs'][0]); x['envc'] = env_curve(x.get('envelope'))
        x['tune'] = tuning(x)
        x['perc'] = x['tune'] is None or any(r['fixed'] for r in x['rows'])
        sl = x['samples'][0]; x['looped'] = sl['loop_end'] > sl['loop_start'] + 64
        x['macro'] = len({r['rel'] for r in x['rows']}) > 1
        U = use.get(key, dict(notes=[], offs=[], gaps=[], slides=[], vols=[]))
        N = np.array(U['notes']) if U['notes'] else None
        x['notes'] = 0 if N is None else len(N)
        if N is not None:
            x['rawnote'] = float(np.median(N)); x['span'] = (float(np.percentile(N, 10)), float(np.percentile(N, 90)))
            x['sounding'] = None if x['tune'] is None else x['rawnote'] + x['tune']
            x['distinct'] = len(set(U['notes'])); x['mode'] = collections.Counter(U['notes']).most_common(1)[0][0]
            o = [v for v in U['offs'] if v is not None]
            x['off_rate'] = len(o) / len(N); x['off_delay'] = int(np.median(o)) if o else None
            rt = [v for v in U.get('ratios', []) if v is not None]; x['off_ratio'] = float(np.median(rt)) if rt else None
            sls = [v for v in U['slides'] if v]
            x['slide_rate'] = len(sls) / len(N); x['slide'] = collections.Counter(sls).most_common(1)[0][0] if sls else None
            x['vol'] = float(np.median(U['vols'])) if U['vols'] else None
            x['gap'] = float(np.median(U['gaps']))
    return h


def apply_probe(P, T, fallback=('Sigma Star Saga',), loud=None):
    """replace the sample-based tuning by the one measured on the engine (probe.py). Instruments the probe
    found no steady pitch for become percussive, except in the `fallback` games, where the sample-based value
    plus the game's own (measured) offset is used when it is consistent (spread under 0.6 semitone)."""
    for g, h in P.items():
        diffs = []
        for x in h['inst'].values():
            e = T.get(f"{x['game']}|{x['iset']:x}|{x['idx']}")
            if e is not None and x['tune'] is not None: diffs.append(e - x['tune'])
        off = float(np.median(diffs)) if diffs else None
        ok = off is not None and np.median(np.abs(np.array(diffs) - off)) < 0.6
        for x in h['inst'].values():
            e = T.get(f"{x['game']}|{x['iset']:x}|{x['idx']}")
            if e is None and g in fallback and ok and x['tune'] is not None: e = x['tune'] + off
            x['tune_sample'] = x['tune']; x['tune'] = e
            x['loud'] = (loud or {}).get(f"{x['game']}|{x['iset']:x}|{x['idx']}")
            x['perc'] = e is None or any(r['fixed'] for r in x['rows'])
            if x.get('rawnote') is not None: x['sounding'] = None if e is None else x['rawnote'] + e
    return P

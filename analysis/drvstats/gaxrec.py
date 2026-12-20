#!/usr/bin/env python3
"""GAX Sound Engine (Shin'en): find each song channel's record in RAM, for extract.py's GAX reader.

usage: gaxrec.py <song.minigsf>... [--json out.json] [--show]

GAX keeps one record per song channel in its work area (EWRAM or IWRAM, wherever the game puts it). A record holds
the channel's pattern read pointer (a ROM pointer that steps through the song's pattern bytes), and next to it the
instrument pointer, the order-list pointer, the sample read position (fixed point) and the pitch. No RAM word points
at the sample data itself: the mixer finds the sample from the instrument each frame.

Found from the RAM at each frame (gsf2wav --probe over EWRAM and IWRAM):
  base    the pattern pointer of channel 0, stride the record size, n the channels
  pos     offset (from the pattern pointer word) of the read position; frac its fraction bits, from the jump a
          ping-pong loop makes at its end or the size of the samples it runs through
  ins     offset of the instrument pointer, ord the order-list pointer
  pitch   offset of the pitch (16 bit), and its units per semitone, from how the position step follows it
  vol     offset of the byte that holds the envelope level (0-255)
"""
import sys, os, json, subprocess, tempfile, math, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
G2W = os.path.join(HERE, '..', '..', 'tools', 'gsf2wav')
ROM0 = 0x08000000
REGIONS = ((0x02000000, 65536), (0x03000000, 8192))


def probe(mini, frames, base, words, tmp):
    p = os.path.join(tmp, 'ram.bin')
    subprocess.run([G2W, '--probe', mini, p, str(frames), '0', hex(base), '4', str(words)], check=True, capture_output=True)
    a = np.fromfile(p, '<u4').reshape(frames, words)
    os.remove(p)
    return a


# field offsets from the pattern pointer word, per engine family (GAX 2 record sizes differ between builds:
# 0x58 in 2.02B, 0x5C in 2.3B; GAX 3.0x records are 0x48 bytes). GAX 1.99 (0x58) is GAX 2's record with the pitch
# two bytes lower and, in place of a tick counter, a byte at -0x24 that falls by one a frame from 0xFF after each
# note-on (cdown: the tick is 0xFF minus it); 'gax2c' is a GAX 2 build that marks notes the same way
LAYOUTS = {
    'gax3': dict(pos=8, ins=-4, ord=4, pitch=0x14, tick=-8, env=-0x26, vol=-0x25),
    'gax2': dict(pos=4, ins=-4, ord=None, pitch=-0x1A, tick=-8, env=-0x2A, vol=-0x29),
    'gax1': dict(pos=4, ins=-4, ord=None, pitch=-0x1C, tick=None, cdown=-0x24, env=-0x2A, vol=-0x29),
    # some GAX 2 builds (2.01C, 2.02C, and 2.11 in some games): GAX 2's record, notes marked by a countdown at -0x21
    'gax2c': dict(pos=4, ins=-4, ord=None, pitch=-0x1A, tick=None, cdown=-0x21, env=-0x2A, vol=-0x29),
}


def tick(col, L):
    """the per-channel tick counter (frames since the note began), from a column getter col(byte offset) that
    returns the 32-bit words there"""
    if L.get('tick') is not None: return col(L['tick'])
    o = L['cdown']; c = col(o - o % 4)
    return None if c is None else 0xFF - ((c.astype(np.int64) >> (8 * (o % 4))) & 0xFF)
FRAC = 11                      # read position fraction bits (both families: a ping-pong turn and a sample's end agree)


def is_rom(a): return (a >= ROM0) & (a < 0x0A000000)


def pattern_pointers(a):
    """words that step forward through ROM in small increments: the channels' pattern read pointers"""
    a = a.astype(np.int64)
    rom = is_rom(a).mean(0) > 0.9
    d = np.diff(a, axis=0)
    chg = (d != 0)
    nchg = chg.sum(0)
    pos = ((d > 0) & (d < 64)).sum(0)
    ok = rom & (nchg >= 5) & (pos >= 0.7 * np.maximum(nchg, 1))
    return np.nonzero(ok)[0]


def chain(idx):
    """the run of candidates at a fixed spacing (the record size) with the most hits, a missing slot (a channel
    whose pattern pointer barely moved) costing two hits"""
    s = set(idx.tolist()); best = (0, None, None)
    for st in range(4, 129):                        # 16..512 bytes
        for i in idx:
            if i - st in s: continue
            hits, miss, j, last, gaps = 0, 0, i, i, 0
            while miss <= 1:
                if j in s: hits += 1; last = j; gaps += miss; miss = 0
                else: miss += 1
                j += st
            sc = hits - 2 * gaps
            if hits >= 2 and sc > best[0]: best = (sc, st, (i, last))
    return best


def template_score(a, i0, st, n, L):
    """how well a family's layout fits the records: the read position keeps a steady step and the tick counter
    counts frames"""
    def col(off):
        j = [i0 + k * st + off // 4 for k in range(n)]
        if min(j) < 0 or max(j) >= a.shape[1]: return None
        return a[:, j]
    P, T = col(L['pos']), tick(col, L)
    if P is None or T is None: return 0.0
    P, T = P.astype(np.int64), T.astype(np.int64)
    d = np.diff(P, axis=0)
    big = np.abs(d) >= 4096
    same = big[1:] & (np.abs(d[1:]) == np.abs(d[:-1]))
    dt = np.diff(T, axis=0)
    cnt = ((dt == 1) | (dt < 0)).mean()
    return float(same.mean() / max(1e-9, big.mean()) * min(1.0, big.mean() * 4) * cnt)


def detect(mini, frames=750, skip=150, show=False, chunk=8192):
    """probe EWRAM and IWRAM in 64 KB chunks for pattern pointers (keeps memory low), then probe the span around the
    best chain again and fit the family layouts"""
    with tempfile.TemporaryDirectory(dir=os.environ.get('DRV_TMP')) as tmp:
        for base, words in REGIONS:
            cand = []
            for c0 in range(0, words, chunk):
                a = probe(mini, frames, base + 4 * c0, min(chunk, words - c0), tmp)[skip:]
                cand += (pattern_pointers(a) + c0).tolist()
                del a
            if len(cand) < 2: continue
            sc, st, span = chain(np.array(sorted(cand)))
            if not st: continue
            i0, i1 = span; n = (i1 - i0) // st + 1
            w0 = max(0, i0 - 2 * st); w1 = min(words, i1 + 2 * st)
            a = probe(mini, frames, base + 4 * w0, w1 - w0, tmp)[skip:]
            j0 = i0 - w0
            fits = {fam: template_score(a, j0, st, n, L) for fam, L in LAYOUTS.items()}
            fam = max(fits, key=fits.get)
            # families whose records differ only in how notes are marked (a tick counter or a countdown) both fit when
            # a build keeps both; the margin is taken over the families with another layout
            same = lambda f, g: all(LAYOUTS[f].get(x) == LAYOUTS[g].get(x) for x in ('pos', 'ins', 'pitch', 'env', 'vol'))
            other = max([v for k, v in fits.items() if not same(k, fam)] or [0.0])
            rec = dict(base=int(base + 4 * i0), stride=int(4 * st), n=int(n), song=os.path.basename(mini),
                       family=fam if fits[fam] > 0.15 and fits[fam] > 3 * other else None, fits={k: round(v, 3) for k, v in fits.items()})
            if show: rec.update(layout(a, j0, st, n, False))
            return rec
    return None


def detect_set(files, tries=3, **kw):
    """the first of up to `tries` songs (longest files first) whose records are found"""
    fs = sorted(files, key=lambda f: -os.path.getsize(f))[:tries]
    for f in fs:
        r = detect(f, **kw)
        if r: return dict(r, song=os.path.basename(f))
    return None


def layout(a, i0, st, n, show):
    a = a.astype(np.int64)
    """per-offset analysis of the records (offsets in words from the pattern pointer word)"""
    offs = range(-st + 1, st)
    W = {o: np.stack([a[:, i0 + k * st + o] for k in range(n)], 1) for o in offs if 0 <= i0 + o and i0 + (n - 1) * st + o < a.shape[1]}
    # read position: steady step between resets (|step| repeats exactly frame after frame), not a ROM pointer
    best, pos = 0, None
    for o, v in W.items():
        if o == 0 or is_rom(v).mean() > 0.2: continue
        d = np.diff(v, axis=0)
        nz = np.abs(d[d != 0])
        if len(nz) < 20 or np.median(nz) < 4096 or np.median(v) >= 1 << 27: continue
        same = (d[1:] != 0) & (np.abs(d[1:]) == np.abs(d[:-1]))
        sc = same.mean()
        if sc > best: best, pos = sc, o
    out = dict(pos=4 * pos if pos is not None else None, pos_score=round(float(best), 3))
    if pos is None: return out
    # instrument and order-list pointers: ROM pointers that stay put for long stretches; the order-list pointer
    # moves in steps of 4 (one pattern), the instrument pointer jumps
    ins = ordp = None; cands = []
    for o, v in W.items():
        if o in (0, pos) or is_rom(v).mean() < 0.5: continue
        d = np.diff(v, axis=0); d = d[(d != 0) & is_rom(v[1:]) & is_rom(v[:-1])]
        cands.append((4 * o, len(d), int(np.median(np.abs(d))) if len(d) else 0))
    for o4, nd, md in sorted(cands, key=lambda c: abs(c[0])):
        if nd and md == 4 and ordp is None: ordp = o4
        elif nd and md != 4 and ins is None: ins = o4
    out.update(ins=ins, ord=ordp, rom_fields=cands)
    if pos is None: return out
    P = W[pos]; d = np.diff(P, axis=0)
    step = np.abs(d)
    # pitch: a 16-bit half whose value tracks log2(step) with one slope for all instruments (the intercept is the
    # sample's own tuning); fitted within each channel and instrument
    good = (d[1:] != 0) & (np.abs(d[1:]) == np.abs(d[:-1]))
    I = W[ins // 4][2:] if ins is not None else np.zeros_like(P[2:])
    fits = []
    for o, v in W.items():
        if o == pos: continue
        for h in (0, 16):
            x = ((v[2:] >> h) & 0xFFFF)
            xs, ys = [], []
            for k in range(P.shape[1]):
                for ii in set(I[good[:, k], k].tolist()):
                    m = good[:, k] & (I[:, k] == ii)
                    if m.sum() < 5: continue
                    xx = x[m, k].astype(float); yy = np.log2(step[1:][m, k].astype(float))
                    if np.std(xx) == 0: continue
                    xs.append(xx - xx.mean()); ys.append(yy - yy.mean())
            if len(xs) < 2: continue
            X = np.concatenate(xs); Y = np.concatenate(ys)
            if len(X) < 30: continue
            c = float(np.corrcoef(X, Y)[0, 1])
            if c > 0.95:
                b = float((X * Y).sum() / (X * X).sum())
                fits.append((round(c, 4), 4 * o + h // 8, round(1 / (12 * b), 2)))
    fits.sort(reverse=True)
    out['pitch_fits'] = fits[:4]
    if fits: out['pitch'], out['pitch_units'] = fits[0][1], fits[0][2]
    # tick counter: a word that counts frames up from 1 and falls back exactly where a note starts
    tick, best = None, 0
    for o, v in W.items():
        if o in (0, pos) or is_rom(v).mean() > 0.1: continue
        dv = np.diff(v, axis=0)
        if ((dv == 1) | (dv < 0) | (dv == 0)).mean() < 0.97 or (dv == 1).mean() < 0.3: continue
        sc = ((v[1:] == 1) & (dv < 0)).sum() + 0.0
        if sc > best: best, tick = sc, o
    out['tick'] = 4 * tick if tick is not None else None
    on = np.zeros(P.shape, bool)
    if tick is not None: on[1:] = (np.diff(W[tick], axis=0) < 0) & (W[tick][1:] <= 2)
    # envelope level: a byte that is high when a note starts and mostly falls afterwards; the byte after it holds
    # the channel volume
    env, best = None, 0
    for o, v in W.items():
        if o in (0, pos, tick): continue
        for bb in range(4):
            x = (v >> (8 * bb)) & 0xFF
            dx = np.diff(x, axis=0)
            mv = (dx != 0).mean()
            if mv < 0.02 or x.max() < 128: continue
            dn = (dx < 0).sum() / max(1, (dx != 0).sum())
            hi = (x[on] >= 0.5 * x.max()).mean() if on.any() else 0
            sc = dn * hi * min(1, mv * 5)
            if sc > best: best, env = sc, 4 * o + bb
    out.update(env=env, vol=env + 1 if env is not None else None, env_score=round(float(best), 3))
    out['pos'] = int(out['pos']) if out.get('pos') is not None else None
    if show:
        for k, v in out.items(): print(' ', k, v)
    return out


def find_records(ram, stride):
    """(index of channel 0's pattern pointer word, channels) in a probe of the work area (frames x words)"""
    idx = pattern_pointers(ram)
    if len(idx) < 1: return None
    s = set(idx.tolist()); best = None
    for i in idx:
        if i - stride // 4 in s: continue
        hits, gaps, miss, j, last = 0, 0, 0, i, i
        while miss <= 1:
            if j in s: hits += 1; last = j; gaps += miss; miss = 0
            else: miss += 1
            j += stride // 4
        sc = hits - 2 * gaps
        if best is None or sc > best[0]: best = (sc, i, (last - i) // (stride // 4) + 1)
    return best[1], best[2]


def tag_skip(mini):
    """the skip= tag (seconds before the music starts: rips that boot the game and let it start the song)"""
    try:
        b = open(mini, 'rb').read()
        rs, ps = int.from_bytes(b[4:8], 'little'), int.from_bytes(b[8:12], 'little')
        t = b[16 + rs + ps:]
        if not t.startswith(b'[TAG]'): return 0.0
        for ln in t[5:].decode('latin-1').splitlines():
            if ln.startswith('skip='): return float(ln[5:])
    except (OSError, ValueError): pass
    return 0.0


def config(dirs_songs):
    """per set: the engine family and record size (majority over the songs tried) and the work-RAM span to probe"""
    out = {}
    for name, files in dirs_songs:
        recs = []
        for f in sorted(files)[:8]:
            sk = int(tag_skip(f) * 60)
            r = detect(f, frames=sk + 750, skip=sk + 150)
            if r and r['family']: recs.append(r)
            if len(recs) >= 4: break
        if not recs: out[name] = None; continue
        fam = collections.Counter(r['family'] for r in recs).most_common(1)[0][0]
        st = collections.Counter(r['stride'] for r in recs if r['family'] == fam).most_common(1)[0][0]
        recs = [r for r in recs if r['family'] == fam and r['stride'] == st]
        lo = min(r['base'] for r in recs); hi = max(r['base'] + r['n'] * r['stride'] for r in recs)
        rb = 0x03000000 if lo >= 0x03000000 else 0x02000000
        rs = max(rb, (lo - 0x1000) & ~0xFF); re_ = min(rb + (0x8000 if rb == 0x03000000 else 0x40000), hi + 0x1000 + 8 * st)
        out[name] = dict(family=fam, stride=st, region=[rs, (re_ - rs) // 4], tried=[(r['song'], hex(r['base']), r['n'], r['fits'][fam]) for r in recs])
    return out


def main():
    """gaxrec.py <set dir>... --json out.json [--show]: per GSF set the GAX family, record size and work-RAM span"""
    a = sys.argv[1:]
    js = a[a.index('--json') + 1] if '--json' in a else None
    dirs = [x for x in a if os.path.isdir(x)]
    res = json.load(open(js)) if js and os.path.exists(js) else {}
    for d in dirs:
        name = os.path.basename(d.rstrip('/'))
        if name in res: continue
        fs = [os.path.join(dp, f) for dp, _, ff in os.walk(d) for f in ff if f.endswith(('.minigsf', '.gsf'))]
        r = config([(name, fs)])[name]
        res[name] = r
        print(name[:60], '->', r and {k: (v if k != 'region' else [hex(v[0]), v[1]]) for k, v in r.items()}, flush=True)
        if js: json.dump(res, open(js, 'w'), indent=1)


if __name__ == '__main__':
    main()

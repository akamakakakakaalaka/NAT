#!/usr/bin/env python3
"""Per-song driver statistics from one GSF track (MP2000, or the Natsume, Quintet or Konami GUN driver, or Shin'en's GAX).

usage: extract.py <jobs.jsonl> <out.jsonl> [-j N] [--seconds S]
jobs: {"group": ..., "game": ..., "file": minigsf path, "length": s,
       optional "driver": "quintet" | "gun" | "gax", and for "gun": "gun": {"base", "stride", "n"} (the mixer's channel
       records in IWRAM), for "gax": "gax": {"family", "stride", "region"} (gaxrec.py: the record layout and the
       work-RAM span to log; the records themselves are found again in each song)}. Resumable.

Two emulator runs per song (tools/gsf2wav, mGBA core):
  1. --only pcm --deep : the DirectSound-only output, and a 1252-byte record per video frame
     (hardware registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and channel structs)
  2. --only psg        : the four PSG channels only
  3. GUN and GAX only: --probe : the software mixer's channel records (GAX: the engine's work RAM), every frame
Everything below is measured from those; nothing is taken from tags or documentation.
"""
import json, os, sys, struct, hashlib, subprocess, tempfile, math, collections
import numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
G2W = os.path.join(ROOT, 'tools', 'gsf2wav')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'trace'))
sys.path.insert(0, HERE)
from psf import load

FPS = 16777216 / 280896
RATE = 32000
DT = np.dtype([('hw', '<u2', 24), ('psg', '<u2', 32),
               ('d1src', '<u4'), ('d1cur', '<u4'), ('d1cnt', '<u2'), ('d1pad', '<u2'),
               ('d2src', '<u4'), ('d2cur', '<u4'), ('d2cnt', '<u2'), ('d2pad', '<u2'),
               ('fa_dma', '<u2'), ('fa_rms', '<u2'), ('fb_dma', '<u2'), ('fb_rms', '<u2'),
               ('si', '<u4'), ('sinfo', 'u1', 0x50), ('ch', 'u1', (12, 0x40)), ('cgb', 'u1', (4, 0x40))])
assert DT.itemsize == 1252


# ------------------------------------------------------------------ ROM image of a minigsf (lib chain + overlay)
class Img(bytes):
    """program image; .base = bus address of byte 0 (0x08000000 cartridge ROM, 0x02000000 multiboot in EWRAM)"""
    base = 0x08000000


def rom_image(mini):
    img = bytearray(); mb = []
    def apply(path, depth=0):
        ep, off, data, tags = load(path)
        if ep and (depth > 0 or not mb): mb[:] = [ep >> 24 == 2]
        lib = tags.get('_lib')
        if lib and depth < 4: apply(os.path.join(os.path.dirname(path), lib), depth + 1)
        if data and off is not None:
            o = off & 0x01FFFFFF
            if len(img) < o + len(data): img.extend(b'\0' * (o + len(data) - len(img)))
            img[o:o + len(data)] = data
        for n in range(2, 10):                      # _lib2.._lib9 overlay after the file's own data
            ln = tags.get('_lib%d' % n)
            if not ln or depth >= 4: break
            keep = mb[:]; apply(os.path.join(os.path.dirname(path), ln), depth + 1); mb[:] = keep
    apply(mini)
    r = Img(img)
    if mb and mb[0]: r.base = 0x02000000
    return r


def rd(img, a, fmt):
    o = a - getattr(img, 'base', 0x08000000)
    if not 0 <= o <= len(img) - struct.calcsize(fmt): return None
    return struct.unpack_from(fmt, img, o)


# ------------------------------------------------------------------ sample descriptors (identity, loop, content)
def periodicity(x):
    n = len(x)
    if n < 64: return 0.0
    x = x - x.mean()
    if not x.any(): return 0.0
    c = np.fft.irfft(np.abs(np.fft.rfft(x, 2 * n)) ** 2)[:n]
    c = c / c[0]
    hi = min(n // 2, 2048)
    neg = np.nonzero(c[1:hi] < 0)[0]
    if not len(neg): return 0.0
    lo = int(neg[0]) + 1                      # the peak after the first zero crossing: the period
    return float(c[lo:hi].max()) if hi > lo + 1 else 0.0


def describe(data, loop, ls, rate):
    x = np.frombuffer(data, np.int8).astype(np.float64)
    nz = np.nonzero(x)[0]
    if len(nz) < 16: return None
    h = hashlib.sha1(data).hexdigest()[:16]
    body = x[:8192]
    per = periodicity(body[:4096])
    e = np.abs(x)
    b = np.array_split(e, 128) if len(e) >= 128 else [e]
    env = np.array([v.mean() for v in b]); env = (env / (env.max() + 1e-9) * 255).round().astype(int).tolist()
    S = np.abs(np.fft.rfft(body * np.hanning(len(body)))) ** 2 + 1e-9
    bands = np.array_split(S[1:], 32); spec = np.log10(np.array([v.mean() for v in bands]))
    spec = ((spec - spec.max()) * 20).clip(-255, 0).round().astype(int).tolist()
    rms = float(np.sqrt((x ** 2).mean()) / 128)
    drum = (not loop) and per < 0.5
    return dict(hash=h, size=len(x), loop=bool(loop), ls=int(ls) if loop else None, rate=float(rate),
                periodicity=round(per, 3), drum=bool(drum), rms=round(rms, 4), env=env, spec=spec)


def mp2k_wave(img, wav, cache):
    if wav in cache: return cache[wav]
    r = None
    h = rd(img, wav, '<HHIII')
    if h:
        typ, st, freq, ls, size = h
        if 0 < size < 0x400000 and typ in (0, 1):
            o = wav - getattr(img, 'base', 0x08000000) + 16
            data = img[o:o + (size if typ == 0 else (size + 63) // 64 * 33)]
            loop = (st & 0xC000) != 0 and ls < size
            r = describe(data, loop, ls, freq / 1024.0)
            if r: r['type'] = typ
    cache[wav] = r
    return r


def nat_headers(img):
    """every plausible Natsume sample header in the image: u32 size, u16 rate, u8 fine, u8 root, u32 loop flag,
    u32 loop start, then the signed 8-bit data. -> sorted array of (data start, data end) addresses"""
    n = len(img) // 4 - 4
    a = np.frombuffer(img[:4 * (n + 4)], '<u4').astype(np.int64)
    size, w1, loop, ls = a[:n], a[1:n + 1], a[2:n + 2], a[3:n + 3]
    rate, root = w1 & 0xFFFF, (w1 >> 24) & 0xFF
    ok = (size >= 16) & (size < 0x400000) & (rate >= 1000) & (rate <= 65535) & (root < 128) & ((loop == 0) | (loop == 1)) & (ls <= size)
    i = np.nonzero(ok)[0]
    st = 0x08000000 + 4 * i + 16
    keep = st - 0x08000000 + size[i] <= len(img)
    return st[keep], (st + size[i])[keep], (4 * i)[keep]


def nat_sample(img, addr, cache):
    """the Natsume sample whose data holds addr (the driver starts its DMA 16 bytes into the data, after
    queueing the first 16 bytes itself); the closest header before addr wins"""
    if addr in cache: return cache[addr]
    if '_hdrs' not in cache: cache['_hdrs'] = nat_headers(img)
    st, en, off = cache['_hdrs']
    r = None
    j = np.searchsorted(st, addr, side='right') - 1
    while j >= 0 and addr - st[j] < 0x400000:
        if st[j] <= addr < en[j]:
            o = int(off[j])
            size, rate, fine, root, loop, ls = struct.unpack_from('<IHBBII', img, o)
            r = describe(img[o + 16:o + 16 + size], loop, ls, rate)
            if r: r.update(hdr=0x08000000 + o, root=root, offset=int(addr - st[j]))
            break
        j -= 1
        if addr - st[j] > 0x40000: break
    cache[addr] = r
    return r


def qt_records(img):
    """Quintet ("Ochiai") driver: samples are back-to-back records [u32 size incl. the 6-byte header][u16 rate]
    [int8 data]. -> sorted arrays (header address, size, rate) of every record that sits in a chain of two or more"""
    n2 = len(img) // 2
    b = np.frombuffer(img[:2 * n2], '<u2')
    n = n2 - 3
    rate = b[2:n + 2]
    c = np.nonzero((rate >= 2000) & (rate <= 44100))[0]
    size = b[c].astype(np.int64) | (b[c + 1].astype(np.int64) << 16)
    k = (size >= 64) & (size < 0x200000) & (size % 2 == 0)
    c, size = c[k], size[k]
    ok = np.zeros(n + 1, bool); ok[c] = True
    nxt = c + size // 2
    inb = nxt < n
    follow = np.zeros(len(c), bool); follow[inb] = ok[nxt[inb]]
    keep = np.zeros(n + 1, bool); keep[c[follow]] = True; keep[nxt[inb & follow]] = True
    j = np.nonzero(keep)[0]
    sz = b[j].astype(np.int64) | (b[j + 1].astype(np.int64) << 16)
    base = getattr(img, 'base', 0x08000000)
    return base + 2 * j, sz, b[j + 2].astype(np.int64)


def qt_sample(img, addr, cache):
    """the Quintet sample whose data holds addr (the driver queues the first 32 bytes of the note's window itself and
    starts the DMA 32 bytes into it). Records outside a chain (a bank's only or last sample) are found from a DMA
    start 38 bytes past a valid header, and then also cover later addresses in the same sample."""
    if addr in cache: return cache[addr]
    if '_qt' not in cache: cache['_qt'] = qt_records(img); cache['_qx'] = []
    hd, sz, rt = cache['_qt']
    base = getattr(img, 'base', 0x08000000)
    hit = None
    j = np.searchsorted(hd, addr, side='right') - 1
    while j >= 0 and addr - hd[j] < 0x200000:
        if hd[j] + 6 <= addr < hd[j] + sz[j] + 64: hit = (int(hd[j]), int(sz[j]), int(rt[j])); break
        j -= 1
    if hit is None:
        hit = next((x for x in cache['_qx'] if x[0] + 6 <= addr < x[0] + x[1] + 64), None)
    if hit is None:
        h = rd(img, addr - 38, '<IH')
        if h and 64 <= h[0] < 0x200000 and h[0] % 2 == 0 and 2000 <= h[1] <= 44100 and addr - 38 - base + h[0] <= len(img):
            hit = (addr - 38, h[0], h[1]); cache['_qx'].append(hit)
    r = None
    if hit:
        o = hit[0] - base
        key = ('_qs', hit[0])
        if key not in cache: cache[key] = describe(img[o + 6:o + hit[1]], False, 0, hit[2])
        if cache[key]: r = dict(cache[key], hdr=hit[0], offset=int(addr - hit[0] - 6 - 32))
    cache[addr] = r
    return r


def gun_maps(img, table):
    """Konami GUN driver sample bounds. Builds from late 2001 on: a 12-byte header before the data, [u32 rate
    (the mixer step that plays it at its own pitch)][u32 length][u32 loop offset, -1 = none]. The 2001 build
    with 12-byte channels (table=True): instrument entries [u32 start][u32 params][u32 end].
    -> arrays sorted by end: end, start, loop offset (-1 none), step"""
    base = getattr(img, 'base', 0x08000000)
    n = len(img) // 4
    w = np.frombuffer(img[:4 * n], '<u4').astype(np.int64)
    if not table:
        rt, L, lp = w[0:n - 2], w[1:n - 1], w[2:n]
        s = base + 4 * np.arange(1, n - 1) + 8
        ok = (L >= 16) & (L < 0x400000) & ((lp == 0xFFFFFFFF) | (lp < L)) & (rt >= 64) & (rt < 0x10000) & (s - base + L <= len(img))
        E, S, LP, RT = s[ok] + L[ok], s[ok], np.where(lp[ok] == 0xFFFFFFFF, -1, lp[ok]), rt[ok]
    else:
        x, e = w[0:n - 2], w[2:n]
        ok = (x >= base) & (x < base + len(img)) & (e > x + 16) & (e - x < 0x400000) & (e <= base + len(img))
        E, S = e[ok], x[ok]; LP = np.full(len(E), -1); RT = np.zeros(len(E), np.int64)
    o = np.argsort(E, kind='stable')
    return E[o], S[o], LP[o], RT[o]


def gun_sample(img, end, first, cache, table=False):
    """the GUN sample that ends at `end` (within 16 bytes for the 2001 build, which counts 16-byte blocks) and
    holds `first` (the first read position seen for the note)"""
    key = ('_gs', end, first)
    if key in cache: return cache[key]
    if '_gun' not in cache: cache['_gun'] = gun_maps(img, table)
    E, S, LP, RT = cache['_gun']
    slack = 16 if table else 0
    i0, i1 = np.searchsorted(E, end - slack, 'left'), np.searchsorted(E, end + slack, 'right')
    best = None
    for i in range(i0, i1):
        if S[i] <= first and (best is None or S[i] > S[best]): best = i
    r = None
    if best is not None:
        st, e, lp, rt = int(S[best]), int(E[best]), int(LP[best]), int(RT[best])
        o = st - getattr(img, 'base', 0x08000000)
        k2 = ('_gd', st, e)
        if k2 not in cache: cache[k2] = describe(img[o:o + e - st], lp >= 0, max(lp, 0), 0)
        if cache[k2]: r = dict(cache[k2], start=st, end=e, step0=rt)
    cache[key] = r
    return r


# ------------------------------------------------------------------ envelope descriptors
def env_shape(v, released_at=None):
    """v: per-frame level of one note (any scale). -> attack, decay, sustain fraction, release (frames), class"""
    v = np.asarray(v, float); n = len(v)
    if n < 2 or v.max() <= 0: return None
    pk = v.max(); p = int(np.argmax(v >= 0.95 * pk))
    gate = n if released_at is None else max(p + 1, min(n, released_at))
    seg = v[p:gate]
    # sustain plateau: the longest run of (nearly) constant level after the peak, before the release
    best = (0, p, p)
    i = 0
    while i < len(seg):
        j = i
        while j + 1 < len(seg) and abs(seg[j + 1] - seg[i]) <= 0.02 * pk: j += 1
        if j - i + 1 > best[0]: best = (j - i + 1, p + i, p + j + 1)
        i = j + 1
    if best[0] >= 3:
        sus = v[best[1]] / pk; dec = best[1] - p
        rel = (n - gate) if released_at is not None else (n - best[2])
    else:
        sus = v[gate - 1] / pk; dec = gate - 1 - p; rel = n - gate
    cls = 'perc' if sus <= 0.12 else 'flat' if (sus >= 0.9 and dec <= 1) else 'decay-sustain'
    return dict(a=p, d=int(dec), s=round(float(sus), 3), r=int(rel), n=n, cls=cls)


def summarize_env(lst):
    if not lst: return None
    a = np.array([[e['a'], e['d'], e['s'], e['r'], e['n']] for e in lst], float)
    c = collections.Counter(e['cls'] for e in lst)
    return dict(attack=float(np.median(a[:, 0])), attack_mean=float(a[:, 0].mean()), decay=float(np.median(a[:, 1])),
                sustain=float(np.median(a[:, 2])), sustain_mean=float(a[:, 2].mean()), release=float(np.median(a[:, 3])),
                release_mean=float(a[:, 3].mean()), length=float(np.median(a[:, 4])),
                cls={k: c[k] / len(lst) for k in ('perc', 'flat', 'decay-sustain')}, n=len(lst))


# ------------------------------------------------------------------ PSG
def psg_pitch(p, c):
    """MIDI pitch per frame for channel c (noise: log2 of the clock, in semitones above 1 Hz)"""
    if c in (0, 1):
        reg = p[:, 0] if c == 0 else p[:, 4]
        f = 131072.0 / np.maximum(1, 2048 - (reg & 2047))
    elif c == 2:
        reg = p[:, 7]; size64 = (p[:, 9] >> 2) & 1
        f = 65536.0 / np.maximum(1, 2048 - (reg & 2047)) / np.where(size64 == 1, 2, 1)
    else:
        r = p[:, 10] & 7; s = (p[:, 10] >> 4) & 15
        f = 524288.0 / np.where(r == 0, 0.5, r) / 2.0 ** (s + 1)
        return 12 * np.log2(f)
    return 69 + 12 * np.log2(f / 440.0)


_WC = {}
def wave_cycle(p, t):
    """the 32 (or 64) nibbles the wave channel plays at frame t, centred"""
    key = p[t, 9].item() & 6, p[t, 14:30].astype('<u2').tobytes()
    if key in _WC: return _WC[key]
    b = key[1]
    bank = (key[0] >> 1) & 1; size64 = (key[0] >> 2) & 1
    nib = np.array([[x >> 4, x & 15] for x in b]).ravel().astype(float)
    cyc = nib if size64 else nib[32 * bank:32 * bank + 32]
    cyc = cyc - 7.5
    # the buffer may hold the waveform 2 or 4 times over (e.g. one 32-nibble wave in both banks in 64-nibble
    # mode): keep one period and count the repeats, which raise the pitch by an octave each doubling
    reps = 1
    while len(cyc) // reps >= 8 and len(cyc) % (2 * reps) == 0:
        q = len(cyc) // (2 * reps)
        if np.array_equal(cyc[:q], cyc[q:2 * q]) and np.array_equal(cyc[:2 * q], np.tile(cyc[:q], 2)): reps *= 2
        else: break
    one = cyc[:len(cyc) // reps]
    if len(_WC) > 4096: _WC.clear()
    _WC[key] = (one, reps)
    return _WC[key]


def wave_canon(cyc):
    """rotate so the fundamental has zero phase (sine-like start), resample to 32 points"""
    F = np.fft.rfft(cyc) * (32 / len(cyc))
    if len(F) < 17: F = np.concatenate([F, np.zeros(17 - len(F), complex)])
    F = F[:17]
    k = np.arange(len(F))
    ph = np.angle(F[1]) if abs(F[1]) > 1e-6 else 0.0
    F = F * np.exp(-1j * k * (ph + np.pi / 2))     # fundamental -> -sin phase i.e. cos(...-pi/2): a rising zero at 0
    return np.fft.irfft(F, 32), np.abs(F[1:17]) / 16


def psg_stats(d, w0):
    p = d['psg'][w0:].astype(np.int64); h = d['hw'][w0:].astype(np.int64)
    N = len(p); dur = N / FPS
    out = {}
    cnth = h[:, 15]; cl = h[:, 14]
    ratio = np.choose(np.clip(cnth & 3, 0, 2), [0.25, 0.5, 1.0])
    master = (((cl & 7) + 1) + (((cl >> 4) & 7) + 1)) / 16.0
    lev = h[:, 0:4].astype(float)
    sounding = lev > 0
    out['polyphony'] = float(sounding.sum(1).mean())
    out['channels_used'] = int((sounding.mean(0) > 0.03).sum())
    pw_total = 0; pw = []
    wave_sum = np.zeros(32); harm_sum = np.zeros(16); wave_w = 0
    for c in range(4):
        s = sounding[:, c]; o = {}
        o['active'] = float(s.mean())
        pitch = psg_pitch(p, c)
        lvl = lev[:, c] / (16.0 if c == 2 else 15.0)
        # amplitude in units of one full-scale square channel at master 8/8, PSG ratio 100 %
        if c == 2:
            amp = np.zeros(N)
            for t in np.nonzero(s)[0]:
                cyc, reps = wave_cycle(p, t); amp[t] = cyc.std() / 7.5 * (lev[t, 2] / 16.0)
                pitch[t] += 12 * math.log2(reps)
        else:
            amp = lvl.copy()
        amp = amp * master * ratio
        pwr = amp ** 2
        pw.append(float(pwr.mean())); pw_total += pwr.mean()
        o['level'] = float(lvl[s].mean()) if s.any() else 0.0
        o['loud_db'] = float(10 * np.log10(pwr[s].mean())) if s.any() and pwr[s].mean() > 0 else None
        # notes
        starts = []
        for t in np.nonzero(s)[0]:
            if t == 0 or not s[t - 1] or lev[t, c] > lev[t - 1, c] or abs(pitch[t] - pitch[t - 1]) >= 0.75:
                starts.append(t)
        o['notes_s'] = len(starts) / dur
        envs = []
        ends = []
        for i, t0 in enumerate(starts):
            t1 = t0
            lim = starts[i + 1] if i + 1 < len(starts) else N
            while t1 < lim and s[t1]: t1 += 1
            ends.append(t1)
            if t1 - t0 >= 2:
                e = env_shape(lev[t0:t1, c])
                if e: envs.append(e)
        o['env'] = summarize_env(envs)
        if s.any():
            pv = pitch[s]
            o['pitch_med'] = float(np.median(pv)); o['pitch_p10'] = float(np.percentile(pv, 10)); o['pitch_p90'] = float(np.percentile(pv, 90))
        if c in (0, 1) and s.any():
            dty = h[s, 8 + c]
            o['duty'] = [float((dty == k).mean()) for k in range(4)]
        if c == 0 and s.any(): o['sweep'] = float(h[s, 10].mean())
        if c == 3 and s.any():
            o['noise7'] = float(h[s, 11].mean()); o['noise_clocks'] = len(set(h[s, 12].tolist()))
        if c != 2 and starts:     # hardware envelope (NRx2 step time) in use at note starts
            col = {0: 1, 1: 5, 3: 11}[c]
            o['hw_env'] = float(np.mean([((p[t, col] >> 4) & 7) != 0 for t in starts]))
        rt = h[s, 4 + c]
        if s.any(): o['pan'] = [float((rt == 3).mean()), float((rt == 2).mean()), float((rt == 1).mean())]   # both, L, R
        # role in the arrangement
        if o['active'] < 0.03: role = 'off'
        elif c == 3: role = 'perc'
        else:
            m = o['pitch_med']; role = 'bass' if m < 52 else 'mid' if m < 67 else 'high'
        o['role'] = role
        if c == 2 and s.any():
            for t in np.nonzero(s)[0]:
                cyc, reps = wave_cycle(p, t)
                if not cyc.any() or cyc.std() == 0: continue
                wv, hm = wave_canon(cyc)
                wave_sum += wv / (cyc.std()); harm_sum += hm / (np.linalg.norm(hm) + 1e-9); wave_w += 1
            o['distinct_waves'] = len(set(h[s, 13].tolist()))
        out[f'ch{c + 1}'] = o
    out['balance'] = [x / pw_total for x in pw] if pw_total > 0 else None
    out['loud_db'] = float(10 * np.log10(pw_total)) if pw_total > 0 else None
    if wave_w:
        out['wave_shape'] = (wave_sum / wave_w).round(4).tolist(); out['wave_harm'] = (harm_sum / wave_w).round(4).tolist()
        out['wave_frames'] = wave_w
    out['ratio'] = float(ratio.mean()); out['master'] = float(master.mean())
    return out


# ------------------------------------------------------------------ PCM
def mp2k_pcm(d, w0, img):
    ch = d['ch'][w0:]; N = len(ch); dur = N / FPS
    st = ch[:, :, 0].astype(int); env = ch[:, :, 9].astype(int)
    wav = ch[:, :, 0x24:0x28].copy().view('<u4')[:, :, 0]
    key = ch[:, :, 8].astype(int)
    on = st != 0
    cache = {}; notes = []
    for k in range(12):
        t = 0
        while t < N:
            if not on[t, k]: t += 1; continue
            t0 = t; rel = None
            t += 1
            while t < N and on[t, k] and wav[t, k] == wav[t0, k] and key[t, k] == key[t0, k] \
                    and not ((st[t - 1, k] & 0x40) and not (st[t, k] & 0x40)):
                if rel is None and (st[t, k] & 0x40): rel = t - t0
                t += 1
            notes.append(dict(k=k, t0=t0, t1=t, rel=rel, wav=int(wav[t0, k]), key=int(key[t0, k]),
                              adsr=ch[t0, k, 4:8].tolist(), typ=int(ch[t0, k, 1]),
                              freq=int(ch[t0, k, 0x20:0x24].copy().view('<u4')[0]),
                              env=env[t0:t, k].tolist()))
    act = (on & (env > 0)).sum(1)
    out = dict(voices_mean=float(act.mean()), voices_p95=float(np.percentile(act, 95)), voices_max=int(act.max()),
               ge1=float((act >= 1).mean()), ge2=float((act >= 2).mean()), ge3=float((act >= 3).mean()))
    return notes, cache, out


def fifo_pcm(d, w0, img, kind):
    """Natsume and Quintet: each FIFO is one voice, streamed by DMA straight from the sample in ROM at a
    timer-set rate. A note starts when the FIFO starts, when the DMA moves to another sample, or when it is
    re-armed (the DMA address jumps back). Natsume: a loop is the DMA moved to the sample's loop start (header).
    Quintet: samples carry no loop flag (the song's E7 command sets a percent window); a re-arm of the same
    sample at the same rate is a loop when the previous pass had reached the end of the sample, or when it
    restarts past the note's own start point."""
    r = d[w0:]; N = len(r)
    cnth = r['hw'][:, 15].astype(int)
    notes = []; cache = {}
    look = nat_sample if kind == 'natsume' else qt_sample
    act = np.zeros(N, int)
    for k, (src, cur, cnt, rms, vbit, tl) in enumerate((('d1src', 'd1cur', 'd1cnt', 'fa_rms', 2, 17), ('d2src', 'd2cur', 'd2cnt', 'fb_rms', 3, 19))):
        S = r[src].astype(np.int64); C = r[cur].astype(np.int64); E = (r[cnt].astype(int) & 0x8000) > 0
        TM = r['hw'][:, tl].astype(int)
        smp = [look(img, int(v), cache) if v else None for v in S]
        playing = np.zeros(N, bool)
        for t in range(N):
            if not E[t]: continue
            m = smp[t]
            if m and kind == 'natsume': playing[t] = m['hdr'] + 16 <= C[t] <= m['hdr'] + 16 + m['size'] + 64
            elif m: playing[t] = m['hdr'] + 6 <= C[t] <= m['hdr'] + 6 + m['size'] + 64
            else: playing[t] = r[rms][t] > 0
        act += playing
        t = 0
        while t < N:
            if not playing[t]: t += 1; continue
            t0 = t; t += 1; nloop = 0; loffs = []
            while t < N and playing[t]:
                a, b = smp[t], smp[t0]
                if S[t] != S[t - 1] or C[t] < C[t - 1]:
                    if kind == 'natsume':
                        if S[t] == S[t - 1] or not (a and b and a['hash'] == b['hash'] and b['loop'] and abs(a['offset'] - (b['ls'] or 0)) <= 32): break
                        nloop += 1
                    else:
                        if not (a and b and a['hdr'] == b['hdr'] and TM[t] == TM[t - 1]): break
                        adv = max(1, C[t - 1] - C[t - 2]) if t - 2 >= t0 and C[t - 1] > C[t - 2] else 256
                        at_end = C[t - 1] + 2 * adv >= b['hdr'] + 6 + b['size']
                        if not (at_end or a['offset'] > b['offset'] + 64): break
                        nloop += 1; loffs.append(max(0, a['offset']))
                elif kind != 'natsume' and t - 2 >= t0 and smp[t] and C[t] - C[t - 1] > 4 * max(1, C[t - 1] - C[t - 2]):
                    break
                t += 1
            lv = np.where((cnth[t0:t] >> vbit) & 1, 1.0, 0.5)
            tsel = (cnth[t0] >> (10 + 4 * k)) & 1
            rel = int(r['hw'][t0, 19 if tsel else 17]); pre = int(r['hw'][t0, 20 if tsel else 18]) & 3
            hz = 16777216 / max(1, 65536 - rel) / (1, 64, 256, 1024)[pre]
            notes.append(dict(k=k, t0=t0, t1=t, rel=None, wav=int(S[t0]), rom=bool(0x08000000 <= S[t0] < 0x0A000000),
                              env=lv.tolist(), freq=hz, loops=nloop, loffs=loffs))
    out = dict(voices_mean=float(act.mean()), voices_p95=float(np.percentile(act, 95)), voices_max=int(act.max()),
               ge1=float((act >= 1).mean()), ge2=float((act >= 2).mean()), ge3=float((act >= 3).mean()), cap=2)
    return notes, cache, out


def nat_pcm(d, w0, img):
    return fifo_pcm(d, w0, img, 'natsume')


def gun_fields(ram, stride):
    """per-frame fields of each GUN mixer channel record (all builds: +0 read position in ROM)
    12-byte (2001): +4 u16 blocks of 16 bytes left, +0xA flags (0x80 = on), +0xB volume; no resampling
    16/20/24/28-byte: +4 bytes left, +8 low half = step, +0xE flags, +0xF volume (+0x10 L/R volume from 20 bytes)"""
    w = stride // 4
    n = ram.shape[1] // w
    R = ram[:, :n * w].reshape(len(ram), n, w).astype(np.int64)
    P = R[:, :, 0]
    if stride == 12:
        left = (R[:, :, 1] & 0xFFFF) * 16; step = np.zeros_like(P)
        V = (R[:, :, 2] >> 24) & 0xFF; F = (R[:, :, 2] >> 16) & 0x80
    else:
        left = R[:, :, 1]; step = R[:, :, 2] & 0xFFFF
        V = (R[:, :, 3] >> 24) & 0xFF; F = (R[:, :, 3] >> 16) & 0x80
    return P, left, step, V, F


def gun_pcm(d, w0, img, ram, stride):
    """GUN: a software mixer in IWRAM mixes up to ~12 voices into a RAM buffer that DMA feeds to the FIFOs.
    Each channel record holds the read position, bytes left to the sample's end, the resampling step and the
    volume. A note: the channel switched on, or its read position jumped (another sample or a re-trigger).
    A loop: the position went back while the end stayed and the previous frame had run out of sample."""
    P, left, step, V, F = gun_fields(ram[w0:], stride)
    N, K = P.shape
    rom = (P >= 0x08000000) & (P < 0x0A000000)
    on = (F > 0) & rom
    adv = np.zeros_like(P); adv[1:] = P[1:] - P[:-1]
    moving = on & (np.abs(adv) > 0)
    real = moving.sum(0) >= 10                                # slots that are mixer channels in this song
    end = P + left
    cache = {}; notes = []
    act = np.zeros(N, int)
    slack = 16 if stride == 12 else 0
    for k in np.nonzero(real)[0]:
        play = on[:, k].copy()
        act += play & (V[:, k] > 0)
        t = 0
        while t < N:
            if not play[t]: t += 1; continue
            t0 = t; t += 1; loops = 0; lofs = []; advs = []
            while t < N and play[t]:
                a = P[t, k] - P[t - 1, k]
                if a < 0 or end[t, k] != end[t - 1, k] and abs(end[t, k] - end[t - 1, k]) > slack:
                    pa = advs[-1] if advs else 256
                    if a < 0 and abs(end[t, k] - end[t - 1, k]) <= slack and left[t - 1, k] <= 2 * pa:
                        loops += 1; lofs.append((P[t, k], pa - left[t - 1, k])); t += 1; continue
                    break
                if a > 0:
                    if advs and a > 4 * max(advs[-1], 16): break
                    advs.append(int(a))
                t += 1
            if not advs: continue
            adv_med = float(np.median(advs))
            first = int(P[t0, k])                                  # the sample starts at or before the first position seen
            s = gun_sample(img, int(end[t0, k]), first, cache, stride == 12)
            st = int(np.median(step[t0:t, k])) if stride != 12 else 0
            nat = (s['step0'] / st * adv_med * FPS) if (s and s['step0'] and st) else adv_med * FPS
            loffs = [int(p - s['start'] - extra) for p, extra in lofs] if s else []
            notes.append(dict(k=int(k), t0=t0, t1=t, rel=None, wav=int(end[t0, k]), first=first, freq=adv_med * FPS,
                              native=nat, env=V[t0:t, k].astype(float).tolist(), loops=loops, loffs=loffs, s=s))
    out = dict(voices_mean=float(act.mean()), voices_p95=float(np.percentile(act, 95)), voices_max=int(act.max()),
               ge1=float((act >= 1).mean()), ge2=float((act >= 2).mean()), ge3=float((act >= 3).mean()),
               cap=int(real.sum()), slots_seen=int(real.sum()))
    return notes, cache, out


# ------------------------------------------------------------------ GAX (Shin'en): song-channel records in work RAM
def gax_tables(img):
    """song info triples (pattern data, instrument table, sample table): three ROM pointers in a row, in both the
    GAX 3 song header (+0x0C) and the GAX 2 song info block"""
    base = getattr(img, 'base', 0x08000000)
    W = np.frombuffer(img[:len(img) // 4 * 4], '<u4').astype(np.int64)
    ok = (W >= base) & (W < base + len(img)) & (W % 4 == 0)
    return W, np.nonzero(ok[:-2] & ok[1:-1] & ok[2:])[0], base


def gax_instrument(img, ip, fam):
    """slots (pitch in 1/32 semitone, ping-pong, start, loop start, loop end) and rows (rel, slot) of an instrument"""
    base = getattr(img, 'base', 0x08000000); o = ip - base
    if not 0 <= o < len(img) - 0x100: return None
    b = img
    sidx = list(b[o + 1:o + 5])
    u32 = lambda q: struct.unpack_from('<I', b, q)[0]
    if fam == 'gax3':
        rowsptr, nrows = u32(o + 0x14), b[o + 0x11]
        slot = lambda k: dict(pitch=struct.unpack_from('<h', b, o + 0x18 + 0x18 * k)[0], bidir=b[o + 0x1B + 0x18 * k],
                              start=u32(o + 0x1C + 0x18 * k), ls=u32(o + 0x20 + 0x18 * k), le=u32(o + 0x24 + 0x18 * k))
    else:
        q0 = o + 12 + 28 * 4
        rowsptr, nrows = u32(q0 + 12), b[q0 + 9]
        slot = lambda k: dict(pitch=struct.unpack_from('<h', b, o + 12 + 28 * k + 26)[0], bidir=b[o + 13 + 28 * k],
                              start=u32(o + 16 + 28 * k), ls=u32(o + 20 + 28 * k), le=u32(o + 24 + 28 * k))
    rows = []
    r0 = rowsptr - base
    for r in range(min(nrows, 64)):
        if not 0 <= r0 + 8 * r < len(b) - 8: break
        rows.append((struct.unpack_from('<b', b, r0 + 8 * r)[0], b[r0 + 8 * r + 2], b[r0 + 8 * r + 1]))
    return dict(sidx=sidx, slot=slot, rows=rows)


def gax_sample(img, ip, fam, cache):
    """the sample an instrument plays (the slot named by its first sounding row), via the sample table of the song
    whose instrument table lists it; GAX 3 samples are unsigned, so they are hashed and described as signed.
    Slot layouts: GAX 3 0x18 bytes from +0x18 (s16 tuning in 1/32 semitone, ping-pong flag at +3, start, loop start,
    loop end); GAX 2 28 bytes from +12 (ping-pong at +1, start +4, loop start +8, loop end +12, tuning +26).
    Rows (8 bytes): s8 transposition (0 = silent), fixed-pitch flag, slot number."""
    key = ('_gx', ip)
    if key in cache: return cache[key]
    if '_gxt' not in cache: cache['_gxt'] = gax_tables(img)
    W, trip, base = cache['_gxt']
    r = None
    ins = gax_instrument(img, ip, fam)
    if ins:
        rel, sl, fixed = next(((rl, s, fx) for rl, s, fx in ins['rows'] if rl), (1, 1, 0))
        k = max(1, sl) - 1
        if k < 4:
            sl_ = ins['slot'](k); si = ins['sidx'][k]
            for q in trip:
                it = (W[q + 1] - base) // 4
                if not (0 <= it < len(W)) or ip not in W[it:it + 256]: continue
                st = (W[q + 2] - base) // 4 + 2 * si
                if not 0 <= st < len(W) - 1: continue
                sp, sn = int(W[st]), int(W[st + 1])
                if not (base <= sp < base + len(img)) or not 16 < sn < 0x200000 or sl_['le'] > sn + 1: continue
                raw = bytes(img[sp - base:sp - base + sn])
                if fam == 'gax3': raw = bytes(np.frombuffer(raw, np.uint8) ^ 0x80)
                loop = sl_['le'] > sl_['ls']
                end = sl_['le'] if 0 < sl_['le'] <= sn else sn
                s0 = min(sl_['start'], max(0, end - 16))
                d = describe(raw, loop, 0, 0)
                if not d: break
                d.update(size=int(end - s0), loop=bool(loop), ls=int(sl_['ls'] - s0) if loop else None, pingpong=bool(sl_['bidir'] & 1),
                         rate=0.0, slot_pitch=int(sl_['pitch']), row_rel=int(rel), fixed=bool(fixed))
                # GAX stores no sample rate, and games tune a sample either in its slot or in the instrument rows (most
                # Vicarious Visions games leave every slot at 0), so rate 0: the sample's rate is the rate it is played at
                d['drum'] = bool((not loop) and d['periodicity'] < 0.5)
                r = d; break
    cache[key] = r
    return r


def gax_pcm(d, w0, img, ram, cfg):
    """GAX: one record per song channel in the engine's work RAM, found again in each song (the engine allocates them
    after mix buffers whose size follows the song's mixing rate). A note starts where the record's tick counter falls
    back; it lasts until the next note, the end of a one-shot sample (the read position stops) or silence. The level
    is the envelope byte times the channel volume byte; the playback rate is the read position's step per frame."""
    import gaxrec
    L = gaxrec.LAYOUTS[cfg['family']]; st = cfg['stride'] // 4
    R = ram[w0:]
    fr = gaxrec.find_records(R[::2].astype(np.int64), cfg['stride'])      # the whole song: some channels enter late
    if not fr: return [], {}, dict(voices_mean=0.0, voices_p95=0.0, voices_max=0, ge1=0.0, ge2=0.0, ge3=0.0, cap=0, slots_seen=0)
    i0, n = fr
    cols = lambda off: np.stack([R[:, i0 + k * st + off // 4] for k in range(n) if 0 <= i0 + k * st + off // 4 < R.shape[1]], 1).astype(np.int64)
    byte = lambda off: (cols(off - off % 4) >> (8 * (off % 4))) & 0xFF
    P, I, T = cols(L['pos']), cols(L['ins']), gaxrec.tick(cols, L)
    E, V = byte(L['env']), byte(L['vol'])
    po = L['pitch']; PI = (cols(po - po % 4) >> (8 * (po % 4))) & 0xFFFF
    n = P.shape[1]
    N = len(P)
    dP = np.zeros_like(P); dP[1:] = P[1:] - P[:-1]
    lvl = E * V / 255.0
    sounding = (dP != 0) & (lvl > 0) & (I >= 0x08000000) & (I < 0x0A000000)
    on = np.zeros_like(P, bool); on[1:] = (T[1:] < T[:-1]) & (T[1:] <= 2)
    on |= sounding & ~np.r_[np.zeros((1, n), bool), sounding[:-1]]
    cache = {}; notes = []
    act = sounding.sum(1)
    for k in range(n):
        starts = list(np.nonzero(on[:, k])[0]) + [N]
        for a, b in zip(starts[:-1], starts[1:]):
            seg = sounding[a:b, k]
            if not seg.any(): continue
            last = a + int(np.nonzero(seg)[0][-1]) + 1
            steps = np.abs(dP[a + 1:last, k]); steps = steps[steps > 0]
            if not len(steps): continue
            rate = float(np.median(steps)) / (1 << gaxrec.FRAC) * FPS
            ip = int(np.median(I[a:last, k]))
            s = gax_sample(img, ip, cfg['family'], cache)
            back = int(((dP[a + 1:last, k] < 0)).sum())
            notes.append(dict(k=int(k), t0=int(a), t1=int(last), rel=None, wav=ip, freq=rate,
                              pitch=int(np.median(PI[a:last, k])), env=lvl[a:last, k].tolist(), loops=back, s=s))
    song_ch = (np.diff(cols(0), axis=0) != 0).sum(0) >= 3          # song channels step through patterns; FX voices do not
    out = dict(voices_mean=float(act.mean()), voices_p95=float(np.percentile(act, 95)), voices_max=int(act.max()),
               ge1=float((act >= 1).mean()), ge2=float((act >= 2).mean()), ge3=float((act >= 3).mean()),
               cap=int(song_ch.sum()), slots_seen=int((sounding.sum(0) > 0).sum()))
    return notes, cache, out


def native_rate(n):
    """the sample's own rate: MP2000 WaveData rate (freq/1024, i.e. the rate at key 60), Natsume header rate;
    a header value outside 1-65.5 kHz (some fixed-frequency MP2000 drums) gives way to the rate it is played at"""
    r = n['s']['rate'] if n['s'] else 0
    return r if 1000 <= r <= 65535 else n.get('rate', 0)


def pcm_stats(d, w0, img, kind, ram=None, stride=0, cfg=None):
    is_mp2k = kind == 'mp2000'
    if is_mp2k: notes, cache, out = mp2k_pcm(d, w0, img)
    elif kind == 'gun': notes, cache, out = gun_pcm(d, w0, img, ram, stride)
    elif kind == 'gax': notes, cache, out = gax_pcm(d, w0, img, ram, cfg)
    else: notes, cache, out = fifo_pcm(d, w0, img, kind)
    dur = (len(d) - w0) / FPS
    for n in notes:
        if is_mp2k: s = mp2k_wave(img, n['wav'], cache)
        elif kind == 'natsume':
            s = nat_sample(img, n['wav'], cache)
            if s and s.get('offset', 0) > 64 and not s['loop']: s = None
        elif kind == 'quintet': s = qt_sample(img, n['wav'], cache)
        else: s = n.get('s')
        n['s'] = s
    if kind in ('quintet', 'gun'):
        # Quintet samples (and the 2001 GUN build's) carry no loop flag: a sample some note looped on is a looping one
        seen = collections.defaultdict(list)
        for n in notes:
            if n['s'] and n.get('loops'): seen[n['s']['hash']] += n.get('loffs') or [0]
        for n in notes:
            if not n['s']: continue
            s = dict(n['s'])
            if s['hash'] in seen and not s['loop']:
                s['loop'] = True; s['ls'] = int(min(max(0, np.median(seen[s['hash']])), s['size'] - 1))
            if kind == 'gun': s['rate'] = round(float(n['native']), 1)   # GUN headers hold a mixer step, not Hz
            s['drum'] = bool((not s['loop']) and s['periodicity'] < 0.5)
            n['s'] = s
    smp = {}
    groups = collections.defaultdict(list)
    for n in notes:
        s = n['s']
        fr = n.get('freq', 0)
        n['rate'] = fr if 500 < fr < 400000 else (s['rate'] if s else 0)
        role = 'unknown' if not s else ('drum' if s['drum'] else 'melodic')
        n['role'] = role
        for g in set([role, 'all'] + ([f"fifo{'AB'[n['k']]}"] if kind in ('natsume', 'quintet') else [])): groups[g].append(n)
        if s:
            e = smp.setdefault(s['hash'], dict({k: v for k, v in s.items()}, notes=0, roles=collections.Counter(), chans=collections.Counter(), play=[]))
            e['notes'] += 1; e['chans'][n['k']] += 1; e['play'].append(n['rate'])
    out['notes_s'] = len(notes) / dur
    out['n_notes'] = len(notes)
    for g, lst in groups.items():
        o = {}
        o['notes_s'] = len(lst) / dur
        known = [n for n in lst if n['s']]
        if known:
            lp = [n for n in known if n['s']['loop']]
            o['looped'] = len(lp) / len(known)
            if lp:
                o['loop_start_frac'] = float(np.median([n['s']['ls'] / n['s']['size'] for n in lp]))
                o['loop_len_ms'] = float(np.median([(n['s']['size'] - n['s']['ls']) / max(1, n['rate']) * 1000 for n in lp]))
                o['loop_len_frac'] = float(np.median([(n['s']['size'] - n['s']['ls']) / n['s']['size'] for n in lp]))
                o['short_loop'] = float(np.mean([(n['s']['size'] - n['s']['ls']) / max(1, n['rate']) < 0.05 for n in lp]))
            o['sample_ms'] = float(np.median([n['s']['size'] / max(1, n['rate']) * 1000 for n in known]))
            nat = np.array([native_rate(n) for n in known], float); nat = nat[nat > 0]
            if len(nat):
                o['native_rate_med'] = float(np.median(nat))
                o['native_rate_iqr_oct'] = float(np.log2(np.percentile(nat, 75) / np.percentile(nat, 25)))
            o['rate_med'] = float(np.median([n['rate'] for n in known]))
            o['drum_share'] = float(np.mean([n['s']['drum'] for n in known]))
        envs = []
        for n in lst:
            e = env_shape(n['env'], n['rel'])
            if e: envs.append(e)
        o['env'] = summarize_env(envs)
        if is_mp2k:
            a = np.array([n['adsr'] for n in lst], float)
            if len(a): o['adsr_param'] = np.median(a, 0).tolist()
            o['fixed_freq'] = float(np.mean([(n['typ'] & 8) != 0 for n in lst])) if lst else 0.0
        o['busy'] = float(sum(n['t1'] - n['t0'] for n in lst) / (len(d) - w0))
        o['keys_med'] = float(np.median([n['key'] for n in lst])) if is_mp2k and lst else None
        out[g] = o
    if not is_mp2k:
        out['rom_dma'] = float(np.mean([n.get('rom', True) for n in notes])) if notes else None
        out['found_hdr'] = float(np.mean([n['s'] is not None for n in notes])) if notes else None
    samples = [dict({k: v for k, v in e.items() if k not in ('roles', 'chans', 'play', 'start', 'end', 'step0', 'hdr', 'offset')}, chans={str(c): v for c, v in e['chans'].items()},
                    play_rate=float(np.median(e['play'])) if e['play'] else None) for e in smp.values()]
    return out, samples


# ------------------------------------------------------------------ hardware handling
def hw_stats(d, w0):
    r = d[w0:]; h = r['hw'].astype(np.int64)
    cnth = h[:, 15]; out = {}
    for k, (ab, rb, lb, vb, tb, rms, src) in enumerate((('A', 8, 9, 2, 10, 'fa_rms', 'd1cur'), ('B', 12, 13, 3, 14, 'fb_rms', 'd2cur'))):
        u = r[rms] > 0
        o = dict(use=float(u.mean()))
        if u.any():
            R = (cnth[u] >> rb) & 1; L = (cnth[u] >> lb) & 1
            o['both'] = float((R & L).mean()); o['right_only'] = float((R & ~L & 1).mean()); o['left_only'] = float((L & ~R & 1).mean())
            o['full_vol'] = float(((cnth[u] >> vb) & 1).mean()); o['timer1'] = float(((cnth[u] >> tb) & 1).mean())
            cur = r[src][u].astype(np.int64)
            o['src_rom'] = float(((cur >= 0x08000000) & (cur < 0x0A000000)).mean())
            o['src_ram'] = float(((cur >= 0x02000000) & (cur < 0x04000000)).mean())
            o['src_fixed'] = float((r[src][u] == r[src.replace('cur', 'src')][u]).mean())   # fixed-source DMA: the CPU feeds one word
            o['rms'] = float(r[rms][u].mean() / 256 / 128)
        out[f'fifo{ab}'] = o
    for t, (lo, hi) in enumerate(((17, 18), (19, 20))):
        en = (h[:, hi] & 0x80) > 0
        o = dict(on=float(en.mean()))
        if en.any():
            rel = h[en, lo]
            o['rate'] = float(np.median(16777216 / (65536 - rel) / np.choose(h[en, hi] & 3, [1, 64, 256, 1024])))
            o['changes_s'] = float((np.diff(rel) != 0).sum() / (en.sum() / FPS))
            o['distinct'] = len(set(rel.tolist()))
        out[f'tm{t}'] = o
    out['psg_ratio'] = float(np.choose(np.clip(cnth & 3, 0, 2), [0.25, 0.5, 1.0]).mean())
    cl = h[:, 14]
    out['nr50'] = float((((cl & 7) + ((cl >> 4) & 7)) / 14).mean())
    out['bias_res'] = collections.Counter(((h[:, 16] >> 14) & 3).tolist()).most_common(1)[0][0]
    out['bias_level'] = float(np.median(h[:, 16] & 0x3FF))
    si = r['si']
    out['mp2k_frames'] = float((si != 0).mean())
    if (si != 0).any():
        t = int(np.nonzero(si != 0)[0][len(np.nonzero(si != 0)[0]) // 2])
        s = r['sinfo'][t]
        out['mp2k'] = dict(maxchans=int(s[6]), master=int(s[7]), freq_idx=int(s[8]), mode=int(s[9]), reverb=int(s[5]),
                           pcm_freq=int(s[0x14:0x18].copy().view('<i4')[0]))
    return out


# ------------------------------------------------------------------ loudness from the stems
def stem_stats(path):
    import soundfile as sf
    x, sr = sf.read(path, dtype='float64')
    x = x.mean(1) if x.ndim > 1 else x
    blk = sr // 10
    n = len(x) // blk
    if n < 5: return None
    e = (x[:n * blk].reshape(n, blk) ** 2).mean(1)
    db = 10 * np.log10(e + 1e-12)
    a = db > -60
    return dict(rms_db=float(10 * np.log10(e.mean() + 1e-12)), active_db=float(10 * np.log10(e[a].mean())) if a.any() else None,
                active=float(a.mean()), peak_db=float(20 * np.log10(np.abs(x).max() + 1e-9)),
                p95_db=float(np.percentile(db[a], 95)) if a.any() else None, lra=float(np.percentile(db[a], 95) - np.percentile(db[a], 10)) if a.sum() > 10 else None)


def run(job):
    try:
        with tempfile.TemporaryDirectory(dir=os.environ.get('DRV_TMP')) as td:
            sec = '%.2f' % job['seconds']
            a, b, dp = os.path.join(td, 'a.wav'), os.path.join(td, 'b.wav'), os.path.join(td, 'd')
            subprocess.run([G2W, job['file'], a, str(RATE), sec, '0', '--only', 'pcm', '--deep', dp], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
            subprocess.run([G2W, job['file'], b, str(RATE), sec, '0', '--only', 'psg'], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
            d = np.fromfile(dp, DT)
            h = d['hw'].astype(int)
            act = (h[:, 0:4].sum(1) > 0) | (d['fa_rms'] > 0) | (d['fb_rms'] > 0)
            if act.sum() < 60: return dict(job, error='silent')
            w0 = int(np.argmax(act))
            if job.get('skip'): w0 = max(w0, int(job['skip'] * FPS))      # GAX 1.99 rips: the game boots first
            img = rom_image(job['file'])
            is_mp2k = bool((d['si'][w0:] != 0).mean() > 0.5)
            kind = job.get('driver') or ('mp2000' if is_mp2k else 'natsume')
            if kind == 'gax' and is_mp2k: return dict(job, error='mp2000 running')
            ram, stride = None, 0
            if kind == 'gun':
                gc = job['gun']; stride = gc['stride']; pr = os.path.join(td, 'r')
                subprocess.run([G2W, '--probe', job['file'], pr, str(len(d)), '0', hex(gc['base']), '4', str(gc['n'] * stride // 4)],
                               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
                ram = np.fromfile(pr, '<u4').reshape(len(d), -1)
            elif kind == 'gax':
                gc = job['gax']; pr = os.path.join(td, 'r'); rb, rw = gc['region']
                subprocess.run([G2W, '--probe', job['file'], pr, str(len(d)), '0', hex(rb), '4', str(rw)],
                               check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=600)
                ram = np.fromfile(pr, '<u4').reshape(len(d), -1)
            out = dict(job, v=4, mp2k=is_mp2k, driver=kind, frames=len(d) - w0)
            out['hw'] = hw_stats(d, w0)
            out['psg'] = psg_stats(d, w0)
            out['pcm'], out['samples'] = pcm_stats(d, w0, img, kind, ram, stride, job.get('gax'))
            # stems from the music start
            for nm, f in (('pcm_stem', a), ('psg_stem', b)):
                import soundfile as sf
                x, sr = sf.read(f, dtype='float64'); s0 = int(w0 / FPS * sr)
                sf.write(f, x[s0:], sr)
                out[nm] = stem_stats(f)
            return out
    except Exception as e:
        return dict(job, error=repr(e)[:300])


def main():
    a = sys.argv[1:]
    jn = int(a[a.index('-j') + 1]) if '-j' in a else 4
    jobs = [json.loads(l) for l in open(a[0])]
    done = set()
    if os.path.exists(a[1]):
        for l in open(a[1]):
            try: done.add(json.loads(l)['file'])
            except Exception: pass
    jobs = [j for j in jobs if j['file'] not in done]
    print(len(jobs), 'jobs', flush=True)
    with open(a[1], 'a') as fo, ProcessPoolExecutor(jn) as ex:
        for i, r in enumerate(ex.map(run, jobs, chunksize=2)):
            fo.write(json.dumps(r) + '\n'); fo.flush()
            if i % 50 == 0: print(i, r['game'][:40], r.get('error', ''), flush=True)


if __name__ == '__main__':
    main()

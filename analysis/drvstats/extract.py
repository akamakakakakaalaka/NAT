#!/usr/bin/env python3
"""Per-song driver statistics from one GSF track (Natsume GBA driver or MP2000).

usage: extract.py <jobs.jsonl> <out.jsonl> [-j N] [--seconds S]
jobs: {"group": "natsume"|"mp2000", "game": ..., "file": minigsf path, "length": s}. Resumable.

Two emulator runs per song (tools/gsf2wav, mGBA core):
  1. --only pcm --deep : the DirectSound-only output, and a 1252-byte record per video frame
     (hardware registers, PSG state, DMA source addresses, FIFO levels, MP2000 SoundInfo and channel structs)
  2. --only psg        : the four PSG channels only
Everything below is measured from those; nothing is taken from tags or documentation.
"""
import json, os, sys, struct, hashlib, subprocess, tempfile, math, collections
import numpy as np
from concurrent.futures import ProcessPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
G2W = os.path.join(ROOT, 'tools', 'gsf2wav')
sys.path.insert(0, os.path.join(ROOT, 'tools', 'trace'))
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


def nat_pcm(d, w0, img):
    """Natsume: each FIFO is one voice, streamed by DMA straight from the sample in ROM at a timer-set rate.
    A note starts when the FIFO starts, when the DMA moves to another sample or back to the start of the same
    one, or when the same start is re-armed (the DMA address jumps back). A loop is the DMA moved to the
    sample's loop start."""
    r = d[w0:]; N = len(r)
    cnth = r['hw'][:, 15].astype(int)
    notes = []; cache = {}
    act = np.zeros(N, int)
    for k, (src, cur, cnt, rms, vbit) in enumerate((('d1src', 'd1cur', 'd1cnt', 'fa_rms', 2), ('d2src', 'd2cur', 'd2cnt', 'fb_rms', 3))):
        S = r[src].astype(np.int64); C = r[cur].astype(np.int64); E = (r[cnt].astype(int) & 0x8000) > 0
        smp = [nat_sample(img, int(v), cache) if v else None for v in S]
        playing = np.zeros(N, bool)
        for t in range(N):
            if not E[t]: continue
            m = smp[t]
            playing[t] = (m['hdr'] + 16 <= C[t] <= m['hdr'] + 16 + m['size'] + 64) if m else (r[rms][t] > 0)
        act += playing
        t = 0
        while t < N:
            if not playing[t]: t += 1; continue
            t0 = t; t += 1; nloop = 0
            while t < N and playing[t]:
                a, b = smp[t], smp[t0]
                if S[t] != S[t - 1]:
                    if not (a and b and a['hash'] == b['hash'] and b['loop'] and abs(a['offset'] - (b['ls'] or 0)) <= 32): break
                    nloop += 1
                elif C[t] < C[t - 1]: break
                t += 1
            lv = np.where((cnth[t0:t] >> vbit) & 1, 1.0, 0.5)
            tsel = (cnth[t0] >> (10 + 4 * k)) & 1
            rel = int(r['hw'][t0, 19 if tsel else 17]); pre = int(r['hw'][t0, 20 if tsel else 18]) & 3
            hz = 16777216 / max(1, 65536 - rel) / (1, 64, 256, 1024)[pre]
            notes.append(dict(k=k, t0=t0, t1=t, rel=None, wav=int(S[t0]), rom=bool(0x08000000 <= S[t0] < 0x0A000000),
                              env=lv.tolist(), freq=hz, loops=nloop))
    out = dict(voices_mean=float(act.mean()), voices_p95=float(np.percentile(act, 95)), voices_max=int(act.max()),
               ge1=float((act >= 1).mean()), ge2=float((act >= 2).mean()), ge3=float((act >= 3).mean()))
    return notes, cache, out


def native_rate(n):
    """the sample's own rate: MP2000 WaveData rate (freq/1024, i.e. the rate at key 60), Natsume header rate;
    a header value outside 1-65.5 kHz (some fixed-frequency MP2000 drums) gives way to the rate it is played at"""
    r = n['s']['rate'] if n['s'] else 0
    return r if 1000 <= r <= 65535 else n.get('rate', 0)


def pcm_stats(d, w0, img, is_mp2k):
    notes, cache, out = (mp2k_pcm if is_mp2k else nat_pcm)(d, w0, img)
    dur = (len(d) - w0) / FPS
    smp = {}
    groups = collections.defaultdict(list)
    for n in notes:
        s = mp2k_wave(img, n['wav'], cache) if is_mp2k else nat_sample(img, n['wav'], cache)
        if s and not is_mp2k and s.get('offset', 0) > 64: s = None if not s['loop'] else s
        n['s'] = s
        fr = n.get('freq', 0)
        n['rate'] = fr if 500 < fr < 400000 else (s['rate'] if s else 0)
        role = 'unknown' if not s else ('drum' if s['drum'] else 'melodic')
        n['role'] = role
        lab = [f"v{n['k']}" if not is_mp2k else 'all', role, 'all']
        for g in set([role, 'all'] + ([f"fifo{'AB'[n['k']]}"] if not is_mp2k else [])): groups[g].append(n)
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
        out['rom_dma'] = float(np.mean([n['rom'] for n in notes])) if notes else None
        out['found_hdr'] = float(np.mean([n['s'] is not None for n in notes])) if notes else None
    samples = [dict({k: v for k, v in e.items() if k not in ('roles', 'chans', 'play')}, chans=dict(e['chans']),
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
            img = rom_image(job['file'])
            is_mp2k = bool((d['si'][w0:] != 0).mean() > 0.5)
            out = dict(job, v=3, mp2k=is_mp2k, frames=len(d) - w0)
            out['hw'] = hw_stats(d, w0)
            out['psg'] = psg_stats(d, w0)
            out['pcm'], out['samples'] = pcm_stats(d, w0, img, is_mp2k)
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

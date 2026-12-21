"""Procyon Studio "DSE" music (SWDL sample banks + SMDL sequences), as in the Pokemon Mystery Dungeon: Explorers games,
whose 2SF sets hold no SDAT. The files are read straight out of the ROM image: the main bank (bgm.swd) keeps the samples,
each song's own bank (bgmNNNN.swd) the programs, each bgmNNNN.smd the sequence. Used through alt.py:
       alt.py dse <2SF set dir> <catalog path> <alt dir> <inst dir> <listen dir>"""
import os, sys, glob, re, struct, math, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import rip
FMT = {0x0000: 'pcm8', 0x0100: 'pcm16', 0x0200: 'adpcm'}
DELAY = (96, 72, 64, 48, 36, 32, 24, 18, 16, 12, 9, 8, 6, 4, 3, 2)
ARGS = {**{c: 1 for c in (0x91, 0x92, 0x95, 0x9C, 0xA0, 0xA1, 0xA4, 0xA5, 0xA9, 0xAA, 0xAC, 0xB1, 0xB2, 0xB3, 0xB5, 0xB6, 0xBC, 0xBE, 0xBF, 0xC0, 0xC3,
                          0xD0, 0xD1, 0xD2, 0xDB, 0xDF, 0xE0, 0xE1, 0xE3, 0xE7, 0xE8, 0xE9, 0xEF, 0xF6)},
        **{c: 2 for c in (0x93, 0xA8, 0xB4, 0xCB, 0xD3, 0xD5, 0xD6, 0xD7, 0xD8, 0xF2, 0xF8)}, **{c: 3 for c in (0x94, 0xAF, 0xD4, 0xE2, 0xEA, 0xF3)},
        **{c: 4 for c in (0xDD, 0xE5, 0xED, 0xF1)}, **{c: 5 for c in (0xDC, 0xE4, 0xEC, 0xF0)}}


def rom_image(set_dir):
    minis = sorted(glob.glob(os.path.join(set_dir, '**', '*.mini2sf'), recursive=True)); rom = bytearray()
    for q in rip._libs(os.path.dirname(minis[0]), rip.psf(minis[0])):
        off, sz = struct.unpack_from('<II', q['prog'], 0); d = q['prog'][8:8 + sz]
        if len(rom) < off + len(d): rom.extend(bytes(off + len(d) - len(rom)))
        rom[off:off + len(d)] = d
    return bytes(rom), minis


def chunks(b, p):
    out = {}
    while p + 16 <= len(b):
        k = bytes(b[p:p + 4]); n = struct.unpack_from('<I', b, p + 12)[0]
        if k == b'eod ': break
        out.setdefault(k, (p + 16, n)); p = (p + 16 + n + 15) & ~15
    return out


def envelope(b, p):
    on, mult = b[p], b[p + 1]; a, at, dc, su, ho, d2, rl = struct.unpack_from('<7b', b, p + 8)
    return dict(on=on, mult=mult, atkvol=a, attack=at, decay=dc, sustain=su, hold=ho, decay2=d2, release=rl)


def swdl(b):
    """({sample id: info}, {program: [split]}, pcm chunk offset)"""
    nw, ng = struct.unpack_from('<HH', b, 0x46); C = chunks(b, 0x50); S, G = {}, {}
    w = C[b'wavi'][0]
    for i in range(nw):
        o = struct.unpack_from('<H', b, w + 2 * i)[0]
        if not o: continue
        q = w + o; ft, ct, rk = struct.unpack_from('<bbb', b, q + 4); fmt, = struct.unpack_from('<H', b, q + 0x12); rate, pos, lb, ll = struct.unpack_from('<IIII', b, q + 0x20)
        S[struct.unpack_from('<H', b, q + 2)[0]] = dict(ftune=ft, ctune=ct, root=rk, fmt=fmt, loop=b[q + 0x15], rate=rate, pos=pos, lbeg=lb, llen=ll)
    if b'prgi' in C:
        g = C[b'prgi'][0]
        for i in range(ng):
            o = struct.unpack_from('<H', b, g + 2 * i)[0]
            if not o: continue
            q = g + o; pid, ns = struct.unpack_from('<HH', b, q); s = q + 16 + 16 * b[q + 0xB] + 16; L = []
            for k in range(ns):
                z = s + 48 * k; ft, ct, rk = struct.unpack_from('<bbb', b, z + 0x14)
                L.append(dict(lo=b[z + 4], hi=b[z + 5], vlo=b[z + 8], vhi=b[z + 9], smp=struct.unpack_from('<H', b, z + 0x12)[0], ftune=ft, ctune=ct, root=rk, vol=b[z + 0x18], pan=b[z + 0x19], env=envelope(b, z + 0x20)))
            G[pid] = dict(vol=b[q + 4], pan=b[q + 5], splits=L)
    return S, G, C.get(b'pcmd', (None, 0))[0]


def pcm_of(b, base, s):
    """(int16 samples, loop start or None)"""
    from sdatplay import _lib
    p = base + s['pos']; n = (s['lbeg'] + s['llen']) * 4; raw = b[p:p + n]; f = FMT.get(s['fmt'])
    if f == 'adpcm':
        buf = np.frombuffer(raw, np.uint8).copy(); y = np.empty(2 * len(buf) + 16, np.int16); x = y[:_lib.ds_ima_decode(buf.ctypes.data, len(buf), y.ctypes.data)]; ls = max(0, s['lbeg'] - 1) * 8
    elif f == 'pcm16': x = np.frombuffer(raw[:len(raw) & ~1], '<i2'); ls = s['lbeg'] * 2
    elif f == 'pcm8': x = np.frombuffer(raw, np.int8).astype(np.int16) << 8; ls = s['lbeg'] * 4
    else: return None, None
    return np.asarray(x, np.int16), (ls if s['loop'] and ls < len(x) - 8 else None)


def tables(rom):
    """the driver's two envelope duration tables (ms), found in the ROM by how they begin"""
    a = rom.find(struct.pack('<8I', 0, 4, 7, 10, 15, 21, 28, 36)); h = rom.find(struct.pack('<16H', *range(16)))
    while h >= 0 and rom[h + 254:h + 256] != b'\xff\x7f': h = rom.find(struct.pack('<16H', *range(16)), h + 2)
    return (np.frombuffer(rom, '<u4', 128, a).astype(float) if a >= 0 else None), (np.frombuffer(rom, '<u2', 128, h).astype(float) if h >= 0 else None)


def env_of(e, T):
    """DSE envelope -> seconds / centibels as alt.py keeps them"""
    t32, t16 = T
    def sec(v):
        v = max(0, min(127, v))
        if v == 127: return 60.0
        t = t16[v] * e['mult'] / 1000 if e['mult'] and t16 is not None else (t32[v] / 1000 if t32 is not None else 0.004 * v * v / 100)
        return float(min(60.0, t))
    if not e['on']: return dict(attack=0.001, decay=1.0, sustain_cb=0, release=0.1)
    su = max(0, e['sustain']); cb = 1440 if su == 0 else -200 * math.log10(su / 127); atk = 0.001 if e['atkvol'] >= 100 else sec(e['attack']); d2 = sec(e['decay2']) if e['decay2'] >= 0 else 60.0
    dec = sec(e['decay']) + sec(e['hold']) * (cb > 5)
    if cb < 60 and d2 < 12: cb, dec = 960, d2                                          # held at the top, then fading: one slow decay
    elif cb >= 5: dec = dec * 960 / max(60, cb)
    return dict(attack=max(0.001, atk), decay=max(0.01, min(60.0, dec)), sustain_cb=float(min(1440, cb)), release=max(0.01, min(8.0, sec(e['release']))))


def notes_of(b):
    """[(t, dur, key, vel, program, channel)] of an SMDL, played once"""
    tpqn = struct.unpack_from('<H', b, 0x52)[0] or 48; tempo = [(0, 120.0)]; ev = []; p = 0x80
    while p + 16 <= len(b) and b[p:p + 4] == b'trk ':
        n, = struct.unpack_from('<I', b, p + 12); q = p + 16; end = q + n; ch = b[q + 1]; q += 4; t = 0; last = 0; dur = 0; octv = 4; prg = 0; vol = 127; ex = 127; rep = []; guard = 0
        while q < end and guard < 60000:
            guard += 1; c = b[q]; q += 1
            if c < 0x80:
                x = b[q]; q += 1; k = x >> 6; octv += ((x >> 4) & 3) - 2
                if k: dur = int.from_bytes(b[q:q + k], 'big'); q += k
                ev.append((t, dur, octv * 12 + (x & 15), c * (vol / 127) * (ex / 127), prg, ch))
            elif c < 0x90: last = DELAY[c - 0x80]; t += last
            elif c == 0x90: t += last
            elif c == 0x91: last += struct.unpack_from('<b', b, q)[0]; t += last; q += 1
            elif c in (0x92, 0x93, 0x94): last = int.from_bytes(b[q:q + c - 0x91], 'little'); q += c - 0x91; t += last
            elif c == 0x98: break
            elif c == 0x9C: rep.append([q + 1, b[q]]); q += 1
            elif c == 0x9D:
                if rep:
                    rep[-1][1] -= 1
                    if rep[-1][1] > 0: q = rep[-1][0]
                    else: rep.pop()
            elif c == 0xA0: octv = b[q]; q += 1
            elif c == 0xA1: octv += struct.unpack_from('<b', b, q)[0]; q += 1
            elif c in (0xA4, 0xA5): tempo.append((t, float(b[q]))); q += 1
            elif c == 0xAC: prg = b[q]; q += 1
            elif c == 0xE0: vol = b[q]; q += 1
            elif c == 0xE3: ex = b[q]; q += 1
            else: q += ARGS.get(c, 0)
        p = (end + 3) & ~3
    tempo.sort(); T = [(0.0, 0, 120.0)]
    for tk, bpm in tempo: s, k0, b0 = T[-1]; T.append((s + (tk - k0) * 60 / b0 / tpqn, tk, max(20.0, bpm)))
    def sec(tk):
        s, k0, b0 = next(x for x in reversed(T) if x[1] <= tk); return s + (tk - k0) * 60 / b0 / tpqn
    ends = [x[1] for x in T[1:]] + [max((e[0] for e in ev), default=0)]; span = collections.Counter()
    for (s0, k0, b0), k1 in zip(T, ends): span[b0] += max(0, k1 - k0)
    bpm_ = span.most_common(1)[0][0]                       # the tempo most of the song runs at
    return sorted((sec(t), max(0.02, sec(t + d) - sec(t)), k, v, g, c) for t, d, k, v, g, c in ev), bpm_


def files(set_dir):
    rom, minis = rom_image(set_dir); F = {n.rsplit('/', 1)[-1].lower(): d for n, d in rip.rom_files(rom) if n.lower().endswith(('.swd', '.smd'))}; titles = {}
    for m in minis:
        p = rip.psf(m); n = int.from_bytes(p['prog'][8:12], 'little'); titles[n] = (p['tags'].get('title') or os.path.basename(m), os.path.relpath(m, set_dir), rip.secs(p['tags'].get('length')))
    return rom, F, titles


def alt_from_dse(set_dir):
    """-> (alt meta, samples), as xmmod.alt_from_xm. The bank says how a sample is meant to be tuned: note N plays it at
    rate * 2^((N - root)/12 + off), off (near 0) = what ctune / ftune leave of the rate against the driver's 32728 Hz. The
    measured pitch only settles the octave, one for the whole instrument, and corrects a detuned recording by < 1 semitone"""
    import alt
    rom, F, titles = files(set_dir); main = F['bgm.swd']; MS, _, base = swdl(main); T = tables(rom)
    pcm, pitch = {}, {}; insts = {}; used = collections.defaultdict(collections.Counter); songs = []
    def info(i, loc): return MS.get(i) or loc.get(i)
    def pull(i, loc):
        if i not in pcm:
            q = info(i, loc); x, ls = pcm_of(main, base, q) if q else (None, None); pcm[i] = (x, ls) if x is not None and len(x) >= 16 else None
        return pcm[i]
    for nm in sorted(F):
        m = re.fullmatch(r'bgm(\d+)\.smd', nm)
        if not m or nm[:-3] + 'swd' not in F: continue
        S, G, _ = swdl(F[nm[:-3] + 'swd']); ev, bpm = notes_of(F[nm]); loc = {}
        for p, g in G.items():
            z = [x for x in g['splits'] if pull(x['smp'], S)]
            if not z: continue
            off = lambda x: x['ctune'] + (x['ftune'] & 255) / 256 - 12 * math.log2(info(x['smp'], S)['rate'] / 32728)
            sig = (p == 127,) + tuple((x['lo'], x['hi'], x['smp'], x['root'], round(off(x), 1), x['pan'], tuple(x['env'].values())) for x in z)
            if sig not in insts: insts[sig] = dict(n=len(insts), prog=p, z=[dict(x, off=off(x), inf=info(x['smp'], S)) for x in z])
            loc[p] = sig
        for t, d, k, v, p, c in ev:
            if p in loc: used[loc[p]][k] += 1
        songs.append((int(m.group(1)), nm, ev, bpm, loc))
    samples, smeta, sid_of, instruments, ident = {}, {}, {}, [], {}
    def sample(i, inf, rate):
        k = (i, int(round(rate)))
        if k not in sid_of:
            x, ls = pcm[i]; n = sid_of[k] = len(samples); samples[n] = x
            if i not in pitch: pitch[i] = alt.measure_pitch(x, inf['rate'], ls, prior=float(inf['root']))
            smeta[str(n)] = dict(rate=k[1], loop=ls, fmt=FMT[inf['fmt']], root=pitch[i][0], pitch=pitch[i][1])
        return sid_of[k]
    for sig, I in insts.items():
        if not used[sig]: continue
        Z = I['z']; keys = used[sig]; single = np.mean([x['hi'] - x['lo'] <= 2 for x in Z])
        for x in Z: x['sid'] = sample(x['smp'], x['inf'], x['inf']['rate']); x['mr'] = pitch[x['smp']][0]
        drum = sig[0] or (len(Z) >= 4 and single >= 0.7) or all(x['mr'] is None for x in Z); env = env_of(Z[0]['env'], T); out = []
        if drum:
            for k, _ in keys.most_common(48):
                x = next((x for x in Z if x['lo'] <= k <= x['hi']), None)
                if x is None: continue
                r = x['inf']['rate'] * 2 ** ((k - x['root'] + x['off']) / 12)
                if 3000 <= r <= 96000: out.append(dict(s=sample(x['smp'], x['inf'], r), key=int(k), root=float(k), pan=x['pan'], env=env_of(x['env'], T)))
        else:
            at = [x['mr'] - x['root'] + x['off'] for x in Z if x['mr'] is not None]; o = 12 * int(round(float(np.median(at)) / 12))      # the octave the keys sound in
            for x in Z:
                d = (x['mr'] - x['root'] + x['off'] - o) if x['mr'] is not None else 0.0; d -= 12 * round(d / 12); d = d if abs(d) < 1 else 0.0
                x['at'] = o + d; out.append(dict(s=x['sid'], lo=max(0, x['lo'] + o), hi=min(127, x['hi'] + o) if x['hi'] < 127 else 127, root=x['root'] - x['off'] + x['at'], pan=x['pan'], env=env_of(x['env'], T)))
            out = [z for z in out if z['lo'] <= z['hi']]
            I['o'] = o
        if not out: continue
        if drum:                                           # each song's bank holds its part of one big kit: join parts that agree
            new = {z['key']: z for z in out}
            for K in instruments:
                old = {z['key']: z for z in K['zones']} if K['kind'] == 'drum' else None
                if old is None or len({**new, **old}) > 48 or not new.keys() & old.keys() or any(new[k]['s'] != old[k]['s'] for k in new.keys() & old.keys()): continue
                K['zones'] = sorted({**new, **old}.values(), key=lambda z: z['key']); ident[sig] = K['id']; break
            if sig in ident: continue
        ident[sig] = len(instruments); instruments.append(dict(id=len(instruments), name=f"dse p{I['prog']} {'kit' if drum else ''}"[:20].strip(), kind='drum' if drum else 'mel', zones=sorted(out, key=lambda z: z.get('key', z.get('lo'))), env=env))
    kits = {i['id']: {z['key'] for z in i['zones']} for i in instruments if i['kind'] == 'drum'}; tracks = []
    for num, nm, ev, bpm, loc in songs:
        notes = []
        for t, d, k, v, p, c in ev:
            i = ident.get(loc.get(p))
            if i is None or (i in kits and k not in kits[i]): continue
            notes.append(dict(t=round(t, 4), dur=round(d, 4), key=float(k + (0 if i in kits else insts[loc[p]]['o'])), vel=max(1, min(127, int(round(v)))), inst=i, ch=c))
        ti = titles.get(num, (nm[:-4], nm, None)); tracks.append(dict(title=ti[0], file=ti[1], length=round(ev[-1][0] + ev[-1][1], 1) if ev else 0, bpm=round(float(bpm), 1), beat0=0.0, notes=notes))
    game = next((rip.psf(m)['tags'].get('game') for m in glob.glob(os.path.join(set_dir, '**', '*.mini2sf'), recursive=True)[:1]), '')
    return dict(source='dse', title=game, samples=smeta, instruments=instruments, tracks=tracks), samples

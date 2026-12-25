"""SPC files of one game -> its instruments, in the "alt" format of the dsgm pipeline (alt.json + samples.npz), so the
classifier, the listener, the drum judge and the builder treat them like any other game's.

Every sample keeps the loop the game gave it, to the sample. The root key comes from the sound itself: period detector, the
octave from the harmonic series, whole cycles per loop where the loop is short, and the semitone grid the songs play it on.
       spcalt.py effects <dir with one folder per ROM> <alt dir> <inst dir>      samples that only sound effects play
usage: spcalt.py <jobs.json: [{slug, path, files: [...]}]> <alt dir> <inst dir> [seconds per song] [workers] [fewest notes]"""
import sys, os, json, math, collections, subprocess, tempfile, shutil, zlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, '..')
sys.path[:0] = [HERE, os.path.join(D, 'dsgm'), os.path.join(D, 'port', 'kceo_sf'), os.path.join(D, 'port', 'gun_arr')]
from spcread import read, pcm, NOTE
TOOL = os.environ.get('SPCINST', os.path.join(HERE, 'build', 'spcinst'))
RATE = 32000
PERIOD = [1e9, 2048, 1536, 1280, 1024, 768, 640, 512, 384, 320, 256, 192, 160, 128, 96, 80, 64, 48, 40, 32, 24, 20, 16, 12, 10, 8, 6, 5, 4, 3, 2, 1]
DBT = 20 * math.log10(256 / 255) * RATE                              # exponential fall per second, times the rate's period


def soft(x, loop):
    """the chip's own interpolation takes some treble away (its kernel at a whole sample position); players of a SoundFont do
    not do that, so it goes into the sample"""
    x = x.astype(np.float64); nxt = np.append(x[1:], x[loop] if loop is not None else 0.0); prv = np.append(0.0, x[:-1])
    y = (374 * prv + 1305 * x + 369 * nxt) / 2048
    if loop is not None: y[loop] = (374 * x[-1] + 1305 * x[loop] + 369 * (x[loop + 1] if loop + 1 < len(x) else x[loop])) / 2048
    return y


def envelope(a1, a2, gain):
    """{attack, decay, sustain_cb, release} from the chip's registers: one slope and a floor, fitted to the two slopes the chip
    has over the first 2.5 s"""
    t = np.linspace(0.02, 2.5, 80)
    if a1 & 128:
        ar = a1 & 15; att = 0.001 if ar == 15 else 64 * PERIOD[ar * 2 + 1] / RATE; dr = DBT / PERIOD[(a1 >> 4 & 7) * 2 + 16]; sl = 20 * math.log10(((a2 >> 5) + 1) / 8)
        sr = DBT / PERIOD[a2 & 31] if a2 & 31 else 0.0; t1 = -sl / dr; db = np.where(t < t1, -dr * t, sl - sr * (t - t1))
    elif gain < 128: att, db = 0.001, np.zeros(80)
    else:
        m, r = gain >> 5 & 3, PERIOD[gain & 31]; att = 0.001
        if m >= 2: att, db = 64 * r / RATE, np.zeros(80)               # rising
        elif m == 1: db = -DBT / r * t
        else: db = 20 * np.log10(np.maximum(1 - t * RATE / r / 64, 1e-3))
    c = np.maximum(db, -45); best = (1e9, 0, 0)
    for s in (0.0, 0.5, 1, 1.5, 2, 3, 4, 6, 8, 11, 15, 20, 28, 40, 60, 90, 140, 220, 400):
        for fl in (0, 1.2, 2.5, 4, 6, 9, 12, 15, 18, 24, 30, 144):
            e = float(np.mean((np.maximum(np.maximum(-s * t, -fl), -45) - c) ** 2 / (1 + t))) + 1e-6 * fl
            if e < best[0]: best = (e, s, fl)
    _, s, fl = best; rel = 0.15
    if gain >> 5 == 5: rel = min(1.5, max(0.05, 100 * PERIOD[gain & 31] / DBT))     # let go: the driver lets GAIN fade the note
    return dict(attack=round(att, 4), decay=round(100 / s if s else 20.0, 3), sustain_cb=0 if s == 0 else int(round(min(1440, fl * 10))), release=round(rel, 3))


def root_of(x, loop, frac):
    """(MIDI pitch of the sample played at 32 kHz or None, how it was found)"""
    import alt
    p, inf = alt.measure_pitch(x, RATE, loop)
    if p is None: return None, inf
    if loop is not None:                                                 # the loop holds whole cycles
        f = 440 * 2 ** ((p - 69) / 12); L = len(x) - loop; c = round(f * L / RATE)
        if c >= 1:
            q = 69 + 12 * math.log2(c * RATE / L / 440)
            if abs(q - p) < 0.35 and (L < 3000 or abs(q - p) < 0.1): p = q; inf['cycles'] = c
    inf['off_grid'] = round(((p + frac + 0.5) % 1 - 0.5) * 100, 1) if frac is not None else None
    return p, inf


def played(job, sec):
    w = tempfile.mkdtemp(prefix='si', dir=os.environ.get('SI_TMP'))
    try: o = os.path.join(w, 'o.bin'); subprocess.run([TOOL, str(sec), o], input='\n'.join(job['files']) + '\n', text=True, check=True); return read(o)
    finally: shutil.rmtree(w, ignore_errors=True)


def effects(d, known):
    """what only the sound effects of a game play (spcrip's sfxnotes sweep): notes per effect, and the samples out of the sound
    RAM that are not among `known` {(crc, length)}. The sweep does not log envelopes: held at full level"""
    import effects as fx
    S = fx.load(d); ids, B, songs, files = {}, [], [], []
    for b, L in S.items():
        ram = open(b, 'rb').read(); dr = ram[0x1015d] * 256; ram = ram[0x100:0x10100]; memo = {}
        def brr(a):
            o = b''
            while len(o) < 9 * 6000 and a + 9 <= 65536:
                o += ram[a:a + 9]; a += 9
                if o[-9] & 1: return o
            return b''
        def sample(src):
            if src not in memo:
                e = dr + src * 4; memo[src] = 0xffff
                if e + 4 > 65536: return 0xffff
                a, l = ram[e] | ram[e + 1] << 8, ram[e + 2] | ram[e + 3] << 8; x = brr(a)
                if not x: return 0xffff
                at, tail = -1, b''
                if x[-9] & 2:
                    if 0 <= l - a < len(x) and (l - a) % 9 == 0: at = l - a
                    else:
                        tail = brr(l); at = len(x)
                        if not tail: return 0xffff
                k = (len(x), at, x + tail)
                if (zlib.crc32(k[2]), len(k[2])) not in known:
                    if k not in ids: ids[k] = len(B); B.append(k)
                    memo[src] = ids[k]
            return memo[src]
        for i, (x, r) in L.items():
            if i >= 0xe8 or not len(x) or not len(r) or r.max() < 60: continue
            n = np.zeros(len(x), NOTE); n['t'] = x['t']; n['voice'] = x['voice']; n['pitch'] = x['pitch']; n['vol'] = x['vol']; n['src'] = x['src'] & 255; n['adsr1'] = 255; n['adsr2'] = 224; n['held'] = .4; n['sample'] = [sample(int(q)) for q in x['src']]
            n = n[n['sample'] != 0xffff]
            if len(n): songs.append(n); files.append(f'{os.path.basename(b)[5:-4]}:{i:02x}')
    return songs, B, files


def build(job, sec, least=1):
    songs, B = (job['songs'], job['B']) if 'songs' in job else played(job, sec)
    N = np.concatenate(songs) if songs else np.zeros(0); of = np.concatenate([np.full(len(s), k) for k, s in enumerate(songs)])
    ok = (N['sample'] != 0xffff) & (N['pitch'] > 0) & (N['vol'] > 0) & (N['flags'] & 1 == 0); N, of = N[ok], of[ok]
    samples, smeta, insts, drums, key_of = {}, {}, [], [], {}; semi = 12 * np.log2(np.maximum(N['pitch'], 1) / 4096.); gt = []
    for k in range(len(B)):
        m = np.flatnonzero(N['sample'] == k)
        if len(m) < least: continue
        x, loop = pcm(B[k])
        if len(x) < 48 and loop is None or np.abs(x).max() < 200: continue
        y = soft(x, loop)
        if loop is not None and len(x) - loop < 64:                      # a loop of 16-48 samples written out a few times: the same sound, within the limits of the format
            r = -(-64 // (len(x) - loop)); y = np.concatenate([y] + [y[loop:]] * (r - 1))
        st = semi[m]; v = np.exp(2j * np.pi * st).mean(); frac = float(np.angle(v) / 2 / np.pi) if abs(v) > 0.6 else None
        root, inf = root_of(y, loop, frac)
        n = N[m]; held = np.abs(n['held']); env = collections.Counter()
        for a, b, g, h in zip(n['adsr1'].tolist(), n['adsr2'].tolist(), n['gain'].tolist(), held.tolist()): env[(a, b if a & 128 else 0, g if g >> 5 == 5 or not a & 128 else 0)] += min(h, 4) + 0.05
        e = env.most_common(1)[0][0]; sid = len(samples); samples[sid] = np.clip(np.round(y), -32768, 32767).astype(np.int16); T = sorted({int(q) for q in of[m]})
        u = np.round(st).astype(int); c = collections.Counter(u.tolist()); rate = RATE * 2 ** (float(np.median(st)) / 12)
        smeta[str(sid)] = dict(rate=RATE, loop=loop, fmt='pcm16', root=root, pitch=inf, brr=len(B[k][2]), crc=zlib.crc32(B[k][2]), played_loop=None if loop is None else len(x) - loop, semis=dict(c.most_common(24)))
        rec = dict(s=sid, frac=frac, notes=len(m), semis=c, tracks=T, env=envelope(*e), regs=list(e), held=round(float(np.median(held)), 3), vol=float(np.median(n['vol'])), rate=rate, m=m, st=st)
        gt.append(rec)
        if root is not None and inf.get('ap', 1) < .15 and inf['off_grid'] is not None: rec['clean'] = True
    # what the clean samples of the game agree on: a doubtful one is tuned to the notes the songs play it on
    off = [smeta[str(r['s'])]['pitch']['off_grid'] for r in gt if r.get('clean')]; tau = float(np.median(off)) if len(off) >= 3 else 0.0
    for r in gt:
        S = smeta[str(r['s'])]; p = S['pitch']
        if S['root'] is not None and p.get('off_grid') is not None:
            d = (p['off_grid'] - tau + 50) % 100 - 50
            if p.get('ap', 0) >= .15 and abs(d) > 6: S['root'] -= d / 100; p['to_grid'] = round(-d, 1)
    notes = [[] for _ in songs]
    for r in gt:
        S = smeta[str(r['s'])]; root = S['root']; spread = len(r['semis']); L = len(samples[r['s']])
        use = dict(notes=r['notes'], tracks=['%03d' % t for t in r['tracks']], vel=round(min(127, r['vol'] / 2), 1), key_mean=0, held=r['held'], regs=r['regs'],
                   quality=dict(formats={'pcm16': 1}, rate=int(r['rate']), bytes=2 * L, looped=int(S['loop'] is not None), psg=0, zones=1, waves=1))
        if root is not None or spread > 8:
            R_ = root if root is not None else 60.0; ks = R_ + r['st']; i = dict(id=len(insts), kind='mel', name='s%d' % r['s'], zones=[dict(lo=0, hi=127, s=r['s'], root=R_, env=r['env'])], **use)
            i.update(key_lo=int(round(np.percentile(ks, 1))), key_hi=int(round(np.percentile(ks, 99))), key_mean=round(float(ks.mean()), 1), guessed=root is None); insts.append(i); key_of[r['s']] = i['id']
            for t, k, q in zip(of[r['m']].tolist(), ks.tolist(), r['m'].tolist()): notes[t].append(dict(t=float(N['t'][q]), inst=i['id'], key=round(k, 2), dur=float(min(4, abs(N['held'][q]))), vel=min(127, N['vol'][q] / 2), ch=int(N['voice'][q])))
        if spread <= 10 or root is None: drums += [(c, r, s) for s, c in r['semis'].most_common(4) if c >= max(2, 0.08 * r['notes']) or c == max(r['semis'].values())]
    drums.sort(key=lambda t: -t[0])
    for x in range(0, len(drums), 61):                                   # keys are provisional: relabel.py puts each hit on the key it sounds like
        part = drums[x:x + 61]; zs = [dict(lo=27 + j, hi=27 + j, key=27 + j, s=r['s'], root=27 + j - s, env=r['env'], semi=s, n=c) for j, (c, r, s) in enumerate(part)]
        tr = sorted({t for _, r, _ in part for t in r['tracks']})
        insts.append(dict(id=len(insts), kind='drum', name='kit%d' % (x // 61), zones=zs, notes=sum(c for c, *_ in part), tracks=['%03d' % t for t in tr], vel=100.0, key_lo=27, key_hi=26 + len(part), key_mean=50.0,
                          quality=dict(formats={'pcm16': 1}, rate=int(np.median([r['rate'] for _, r, _ in part])), bytes=int(max(2 * len(samples[r['s']]) for _, r, _ in part)), looped=0, psg=0, zones=len(zs), waves=len({r['s'] for _, r, _ in part}))))
    meta = dict(source='spc', title=job['slug'], path=job['path'], samples=smeta, instruments=insts, tracks=[dict(title='%03d' % k, file=job['files'][k], notes=n) for k, n in enumerate(notes)], grid_offset=tau)
    return meta, samples


def one(job, alt_dir, inst_dir, sec, least):
    import alt
    d = os.path.join(alt_dir, job['slug']); out = os.path.join(inst_dir, alt.slug(job['path']) + '.json')
    if os.path.exists(out): return 'have'
    meta, samples = build(job, sec, least)
    if not samples: return 'nothing'
    moved = alt.retune(meta)
    for i in meta['instruments']:                                        # usage in the corrected keys
        if i['id'] in moved: i['key_lo'] += moved[i['id']]; i['key_hi'] += moved[i['id']]; i['key_mean'] += moved[i['id']]
    T = meta.pop('tracks'); meta['tracks'] = [dict(title=t['title'], file=t['file']) for t in T]; alt.save(d, meta, samples)
    n = alt.write_inst(alt.Alt(d), job['path'], job['slug'], inst_dir); return f"{len(samples)} samples, {n} instruments, moved {len(moved)}"


if __name__ == '__main__':
    import concurrent.futures as cf, time
    if sys.argv[1] == 'effects':                                        # spcalt.py effects <sweep dir> <alt dir> <inst dir>
        import glob, re
        root, alt_dir, inst_dir = sys.argv[2:5]; known = {(s['crc'], s['brr']) for f in glob.glob(os.path.join(alt_dir, '*', 'alt.json')) for s in json.load(open(f))['samples'].values()}
        for d in sorted(glob.glob(os.path.join(root, '*/'))):
            n = os.path.basename(d.rstrip('/')); songs, B, files = effects(d.rstrip('/'), known)
            if not B: print(n, 'nothing new'); continue
            known |= {(zlib.crc32(k[2]), len(k[2])) for k in B}; slug = 'fx_' + re.sub(r'[^A-Za-z0-9]+', '_', n)[:60]
            print(n, len(B), one(dict(slug=slug, path='rom/' + n, files=files, songs=songs, B=B), alt_dir, inst_dir, 0, 1), flush=True)
        sys.exit()
    J = json.load(open(sys.argv[1])); alt_dir, inst_dir = sys.argv[2:4]; sec = float(sys.argv[4]) if len(sys.argv) > 4 else 60; nw = int(sys.argv[5]) if len(sys.argv) > 5 else 4; least = int(sys.argv[6]) if len(sys.argv) > 6 else 1
    os.makedirs(alt_dir, exist_ok=True); os.makedirs(inst_dir, exist_ok=True); t0 = time.time()
    with cf.ProcessPoolExecutor(nw) as ex:
        F = {ex.submit(one, j, alt_dir, inst_dir, sec, least): j for j in J}
        for n, f in enumerate(cf.as_completed(F)):
            try: r = f.result()
            except Exception as e: r = 'FAILED ' + type(e).__name__ + ' ' + str(e)[:120]
            if r != 'have' and (len(J) < 100 or n % 25 == 0 or 'FAILED' in r): print(n + 1, '/', len(J), round(time.time() - t0), 's', F[f]['slug'][:50], r, flush=True)

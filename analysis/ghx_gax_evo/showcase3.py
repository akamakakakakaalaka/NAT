"""Showcase render: a GAX song whose chip-like parts are played by GHX-A (the GHX PSG part evolved inside
GAX), on the GBA's own PSG, mixed by the GBA hardware with the game's GAX DirectSound.

PCM half: the game's own GAX engine (tools/gsf2wav) with the moved samples silenced.
PSG half: the moved parts as GHX-A data (pulse -> squares, wave-class -> wave channel, noise -> noise),
played frame by frame by ghxa.GHXA (revision 1.0 = the verified Ver.01206t core) and written into the
running GBA (gsf2wav --inject). Levels are set inside the data and by the PSG master (NR50) and the
PSG/DMA ratio, not by mixing afterwards.

usage: showcase3.py <game pkl> <song name> <revision 1.0-2.4> <out dir> [seconds]
"""
import sys, os, json, pickle, shutil, glob, tempfile, subprocess, collections
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
SP = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(SP, 'gpsg')); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'ana'))
import showcase as S
import showcase2 as S2
import ghxbank as B
import wclass as W
import classify as C
import ghxa, gba, verify_core as V

ROOT = os.environ.get('NAT_ROOT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
HOST = os.environ.get('GHX_HOST', os.path.join(SP, 'ghxhost', 'sm2.gbs'))
GSF2WAV = ROOT + '/tools/gsf2wav'
SR = 48000; FPS = 16777216 / 280896
TABLES = 0x7A00                                    # 16-byte wave tables (the rest of the last free range)
B.FREE = [(0x54B9, 0x54ED), (0x54EF, 0x647B), (0x647B, 0x7358), (0x79A1, TABLES)]
frame_rms, pcm = S2.frame_rms, S2.pcm
CH = {'pulse': (0, 1), 'wave': (2,), 'noise': (3,)}
WLV = {0x20: 1.0, 0x80: 0.75, 0x40: 0.5, 0x60: 0.25, 0x00: 0.0}       # NR32 code -> level
WCMD = {1.0: 3, 0.75: 4, 0.5: 2, 0.25: 1, 0.0: 0}                     # wave volume step value


class WaveInst(B.Inst):
    """a GHX wave instrument: a static 32-sample table at `addr` (the synth sweep stays off)"""
    def __init__(self, nr1c, addr):
        super().__init__(0, 0); self.nr1c = nr1c; self.addr = addr

    def encode(self):
        b = bytearray(super().encode())
        b[2] = self.nr1c
        h = 3 + (2 if b[1] & 0x80 else 0)
        synth = bytes([0, 0, 0, 0, 0, 0, 0, 0, 1, self.addr & 0xFF, self.addr >> 8])   # step, flag, pos, low, high, rate, table
        return bytes(b[:h]) + synth + bytes(b[h:])


def render_gsf(d, secs, extra=()):
    w = os.path.join(d, 'o.wav')
    subprocess.run([GSF2WAV, *extra, os.path.join(d, 'x.minigsf'), w, str(SR), '%.2f' % secs, '0'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    x, _ = sf.read(w); os.remove(w); return x


def main():
    pkl, name, rev, outdir = sys.argv[1:5]
    secs_cap = float(sys.argv[5]) if len(sys.argv) > 5 else 60
    R = ghxa.REVS.index(rev)
    os.makedirs(outdir, exist_ok=True)
    g = pickle.load(open(pkl, 'rb'))
    s = next(x for x in g['songs'] if x['name'] == name)
    signed = s['ver'] == 2; fill = 0 if signed else 0x80
    kinds, blobs = {}, {}
    for u, x in s['inst'].items():
        b = (x.get('blobs') or [None])[0]
        if not b: kinds[u] = 'pcm'; continue
        sm = (x.get('samples') or [{}])[0]; ls, le = sm.get('loop_start', 0), sm.get('loop_end', 0)
        lp = (ls, le) if 0 <= ls < le <= len(b) and le - ls < len(b) else None
        k = W.classify(b, lp, signed=signed)
        kd = k['kind']
        if kd == 'wave32' or (kd == 'wave64' and R >= 5): kd = 'wave'
        elif kd == 'wave64': kd = 'pcm'
        kinds[u] = kd; blobs[u] = (b, k, lp)
    forced = set()
    if os.environ.get('ROLES'):                       # an arrangement: these instruments go to the PSG whatever they sound like
        for u, kd in json.load(open(os.environ['ROLES']))['roles'].get(name, {}).items():
            if int(u) in blobs:
                if kinds[int(u)] == 'pcm': forced.add(int(u))
                kinds[int(u)] = kd
    moved = [u for u in kinds if kinds[u] != 'pcm']
    if not moved: print(json.dumps(dict(song=name, moved=[]))); return
    keep = [u for u in kinds if kinds[u] == 'pcm' and u in blobs]
    moved_b = {bytes(blobs[u][0]) for u in moved}
    keep_b = [blobs[u][0] for u in keep if bytes(blobs[u][0]) not in moved_b]
    secs = min(secs_cap, s['frames'] / FPS + 1)
    n = int(secs * FPS)
    mini_src = os.path.join(os.path.dirname(g['lib']), name + '.minigsf')
    libname = os.path.basename(g['lib'])
    present = sorted({kinds[u] for u in moved}, key=['pulse', 'wave', 'noise'].index)
    td = tempfile.mkdtemp(dir=outdir)
    dirs = {}
    def libdir(tag, mute):
        d = os.path.join(td, tag); os.makedirs(d)
        shutil.copy(mini_src, os.path.join(d, 'x.minigsf'))
        for extra in glob.glob(glob.escape(os.path.dirname(g['lib'])) + '/*.gsflib'):
            if os.path.basename(extra) != libname: shutil.copy(extra, d)
        S.mute_lib(g['lib'], mute, fill, os.path.join(d, libname)); dirs[tag] = d
    res = {}
    libdir('orig', []); libdir('pcm', [blobs[u][0] for u in moved]); libdir('solo', keep_b)
    for kd in present:
        ks = {bytes(blobs[u][0]) for u in moved if kinds[u] == kd}
        libdir('solo_' + kd, [blobs[u][0] for u in blobs if bytes(blobs[u][0]) not in ks])
    for tag in list(dirs):
        if tag != 'pcm': res[tag] = render_gsf(dirs[tag], secs)

    # ---- moved notes
    notes = []; cur = [None] * len(s['events'])
    for c, ev in enumerate(s['events']):
        ev = [e for e in ev if e['note'] is not None]; vol = 1.0
        for k, e in enumerate(ev):
            if e['fx'] == 12: vol = e['par'] / 255
            if e['note'] == 1:
                if notes and notes[-1]['c'] == c and notes[-1]['end'] > e['frame']: notes[-1]['end'] = e['frame']
                continue
            if e['ins']: cur[c] = e['ins']
            u = cur[c]
            if u not in moved or e['frame'] >= n: continue
            end = min(ev[k + 1]['frame'] if k + 1 < len(ev) else n, n)
            notes.append(dict(c=c, u=u, kind=kinds[u], start=e['frame'], end=end, note=e['note'] + e['tr'], vol=vol))

    vmax = {kd: max([x['vol'] for x in notes if x['kind'] == kd] or [1]) for kd in ('pulse', 'wave', 'noise')}
    for x in notes: x['rvol'] = x['vol'] / max(vmax[x['kind']], 1e-3)       # the group's loudest note plays at x1
    import librosa
    solo = res['solo'].mean(1); spf = SR / FPS
    sp = [e['par'] for ev in s['events'] for e in ev if e['fx'] == 15 and 0 < e['par'] < 32]
    row = sp[0] if sp else 6
    by_start = collections.defaultdict(list)
    for x in notes: by_start[x['start'] // 64].append(x)
    near = lambda x: [y for j in range(x['start'] // 64 - 2, x['start'] // 64 + 2) for y in by_start.get(j, [])]
    def isolated(x, span):
        lo, hi = x['start'], min(x['end'], x['start'] + span)
        return not any(y is not x and y['start'] < hi and y['end'] > lo and (y['start'] > lo - 2 or y['kind'] == x['kind']) for y in near(x))
    prof = []
    for x in notes[:400]:
        a0 = int((x['start'] - 2) * spf)
        if a0 < 0: continue
        r = frame_rms(solo[a0:a0 + int(18 * spf)], int(spf))[:18]
        if len(r) == 18 and r.max() > 0: prof.append(r / r.max())
    prof = np.mean(prof, 0) if prof else np.zeros(18)
    lat = max(0, int(np.argmax(np.diff(prof))) + 1 - 2) if prof.any() else 0
    if os.environ.get('LAT'): lat = int(os.environ['LAT'])               # the game's GAX output delay, when it is known

    # level curves per instrument, measured on its own group's solo render
    curves, amp = {}, {}
    for u in moved:
        src = res['solo_' + kinds[u]].mean(1)
        mine = [x for x in notes if x['u'] == u]
        Lh = [x['end'] - x['start'] for x in mine] or [30]
        Tn = int(min(120, max(8, np.percentile(Lh, 90))))
        iso = [x for x in mine if isolated(x, Tn)]
        use = iso if len(iso) >= 3 else [x for x in mine if isolated(x, 8)] or mine
        E = []
        for x in use[:80]:
            seg = src[int((x['start'] + lat) * spf):int((x['start'] + lat + Tn) * spf)]
            r = frame_rms(seg, int(spf)); r = np.concatenate([r, np.zeros(Tn - len(r))])[:Tn]
            r[max(0, x['end'] - x['start']):] = np.nan
            E.append(r / max(x['vol'] / max(vmax[x['kind']], 1e-3), 1e-3))
        c = np.nan_to_num(np.nanmedian(np.array(E), 0)) if E else np.zeros(Tn)
        curves[u] = c; amp[u] = c.max() + 1e-9
    for u in moved:                                    # no clean note to measure: the sample's own envelope, at the group's scale
        if amp[u] > 1e-6 and u not in forced: continue
        a = pcm(blobs[u][0], signed); lp = blobs[u][2]; fr = 120
        if lp: a = np.concatenate([a[:lp[1]]] + [a[lp[0]:lp[1]]] * (1 + 120 * 268 // max(1, lp[1] - lp[0])))
        e = np.array([np.sqrt(np.mean(a[i * 268:(i + 1) * 268] ** 2)) if len(a[i * 268:(i + 1) * 268]) else 0 for i in range(fr)])
        pts = (s['inst'][u].get('envelope') or {}).get('points') or [(0, 255)]
        e = e * np.interp(np.arange(fr), [p[0] for p in pts], [p[1] / 255 for p in pts])
        while len(e) > 1 and e[-1] < 1e-3 * (e.max() + 1e-9): e = e[:-1]
        ref = [amp[v] for v in moved if kinds[v] == kinds[u] and amp[v] > 1e-6 and v not in forced] or [1.0]
        curves[u] = e / (e.max() + 1e-9) * float(np.median(ref)); amp[u] = curves[u].max() + 1e-9

    # pitch per sample group (pulse and wave): CQT fit, as in showcase2
    BPO = 120; FMIN = librosa.midi_to_hz(24)
    Q = np.log(np.abs(librosa.cqt(solo, sr=SR, hop_length=256, fmin=FMIN, n_bins=BPO * 7, bins_per_octave=BPO)) + 1e-6)
    fps_q = SR / 256
    tune, frac, sweep = {}, [], {}
    groups = collections.defaultdict(list)
    for u in moved:
        if kinds[u] in ('pulse', 'wave'):
            r0 = (s['inst'][u].get('rows') or [{}])[0]; s0 = (s['inst'][u].get('samples') or [{}])[0]
            groups[(bytes(blobs[u][0]), r0.get('rel'), s0.get('pitch'))].append(u)
    for gk, us in groups.items():
        gn = [x for x in notes if x['u'] in us and x['end'] - x['start'] >= 2][:300]
        cols = [(int((x['start'] + lat + 1) * spf * fps_q / SR), int((x['start'] + lat + min(6, x['end'] - x['start'])) * spf * fps_q / SR), x['note']) for x in gn]
        def sc(off):
            v = [Q[b0, a0:a1].mean() for a0, a1, nt in cols for b0 in [int(round((nt + off - 24) * BPO / 12))] if 0 <= b0 < Q.shape[0] and a1 > a0]
            return np.mean(v) if v else -99
        offs = np.arange(-48, 48, 0.1); scs = np.array([sc(o) for o in offs])
        best = offs[int(np.argmax(scs))]
        for o in (best - 24, best - 12):
            k = int(np.argmin(abs(offs - o)))
            if scs[k] >= scs.max() - 0.7: best = offs[k]; break
        for u in us: tune[u] = float(best)
        frac.append(best - round(best))
    for u in moved:
        if kinds[u] in ('pulse', 'wave') and u not in tune: tune[u] = float(np.median(list(tune.values()) or [0]))
    detune = float(np.angle(np.mean(np.exp(2j * np.pi * np.array(frac)))) / (2 * np.pi)) if frac else 0.0
    kick = set()
    for u in moved:
        if kinds[u] != 'pulse': continue
        mids = [x['note'] + tune[u] for x in notes if x['u'] == u]
        if mids and np.median(mids) < 36 and len({round(m) for m in mids}) <= 2:
            kick.add(u); sweep[u] = [24, 17, 12, 8, 5, 3, 2, 1, 0]
    cand = collections.Counter(x['u'] for x in notes if x['kind'] == 'pulse' and x['u'] not in kick)
    cand = [u for u, _ in cand.most_common() if len({x['note'] for x in notes if x['u'] == u}) >= 3]
    lead_u = cand[0] if cand else None
    lead_ch = 1 if (R >= 4 and kick) else 0                                   # 2.0: kicks take square 1 (the sweep)
    other = 1 - lead_ch
    noise_tab = B.host_tables(B.ghx.from_gbs(HOST)[0])
    def nz_index(want):
        best = min(range(30), key=lambda i: abs(np.log((524288 / (0.5 if (noise_tab[i] & 7) == 0 else noise_tab[i] & 7) / 2 ** ((noise_tab[i] >> 4) + 1)) / want)))
        return 0x40 | (2 * best + 2)

    def build(lv, mix, tag):
        """GHX-A data + extensions for group levels lv, run the engine, return per-frame GBA writes"""
        insts, ids, ext_i, tables = [], {}, {}, []
        def add(key, rec, ext=None):
            if key not in ids:
                insts.append(rec); ids[key] = len(insts)
                if ext: ext_i[ids[key]] = ext
            return ids[key]
        top = {kd: max([amp[u] for u in moved if kinds[u] == kd] or [1]) for kd in present}
        cv = {u: 15 * curves[u] / top[kinds[u]] * lv[kinds[u]] for u in moved}
        for u in moved:                                  # below the quietest step a part would vanish: play it at the quietest audible step
            if kinds[u] != 'wave' and 0 < cv[u].max() < 1.5: cv[u] = cv[u] * (1.5 / cv[u].max())
        wlevels = [1.0, 0.5, 0.25, 0.0] + ([0.75] if R >= 3 else [])
        mlevels = [1.0, 0.5, 0.25, 0.0] + ([0.75] if R >= 7 else [])
        def wtab(u):
            cyc, _ = W.cycle(blobs[u][0], blobs[u][2], signed)
            N = 64 if (R >= 5 and blobs[u][1].get('kind') == 'wave64') else 32
            if cyc is None or len(cyc) < 8:               # an arranged part from a sampled instrument: average its cycles
                a = pcm(blobs[u][0], signed); lp = blobs[u][2]
                seg = a[lp[0]:lp[1]] if lp else a[len(a) // 4:]
                k, _c = C.period(seg[:4096])
                cyc = seg[:k * (len(seg) // k)].reshape(-1, k).mean(0) if k and len(seg) >= 2 * k else None
            t = W.table(cyc, N) if cyc is not None and len(cyc) >= 8 else None
            if t is None: t = np.round(7.5 + 7.5 * np.sin(2 * np.pi * np.arange(N) / N)).astype(int); cyc = np.sin(2 * np.pi * np.arange(64) / 64)
            X = np.abs(np.fft.rfft(cyc)); c = next((h for h in range(1, len(X)) if X[h] > 0.1 * X[1:].max()), 1)
            return t, N, c
        winfo = {u: wtab(u) for u in moved if kinds[u] == 'wave'}
        def make(u, lead=False, chord=None, wl=None):
            key = (u, lead, chord, wl)
            if key in ids: return ids[key]
            tgt = cv[u]; ext = {}
            if kinds[u] == 'wave':
                t, N, c = winfo[u]
                tq = np.clip(tgt / 15, 0, 1) * (wl if wl is not None else 1)
                q = lambda v, L: max([l for l in L if l > 0], key=lambda l: -abs(np.log(l) - np.log(max(v, 1e-3)))) if v > 0.02 else 0.0
                # quieter than the lowest NR32 step (25 %): the table itself is stored at a smaller swing
                pk = float(tq.max()) if len(tq) else 1.0
                if 0.02 < pk < 0.25 / 1.26:
                    k = max(pk / 0.25, 2 / 15)
                    t = np.clip(np.round(7.5 + (t - 7.5) * k), 0, 15).astype(int); tq = tq / k
                l0 = q(tq[:3].max() if len(tq) else 1, wlevels) or 0.25
                code = {1.0: 0x20, 0.75: 0x80, 0.5: 0x40, 0.25: 0x60, 0.0: 0x00}[l0]
                if N == 64:
                    addr = 0; ext['wave64'] = W.packed(t)
                else:
                    data = W.packed(t)
                    if data not in tables: tables.append(data)
                    addr = TABLES + 16 * tables.index(data)
                I = WaveInst(code, addr); I.at(0, note=0x01)
                last = l0; k0 = 0
                for f in range(2, len(tq)):
                    l = q(tq[f], mlevels)
                    if l != last and f - k0 >= 2 and len(I.ch) < 10: I.at(f, vol=WCMD[l]); last = l; k0 = f
                if R >= 1: ext['pan'] = 0
                return add(key, I.encode(), ext)
            v0, p = B.fit_nr12(tgt)
            if kinds[u] == 'pulse':
                duty = B.DUTY_CODE.get(blobs[u][1].get('duty') or 0.5, 2)
                gv = s['inst'][u].get('vib') or (0, 0, 0)
                vib = (gv[0], min(3, max(1, gv[1] // 16)), min(15, max(1, gv[2]))) if gv[1] else None
                if lead and not vib: vib = (12, 1, 4)
                I = B.Inst(v0, p, vib=vib)
                I.at(0, duty=0).at(2, duty=duty)
                for t_, v in B.volume_macro(tgt, v0, p): I.at(t_, vol=v)
                if u in kick and R >= 4:
                    ext['sweep'] = 0x19                                       # 2.0: hardware sweep down
                elif u in sweep:
                    tr = sweep[u]; lo = min(tr + [0]); last = None
                    for f, v in enumerate(tr):
                        if v != last: I.at(f, note=0x01 + v - lo); last = v
                elif lead: I.at(0, note=0x0D).at(1, note=0x01)
                if chord:
                    I = B.Inst(v0, p); I.at(0, duty=duty)
                    for j, o in enumerate(chord): I.at(2 * j, note=0x01 + o)
                    I.loop = len(chord)
                if R >= 1: ext['pan'] = 0 if (lead or u == lead_u or u in kick or lead_u is None) else 1
            else:
                x = pcm(blobs[u][0], signed); spec = []
                for t_ in range(6):
                    seg = x[t_ * 268:(t_ + 1) * 268]
                    if len(seg) < 64: break
                    S2_ = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2; fr = np.fft.rfftfreq(len(seg), 1 / 16000)
                    spec.append(float((S2_ * fr).sum() / (S2_.sum() + 1e-9)))
                spec = spec or [4000]
                I = B.Inst(v0, p); last = nz_index(2 * spec[0]); I.at(0, note=last)
                for t_ in range(1, len(spec)):
                    ni = nz_index(2 * spec[t_])
                    if ni != last: I.at(t_, note=ni); last = ni
                for t_, v in B.volume_macro(tgt, v0, p): I.at(t_, vol=v)
                if R >= 1: ext['pan'] = 2 if (spec[0] > 5000 and lead_u is not None) else 0
                if R >= 2 and (blobs[u][1].get('flatness') or 1) < 0.2 and spec[0] > 3000: ext['lfsr7'] = True
            return add(key, I.encode(), ext)

        def ghx_note(m, base=35):
            k = int(round(m - detune)) - base
            while k < 1: k += 12
            while k > (72 if base == 23 else 63): k -= 12
            return k
        def sounding(x, f):
            if not x: return True
            c = cv.get(x['u']); k = f - x['start']
            return c is None or k < len(c) and c[min(k, len(c) - 1)] * x['rvol'] >= 1 or k >= len(c) and c[-1] >= 1
        sq = [[], []]; busy = [-1, -1]; cur_note = [None, None]; nz, wv = [], []; spill = chords = 0
        wbusy = -1
        for x in sorted(notes, key=lambda x: (x['start'], x['u'] != lead_u)):
            att = B.att_of(x['rvol'])
            if x['kind'] == 'pulse':
                m = x['note'] + tune[x['u']]
                if x['u'] in kick and R >= 4: pref = [0]
                elif x['u'] == lead_u: pref = [lead_ch, other]
                else: pref = [other, lead_ch] if R < 4 or not kick else [other]
                free = [i for i in pref if busy[i] <= x['start']]
                if not free:
                    i = pref[0]; o = cur_note[i]
                    if o and o['start'] == x['start'] and o['u'] == x['u'] and 0 < abs(round(m - o['m'])) < 13:
                        lo = min(m, o['m']); offs = tuple(sorted({int(round(m - lo)), int(round(o['m'] - lo))}))
                        sq[i][-1] = (x['start'], ghx_note(lo), make(x['u'], chord=offs), att); chords += 1
                        busy[i] = max(busy[i], x['end']); continue
                    i = min(pref, key=lambda i: busy[i]); spill += 1
                else:
                    i = free[0]
                if sq[i] and busy[i] < x['start'] and sq[i][-1][0] < busy[i] and sounding(cur_note[i], busy[i]):
                    sq[i].append((busy[i], 0, 0, 3))
                lead = x['u'] == lead_u and x['end'] - x['start'] >= 3 * row
                if x['u'] in kick: nt = 25 if R >= 4 else 1
                else: nt = ghx_note(m + min(sweep.get(x['u'], [0]) + [0]))
                sq[i].append((x['start'], nt, make(x['u'], lead=lead), att))
                busy[i] = x['end']; cur_note[i] = dict(x, m=m)
            elif x['kind'] == 'wave':
                t, N, c = winfo[x['u']]
                m = x['note'] + tune[x['u']] - 12 * np.log2(c) - (12 if N == 64 else 0)
                if wbusy > x['start']: spill += 1
                if wv and wv[-1][0] == x['start']: wv.pop()
                if R >= 3: wa, wl = att, None
                else: wa, wl = 0, [1, .5, .25, 1 / 16][att]
                wv.append((x['start'], ghx_note(m, 23), make(x['u'], wl=wl), wa)); wbusy = x['end']
                nxt = x['end']
                if nxt < n: wv.append((nxt, 0, 0, 0))
            else:
                if nz and nz[-1][0] == x['start']: nz.pop()
                nz.append((x['start'], 1, make(x['u']), att))
        for i in range(2):
            if sq[i] and busy[i] < n and sounding(cur_note[i], busy[i]): sq[i].append((busy[i], 0, 0, 3))
        # wave rests: drop a rest that a later note on the same frame replaces, keep order
        wv2 = []
        for e in sorted(wv, key=lambda e: (e[0], e[2] != 0)):
            if wv2 and wv2[-1][0] == e[0]: wv2.pop()
            wv2.append(e)
        wv = wv2
        echo = 0; se = dict(nr50=mix[0], ratio=mix[1], dma_half=mix[2])
        if lead_u is not None and R < 6:                                     # GHX data echo (as Linzner wrote them)
            occ = np.zeros(n + 1, bool)
            for k, ev in enumerate(sq[other]):
                if ev[2] != 0:
                    end = next((e2[0] for e2 in sq[other][k + 1:]), n); occ[ev[0]:end] = True
            add_ev = []
            for x in [x for x in notes if x['u'] == lead_u]:
                a, b2 = x['start'] + 3 * row, x['end'] + 3 * row
                if b2 >= n or x['end'] - x['start'] < 4 * row or occ[a:b2].any(): continue
                add_ev += [(a, ghx_note(x['note'] + tune[lead_u]), make(lead_u), min(3, B.att_of(x['rvol']) + 2)), (b2, 0, 0, 3)]
                occ[a:b2] = True; echo += 1
            merged = sorted(sq[other] + add_ev, key=lambda e: (e[0], e[2] == 0)); sq[other] = []
            for e in merged:
                if sq[other] and sq[other][-1][0] == e[0]:
                    if e[2] == 0: continue
                    sq[other].pop()
                sq[other].append(e)
        elif lead_u is not None:
            se['echo'] = (lead_ch, other, 3 * row, 2)                         # 2.2: the engine's echo
        pats, rows = B.encode_song([sq[0], sq[1], wv, nz], n, row)
        gbs = os.path.join(td, 'bank.gbs')
        room = B.build_gbs(HOST, gbs, insts, [pats])
        S2.patch_table(gbs, detune)
        mem, _ = V.load(gbs)
        for k, data in enumerate(tables): mem[TABLES + 16 * k:TABLES + 16 * k + 16] = data
        ext = dict(inst=ext_i, song=se)
        def run(mute=()):
            e = ghxa.GHXA(mem, 0, rev, ext=ext, mute=mute)
            fr = [e.writes_init + e.play()] + [e.play() for _ in range(n + 60)]
            return fr
        if os.environ.get('DBG'):
            print('ATT', collections.Counter(e[3] for ch in (sq[0], sq[1], wv, nz) for e in ch if e[2]), 'CV', {u: round(float(cv[u].max()), 1) for u in moved}, 'INST', [r[:3].hex() for r in insts])
        info = dict(ghx_instruments=len(insts), ghx_rows=len(rows), bank_bytes_free=room, wave_tables=len(tables),
                    spill_notes=spill, chord_notes=chords, data_echo_notes=echo, engine_echo=se.get('echo'),
                    ext={str(k): {kk: (vv.hex() if isinstance(vv, bytes) else vv) for kk, vv in v.items()} for k, v in ext_i.items()})
        return run, info

    def psg_render(fr, tag, lag, only_psg=True):
        inj = os.path.join(td, tag + '.inj')
        if lag >= 0: gba.stream(fr, inj, start=lag)
        else: gba.stream([[w for f in fr[:-lag + 1] for w in f]] + list(fr[-lag + 1:]), inj)   # earlier: keep the skipped set-up writes
        return render_gsf(dirs['pcm'], secs, ['--inject', inj] + (['--only', 'psg'] if only_psg else []))

    rms = lambda y: float(np.sqrt(np.mean(y ** 2)) + 1e-12)
    h = 480; env = lambda y: np.sqrt(np.convolve((y ** 2).mean(1), np.ones(h) / h, 'same'))[::h]
    # ---- pass 1: full-scale groups; measure each group's level against the original's and the alignment
    lv = {kd: 1.0 for kd in present}
    run, info = build(lv, (0x77, 2, False), 'p1')
    grp = {}
    for kd in present:
        mute = [c for c in range(4) if c not in CH[kd]]
        grp[kd] = psg_render(run(mute), 'g_' + kd, 0)
    L = min(len(res['solo']), *(len(y) for y in grp.values()))
    allp = sum(y[:L] for y in grp.values())
    es, ep = env(res['solo'][:L]), env(allp)
    lag = max(range(-100, 101), key=lambda l: np.corrcoef(es[100:-100], np.roll(ep, l)[100:-100])[0, 1])
    lag_frames = int(round(lag * h / spf))
    if os.environ.get('ALIGN'): lag_frames = int(os.environ['ALIGN'])     # the GAX engine's own output delay, measured once per game
    gain = {kd: rms(res['solo_' + kd][:L]) / rms(grp[kd][:L]) for kd in present}
    if os.environ.get('DBG'):
        for kd in present:
            sf.write(os.path.join(outdir, 'dbg_solo_%s.flac' % kd), res['solo_' + kd][:L] / 1.01, SR); sf.write(os.path.join(outdir, 'dbg_grp_%s.flac' % kd), np.clip(grp[kd][:L], -1, 1), SR)
    G = max(gain.values())
    lv = {kd: gain[kd] / G for kd in present}
    opts = [(k << 4 | k, r, rf * (k + 1) / 8) for k in range(8) for r, rf in ((2, 1.0), (1, 0.5), (0, 0.25)) if R >= 3 or r == 2]
    # the PSG at full scale is weaker than a full-scale GAX sample: when it falls short by more than 3 dB,
    # the port's balance setting halves the DirectSound side (SOUNDCNT_H) and the PSG gains 6 dB
    dma_half = G > 1.41
    Gt = G / 2 if dma_half else G
    # still short after that: the GAX mixer's own music volume (a software scale on the PCM mix) comes down
    pcm_gain = 1.0 / Gt if Gt > 1.12 else 1.0
    Gt = Gt * pcm_gain
    nr50, ratio, fac = min(opts, key=lambda o: abs(np.log(o[2]) - np.log(min(1.0, Gt))))
    # ---- pass 2: levels in the data, the master and ratio on the hardware; final renders
    run, info = build(lv, (nr50, ratio, dma_half), 'p2')
    full = run()
    psg = psg_render(full, 'psg', lag_frames)
    if pcm_gain < 1.0:
        pcm_y = render_gsf(dirs['pcm'], secs, ['--only', 'pcm'])
        n = min(len(pcm_y), len(psg)); hyb = pcm_y[:n] * pcm_gain + psg[:n]
    else:
        hyb = psg_render(full, 'hyb', lag_frames, only_psg=False)
    grp2 = {kd: psg_render(run([c for c in range(4) if c not in CH[kd]]), 'g2_' + kd, lag_frames) for kd in present}
    if os.environ.get('DBG'): print('GRP2', {kd: (len(y), float(np.abs(y).max())) for kd, y in grp2.items()}, 'PSG', len(psg), float(np.abs(psg).max()))
    L = min(len(hyb), len(psg), len(res['orig']), len(res['solo']))
    basep = os.path.join(outdir, '%s - %s' % (g['game'], name))
    # the files are level-matched as a whole (a playback volume, the same for the PCM and the PSG half)
    vol = 10 ** ((20 * np.log10(np.std(res['orig'][:L]) + 1e-9) - 20 * np.log10(np.std(hyb[:L]) + 1e-9)) / 20)
    if os.environ.get('DBG'): pickle.dump(full, open(os.path.join(outdir, 'full.pkl'), 'wb'))
    hyb_db_raw = float(20 * np.log10(np.std(hyb[:L]) + 1e-9))
    hyb = hyb * vol; psg = psg * vol
    pk = max(1.0, np.abs(res['orig'][:L]).max(), np.abs(hyb[:L]).max()) / 0.99
    if not os.environ.get('NO_ORIG'): sf.write(basep + ' (original).flac', res['orig'][:L] / pk, SR)
    sf.write(basep + ' (GAX + GHX-A %s).flac' % rev, hyb[:L] / pk, SR)
    sf.write(basep + ' (GHX-A %s part only).flac' % rev, psg[:L] / pk, SR)
    if not os.environ.get('NO_ORIG'): sf.write(os.path.join(outdir, '_solo.flac'), res['solo'][:L] / pk, SR)
    hop = 2048
    c1 = librosa.feature.chroma_cqt(y=psg[:L].mean(1), sr=SR, hop_length=hop); c2 = librosa.feature.chroma_cqt(y=res['solo'][:L].mean(1), sr=SR, hop_length=hop)
    e1 = frame_rms(psg[:L].mean(1), hop)[:c1.shape[1]]; e2 = frame_rms(res['solo'][:L].mean(1), hop)[:c2.shape[1]]
    m = min(c1.shape[1], c2.shape[1], len(e1), len(e2)); msk = (e1[:m] > 0.1 * e1.max()) & (e2[:m] > 0.1 * e2.max())
    chroma = float(np.mean((c1[:, :m][:, msk] * c2[:, :m][:, msk]).sum(0) / (np.linalg.norm(c1[:, :m][:, msk], axis=0) * np.linalg.norm(c2[:, :m][:, msk], axis=0) + 1e-9)))
    env_c = float(np.corrcoef(env(psg[:L]), env(res['solo'][:L]))[0, 1])
    db = lambda y: 20 * np.log10(np.std(y) + 1e-9)
    side = lambda y: float(20 * np.log10((np.std(y[:, 0] - y[:, 1]) + 1e-9) / (np.std(y[:, 0] + y[:, 1]) + 1e-9)))
    rep = dict(game=g['game'], song=name, revision=rev, gax=ghxa.GAX[rev], year=ghxa.YEAR[rev], seconds=L / SR,
               moved=sorted(moved), kinds={str(u): kinds[u] for u in moved}, groups=present,
               tune={str(u): round(v, 2) for u, v in tune.items()}, detune_semitones=round(detune, 3), lead=lead_u, lead_square=lead_ch + 1,
               kicks=sorted(kick), row_frames=row, engine_latency_frames=lat, align_frames=lag_frames,
               pass1_gain=gain, group_levels=lv, nr50=nr50, psg_ratio=['25%', '50%', '100%'][ratio], psg_master=fac, psg_short_db=float(20 * np.log10(max(1.0, Gt))), dma_half=dma_half,
               group_db_error={kd: float(db(grp2[kd][:L]) - db(res['solo_' + kd][:L]) + (6.02 if dma_half else 0) - 20 * np.log10(pcm_gain)) for kd in present},
               gax_music_volume_db=float(20 * np.log10(pcm_gain)),
               chroma_psg_vs_original=chroma, envelope_corr=env_c, orig_db=db(res['orig'][:L]), hybrid_db_on_hardware=hyb_db_raw, playback_gain_db=float(20 * np.log10(vol)),
               solo_db=db(res['solo'][:L]), psg_db=db(psg[:L]), stereo_side_db_psg=side(psg[:L]), stereo_side_db_orig=side(res['orig'][:L]), **info)
    json.dump(rep, open(basep + '.json', 'w'), indent=1)
    shutil.rmtree(td)
    print(json.dumps({k: v for k, v in rep.items() if k not in ('kinds', 'ext', 'tune')}))


if __name__ == '__main__':
    main()

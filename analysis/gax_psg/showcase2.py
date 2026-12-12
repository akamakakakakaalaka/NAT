"""Showcase render of the hypothetical GAX + PSG bank engine, with the PSG bank as real GHX data.

PCM half: the game's own GAX engine (gsf2wav), with the samples the PSG bank takes over silenced.
PSG half: the moved parts converted to GHX instruments and patterns (ghxbank.py) and played by the
GHX Ver.01206t driver (gbs2wav). The PSG level is fitted so the moved parts are as loud as they were.

usage: showcase2.py <game pkl> <song name> <era A-D> <out dir> [seconds]
"""
import sys, os, json, pickle, shutil, glob, tempfile, subprocess, collections
import numpy as np, soundfile as sf
from scipy.optimize import nnls
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import classify as C
import showcase as S                        # mute_lib, render, env_at
import ghxbank as B

ROOT = os.environ.get('NAT_ROOT', os.path.dirname(os.path.dirname(HERE)))
HOST = os.environ.get('GHX_HOST', 'sm2.gbs')       # Spider-Man 2: The Sinister Six GBS (JoshW's set); not included
GBS2WAV = ROOT + '/tools/gbs2wav'
SR = 48000; FPS = 16777216 / 280896


def frame_rms(x, hop):
    n = max(1, len(x) // hop)
    return np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2)) if len(x[i * hop:(i + 1) * hop]) else 0 for i in range(n)])


def pcm(blob, signed):
    return (np.frombuffer(bytes(blob), np.int8).astype(float) if signed else np.frombuffer(bytes(blob), np.uint8).astype(float) - 128) / 128


def main():
    pkl, name, era, outdir = sys.argv[1:5]
    secs_cap = float(sys.argv[5]) if len(sys.argv) > 5 else 60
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
        k = C.classify(b, lp, signed=signed); kinds[u] = k['kind']; blobs[u] = (b, k, lp)
    moved = [u for u in kinds if kinds[u] != 'pcm']
    keep = [u for u in kinds if kinds[u] == 'pcm' and u in blobs]
    moved_b = {bytes(blobs[u][0]) for u in moved}
    keep_b = [blobs[u][0] for u in keep if bytes(blobs[u][0]) not in moved_b]
    secs = min(secs_cap, s['frames'] / FPS + 1)
    n = int(secs * FPS)
    mini_src = os.path.join(os.path.dirname(g['lib']), name + '.minigsf')
    libname = os.path.basename(g['lib'])
    res = {}
    with tempfile.TemporaryDirectory() as td:
        sq_b = {bytes(blobs[u][0]) for u in moved if kinds[u] == 'pulse'}; nz_b = {bytes(blobs[u][0]) for u in moved if kinds[u] == 'noise'}
        only = lambda ks: [blobs[u][0] for u in blobs if bytes(blobs[u][0]) not in ks]
        jobs = [('orig', []), ('pcm', [blobs[u][0] for u in moved]), ('solo', keep_b)]
        if sq_b and nz_b: jobs += [('solo_sq', only(sq_b)), ('solo_nz', only(nz_b))]
        for tag, mute in jobs:
            d = os.path.join(td, tag); os.makedirs(d)
            shutil.copy(mini_src, os.path.join(d, 'x.minigsf'))
            for extra in glob.glob(glob.escape(os.path.dirname(g['lib'])) + '/*.gsflib'):
                if os.path.basename(extra) != libname: shutil.copy(extra, d)
            S.mute_lib(g['lib'], mute, fill, os.path.join(d, libname))
            res[tag] = S.render(os.path.join(d, 'x.minigsf'), secs, os.path.join(d, 'x.wav'))

    # ---- moved notes: note volume (fx 12 on the track) x instrument volume (fx 12 on the instrument row)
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
    ivol = {}
    for u in moved:
        fx = dict((s['inst'][u].get('rows') or [{}])[0].get('fx') or [])
        ivol[u] = fx.get(12, 255) / 255

    # ---- measured on the original's moved parts alone (solo render), on notes no other moved note overlaps:
    #      pitch per instrument (pYIN; the semitone offset by median, the fine tune by circular mean) and
    #      the level curve per instrument (frame RMS after note on, per unit note volume)
    import librosa
    solo = res['solo'].mean(1); spf = SR / FPS; hop = 2048
    sp = [e['par'] for ev in s['events'] for e in ev if e['fx'] == 15 and 0 < e['par'] < 32]
    row = sp[0] if sp else 6
    starts = sorted(x['start'] for x in notes)
    def isolated(x, span):
        lo, hi = x['start'], min(x['end'], x['start'] + span)
        return not any(y is not x and y['start'] < hi and y['end'] > lo and (y['start'] > lo - 2 or y['kind'] == x['kind'])
                       for y in near(x))
    by_start = collections.defaultdict(list)
    for x in notes: by_start[x['start'] // 64].append(x)
    def near(x):
        k = x['start'] // 64
        return [y for j in (k - 2, k - 1, k, k + 1) for y in by_start.get(j, [])]
    # engine latency: the frame where the average note onset in the solo render rises fastest
    prof = []
    for x in notes[:400]:
        a0 = int((x['start'] - 2) * spf)
        if a0 < 0: continue
        r = frame_rms(solo[a0:a0 + int(18 * spf)], int(spf))[:18]
        if len(r) == 18 and r.max() > 0: prof.append(r / r.max())
    prof = np.mean(prof, 0) if prof else np.zeros(18)
    lat = int(np.argmax(np.diff(prof))) + 1 - 2 if prof.any() else 0
    lat = max(0, lat)
    sweep = {}
    tune = {}; frac = []; curves = {}; amp = {}; dpool = collections.defaultdict(list)
    def tkey(u):
        r0 = (s['inst'][u].get('rows') or [{}])[0]; s0 = (s['inst'][u].get('samples') or [{}])[0]
        return (bytes(blobs[u][0]), r0.get('rel'), s0.get('pitch'))
    for u in moved:
        mine = [x for x in notes if x['u'] == u]
        Lh = [x['end'] - x['start'] for x in mine] or [30]
        Tn = int(min(120, max(8, np.percentile(Lh, 90))))
        iso = [x for x in mine if isolated(x, Tn)]
        use = iso if len(iso) >= 3 else [x for x in mine if isolated(x, 8)] or mine
        E = []
        for x in use[:80]:
            seg = solo[int((x['start'] + lat) * spf):int((x['start'] + lat + Tn) * spf)]
            r = frame_rms(seg, int(spf))
            r = np.concatenate([r, np.zeros(Tn - len(r))])[:Tn]
            r[max(0, x['end'] - x['start']):] = np.nan                         # after the note ends: unknown
            E.append(r / max(x['vol'], 1e-3))
        E = np.array(E); c = np.nanmedian(E, 0) if len(E) else np.zeros(Tn)
        c = np.nan_to_num(c); curves[u] = c; amp[u] = c.max() + 1e-9
    # pitch: per sample group, the offset (1/10 semitone grid) whose predicted fundamentals carry the most
    # CQT energy in the solo render in the first frames of each note; the lowest near-best octave wins
    BPO = 120; FMIN = librosa.midi_to_hz(24)
    Q = np.log(np.abs(librosa.cqt(solo, sr=SR, hop_length=256, fmin=FMIN, n_bins=BPO * 7, bins_per_octave=BPO)) + 1e-6)
    fps_q = SR / 256
    groups = collections.defaultdict(list)
    for u in moved:
        if kinds[u] == 'pulse': groups[tkey(u)].append(u)
    for gk, us in groups.items():
        gn = [x for x in notes if x['u'] in us and x['end'] - x['start'] >= 2][:300]
        cols = [(int((x['start'] + lat + 1) * spf * fps_q / SR), int((x['start'] + lat + min(6, x['end'] - x['start'])) * spf * fps_q / SR), x['note']) for x in gn]
        def sc(off):
            v = []
            for a0, a1, nt in cols:
                b0 = int(round((nt + off - 24) * BPO / 12))
                if 0 <= b0 < Q.shape[0] and a1 > a0: v.append(Q[b0, a0:a1].mean())
            return np.mean(v) if v else -99
        offs = np.arange(-48, 48, 0.1); scs = np.array([sc(o) for o in offs])
        best = offs[int(np.argmax(scs))]
        for o in (best - 24, best - 12):                                      # the lowest octave that scores as well
            k = int(np.argmin(abs(offs - o)))
            if 0 <= k and scs[k] >= scs.max() - 0.7: best = offs[k]; break
        for u in us: tune[u] = float(best)
        # pitch track: per frame, the strongest bin within +-30 semitones of the note (median over notes)
        TT = 14; trk = []
        for x in gn[:120]:
            if x['end'] - x['start'] < TT: continue
            row_ = []
            for f in range(TT):
                q0 = int((x['start'] + lat + f) * spf * fps_q / SR); q1 = int((x['start'] + lat + f + 1) * spf * fps_q / SR)
                c0 = int(round((x['note'] + best - 24) * BPO / 12))
                lo_, hi_ = max(0, c0 - 30 * BPO // 12), min(Q.shape[0], c0 + 30 * BPO // 12)
                if q1 <= q0 or hi_ <= lo_ or q1 > Q.shape[1]: row_ = None; break
                row_.append((lo_ + int(np.argmax(Q[lo_:hi_, q0:q1].mean(1))) - c0) * 12 / BPO)
            if row_: trk.append(row_)
        if len(trk) >= 3:
            tr = np.median(np.array(trk), 0); steady = np.median(tr[-4:])
            tr = np.round(tr - steady)
            if np.abs(tr[:10]).max() >= 2 and np.std(np.array(trk)[:, :6], 0).mean() < 4:
                for u in us: sweep[u] = [int(v) for v in tr]; tune[u] = float(best + steady)
        frac.append(best - round(best))
    if not tune and any(kinds[u] == 'pulse' for u in moved):
        raise SystemExit('no pitch measured')
    for u in moved:                                                           # parts never heard alone: borrow
        if kinds[u] == 'pulse' and u not in tune: tune[u] = float(np.median(list(tune.values())))
    detune = float(np.angle(np.mean(np.exp(2j * np.pi * np.array(frac)))) / (2 * np.pi)) if frac else 0.0
    chroma_fit = None
    # a pulse part below the squares' range (MIDI 36, 64 Hz) on one or two notes is a pulse-wave kick:
    # GHX plays it as a fast downward pitch macro ending on the lowest square note
    kick = set()
    for u in moved:
        if kinds[u] != 'pulse' or u not in tune: continue
        mids = [x['note'] + tune[u] for x in notes if x['u'] == u]
        if mids and np.median(mids) < 36 and len({round(m) for m in mids}) <= 2:
            kick.add(u); sweep[u] = [24, 17, 12, 8, 5, 3, 2, 1, 0]
    # the lead: the busiest melodic pulse part (3+ distinct notes, not a kick)
    cand = collections.Counter(x['u'] for x in notes if x['kind'] == 'pulse' and x['u'] not in kick)
    cand = [u for u, _ in cand.most_common() if len({x['note'] for x in notes if x['u'] == u}) >= 3]
    lead_u = cand[0] if cand else None

    # ---- level curves (0-15 per kind, the loudest part at 15) -> GHX instruments
    insts = []; ids = {}
    def add(key, rec):
        if key not in ids: insts.append(rec); ids[key] = len(insts)
        return ids[key]
    for kind in ('pulse', 'noise'):
        us = [u for u in moved if kinds[u] == kind]
        if not us: continue
        top = max(amp[u] for u in us)
        for u in us: curves[u] = 15 * curves[u] / top

    noise_tab = B.host_tables(B.ghx.from_gbs(HOST)[0])
    def nz_index(want):
        best = min(range(30), key=lambda i: abs(np.log((524288 / (0.5 if (noise_tab[i] & 7) == 0 else noise_tab[i] & 7) / 2 ** ((noise_tab[i] >> 4) + 1)) / want)))
        return 0x40 | (2 * best + 2)

    def make(u, lead=False, chord=None):
        key = (u, lead, chord)
        if key in ids: return ids[key]
        tgt = curves[u]; v0, p = B.fit_nr12(tgt)
        if kinds[u] == 'pulse':
            duty = B.DUTY_CODE.get(blobs[u][1].get('duty') or 0.5, 2)
            gv = s['inst'][u].get('vib') or (0, 0, 0)
            vib = (gv[0], min(3, max(1, gv[1] // 16)), min(15, max(1, gv[2]))) if gv[1] else None
            if lead and not vib and era in 'ABCD': vib = (12, 1, 4)              # GHX lead: delayed light vibrato
            I = B.Inst(v0, p, vib=vib)
            if era in 'CD': I.at(0, duty=0).at(2, duty=duty)
            else: I.at(0, duty=duty)
            if era in 'BCD':
                for t, v in B.volume_macro(tgt, v0, p): I.at(t, vol=v)
            if u in sweep:                                                    # GHX pitch macro (relative steps)
                tr = sweep[u]; lo = min(tr + [0]); last = None
                for f, v in enumerate(tr):
                    if v != last: I.at(f, note=0x01 + v - lo); last = v
            elif lead: I.at(0, note=0x0D).at(1, note=0x01)                     # octave-blip attack
            if chord:                                                         # GHX chord: 2-frame arpeggio, looped
                I = B.Inst(v0, p)
                I.at(0, duty=duty)
                for j, o in enumerate(chord): I.at(2 * j, note=0x01 + o)
                I.loop = len(chord)
        else:
            x = pcm(blobs[u][0], signed)
            spec = []
            for t in range(6):
                seg = x[t * 268:(t + 1) * 268]
                if len(seg) < 64: break
                S2 = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2; fr = np.fft.rfftfreq(len(seg), 1 / 16000)
                spec.append(float((S2 * fr).sum() / (S2.sum() + 1e-9)))
            spec = spec or [4000]
            I = B.Inst(v0, p)
            I.at(0, note=nz_index(2 * spec[0]))
            if era in 'CD':
                last = nz_index(2 * spec[0])
                for t in range(1, len(spec)):
                    ni = nz_index(2 * spec[t])
                    if ni != last: I.at(t, note=ni); last = ni
            if era in 'BCD':
                for t, v in B.volume_macro(tgt, v0, p): I.at(t, vol=v)
        return add(key, I.encode())

    # ---- channel allocation: lead on square 1, the rest on square 2; a third part joins a chord or steals
    def ghx_note(m):
        k = int(round(m - detune)) - 35
        while k < 1: k += 12
        while k > 63: k -= 12
        return k
    def sounding(x, f):
        if not x: return True
        c = curves.get(x['u']); k = f - x['start']
        return c is None or k < len(c) and c[min(k, len(c) - 1)] * x['vol'] >= 1 or k >= len(c) and c[-1] >= 1
    sq = [[], []]; busy = [-1, -1]; cur_note = [None, None]; nz = []; spill = 0; chords = 0
    for x in sorted(notes, key=lambda x: (x['start'], x['u'] != lead_u)):
        att = B.att_of(x['vol'])
        if x['kind'] == 'pulse':
            m = x['note'] + tune[x['u']]
            pref = [0, 1] if x['u'] == lead_u else [1, 0]
            free = [i for i in pref if busy[i] <= x['start']]
            if not free:
                i = pref[0]; o = cur_note[i]
                if o and o['start'] == x['start'] and o['u'] == x['u'] and 0 < abs(round(m - o['m'])) < 13:
                    lo = min(m, o['m']); offs = tuple(sorted({int(round(m - lo)), int(round(o['m'] - lo))}))
                    sq[i][-1] = (x['start'], ghx_note(lo), make(x['u'], chord=offs), att); chords += 1
                    busy[i] = max(busy[i], x['end']); continue
                i = min(range(2), key=lambda i: busy[i]); spill += 1
            else:
                i = free[0]
            if sq[i] and busy[i] < x['start'] and sq[i][-1][0] < busy[i] and sounding(cur_note[i], busy[i]):
                sq[i].append((busy[i], 0, 0, 3))                              # rest at the previous note's end
            lead = x['u'] == lead_u and x['end'] - x['start'] >= 3 * row
            sq[i].append((x['start'], 1 if x['u'] in kick else ghx_note(m + min(sweep.get(x['u'], [0]) + [0])), make(x['u'], lead=lead), att))
            busy[i] = x['end']; cur_note[i] = dict(x, m=m)
        else:
            if nz and nz[-1][0] == x['start']: nz.pop()
            nz.append((x['start'], 1, make(x['u']), att))
    for i in range(2):
        if sq[i] and busy[i] < n and sounding(cur_note[i], busy[i]): sq[i].append((busy[i], 0, 0, 3))
    # GHX echo: the lead three rows later at 1/4 on square 2 wherever square 2 is idle
    echo = 0
    if lead_u is not None:
        occ = np.zeros(n + 1, bool)
        for k, ev in enumerate(sq[1]):
            if ev[2] != 0:
                end = next((e2[0] for e2 in sq[1][k + 1:]), n); occ[ev[0]:end] = True
        add_ev = []
        lead_notes = [x for x in notes if x['u'] == lead_u]
        for x in lead_notes:
            a, b2 = x['start'] + 3 * row, x['end'] + 3 * row
            if b2 >= n or x['end'] - x['start'] < 4 * row or occ[a:b2].any(): continue
            add_ev += [(a, ghx_note(x['note'] + tune[lead_u]), make(lead_u), min(3, B.att_of(x['vol']) + 2)), (b2, 0, 0, 3)]
            occ[a:b2] = True; echo += 1
        merged = sorted(sq[1] + add_ev, key=lambda e: (e[0], e[2] == 0))
        sq[1] = []
        for e in merged:                                                     # a note beats a rest on the same frame
            if sq[1] and sq[1][-1][0] == e[0]:
                if e[2] == 0: continue
                sq[1].pop()
            sq[1].append(e)
    nr51 = 0xDF if era == 'D' else None

    # ---- the GHX table's fine tune (the PSG bank plays the parts' tuning, as the PCM half does)
    pats_all, rows = B.encode_song([sq[0], sq[1], [], nz], n, row)
    grid = [(t, 0, None, 0) for t, _ in rows]                             # same row grid in every variant (on the idle wave channel)
    variants = [pats_all, B.encode_song([sq[0], sq[1], grid, []], n, row)[0], B.encode_song([[], [], grid, nz], n, row)[0]]
    gbs = os.path.join(outdir, '_bank.gbs')
    room = B.build_gbs(HOST, gbs, insts, variants, nr51=nr51)
    patch_table(gbs, detune)
    rend = []
    for k in range(3):
        w = os.path.join(outdir, '_v%d.wav' % k)
        subprocess.run([GBS2WAV, gbs, w, str(k + 1), '%.2f' % (secs + 1), '0', str(SR)], check=True, stdout=subprocess.DEVNULL)
        y, _ = sf.read(w); os.remove(w); rend.append(y)
    L = min(len(res['solo']), len(res['pcm']), len(res['orig']), *(len(y) for y in rend))
    A, Bn = rend[1][:L], rend[2][:L]
    h = 480; ev_ = lambda y: np.sqrt(np.convolve((y ** 2).mean(1), np.ones(h) / h, 'same'))[::h]
    es, ep = ev_(res['solo'][:L]), ev_(A + Bn)
    lag = max(range(-17 - 13, -17 + 14), key=lambda l: np.corrcoef(es[20:-20], np.roll(ep, l)[20:-20])[0, 1])
    A, Bn = np.roll(A, lag * h, 0), np.roll(Bn, lag * h, 0)
    w = 2048; eng = lambda y: (y[:L // w * w].reshape(-1, w, y.shape[1]) ** 2).mean((1, 2))
    # each channel group matches the level of the original parts it replaces (their own solo renders)
    rms = lambda y: float(np.sqrt(np.mean(y ** 2)) + 1e-12)
    ref_sq = res.get('solo_sq', res['solo'] if not nz else None); ref_nz = res.get('solo_nz', res['solo'] if not any(sq) else None)
    ga = rms(ref_sq[:L]) / rms(A) if ref_sq is not None and A.any() else 0.0
    gb = rms(ref_nz[:L]) / rms(Bn) if ref_nz is not None and Bn.any() else 0.0
    psg = ga * A + gb * Bn
    hyb = res['pcm'][:L] + psg
    pk = max(1.0, np.abs(hyb).max() / 0.99)
    basep = os.path.join(outdir, '%s - %s' % (g['game'], name))
    sf.write(basep + ' (original).flac', res['orig'][:L], SR)
    sf.write(basep + ' (GAX+PSG, era %s).flac' % era, hyb / pk, SR)
    sf.write(basep + ' (PSG bank only).flac', psg / pk, SR)
    sf.write(os.path.join(outdir, '_solo_%s.flac' % era), res['solo'][:L], SR)
    # pitch check: chroma of the PSG part against the original moved parts, frames where both sound
    c1 = librosa.feature.chroma_cqt(y=psg.mean(1), sr=SR, hop_length=hop); c2 = librosa.feature.chroma_cqt(y=res['solo'][:L].mean(1), sr=SR, hop_length=hop)
    e1 = frame_rms(psg.mean(1), hop)[:c1.shape[1]]; e2 = frame_rms(res['solo'][:L].mean(1), hop)[:c2.shape[1]]
    m = min(c1.shape[1], c2.shape[1], len(e1), len(e2)); msk = (e1[:m] > 0.1 * e1.max()) & (e2[:m] > 0.1 * e2.max())
    chroma = float(np.mean((c1[:, :m][:, msk] * c2[:, :m][:, msk]).sum(0) / (np.linalg.norm(c1[:, :m][:, msk], axis=0) * np.linalg.norm(c2[:, :m][:, msk], axis=0) + 1e-9)))
    env_c = float(np.corrcoef(ev_(psg), ev_(res['solo'][:L]))[0, 1])
    db = lambda y: 20 * np.log10(y.std() + 1e-9)
    M1 = librosa.power_to_db(librosa.feature.melspectrogram(y=psg.mean(1), sr=SR, hop_length=hop, n_mels=64))
    M2 = librosa.power_to_db(librosa.feature.melspectrogram(y=res['solo'][:L].mean(1), sr=SR, hop_length=hop, n_mels=64))
    mel_c = float(np.corrcoef(M1.mean(1), M2.mean(1))[0, 1])
    cen = lambda y: float(np.median(librosa.feature.spectral_centroid(y=y.mean(1), sr=SR, hop_length=hop)))
    rep = dict(game=g['game'], song=name, era=era, seconds=L / SR, moved=sorted(moved), kinds={str(u): kinds[u] for u in moved},
               tune={str(u): round(v, 2) for u, v in tune.items()}, detune_semitones=round(detune, 3), chroma_fit=chroma_fit,
               lead=lead_u, row_frames=row, ghx_instruments=len(insts), ghx_rows=len(rows), bank_bytes_free=room, engine_latency_frames=lat,
               spill_notes=spill, pitch_sweeps={str(u): v for u, v in sweep.items()}, pulse_kicks=sorted(kick), chord_notes=chords, echo_notes=echo, gains=[float(ga), float(gb)], align_ms=lag * 10,
               chroma_psg_vs_original=chroma, envelope_corr=env_c, mel_profile_corr=mel_c, centroid_psg_hz=cen(psg), centroid_orig_hz=cen(res['solo'][:L]), orig_db=db(res['orig'][:L]), hybrid_db=db(hyb), solo_db=db(res['solo'][:L]), psg_db=db(psg))
    json.dump(rep, open(basep + '.json', 'w'), indent=1)
    print(json.dumps({k: v for k, v in rep.items() if k != 'kinds'}))


def patch_table(gbs, detune):
    """rewrite the driver's note frequency table (0x52EF, entry i = MIDI 35 + i) with a fine-tune offset"""
    d = bytearray(open(gbs, 'rb').read()); load = int.from_bytes(d[6:8], 'little')
    off = 0x70 + 0x52EF - load
    for i in range(1, 73):
        f = 440 * 2 ** ((35 + i + detune - 69) / 12)
        reg = max(0, min(2047, int(round(2048 - 131072 / f))))
        d[off + 2 * i:off + 2 * i + 2] = reg.to_bytes(2, 'little')
    open(gbs, 'wb').write(bytes(d))


if __name__ == '__main__':
    main()

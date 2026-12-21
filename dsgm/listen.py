""""Listen" to every track of every downloaded set: render a 15-30 s excerpt with sdatplay and describe it.

Per track it keeps three kinds of measurement:
  score    tempo, note density, polyphony, register, PSG (8-bit) share, drum density, key and mode, scale colour
           (augmented 2nd = Arabic / harmonic minor, hemitonic pentatonic = Japanese in / hirajoshi, anhemitonic
           pentatonic, whole tone, blues, chromaticism), swing, tresillo / dembow syncopation, articulation
  audio    loudness, spectral centroid (brightness), flatness (noise / distortion), low-end share, percussive share
           (HPSS), onset rate
  instr    which bank programs the excerpt plays, how often, in which register, with which waves; the GM classifier
           later names them so that instrument vibes (sitar, harmonica, distortion guitar, steel drums...) can be read
usage: listen.py <sets dir> <out dir> [workers] [seconds]
"""
import sys, os, json, glob, math, signal, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)

KS_MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
KS_MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
SCALES = {'pent': [0, 2, 4, 7, 9], 'in': [0, 1, 5, 7, 8], 'hira': [0, 2, 3, 7, 8], 'whole': [0, 2, 4, 6, 8, 10],
          'hijaz': [0, 1, 4, 5, 7, 8, 10], 'dharm': [0, 1, 4, 5, 7, 8, 11], 'blues': [0, 3, 5, 6, 7, 10],
          'major': [0, 2, 4, 5, 7, 9, 11], 'hmin': [0, 2, 3, 5, 7, 8, 11]}


def _corr(a, b):
    a = a - a.mean(); b = b - b.mean(); d = math.sqrt((a * a).sum() * (b * b).sum())
    return float((a * b).sum() / d) if d else 0.0


def key_of(h):
    best = (-2, 0, 'major')
    for t in range(12):
        r = np.roll(h, -t)
        for m, prof in (('major', KS_MAJ), ('minor', KS_MIN)):
            c = _corr(r, prof)
            if c > best[0]: best = (c, t, m)
    return best


def scale_fit(h, sc):
    """share of the pitch-class weight that falls inside the scale, best transposition"""
    s = h.sum()
    if s <= 0: return 0.0, 0
    best = (0, 0)
    for t in range(12):
        v = sum(h[(t + i) % 12] for i in sc) / s
        if v > best[0]: best = (v, t)
    return float(best[0]), best[1]


def aug2(h):
    """weight of an augmented 2nd used as a scale step (b2-3 of hijaz, b6-7 of harmonic minor): both ends sounding and
    the two semitones between them nearly unused"""
    s = h.sum()
    if s <= 0: return 0.0
    g = h / s; best = 0.0
    for t in range(12):
        lo, hi, m1, m2 = g[t], g[(t + 3) % 12], g[(t + 1) % 12], g[(t + 2) % 12]
        v = min(lo, hi) * max(0.0, 1 - 4 * (m1 + m2))
        best = max(best, v)
    return float(best)


def score_features(notes, info, secs):
    tl = {}
    for t, v in info.get('tempos', [(0.0, 120)]): tl[round(t, 4)] = v        # a later change at the same time wins
    tl = sorted(tl.items()); w = collections.Counter()
    for i, (t, v) in enumerate(tl):
        end = tl[i + 1][0] if i + 1 < len(tl) else secs
        if t < secs: w[v] += max(0.0, min(end, secs) - t)
    bpm = float(w.most_common(1)[0][0]) if w else 120.0
    mel = [n for n in notes if n.get('kind') != 'drum' and n.get('wave') is not None and n['wave'][2] != 3]
    drums = [n for n in notes if n.get('kind') == 'drum' or (n.get('wave') is not None and n['wave'][2] == 3)]
    psg = [n for n in notes if n.get('wave') is not None and n['wave'][2] in (2, 3)]
    h = np.zeros(12)
    for n in mel:
        h[(n['key'] + 0) % 12] += min(n['dur'], 2.0) * (n['vel'] / 127.0)
    k = key_of(h) if h.sum() > 0 else (0, 0, 'major')
    pcs = h / h.sum() if h.sum() > 0 else h
    ent = float(-(pcs[pcs > 0] * np.log2(pcs[pcs > 0])).sum()) if h.sum() > 0 else 0.0
    fits = {k_: scale_fit(h, v)[0] for k_, v in SCALES.items()}
    # rhythm: onsets on the 48-PPQN grid
    on = np.array([n['tick'] for n in notes]) if notes else np.zeros(0, int)
    pb = on % 48
    straight = int(((pb >= 22) & (pb <= 26)).sum()); swung = int(((pb >= 30) & (pb <= 34)).sum())
    trip1 = int(((pb >= 14) & (pb <= 18)).sum())                         # 1st triplet: triplet runs, not swing
    six = int(((pb % 12) != 0).sum())                                   # off the 16th grid (triplets, swing, rubato)
    don = np.array([n['tick'] for n in drums]) if drums else np.zeros(0, int)
    p96 = don % 96
    tres = int(sum(((p96 >= a - 2) & (p96 <= a + 2)).sum() for a in (36, 72)))
    four = int(sum(((p96 >= a - 2) & (p96 <= a + 2)).sum() for a in (0, 48)))
    eighth_off = int(sum(((p96 >= a - 2) & (p96 <= a + 2)).sum() for a in (24, 72)))
    # polyphony and register
    if mel:
        ev = sorted([(n['t'], 1) for n in mel] + [(n['t'] + n['dur'], -1) for n in mel])
        cur = 0; acc = 0.0; last = 0.0
        for t, d in ev:
            if t > secs: break
            acc += cur * (t - last); last = t; cur += d
        poly = acc / max(1e-3, min(secs, last))
        keys = np.array([n['key'] for n in mel])
        durb = np.array([n['dur_ticks'] for n in mel])
    else:
        poly = 0.0; keys = np.array([60]); durb = np.array([24])
    tracks_used = len({n['track'] for n in notes})
    return dict(bpm=bpm, n=len(notes), dens=len(notes) / secs, mel_dens=len(mel) / secs, drum_dens=len(drums) / secs,
                psg=len(psg) / max(1, len(notes)), noise=sum(1 for n in psg if n['wave'][2] == 3) / max(1, len(notes)),
                key=int(k[1]), mode=k[2], key_conf=float(k[0]), pc=[round(float(x), 4) for x in pcs], pc_entropy=ent,
                fit={a: round(b, 4) for a, b in fits.items()}, aug2=aug2(h),
                swing=max(0, swung - trip1) / max(1, straight + swung), triplet=trip1 / max(1, len(on)), offgrid=six / max(1, len(on)),
                tresillo=tres / max(1, len(don)), four=four / max(1, len(don)), eighth_off=eighth_off / max(1, len(don)),
                poly=float(poly), key_mean=float(keys.mean()), key_lo=float(np.percentile(keys, 5)),
                key_hi=float(np.percentile(keys, 95)), stacc=float(np.mean(durb < 12)), legato=float(np.mean(durb >= 48)),
                vel=float(np.mean([n['vel'] for n in notes])) if notes else 0.0, tracks=tracks_used,
                bends=sum(1 for n in notes if n['bend']) / max(1, len(notes)),
                porta=sum(1 for n in notes if n['porta_from'] is not None) / max(1, len(notes)),
                mod=sum(1 for n in notes if n['mod']) / max(1, len(notes)))


def audio_features(y, sr):
    import librosa
    m = y.mean(axis=1).astype(np.float32)
    if not np.any(m): return dict(silent=True)
    from scipy.signal import resample_poly
    m = resample_poly(m, 22050, sr).astype(np.float32) if sr != 22050 else m; sr = 22050
    S = np.abs(librosa.stft(m, n_fft=2048, hop_length=512))
    rms = librosa.feature.rms(S=S)[0]
    cen = librosa.feature.spectral_centroid(S=S, sr=sr)[0]
    flat = librosa.feature.spectral_flatness(S=S)[0]
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    P = S ** 2; tot = P.sum() + 1e-12
    M = librosa.feature.melspectrogram(S=P, sr=sr, n_mels=96)                  # HPSS on 96 mel bands: fast
    H, Pp = librosa.decompose.hpss(M, kernel_size=17)
    onset = librosa.onset.onset_detect(onset_envelope=librosa.onset.onset_strength(S=librosa.power_to_db(M), sr=sr),
                                       sr=sr, units='time')
    act = rms > 0.05 * rms.max()
    return dict(rms_db=float(20 * np.log10(np.mean(rms[act]) + 1e-9)), centroid=float(np.median(cen[act])),
                flat=float(np.median(flat[act])), low=float(P[freqs < 200].sum() / tot),
                high=float(P[freqs > 4000].sum() / tot), perc=float(Pp.sum() / (H.sum() + Pp.sum() + 1e-12)),
                onset_rate=len(onset) / (len(m) / sr), dyn=float(np.percentile(rms[act], 90) / (np.percentile(rms[act], 10) + 1e-9)))


def instr_usage(notes):
    u = {}
    for n in notes:
        if n.get('wave') is None: continue
        k = str(n['prg'] % 128)
        e = u.setdefault(k, dict(n=0, kinds={}, waves={}, keys=[], dur=0.0, vel=0))
        e['n'] += 1; e['kinds'][n['kind']] = e['kinds'].get(n['kind'], 0) + 1
        wk = '%s:%s:%s' % n['wave']; e['waves'][wk] = e['waves'].get(wk, 0) + 1
        e['keys'].append(n['key']); e['dur'] += n['dur']; e['vel'] += n['vel']
    for e in u.values():
        ks = e.pop('keys'); e['key_lo'], e['key_hi'], e['key_mean'] = min(ks), max(ks), round(sum(ks) / len(ks), 1)
        e['vel'] = round(e['vel'] / e['n'], 1); e['dur'] = round(e['dur'], 2)
        e['waves'] = dict(sorted(e['waves'].items(), key=lambda x: -x[1])[:6])
    return u


class _TO(Exception): pass
def _alarm(*a): raise _TO()


def one_set(d, outdir, seconds):
    import sdatplay
    out = os.path.join(outdir, os.path.basename(d) + '.json')
    if os.path.exists(out): return 'have'
    meta = json.load(open(os.path.join(d, 'tracks.json')))
    sdats = {}; banks = {}; res = []; seen = {}
    signal.signal(signal.SIGALRM, _alarm)
    for tr in meta['tracks']:
        fn = tr['sdat_file']; seq = tr.get('seq')
        r = dict(title=tr['title'], file=tr['file'], sdat=fn, seq=seq, length=tr.get('length'))
        if (fn, seq) in seen:                                   # the same sequence ripped twice: share the analysis
            r['same_as'] = seen[(fn, seq)]; res.append(r); continue
        seen[(fn, seq)] = len(res)
        try:
            if fn not in sdats: sdats[fn] = sdatplay.load_sdat(open(os.path.join(d, fn), 'rb').read()); banks[fn] = {}
            sd = sdats[fn]
            if seq is None or seq >= len(sd.sequences) or sd.sequences[seq][1] is None or getattr(sd.sequences[seq][1], 'bad', False):
                r['error'] = 'no such sequence'; res.append(r); continue
            ln = tr.get('length') or seconds
            secs = float(min(seconds, max(8.0, ln)))
            signal.alarm(90)
            y, notes, info = sdatplay.render(sd, seq, secs, banks=banks[fn])
            r['seq_name'] = info.get('name'); r['bank'] = info.get('bank'); r['secs'] = secs
            r['loop_at'] = info.get('loop_at'); r['ended'] = info.get('ended')
            if not notes: r['error'] = 'no notes'; signal.alarm(0); res.append(r); continue
            r['score'] = score_features(notes, info, secs)
            r['audio'] = audio_features(y, sdatplay.SR)
            r['instr'] = instr_usage(notes)
            signal.alarm(0)
        except _TO:
            r['error'] = 'timeout'
        except Exception as e:
            signal.alarm(0); r['error'] = type(e).__name__ + ': ' + str(e)[:120]
        res.append(r)
    json.dump(dict(path=meta['path'], title=meta['title'], tracks=res), open(out, 'w'))
    ok = sum(1 for r in res if 'score' in r)
    return f'{ok}/{len(res)} tracks'


def main(setsdir, outdir, workers=2, seconds=25.0):
    import concurrent.futures as cf
    os.makedirs(outdir, exist_ok=True)
    ds = sorted(x for x in glob.glob(os.path.join(setsdir, '*')) if os.path.exists(os.path.join(x, 'tracks.json')))
    if os.environ.get('REVERSE'): ds = ds[::-1]
    with cf.ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(one_set, d, outdir, seconds): d for d in ds}
        for i, f in enumerate(cf.as_completed(futs)):
            try: r = f.result()
            except Exception as e: r = 'CRASH ' + str(e)[:100]
            print(i + 1, '/', len(ds), os.path.basename(futs[f])[:60], '->', r, flush=True)


if __name__ == '__main__':
    a = sys.argv
    main(a[1], a[2], int(a[3]) if len(a) > 3 else 2, float(a[4]) if len(a) > 4 else 25.0)

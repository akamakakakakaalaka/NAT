"""Shortlisted games whose music is not in an SDAT: XM tracker modules (xmmod.py) and 2SFs on custom sound drivers
traced in an emulator (dstrace.py). Both are turned into an "alt set" and from there into the same records the SDAT
games get, so the classifier, the vibe matching and the SoundFont builder treat them alike:
  <alt dir>/<slug>/alt.json + samples.npz     instruments (zones -> samples with measured root keys, envelope),
                                               tracks (note lists in sounding MIDI keys)
  <inst dir>/<slug>.json                       dsinstr-style records (sdat='alt', bank 0, prg = instrument id) with
                                               timbre features rendered the same way as everything else
  <listen dir>/<slug>.json                     listen-style track analyses (score from the notes, audio from a
                                               FluidSynth render of the notes with the game's own instruments)
usage: alt.py xm <set dir with .xm> <catalog path> <alt dir> <inst dir> <listen dir>
       alt.py dse <2SF set dir> <catalog path> <alt dir> <inst dir> <listen dir>            (dse.py: Procyon SWDL / SMDL)
       alt.py trace <dstrace out dir> <catalog path> <alt dir> <inst dir> <listen dir>
"""
import sys, os, json, glob, math, collections, tempfile, shutil, subprocess, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf')); sys.path.insert(0, os.path.join(HERE, '..', 'port', 'gun_arr'))
import sf2
from fetch_sets import slug

SR = 32000


def _tc(sec): return sf2.timecents(max(0.001, float(sec)))


def env_gens(env):
    g = dict(attackVolEnv=_tc(env.get('attack', 0.002)), decayVolEnv=_tc(env.get('decay', 1.0)),
             sustainVolEnv=int(max(0, min(1440, round(env.get('sustain_cb', 0))))), releaseVolEnv=_tc(env.get('release', 0.2)))
    return g


def measure_pitch(x, rate, loop, prior=None):
    """(midi pitch of the recording played at rate, info); None when unpitched"""
    import octave as octv
    from audition import yin
    x = np.asarray(x, np.float64)
    seg = octv.steady(x, rate, loop if loop is not None else 0, loop is not None)
    if len(seg) < 1024: return None, dict(how='short')
    f0, ap = yin(seg[:4096] if len(seg) >= 4096 else np.tile(seg, 4096 // len(seg) + 1)[:4096], rate, fmin=25,
                 fmax=min(4000, rate / 4))
    if not f0 or ap > 0.35: return None, dict(how='unpitched', ap=round(float(ap or 1), 3))
    p = 69 + 12 * math.log2(f0 / 440.0)
    if prior is not None:
        d = p - prior; d12 = d - 12 * round(d / 12)
        base = prior + 12 * round(d / 12) + d12 if abs(d12) <= 0.5 else p
    else: base = p
    k, inf = octv.octave_of(x, rate, loop if loop is not None else 0, loop is not None, int(round(base)))
    oc = inf.get('how')
    if oc in ('peak', 'peak-octave-up'):
        if abs(k) <= 2: base += 12 * k
        elif ap > 0.2: return None, dict(how='unpitched', ap=round(float(ap), 3), octave_jump=int(k))
        else: oc = 'rejected %+d' % k                                  # a spectral peak many octaves away: noise, not pitch
    return float(base), dict(how='yin', f0=round(float(f0), 2), ap=round(float(ap), 3), octave=oc)


class Alt:
    def __init__(self, d):
        self.dir = d; self.meta = json.load(open(os.path.join(d, 'alt.json'))); self._s = None

    def pcm(self, sid):
        if self._s is None: self._s = np.load(os.path.join(self.dir, 'samples.npz'))
        return self._s['s%d' % sid]

    def instrument(self, iid):
        return self.meta['instruments'][iid]

    def sf2_instrument(self, ins, name, drum_map=None):
        """-> sf2.Instrument; drum_map {zone key: GM key} puts drum zones on GM keys with the same sound"""
        zones = []
        for zi, z in enumerate(ins['zones']):
            S = self.meta['samples'][str(z['s'])]
            smp = sf2.Sample(f'{name[:14]}_{zi}', self.pcm(z['s']), S['rate'], 60, 0,
                             (S['loop'], len(self.pcm(z['s']))) if S.get('loop') is not None else None)
            gens = env_gens(z.get('env') or ins.get('env') or {})
            if z.get('pan') is not None and z['pan'] != 64: gens['pan'] = max(-500, min(500, round((z['pan'] - 64) / 64 * 500)))
            if drum_map is not None or ins['kind'] == 'drum':
                K = z['key']; G = drum_map.get(K) if drum_map else K
                if G is None: continue
                root = z['root'] + (G - K)                         # the sound of key K, now on key G
                r = int(round(root)); gens['overridingRootKey'] = max(0, min(127, r))
                if abs(root - r) > 0.005: gens['fineTune'] = int(round((r - root) * 100))
                zones.append(sf2.Zone(smp, G, G, gens)); continue
            root = z['root'] if z['root'] is not None else 60.0
            r = int(round(root)); corr = int(round((r - root) * 100))
            gens['overridingRootKey'] = max(0, min(127, r))
            if corr: gens['fineTune'] = corr
            zones.append(sf2.Zone(smp, z['lo'], z['hi'], gens))
        return sf2.Instrument(name, zones) if zones else None


def save(alt_dir, meta, samples):
    os.makedirs(alt_dir, exist_ok=True)
    np.savez_compressed(os.path.join(alt_dir, 'samples.npz'), **{'s%d' % k: np.asarray(v, np.int16) for k, v in samples.items()})
    json.dump(meta, open(os.path.join(alt_dir, 'alt.json'), 'w'))


# ---------------------------------------------------------------- records for the rest of the pipeline
def analysis_font(A, work):
    """every melodic instrument at its own slot, the drum instrument(s) as kits with keys 27+ -> (path, slots, kits, maps)"""
    presets = []; slots = {}; kits = {}; maps = {}
    for ins in A.meta['instruments']:
        if ins['kind'] == 'drum':
            keys = sorted({z['key'] for z in ins['zones']})[:61]
            dm = {k: 27 + i for i, k in enumerate(keys)}
            si = A.sf2_instrument(ins, f'k{ins["id"]}', drum_map=dm)
            if si is None: continue
            kp = len(kits); presets.append(sf2.Preset(f'kit{kp}', 128, kp, [(si, 0, 127, {})])); kits[ins['id']] = kp; maps[ins['id']] = dm
        else:
            si = A.sf2_instrument(ins, f'i{ins["id"]}')
            if si is None: continue
            n = len(slots); slot = (n // 128, n % 128); slots[ins['id']] = slot
            presets.append(sf2.Preset(f'i{ins["id"]}', slot[0], slot[1], [(si, 0, 127, {})]))
    p = os.path.join(work, 'alt.sf2'); sf2.write(p, presets, 'alt analysis')
    return p, slots, kits, maps


def write_inst(A, path, title, inst_dir):
    import timbre
    work = tempfile.mkdtemp(prefix='alt')
    try:
        sfp, slots, kits, maps = analysis_font(A, work)
        feats = timbre.analyse(sfp, sorted(slots.values()), sorted(kits.values()), work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    recs = []
    for ins in A.meta['instruments']:
        q = ins['quality']
        r = dict(id=ins['id'], sdat='alt', bank=0, prg=ins['id'], kind='drum' if ins['kind'] == 'drum' else 'single',
                 notes=ins['notes'], tracks=ins['tracks'][:12], n_tracks=len(ins['tracks']), key_lo=ins['key_lo'],
                 key_hi=ins['key_hi'], key_mean=ins['key_mean'], vel=ins['vel'], quality=q, alt=A.dir, name=ins['name'])
        if ins['id'] in slots:
            b, p = slots[ins['id']]; r['slot'] = [b, p]
            r['zones'] = [dict(lo=z['lo'], hi=z['hi'], src=['alt', z['s']], root=z['root'],
                               how='yin' if z['root'] is not None else 'unpitched') for z in ins['zones']]
            r['features'] = {str(n): feats.get(f'mel:{b}:{p}:{n}') for n in (36, 60, 84)}
        elif ins['id'] in kits:
            kp = kits[ins['id']]; dm = maps[ins['id']]
            r['kits'] = [dict(kit=kp, map={str(k): g for k, g in dm.items()})]
            r['zones'] = [dict(key=z['key'], src=['alt', z['s']]) for z in ins['zones'] if z['key'] in dm]
            r['features'] = {str(k): feats.get(f'drum:128:{kp}:{g}') for k, g in dm.items() if feats.get(f'drum:128:{kp}:{g}')}
        else: continue
        recs.append(r)
    os.makedirs(inst_dir, exist_ok=True)
    import timbre as T
    json.dump(dict(path=path, title=title, instruments=recs, feat_v=T.FEAT_V, source='alt'),
              open(os.path.join(inst_dir, slug(path) + '.json'), 'w'))
    return len(recs)


def _midi(A, tr, secs, slots, kits, maps, path):
    """the track's notes as MIDI: one channel per instrument (drums on 10)"""
    import mido
    mf = mido.MidiFile(ticks_per_beat=480); T = mido.MidiTrack(); mf.tracks.append(T)
    T.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(120)))
    ev = []; chan = {}; free = [c for c in range(16) if c != 9]
    for n in tr['notes']:
        if n['t'] >= secs: continue
        ins = A.meta['instruments'][n['inst']]
        if ins['kind'] == 'drum':
            if n['inst'] not in kits: continue
            g = maps[n['inst']].get(n['key'])
            if g is None: continue
            c = 9; key = g
            if (n['inst'], 'k') not in chan: chan[(n['inst'], 'k')] = 1; ev.append((0.0, 0, mido.Message('program_change', channel=9, program=kits[n['inst']])))
        else:
            if n['inst'] not in slots: continue
            if n['inst'] not in chan:
                if not free: continue
                c = free.pop(0); chan[n['inst']] = c; b, p = slots[n['inst']]
                ev += [(0.0, 0, mido.Message('control_change', channel=c, control=0, value=b)), (0.0, 0, mido.Message('program_change', channel=c, program=p))]
            c = chan[n['inst']]; key = int(round(n['key']))
            if not 0 <= key <= 127: continue
            if n.get('bend'):
                pass
        v = max(1, min(127, int(n['vel'])))
        ev.append((n['t'], 2, mido.Message('note_on', channel=c, note=key, velocity=v)))
        ev.append((min(secs, n['t'] + max(0.03, n['dur'])), 1, mido.Message('note_off', channel=c, note=key, velocity=0)))
    last = 0
    for t, _, m in sorted(ev, key=lambda e: (e[0], e[1])):
        tick = int(round(t * 960)); T.append(m.copy(time=tick - last)); last = tick
    mf.save(path)


def listen_notes(A, tr, secs):
    """alt notes -> listen.py's note dicts (sounding keys; ticks on a 48-PPQN grid from the track's tempo)"""
    bpm = tr.get('bpm') or 120.0; ph = tr.get('beat0', 0.0); out = []
    for n in tr['notes']:
        if n['t'] >= secs: continue
        ins = A.meta['instruments'][n['inst']]
        kind = 'drum' if ins['kind'] == 'drum' else 'single'
        fmt = 3 if n.get('psg') == 'noise' else 2 if n.get('psg') else 1
        out.append(dict(t=n['t'], tick=int(round((n['t'] - ph) * bpm / 60 * 48)), track=n.get('ch', 0), prg=n['inst'],
                        key=int(round(n['key'])), vel=int(n['vel']), dur=n['dur'], dur_ticks=int(round(n['dur'] * bpm / 60 * 48)),
                        kind=kind, wave=(None, n['inst'], fmt), bend=0, porta_from=None, mod=0, tempo=bpm))
    return out


def write_listen(A, path, title, listen_dir, seconds=25.0):
    import listen as L
    work = tempfile.mkdtemp(prefix='altl'); res = []
    try:
        sfp, slots, kits, maps = analysis_font(A, work)
        for tr in A.meta['tracks']:
            r = dict(title=tr['title'], file=tr['file'], sdat='alt', bank=0, seq=None, length=tr.get('length'))
            ln = tr.get('length') or seconds; secs = float(min(seconds, max(8.0, ln)))
            r['secs'] = secs; r['loop_at'] = None; r['ended'] = bool(ln < secs + 1)
            notes = listen_notes(A, tr, secs)
            if not notes: r['error'] = 'no notes'; res.append(r); continue
            mid = os.path.join(work, 't.mid'); wav = os.path.join(work, 't.wav')
            _midi(A, tr, secs, slots, kits, maps, mid)
            subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '0.5', '-r', str(SR), '-F', wav, sfp, mid],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            w = wave.open(wav); y = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32) / 32768
            y = y[:int(secs * SR)]
            r['score'] = L.score_features(notes, dict(tempos=[(0.0, tr.get('bpm') or 120.0)]), secs)
            r['audio'] = L.audio_features(y, SR)
            r['instr'] = L.instr_usage(notes)
            res.append(r)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    os.makedirs(listen_dir, exist_ok=True)
    json.dump(dict(path=path, title=title, tracks=res, source='alt'), open(os.path.join(listen_dir, slug(path) + '.json'), 'w'))
    return sum(1 for r in res if 'score' in r), len(res)


def finish(meta, samples):
    """usage statistics of every instrument from the tracks' notes"""
    use = collections.defaultdict(lambda: dict(n=0, tracks=set(), keys=[], vel=0.0))
    for tr in meta['tracks']:
        for n in tr['notes']:
            u = use[n['inst']]; u['n'] += 1; u['tracks'].add(tr['title']); u['keys'].append(n['key']); u['vel'] += n['vel']
    for ins in meta['instruments']:
        u = use.get(ins['id'], dict(n=0, tracks=set(), keys=[60], vel=0.0))
        ins['notes'] = u['n']; ins['tracks'] = sorted(u['tracks']); ks = u['keys'] or [60]
        ins['key_lo'] = int(min(ks)); ins['key_hi'] = int(max(ks)); ins['key_mean'] = round(float(np.mean(ks)), 1)
        ins['vel'] = round(u['vel'] / max(1, u['n']), 1)
        sids = {z['s'] for z in ins['zones']}
        rates = [meta['samples'][str(s)]['rate'] for s in sids]
        ins['quality'] = dict(formats={meta['samples'][str(s)].get('fmt', 'pcm16'): 1 for s in sids}, rate=int(max(rates)) if rates else None,
                              bytes=int(max(len(samples[s]) * 2 for s in sids)) if sids else 0,
                              looped=sum(1 for s in sids if meta['samples'][str(s)].get('loop') is not None), psg=0,
                              zones=len(ins['zones']), waves=len(sids))
    return meta


def retune(meta, rounds=2, min_w=8.0, share=0.75, gain=0.2, after=0.85):
    """band-consensus pitch class: a measured root that is off by a few semitones (YIN on a strong harmonic, a chord
    sample) puts every note of that instrument outside the key the rest of the band plays in, in every track. When one
    shift puts the instrument's notes back in that key across the tracks, the root (and the notes) move by it."""
    MAJ = np.array([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1], float)
    kind = {i['id']: i['kind'] for i in meta['instruments']}; fixed = {}
    for _ in range(rounds):
        votes = collections.defaultdict(collections.Counter); weight = collections.Counter()
        ntr = collections.defaultdict(collections.Counter)
        for tr in meta['tracks']:
            pcs = collections.defaultdict(lambda: np.zeros(12))
            for n in tr['notes']:
                if kind.get(n['inst']) != 'mel' or n.get('psg') == 'noise': continue
                pcs[n['inst']][int(round(n['key'])) % 12] += min(1.0, n['dur'])
            if not pcs: continue
            tot = sum(pcs.values())
            for i, h in pcs.items():
                rest = tot - h
                if h.sum() < 2 or rest.sum() < 5: continue
                k = max(range(12), key=lambda k: np.dot(np.roll(MAJ, k), rest)); sc = np.roll(MAJ, k)
                b = max(range(-6, 6), key=lambda s_: (np.dot(np.roll(h, s_), sc), -abs(s_)))
                f0 = np.dot(h, sc) / h.sum(); fb = np.dot(np.roll(h, b), sc) / h.sum()
                vb = b if fb - f0 >= gain and fb >= after else 0
                votes[i][vb] += h.sum(); weight[i] += h.sum(); ntr[i][vb] += 1
        moved = 0
        for i, c in votes.items():
            s_, w = c.most_common(1)[0]
            # only the pitch classes a YIN harmonic / sub-harmonic lock gives: 3rd harmonic (a fifth), 5th (a major third),
            # 7th / 9th (a whole tone); any other offset contradicts the measurement itself
            if s_ not in (-5, -4, -2, 2, 4, 5) or weight[i] < min_w or w < share * weight[i]: continue
            if ntr[i][s_] < 2 or i in fixed: continue                     # two tracks agree; one move per instrument
            # the shifted notes must sit in the band's key overall, not merely less outside it
            ins = meta['instruments'][i]
            for z in ins['zones']:
                if z.get('root') is not None: z['root'] += s_
                sm = meta['samples'][str(z['s'])]
                if sm.get('root') is not None: sm['root'] += s_; sm.setdefault('pitch', {})['retuned'] = sm.get('pitch', {}).get('retuned', 0) + s_
            for tr in meta['tracks']:
                for n in tr['notes']:
                    if n['inst'] == i: n['key'] = round(n['key'] + s_, 2)
            fixed[i] = fixed.get(i, 0) + s_; moved += 1
        if not moved: break
    meta['retuned'] = {str(k): v for k, v in fixed.items()}
    return fixed


def estimate_beat(times, lo=70, hi=190):
    """tempo (BPM) and phase of a list of onset times: autocorrelation of an onset train, then the best grid offset"""
    t = np.asarray(sorted(times))
    if len(t) < 8: return 120.0, 0.0
    fs = 200; x = np.zeros(int(t[-1] * fs) + 2); x[(t * fs).astype(int)] += 1
    x = np.convolve(x, np.hanning(9), 'same')
    L = min(len(x), int(4 * 60.0 / lo * fs) + 4)                     # only the lags the tempo search reads
    ac = np.array([np.dot(x[:len(x) - l], x[l:]) for l in range(L)])
    best = (0, 120.0)
    for bpm in np.arange(lo, hi, 0.5):
        lag = 60.0 / bpm * fs
        v = sum(ac[int(round(lag * k))] for k in (1, 2, 4) if int(round(lag * k)) < len(ac)) / 3
        if v > best[0]: best = (v, bpm)
    bpm = best[1]; beat = 60.0 / bpm
    ph = max(np.arange(0, beat, beat / 48), key=lambda p: np.sum(np.cos(2 * np.pi * (t - p) / beat)))
    return float(bpm), float(ph)


if __name__ == '__main__':
    mode, src, cpath, alt_dir, inst_dir, listen_dir = sys.argv[1:7]
    d = os.path.join(alt_dir, slug(cpath))
    if mode == 'xm':
        import xmmod
        meta, samples = xmmod.alt_from_xm(src)
    elif mode == 'dse':
        import dse
        meta, samples = dse.alt_from_dse(src)
    else:
        import dstrace
        meta, samples = dstrace.alt_from_trace(src)
    meta['path'] = cpath
    print('retuned', retune(meta))
    meta = finish(meta, samples); save(d, meta, samples)
    A = Alt(d)
    print('instruments', write_inst(A, cpath, meta.get('title', ''), inst_dir))
    print('tracks', write_listen(A, cpath, meta.get('title', ''), listen_dir))

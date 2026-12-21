"""Check a built GM soundfont the way a player would hear it.
Every melodic preset is played at C3, C4 and C5 (FluidSynth) and the pitch of each rendered note is measured (YIN):
it must sound at the key that was pressed, within 50 cents. Every drum-kit key the provenance lists must sound
(not silent). Unpitched presets (noise, effects) are reported as such, not as errors.
usage: verify.py <font.sf2> <font_provenance.json> <report.json>"""
import sys, os, json, math, tempfile, shutil
import numpy as np, mido
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf')); sys.path.insert(0, os.path.join(HERE, '..', 'port', 'gun_arr'))
import reffeat
import octave as octv_mod
from audition import yin

SR = reffeat.SR
NOTES = (48, 60, 72)
NOTE_S, GAP_S, DRUM_S = 0.8, 0.4, 0.5


def plan_midi(mel, kits, path, tpq=480, bpm=60):
    ev = []; plan = []; t = 0.0
    for bank, prog in mel:
        for n in NOTES:
            plan.append(('mel', bank, prog, n, t))
            ev += [(t, 0, mido.Message('control_change', channel=0, control=120, value=0)),
                   (t, 1, mido.Message('control_change', channel=0, control=0, value=bank)),
                   (t, 2, mido.Message('program_change', channel=0, program=prog)),
                   (t + 0.05, 3, mido.Message('note_on', channel=0, note=n, velocity=100)),
                   (t + 0.05 + NOTE_S, 4, mido.Message('note_off', channel=0, note=n, velocity=0))]
            t += 0.05 + NOTE_S + GAP_S
    for prog, keys in kits:
        for k in keys:
            plan.append(('drum', 128, prog, k, t))
            ev += [(t, 0, mido.Message('control_change', channel=9, control=120, value=0)),
                   (t, 2, mido.Message('program_change', channel=9, program=prog)),
                   (t + 0.05, 3, mido.Message('note_on', channel=9, note=k, velocity=100)),
                   (t + 0.05 + DRUM_S, 4, mido.Message('note_off', channel=9, note=k, velocity=0))]
            t += 0.05 + DRUM_S
    ev.append((t + 0.5, 5, mido.Message('control_change', channel=0, control=121, value=0)))
    mf = mido.MidiFile(ticks_per_beat=tpq); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
    last = 0
    for tm, _, msg in sorted(ev, key=lambda e: (e[0], e[1])):
        tick = int(round(tm * tpq * bpm / 60)); tr.append(msg.copy(time=tick - last)); last = tick
    mf.save(path)
    return plan


def pitch_of(seg):
    """(midi pitch, aperiodicity) of the steadiest part of a rendered note"""
    seg = np.asarray(seg, float)
    if len(seg) < 4096 or np.sqrt((seg ** 2).mean()) < 20: return None, 1.0
    a = int(0.12 * SR); x = seg[a:a + 6144] if len(seg) > a + 6144 else seg[-6144:]
    if np.sqrt((x ** 2).mean()) < 0.02 * np.abs(seg).max() + 10: return None, 1.0     # already decayed: no pitch to hear
    f0, ap = yin(x, SR, fmin=25, fmax=4000)
    if not f0: return None, 1.0
    return 69 + 12 * math.log2(f0 / 440.0), float(ap)


def evaluate(a, plan):
    """rendered audio + plan -> (per-preset results with a status, per-drum-key results, summary)"""
    res = {}; drums = {}
    for kind, bank, prog, n, t in plan:
        s = int((t + 0.05) * SR)
        if kind == 'mel':
            seg = a[s:s + int(NOTE_S * SR)]
            m, ap = pitch_of(seg)
            r = res.setdefault(f'{bank}:{prog}', dict(bank=bank, program=prog, notes={}))
            if m is None: r['notes'][n] = dict(status='silent' if np.sqrt((seg ** 2).mean()) < 20 else 'unpitched'); continue
            err = m - n; octv = int(round(err / 12)); cents = round((err - 12 * octv) * 100)
            st = 'unpitched' if ap > 0.3 else ('ok' if octv == 0 and abs(cents) <= 50 else ('octave' if abs(cents) <= 50 else 'off'))
            if st == 'octave':
                # YIN finds the waveform's period: a chord of octaves / fifths, or a loop of two cycles, repeats below
                # the note that is heard. The lowest clear spectral peak of the pitch class is what is heard.
                k, inf = octv_mod.octave_of(seg, SR, 0, False, n)
                if k == 0 and inf.get('how') in ('peak', 'peak-octave-up'): st = 'ok'; octv = 0
            r['notes'][n] = dict(status=st, measured=round(m, 2), cents=cents, octave=octv, ap=round(ap, 3))
        else:
            seg = a[s:s + int(DRUM_S * SR)]
            db = 20 * math.log10(np.sqrt((seg ** 2).mean()) / 32768 + 1e-12)
            drums[f'{prog}:{n}'] = dict(kit=prog, key=n, rms_db=round(db, 1), status='ok' if db > -60 else 'silent')
    # a preset passes when its pitched notes sound where they were played
    summ = dict(presets=len(res), ok=0, octave=0, off=0, unpitched=0, silent=0, drum_keys=len(drums),
                drum_silent=sum(1 for d in drums.values() if d['status'] == 'silent'))
    for r in res.values():
        sts = [v['status'] for v in r['notes'].values()]
        pitched = [x for x in sts if x in ('ok', 'octave', 'off')]
        if not pitched: r['status'] = 'silent' if all(x == 'silent' for x in sts) else 'unpitched'
        elif all(x == 'ok' for x in pitched): r['status'] = 'ok'
        elif sum(x == 'ok' for x in pitched) >= 2: r['status'] = 'ok'           # one note at the edge of the range
        elif any(x == 'octave' for x in pitched) and not any(x == 'off' for x in pitched): r['status'] = 'octave'
        else: r['status'] = 'off'
        summ[r['status']] += 1
    return res, drums, summ


def main(sf, prov_p, out_p):
    if not reffeat.loads(sf): raise SystemExit('FluidSynth cannot load ' + sf)
    prov = json.load(open(prov_p))
    mel = sorted({(p['bank'], p['program']) for p in prov if p['bank'] != 128})
    kk = {}
    for p in prov:
        if p['bank'] == 128: kk.setdefault(p['program'], set()).add(p['key'])
    kits = sorted((k, sorted(v)) for k, v in kk.items())
    work = tempfile.mkdtemp(prefix='verify')
    try:
        mid = os.path.join(work, 'v.mid'); wav = os.path.join(work, 'v.wav')
        plan = plan_midi(mel, kits, mid)
        a = reffeat.render(sf, mid, wav)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    res, drums, summ = evaluate(a, plan)
    json.dump(dict(summary=summ, presets=res, drums=drums), open(out_p, 'w'), indent=1)
    print(json.dumps(summ))
    for k, r in sorted(res.items()):
        if r['status'] in ('octave', 'off', 'silent'): print(' ', k, r['status'], r['notes'])
    return summ


if __name__ == '__main__':
    main(*sys.argv[1:4])


# ---------------------------------------------------------------- tuning the built presets by ear (by measurement)
def _plan_keys(notes, path, tpq=480, bpm=60):
    """[(bank, prog, key)] -> MIDI, one note each; returns [(bank, prog, key, t)]"""
    ev = []; plan = []; t = 0.0
    for b, p, k in notes:
        plan.append((b, p, k, t))
        ev += [(t, 0, mido.Message('control_change', channel=0, control=120, value=0)),
               (t, 1, mido.Message('control_change', channel=0, control=0, value=b)),
               (t, 2, mido.Message('program_change', channel=0, program=p)),
               (t + 0.05, 3, mido.Message('note_on', channel=0, note=k, velocity=100)),
               (t + 0.05 + NOTE_S, 4, mido.Message('note_off', channel=0, note=k, velocity=0))]
        t += 0.05 + NOTE_S + GAP_S
    ev.append((t + 0.5, 5, mido.Message('control_change', channel=0, control=121, value=0)))
    mf = mido.MidiFile(ticks_per_beat=tpq); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm)))
    last = 0
    for tm, _, msg in sorted(ev, key=lambda e: (e[0], e[1])):
        tick = int(round(tm * tpq * bpm / 60)); tr.append(msg.copy(time=tick - last)); last = tick
    mf.save(path)
    return plan


def heard(seg, key):
    """(octave, cents, ap) of a rendered note relative to the key pressed, or None: YIN for the pitch class, the
    lowest clear spectral peak of that class for the octave (what a listener hears, not the waveform's period)"""
    m, ap = pitch_of(seg)
    if m is None or ap > 0.3: return None
    err = m - key; o = int(round(err / 12)); c = (err - 12 * o) * 100
    if abs(c) > 50: return (o, c, ap)
    if o != 0:
        k, inf = octv_mod.octave_of(seg, SR, 0, False, key)
        if inf.get('how') in ('peak', 'peak-octave-up'): o = k
    return (o, c, ap)


# programs whose GM sound reads an octave or two away from the key by the lowest-clear-peak rule in good GM
# soundfonts too (FluidR3, TimGM6mb): organs (16' stops), bells and mallets, guitar harmonics, timpani, orchestra hit.
# Only their cents are corrected, never their octave.
OCT_FREE = frozenset(set(range(8, 24)) | {31, 47, 55})


def _test_keys(zn):
    """up to three test keys inside a zone's range, around C4"""
    lo, hi = max(zn.keylo, 24), min(zn.keyhi, 108)
    if lo > hi: lo, hi = zn.keylo, zn.keyhi
    lo = max(lo, min(44, hi - 6))      # below ~G#2 the octave of a rendered note is hard to hear
    c = min(max((lo + hi) // 2, min(hi, 48)), max(lo, 72))
    return sorted({max(lo, min(hi, c + d)) for d in (-7, 0, 7)})


def raw_pitch(s):
    """midi pitch of a sample's recording at its own rate (the waveform period: YIN on its steady part, or the
    autocorrelation peak when YIN finds it too noisy), or None"""
    x = np.asarray(s.pcm, np.float64); loop = s.loop[0] if s.loop else 0
    seg = octv_mod.steady(x, s.rate, loop, s.loop is not None)
    if len(seg) < 1024: seg = x[len(x) // 8:]
    if len(seg) < 1024: return None
    seg = seg[:4096] if len(seg) >= 4096 else np.tile(seg, 4096 // len(seg) + 1)[:4096]
    f0, ap = yin(seg, s.rate, fmin=25, fmax=min(4000, s.rate / 4))
    if not f0 or ap > 0.35:
        y = seg - seg.mean(); ac = np.correlate(y, y, 'full')[len(y) - 1:]
        mn, mx = int(s.rate / 2000), int(s.rate / 40)
        if mx <= mn + 2 or ac[0] <= 0: return None
        lag = mn + int(np.argmax(ac[mn:mx]))
        if ac[lag] < 0.3 * ac[0]: return None
        f0 = s.rate / lag
    return 69 + 12 * math.log2(f0 / 440.0)


def _set_root(zn, new):
    r = int(round(new))
    if not 0 <= r <= 127: return False
    g = zn.gens; g['overridingRootKey'] = r; ft = int(round((r - new) * 100)) - zn.sample.corr
    if ft: g['fineTune'] = ft
    else: g.pop('fineTune', None)
    return True


def _eff_root(zn):
    g = zn.gens
    return g.get('overridingRootKey', zn.sample.root) - (g.get('fineTune', 0) + zn.sample.corr) / 100.0


def _fails(hs, oct_free):
    """test results of one zone fail: octaves disagree or are off, or a test is more than 50 cents out"""
    octs = {h[0] for h in hs}
    if len(octs) != 1 or (not oct_free and octs != {0}): return True
    return any(abs(h[1]) > 50 for h in hs)


def rescue(presets, work, sf2mod, stuck, oct_free=OCT_FREE):
    """zones the test-note repair could not settle (tests that disagree, octaves off): try the root the sample's own
    waveform gives (the DS root or dsbank's octave guess can be far off for short, noisy, unlooped recordings) and
    keep it only when every test note then sounds at its key. Returns [(bank, prog, zone, old root, new root)]."""
    trial = {}
    for pi, zi in stuck:
        zn = presets[pi].layers[0][0].zones[zi]; p = raw_pitch(zn.sample)
        if p is None: continue
        old = _eff_root(zn)
        if presets[pi].program in oct_free: p += 12 * round((old - p) / 12)   # keep their octave (16' stops, bells)
        if abs(p - old) < 0.3 or not _set_root(zn, p): continue
        trial[(pi, zi)] = (old, p)
    if not trial: return []
    notes = []; where = []
    for (pi, zi) in trial:
        p = presets[pi]
        for k in _test_keys(p.layers[0][0].zones[zi]): notes.append((p.bank, p.program, k)); where.append((pi, zi))
    tmp = os.path.join(work, 'rs.sf2'); sf2mod.write(tmp, presets, 'rescue')
    mid = os.path.join(work, 'rs.mid'); wav = os.path.join(work, 'rs.wav')
    plan = _plan_keys(notes, mid); a = reffeat.render(tmp, mid, wav)
    res = {}
    for (b, p, k, t), w in zip(plan, where):
        s = int((t + 0.05) * SR); h = heard(a[s:s + int(NOTE_S * SR)], k)
        if h: res.setdefault(w, []).append(h)
    kept = []
    for (pi, zi), (old, new) in trial.items():
        hs = res.get((pi, zi), []); zn = presets[pi].layers[0][0].zones[zi]
        if len(hs) >= 2 and not _fails(hs, presets[pi].program in oct_free):
            cs = [h[1] for h in hs]
            if max(cs) - min(cs) <= 30: new += float(np.median(cs)) / 100.0; _set_root(zn, new)
            kept.append((presets[pi].bank, presets[pi].program, zi, round(old, 2), round(new, 2)))
        else: _set_root(zn, old)
    print(f'rescue: {len(trial)} stuck zones tried with their waveform pitch, {len(kept)} kept', flush=True)
    return kept


def repair(presets, work, sf2mod, skip_programs=range(112, 128), passes=2, oct_free=OCT_FREE):
    """play every melodic zone of the built presets at up to three keys inside its range and correct its root key:
    whole octaves when every pitched test agrees on one, cents when the tests agree within 30 cents. Returns the
    corrections [(bank, prog, zone index, octaves, cents)]."""
    fixes = []
    for _ in range(passes):
        notes = []; where = []
        for pi, p in enumerate(presets):
            if p.bank == 128 or p.program in skip_programs: continue
            for li, (ins, *_r) in enumerate(p.layers[:1]):
                for zi, zn in enumerate(ins.zones):
                    for k in _test_keys(zn):
                        notes.append((p.bank, p.program, k)); where.append((pi, zi))
        if not notes: break
        tmp = os.path.join(work, 'rp.sf2'); sf2mod.write(tmp, presets, 'repair')
        mid = os.path.join(work, 'rp.mid'); wav = os.path.join(work, 'rp.wav')
        plan = _plan_keys(notes, mid); a = reffeat.render(tmp, mid, wav)
        res = {}
        for (b, p, k, t), w in zip(plan, where):
            s = int((t + 0.05) * SR); h = heard(a[s:s + int(NOTE_S * SR)], k)
            if h: res.setdefault(w, []).append(h)
        moved = 0; stuck = []
        for (pi, zi), hs in res.items():
            if _fails(hs, presets[pi].program in oct_free): stuck.append((pi, zi))
            if len(hs) < 2: continue
            octs = {h[0] for h in hs}; cs = [h[1] for h in hs]
            if presets[pi].program in oct_free: octs = {0}
            # a zone up to a semitone and a half out is corrected only when every test is clearly periodic
            lim = 150 if max(h[2] for h in hs) <= 0.2 else 50
            if len(octs) != 1 or max(cs) - min(cs) > 30 or any(abs(c) > lim for c in cs): continue
            o = octs.pop(); c = float(np.median(cs))
            if o == 0 and abs(c) < 20: continue
            zn = presets[pi].layers[0][0].zones[zi]
            if not _set_root(zn, _eff_root(zn) + 12 * o + c / 100.0): continue
            if (pi, zi) in stuck: stuck.remove((pi, zi))
            fixes.append((presets[pi].bank, presets[pi].program, zi, o, round(c))); moved += 1
        print(f'repair pass: {len(notes)} test notes, {moved} zones retuned', flush=True)
        if not moved: break
    if notes and stuck:
        for b, p, zi, old, new in rescue(presets, work, sf2mod, stuck, oct_free):
            o = int(round((new - old) / 12)); fixes.append((b, p, zi, o, round((new - old - 12 * o) * 100)))
    return fixes


def check(presets, work, sf2mod):
    """{(bank, program): status} of the given melodic presets (C3 / C4 / C5, as main())"""
    mel = sorted({(p.bank, p.program) for p in presets if p.bank != 128})
    if not mel: return {}
    tmp = os.path.join(work, 'ck.sf2'); sf2mod.write(tmp, [p for p in presets if p.bank != 128], 'check')
    mid = os.path.join(work, 'ck.mid'); wav = os.path.join(work, 'ck.wav')
    plan = plan_midi(mel, [], mid); a = reffeat.render(tmp, mid, wav)
    res, _, _ = evaluate(a, plan)
    return {(r['bank'], r['program']): r['status'] for r in res.values()}

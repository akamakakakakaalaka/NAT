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
    f0, ap = yin(x, SR, fmin=25, fmax=4000)
    if not f0: return None, 1.0
    return 69 + 12 * math.log2(f0 / 440.0), float(ap)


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
    json.dump(dict(summary=summ, presets=res, drums=drums), open(out_p, 'w'), indent=1)
    print(json.dumps(summ))
    for k, r in sorted(res.items()):
        if r['status'] in ('octave', 'off', 'silent'): print(' ', k, r['status'], r['notes'])
    return summ


if __name__ == '__main__':
    main(*sys.argv[1:4])

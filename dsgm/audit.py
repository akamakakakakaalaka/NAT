"""Listen-through audit of a built GM/GS soundfont: what a player would hear as "off" beyond tuning (verify.py).

melodic presets   - timbre: the classifier's posterior for the preset's own program from C2 / C4 / C6 renders (the
                    same features the reference soundfonts were described with), its rank, the family's share
                  - sustain: a C4 (bass family: C3) held 3 s, level 2.3-2.8 s after the onset re the peak; a program
                    whose GM sound holds a note (organ, strings, ensemble, brass, reed, pipe, lead, pad) should not die
drum keys         - role: the drum-role network's probability of the key's GM role (kick on 35/36, snare on 38/40...)
                  - level: RMS of the first 0.3 s re the kit's kick / snare / closed hat
                  - length: time from the peak to -30 dB; pitch (toms) from YIN
usage: audit.py <font.sf2> <classifier.joblib> <out.json> [--kits 0,8,...]
       audit.py reference <out.json> <audit.json> [<audit.json> ...]"""
import sys, os, json, tempfile, shutil
import numpy as np
import mido
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf'))
import reffeat, timbre, gm

SR = reffeat.SR
HOLD_FAM = {2, 5, 6, 7, 8, 9, 10, 11}
HOLD_S, HOLD_GAP = 3.0, 1.5
DRUM_S = reffeat.DRUM_S
BALANCE_KEYS = (36, 38, 42)


def _midi(events, path, tpq=480, bpm=60):
    mf = mido.MidiFile(ticks_per_beat=tpq); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(bpm))); last = 0
    for tm, _, msg in sorted(events, key=lambda e: (e[0], e[1])):
        tick = int(round(tm * tpq * bpm / 60)); tr.append(msg.copy(time=tick - last)); last = tick
    mf.save(path)


def hold_render(sf, slots, work):
    """{(bank, prog): {late: dB at 2.3-2.8 s, early: at 0.7 s, mid: at 1.4 s} re peak} for a held note"""
    ev = []; plan = []; t = 0.0
    for b, p in slots:
        note = 48 if gm.family(p) == 4 else 60
        ev += [(t, 0, mido.Message('control_change', channel=0, control=120, value=0)),
               (t, 1, mido.Message('control_change', channel=0, control=0, value=b)),
               (t, 2, mido.Message('program_change', channel=0, program=p)),
               (t + 0.05, 3, mido.Message('note_on', channel=0, note=note, velocity=100)),
               (t + 0.05 + HOLD_S, 4, mido.Message('note_off', channel=0, note=note, velocity=0))]
        plan.append((b, p, t + 0.05)); t += 0.05 + HOLD_S + HOLD_GAP
    ev.append((t + 0.5, 5, mido.Message('control_change', channel=0, control=121, value=0)))
    mid = os.path.join(work, 'h.mid'); wav = os.path.join(work, 'h.wav'); _midi(ev, mid)
    a = reffeat.render(sf, mid, wav); out = {}
    for b, p, t0 in plan:
        seg = a[int(t0 * SR):int((t0 + HOLD_S) * SR)].astype(float)
        if len(seg) < SR or np.abs(seg).max() < 30: out[(b, p)] = None; continue
        env = np.sqrt(np.convolve(seg ** 2, np.ones(640) / 640, 'same')) + 1e-6
        at = lambda t0, t1: float(max(-120.0, 20 * np.log10(env[int(t0 * SR):int(t1 * SR)].mean() / env.max())))
        out[(b, p)] = dict(late=at(2.3, 2.8), early=at(0.65, 0.75), mid=at(1.35, 1.45))
    return out


def drum_midi(kits, path):
    """every key of every kit, one at a time. Unlike timbre.midi_for, the all-sound-off before a key comes 20 ms
    after the previous key's note-off: FluidSynth ignores one sent on the note-off's own tick ahead of it, and a
    looped or long key then rings into the next key's window."""
    ev = []; plan = []; t = 0.0
    for prog in kits:
        for note in range(27, 88):
            plan.append(('drum', 128, prog, note, t))
            ev += [(t, 0, mido.Message('control_change', channel=9, control=120, value=0)),
                   (t, 2, mido.Message('program_change', channel=9, program=prog)),
                   (t + 0.05, 3, mido.Message('note_on', channel=9, note=note, velocity=100)),
                   (t + 0.05 + DRUM_S, 4, mido.Message('note_off', channel=9, note=note, velocity=0))]
            t += 0.05 + DRUM_S + 0.02
    ev.append((t + 1.0, 5, mido.Message('control_change', channel=9, control=121, value=0)))
    _midi(ev, path)
    return plan


def drum_render(sf, kits, work):
    """{(kit, key): dict(v, f0, rms, length)}"""
    out = {}
    for i in range(0, len(kits), 6):
        mid = os.path.join(work, 'd.mid'); wav = os.path.join(work, 'd.wav')
        plan = drum_midi(kits[i:i + 6], mid); a = reffeat.render(sf, mid, wav)
        for kind, b, p, n, t in plan:
            s = int((t + 0.05) * SR); seg = a[s:s + int(DRUM_S * SR)].astype(float)
            v, inf = timbre.features(seg)
            if v is None: out[(p, n)] = None; continue
            env = np.sqrt(np.convolve(seg ** 2, np.ones(160) / 160, 'same')) + 1e-6; pk = int(env.argmax())
            below = np.nonzero(env[pk:] < env[pk] * 10 ** (-30 / 20))[0]
            rms = float(20 * np.log10(np.sqrt(np.mean(seg[:int(0.3 * SR)] ** 2)) / 32768 + 1e-9))
            out[(p, n)] = dict(v=v, f0=inf['f0'], rms=rms, length=float((below[0] if len(below) else len(env) - pk) / SR),
                               peak=float(20 * np.log10(env[pk] / 32768 + 1e-9)))
    return out


def melodic(sf, slots, Cl, work, hold=True):
    F = timbre.analyse(sf, slots, [], work)
    H = hold_render(sf, [s for s in slots if s[1] < 112], work) if hold else {}
    res = {}
    for b, p in slots:
        feats = {n: (F.get(f'mel:{b}:{p}:{n}') or {}).get('v') for n in (36, 60, 84)}
        lp = Cl.programs(feats)
        if lp is None: res[(b, p)] = dict(silent=True); continue
        pr = np.exp(lp - lp.max()); pr /= pr.sum(); f = gm.family(p)
        res[(b, p)] = dict(post=round(float(pr[p]), 4), rank=int((pr > pr[p]).sum()), fam=round(float(pr[8 * f:8 * f + 8].sum()), 3),
                           top=int(pr.argmax()))
        h = H.get((b, p))
        if h:
            res[(b, p)].update(hold_early=round(h['early'], 1), hold_mid=round(h['mid'], 1))
            if gm.family(p) in HOLD_FAM or gm.family(p) == 4: res[(b, p)]['hold'] = round(h['late'], 1)
        if 'hold' not in res[(b, p)]: res[(b, p)]['hold'] = None
    return res


def drums(sf, kits, Cl, work):
    D = drum_render(sf, kits, work); res = {}
    for K in kits:
        base = [D[(K, k)]['rms'] for k in BALANCE_KEYS if D.get((K, k))]
        ref = float(np.mean(base)) if base else None
        bpk = [D[(K, k)]['peak'] for k in BALANCE_KEYS if D.get((K, k))]
        refp = float(np.mean(bpk)) if bpk else None
        for key in range(27, 88):
            d = D.get((K, key))
            if d is None: res[(K, key)] = dict(silent=True); continue
            r, _ = Cl.drum_hit(d['v']); want = gm.ROLE[key]
            top = max(r, key=r.get)
            res[(K, key)] = dict(role=want, p_role=round(float(r.get(want, 0.0)), 3), top=top, p_top=round(float(r[top]), 3),
                                 level=None if ref is None else round(d['rms'] - ref, 1), length=round(d['length'], 2),
                                 peak=None if refp is None else round(d['peak'] - refp, 1),
                                 f0=None if d['f0'] is None else round(d['f0'], 1))
    return res


def main(sf, model_p, out_p, kits=None):
    import sf2, classify
    Cl = classify.Classifier(model_p)
    P = sf2.Reader(sf).presets()
    slots = sorted({(b, p) for n, b, p in P if b != 128})
    kl = sorted({p for n, b, p in P if b == 128})
    if kits is not None: kl = [k for k in kl if k in kits]
    w = tempfile.mkdtemp()
    try:
        M = melodic(sf, slots, Cl, w); Dr = drums(sf, kl, Cl, w)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    json.dump(dict(melodic={f'{b}:{p}': v for (b, p), v in M.items()}, drums={f'{K}:{k}': v for (K, k), v in Dr.items()}),
              open(out_p, 'w'), indent=0)
    print('wrote', out_p, len(M), 'presets', len(Dr), 'drum keys')


def reference(out_p, *audits):
    """GM expectations from audits of well-balanced GM soundfonts: held-note level per program (the best of them),
    per drum key (kit 0) the mean level re kick / snare / closed hat, mean length and the tom pitches"""
    A = [json.load(open(p)) for p in audits]
    hold = {}
    for p in range(128):
        hs = [a['melodic'].get(f'0:{p}', {}).get('hold') for a in A]; hs = [h for h in hs if h is not None]
        if hs: hold[str(p)] = max(hs)
    dr = {}
    for key in range(27, 88):
        ds = [a['drums'].get(f'0:{key}') for a in A]; ds = [d for d in ds if d and not d.get('silent')]
        if not ds: continue
        lv = [d['level'] for d in ds if d.get('level') is not None]
        dr[str(key)] = dict(level=round(float(np.mean(lv)), 1) if lv else None, length=round(float(np.mean([d['length'] for d in ds])), 3),
                            f0=[d.get('f0') for d in ds])
    json.dump(dict(hold=hold, drums=dr, sources=[os.path.basename(p) for p in audits]), open(out_p, 'w'), indent=0)
    return dict(hold=hold, drums=dr)


def eval_presets(presets, Cl, work, sf2mod, hold=True):
    """melodic presets (any banks) -> {(bank, prog): audit + pitch status (verify)}"""
    import verify
    mel = [p for p in presets if p.bank != 128]
    if not mel: return {}
    tmp = os.path.join(work, 'ev.sf2'); sf2mod.write(tmp, mel, 'eval')
    slots = sorted({(p.bank, p.program) for p in mel})
    M = melodic(tmp, slots, Cl, work, hold)
    mid = os.path.join(work, 'ev.mid'); wav = os.path.join(work, 'ev.wav')
    plan = verify.plan_midi(slots, [], mid); a = reffeat.render(tmp, mid, wav)
    res, _, _ = verify.evaluate(a, plan)
    for r in res.values(): M.setdefault((r['bank'], r['program']), {})['pitch'] = r['status']
    return M


if __name__ == '__main__':
    if sys.argv[1] == 'reference': reference(sys.argv[2], *sys.argv[3:]); sys.exit()
    a = sys.argv[1:]; kits = None
    if '--kits' in a: i = a.index('--kits'); kits = [int(x) for x in a[i + 1].split(',')]; del a[i:i + 2]
    main(*a[:3], kits=kits)

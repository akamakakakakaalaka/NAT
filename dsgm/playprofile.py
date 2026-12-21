"""How a GM soundfont plays, the way a listener hears it: every bank-0 program and the Standard kit, rendered in stereo
with FluidSynth, and per note the level, attack, how the held note sustains, how long it rings after note-off, the
stereo position, the brightness, the tuning and the velocity response.
Comparing these with good GM soundfonts (and DS-sourced ones) shows what makes a font sound wrong in a song, which a
timbre classifier does not: notes that stop dead or smear, presets far left or right, instruments that are dull,
buzzy, too loud for their part, or that do not answer velocity.
usage: playprofile.py <font.sf2> <out.json> [--programs 0-127]
       playprofile.py compare <ours.json> <ref.json>... [--top N]
       playprofile.py scan <profile.json> <ref_profile.json>
       playprofile.py reference <out.json> <gm profile.json>... --ds <ds profile.json>..."""
import sys, os, json, math, subprocess, tempfile, wave, shutil
import numpy as np, mido
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf')); sys.path.insert(0, os.path.join(HERE, '..', 'port', 'gun_arr'))
from audition import yin

SR = 44100
KEYS = (36, 48, 60, 72, 84)
HOLD, TAIL = 1.5, 1.5
FR = 441                                                       # 10 ms envelope frames
DRUM_KEYS = range(27, 88)
DRUM_S = 1.2


def notes_plan(slots):
    """[(chan, bank, prog, key, vel, t)]: per (bank, program) its test keys at velocity 100, then C4 at 50 and 127"""
    plan = []; t = 0.0
    for b, p in slots:
        for k, v in [(k, 100) for k in KEYS] + [(60, 50), (60, 127)]:
            plan.append((0, b, p, k, v, t)); t += 0.05 + HOLD + TAIL + 0.05
    return plan, t


def drums_plan(kit, t0):
    plan = []; t = t0
    for k in DRUM_KEYS:
        plan.append((9, 0, kit, k, 100, t)); t += 0.05 + DRUM_S + 0.05
    return plan, t


def write_midi(plan, path, hold):
    ev = []
    for ch, b, p, k, v, t in plan:
        ev += [(t, 0, mido.Message('control_change', channel=ch, control=120, value=0)),
               (t + 0.001, 1, mido.Message('control_change', channel=ch, control=121, value=0)),
               (t + 0.002, 2, mido.Message('control_change', channel=ch, control=0, value=b)),
               (t + 0.003, 3, mido.Message('program_change', channel=ch, program=p)),
               (t + 0.05, 4, mido.Message('note_on', channel=ch, note=k, velocity=v)),
               (t + 0.05 + (hold if ch != 9 else 0.1), 5, mido.Message('note_off', channel=ch, note=k, velocity=0))]
    mf = mido.MidiFile(ticks_per_beat=960); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(60)))
    last = 0
    for tm, _, msg in sorted(ev, key=lambda e: (e[0], e[1])):
        tick = int(round(tm * 960)); tr.append(msg.copy(time=tick - last)); last = tick
    mf.save(path)


def render(sf, mid, wav):
    subprocess.run(['fluidsynth', '-ni', '-q', '-R', '0', '-C', '0', '-g', '0.5', '-r', str(SR), '-F', wav,
                    '-o', 'synth.polyphony=256', sf, mid], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    w = wave.open(wav); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(float)
    return a


def db(x): return 20 * math.log10(max(float(x), 1e-6))


def env_of(m):
    n = len(m) // FR
    return np.sqrt((m[:n * FR].reshape(n, FR) ** 2).mean(1))


def note_feats(seg, key, hold):
    """seg: stereo from note-on"""
    L, R = seg[:, 0], seg[:, 1]; m = (L + R) / 2
    e = env_of(m);
    if len(e) < 10 or e.max() < 3: return None
    pk = float(e.max()); ipk = int(e.argmax()); fl = int(hold * 100)
    d = dict(level=round(db(np.sqrt((m[:int(0.5 * SR)] ** 2).mean())), 2), peak=round(db(pk), 2))
    d['attack'] = round(int(np.argmax(e >= 0.7 * pk)) / 100, 3)
    for tt in (0.3, 0.7, 1.4):
        i = int(tt * 100); d[f'at{tt}'] = round(db(e[i] / pk), 1) if i < len(e) else None
    off = db(e[min(fl, len(e) - 1)] / pk); d['at_off'] = round(off, 1)
    tail = e[fl:]
    if off > -40 and len(tail) > 5:
        ref = e[fl]; below = np.nonzero(tail < ref * 10 ** (-30 / 20))[0]
        d['release'] = round(float(below[0]) / 100, 2) if len(below) else round(len(tail) / 100, 2)
    else: d['release'] = None
    s = slice(0, int(min(1.0, hold) * SR)); el, er = (L[s] ** 2).sum(), (R[s] ** 2).sum()
    d['pan'] = round(10 * math.log10((el + 1e-9) / (er + 1e-9)), 1)
    x = m[ipk * FR: ipk * FR + 8192]
    if len(x) == 8192:
        S = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2; f = np.fft.rfftfreq(len(x), 1 / SR)
        c = float((S * f).sum() / (S.sum() + 1e-9)); f0 = 440 * 2 ** ((key - 69) / 12)
        d['bright'] = round(math.log2(max(c, 1) / f0), 2)
        hf = float(S[f > 8000].sum() / (S.sum() + 1e-9)); d['hf'] = round(10 * math.log10(hf + 1e-9), 1)
        y = m[int(0.15 * SR): int(0.15 * SR) + 4096]
        if len(y) == 4096 and np.abs(y).max() > 30:
            f0m, ap = yin(y, SR, fmin=25, fmax=4000)
            if f0m and ap < 0.3:
                err = (69 + 12 * math.log2(f0m / 440) - key) * 100; err -= 1200 * round(err / 1200)
                d['cents'] = round(err); d['ap'] = round(float(ap), 3)
    # onset click: the largest jump between samples in the first 5 ms against the note's peak sample
    o = m[:int(0.005 * SR)]
    if len(o) > 2: d['click'] = round(db(np.abs(np.diff(o)).max() / (np.abs(m).max() + 1e-9)), 1)
    return d


def slot_key(b, p): return str(p) if b == 0 else f'{b}:{p}'


def profile(sf, slots=None, kits=(0,)):
    """slots: [(bank, prog)] (default: bank 0, every program) -> {'melodic': {slot: {key:vel: feats}}, 'drums': {kit:key: feats}}"""
    slots = slots if slots is not None else [(0, p) for p in range(128)]
    w = tempfile.mkdtemp()
    try:
        plan, t = notes_plan(slots); dp = []
        for K in kits:
            pl, t = drums_plan(K, t); dp += pl
        write_midi(plan + dp, os.path.join(w, 'p.mid'), HOLD)
        a = render(sf, os.path.join(w, 'p.mid'), os.path.join(w, 'p.wav'))
    finally: shutil.rmtree(w, ignore_errors=True)
    out = {'melodic': {}, 'drums': {}}
    for ch, b, p, k, v, t0 in plan:
        s = int((t0 + 0.05) * SR); seg = a[s:s + int((HOLD + TAIL) * SR)]
        out['melodic'].setdefault(slot_key(b, p), {})[f'{k}:{v}'] = note_feats(seg, k, HOLD)
    for ch, b, K, k, v, t0 in dp:
        s = int((t0 + 0.05) * SR); seg = a[s:s + int(DRUM_S * SR)]
        f = note_feats(seg, 60, 0.1)
        if f:
            e = env_of((seg[:, 0] + seg[:, 1]) / 2); pk = e.max(); below = np.nonzero(e[int(e.argmax()):] < pk * 10 ** (-30 / 20))[0]
            f['length'] = round(float(below[0]) / 100, 2) if len(below) else DRUM_S
        out['drums'][f'{K}:{k}'] = f
    return out


# ---------------------------------------------------------------- reference table
def reference(out_p, gm_paths, ds_paths):
    """per program the 10/50/90th percentiles of every feature over the reference fonts (levels relative to each
    font's median), and per drum key the median pan (GM fonts: their GS pan positions), length and peak level"""
    fonts = [(p, json.load(open(p))) for p in gm_paths + ds_paths]
    S = [(p, summarise(P)) for p, P in fonts]
    for _, s_ in S:
        for f in ('level', 'peak'):
            m = np.median([d[f] for d in s_.values() if d.get(f) is not None])
            for d in s_.values():
                if d.get(f) is not None: d[f] -= m
    mel = {}
    for p in map(str, range(128)):
        mel[p] = {}
        for f in FEATS + ('at_off',):
            v = [s_[p][f] for _, s_ in S if p in s_ and s_[p].get(f) is not None]
            if len(v) >= 3: mel[p][f] = [round(float(x), 3) for x in np.percentile(v, [10, 50, 90])] + [len(v)]
    drums = {}
    for k in DRUM_KEYS:
        rows = [P['drums'].get(f'0:{k}') for _, P in fonts]
        gmrows = [P['drums'].get(f'0:{k}') for p, P in fonts if p in gm_paths]
        rows = [r for r in rows if r]; gmrows = [r for r in gmrows if r]
        if len(rows) < 3: continue
        meds = {}
        for _, P in fonts:
            pk = [d['peak'] for d in P['drums'].values() if d]
            if pk: meds[id(P)] = float(np.median(pk))
        rel = [P['drums'][f'0:{k}']['peak'] - meds[id(P)] for _, P in fonts if P['drums'].get(f'0:{k}')]
        drums[str(k)] = dict(pan=round(float(np.median([r['pan'] for r in gmrows])), 1) if gmrows else 0.0,
                             length=round(float(np.median([r['length'] for r in rows])), 3),
                             length_lo=round(float(np.percentile([r['length'] for r in rows], 25)), 3),
                             peak=round(float(np.median(rel)), 1), n=len(rows))
    json.dump(dict(melodic=mel, drums=drums), open(out_p, 'w'), indent=0)
    print('wrote', out_p)


# ---------------------------------------------------------------- scan
def scan(P, R):
    """what still plays unlike the references: {issue: [(slot or kit:key, detail)]}"""
    import gm
    out = {}
    def add(k, slot, x): out.setdefault(k, []).append((slot, x))
    S = summarise(P); Rm = R['melodic']
    lv = [d['level'] for d in S.values() if d.get('level') is not None]; mid = float(np.median(lv)) if lv else 0
    for slot, d in S.items():
        p = slot.split(':')[-1]; r = Rm.get(p, {}); nd = P['melodic'][slot]
        rows = [n for k, n in nd.items() if n and k.endswith(':100')]
        med = lambda f: float(np.median([n[f] for n in rows if n.get(f) is not None])) if any(n.get(f) is not None for n in rows) else None
        if d.get('pan') is not None and abs(d['pan']) > 1.5: add('pan', slot, d['pan'])
        rel = med('release')
        if rel is not None and 'release' in r:
            if rel > max(1.4 * r['release'][2], r['release'][1] + 0.15): add('release long', slot, (round(rel, 2), r['release'][:3]))
            if rel < max(0.05, 0.6 * r['release'][0]): add('release short', slot, (round(rel, 2), r['release'][:3]))
        att = med('attack')
        if att is not None and 'attack' in r and att > max(2 * r['attack'][2], r['attack'][2] + 0.06): add('attack slow', slot, (round(att, 2), r['attack'][:3]))
        for f, lim in (('at0.7', -20), ('at1.4', -35)):
            v = med(f)
            if v is not None and f in r and v <= -55 and r[f][0] > -60 and r[f][1] > lim: add('dies', slot, (f, v, r[f][:3])); break
        if d.get('span') is not None and 'span' in r and d['span'] > r['span'][2] + 5: add('span', slot, (d['span'], r['span'][:3]))
        if d.get('level') is not None and 'level' in r and abs(d['level'] - mid - r['level'][1]) > 4:
            add('level', slot, (round(d['level'] - mid - r['level'][1], 1)))
    D = P.get('drums', {}); Rd = R['drums']
    for K in sorted({k.split(':')[0] for k in D}, key=int):
        pk = [d['peak'] for k, d in D.items() if d and k.split(':')[0] == K]
        if not pk: continue
        m = float(np.median(pk))
        for k in DRUM_KEYS:
            d = D.get(f'{K}:{k}'); r = Rd.get(str(k))
            if not r: continue
            if not d: add('drum silent', f'{K}:{k}', gm.DRUMS[k]); continue
            if abs(d['pan'] - r['pan']) > 4: add('drum pan', f'{K}:{k}', (gm.DRUMS[k], d['pan'], r['pan']))
            if d['length'] < min(r['length_lo'], r['length']) / 2.5 and r['length'] > 0.12: add('drum short', f'{K}:{k}', (gm.DRUMS[k], d['length'], r['length']))
            if d['length'] > max(3 * r['length'], r['length'] + 0.5): add('drum long', f'{K}:{k}', (gm.DRUMS[k], d['length'], r['length']))
            if d['peak'] - m - r['peak'] < -8: add('drum quiet', f'{K}:{k}', (gm.DRUMS[k], round(d['peak'] - m - r['peak'], 1)))
            if d['peak'] - m - r['peak'] > 8: add('drum loud', f'{K}:{k}', (gm.DRUMS[k], round(d['peak'] - m - r['peak'], 1)))
    return out


# ---------------------------------------------------------------- compare
FEATS = ('level', 'peak', 'attack', 'at0.7', 'at1.4', 'release', 'pan', 'bright', 'hf', 'velo', 'cents', 'span')


def summarise(P):
    """per program: one value per feature (C4 at velocity 100 unless noted)"""
    out = {}
    for p, nd in P['melodic'].items():
        c4 = nd.get('60:100')
        if not c4: continue
        d = {k: c4.get(k) for k in ('level', 'peak', 'attack', 'at0.7', 'at1.4', 'release', 'pan', 'bright', 'hf', 'cents')}
        lo, hi = nd.get('60:50'), nd.get('60:127')
        d['velo'] = round(hi['level'] - lo['level'], 1) if lo and hi else None          # dB from velocity 50 to 127
        lv = [nd[f'{k}:100']['level'] for k in KEYS if nd.get(f'{k}:100')]
        d['span'] = round(max(lv) - min(lv), 1) if len(lv) >= 3 else None              # level change across 5 octaves
        d['cents_all'] = [nd[f'{k}:100'].get('cents') for k in KEYS if nd.get(f'{k}:100')]
        out[p] = d
    return out


def compare(ours_p, refs_p, top=40):
    import gm
    O = summarise(json.load(open(ours_p))); Rs = [summarise(json.load(open(r))) for r in refs_p]
    # the levels of a font as a whole differ: compare each font's levels relative to its own median
    def centre(S):
        m = np.median([d['level'] for d in S.values() if d.get('level') is not None])
        for d in S.values():
            if d.get('level') is not None: d['level'] = round(d['level'] - m, 1)
    centre(O); [centre(S) for S in Rs]
    rows = []
    for p, d in sorted(O.items(), key=lambda x: int(x[0])):
        for f in FEATS:
            v = d.get(f); r = [S[p][f] for S in Rs if p in S and S[p].get(f) is not None]
            if v is None or len(r) < 3: continue
            lo, med, hi = np.percentile(r, [10, 50, 90])
            spread = max(hi - lo, {'level': 3, 'peak': 3, 'attack': 0.02, 'at0.7': 3, 'at1.4': 3, 'release': 0.1, 'pan': 2,
                                   'bright': 0.5, 'hf': 6, 'velo': 3, 'cents': 10, 'span': 4}[f])
            z = 0.0 if lo <= v <= hi else (v - hi if v > hi else v - lo) / spread
            rows.append(dict(program=int(p), name=gm.GM[int(p)], feat=f, ours=v, ref_med=round(float(med), 2),
                             ref_lo=round(float(lo), 2), ref_hi=round(float(hi), 2), z=round(float(z), 2)))
    return rows


if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] == 'reference':
        i = a.index('--ds'); reference(a[1], a[2:i], a[i + 1:]); sys.exit()
    if a and a[0] == 'scan':
        for k, v in scan(json.load(open(a[1])), json.load(open(a[2]))).items():
            print(f'{k}: {len(v)}'); print('   ', v[:60])
        sys.exit()
    if a and a[0] == 'compare':
        top = 40
        if '--top' in a: i = a.index('--top'); top = int(a[i + 1]); del a[i:i + 2]
        rows = compare(a[1], a[2:], top)
        import collections
        by = collections.defaultdict(list)
        for r in rows: by[r['feat']].append(r)
        for f, rs in by.items():
            out = [r for r in rs if abs(r['z']) >= 1]
            print(f'{f}: {len(out)} of {len(rs)} programs outside the reference range')
            for r in sorted(out, key=lambda r: -abs(r['z']))[:top]:
                print(f"   {r['program']:3d} {r['name'][:22]:22s} ours {r['ours']:>7} ref {r['ref_lo']}..{r['ref_hi']} (med {r['ref_med']}) z {r['z']}")
    else:
        sf, out = a[0], a[1]
        slots = None; kits = (0,)
        if '--all' in a:                                 # every preset of the font: variations and every drum kit
            import sf2; pr = sf2.Reader(sf).presets()
            slots = sorted((b, p) for _, b, p in pr if b != 128); kits = sorted(p for _, b, p in pr if b == 128)
        P = profile(sf, slots, kits)
        json.dump(P, open(out, 'w'))
        print('wrote', out)

"""What a finished Konamfont must satisfy.
usage: check.py <work dir> <cast.json> <font.sf2> [parts: struct,loops,pitch,tune]
struct: every GM program, GS kit and SFX key is there, names are unique, no zone points outside its sample
loops:  every sample and its loop are the game's own: same wave, same loop length, same loop start
pitch:  every melodic preset plays the note asked for (verify.py, FluidSynth)
tune:   the same by the partials"""
import sys, os, json, collections, tempfile, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf'), os.path.join(HERE, '..', 'port', 'gun_arr')]
import sf2, gm


def zones(R):
    """[(name, bank, program, lo, hi, sample index, gens)]"""
    inv = {v: k for k, v in sf2.GEN.items()}; out = []; s16 = lambda v: v - 65536 if v > 32767 else v
    def walk(bag, gen, a, b):
        for z in range(a, b): yield {inv.get(g, g): ((v & 255, v >> 8) if g in (43, 44) else s16(v)) for g, v in gen[bag[z][0]:bag[z + 1][0]]}
    for i, h in enumerate(R.phdr[:-1]):
        for pz in walk(R.pbag, R.pgen, h[3], R.phdr[i + 1][3]):
            if 'instrument' not in pz: continue
            for iz in walk(R.ibag, R.igen, R.inst[pz['instrument']][1], R.inst[pz['instrument'] + 1][1]):
                if 'sampleID' in iz: out.append((R.nm(h[0]), h[2], h[1], *iz.get('keyRange', (0, 127)), iz['sampleID'], iz))
    return out


def struct(w, c, R, Z):
    bad = []; P = R.presets(); have = {(b, p) for _, b, p in P}
    bad += [f'program {p} missing' for p in range(128) if (0, p) not in have] + [f'kit {k} missing' for k in (0, 8, 16, 24, 25, 32, 40, 48, 56) if (128, k) not in have]
    bad += [f'name twice: {n}' for n, k in collections.Counter(n.lower() for n, b, _ in P if b != 128).items() if k > 1]; bad += [f'slot twice: {s}' for s, k in collections.Counter((b, p) for _, b, p in P).items() if k > 1]
    keys = collections.defaultdict(set)
    for n, b, p, lo, hi, s, g in Z:
        if b == 128: keys[p].update(range(lo, hi + 1))
        h = R.shdr[s]
        if g.get('sampleModes') and not h[1] <= h[3] < h[4] <= h[2]: bad.append(f'loop outside sample: {n}')
    bad += [f'kit {k} has no key {q}' for k in (0, 8, 16, 24, 25, 32, 40) for q in range(35, 82) if q not in keys[k]] + [f'SFX kit has no key {q}' for q in range(39, 85) if q not in keys[56]]
    return bad


def loops(w, c, R, Z):
    j = lambda f: json.load(open(os.path.join(w, f))); T = dict(k=j('table_k.json'), o=j('table_o.json')); N = {}; bad = []; n = lo = 0; by = collections.defaultdict(list)
    for z in Z: by[(z[1], z[2])].append(z)
    def one(r, z, what):
        nonlocal n, lo
        if r['dir'] not in N: N[r['dir']] = np.load(r['dir'] + '/samples.npz')
        x = N[r['dir']]['s%d' % r['s']].astype(np.float64); y, _, _, _, (ls, le) = R.sample_pcm(z[5]); y = y.astype(np.float64); m = min(len(x), len(y)); n += 1
        if np.corrcoef(x[:m], y[:m])[0, 1] < .999 and x[:m].std() > 0: bad.append(f'{what}: not the same wave')
        if (r['loop'] is not None) != bool(z[6].get('sampleModes')): bad.append(f'{what}: loop on/off differs'); return
        if r['loop'] is None: return
        lo += 1; L = len(x) - r['loop']
        if le - ls != L or (ls - r['loop']) % L or ls - r['loop'] > max(8, L): bad.append(f"{what}: loop {ls}+{le - ls}, the game's {r['loop']}+{L}")
        elif not np.allclose(y[le:le + 8], y[ls:ls + 8] if L >= 8 else np.resize(y[ls:le], 8), atol=2): bad.append(f'{what}: seam')
    for x in c['presets']:
        sp = (c.get('splits') or {}).get(f"{x['bank']}:{x['program']}")
        for z, (i, *_) in zip(sorted(by[(x['bank'], x['program'])], key=lambda z: z[3]), sp or [(x['idx'],)]): one(T[x['src']][i], z, f"{x['bank']}:{x['program']} {x['name']}")
    for K, k in c['kits'].items():
        if K == 'sfx': continue
        for z in by[(128, int(K))]:
            x = k['keys'].get(str(z[3]))
            if x and not (int(K) in (0, 8, 16, 24, 25, 32, 40, 48) and z[3] in (27, 28, 32, 34, 84)): one(T[x['src']][x['idx']], z, f'kit {K} key {z[3]}')
    print(n, 'zones compared with the games,', lo, 'of them looped'); return bad


def pitch(w, c, R, Z, path=None):
    import verify
    sys.path.insert(0, os.path.join(HERE, '..', 'dsgm')); import reffeat
    M = sorted({(b, p) for _, b, p in R.presets() if b != 128 and p < 112}); res = {}; wd = tempfile.mkdtemp()
    try:
        for i in range(0, len(M), 100):
            mid, wav = os.path.join(wd, 'c.mid'), os.path.join(wd, 'c.wav'); plan = verify.plan_midi(M[i:i + 100], [], mid); a = reffeat.render(path, mid, wav); r, _, _ = verify.evaluate(a, plan); res.update({(x['bank'], x['program']): x for x in r.values()})
    finally: shutil.rmtree(wd, ignore_errors=True)
    nm = {(b, p): n for n, b, p in R.presets()}; print(collections.Counter(x['status'] for x in res.values())); return [f"{b}:{p} {nm[(b, p)]}: {x}" for (b, p), x in sorted(res.items()) if x['status'] not in ('ok', 'unpitched')]


def tune(w, c, R, Z, path=None, keys=(48, 55, 60, 67)):
    """cents by which the partials of every played note are off the harmonics of the key pressed: independent of any search for a period"""
    import subprocess, wave, mido
    M = sorted({(b, p) for _, b, p in R.presets() if b != 128 and p < 112}); wd = tempfile.mkdtemp(); SR = 44100; bad = []; nm = {(b, p): n for n, b, p in R.presets()}; n = 0; worst = []
    try:
        m = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); m.tracks.append(t)
        for b, p in M:
            t += [mido.Message('control_change', control=0, value=b, time=0), mido.Message('program_change', program=p, time=48)]
            for k in keys: t += [mido.Message('note_on', note=k, velocity=100, time=48), mido.Message('note_off', note=k, time=720), mido.Message('control_change', control=120, time=96)]
        m.save(wd + '/t.mid'); subprocess.run(['fluidsynth', '-ni', '-R', '0', '-C', '0', '-g', '0.5', '-r', str(SR), '-F', wd + '/t.wav', path, wd + '/t.mid'], capture_output=True, check=True)
        v = wave.open(wd + '/t.wav'); x = np.frombuffer(v.readframes(v.getnframes()), np.int16).reshape(-1, 2).mean(1); T = 0.; cs = np.arange(-50, 51, 2)
        for s in M:
            T += .05; C = np.zeros(len(cs)); N = 0
            for k in keys:
                y = x[int((T + .15) * SR):int((T + .78) * SR)]; T += .9; f = 440 * 2 ** ((k - 69) / 12); S = np.abs(np.fft.rfft(y * np.hanning(len(y)), 1 << 17)); hz = SR / (1 << 17)
                if S.max() < 1e3: continue
                S = np.minimum(S / S.max(), 1.); N += 1
                for h in range(1, 11):
                    for i, d in enumerate(cs): C[i] += S[int(round(h * f * 2 ** (d / 1200) / hz))] ** .5
            if not N: continue
            i = int(C.argmax()); n += 1; gain = C[i] / max(1e-9, C[len(cs) // 2]); worst.append(abs(int(cs[i])))
            if abs(cs[i]) >= 16 and gain > 1.25: bad.append(f'{s[0]}:{s[1]} {nm[s]}: {cs[i]:+d} cents (partials line up {gain:.1f} times better there)')
    finally: shutil.rmtree(wd, ignore_errors=True)
    print(n, 'presets; off by', ', '.join(f'>= {a} cents: {sum(q >= a for q in worst)}' for a in (6, 12, 20, 30))); return bad


if __name__ == '__main__':
    w, cp, sf = sys.argv[1:4]; c = json.load(open(os.path.join(w, cp))); R = sf2.Reader(sf); Z = zones(R)
    for k in (sys.argv[4] if len(sys.argv) > 4 else 'struct,loops').split(','):
        b = pitch(w, c, R, Z, sf) if k == 'pitch' else tune(w, c, R, Z, sf) if k == 'tune' else dict(struct=struct, loops=loops)[k](w, c, R, Z); print(k, 'ok' if not b else f'{len(b)} problems'); print('\n'.join(map(str, b[:60])))

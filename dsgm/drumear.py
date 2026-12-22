"""A judge for single drum hits that can also say "this is not a drum". The drum-role network of classify.py has only ever
heard drums, so it names a drum for anything, a piano note included, and DS games often keep melodic instruments in the
drum-set format (one key, one sample). Here CLAP hears one hit (or one short note), and a linear classifier on top knows
every drum role from GM fonts and from DS samples that people have put on a drum key, and as counter-examples melodic
notes of the same fonts and of DS instruments that people have put on a melodic program.

  drumear.py refs <out.npz> <a/n> <gm.sf2>...                       hits and notes of the GM fonts (one share of the fonts)
  drumear.py ds   <out.npz> <a/n> <shortlist> <inst> <cls> <sets> <human>   labelled DS drum keys and melodic notes
  drumear.py train <model.joblib> <refs.npz>...                     cross-validated by font, then trained on everything
  drumear.py hear <out.npz> <a/n> <shortlist> <inst> <cls> <sets> <human> <ref_profile>   every percussion candidate
  drumear.py styles <out.npz> <a/n> <gm.sf2>...                     what sets Electronic and TR-808 kits apart from acoustic ones
  drumear.py verdicts <out.json> <model.joblib> <styles.npz> <hear.npz>...   what build.py reads (build/cast/drumear.json)
  drumear.py check <font.sf2> <model.joblib> <out.json>             every drum key of a finished font"""
import sys, os, json, subprocess, tempfile, shutil, wave, collections
import numpy as np
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'port', 'kceo_sf'),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'port', 'gun_arr')]
import mido, gm, sf2, ear
SR = ear.SR; SLOT = 2.0; KEYS = range(27, 88)
SPREAD = 5                  # one sample at this many pitches in a "drum set": a melodic instrument in the drum format


def render(sf, notes, work, gain=0.5):
    """notes: [(bank, program, key, seconds held)], bank 128 = a drum kit -> [mono float32 at SR, SLOT s each]"""
    m = mido.MidiFile(ticks_per_beat=480); t = mido.MidiTrack(); m.tracks.append(t); ev = []; was = {}
    for i, (b, q, k, hold) in enumerate(notes):
        T = i * SLOT + 0.2; ch = 9 if b == 128 else 0; ev.append((T - .15, 0, mido.Message('control_change', channel=ch, control=120)))
        if was.get(ch) != (b, q):
            if ch == 0: ev.append((T - .12, 1, mido.Message('control_change', channel=0, control=0, value=b)))
            ev.append((T - .1, 2, mido.Message('program_change', channel=ch, program=q))); was[ch] = (b, q)
        ev += [(T, 5, mido.Message('note_on', channel=ch, note=k, velocity=105)), (T + hold, 4, mido.Message('note_off', channel=ch, note=k))]
    ev.append((len(notes) * SLOT + .5, 9, mido.Message('control_change', control=1, value=0))); ev.sort(key=lambda x: (x[0], x[1])); now = 0
    for s, _, msg in ev: tk = int(round(s * 960)); msg.time = tk - now; now = tk; t.append(msg)
    mid, wav = os.path.join(work, 'h.mid'), os.path.join(work, 'h.wav'); m.save(mid)
    subprocess.run(['fluidsynth', '-ni', '-R', '0', '-C', '0', '-g', str(gain), '-r', str(SR), '-F', wav, sf, mid], capture_output=True, check=True)
    w = wave.open(wav); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).mean(1).astype(np.float32) / 32768
    n = int(SLOT * SR); x = np.pad(x, (0, max(0, n * len(notes) + SR - len(x))))
    return [x[int((i * SLOT + .19) * SR): int((i * SLOT + .19) * SR) + int((SLOT - .25) * SR)] for i in range(len(notes))]


def _embed(C, clips):
    """(embeddings, which clips sound at all)"""
    ok = np.array([np.abs(c).max() > 1e-3 for c in clips]); E = np.zeros((len(clips), 512), np.float32)
    if ok.any(): E[ok] = C.audio([c for c, o in zip(clips, ok) if o])
    return E, ok


def refs(out, shard, *fonts):
    a, n = map(int, shard.split('/')); C = ear.Clap(1); X = []; Y = []; F = []; w = tempfile.mkdtemp()
    try:
        for i, f in enumerate(fonts):
            if i % n != a: continue
            r = np.random.default_rng(i); N = [(128, 0, k, .1) for k in KEYS] + [(0, p, int(k), .25) for p in range(112) for k in (r.integers(48, 72), r.integers(72, 100))]
            E, ok = _embed(C, render(f, N, w)); X.append(E[ok]); Y += [gm.ROLE[k] if b == 128 else f'mel{p // 8}' for (b, p, k, _), o in zip(N, ok) if o]; F += [os.path.basename(f)] * int(ok.sum())
            print(os.path.basename(f), int(ok.sum()), 'of', len(N), flush=True)
    finally: shutil.rmtree(w, ignore_errors=True)
    np.savez(out, E=np.concatenate(X), y=np.array(Y), font=np.array(F))


STYLE_KITS = {0: 'acoustic', 8: 'acoustic', 32: 'acoustic', 40: 'acoustic', 24: 'electronic', 25: 'tr808'}
STYLE_KEYS = (35, 36, 37, 38, 39, 40, 42, 46, 45, 48, 49, 51, 56, 62, 63, 64, 70, 75)


def styles(out, shard, *fonts):
    """the keys that set an Electronic or TR-808 kit apart from an acoustic one, of the fonts that have such kits"""
    a, n = map(int, shard.split('/')); C = ear.Clap(1); X = []; Y = []; R = []; F = []; w = tempfile.mkdtemp()
    try:
        for i, f in enumerate(fonts):
            if i % n != a: continue
            N = [(128, K, k, .1) for K in STYLE_KITS for k in STYLE_KEYS]; x = render(f, N, w); m = len(STYLE_KEYS); keep = []
            for j, c in enumerate(x):                                  # a font without the kit answers with its Standard kit
                if N[j][1] not in (24, 25) or max(np.abs(c - x[j % m + m * q]).max() for q in range(len(STYLE_KITS)) if list(STYLE_KITS)[q] == 0) > .02: keep.append(j)
            E, ok = _embed(C, [x[j] for j in keep]); X.append(E[ok]); keep = [j for j, o in zip(keep, ok) if o]
            Y += [STYLE_KITS[N[j][1]] for j in keep]; R += [gm.ROLE[N[j][2]] for j in keep]; F += [os.path.basename(f)] * len(keep); print(os.path.basename(f), collections.Counter(STYLE_KITS[N[j][1]] for j in keep), flush=True)
    finally: shutil.rmtree(w, ignore_errors=True)
    np.savez(out, E=np.concatenate(X), y=np.array(Y), role=np.array(R), font=np.array(F))


def _games(sl_p, inst_dir, cls_dir):
    import build
    G = []
    for e in json.load(open(sl_p)):
        g = build.load_game(e, inst_dir, cls_dir)
        if g: G.append(dict(entry=e, slug=g[0], I=g[1], C=g[2], w=1.0))
    return G


def spread(r):
    """{sample: at how many different pitches a drum-format record plays it}"""
    by = collections.defaultdict(set)
    for z in r.get('zones') or []:
        if z.get('src'): by[tuple(z['src'])].add(z['key'] - (z['ds_root'] if z.get('ds_root') is not None else z['key']))
    return {s: len(v) for s, v in by.items()}


def _sound(c):
    """identity of the sound of a drum key: game, sample, pitch"""
    r = c['r']; z = next((z for z in r.get('zones') or [] if z['key'] == c['key']), {})
    return (c['g'], r.get('sdat'), tuple(z.get('src') or (r['bank'], r['prg'], c['key'])), c['key'] - (z.get('ds_root') if z.get('ds_root') is not None else c['key']))


def _hits(mk, G, cs, work, C, prof=None):
    """drum candidates [(candidate, GM key)] placed on that key -> (embeddings, sounding)"""
    import build
    ps = []; zs = collections.defaultdict(list); N = []
    for i, (c, key) in enumerate(cs):
        try: z = mk.drum_zones(G[c['g']]['slug'], c['r'], c['key'], key, prof, direct=key in build.TOM)
        except Exception: z = []
        for zn in z:                                                  # moved to a key of its own, at the same pitch
            to = 27 + i % 61; zn.gens.pop('exclusiveClass', None)
            if zn.gens.get('scaleTuning', 100) != 0: zn.gens['overridingRootKey'] = zn.gens.get('overridingRootKey', zn.sample.root) + to - key
            zn.keylo = zn.keyhi = to; zs[i // 61].append(zn)
        N.append((128, i // 61, 27 + i % 61, .1))
    for q, z in sorted(zs.items()): ps.append(sf2.Preset('k%d' % q, 128, q, [(sf2.Instrument('k%d' % q, z), 0, 127, {})]))
    build.normalise_samples(ps); f = os.path.join(work, 'd.sf2'); sf2.write(f, ps, 'd'); return _embed(C, render(f, N, work))


def ds(out, shard, sl_p, inst_dir, cls_dir, sets_dir, human_p, prof_p, per=2600):
    """DS samples with a human label: drum keys, and melodic instruments as short notes"""
    import build
    a, n = map(int, shard.split('/')); G = _games(sl_p, inst_dir, cls_dir); HU = json.load(open(human_p)); RP = json.load(open(prof_p)); C = ear.Clap(1); mk = build.Maker(build.Sources(sets_dir), inst_dir)
    seen = set(); D = []; r = np.random.default_rng(5)
    for c in build.drum_candidates(G, HU):
        if not c['human']: continue
        h = (HU[G[c['g']]['slug']][str(c['id'])]['drum'])[str(c['key'])]; role = max(h, key=h.get)
        if h[role] / sum(h.values()) < 0.7 or _sound(c) in seen: continue
        seen.add(_sound(c)); D.append((c, role, next(k for k, v in gm.ROLE.items() if v == role)))
    M = []; seen = set()
    for g, x in enumerate(G):
        for iid, i in x['I'].items():
            h = ((HU.get(x['slug'], {}).get(str(iid), {}) or {}).get('mel') or {}); src = tuple(map(str, sorted({tuple(z.get('src') or ()) for z in i.get('zones') or []})))
            if i['kind'] == 'drum' or not h or (g, src) in seen: continue
            p = max(h, key=h.get)
            if int(p) < 112 and h[p] / sum(h.values()) >= .7: seen.add((g, src)); M.append((g, i, int(p)))
    M = [M[k] for k in r.permutation(len(M))[:int(per)]]; D = D[a::n]; M = M[a::n]; X = []; Y = []; F = []; w = tempfile.mkdtemp(); print(len(D), 'drum hits', len(M), 'melodic notes', flush=True)
    try:
        for x in range(0, len(D), 244):
            E, ok = _hits(mk, G, [(c, k) for c, _, k in D[x:x + 244]], w, C, RP); X.append(E[ok]); Y += [q for (_, q, _), o in zip(D[x:x + 244], ok) if o]; F += ['ds:' + G[c['g']]['slug'][:20] for (c, _, _), o in zip(D[x:x + 244], ok) if o]; print('drums', x, flush=True)
        for x in range(0, len(M), 120):
            ps = []; N = []; T = []
            for g, i, p in M[x:x + 120]:
                try: ins = mk.make(G[g]['slug'], i, 'x')
                except Exception: ins = None
                if ins is None: continue
                ps.append(sf2.Preset('x', 0, len(ps), [(ins, 0, 127, {})])); N.append((0, len(ps) - 1, int(r.integers(48, 97)), .25)); T.append((g, p))
            build.normalise_samples(ps); f = os.path.join(w, 'm.sf2'); sf2.write(f, ps, 'm'); E, ok = _embed(C, render(f, N, w)); X.append(E[ok]); Y += [f'mel{p // 8}' for (g, p), o in zip(T, ok) if o]; F += ['ds:' + G[g]['slug'][:20] for (g, p), o in zip(T, ok) if o]; print('notes', x, flush=True)
    finally: shutil.rmtree(w, ignore_errors=True)
    np.savez(out, E=np.concatenate(X), y=np.array(Y), font=np.array(F))


def _fit(E, y):
    import warnings
    from sklearn.linear_model import LogisticRegression
    warnings.filterwarnings('ignore', category=FutureWarning)
    return LogisticRegression(C=30.0, max_iter=400, class_weight='balanced').fit(E, y)


def train(out, *files):
    import joblib
    Z = [np.load(f) for f in files]; E = np.concatenate([z['E'] for z in Z]).astype(np.float64); y = np.concatenate([z['y'] for z in Z]); f = np.concatenate([z['font'] for z in Z])
    fonts = sorted(set(f)); fold = {n: i % 4 for i, n in enumerate(fonts)}; k = np.array([fold[n] for n in f]); mel = np.char.startswith(y, 'mel'); P = np.zeros(len(y)); top = np.empty(len(y), dtype='<U12')
    for i in range(4):
        m = _fit(E[k != i], y[k != i]); q = m.predict_proba(E[k == i]); c = list(m.classes_); P[k == i] = q[:, [j for j, n in enumerate(c) if n.startswith('mel')]].sum(1)
        top[k == i] = [c[j] for j in np.where([n.startswith('mel') for n in c], -1, q).argmax(1)]
    print(f'{len(y)} sounds of {len(fonts)} fonts and games. On fonts it has not heard: melodic notes called melodic {np.mean(P[mel] > .5):.3f}, drum hits called melodic {np.mean(P[~mel] > .5):.3f}, right drum role {np.mean(top[~mel] == y[~mel]):.3f}')
    print('per role (called melodic, right role, n):', {r: (round(float(np.mean(P[y == r] > .5)), 2), round(float(np.mean(top[y == r] == r)), 2), int((y == r).sum())) for r in sorted(set(y[~mel]))})
    joblib.dump(_fit(E, y), out)


def judge(model, E):
    """[(probability of being a melodic note, {drum role: probability among the drums})]"""
    q = model.predict_proba(E.astype(np.float64)); c = list(model.classes_); mel = np.array([n.startswith('mel') for n in c]); out = []
    for v in q: m = float(v[mel].sum()); out.append((m, {n: float(p) for n, p, k in zip(c, v, mel) if not k}))
    return out


def hear(out, shard, sl_p, inst_dir, cls_dir, sets_dir, human_p, prof_p, kits_p='', again_p='', least='0.3'):
    """every different sound of the drum sets that the timbre network gives a chance as percussion, heard once. With kits.json: instead
    every key, on the GM key it would get, of the whole drum sets a kit may be built around; with build.py's ..._drumfinalists.json
    (kits.json ''): the best sounds of every GM key, on that key"""
    import build
    a, n = map(int, shard.split('/')); G = _games(sl_p, inst_dir, cls_dir); HU = json.load(open(human_p)); RP = json.load(open(prof_p)); mk = build.Maker(build.Sources(sets_dir), inst_dir); seen = set(); J = []; sp = {}
    for c in build.drum_candidates(G, HU):
        k = (c['g'], c['id']); sp.setdefault(k, spread(c['r'])); s = _sound(c)
        if sp[k].get(s[2], 1) >= SPREAD and not c['human']: continue
        q = {r: p for r, p in c['role'].items() if r in PERC and p >= float(least)}
        if not q or s in seen: continue
        seen.add(s); role = max(q, key=q.get); J.append((c, next(k for k, v in gm.ROLE.items() if v == role), role))
    if kits_p:
        K = json.load(open(kits_p))['kits']; own = {(G[g]['slug'], i): [] for g, i in sp}; J = []; by = {(G[c['g']]['slug'], c['id'], c['key']): c for c in build.drum_candidates(G, HU)}
        for k in ('0', '8', '16', '24', '25', '32', '40', '48'):
            for r in sorted((r for r in K if r['slug'] in {q for q, _ in own}), key=lambda r: -r['sim'][k])[:14]:
                for key, dk in r['keys'].items():
                    c = by.get((r['slug'], r['id'], dk))
                    if c and (c['g'], c['id'], key) not in seen: seen.add((c['g'], c['id'], key)); J.append((c, int(key), key))
    if again_p:
        by = {(G[c['g']]['slug'], int(c['id']), c['key']): c for c in build.drum_candidates(G, HU)}; J = [(by[(g, i, dk)], key, str(key)) for g, i, dk, key in json.load(open(again_p)) if (g, i, dk) in by]
    print(len(J), 'hits to hear', flush=True); J = J[a::n]; C = ear.Clap(1); w = tempfile.mkdtemp(); X = []; ids = []
    try:
        for x in range(0, len(J), 244):
            E, ok = _hits(mk, G, [(c, key) for c, key, _ in J[x:x + 244]], w, C, RP); X.append(E[ok]); ids += [(G[c['g']]['slug'], c['id'], c['key'], role) for (c, _, role), o in zip(J[x:x + 244], ok) if o]
            print(x, 'of', len(J), flush=True); np.savez(out, E=np.concatenate(X), ids=np.array(json.dumps(ids))); mk.src.sdat.clear(); mk.src.bank.clear()      # one shortlist of decoded samples is a lot of memory
    finally: shutil.rmtree(w, ignore_errors=True)


def verdicts(out, model_p, styles_p, *files):
    """what the judge makes of every hit heard: {slug|instrument|key: {heard as: [melodic, {role: p among drums}, {kit style: p}]}}"""
    import joblib
    m = joblib.load(model_p); S = np.load(styles_p); R = sorted(set(gm.ROLE.values())); one = lambda r: np.array([[2.0 * (q == x) for q in R] for x in r])
    X = np.hstack([S['E'], one(S['role'])]); y = S['y']; fonts = sorted(set(S['font'])); k = np.array([fonts.index(f) % 4 for f in S['font']]); ok = np.zeros(len(y), bool)
    for i in range(4): ok[k == i] = _fit(X[k != i], y[k != i]).predict(X[k == i]) == y[k == i]
    print('kit style on fonts it has not heard:', {t: round(float(ok[y == t].mean()), 2) for t in sorted(set(y))}, '| snares only:', {t: round(float(ok[(y == t) & (S['role'] == 'snare')].mean()), 2) for t in sorted(set(y))})
    st = _fit(X, y); V = collections.defaultdict(dict)
    for f in files:
        z = np.load(f); ids = json.loads(str(z['ids'])); J = judge(m, z['E']); as_ = [r if not str(r).isdigit() else gm.ROLE[int(r)] for *_, r in ids]; Q = st.predict_proba(np.hstack([z['E'], one(as_)]))
        for (g, i, key, how), (p, r), q in zip(ids, J, Q): V[f'{g}|{i}|{key}'][str(how)] = [round(p, 3), {n: round(v / max(1e-9, 1 - p), 3) for n, v in r.items() if v / max(1e-9, 1 - p) >= .02}, {n: round(float(v), 3) for n, v in zip(st.classes_, q)}]
    json.dump(V, open(out, 'w')); print(len(V), 'drum keys judged,', sum(all(v[0] > .5 for v in d.values()) for d in V.values()), 'of them melodic')


def check(sf, model_p, out=None, kits=(0, 8, 16, 24, 25, 32, 40, 48)):
    """every drum key of a finished font: is it a drum, and the right one?"""
    import joblib
    m = joblib.load(model_p); N = [(128, K, k, .1) for K in kits for k in KEYS]; w = tempfile.mkdtemp(); C = ear.Clap(2)
    try: E, ok = _embed(C, render(sf, N, w))
    finally: shutil.rmtree(w, ignore_errors=True)
    R = {}
    for (_, K, k, _), o, (p, r) in zip(N, ok, judge(m, E)): R[f'{K}:{k}'] = dict(sounds=bool(o), melodic=round(p, 3), role=round(r.get(gm.ROLE[k], 0) / max(1e-9, 1 - p), 3), top=max(r, key=r.get))
    if out: json.dump(R, open(out, 'w'), indent=0)
    return R


PERC = {r for r in gm.ROLES if r not in ('kick', 'snare', 'hat_closed', 'hat_open', 'hat_pedal', 'tom', 'fx', 'scratch')}
if __name__ == '__main__':
    r = {'refs': refs, 'styles': styles, 'ds': ds, 'train': train, 'hear': hear, 'verdicts': verdicts, 'check': check}[sys.argv[1]](*sys.argv[2:])
    if sys.argv[1] == 'check':
        bad = {k: v for k, v in r.items() if v['melodic'] > .5}; print(len(bad), 'drum keys sound like a melodic instrument:'); by = collections.defaultdict(list)
        for k, v in bad.items(): by[gm.DRUMS[int(k.split(':')[1])]].append(int(k.split(':')[0]))
        for k, v in by.items(): print('  ', k, v)

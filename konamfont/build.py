"""Konamfont: the SoundFont of cast.json (cast.py). Samples and loops go in exactly as the games play them; only levels, root
keys, releases and effect sends are set for GM use.
usage: build.py <work dir> <cast.json> <out.sf2>"""
import sys, os, json, math, collections, copy, tempfile, shutil, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf'), os.path.join(HERE, '..', 'port', 'gun_arr')]
import sf2, gm, alt
from sfx import loudness
CAST = os.environ.get('GM_REFDATA', '/home/user/work/build')           # reference loudness, playing profile and bells of good GM fonts
EXCL = {42: 1, 44: 1, 46: 1, 71: 2, 72: 2, 73: 3, 74: 3, 78: 4, 79: 4, 80: 5, 81: 5, 86: 6, 87: 6}
NPZ = {}


def pcm(r):
    if r['dir'] not in NPZ: NPZ[r['dir']] = np.load(r['dir'] + '/samples.npz')
    return NPZ[r['dir']]['s%d' % r['s']]


def sample(r, name, memo={}):
    """the sample with its loop. After the loop's end the loop goes on for a few samples, for players that read ahead; a loop at the very
    start is entered one round later - both sound exactly the same"""
    k = (r['dir'], r['s'])
    if k not in memo:
        x = pcm(r); lp = r['loop']; loop = None
        if lp is not None:
            L = len(x) - lp; body = x[lp:]
            if lp < 8: x = np.concatenate([x] + [body] * -(-8 // L)); lp = len(x) - L
            loop = (lp, len(x)); x = np.concatenate([x, np.resize(body, 16)])
        memo[k] = sf2.Sample(name, x, 32000, 60, 0, loop)
        memo[k].name = name[:20]
    return memo[k]


def tuned(g, root):
    r = int(round(root)); c = int(round((r - root) * 100)); g['overridingRootKey'] = max(0, min(127, r)); d = r - g['overridingRootKey']
    g.pop('fineTune', None); g.pop('coarseTune', None)
    if d: g['coarseTune'] = -d                                            # a root above key 127
    if c: g['fineTune'] = c
    return g


OCT = {31: 24}                                                            # GM's guitar harmonics sound two octaves above the key


def root_of(r, program=None):
    if r['root'] is None: return 60 - r['semi']                            # no pitch: middle C plays it as the game does
    return r['root'] - (0 if r['own'] else OCT.get(program, 0))


def melodic(r, name, zones=None):
    """zones: [(record, lo, hi)] when more than one sample shares the keyboard"""
    return sf2.Instrument(name, [sf2.Zone(sample(q, name), lo, hi, tuned(alt.env_gens(q['env']), q['root'])) for q, lo, hi in zones or [(r, 0, 127)]])


def hit(r, key, semi, name, cut=0):
    """a drum sound on one key, at the pitch the game hits it (`semi` semitones from the sample's own rate)"""
    g = tuned(alt.env_gens(r['env']), key - semi)
    if key in EXCL: g['exclusiveClass'] = EXCL[key]
    return sf2.Zone(sample(r, name), key, key, g)


def effect(w, name, key=None, on=False):
    """a whole sound effect as the game plays it. on: it goes on while the key is held, over all of its pattern"""
    x = np.load(f'{w}/fx/{name}.npz')['x'].astype(np.float64).mean(1); loop = None
    r = np.sqrt(np.convolve(x * x, np.ones(1600) / 1600, 'same')); q = np.flatnonzero(r > (.18 if on else .03) * r.max())[0]      # starts with the key: no silence, no slow approach before a sound that is held
    if q > 1600: x = x[q - 800:].copy(); x[:480] *= np.linspace(0, 1, 480)
    else:                                                                  # one that ends and comes back after a second of nothing: the first time only
        l = np.flatnonzero(np.sqrt(np.convolve(x * x, np.ones(1600) / 1600, 'same')) > .01 * r.max()); g = np.flatnonzero(np.diff(l) > 32000)
        if len(g) and l[g[0]] > 3200: x = x[:l[g[0]] + 1].copy()
    if on:
        e = np.sqrt(np.convolve(x * x, np.ones(1600) / 1600, 'same')); z = np.flatnonzero(e > .25 * np.percentile(e, 80)); a, b = int(z[0]), int(z[-1]) + 1; loop = repeat(x, a, b)
        if loop: x = loop[1]; loop = loop[0]
    pk = np.abs(x).max(); x = x * (29000 / max(pk, 1)); return sf2.Sample('fx ' + name, x, 32000, 60, 0, loop)


def repeat(x, a, b):
    """the longest stretch that repeats without a seam: ((loop start, loop end), sound). A pattern that repeats itself is looped at its own
    period; anything else is folded over itself for 0.2 s at the end"""
    y = x[a:b]; n = len(y)
    if n < 6400: return None
    e = np.abs(y[: n // 160 * 160]).reshape(-1, 160).mean(1); e = e - e.mean(); r = np.fft.irfft(np.abs(np.fft.rfft(e, 2 * len(e))) ** 2)[:len(e) * 2 // 3]; c = np.concatenate([[0], np.cumsum(e * e)]); m = len(e); t = np.arange(len(r)); r = r / np.sqrt(np.maximum(c[m - t] * (c[m] - c[t]), 1e-9))
    k = [i for i in range(10, len(r) - 1) if r[i] >= r[i - 1] and r[i] > r[i + 1] and r[i] > .75]
    if k:
        T = k[0] * 160; c_ = a + max(0, (n - T) // 4); L = T * max(1, int((b - c_ - 400) // T) - 0); L = min(L, T * max(1, int(1.5 * 32000 // T) or 1)); w = x[c_:c_ + 1200]; best = max(range(-400, 401), key=lambda d: float(w @ x[c_ + L + d:c_ + L + d + 1200]) if c_ + L + d + 1200 <= len(x) else -1e18)
        if c_ + L + best + 16 <= len(x): return (c_, c_ + L + best), x[:c_ + L + best + 16]
    f = min(6400, n // 4); s = a + n // 5; L = b - s - f                    # equal-power fold: what follows the end fades into what precedes the start
    if s - f < 0: return None
    u = np.sin(np.linspace(0, np.pi / 2, f)); y = x[:b].copy(); y[b - f:b] = y[b - f:b] * u[::-1] + x[s - f:s] * u; return (s, b), np.concatenate([y[:b], y[s:s + 16]])


DECAY = set(range(0, 16)) | set(range(24, 29)) | {31, 45, 46, 47, 55} | set(range(104, 109)) | set(range(112, 119))


def sustain(presets, prof, ref):
    """how a held note goes on, against GM fonts: a string that never stops ringing gets the program's usual fall, a pad that the game
    only plays short and lets die is held"""
    log = {}
    for p in presets:
        slot = str(p.program) if p.bank == 0 else f'{p.bank}:{p.program}'; nd = prof['melodic'].get(slot) or {}; r = ref.get(str(p.program), {}); rows = [v for k, v in nd.items() if v and k in ('48:100', '60:100', '72:100')]
        v = [x['at1.4'] for x in rows if x.get('at1.4') is not None]
        if not v or 'at1.4' not in r: continue
        m = float(np.median(v)); lo, med, hi = r['at1.4'][:3]; zones = [z for ins, *_ in p.layers for z in ins.zones]
        if p.program in DECAY and m > max(hi + 4, med + 8):               # rings on: fall to the usual level at 1.4 s
            for z in zones: z.gens['sustainVolEnv'] = 1440; z.gens['decayVolEnv'] = sf2.timecents(min(40, 1.4 * 96 / max(3., -med)))
            log[slot] = f'fall {m:.0f} -> {med:.0f} dB at 1.4 s'
        elif p.program in DECAY and p.program < 112 and all(z.sample.loop for z in zones) and m < lo - 12:      # gone at once: rings as long as the shortest of the others
            for z in zones: z.gens['sustainVolEnv'] = 1440; z.gens['decayVolEnv'] = sf2.timecents(1.4 * 96 / max(3., -lo))
            log[slot] = f'rings {m:.0f} -> {lo:.0f} dB at 1.4 s'
        elif p.program not in DECAY and all(z.sample.loop for z in zones) and m < min(lo - 3, -9):
            for z in zones: z.gens['sustainVolEnv'] = int(max(0, -10 * med)); z.gens['decayVolEnv'] = sf2.timecents(1.0)
            log[slot] = f'held {m:.0f} -> {med:.0f} dB at 1.4 s'
    return log


def even(zones, target, most=0.):
    """effects and extra drum kits: every key equally loud"""
    memo = {}
    for zn in zones:
        s = zn.sample; k = (id(s), zn.keylo - s.root if 0 else 0)
        if k not in memo:
            g = target - loudness(s.pcm); head = 20 * math.log10(32000 / max(1, np.abs(s.pcm.astype(np.int32)).max())); g = min(g, head + most)
            memo[k] = sf2.Sample(s.name, np.clip(np.round(s.pcm.astype(np.float64) * 10 ** (g / 20)), -32768, 32767), s.rate, s.root, s.corr, s.loop)
        zn.sample = memo[k]


def drumkits(cast, rec, wd, RP, short):
    import playfix
    out = []
    for K, k in cast['kits'].items():
        if K == 'sfx': continue
        zones = []
        for key, x in k['keys'].items():
            key = int(key); r = rec[x['src']][x['idx']]; role = x.get('role') or gm.ROLE.get(key, 'fx'); like = min((q for q, v in gm.ROLE.items() if v == role), default=None); ref = RP['drums'].get(str(like if x.get('role') else key))
            semi = x['semi']; z = hit(r, key, semi, short(r) + ' ' + (NAMES.get(role, role) if role != 'fx' else r['nick']))
            dur = len(z.sample.pcm) / 32000 * 2 ** (-semi / 12)
            if role in ('fx', 'timpani') or ref is None or r['kind'] in ('voice', 'fx'): ref = dict(length=max(.3, dur), pan=None)
            own_fall = z.sample.loop and z.gens['sustainVolEnv'] >= 400 and z.gens['decayVolEnv'] <= sf2.timecents(max(1., 4 * (ref.get('length') or .3)))
            if own_fall: z.gens['releaseVolEnv'] = max(z.gens['releaseVolEnv'], z.gens['decayVolEnv']); z.gens['pan'] = playfix.pan_units(ref['pan']) if ref.get('pan') else 0
            else: playfix.drum_zone(z, key, ref)
            if x.get('cut'):                                               # the short one of a pair: a choked hit
                T = {44: .10, 62: .12, 71: .15, 73: .12, 78: .15, 80: .12, 86: .2}.get(key, .15) * 3; z.gens.update(sustainVolEnv=1440, decayVolEnv=sf2.timecents(T), releaseVolEnv=sf2.timecents(T))
            if int(K) in (49, 50, 51, 52, 53, 57, 58, 59, 60, 61, 62, 63, 64, 65, 98): z.gens.pop('exclusiveClass', None); z.gens['pan'] = 0
            zones.append(z)
        out.append(sf2.Preset(k['name'], 128, int(K), [(sf2.Instrument(k['name'] + ' Kit' if len(k['name']) < 16 and 'kit' not in k['name'].lower() else k['name'], zones), 0, 127, {})]))
    return out


NAMES = dict(kick='Kick', snare='Snare', rim='Rim', hat_closed='HH Closed', hat_open='HH Open', hat_pedal='HH Pedal', tom='Tom', crash='Crash', ride='Ride', ride_bell='Ride Bell', clap='Clap')


def effects(cast, w, names):
    """the SFX kit on program 56 of the drum bank and the GS effect tones on programs 120-127"""
    import sfx
    memo = {}; kit = []; tones = []
    for k, x in sorted(cast['kits'].get('sfx', {}).items(), key=lambda t: int(t[0])):
        k = int(k); nm, prog, _, lo, hi, on = sfx.R[k]; on = bool(on); key = (x['name'], on); s = memo.get(key)
        if s is None: s = memo[key] = effect(w, x['name'], on=on)
        s.name = nm[:20]; T = max(.3, len(s.pcm) / 32000); g = dict(attackVolEnv=-12000, sustainVolEnv=0, releaseVolEnv=sf2.timecents(.5 if s.loop else min(20, 16 * T)))
        if k < 100: kit.append(sf2.Zone(s, k, k, tuned(dict(g), k)))
        for p, b in prog: tones.append(sf2.Preset(names.get((b, p), nm), b, p, [(sf2.Instrument(nm, [sf2.Zone(s, 0, 127, tuned(dict(g, releaseVolEnv=sf2.timecents(.6 if s.loop else 3.)), 60))]), 0, 127, {})]))
    return ([sf2.Preset('SFX', 128, 56, [(sf2.Instrument('SFX Kit', kit), 0, 127, {})])] if kit else []) + tones


def splits(P, rec, cast):
    """samples of one game that share an instrument over the keyboard"""
    return {tuple(map(int, k.split(':'))): [(rec['k'][i], lo, hi) for i, lo, hi in v] for k, v in (cast.get('splits') or {}).items()}


def profiled(a):
    import playprofile
    t, slots = a; r = playprofile.profile(t, slots, kits=())['melodic']; os.remove(t); return r


def parts(f, presets, wd, size=45, jobs=4):
    """playprofile of many presets, in pieces and side by side"""
    from concurrent.futures import ProcessPoolExecutor
    J = []
    for i in range(0, len(presets), size): q = presets[i:i + size]; t = os.path.join(wd, f'pf{i}.sf2'); sf2.write(t, q, 'p'); J.append((t, sorted((p.bank, p.program) for p in q)))
    out = {}
    with ProcessPoolExecutor(jobs) as P:
        for r in P.map(f, J): out.update(r)
    return dict(melodic=out, drums={})


def work(presets, out, info, wd, K):
    """levels, tuning check, releases, effect sends; writes the font. -> report"""
    import playprofile, playfix, polish, belltune, parttune, verify
    playfix.LIMIT = 0.                                                     # every wave stays the game's: no peak is ever flattened
    import time; t0 = time.time(); LOUD = json.load(open(CAST + '/ref_loudness.json'))
    def say(x): print(round(time.time() - t0), x, flush=True)
    rep = {}; P = json.load(open(CAST + '/ref_profile.json')); mel = [p for p in presets if p.bank != 128 and p.program < 120]; tone = [p for p in mel if p.program < 112]
    dsb = K['dsb']; fx = [p for p in presets if p.bank != 128 and p.program >= 120 or p.bank == 128 and (p.program == 56 or p.program in K['free'])]; core = [p for p in presets if p not in fx]; dsb.normalise_samples(core)
    def prof(q): return parts(profiled, q, wd)
    rep['bells'] = {f'{b}:{p}': c for (b, p), c in belltune.fix(mel, wd, sf2, CAST + '/cast/bells.npz').items()}
    say('bells'); a = prof(tone); say('profile'); rep['envelopes'] = sustain(tone, a, P['melodic']); a = prof(tone)
    rep['play'] = playfix.melodic_fix(tone, a, P['melodic'], whole=True)[0]; say('level'); [dsb.level(core[i:i + 100], LOUD, wd) for i in range(0, len(core), 100)]; a = prof(tone); rep['room'] = playfix.make_room(tone, a, P['melodic']); rep['level'] = playfix.level_fix(mel, prof(mel), P['melodic'])
    say('drums'); t = os.path.join(wd, 'd.sf2'); sf2.write(t, [p for p in presets if p.bank == 128], 'd'); kits = sorted(p.program for p in presets if p.bank == 128 and p.program != 56 and p.program not in K['free'])
    rep['drums'] = playfix.drum_fix([p for p in presets if p.bank == 128 and p.program in kits], playprofile.profile(t, [], kits=kits)['drums'], P['drums']); rep['polish'] = polish.apply(presets)
    std = next(p for p in presets if p.bank == 128 and p.program == 0); tgt = float(np.median([loudness(z.sample.pcm) for z in std.layers[0][0].zones if z.keylo in (36, 38, 39, 41, 45, 48, 49, 54, 62)])); rep['effects at'] = tgt; even([z for p in fx for i, *_ in p.layers for z in i.zones], tgt)
    sf2.write(out, presets, 'Konamfont', info); return rep


def main(w, castp, out):
    import importlib.util
    sp = importlib.util.spec_from_file_location('dsbuild', os.path.join(HERE, '..', 'dsgm', 'build.py')); dsb = importlib.util.module_from_spec(sp); sp.loader.exec_module(dsb)
    import cast as C
    j = lambda f: json.load(open(os.path.join(w, f))); cast = j(castp); rec = dict(k=j('table_k.json'), o=j('table_o.json') if os.path.exists(os.path.join(w, 'table_o.json')) else []); kinds = cast['kinds']
    for s in rec:
        for i, r in enumerate(rec[s]): r['gname'] = C.game(r['game']); r['kind'] = kinds.get(str(i), 'drum') if s == 'k' else 'mel'; r['nick'] = (r['names'][0][2] if r['names'] and s == 'o' else f"smp {r['s']}")
    def short(r): return ''.join(q[0] if q[0].isalpha() else q for q in re.findall(r"[A-Za-z']+|\d+", r['gname']))[:5].upper()
    SP = splits(None, rec, cast); P = []
    for x in cast['presets']:
        r = rec[x['src']][x['idx']]; Z = SP.get((x['bank'], x['program'])); nm = lambda q: f"{short(q)} {x['name']}"[:20]; ins = sf2.Instrument(x['name'], [sf2.Zone(sample(q, nm(q)), lo, hi, tuned(alt.env_gens(q['env']), root_of(q, x['program']))) for q, lo, hi in Z or [(r, 0, 127)]]); P.append(sf2.Preset(x['name'], x['bank'], x['program'], [(ins, 0, 127, {})]))
    for p in P:                                                            # a hit rings out when the key is let go
        for z in p.layers[0][0].zones if 112 <= p.program < 119 else []:
            if z.sample.loop: z.gens['releaseVolEnv'] = max(z.gens['releaseVolEnv'], sf2.timecents(1.5))
            else: z.gens['releaseVolEnv'] = max(z.gens['releaseVolEnv'], sf2.timecents(min(6, 12 * len(z.sample.pcm) / 32000)))
    RP = json.load(open(CAST + '/ref_profile.json')); D = drumkits(cast, rec, w, RP, short); F = effects(cast, w, {tuple(map(int, k.split(':'))): v for k, v in cast.get('fxnames', {}).items()}); P += D + F
    if F and F[0].program == 56:                                          # High Q, Slap, Square Click, Metronome Bell (and wind chimes for the bell tree) are the same sounds in every GS kit
        fk = {z.keylo: z for z in F[0].layers[0][0].zones}
        for d in D:
            if d.program in C.KITS:
                Z = d.layers[0][0].zones
                for k, q in {27: 39, 28: 40, 32: 44, 34: 46, 84: 62}.items():
                    if q in fk: Z[:] = [z for z in Z if z.keylo != k] + [sf2.Zone(fk[q].sample, k, k, tuned(dict(fk[q].gens), k))]
                Z.sort(key=lambda z: z.keylo)
    wd = tempfile.mkdtemp(dir=os.path.join(w, 'wk'))
    try: rep = work(P, out, dict(product='Konamfont', software='konamfont/build.py', comment='GM/GS SoundFont made of the samples of Konami Super Famicom/SNES games. Loops are the games\' own.'), wd, dict(dsb=dsb, free={int(K) for K in cast['kits'] if K != 'sfx' and int(K) not in C.KITS}))
    finally: shutil.rmtree(wd, ignore_errors=True)
    json.dump(rep, open(out + '.json', 'w'), indent=0, default=str); print(len(P), 'presets ->', out, os.path.getsize(out) // 1024, 'KB'); print({k: (len(v) if hasattr(v, '__len__') else v) for k, v in rep.items()})


if __name__ == '__main__': main(*sys.argv[1:4])

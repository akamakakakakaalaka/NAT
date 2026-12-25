"""Konamfont: the SoundFont of cast.json (cast.py). Samples and loops go in exactly as the games play them; only levels, root
keys, releases and effect sends are set for GM use.
usage: build.py <work dir> <cast.json> <out.sf2>"""
import sys, os, json, math, collections, copy, tempfile, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'dsgm'), os.path.join(HERE, '..', 'port', 'kceo_sf'), os.path.join(HERE, '..', 'port', 'gun_arr')]
import sf2, gm, alt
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
        elif p.program not in DECAY and all(z.sample.loop for z in zones) and m < min(lo - 3, -9):
            for z in zones: z.gens['sustainVolEnv'] = int(max(0, -10 * med)); z.gens['decayVolEnv'] = sf2.timecents(1.0)
            log[slot] = f'held {m:.0f} -> {med:.0f} dB at 1.4 s'
    return log


def work(presets, out, info, wd, K):
    """levels, tuning check, releases, effect sends; writes the font. -> report"""
    import playprofile, playfix, polish, belltune, parttune, verify
    rep = {}; P = json.load(open(CAST + '/ref_profile.json')); mel = [p for p in presets if p.bank != 128]; tone = [p for p in mel if p.program < 112]
    dsb = K['dsb']; dsb.normalise_samples(presets)
    def prof(which=None):
        q = which or mel; t = os.path.join(wd, 'pf.sf2'); sf2.write(t, q, 'p'); return playprofile.profile(t, sorted((p.bank, p.program) for p in q), kits=())
    rep['bells'] = {f'{b}:{p}': c for (b, p), c in belltune.fix(presets, wd, sf2, CAST + '/cast/bells.npz').items()}
    a = prof(tone); rep['envelopes'] = sustain(tone, a, P['melodic']); a = prof(tone)
    rep['play'] = playfix.melodic_fix(tone, a, P['melodic'], whole=True)[0]; dsb.level(presets, json.load(open(CAST + '/ref_loudness.json')), wd); a = prof(mel); rep['room'] = playfix.make_room(tone, a, P['melodic']); rep['level'] = playfix.level_fix(mel, prof(mel), P['melodic'])
    t = os.path.join(wd, 'd.sf2'); sf2.write(t, presets, 'd'); kits = sorted(p.program for p in presets if p.bank == 128 and p.program != 56 and p.program not in K['free'])
    rep['drums'] = playfix.drum_fix([p for p in presets if p.bank == 128 and p.program in kits], playprofile.profile(t, [], kits=kits)['drums'], P['drums']); rep['polish'] = polish.apply(presets)
    sf2.write(out, presets, 'Konamfont', info); return rep


if __name__ == '__main__': pass

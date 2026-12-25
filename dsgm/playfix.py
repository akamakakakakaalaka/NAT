"""Make the built presets play the way GM soundfonts do inside a song, not only note by note.

The DS envelope and pan of an instrument suit the game's own sequences, which give every note (drums included) an
exact length, often lean on the release for staccato or legato, and place instruments in the stereo field
themselves. A General MIDI song does none of that. Measured against good GM soundfonts and DS-sourced GM soundfonts
(playprofile.py, build/ref_profile.json), this module:
  - drums: lets every hit play out after its (usually very short) MIDI note-off, as GS drum sets ignore note-off;
    looped hits decay to silence at the reference length; every key sits at the GS stereo position of its sound
  - melodic presets: centred; a release far outside the reference range for the program (notes that stop dead or
    smear into the next) set to the reference; a sample that fades in slowly (late, and much later still on low keys)
    starts where its sound does, with the program's reference attack on the volume envelope
  - loudness per program against the references, after everything else (gain in the sample data)
"""
import math, os, json
import numpy as np
import sf2

REL_CAL = 1 / 0.31          # SF2 release (and decay) time per second of a 30 dB fall: FluidSynth's envelope covers 96 dB
NO_TRIM = set(range(112, 128))


def pan_units(db_lr):
    """left-minus-right level difference in dB (+ = left) -> SF2 pan, -500 (left) .. 500 (right), equal-power law"""
    th = math.atan(10 ** (-db_lr / 20))
    return int(round(max(-500, min(500, th / (math.pi / 2) * 1000 - 500))))


def _tc(sec): return sf2.timecents(max(0.001, sec))


def _ratio(zn, key):
    root = zn.gens.get('overridingRootKey', zn.sample.root); st = zn.gens.get('scaleTuning', 100) / 100.0
    return 2 ** ((key - root) * st / 12)


# ---------------------------------------------------------------- drums
def drum_zone(zn, key, ref):
    """one drum zone on GM key `key`; ref: ref_profile drums[key] or None"""
    g = zn.gens; s = zn.sample
    looped = bool(s.loop) and g.get('sampleModes', 1) in (1, 3)       # sf2.write loops a sample with a loop by default
    L = (ref or {}).get('length')
    dur = len(s.pcm) / s.rate / _ratio(zn, key)
    if not looped and L and dur > max(3 * L, L + 0.5):
        looped = True                              # a long one-shot the game stopped with the note: fade it like GM
    if looped:
        L = max(0.08, L or 0.3)
        T = max(1.5 * L, L + 0.1) * REL_CAL
        if g.get('sustainVolEnv', 0) < 1440 or g.get('decayVolEnv', 99999) > _tc(T):
            g['decayVolEnv'] = min(g.get('decayVolEnv', 99999), _tc(T)) if g.get('sustainVolEnv', 0) >= 1440 else _tc(T)
            g['sustainVolEnv'] = 1440
        g['releaseVolEnv'] = max(g.get('releaseVolEnv', -12000), _tc(T))
    else:
        # the release covers 96 dB: 16x the sample's length keeps the hit within 6 dB of its own decay to its end
        g['releaseVolEnv'] = max(g.get('releaseVolEnv', -12000), _tc(min(20.0, 16 * dur)))
    g['pan'] = pan_units(ref['pan']) if ref and ref.get('pan') is not None else 0
    if not g['pan']: g.pop('pan')


# ---------------------------------------------------------------- melodic
def onset_trim(zn, attack):
    """skip a slow fade-in at the start of the sample (it lasts longer the lower the key); the volume envelope gives
    the attack instead. Returns the seconds skipped (at the sample's own rate) or 0."""
    s = zn.sample; x = np.abs(np.asarray(s.pcm, np.float64)); n = len(x)
    if n < 2048: return 0.0
    hop = max(1, int(s.rate * 0.005)); m = n // hop
    env = np.sqrt((x[:m * hop].reshape(m, hop) ** 2).mean(1))
    env = np.sqrt(np.convolve(env ** 2, np.ones(8) / 8, 'same'))         # 40 ms: tremolo is not an onset
    if s.loop and s.loop[1] - s.loop[0] > hop * 4:
        lvl = float(np.median(env[s.loop[0] // hop: s.loop[1] // hop]))
    else:
        lvl = float(env[: max(1, int(1.0 * s.rate / hop))].max())
    if lvl <= 0: return 0.0
    above = np.nonzero(env >= 10 ** (-4 / 20) * lvl)[0]                 # within 4 dB of its steady level
    if not len(above): return 0.0
    i0 = int(above[0]) * hop - int(0.008 * s.rate)
    limit = (s.loop[0] - 16) if s.loop else n - int(0.15 * s.rate)
    if i0 / s.rate < 0.025 or i0 >= limit or i0 <= 0: return 0.0
    g = zn.gens; off = i0 + g.get('startAddrsOffset', 0) + 32768 * g.get('startAddrsCoarseOffset', 0)
    g['startAddrsOffset'] = off % 32768
    if off // 32768: g['startAddrsCoarseOffset'] = off // 32768
    g['attackVolEnv'] = max(g.get('attackVolEnv', -12000), _tc(max(0.006, attack)))
    return i0 / s.rate


def slot_feats(nd):
    """per-slot measures over the keys played at velocity 100"""
    rows = [v for k, v in nd.items() if v and k.endswith(':100')]
    if not rows: return None
    med = lambda f: (float(np.median([r[f] for r in rows if r.get(f) is not None]))
                     if any(r.get(f) is not None for r in rows) else None)
    c2 = nd.get('36:100') or nd.get('48:100')
    mid3 = [r for k, r in nd.items() if r and k in ('48:100', '60:100', '72:100')]
    return dict(release=med('release'), attack=med('attack'), attack_low=(c2 or {}).get('attack'),
                level=float(np.mean([r['level'] for r in mid3] or [np.nan])),
                peak=float(np.mean([r['peak'] for r in mid3] or [np.nan])), pan=med('pan'))


def melodic_fix(presets, prof, ref, whole=False):
    """whole: leave the samples as they are (nothing trimmed, nothing looped that has no loop), only the envelopes change. prof: playprofile.profile() of these presets; ref: ref_profile['melodic']. Changes the presets in place;
    returns a log {slot: [changes]} and the zones as they were before a loop was added {slot: [(zone, sample, gens)]}."""
    from playprofile import slot_key
    log = {}; undo = {}
    for p in presets:
        if p.bank == 128: continue
        slot = slot_key(p.bank, p.program); nd = prof['melodic'].get(slot); r = ref.get(str(p.program), {})
        zones = [zn for ins, *_ in p.layers for zn in ins.zones]; ch = []
        for ins, *_ in p.layers: ins.gens.pop('pan', None)
        if any(zn.gens.get('pan') for zn in zones):
            for zn in zones: zn.gens.pop('pan', None)
            ch.append('centred')
        f = slot_feats(nd) if nd else None
        if p.program >= 112 and p.bank != 0: f = None      # effect variations (Car-Crash, Footsteps...) are other sounds
        if f and 'release' in r and f['release'] is not None:
            lo, med, hi = r['release'][:3]
            if f['release'] < max(0.05, 0.6 * lo) or f['release'] > max(1.4 * hi, med + 0.15):
                tgt = min(1.0, max(0.06, med))
                for zn in zones: zn.gens['releaseVolEnv'] = _tc(REL_CAL * tgt)
                ch.append(f"release {f['release']:.2f} -> {tgt:.2f} s")
        if f and 'attack' in r and p.program not in NO_TRIM:
            alo, amed, ahi = r['attack'][:3]
            slow = f['attack'] is not None and f['attack'] > max(2 * ahi, ahi + 0.06)
            slow_low = f['attack_low'] is not None and f['attack_low'] > max(0.12, 3 * ahi + 0.05)
            # a fade-in baked into the sample: it doubles in length every octave down (an envelope attack does not)
            a = {int(k.split(':')[0]): v.get('attack') for k, v in nd.items() if v and k.endswith(':100')}
            baked = (None not in (a.get(36), a.get(48), a.get(72)) and a[36] > max(0.25, 2.5 * max(a[72], 0.02))
                     and a[48] > max(0.12, 2 * amed + 0.05))
            if slow or slow_low or baked:
                cut = [0 if whole else onset_trim(zn, amed) for zn in zones]
                if any(cut): ch.append(f"fade-in trimmed (attack {f['attack']:.2f} s, C2 {a.get(36)} s) by up to {max(cut):.2f} s")
                else:                                       # the envelope's own attack is the slow part
                    a_now = max(zn.gens.get('attackVolEnv', -12000) for zn in zones)
                    if a_now > _tc(max(0.02, 2 * ahi)):
                        for zn in zones: zn.gens['attackVolEnv'] = _tc(max(0.003, amed))
                        ch.append(f"attack {f['attack']:.2f} -> {amed:.2f} s")
        # notes that end while 9 in 10 GM fonts still sound: loop the one-shot samples
        if f and nd and not whole:
            rows = [v for k, v in nd.items() if v and k.endswith(':100')]
            for t_, lim in ((('at0.7', -20), ('at1.4', -35)) if p.program >= 112 else (('at0.7', -30), ('at1.4', -40))):
                v = [x[t_] for x in rows if x.get(t_) is not None]
                if v and t_ in r and np.median(v) <= -55 and r[t_][0] > -60 and r[t_][1] > lim:
                    d14 = r['at1.4'][1] if 'at1.4' in r else -30.0
                    bk = [(zn, zn.sample, dict(zn.gens)) for zn in zones]
                    n_ = sum(autoloop(zn, d14) for zn in zones)
                    if n_: undo[slot] = bk
                    if n_: ch.append(f'one-shot looped ({n_} zones), fading to {d14:.0f} dB at 1.4 s')
                    break
        if ch: log[slot] = ch
    return log, undo


def check_loops(undo, before, after, log):
    """undo a loop that leaves its zone out of tune where it played in tune (or not at all) before: a loop that is
    not a whole number of the sound's periods buzzes at the loop rate. Unpitched sounds (effects) are not judged."""
    bad = []
    for slot, bk in undo.items():
        if int(slot.split(':')[-1]) >= 112: continue
        b, a = before['melodic'].get(slot, {}), after['melodic'].get(slot, {})
        keys = set()
        for k, na in a.items():
            if not na or na.get('cents') is None or na.get('ap', 1) > 0.15: continue
            nb = b.get(k) or {}
            cb = nb.get('cents') if nb.get('ap', 1) <= 0.2 else None
            if (abs(na['cents']) > 60 and (cb is None or abs(cb) <= 60)) or (cb is not None and abs(cb) <= 60 and abs(na['cents'] - cb) > 35):
                keys.add(int(k.split(':')[0]))
        if not keys: continue
        n = 0
        for zn, smp, g in bk:
            if any(zn.keylo <= k <= zn.keyhi for k in keys) and zn.sample is not smp:
                zn.sample = smp; zn.gens.clear(); zn.gens.update(g); n += 1
        if n:
            log[slot] = log.get(slot, []) + [f'loop undone in {n} zone(s) (out of tune at {sorted(keys)})']
            bad.append(slot)
    return bad


def make_room(presets, prof, ref, most=5.0):
    """dB to turn the whole font down so that presets whose samples are already at full scale can stand at their GM
    loudness: what 19 in 20 of them lack, at most `most`. The drum kits keep their level: DS sets sit about 3 dB
    low against the instruments compared with GM fonts, which this makes up."""
    from playprofile import slot_key
    F = {}; short = []
    for p in presets:
        if p.bank == 128 or (p.program >= 112 and p.bank): continue
        f = slot_feats(prof['melodic'].get(slot_key(p.bank, p.program)) or {})
        if f and not np.isnan(f['level']): F[id(p)] = (p, f)
    if not F: return 0.0
    ml = float(np.median([f['level'] for _, f in F.values()])); mp = float(np.median([f['peak'] for _, f in F.values()]))
    for p, f in F.values():
        r = ref.get(str(p.program), {})
        if 'level' not in r or 'peak' not in r: continue
        d = -(0.5 * (f['level'] - ml - r['level'][1]) + 0.5 * (f['peak'] - mp - r['peak'][1]))
        short.append(max(0.0, d - min(_room(zn.sample) for ins, *_ in p.layers for zn in ins.zones)))
    g = -float(np.clip(np.percentile(short, 95), 0, most))
    if g > -0.5: return 0.0
    memo = {}
    for p in presets:
        for ins, *_ in p.layers:
            for zn in ins.zones:
                k = id(zn.sample)
                if k not in memo: memo[k] = (zn.sample, _gain(zn.sample, g))
                zn.sample = memo[k][1] if zn.sample is memo[k][0] else zn.sample
    return g


def level_fix(presets, prof, ref, limit=8.0, tol=2.0):
    """per-program loudness against the references (each font relative to its own median; half the average level
    over the first 0.5 s, half the peak, so a short hit is not judged by its length alone): a preset more than `tol`
    dB away is moved to the reference median by sample gain, cuts freely, boosts within clipping headroom.
    Returns {slot: dB applied}."""
    from playprofile import slot_key
    F = {slot_key(p.bank, p.program): slot_feats(prof['melodic'].get(slot_key(p.bank, p.program)) or {})
         for p in presets if p.bank != 128}
    ok = [f for f in F.values() if f and not np.isnan(f['level'])]
    if not ok: return {}
    ml = float(np.median([f['level'] for f in ok])); mp = float(np.median([f['peak'] for f in ok])); out = {}; memo = {}
    for p in presets:
        if p.bank == 128: continue
        slot = slot_key(p.bank, p.program); f = F.get(slot); r = ref.get(str(p.program), {})
        if not f or np.isnan(f['level']) or 'level' not in r: continue
        effect = p.program >= 112 and p.bank != 0           # another sound than bank 0's: only raised when far too soft
        d = (f['level'] - ml) - r['level'][1]
        if 'peak' in r: d = 0.5 * d + 0.5 * ((f['peak'] - mp) - r['peak'][1])
        if abs(d) <= tol or (effect and d > -6): continue
        if effect: d += 4
        g = float(np.clip(-d, -limit, limit))
        zones = [zn for ins, *_ in p.layers for zn in ins.zones]
        if g > 0:                                           # boost: as far as the loudest sample allows, after
            g = min(g, min(_room(zn.sample) for zn in zones))   # limiting its attack transient by up to LIMIT dB
            if g < 0.5: continue
        for zn in zones:
            k = (id(zn.sample), round(g, 2))
            if k not in memo: memo[k] = _gain(zn.sample, g)
            zn.sample = memo[k]
        out[slot] = round(g, 1)
    return out


def drum_fix(presets, prof, ref, over=4.0, under=6.0, limit=10.0):
    """each drum key's peak, relative to the median of its kit, against the GM fonts: a key that sticks out by more than
    `over` dB is turned down to +2, one more than `under` dB too soft is raised to -3 within clipping headroom.
    `prof`: playprofile's 'drums'. Returns {'kit:key': dB applied}."""
    out = {}; memo = {}
    for p in presets:
        if p.bank != 128: continue
        D = {k: prof.get(f'{p.program}:{k}') for k in range(27, 88)}; pk = [d['peak'] for d in D.values() if d]
        if len(pk) < 10: continue
        m = float(np.median(pk))
        for ins, *_ in p.layers:
            by = {}
            for zn in ins.zones: by.setdefault(zn.keylo, []).append(zn)
            for k, zones in by.items():
                r = ref.get(str(k)) or {}
                if not D.get(k) or r.get('peak') is None: continue
                d = D[k]['peak'] - m - r['peak']
                if d > over: g = max(-limit, 2.0 - d)
                elif d < -under: g = min(limit, -3.0 - d, min(_room(zn.sample) for zn in zones))
                else: continue
                if abs(g) < 0.5: continue
                for zn in zones:
                    q = (id(zn.sample), round(g, 2))
                    if q not in memo: memo[q] = (zn.sample, _gain(zn.sample, g))
                    zn.sample = memo[q][1]
                out[f'{p.program}:{k}'] = round(g, 1)
    return out


LIMIT = 5.0                 # dB of peak limiting allowed on a sample's attack to make room for a boost


def _head(x): return 20 * math.log10(32767.0 / max(1.0, float(np.abs(x).max())))


def _room(s):
    """dB a sample can be raised: its headroom, plus up to LIMIT dB of limiting for a one-shot (a looped sample
    is left unlimited, so its loop stays seamless)"""
    return _head(s.pcm) + (0.0 if s.loop else LIMIT)


def _gain(s, g):
    """the sample raised by g dB; peaks that would clip are brought down by a look-ahead limiter (1.5 ms attack,
    60 ms release), which only touches the attack transient of a percussive or plucked sound"""
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    x = s.pcm.astype(np.float64); G = 10 ** (g / 20); T = 32000.0 / G
    gr = np.ones(len(x))
    if np.abs(x).max() > T and not s.loop:
        la = max(1, int(0.0015 * s.rate))
        # the gain each sample needs, held over +-2 look-ahead windows so the smoothing below never lets a peak through
        want = np.minimum(1.0, T / np.maximum(maximum_filter1d(np.abs(x), 4 * la + 1), 1.0))
        idx = np.nonzero(want < 1.0)[0]; rel = math.exp(-1.0 / (0.06 * s.rate)); out = want.copy(); cur = 1.0
        for i in range(int(idx[0]), len(want)):
            w = want[i]; cur = w if w < cur else min(w, 1.0 - (1.0 - cur) * rel); out[i] = cur
            if i > idx[-1] and cur > 0.99995: out[i:] = 1.0; break
        gr = uniform_filter1d(out, 2 * la + 1)
    y = np.clip(np.round(x * gr * G), -32768, 32767)
    return sf2.Sample(s.name, y, s.rate, s.root, s.corr, s.loop)


# ---------------------------------------------------------------- sustain for one-shot samples
def autoloop(zn, decay_to_14):
    """an unlooped sample that ends while GM fonts still sound: loop a stretch of its body (whole periods for a
    pitched sound, cross-faded into the loop start so the seam does not click) and let the volume envelope decay
    to `decay_to_14` dB at 1.4 s, the way the program fades in GM fonts. Returns True when looped."""
    s = zn.sample
    if s.loop: return False
    x = np.asarray(s.pcm, np.float64); n = len(x); rate = s.rate
    if n < int(0.08 * rate): return False
    hop = max(1, int(0.005 * rate)); m = n // hop
    env = np.sqrt((x[:m * hop].reshape(m, hop) ** 2).mean(1)) + 1e-9
    ip = int(env.argmax()); pk = env[ip]
    for drop in (12, 20, 28):                      # the body of the sound: from its peak until it is `drop` dB down
        after = np.nonzero(env[ip:] < pk * 10 ** (-drop / 20))[0]
        ie = ip + (int(after[0]) if len(after) else m - 1 - ip)
        le = min(n - 2, ie * hop); body = le - ip * hop
        if body >= int(0.06 * rate): break
    if body < int(0.03 * rate): return False
    import verify
    p = verify.raw_pitch(s)
    per = rate / (440 * 2 ** ((p - 69) / 12)) if p else None
    L = int(min(max(0.25 * body, 0.04 * rate), 0.4 * rate, body))
    if per and per > 4: L = max(int(round(per)), int(round(L / per)) * int(round(per)))
    ls = le - L
    if ls <= ip * hop // 2 or ls < 8: return False
    # the best seam near ls: the waveform after ls most like the waveform after le
    w = int(min(0.01 * rate, L // 4)) or 8; best, bs = -1e18, ls
    span = int(per) if per else int(0.002 * rate)
    for c in range(max(8, ls - span), min(le - 16, ls + span) + 1):
        a = x[c - w:c + w]; b = x[le - w:le + w]
        if len(a) != len(b) or not len(a): continue
        sc = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))
        if sc > best: best, bs = sc, c
    ls = bs; L = le - ls
    X = int(min(L // 2, 0.05 * rate))
    if X > 8:                                     # cross-fade the end of the loop into what precedes its start
        a = np.linspace(0, 1, X)
        x[le - X:le] = x[le - X:le] * np.sqrt(1 - a) + x[ls - X:ls] * np.sqrt(a)
    zn.sample = sf2.Sample(s.name, np.clip(np.round(x[:le + 1]), -32768, 32767), rate, s.root, s.corr, (ls, le))
    g = zn.gens; g['sampleModes'] = 1
    g['sustainVolEnv'] = 1440
    g['decayVolEnv'] = _tc(min(40.0, 96 * 1.4 / max(6.0, -decay_to_14)))
    return True

#!/usr/bin/env python3
"""Aggregate per-song driver statistics (extract.py) per game, average the Natsume-driver games into one
profile, and rank every MP2000 game by its distance from that profile, per category and overall.

usage: rank.py <target.jsonl> <mp2000.jsonl> <out dir> [--name Natsume] [--others other.jsonl --others-name NAME]
              [--pcm-only [N] | --with-psg [N]]
--pcm-only: keep only the target songs that play no PSG note (and target games with at least N such songs, default 3), rank only
the MP2000 games that play no PSG note in any measured song, and drop the four PSG categories and the two PSG hardware settings
(PSG/DirectSound mix ratio, NR50): both sides are DirectSound only, so the overall distance is the mean of the 7 other categories.
--with-psg: keep only the songs in which a PSG channel plays a note and PCM plays too, on both sides: target games and MP2000
games with at least N such songs (default 3), each game's profile built from those songs alone; all 11 categories count.
Either option filters the --others games' songs the same way.
--others: games of another driver (e.g. the other GUN family), scored against the target profile but kept out of it and
out of the MP2000 ranking; summary.json 'others' gives each one's distance and where it would rank among the MP2000 games.
The target driver defaults to Natsume; --name Quintet / --name GUN label the outputs for those drivers
(the summary keys keep the natsume_ prefix: they mean "the target driver").

Per game, each feature is the median over its measured songs. The Natsume profile is the mean over the
Natsume games (each game counts once, whatever its song count); its spread across those games is kept.
A feature's distance is |game - Natsume| divided by max(what counts as clearly different, the spread of the
Natsume games), capped at 5. A category's distance is the RMS of its features; the overall distance is the
mean of the eleven categories (seven with --pcm-only).
"""
import json, os, re, sys, math, collections, csv
import numpy as np

CAP = 5.0
MISSING = 5.0          # a feature Natsume has and the game lacks (e.g. ADSR of a PSG channel it never uses)

CATS = [('hw', 'Hardware handling'), ('psg_use', 'PSG channel use'), ('psg_adsr', 'PSG ADSR per channel'),
        ('wave', 'Wave-channel shape'), ('psg_loud', 'PSG loudness'), ('share', 'PCM recordings shared between games'),
        ('loop', 'PCM loop patterns'), ('pcm_adsr', 'PCM ADSR'), ('pcm_use', 'PCM channel use'), ('pcm_loud', 'PCM loudness'),
        ('rate', 'PCM sample rate')]
PSG_CATS = ('psg_use', 'psg_adsr', 'wave', 'psg_loud')
PSG_HW = ('PSG/DirectSound mix ratio', 'PSG master volume (NR50)')


def psg_used(s):
    """True when any PSG channel plays a note in the song"""
    return bool((s.get('psg') or {}).get('channels_used'))


def pcm_used(s):
    """True when the song plays any PCM note"""
    return ((s.get('pcm') or {}).get('n_notes') or 0) > 0


def lg(x, eps=0.0):
    return None if x is None else math.log2(max(x, 0) + eps) if (x + eps) > 0 else None


def g(d, *path):
    for p in path:
        if d is None: return None
        d = d.get(p) if isinstance(d, dict) else None
    return d


def song_features(s):
    """-> {feature: (category, value, scale)} plus {distfeature: (category, dict, scale)} for distributions"""
    F, D = {}, {}
    hw, psg, pcm = s['hw'], s['psg'], s['pcm']
    def f(cat, name, v, sc):
        if v is not None and not (isinstance(v, float) and math.isnan(v)): F[name] = (cat, float(v), sc)
    # ---- 1 hardware handling
    used = [hw[k] for k in ('fifoA', 'fifoB') if hw[k]['use'] > 0.05]
    f('hw', 'FIFOs in use', len(used), 0.5)
    if used:
        f('hw', 'PCM streamed by DMA straight from ROM', np.mean([u.get('src_rom', 0) for u in used]), 0.1)
        f('hw', 'PCM from a RAM mix buffer', np.mean([u.get('src_ram', 0) - u.get('src_fixed', 0) for u in used]), 0.1)
        f('hw', 'FIFOs routed to both speakers', np.mean([u.get('both', 0) for u in used]), 0.15)
        f('hw', 'FIFOs at 100 % volume', np.mean([u.get('full_vol', 0) for u in used]), 0.15)
    rates = [hw[t]['rate'] for t in ('tm0', 'tm1') if hw[t]['on'] > 0.05 and hw[t].get('rate')]
    f('hw', 'timers driving the FIFOs', sum(hw[t]['on'] > 0.05 for t in ('tm0', 'tm1')), 0.5)
    if rates: f('hw', 'PCM output rate (octaves)', math.log2(np.mean(rates)), 0.25)
    f('hw', 'timer retunes per second (log2 1+n)', lg(sum(hw[t].get('changes_s', 0) for t in ('tm0', 'tm1')), 1), 0.5)
    f('hw', 'PSG/DirectSound mix ratio', hw['psg_ratio'], 0.15)
    f('hw', 'PSG master volume (NR50)', hw['nr50'], 0.1)
    f('hw', 'SOUNDBIAS resolution setting', hw['bias_res'], 0.5)
    cap = g(hw, 'mp2k', 'maxchans') if s['mp2k'] else (g(s, 'pcm', 'cap') or 2)   # GUN: mixer channels in use
    f('hw', 'DirectSound voices available (log2)', lg(cap), 0.5)
    he = [psg[f'ch{c}'].get('hw_env') for c in (1, 2, 4) if psg[f'ch{c}'].get('hw_env') is not None]
    if he: f('hw', 'PSG notes using the hardware envelope', np.mean(he), 0.15)
    # ---- 2 PSG channel use, 3 ADSR, 5 loudness
    f('psg_use', 'PSG channels sounding at once', psg['polyphony'], 0.4)
    f('psg_use', 'PSG channels used', psg['channels_used'], 0.5)
    for c in range(1, 5):
        o = psg[f'ch{c}']; n = ['square 1', 'square 2', 'wave', 'noise'][c - 1]
        f('psg_use', f'{n}: time sounding', o['active'], 0.15)
        D[f'{n}: role'] = ('psg_use', {o['role']: 1.0}, 0.3)
        if o['active'] >= 0.03:
            if c < 4 and o.get('pitch_med') is not None: f('psg_use', f'{n}: median pitch (octaves)', o['pitch_med'] / 12, 0.5)
            f('psg_use', f'{n}: notes per second (log2 1+n)', lg(o['notes_s'], 1), 0.5)
            if o.get('duty'): D[f'{n}: duty'] = ('psg_use', dict(zip(['12.5%', '25%', '50%', '75%'], o['duty'])), 0.3)
            if c == 1: f('psg_use', 'square 1: sweep in use', o.get('sweep', 0), 0.1)
            if c == 4:
                f('psg_use', 'noise: 7-bit mode', o.get('noise7', 0), 0.15)
                f('psg_use', 'noise: clock settings (log2)', lg(o.get('noise_clocks', 1)), 0.5)
            if o.get('pan'): f('psg_use', f'{n}: centred', o['pan'][0], 0.15)
            e = o.get('env')
            if e:
                f('psg_adsr', f'{n}: attack (frames)', e['attack_mean'], 1.0)
                f('psg_adsr', f'{n}: decay (frames)', e['decay'], 2.0)
                f('psg_adsr', f'{n}: sustain (of peak)', e['sustain_mean'], 0.12)
                f('psg_adsr', f'{n}: release (frames)', e['release_mean'], 1.5)
                f('psg_adsr', f'{n}: note length (log2 frames)', lg(e['length']), 0.5)
                D[f'{n}: envelope type'] = ('psg_adsr', e['cls'], 0.25)
            f('psg_loud', f'{n}: level while sounding (dB)', o.get('loud_db'), 3.0)
            f('psg_adsr', f'{n}: peak level (of 15)', o['level'], 0.1)
        if psg.get('balance'): f('psg_loud', f'{n}: share of PSG power', psg['balance'][c - 1], 0.08)
    f('psg_loud', 'PSG total, model (dB)', psg.get('loud_db'), 3.0)
    f('psg_loud', 'PSG output while playing (dBFS)', g(s, 'psg_stem', 'active_db'), 3.0)
    if psg.get('wave_harm'):
        F['_wave_harm'] = ('wave', np.array(psg['wave_harm']), psg.get('wave_frames', 1))
        F['_wave_shape'] = ('wave', np.array(psg['wave_shape']), psg.get('wave_frames', 1))
    if psg['ch3']['active'] >= 0.03: f('wave', 'distinct waveforms per song (log2)', lg(psg['ch3'].get('distinct_waves', 1)), 0.5)
    # ---- 7 loops, 8 PCM ADSR, 9 PCM use
    for grp in ('melodic', 'drum'):
        o = pcm.get(grp)
        if not o: continue
        G = 'melodic samples' if grp == 'melodic' else 'drum samples'
        if o.get('looped') is not None: f('loop', f'{G}: notes on a looping sample', o['looped'], 0.12)
        if grp == 'melodic' and o.get('loop_start_frac') is not None:
            f('loop', 'melodic: loop start (of sample)', o['loop_start_frac'], 0.12)
            f('loop', 'melodic: loop length (log2 ms)', lg(o['loop_len_ms']), 0.5)
            f('loop', 'melodic: loops under 50 ms', o['short_loop'], 0.12)
        if o.get('sample_ms'): f('loop', f'{G}: sample length (log2 ms)', lg(o['sample_ms']), 0.5)
        if o.get('rate_med'): f('rate', f'{G}: playback rate (octaves)', lg(o['rate_med']), 0.25)
        nr = o.get('native_rate_med') or native_from_samples(s, grp == 'drum')
        if nr: f('rate', f'{G}: sample rate (octaves)', lg(nr), 0.25)
        if o.get('native_rate_iqr_oct') is not None: f('rate', f'{G}: spread of sample rates (IQR, octaves)', o['native_rate_iqr_oct'], 0.25)
        e = o.get('env')
        if e:
            f('pcm_adsr', f'{G}: attack (frames)', e['attack_mean'], 1.0)
            f('pcm_adsr', f'{G}: decay (frames)', e['decay'], 2.0)
            f('pcm_adsr', f'{G}: sustain (of peak)', e['sustain_mean'], 0.12)
            f('pcm_adsr', f'{G}: release (frames)', e['release_mean'], 1.5)
            f('pcm_adsr', f'{G}: note length (log2 frames)', lg(e['length']), 0.5)
            D[f'{G}: envelope type'] = ('pcm_adsr', e['cls'], 0.25)
        f('pcm_use', f'{G}: notes per second (log2 1+n)', lg(o['notes_s'], 1), 0.4)
    o = pcm.get('all')
    if o and o.get('looped') is not None: f('loop', 'all notes on a looping sample', o['looped'], 0.12)
    nr = (o or {}).get('native_rate_med') or native_from_samples(s, None)
    if nr: f('rate', 'all notes: sample rate (octaves)', lg(nr), 0.25)
    if o and o.get('native_rate_iqr_oct') is not None: f('rate', 'all notes: spread of sample rates (IQR, octaves)', o['native_rate_iqr_oct'], 0.25)
    rs = [x['rate'] if 1000 <= x['rate'] <= 65535 else (x.get('play_rate') or 0) for x in s.get('samples', [])]
    rs = [r for r in rs if r > 0]
    if rs:
        f('rate', 'distinct recordings: median sample rate (octaves)', lg(float(np.median(rs))), 0.25)
        f('rate', 'distinct recordings at 16 kHz or more', float(np.mean([r >= 16000 for r in rs])), 0.12)
    f('pcm_use', 'PCM voices sounding at once', pcm['voices_mean'], 0.3)
    f('pcm_use', 'time with 2+ PCM voices', pcm['ge2'], 0.15)
    f('pcm_use', 'time with 3+ PCM voices', pcm['ge3'], 0.15)
    f('pcm_use', 'time with any PCM', pcm['ge1'], 0.15)
    if o and o.get('drum_share') is not None: f('pcm_use', 'PCM notes that are drums', o['drum_share'], 0.12)
    # ---- 10 PCM loudness
    st, ps = s.get('pcm_stem') or {}, s.get('psg_stem') or {}
    f('pcm_loud', 'PCM output while playing (dBFS)', st.get('active_db'), 3.0)
    f('pcm_loud', 'PCM output overall (dBFS)', st.get('rms_db') if st.get('active', 0) > 0 else None, 3.0)
    f('pcm_loud', 'PCM peak (dBFS)', st.get('peak_db') if st.get('active', 0) > 0 else None, 3.0)
    f('pcm_loud', 'PCM loudness range (dB)', st.get('lra'), 3.0)
    if st.get('active_db') is not None and ps.get('active_db') is not None:
        f('pcm_loud', 'PSG minus PCM level (dB)', ps['active_db'] - st['active_db'], 3.0)
    return F, D


def native_from_samples(s, drum):
    """note-weighted median sample rate from the song's sample list (for songs measured before
    extract.py reported it per group)"""
    v = []
    for x in s.get('samples', []):
        if drum is not None and x.get('drum') != drum: continue
        r = x['rate'] if 1000 <= x['rate'] <= 65535 else (x.get('play_rate') or 0)
        if r > 0: v += [r] * x['notes']
    return float(np.median(v)) if v else None


def developer(name):
    m = re.search(r'\((\d{4}[^)]*)\)\(([^)]*)\)(?:\(([^)]*)\))?', name)
    if not m: return name
    dev = m.group(2).strip()
    return m.group(3).strip() if dev in ('-', '') and m.group(3) else dev


def short(name):
    return re.sub(r'\s*\(\d{4}.*$', '', name)


def year(name):
    m = re.search(r'\((\d{4})', name); return m.group(1) if m else ''


def load(path):
    out = collections.defaultdict(list)
    for l in open(path):
        r = json.loads(l)
        if r.get('error'): continue
        out[r['game']].append(r)
    return out


def recordings(games):
    """exact and near-identical sample data across all games -> {game: set(recording id)}"""
    allS = {}
    per = collections.defaultdict(set)
    for gm, songs in games.items():
        for s in songs:
            for x in s.get('samples', []):
                allS.setdefault(x['hash'], x); per[gm].add(x['hash'])
    hs = sorted(allS, key=lambda h: allS[h]['size'])
    parent = {h: h for h in hs}
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    env = {h: np.array(allS[h]['env'], float) for h in hs}
    spec = {h: np.array(allS[h]['spec'], float) for h in hs}
    for i, h in enumerate(hs):
        si = allS[h]['size']
        for j in range(i + 1, len(hs)):
            k = hs[j]
            if allS[k]['size'] > si * 1.005 + 1: break
            a, b = env[h], env[k]
            if len(a) != len(b) or a.std() == 0 or b.std() == 0: continue
            if np.corrcoef(a, b)[0, 1] >= 0.995 and np.abs(spec[h] - spec[k]).mean() <= 6:
                parent[find(k)] = find(h)
    return {gm: {find(h) for h in hs_} for gm, hs_ in per.items()}, len(set(find(h) for h in hs)), len(hs)


def tv(a, b):
    keys = set(a) | set(b)
    return 0.5 * sum(abs(a.get(k, 0) - b.get(k, 0)) for k in keys)


def main():
    a = sys.argv[1:]
    name = 'Natsume'
    if '--name' in a: i = a.index('--name'); name = a[i + 1]; del a[i:i + 2]
    othp, othname = None, None
    if '--others' in a: i = a.index('--others'); othp = a[i + 1]; del a[i:i + 2]
    if '--others-name' in a: i = a.index('--others-name'); othname = a[i + 1]; del a[i:i + 2]
    mode, min_songs = None, 3
    for flag, m in (('--pcm-only', 'pcm'), ('--with-psg', 'psg')):
        if flag in a:
            i = a.index(flag); mode = m
            if i + 1 < len(a) and a[i + 1].isdigit(): min_songs = int(a[i + 1]); del a[i + 1]
            del a[i]
    pcm_only = mode == 'pcm'
    keep = {'pcm': lambda s: not psg_used(s), 'psg': lambda s: psg_used(s) and pcm_used(s)}.get(mode)
    global CATS
    if pcm_only: CATS = [c for c in CATS if c[0] not in PSG_CATS]
    natp, mpp, outd = a[:3]
    os.makedirs(outd, exist_ok=True)
    nat, mp = load(natp), load(mpp)
    mp = {k: [s for s in v if s['mp2k']] for k, v in mp.items()}
    mp = {k: v for k, v in mp.items() if v}
    nat_all = {k: len(v) for k, v in nat.items()}
    if keep:
        nat = {k: [s for s in v if keep(s)] for k, v in nat.items()}
        nat = {k: v for k, v in nat.items() if len(v) >= min_songs}
    # the same game dumped twice (e.g. a "[tagged]" re-release of a set, or one credited differently) counts once:
    # keep the set with the most measured songs, then the shorter name
    same = collections.defaultdict(list)
    for k in mp: same[(short(k).lower(), year(k))].append(k)
    dup = [k for ks in same.values() if len(ks) > 1 for k in sorted(ks, key=lambda k: (-len(mp[k]), len(k)))[1:]]
    for k in dup: del mp[k]
    if dup: print('duplicate sets dropped:', len(dup), file=sys.stderr)
    oth = load(othp) if othp else {}
    if keep:
        oth = {k: [s for s in v if keep(s)] for k, v in oth.items()}
        oth = {k: v for k, v in oth.items() if len(v) >= min_songs}
    othset = set(oth)
    mp_all = {k: len(v) for k, v in mp.items()}
    if mode == 'psg':       # each MP2000 game's PSG+PCM songs only
        mp = {k: [s for s in v if keep(s)] for k, v in mp.items()}
        mp = {k: v for k, v in mp.items() if v}
    games = dict(nat); games.update(mp); games.update(oth)
    # the MP2000 games that are ranked: all; (--pcm-only) those with no PSG note in any measured song;
    # (--with-psg) those with at least min_songs PSG+PCM songs
    mpr = {gm for gm in mp if (not pcm_only or not any(psg_used(s) for s in mp[gm])) and (mode != 'psg' or len(mp[gm]) >= min_songs)}
    # ---- per game: medians of song features
    prof, meta = {}, {}
    for gm, songs in games.items():
        vals = collections.defaultdict(list); dists = collections.defaultdict(list); vecs = collections.defaultdict(list)
        cat_of, sc_of = {}, {}
        for s in songs:
            F, D = song_features(s)
            for k, (c, v, sc) in F.items():
                if pcm_only and (c in PSG_CATS or k in PSG_HW): continue
                if k.startswith('_'): vecs[k].append((v, sc)); cat_of[k] = c; continue
                vals[k].append(v); cat_of[k] = c; sc_of[k] = sc
            for k, (c, d, sc) in D.items():
                if pcm_only and (c in PSG_CATS or k in PSG_HW): continue
                dists[k].append(d); cat_of[k] = c; sc_of[k] = sc
        p = {k: float(np.median(v)) for k, v in vals.items()}
        for k, lst in dists.items():
            acc = collections.Counter()
            for d in lst:
                for kk, vv in d.items(): acc[kk] += vv / len(lst)
            p[k] = dict(acc)
        for k, lst in vecs.items():
            w = np.array([x[1] for x in lst], float); v = np.array([x[0] for x in lst])
            p[k] = (v * w[:, None]).sum(0) / w.sum()
        prof[gm] = p
        meta[gm] = dict(songs=len(songs), cat=cat_of, sc=sc_of)
    CAT = {}; SC = {}
    for m in meta.values(): CAT.update(m['cat']); SC.update(m['sc'])
    # ---- sample sharing
    rec, n_rec, n_hash = recordings(games)
    def share(gm, pool):
        mine = rec.get(gm, set())
        if not mine: return None, 0
        others = set().union(*[rec.get(o, set()) for o in pool if o != gm]) if pool else set()
        return len(mine & others) / len(mine), len(mine & others)
    natset = set(nat)
    natrec = set().union(*[rec.get(gm, set()) for gm in natset])
    bydev = collections.defaultdict(list)
    for gm in mp: bydev[developer(gm)].append(gm)
    for gm in games:
        if gm in natset: sh, n = share(gm, natset)
        elif gm in othset: sh, n = share(gm, othset)
        else: sh, n = share(gm, bydev[developer(gm)])
        if sh is not None:
            prof[gm]['recordings shared with the same developer\'s other games'] = sh; CAT['recordings shared with the same developer\'s other games'] = 'share'
            SC['recordings shared with the same developer\'s other games'] = 0.12
        nr = len(rec.get(gm, set()))
        if nr:
            prof[gm]['distinct recordings heard (log2)'] = math.log2(nr); CAT['distinct recordings heard (log2)'] = 'share'; SC['distinct recordings heard (log2)'] = 0.5
        if gm not in natset:
            anyp = [o for o in mp if o != gm]
            meta[gm]['shared_any'] = len(rec.get(gm, set()) & set().union(*[rec.get(o, set()) for o in anyp])) if rec.get(gm) else 0
            meta[gm]['shared_nat'] = len(rec.get(gm, set()) & natrec)
        meta[gm]['n_rec'] = nr; meta[gm]['shared_group'] = n
    # Natsume cross-game sharing detail
    cnt = collections.Counter(r for gm in natset for r in rec.get(gm, set()))
    nat_share = dict(distinct=len(natrec), in2plus=sum(1 for r in natrec if cnt[r] >= 2),
                     max_games=max(cnt.values()) if cnt else 0,
                     per_game={short(gm): dict(recordings=len(rec.get(gm, set())), shared=meta[gm]['shared_group'],
                                              frac=round(prof[gm].get('recordings shared with the same developer\'s other games', 0), 3)) for gm in sorted(natset)})
    pairs = collections.Counter()
    nl = sorted(natset)
    for i, a in enumerate(nl):
        for b in nl[i + 1:]:
            k = len(rec.get(a, set()) & rec.get(b, set()))
            if k: pairs[(short(a), short(b))] = k
    nat_share['pairs'] = [dict(a=a, b=b, shared=k) for (a, b), k in pairs.most_common(40)]
    # ---- Natsume profile (game-weighted mean) and spread
    feats = sorted({k for gm in natset for k in prof[gm]})
    target, spread = {}, {}
    for k in feats:
        vs = [prof[gm][k] for gm in natset if k in prof[gm]]
        if len(vs) < max(3, len(natset) // 3): continue
        if isinstance(vs[0], dict):
            acc = collections.Counter()
            for d in vs:
                for kk, vv in d.items(): acc[kk] += vv / len(vs)
            target[k] = dict(acc); spread[k] = float(np.mean([tv(d, acc) for d in vs]))
        elif isinstance(vs[0], np.ndarray):
            target[k] = np.mean(vs, 0)
        else:
            target[k] = float(np.mean(vs)); spread[k] = float(np.std(vs))
    # categories in which the target has no feature at all have nothing to compare and are left out (GAX plays no PSG
    # note, so nothing describes its PSG ADSR, wave channel or PSG loudness; PSG channel use still counts)
    empty = [c for c, _ in CATS if not any(CAT.get(k) == c for k in target)]
    CATS = [c for c in CATS if c[0] not in empty]
    # ---- distances
    def fdist(p, k):
        t = target[k]
        if k not in p: return MISSING
        v = p[k]
        if k == '_wave_harm':
            a = v / (np.linalg.norm(v) + 1e-9); b = t / (np.linalg.norm(t) + 1e-9)
            return min(CAP, float(np.linalg.norm(a - b)) / 0.2)
        if k == '_wave_shape':
            r = np.corrcoef(v, t)[0, 1] if v.std() > 0 and t.std() > 0 else 0
            return min(CAP, (1 - r) / 0.1)
        if isinstance(t, dict): return min(CAP, tv(v, t) / max(SC[k], spread.get(k, 0)))
        return min(CAP, abs(v - t) / max(SC[k], spread.get(k, 0)))
    def cat_dists(p):
        out = {}
        for c, _ in CATS:
            ks = [k for k in target if CAT.get(k) == c]
            ds = [fdist(p, k) for k in ks]
            out[c] = float(np.sqrt(np.mean(np.square(ds)))) if ds else None
        return out
    rows = []
    for gm in games:
        cd = cat_dists(prof[gm])
        ov = float(np.mean([v for v in cd.values() if v is not None]))
        rows.append(dict(game=gm, natsume=gm in natset, overall=ov, **cd))
    othrows = sorted([r for r in rows if r['game'] in othset], key=lambda r: r['overall'])
    mprows = sorted([r for r in rows if not r['natsume'] and r['game'] not in othset and r['game'] in mpr], key=lambda r: r['overall'])
    natrows = sorted([r for r in rows if r['natsume']], key=lambda r: r['overall'])
    # ---- outputs
    with open(os.path.join(outd, 'ranking.csv'), 'w', newline='') as fo:
        w = csv.writer(fo)
        w.writerow(['rank', 'game', 'year', 'developer', 'songs', 'overall'] + [c for c, _ in CATS] + ['recordings', f'shared with {name} games'])
        for i, r in enumerate(mprows, 1):
            m = meta[r['game']]
            w.writerow([i, short(r['game']), year(r['game']), developer(r['game']), m['songs'], round(r['overall'], 3)] +
                       [None if r[c] is None else round(r[c], 3) for c, _ in CATS] + [m['n_rec'], m.get('shared_nat', 0)])
    def jsonable(v):
        return v.tolist() if isinstance(v, np.ndarray) else v
    feat_rows = {}
    for k in target:
        if k.startswith('_'): continue
        top = mprows[0]['game']
        feat_rows[k] = dict(category=CAT[k], natsume=jsonable(target[k]), natsume_spread=spread.get(k),
                            mp2000_median=(float(np.median([prof[gm][k] for gm in mpr if k in prof[gm]])) if not isinstance(target[k], dict) and any(k in prof[gm] for gm in mpr) else None),
                            per_natsume_game={short(gm): jsonable(prof[gm].get(k)) for gm in sorted(natset)})
    summary = dict(target_name=name, no_target_features=empty, natsume_games=sorted(short(g) for g in natset), natsume_songs=sum(len(v) for v in nat.values()),
                   mp2000_games=len(mpr), mp2000_songs=sum(len(mp[gm]) for gm in mpr),
                   with_psg=dict(min_songs=min_songs, mp2000_all=len(mp_all), mp2000_songs_all=sum(mp_all[gm] for gm in mpr),
                                 target_songs_all={short(k): nat_all[k] for k in sorted(nat_all)},
                                 target_songs_used={short(k): len(v) for k, v in sorted(nat.items())}) if mode == 'psg' else None,
                   pcm_only=dict(min_songs=min_songs, mp2000_all=len(mp),
                                 target_songs_all={short(k): nat_all[k] for k in sorted(nat_all)},
                                 target_songs_used={short(k): len(v) for k, v in sorted(nat.items())}) if pcm_only else None,
                   recordings=dict(distinct=n_rec, distinct_data=n_hash), natsume_sharing=nat_share,
                   wave_natsume=dict(shape=jsonable(target.get('_wave_shape')), harmonics=jsonable(target.get('_wave_harm'))),
                   categories=[dict(key=c, name=n, top=[dict(game=short(r['game']), year=year(r['game']), d=round(r[c], 3))
                                                         for r in sorted(mprows, key=lambda r: (r[c] is None, r[c] or 0))[:15]]) for c, n in CATS],
                   overall=[dict(rank=i, game=short(r['game']), year=year(r['game']), developer=developer(r['game']),
                                 songs=meta[r['game']]['songs'], overall=round(r['overall'], 3),
                                 **{c: (None if r[c] is None else round(r[c], 3)) for c, _ in CATS},
                                 shared_with_natsume=meta[r['game']].get('shared_nat', 0)) for i, r in enumerate(mprows, 1)],
                   natsume_self=[dict(game=short(r['game']), overall=round(r['overall'], 3),
                                     **{c: (None if r[c] is None else round(r[c], 3)) for c, _ in CATS}) for r in natrows],
                   others_name=othname,
                   others=[dict(game=short(r['game']), year=year(r['game']), overall=round(r['overall'], 3),
                                would_rank=1 + sum(m['overall'] < r['overall'] for m in mprows),
                                **{c: (None if r[c] is None else round(r[c], 3)) for c, _ in CATS}) for r in othrows],
                   features=feat_rows,
                   top_detail={short(r['game']): {k: jsonable(prof[r['game']].get(k)) for k in target if not k.startswith('_')} for r in mprows[:10]},
                   top_wave={short(r['game']): dict(shape=jsonable(prof[r['game']].get('_wave_shape')), harmonics=jsonable(prof[r['game']].get('_wave_harm'))) for r in mprows[:10]},
                   nat_overlap=sorted([dict(game=short(gm), shared=meta[gm]['shared_nat'], recordings=meta[gm]['n_rec']) for gm in mpr if meta[gm].get('shared_nat')],
                                      key=lambda x: -x['shared'])[:30])
    json.dump(summary, open(os.path.join(outd, 'summary.json'), 'w'), indent=1)
    print(name, 'games', len(natset), 'mp2000 games', len(mp))
    for r in mprows[:15]:
        print(f"{r['overall']:.3f}", short(r['game'])[:50], ' '.join(f"{c}={r[c]:.2f}" for c, _ in CATS if r[c] is not None))


if __name__ == '__main__':
    main()

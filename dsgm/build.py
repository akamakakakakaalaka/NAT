"""Build the Astro Bot DS GM/GS SoundFont from the final shortlist's instruments.

Inputs: the final shortlist (vibetag.py), each set's instruments (dsinstr.py) and their classification (classify.py
ds), the classifier (GS/XG averages, drum models), the SDATs (fetch_sets.py).

  bank 0     one DS instrument per GM program: Hungarian assignment on the classifier's posterior for the
             program, sample quality (format, rate, loop, length), how central the instrument is to its game's
             music, the game's place in the shortlist, and whether it plays in the game's chosen Astro Bot track;
             at most 4 programs per game so the shortlist as a whole is heard
  banks 1+   the GS/XG variation tones that most GS/XG reference sets have, filled with the remaining DS instruments
             closest to the GS/XG average of that tone
  bank 128   GS drum sets (Standard, Room, Power, Electronic, TR-808, Jazz, Brush, Orchestra) from the DS drum-set
             keys, by drum role and kit style; toms tuned in steps, hi-hats in one exclusive class
Human labels (samplematch.py, optional --human): when an instrument plays the very sample a person put into a GM slot
of a DS soundfont (the uploads, DSoundfont Ultimate), that slot gets a strong bonus, and drum keys follow the key the
person mapped the sample to.
Every pitched zone keeps dsbank's measured root key, so key 60 sounds middle C. Samples are peak-normalised and each
preset's level is set to the GM reference loudness of its program (in the sample data, see scale_zone).
usage: build.py loudness <out.json> <gm.sf2> [gm.sf2 ...]
       build.py <shortlist_final.json> <inst dir> <instcls dir> <classifier.joblib> <sets dir> <ref loudness.json> <out.sf2>
                [--human <samplematch.json>]
"""
import sys, os, json, glob, collections, math, re, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'port', 'kceo_sf'))
import gm, dsbank, sf2
import sdatplay as sp
from fetch_sets import slug

SUSTAINED = {2, 5, 6, 7, 8, 9, 10, 11}                 # families that hold notes: want a loop
PITCHED_FAM = set(range(14)) - {14}
CAP_BANK0 = 6; CAP_ALL = 14                            # presets one game may give bank 0 / the whole font
HUMAN_B = 0.8                                           # bonus for a program a person chose for the same sample


def z(x, lo, hi): return float(np.clip((x - lo) / (hi - lo), 0, 1))


def quality(r):
    q = r['quality']; fm = q['formats']
    if q['psg'] and not fm: f = 0.7
    else: f = max([{'pcm16': 1.0, 'adpcm': 0.8, 'pcm8': 0.55}.get(k, 0.5) for k in fm] or [0.5])
    rate = z(q['rate'] or 16000, 8000, 32728)
    use = 0.6 * z(math.log(1 + r['notes']), 2, 7) + 0.4 * z(r['n_tracks'], 1, 8)
    return 0.5 * f + 0.25 * rate + 0.25 * use


def load_game(e, inst_dir, cls_dir):
    s = slug(e['path']); f = os.path.join(inst_dir, s + '.json'); c = os.path.join(cls_dir, s + '.json')
    if not (os.path.exists(f) and os.path.exists(c)): return None
    I = {r['id']: r for r in json.load(open(f))['instruments']}
    C = {r['id']: r for r in json.load(open(c))['instruments']}
    return s, I, C


class Sources:
    """SDAT banks and their sample caches, shared by every preset that uses them"""
    def __init__(self, sets_dir):
        self.sets = sets_dir; self.sdat = {}; self.bank = {}

    def get(self, s, fn, bid):
        k = (s, fn, bid)
        if k not in self.bank:
            if (s, fn) not in self.sdat:
                self.sdat[(s, fn)] = sp.load_sdat(open(os.path.join(self.sets, s, fn), 'rb').read())
            b = sp.Bank(self.sdat[(s, fn)], bid); self.bank[k] = (b, dsbank.SampleCache(b))
        return self.bank[k]


def cover(ins):
    """a DS instrument only defines the keys its game plays: stretch the zones next to a gap over it, so no key is silent"""
    if ins is None or not ins.zones: return ins
    zs = sorted(ins.zones, key=lambda zn: (zn.keylo, zn.keyhi)); zs[0].keylo = 0; top = zs[0]
    for zn in zs[1:]:
        if zn.keylo > top.keyhi + 1: mid = (top.keyhi + zn.keylo) // 2; top.keyhi = mid; zn.keylo = mid + 1
        if zn.keyhi >= top.keyhi: top = zn
    top.keyhi = 127
    return ins


def holes(preset):
    """MIDI keys a melodic preset plays nothing on"""
    zs = [zn for ins, *_ in preset.layers for zn in ins.zones]
    return [k for k in range(128) if not any(zn.keylo <= k <= zn.keyhi for zn in zs)]


class Maker:
    """DS instrument records -> SF2 instruments (SDAT banks, or the alt sources: XM modules and driver traces)"""
    def __init__(self, src, inst_dir): self.src = src; self.inst_dir = inst_dir; self.alts = {}

    def alt_of(self, r):
        import alt
        d = r['alt']
        if not os.path.isabs(d) and not os.path.exists(d): d = os.path.join(os.path.dirname(os.path.abspath(self.inst_dir)), d)
        if d not in self.alts: self.alts[d] = alt.Alt(d)
        return self.alts[d]

    def make(self, slug_, r, name):
        if r.get('sdat') == 'alt':                                     # XM / emulator-trace source
            A = self.alt_of(r); return cover(A.sf2_instrument(A.instrument(r['prg']), name))
        bank, cache = self.src.get(slug_, r['sdat'], r['bank'])
        return cover(dsbank.sf2_instrument(dsbank.read_instrument(bank.sbnk, r['prg']), cache, name)[0])

    def drum_zones(self, slug_, r, ds_key, key, RP=None, direct=False):
        """the zones of DS drum key `ds_key` placed on GM key `key` (the same sound). direct: a tom that is already the
        right one of its set, not one tom re-pitched over the six keys"""
        import playfix
        if r.get('sdat') == 'alt':
            A = self.alt_of(r); ai = A.instrument(r['prg'])
            ins = A.sf2_instrument(dict(ai, zones=[zz for zz in ai['zones'] if zz['key'] == ds_key]), 'k', drum_map={ds_key: key})
        else:
            bank, cache = self.src.get(slug_, r['sdat'], r['bank']); ds = dsbank.read_instrument(bank.sbnk, r['prg'])
            sub = dsbank.DSInstrument('drum', [zz for zz in ds.zones if zz['key'] == ds_key])
            ins, _ = dsbank.sf2_instrument(sub, cache, 'k', drum_map={ds_key: key})
        if ins is None: return []
        for zn in ins.zones:
            if key in TOM and not direct: zn.gens['overridingRootKey'] = max(0, min(127, zn.gens['overridingRootKey'] - TOM[key]))
            if key in EXCL: zn.gens['exclusiveClass'] = EXCL[key]
            if RP: playfix.drum_zone(zn, key, RP['drums'].get(str(key)))
        return list(ins.zones)


TOM = {41: -7, 43: -5, 45: -3, 47: -1, 48: 1, 50: 3}
EXCL = {42: 1, 44: 1, 46: 1, 71: 2, 72: 2, 73: 3, 74: 3, 78: 4, 79: 4, 80: 5, 81: 5, 86: 6, 87: 6}
CORE = {'kick': 3, 'snare': 3, 'hat_closed': 3, 'hat_open': 2, 'hat_pedal': 1, 'tom': 2, 'crash': 2, 'ride': 1.5, 'rim': 0.5,
        'clap': 0.5, 'ride_bell': 0.3, 'splash': 0.3, 'china': 0.3, 'tambourine': 0.3, 'cowbell': 0.3}


def drum_candidates(games, HU):
    """every key of every DS drum set with the probability of each drum role"""
    dc = []
    for gi, G in enumerate(games):
        for iid, r in G['I'].items():
            c = G['C'].get(iid)
            if r['kind'] != 'drum' or c is None: continue
            q = quality(r); hu = (HU.get(G['slug'], {}).get(str(iid), {}) or {}).get('drum', {})
            for k, v in (c.get('keys') or {}).items():
                role = {n: p for p, n in v['role']}; h = hu.get(str(k))
                if h:                                                  # the role a person gave this very sample
                    tot = sum(h.values()); role = {n: 0.5 * role.get(n, 0.0) + 0.5 * h.get(n, 0) / tot for n in set(role) | set(h)}
                dc.append(dict(g=gi, id=iid, key=int(k), role=role, kit=v['kit'], f0=v.get('f0'), q=q, r=r, human=bool(h)))
    return dc


def kit_map(entries):
    """one DS drum set -> ({GM key: entry}, {GM keys whose sound is already the right tom}): the same key when the set
    follows the GM layout there, else its most likely key for the role"""
    by = {c['key']: c for c in entries}; out = {}; direct = set()
    toms = [k for k in TOM if k in by and by[k]['role'].get('tom', 0) >= 0.3]
    for key, role in gm.ROLE.items():
        if role == 'tom' and len(toms) >= 3:                           # its own set of toms: nearest one, as recorded
            k = min(toms, key=lambda t: (abs(t - key), t)); out[key] = by[k]
            if k == key: direct.add(key)
            continue
        c = by.get(key)
        if c and c['role'].get(role, 0) >= 0.3: out[key] = c; continue
        best = max(entries, key=lambda e: e['role'].get(role, 0))
        if best['role'].get(role, 0) >= 0.45: out[key] = best
    return out, direct


def recording(r, centre=60):
    """how much of a real recording an instrument is, 0-1: seconds per sample, separate samples for separate
    registers, how far notes around `centre` are stretched from their sample's pitch; and whether it is only a
    single repeating wave cycle (or a PSG channel)"""
    q = r['quality']; zs = r.get('zones') or []
    per = q['bytes'] / max(1, q['waves']) * (2 if 'adpcm' in q['formats'] else 1 if 'pcm8' in q['formats'] else 0.5)
    sec = per / max(8000, q['rate'] or 16000); n = len({tuple(zz['src']) for zz in zs if zz['src'][0] == 'pcm'})
    st = []
    for k in range(centre - 14, centre + 20):
        d = [abs(k - zz['root']) for zz in zs if zz['lo'] <= k <= zz['hi'] and zz.get('root') is not None]
        st.append(min(d) if d else 24)
    cyc = bool((q['psg'] and not q['formats']) or sec < 0.035)
    v = 0.4 * z(math.log(max(sec, 1e-3)), math.log(0.08), math.log(1.2)) + 0.3 * z(n, 1, 4) + 0.3 * (1 - z(float(np.mean(st)), 4, 20))
    return (0.0 if cyc else v), cyc


def main(sl_p, inst_dir, cls_dir, model_p, sets_dir, loud_p, out_p, human_p=None):
    from scipy.optimize import linear_sum_assignment
    import classify
    SL = json.load(open(sl_p)); Cl = classify.Classifier(model_p)
    HU = json.load(open(human_p)) if human_p and os.path.exists(human_p) else {}
    loud = json.load(open(loud_p)) if os.path.exists(loud_p) else {}
    rp_p = os.path.join(os.path.dirname(os.path.abspath(loud_p)), 'ref_profile.json')
    RP = json.load(open(rp_p)) if os.path.exists(rp_p) else {}         # how GM / DS GM fonts play (playprofile.py)
    import playfix, casting, ear
    cast_dir = os.path.join(os.path.dirname(os.path.abspath(loud_p)), 'cast')       # casting.py: what the listener heard
    EAR = casting.scores(cast_dir); RATE = casting.ratings(cast_dir); kp_ = os.path.join(cast_dir, 'kits.json')
    KITS_ = json.load(open(kp_))['kits'] if os.path.exists(kp_) else []
    print(len(EAR), 'auditions,', len(KITS_), 'whole drum sets', flush=True)
    games = []
    for e in SL:
        g = load_game(e, inst_dir, cls_dir)
        if g is None: print('no instruments for', e['game']); continue
        w = 1.0 if not str(e['astro_track']).startswith('(bench') else 0.8
        games.append(dict(entry=e, slug=g[0], I=g[1], C=g[2], w=w, fit=e.get('fit') or 0.5))
    # melodic candidates
    cand = []
    for gi, G in enumerate(games):
        tr_used = G['entry'].get('track')
        for iid, r in G['I'].items():
            c = G['C'].get(iid)
            if r['kind'] == 'drum' or c is None or 'logp' not in c: continue
            lp = np.asarray(c['logp'], float); post = np.exp(lp - lp.max()); post /= post.sum()
            hows = [zz.get('how') for zz in r.get('zones') or []]
            pitched = any(h in ('ds-class', 'yin-class', 'psg', 'yin') for h in hows)
            looped = r['quality']['looped'] > 0 or r['quality']['psg'] > 0
            hu = HU.get(G['slug'], {}).get(str(iid), {}); hv = np.zeros(128); hd = 0
            for k, n in (hu.get('mel') or {}).items(): hv[int(k)] += n
            for k, rv in (hu.get('drum') or {}).items(): hd += sum(rv.values())
            if hv.sum() + hd > 0: hv = hv / (hv.sum() + hd); hd = hd / (hd + hv.sum() * 0 + max(1, hd))
            cand.append(dict(g=gi, id=iid, r=r, post=post, q=quality(r), pitched=pitched, looped=looped, human=hv,
                             human_drum=float(hd > 0), human_hits=hu.get('hits', [])[:3],
                             in_track=tr_used in (r.get('tracks') or []), feats={int(k): (v['v'] if v else None)
                                                                                  for k, v in (r.get('features') or {}).items()}))
    print(len(games), 'games,', len(cand), 'melodic candidates')

    def score(c, p, variation=False):
        fam = p // 8; fit = games[c['g']]['w'] * games[c['g']]['fit']
        e = EAR.get((p, games[c['g']]['slug'], int(c['id'])))
        if EAR and not (variation and p >= 112):                       # the listener decides, a real recording helps
            if e is None: return -3.0
            rec, cyc = recording(c['r'], ear.centre(p)); rt = RATE.get((p, games[c['g']]['slug'], int(c['id'])))
            return (0.35 * float(np.clip(-0.6 if rt is None else rt, -1.5, 1.5)) * bool(RATE) + 1.2 * e['score'] + 0.45 * rec + 0.15 * c['q'] + 0.15 * c['post'][p] + 0.25 * c['human'][p] + 0.08 * fit
                    + (0.05 if c['in_track'] else 0) - (0.1 if fam in SUSTAINED and not c['looped'] else 0))
        s = 1.0 * c['post'][p] + 0.35 * c['q'] + 0.25 * fit
        if c['in_track']: s += 0.1
        if fam in SUSTAINED and not c['looped']: s -= 0.25
        if fam in PITCHED_FAM and not c['pitched']: s -= 0.3
        s += HUMAN_B * c['human'][p]
        if c['human_drum'] and fam in PITCHED_FAM: s -= 0.3            # a person used this sample as a drum hit
        return s

    # ---- bank 0: Hungarian with a per-game cap (iterated)
    S0 = np.array([[score(c, p) for c in cand] for p in range(128)])
    banned = np.zeros_like(S0, bool); assign = {}
    for it in range(12):
        S = np.where(banned, -9, S0)
        ri, ci = linear_sum_assignment(-S)
        per = collections.defaultdict(list)
        for p, j in zip(ri, ci): per[cand[j]['g']].append((S[p, j], p, j))
        over = False
        for g, lst in per.items():
            if len(lst) > CAP_BANK0:
                over = True
                for _, p, j in sorted(lst, reverse=True)[CAP_BANK0:]:
                    banned[p, [k for k, c in enumerate(cand) if c['g'] == g]] = True
        assign = {int(p): int(j) for p, j in zip(ri, ci)}
        if not over: break
    used = set(assign.values()); per_game = collections.Counter(cand[j]['g'] for j in used)
    # ---- GS / XG variation tones: the slots most GS/XG reference sets have
    nfont = sum(1 for f in Cl.fonts if f['gsxg'] and f['gm_order'])
    vslots = sorted({(b, p) for (b, p, n), (v, cnt) in Cl.centroids.items() if b not in (0, 128) and n == 1 and cnt >= 0.3 * nfont})
    vnames = variation_names(Cl, vslots)
    rows = []; cols = [k for k in range(len(cand)) if k not in used]
    SV = np.full((len(vslots), len(cols)), -9.0)
    for a, (b, p) in enumerate(vslots):
        for k, j in enumerate(cols):
            c = cand[j]
            if c['post'][p] < 0.02 and gm.family(int(np.argmax(c['post']))) != gm.family(p): continue
            if EAR and p < 112 and (p, games[c['g']]['slug'], int(c['id'])) not in EAR: continue
            d = Cl.gs_distance(c['feats'], b, p)
            SV[a, k] = score(c, p, True) - (0.02 * d if d is not None else 0.2)
    vassign = {}
    if len(vslots) and len(cols):
        ri, ci = linear_sum_assignment(-SV)
        for a, k in zip(ri, ci):
            j = cols[k]
            if SV[a, k] > (1.0 if EAR and vslots[a][1] < 112 else 0.45) and per_game[cand[j]['g']] < CAP_ALL:
                vassign[vslots[a]] = j; per_game[cand[j]['g']] += 1
    # ---- drum kits
    dc = drum_candidates(games, HU); direct = set()
    kits = {}; anchor = {}; by_set = collections.defaultdict(list); slug_g = {G['slug']: gi for gi, G in enumerate(games)}
    for i, c in enumerate(dc): by_set[(c['g'], c['id'])].append(i)
    if KITS_:                                                          # the drum set each kit is built around, one game each
        KS = [0, 16, 24, 25, 32, 8, 40, 48]; free_ = {r['game'] for r in KITS_}
        for K in KS:
            best = max((r for r in KITS_ if r['game'] in free_ and r['slug'] in slug_g),
                       key=lambda r: r['sim'][str(K)] + 0.004 * min(r['cov'], 20) + 0.01 * z(r['rate'], 11000, 32000))
            anchor[K] = best; free_.discard(best['game'])
        print('kits around:', {K: (r['game'], r['cov'], r['sim'][str(K)]) for K, r in anchor.items()}, flush=True)
    anch_keys = set()
    for K in (0, 8, 16, 24, 25, 32, 40, 48):
        taken = set(); kits[K] = {}; inkit = set()
        if K in anchor:
            r = anchor[K]; g = slug_g[r['slug']]; idx = {dc[i]['key']: i for i in by_set[(g, r['id'])]}; inkit.add(g)
            for k, dk in r['keys'].items():
                if dk not in idx: continue
                k = int(k); kits[K][k] = idx[dk]; anch_keys.add((K, k)); taken.add((g, r['id'], dk))
                if k in r['direct']: direct.add((g, r['id'], dk, k))
        for key in sorted(gm.ROLE):
            if key in kits[K]: continue
            role = gm.ROLE[key]
            best = None
            for i, c in enumerate(dc):
                pr = c['role'].get(role, 0.0)
                if pr < 0.2: continue
                s = pr + 0.5 * float(c['kit'].get(str(K), 0.0)) + 0.25 * c['q'] + 0.2 * games[c['g']]['w'] + (0.3 if c['g'] in inkit else 0)
                if (c['g'], c['id'], c['key']) in taken and role != 'tom': s -= 0.4
                if best is None or s > best[0]: best = (s, i)
            if best: kits[K][key] = best[1]; inkit.add(dc[best[1]]['g']); taken.add((dc[best[1]]['g'], dc[best[1]]['id'], dc[best[1]]['key']))
    # ---- write
    src = Sources(sets_dir); presets = []; prov = []
    mk = Maker(src, inst_dir); alt_of = mk.alt_of
    def inst_of(c, name): return mk.make(games[c['g']]['slug'], c['r'], name)
    for p, j in sorted(assign.items()):
        c = cand[j]; ins = inst_of(c, short(gm.GM[p]))
        if ins is None: continue
        gain_zone(ins, loud.get(str(p)))
        presets.append(sf2.Preset(short(gm.GM[p]), 0, p, [(ins, 0, 127, {})]))
        prov.append(dict(bank=0, program=p, name=gm.GM[p], game=games[c['g']]['entry']['game'], sdat_bank=c['r']['bank'],
                         ds_program=c['r']['prg'], posterior=round(float(c['post'][p]), 3), quality=round(c['q'], 2),
                         human=round(float(c['human'][p]), 2), human_source=c['human_hits'][:1]))
    for (b, p), j in sorted(vassign.items()):
        c = cand[j]; nm = short(vnames.get((b, p)) or gm.GM[p]); ins = inst_of(c, nm)
        if ins is None: continue
        gain_zone(ins, loud.get(str(p)))
        presets.append(sf2.Preset(nm, b, p, [(ins, 0, 127, {})]))
        prov.append(dict(bank=b, program=p, name=vnames.get((b, p)), game=games[c['g']]['entry']['game'],
                         sdat_bank=c['r']['bank'], ds_program=c['r']['prg'], posterior=round(float(c['post'][p]), 3)))
    def drum_zones(c, key):
        """the zones of drum candidate c placed on GM key `key` (same sound as in the game)"""
        return mk.drum_zones(games[c['g']]['slug'], c['r'], c['key'], key, RP, direct=(c['g'], c['id'], c['key'], key) in direct)

    def drum_prov(K, key, c, **extra):
        G = games[c['g']]; r = c['r']
        return dict(bank=128, program=K, key=key, name=gm.DRUMS[key], game=G['entry']['game'], sdat_bank=r['bank'],
                    ds_program=r['prg'], ds_key=c['key'], role=gm.ROLE[key], human=c.get('human', False), **extra)

    for K, mp in kits.items():
        zones = []
        for key, i in sorted(mp.items()):
            zs = drum_zones(dc[i], key)
            if not zs: continue
            zones += zs; prov.append(drum_prov(K, key, dc[i]))
        if zones:
            ins = sf2.Instrument(short(gm.KITS[K] + ' Kit'), zones); gain_zone(ins, loud.get('drum'))
            presets.append(sf2.Preset(short(gm.KITS[K]), 128, K, [(ins, 0, 127, {})]))
    normalise_samples(presets)
    import verify, audit, tempfile, shutil                            # tune every zone by how it actually sounds
    ra_p = os.path.join(os.path.dirname(os.path.abspath(loud_p)), 'ref_audit.json')
    RA = json.load(open(ra_p)) if os.path.exists(ra_p) else {}
    HR = RA.get('hold', {}); RD = RA.get('drums', {})
    w = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out_p)))
    try:
        fixes = verify.repair(presets, w, sf2)

        def fails(prog, st):
            if st == 'silent': return True
            if prog >= 112: return False
            if st == 'octave': return prog not in verify.OCT_FREE
            if st == 'off': return prog not in (9, 14, 47, 55)
            return st == 'unpitched' and prog < 96 and prog not in range(8, 16) and prog not in (47, 55)

        def mel_bad(p_, m):
            """why a rendered preset would sound off as program p_: pitch (verify.py), timbre or a held note that
            dies (audit.py) where the GM sound holds"""
            if not m or m.get('silent'): return ['silent']
            why = []
            st = m.get('pitch', 'silent')
            if fails(p_, st): why.append('pitch: ' + st)
            if not EAR and p_ < 112 and 'rank' in m and (m['rank'] >= 15 or (m['rank'] >= 5 and m['fam'] < 0.1)):
                why.append('timbre: closer to ' + gm.GM[m['top']])
            h = m.get('hold'); hr = HR.get(str(p_))
            if gm.family(p_) in audit.HOLD_FAM and h is not None and hr is not None and hr > -12 and h < -20:
                why.append(f'held note dies ({h} dB)')
            elif p_ < 112 and RP:
                r_ = RP['melodic'].get(str(p_), {})
                for f_, t_, lim in (('hold_early', 'at0.7', -20), ('hold_mid', 'at1.4', -35)):
                    v_ = m.get(f_)
                    # gone while 9 in 10 reference fonts still sound and most are not far down
                    if v_ is not None and t_ in r_ and v_ < -55 and r_[t_][0] > -60 and r_[t_][1] > lim:
                        why.append(f"note dies within {t_[2:]} s (GM fonts {r_[t_][1]:.0f} dB)"); break
            return why

        # ---- melodic: a GS variation that sounds off goes (players fall back to bank 0); a GM program takes the
        # first of its next candidates that passes every check
        M = audit.eval_presets(presets, Cl, w, sf2)
        bad = {k: mel_bad(k[1], m) for k, m in M.items()}; bad = {k: v for k, v in bad.items() if v}
        used = set(assign.values()) | set(vassign.values()); swapped = []; dropped = []; kept = []
        for (b, pg), why in sorted(bad.items()):
            if b == 0: continue
            presets[:] = [x for x in presets if not (x.bank == b and x.program == pg)]
            prov[:] = [d for d in prov if not (d['bank'] == b and d['program'] == pg)]; dropped.append((b, pg, why))
        pending = sorted(p_ for (b, p_) in bad if b == 0); tried = {pg: [] for pg in pending}; seen = {pg: set() for pg in pending}
        for depth in (6, 12):                       # the next 6 candidates, then 12 more for a program none of them fit
            trial = []
            for pg in pending:
                pool = [int(j) for j in np.argsort(-S0[pg]) if int(j) not in used and int(j) not in seen[pg]
                        and not banned[pg, j] and per_game[cand[int(j)]['g']] < CAP_ALL][:depth]
                seen[pg] |= set(pool)
                for j in pool:
                    ins = inst_of(cand[j], short(gm.GM[pg]))
                    if ins is None: continue
                    gain_zone(ins, loud.get(str(pg)))
                    trial.append((pg, j, sf2.Preset(short(gm.GM[pg]), 100 + len(trial) % 27, pg, [(ins, 0, 127, {})])))
            if not trial: break
            for x in range(0, len(trial), 27):      # banks 100-126 hold one batch of trial presets
                tb = trial[x:x + 27]; tp = [t[2] for t in tb]; normalise_samples(tp)
                fx2 = verify.repair(tp, w, sf2)
                TM = audit.eval_presets(tp, Cl, w, sf2)
                for pg in sorted({t[0] for t in tb}):
                    if pg not in pending: continue
                    for _, j, pr in [t for t in tb if t[0] == pg]:
                        if j in used: continue
                        why = mel_bad(pg, TM.get((pr.bank, pg)))
                        tried[pg].append((games[cand[j]['g']]['entry']['game'], why))
                        if why: continue
                        rt = [dict(zone=z_, octaves=o, cents=c_) for b_, p_, z_, o, c_ in fx2 if (b_, p_) == (pr.bank, pg)]
                        pr.bank = 0; i = next(k for k, x_ in enumerate(presets) if x_.bank == 0 and x_.program == pg)
                        presets[i] = pr; used.add(j); per_game[cand[j]['g']] += 1; per_game[cand[assign[pg]]['g']] -= 1
                        c = cand[j]
                        for d in prov:
                            if d['bank'] == 0 and d['program'] == pg:
                                d.clear(); d.update(bank=0, program=pg, name=gm.GM[pg], game=games[c['g']]['entry']['game'],
                                                    sdat_bank=c['r']['bank'], ds_program=c['r']['prg'], posterior=round(float(c['post'][pg]), 3),
                                                    quality=round(c['q'], 2), human=round(float(c['human'][pg]), 2),
                                                    human_source=c['human_hits'][:1], replaced='; '.join(bad[(0, pg)]), retuned=rt)
                        swapped.append((pg, bad[(0, pg)], games[c['g']]['entry']['game'])); pending.remove(pg); break
            if not pending: break
        kept = [(pg, bad[(0, pg)], tried[pg]) for pg in pending]
        print('melodic check: swapped', swapped, '| dropped variations', dropped, '| no passing candidate', kept, flush=True)

        # ---- drum keys: the role the key should have, its level and length re GM soundfonts (audit.py)
        def kit_render(kps):
            tmp = os.path.join(w, 'dk.sf2'); sf2.write(tmp, kps, 'drums'); D = audit.drum_render(tmp, [x.program for x in kps], w)
            out = {}
            for (K, key), d in D.items():
                if d is None: out[(K, key)] = None; continue
                r_, _ = Cl.drum_hit(d['v']); out[(K, key)] = dict(d, p_role=float(r_.get(gm.ROLE[key], 0.0)),
                                                                   top=max(r_, key=r_.get))
            return out
        kp = {x.program: x for x in presets if x.bank == 128}
        DR = kit_render(list(kp.values()))

        def balance(D):
            """per kit the median of (key level - GM reference level of the key): the level the kit is balanced at"""
            out = {}
            for K in kp:
                x = [D[(K, k)]['rms'] - RD[str(k)]['level'] for k in range(27, 88)
                     if D.get((K, k)) and RD.get(str(k), {}).get('level') is not None]
                if x: out[K] = float(np.median(x))
            return out
        base = balance(DR)

        def drum_bad(K, key, d):
            """(needs another sample: [why], adjustable: {'atten': dB, 'shorten': seconds})"""
            if d is None: return ['silent'], {}
            own = (K, key) in anch_keys                                # part of the kit's own drum set: kept, only levelled
            ref = RD.get(str(key), {}); why = []; adj = {}
            if d['p_role'] < 0.3 and not own: why.append(f"sounds like {d['top']} (p {gm.ROLE[key]} {d['p_role']:.2f})")
            if ref.get('level') is not None and K in base:
                dl = d['rms'] - base[K] - ref['level']
                if dl < (-20 if own else -9): why.append(f'{dl:.0f} dB too quiet')
                elif dl > (5 if own else 3): adj['atten'] = round(dl - 1, 1)
            rl = (RP.get('drums', {}).get(str(key)) or {}).get('length', ref.get('length'))
            if rl:
                if rl > 0.2 and d['length'] < rl / 4 and not own: why.append(f"too short ({d['length']:.2f} s, GM {rl:.2f} s)")
                elif rl < 0.2 and d['length'] > max(0.25, 3 * rl): adj['shorten'] = round(max(0.08, 1.5 * rl), 3)
            return why, adj

        def drum_score(c, K, role):
            return c['role'].get(role, 0.0) + 0.5 * float(c['kit'].get(str(K), 0.0)) + 0.25 * c['q'] + 0.2 * games[c['g']]['w']

        need = {}
        for (K, key), d in DR.items():
            why, adj = drum_bad(K, key, d)
            if why: need[(K, key)] = why
        # trial kits: trial n holds the n-th next candidate of every key that needs another sample
        tsrc = {}
        for (K, key) in sorted(need):
            role = gm.ROLE[key]; cur = kits[K].get(key)
            pool = sorted((i for i, c in enumerate(dc) if c['role'].get(role, 0.0) >= 0.2 and i != cur),
                          key=lambda i: -drum_score(dc[i], K, role))[:5]
            for n, i in enumerate(pool):
                zs = drum_zones(dc[i], key)
                if zs: tsrc[(n, K, key)] = i
        dswap = []; dkept = []
        if tsrc:
            # trial kit per (n, kit): the n-th next candidate of each of that kit's keys
            tps = []; where = {}
            groups = sorted({(n, K) for (n, K, key) in tsrc})
            free = [x for x in range(128) if x not in kp]                # MIDI programs the real kits leave free
            for gi_, (n, K) in enumerate(groups):
                zs = []
                for (n2, K2, key), i in tsrc.items():
                    if (n2, K2) == (n, K):
                        z_ = drum_zones(dc[i], key); zs += z_; where[(n, K, key)] = free[gi_]
                ins = sf2.Instrument('trial', zs); tps.append(sf2.Preset('trial', 128, free[gi_], [(ins, 0, 127, {})]))
            normalise_samples(tps)
            TR = kit_render(tps)
            dbg = {f'{n}:{K}:{key}': dict(prog=where[(n, K, key)], game=games[dc[i]['g']]['entry']['game'], ds_key=dc[i]['key'],
                                          p_role=None if TR.get((where[(n, K, key)], key)) is None else round(TR[(where[(n, K, key)], key)]['p_role'], 3))
                   for (n, K, key), i in tsrc.items()}
            for (K, key) in sorted(need):
                done = False
                for n in range(5):
                    if (n, K, key) not in where: continue
                    d = TR.get((where[(n, K, key)], key))
                    why, adj = drum_bad(K, key, d)
                    if why or d['p_role'] < 0.5: continue
                    i = tsrc[(n, K, key)]; ins = kp[K].layers[0][0]
                    ins.zones = [zn for zn in ins.zones if zn.keylo != key] + drum_zones(dc[i], key)
                    kits[K][key] = i
                    prov[:] = [x for x in prov if not (x['bank'] == 128 and x['program'] == K and x.get('key') == key)]
                    prov.append(drum_prov(K, key, dc[i], replaced='; '.join(need[(K, key)])))
                    dswap.append((K, key, gm.DRUMS[key], games[dc[i]['g']]['entry']['game'])); done = True; break
                if not done: dkept.append((K, key, gm.DRUMS[key], need[(K, key)]))
        # a variation kit key with no fitting sample of its own takes the Standard kit's (as GS variation kits do)
        ok0 = {key for (K, key) in DR if K == 0 and (0, key) not in need} | {key for K, key, *_ in dswap if K == 0}
        dstd = []
        for K, key, nm, why in list(dkept):
            i0 = kits[0].get(key)
            if K == 0 or i0 is None or key not in ok0: continue
            zs = drum_zones(dc[i0], key)
            if not zs: continue
            ins = kp[K].layers[0][0]; ins.zones = [zn for zn in ins.zones if zn.keylo != key] + zs; kits[K][key] = i0
            prov[:] = [x for x in prov if not (x['bank'] == 128 and x['program'] == K and x.get('key') == key)]
            prov.append(drum_prov(K, key, dc[i0], replaced='; '.join(why) + '; no fitting sample, the Standard kit\'s'))
            dkept.remove((K, key, nm, why)); dstd.append((K, key, nm))
        normalise_samples([kp[K] for K in kp])
        # level and length, on the kits as they now are: attenuate keys that stand out of the kit's balance, fade out
        # keys that ring far longer than a GM kit's
        DR = kit_render(list(kp.values())); base = balance(DR); adjust = {}
        if tsrc:
            for K_, key_, *_ in dswap:
                d_ = DR.get((K_, key_)); dbg[f'after:{K_}:{key_}'] = None if d_ is None else round(d_['p_role'], 3)
            json.dump(dbg, open(os.path.splitext(out_p)[0] + '_drumtrial.json', 'w'), indent=0)
        for (K, key), d in DR.items():
            _, adj = drum_bad(K, key, d)
            if adj: adjust[(K, key)] = adj
        memo = {}
        for (K, key), adj in sorted(adjust.items()):
            ins = kp[K].layers[0][0]
            for zn in ins.zones:
                if zn.keylo != key: continue
                if adj.get('atten'): scale_zone(zn, adj['atten'], memo)
                if adj.get('shorten'):
                    t = adj['shorten'] * 3.2                          # the volume envelope falls 96 dB over its decay
                    zn.gens['decayVolEnv'] = sf2.timecents(t); zn.gens['sustainVolEnv'] = 1440
                    zn.gens['holdVolEnv'] = sf2.timecents(0.001)
                    zn.gens['releaseVolEnv'] = min(zn.gens.get('releaseVolEnv', sf2.timecents(t)), sf2.timecents(t))
            for x in prov:
                if x['bank'] == 128 and x['program'] == K and x.get('key') == key:
                    if adj.get('atten'): x['attenuated_db'] = adj['atten']
                    if adj.get('shorten'): x['shortened_to_s'] = adj['shorten']
        # once levelled: a variation kit key that is still far too quiet or too short takes the Standard kit's, as levelled
        # (not in the Brush and Orchestra kits, whose brushes and concert drums are meant to sound unlike it)
        DR = kit_render(list(kp.values())); base = balance(DR)
        bad2 = {(K, key) for (K, key), d in DR.items() if any('quiet' in y or 'short' in y or y == 'silent' for y in drum_bad(K, key, d)[0])}
        import copy
        for (K, key) in sorted(bad2):
            if K in (0, 40, 48) or (0, key) in bad2 or kits[0].get(key) is None or not DR.get((0, key)): continue
            ins = kp[K].layers[0][0]
            ins.zones = [zn for zn in ins.zones if zn.keylo != key] + \
                        [sf2.Zone(zn.sample, zn.keylo, zn.keyhi, copy.deepcopy(zn.gens), zn.vello, zn.velhi)
                         for zn in kp[0].layers[0][0].zones if zn.keylo == key]
            why = drum_bad(K, key, DR[(K, key)])[0]; i0 = kits[0][key]; kits[K][key] = i0
            prov[:] = [x for x in prov if not (x['bank'] == 128 and x['program'] == K and x.get('key') == key)]
            src0 = next((x for x in prov if x['bank'] == 128 and x['program'] == 0 and x.get('key') == key), {})
            prov.append(drum_prov(K, key, dc[i0], replaced='; '.join(why) + "; the Standard kit's",
                                  **{k_: src0[k_] for k_ in ('attenuated_db', 'shortened_to_s') if k_ in src0}))
            dstd.append((K, key, gm.DRUMS[key]))
        print('drum check: swapped', dswap, '| from the Standard kit', dstd, '| no better sample', dkept, '| level/length adjusted', len(adjust), flush=True)
    finally: shutil.rmtree(w, ignore_errors=True)
    fx = collections.defaultdict(list)
    for b, p_, zi, o, c in fixes: fx[(b, p_)].append(dict(zone=zi, octaves=o, cents=c))
    for d in prov:
        if d['bank'] != 128 and (d['bank'], d['program']) in fx and 'retuned' not in d: d['retuned'] = fx[(d['bank'], d['program'])]
    import belltune, tempfile as tf2_, shutil as sh2_
    w2 = tf2_.mkdtemp()
    try:
        bt = belltune.fix(presets, w2, sf2, os.path.join(cast_dir, 'bells.npz')); print('bells re-tuned (cents):', bt, flush=True)
        for d in prov:
            if (d['bank'], d['program']) in bt: d['bell_tuned_cents'] = bt[(d['bank'], d['program'])]
    finally: sh2_.rmtree(w2, ignore_errors=True)
    if RP:
        import playprofile, tempfile as tf_, shutil as sh_
        wd = tf_.mkdtemp(dir=os.path.dirname(os.path.abspath(out_p)))
        def prof_now():
            tmp = os.path.join(wd, 'pf.sf2'); sf2.write(tmp, presets, 'profile')
            return playprofile.profile(tmp, sorted((p_.bank, p_.program) for p_ in presets if p_.bank != 128), kits=())
        try:
            pf0 = prof_now(); plog, undo = playfix.melodic_fix(presets, pf0, RP['melodic'])
            if undo: print('loops undone:', playfix.check_loops(undo, pf0, prof_now(), plog), flush=True)
            print('play fixes:', len(plog), 'presets |', '; '.join(f'{k}: {", ".join(v)}' for k, v in sorted(plog.items())), flush=True)
            level(presets, loud, os.path.dirname(os.path.abspath(out_p)))
            pf1 = prof_now(); print('whole font turned down', playfix.make_room([x for x in presets if x.bank != 128], pf1, RP['melodic']), 'dB to make room', flush=True)
            lfix = playfix.level_fix(presets, prof_now(), RP['melodic'])
            print('loudness re GM fonts:', lfix, flush=True)
            # a GS sound-effect variation that can hardly be heard is worse than none (players then use bank 0's)
            pf2 = prof_now()['melodic']; loudest = lambda b, p_: max([(v or {}).get('level', -99) for k_, v in (pf2.get(playprofile.slot_key(b, p_)) or {}).items() if k_ in ('48:100', '60:100', '72:100') and v] or [-99])
            usual = float(np.median([loudest(0, p_) for p_ in range(112)])); faint = [(x.bank, x.program) for x in presets if x.bank not in (0, 128) and x.program >= 112 and loudest(x.bank, x.program) < usual - 16]
            presets[:] = [x for x in presets if (x.bank, x.program) not in faint]; prov[:] = [x for x in prov if (x['bank'], x['program']) not in faint]
            print('faint effect variations left out:', faint, flush=True)
        finally: sh_.rmtree(wd, ignore_errors=True)
        for d in prov:
            k_ = playprofile.slot_key(d['bank'], d['program'])
            if d['bank'] != 128 and k_ in plog: d['play_fix'] = plog[k_]
            if d['bank'] != 128 and k_ in lfix: d['gain_db'] = lfix[k_]
    else:
        level(presets, loud, os.path.dirname(os.path.abspath(out_p)))
    # GS Orchestra kit: keys 41-53 are timpani at their own pitch
    tp = next((x for x in presets if x.bank == 0 and x.program == 47), None); ok_ = next((x for x in presets if x.bank == 128 and x.program == 48), None)
    if tp and ok_:
        import copy
        ins = ok_.layers[0][0]; ins.zones = [zn for zn in ins.zones if not 41 <= zn.keylo <= 53]
        for k in range(41, 54):
            for zn in tp.layers[0][0].zones:
                if zn.keylo <= k <= zn.keyhi:
                    g = copy.deepcopy(zn.gens); g['releaseVolEnv'] = max(g.get('releaseVolEnv', -12000), sf2.timecents(4.0)); ins.zones.append(sf2.Zone(zn.sample, k, k, g))
        src0 = next(x for x in prov if x['bank'] == 0 and x['program'] == 47)
        prov[:] = [x for x in prov if not (x['bank'] == 128 and x['program'] == 48 and 41 <= x['key'] <= 53)]
        prov += [dict(bank=128, program=48, key=k, name='Timpani', game=src0['game'], sdat_bank=src0['sdat_bank'], ds_program=src0['ds_program'],
                      ds_key=k, role='timpani', human=False) for k in range(41, 54)]
    if RP:                                                             # with the timpani in place: they are part of the kit's balance
        import playprofile, tempfile as tf3_, shutil as sh3_
        wd = tf3_.mkdtemp(dir=os.path.dirname(os.path.abspath(out_p)))
        try:
            tmp = os.path.join(wd, 'df.sf2'); sf2.write(tmp, presets, 'drums'); kp_n = sorted(x.program for x in presets if x.bank == 128)
            dfix = playfix.drum_fix(presets, playprofile.profile(tmp, [], kits=kp_n)['drums'], RP['drums']); print('drum keys levelled re GM kits:', dfix, flush=True)
        finally: sh3_.rmtree(wd, ignore_errors=True)
        for d in prov:
            if d['bank'] == 128 and f"{d['program']}:{d['key']}" in dfix: d['gain_db'] = dfix[f"{d['program']}:{d['key']}"]
    gaps = {(p_.bank, p_.program): holes(p_) for p_ in presets if p_.bank != 128 and holes(p_)}
    if gaps: raise SystemExit(f'presets with silent keys: {gaps}')
    import polish
    print('polish:', polish.apply(presets), flush=True)
    info = dict(comment='Astro Bot DS GM/GS SoundFont: instruments sampled from the Nintendo DS games of the Astro Bot DS '
                        'shortlist (one to three per track of the fictional soundtrack, and a bench). Pitch- and root-key normalised for GM.')
    sf2.write(out_p, presets, 'Astro Bot DS GM', info)
    json.dump(prov, open(os.path.splitext(out_p)[0] + '_provenance.json', 'w'), indent=1)
    gs_ = collections.Counter(x['game'] for x in prov)
    print(f'wrote {out_p}: {len(presets)} presets ({len(assign)} GM, {sum(x.bank not in (0, 128) for x in presets)} GS variations, {len(kits)} kits),'
          f' {len(gs_)} games contribute')


def short(n): return re.sub(r'\s+', ' ', n)[:20]


def variation_names(Cl, slots):
    want = set(slots); cnt = collections.defaultdict(collections.Counter)
    for f in Cl.fonts:
        if not f['gsxg']: continue
        try: names = json.load(open(f['file'])).get('names') or {}
        except Exception: continue
        for k, n in names.items():
            b, p = map(int, k.split(':'))
            if (b, p) in want and n.strip(): cnt[(b, p)][re.sub(r'\s+', ' ', n.strip())] += 1
    return {k: c.most_common(1)[0][0] for k, c in cnt.items()}


def gain_zone(ins, target):
    ins.target = target


def scale_zone(zn, db, memo):
    """turn a zone down by `db` in its sample data. Levels are set in the samples, not with initialAttenuation:
    FluidSynth applies 0.4 of that generator (EMU8000 compatibility) and players that follow the specification all of
    it, so only sample gain sounds the same everywhere. A sample is copied before it is scaled (others may share it)."""
    if db <= 0: return
    s = zn.sample; k = (id(s), round(db, 2))
    if k not in memo:
        memo[k] = sf2.Sample(s.name, np.clip(np.round(s.pcm.astype(np.float64) * 10 ** (-db / 20)), -32768, 32767),
                             s.rate, s.root, s.corr, s.loop)
    zn.sample = memo[k]


def level(presets, loud, workdir):
    """render every preset (melodic: C4 for 1 s at velocity 100; kits: kick, snare, closed hat) and turn its samples
    down so it plays at the reference loudness of its GM program"""
    import reffeat, tempfile, shutil
    w = tempfile.mkdtemp(dir=workdir)
    try:
        tmp = os.path.join(w, 'lv.sf2'); sf2.write(tmp, presets, 'level')
        mel = [(p.bank, p.program) for p in presets if p.bank != 128]; kits = [p.program for p in presets if p.bank == 128]
        meas = rms_of(tmp, mel, kits, w)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    memo = {}
    for p in presets:
        k = ('drum', p.program) if p.bank == 128 else ('mel', p.bank, p.program)
        m = meas.get(k); ins = p.layers[0][0]
        tgt = loud.get('drum') if p.bank == 128 else loud.get(str(p.program))
        if m is None or tgt is None: continue
        db = min(60.0, m - tgt)
        for zn in ins.zones: scale_zone(zn, db, memo)


def rms_of(sf_path, mel, kits, w):
    """{('mel', bank, prog) | ('drum', kit): RMS dBFS} at velocity 100"""
    import reffeat
    out = {}
    for i in range(0, len(mel), 100):
        mid = os.path.join(w, 'l.mid'); wav = os.path.join(w, 'l.wav')
        plan = reffeat.midi_for(mel[i:i + 100], [], mid); a = reffeat.render(sf_path, mid, wav)
        for kind, b, p, n, t in plan:
            if n != 60: continue
            seg = a[int(t * reffeat.SR):int((t + 1.0) * reffeat.SR)].astype(np.float64) / 32768
            if len(seg) and np.abs(seg).max() > 1e-4: out[('mel', b, p)] = float(10 * np.log10(np.mean(seg ** 2) + 1e-12))
    for i in range(0, len(kits), 6):
        mid = os.path.join(w, 'k.mid'); wav = os.path.join(w, 'k.wav')
        plan = reffeat.midi_for([], kits[i:i + 6], mid); a = reffeat.render(sf_path, mid, wav)
        acc = collections.defaultdict(list)
        for kind, b, p, n, t in plan:
            if n not in (36, 38, 42): continue
            seg = a[int(t * reffeat.SR):int((t + 0.3) * reffeat.SR)].astype(np.float64) / 32768
            if len(seg) and np.abs(seg).max() > 1e-4: acc[p].append(10 * np.log10(np.mean(seg ** 2) + 1e-12))
        for p, v in acc.items(): out[('drum', p)] = float(np.mean(v))
    return out


def reference_loudness(sf_paths, out_p):
    """GM loudness targets: mean C4 / drum RMS of well-balanced GM soundfonts, per program"""
    import tempfile, shutil
    acc = collections.defaultdict(list)
    for f in sf_paths:
        w = tempfile.mkdtemp()
        try: m = rms_of(f, [(0, p) for p in range(128)], [0], w)
        finally: shutil.rmtree(w, ignore_errors=True)
        ref = np.median([v for k, v in m.items() if k[0] == 'mel'])
        for k, v in m.items(): acc['drum' if k[0] == 'drum' else str(k[2])].append(v - ref)
    res = {k: round(float(np.mean(v)) - 20.0, 2) for k, v in acc.items()}      # median program at -20 dBFS
    json.dump(res, open(out_p, 'w'), indent=0); return res


def normalise_samples(presets):
    seen = set()
    for p in presets:
        for ins, *_ in p.layers:
            for zn in ins.zones:
                s = zn.sample
                if id(s) in seen: continue
                seen.add(id(s)); pk = np.abs(s.pcm.astype(np.int32)).max()
                if 0 < pk < 29000: s.pcm = np.clip(s.pcm.astype(np.float64) * (29000.0 / pk), -32768, 32767).astype(np.int16)


if __name__ == '__main__':
    if sys.argv[1] == 'loudness': print(reference_loudness(sys.argv[3:], sys.argv[2]))
    else:
        a = sys.argv[1:]; hp = None
        if '--human' in a: i = a.index('--human'); hp = a[i + 1]; del a[i:i + 2]
        main(*a[:7], human_p=hp)

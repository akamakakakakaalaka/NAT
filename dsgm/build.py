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
preset's level is set to the GM reference loudness of its program (initialAttenuation).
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
CAP_BANK0 = 4; CAP_ALL = 8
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


def main(sl_p, inst_dir, cls_dir, model_p, sets_dir, loud_p, out_p, human_p=None):
    from scipy.optimize import linear_sum_assignment
    import classify
    SL = json.load(open(sl_p)); Cl = classify.Classifier(model_p)
    HU = json.load(open(human_p)) if human_p and os.path.exists(human_p) else {}
    loud = json.load(open(loud_p)) if os.path.exists(loud_p) else {}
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

    def score(c, p):
        fam = p // 8; s = 1.0 * c['post'][p] + 0.35 * c['q'] + 0.25 * games[c['g']]['w'] * games[c['g']]['fit']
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
            d = Cl.gs_distance(c['feats'], b, p)
            SV[a, k] = score(c, p) - (0.02 * d if d is not None else 0.2)
    vassign = {}
    if len(vslots) and len(cols):
        ri, ci = linear_sum_assignment(-SV)
        for a, k in zip(ri, ci):
            j = cols[k]
            if SV[a, k] > 0.45 and per_game[cand[j]['g']] < CAP_ALL:
                vassign[vslots[a]] = j; per_game[cand[j]['g']] += 1
    # ---- drum kits
    dc = []
    for gi, G in enumerate(games):
        for iid, r in G['I'].items():
            c = G['C'].get(iid)
            if r['kind'] != 'drum' or c is None: continue
            q = quality(r)
            hu = (HU.get(G['slug'], {}).get(str(iid), {}) or {}).get('drum', {})
            for k, v in (c.get('keys') or {}).items():
                role = {n: p for p, n in v['role']}
                h = hu.get(str(k))
                if h:                                                  # the role a person gave this very sample
                    tot = sum(h.values())
                    role = {n: 0.5 * role.get(n, 0.0) + 0.5 * h.get(n, 0) / tot for n in set(role) | set(h)}
                dc.append(dict(g=gi, id=iid, key=int(k), role=role, kit=v['kit'], f0=v.get('f0'), q=q, r=r, human=bool(h)))
    kits = {}
    for K in (0, 8, 16, 24, 25, 32, 40, 48):
        taken = set(); kits[K] = {}
        for key in sorted(gm.ROLE):
            role = gm.ROLE[key]
            best = None
            for i, c in enumerate(dc):
                pr = c['role'].get(role, 0.0)
                if pr < 0.2: continue
                s = pr + 0.5 * float(c['kit'].get(str(K), 0.0)) + 0.25 * c['q'] + 0.2 * games[c['g']]['w']
                if (c['g'], c['id'], c['key']) in taken and role != 'tom': s -= 0.4
                if best is None or s > best[0]: best = (s, i)
            if best: kits[K][key] = best[1]; taken.add((dc[best[1]]['g'], dc[best[1]]['id'], dc[best[1]]['key']))
    # ---- write
    src = Sources(sets_dir); presets = []; prov = []
    alts = {}
    def alt_of(r):
        import alt
        d = r['alt']
        if not os.path.isabs(d) and not os.path.exists(d): d = os.path.join(os.path.dirname(os.path.abspath(inst_dir)), d)
        if d not in alts: alts[d] = alt.Alt(d)
        return alts[d]
    def inst_of(c, name):
        G = games[c['g']]; r = c['r']
        if r.get('sdat') == 'alt':                                     # XM / emulator-trace source
            A = alt_of(r); return A.sf2_instrument(A.instrument(r['prg']), name)
        bank, cache = src.get(G['slug'], r['sdat'], r['bank'])
        ds = dsbank.read_instrument(bank.sbnk, r['prg'])
        ins, info = dsbank.sf2_instrument(ds, cache, name)
        return ins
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
    TOM = {41: -7, 43: -5, 45: -3, 47: -1, 48: 1, 50: 3}
    EXCL = {42: 1, 44: 1, 46: 1, 71: 2, 72: 2, 73: 3, 74: 3, 78: 4, 79: 4, 80: 5, 81: 5, 86: 6, 87: 6}
    for K, mp in kits.items():
        zones = []
        for key, i in sorted(mp.items()):
            c = dc[i]; G = games[c['g']]; r = c['r']
            if r.get('sdat') == 'alt':
                A = alt_of(r); ai = A.instrument(r['prg'])
                ins = A.sf2_instrument(dict(ai, zones=[zz for zz in ai['zones'] if zz['key'] == c['key']]), 'k', drum_map={c['key']: key})
            else:
                bank, cache = src.get(G['slug'], r['sdat'], r['bank'])
                ds = dsbank.read_instrument(bank.sbnk, r['prg'])
                sub = dsbank.DSInstrument('drum', [zz for zz in ds.zones if zz['key'] == c['key']])
                ins, _ = dsbank.sf2_instrument(sub, cache, 'k', drum_map={c['key']: key})
            if ins is None: continue
            for zn in ins.zones:
                if key in TOM: zn.gens['overridingRootKey'] = max(0, min(127, zn.gens['overridingRootKey'] - TOM[key]))
                if key in EXCL: zn.gens['exclusiveClass'] = EXCL[key]
                zones.append(zn)
            prov.append(dict(bank=128, program=K, key=key, name=gm.DRUMS[key], game=G['entry']['game'], sdat_bank=r['bank'],
                             ds_program=r['prg'], ds_key=c['key'], role=gm.ROLE[key], human=c.get('human', False)))
        if zones:
            ins = sf2.Instrument(short(gm.KITS[K] + ' Kit'), zones); gain_zone(ins, loud.get('drum'))
            presets.append(sf2.Preset(short(gm.KITS[K]), 128, K, [(ins, 0, 127, {})]))
    normalise_samples(presets)
    import verify, tempfile, shutil                                   # tune every zone by how it actually sounds
    w = tempfile.mkdtemp(dir=os.path.dirname(os.path.abspath(out_p)))
    try:
        fixes = verify.repair(presets, w, sf2)
        # a preset that still does not sound where it is played: a GS variation goes (players fall back to bank 0);
        # a GM program takes the next candidate for it that does
        def fails(prog, st):
            if st == 'silent': return True
            if prog >= 112: return False
            if st in ('off', 'octave'): return prog not in (9, 14, 47, 55)
            return st == 'unpitched' and prog < 96 and prog not in range(8, 16) and prog not in (47, 55)
        status = verify.check(presets, w, sf2)
        used = set(assign.values()) | set(vassign.values()); swapped = []; dropped = []; kept = []
        for (b, pg), st in sorted(status.items()):
            if not fails(pg, st): continue
            i = next(k for k, x in enumerate(presets) if x.bank == b and x.program == pg)
            if b != 0:
                del presets[i]; prov[:] = [d for d in prov if not (d['bank'] == b and d['program'] == pg)]; dropped.append((b, pg, st)); continue
            tried = []
            pool = [int(j) for j in np.argsort(-S0[pg]) if int(j) not in used and not banned[pg, j]
                    and per_game[cand[int(j)]['g']] < CAP_ALL]
            for j in pool[:4]:
                c = cand[j]; ins = inst_of(c, short(gm.GM[pg]))
                if ins is None: continue
                gain_zone(ins, loud.get(str(pg))); np_ = sf2.Preset(short(gm.GM[pg]), 0, pg, [(ins, 0, 127, {})])
                normalise_samples([np_]); fx2 = verify.repair([np_], w, sf2, passes=2)
                st2 = verify.check([np_], w, sf2).get((0, pg), 'silent'); tried.append((games[c['g']]['entry']['game'], st2))
                if fails(pg, st2): continue
                presets[i] = np_; used.add(j); per_game[cand[j]['g']] += 1; per_game[cand[assign[pg]]['g']] -= 1
                for d in prov:
                    if d['bank'] == 0 and d['program'] == pg:
                        d.update(game=games[c['g']]['entry']['game'], sdat_bank=c['r']['bank'], ds_program=c['r']['prg'],
                                 posterior=round(float(c['post'][pg]), 3), quality=round(c['q'], 2),
                                 human=round(float(c['human'][pg]), 2), human_source=c['human_hits'][:1],
                                 replaced=st, retuned=[dict(zone=z, octaves=o, cents=c_) for _, _, z, o, c_ in fx2])
                swapped.append((pg, st, games[c['g']]['entry']['game'])); break
            else: kept.append((pg, st, tried))
        print('pitch check: swapped', swapped, '| dropped variations', dropped, '| no passing candidate', kept, flush=True)
    finally: shutil.rmtree(w, ignore_errors=True)
    fx = collections.defaultdict(list)
    for b, p_, zi, o, c in fixes: fx[(b, p_)].append(dict(zone=zi, octaves=o, cents=c))
    for d in prov:
        if d['bank'] != 128 and (d['bank'], d['program']) in fx: d['retuned'] = fx[(d['bank'], d['program'])]
    level(presets, loud, os.path.dirname(os.path.abspath(out_p)))
    info = dict(comment='Astro Bot DS GM/GS SoundFont: instruments sampled from the Nintendo DS games of the Astro Bot DS '
                        'shortlist (one per track of the fictional soundtrack). Pitch- and root-key normalised for GM.')
    sf2.write(out_p, presets, 'Astro Bot DS GM', info)
    json.dump(prov, open(os.path.splitext(out_p)[0] + '_provenance.json', 'w'), indent=1)
    gs_ = collections.Counter(x['game'] for x in prov)
    print(f'wrote {out_p}: {len(presets)} presets ({len(assign)} GM, {len(vassign)} GS variations, {len(kits)} kits),'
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


def level(presets, loud, workdir):
    """render every preset (melodic: C4 for 1 s at velocity 100; kits: kick, snare, closed hat) and set its
    instrument's initialAttenuation so it plays at the reference loudness of its GM program"""
    import reffeat, tempfile, shutil
    w = tempfile.mkdtemp(dir=workdir)
    try:
        tmp = os.path.join(w, 'lv.sf2'); sf2.write(tmp, presets, 'level')
        mel = [(p.bank, p.program) for p in presets if p.bank != 128]; kits = [p.program for p in presets if p.bank == 128]
        meas = rms_of(tmp, mel, kits, w)
    finally:
        shutil.rmtree(w, ignore_errors=True)
    for p in presets:
        k = ('drum', p.program) if p.bank == 128 else ('mel', p.bank, p.program)
        m = meas.get(k); ins = p.layers[0][0]
        tgt = loud.get('drum') if p.bank == 128 else loud.get(str(p.program))
        if m is None or tgt is None: continue
        att = int(round((m - tgt) * 10))                       # centibels
        if att > 0: ins.gens['initialAttenuation'] = min(960, att)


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

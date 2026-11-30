"""Description-based mapping of every GM / GS / XG preset and every drum-kit key onto the KCEO sounds.
Each slot is described in words (presets.py: what the instrument is and how it must sound whatever the bit depth,
length or effects of a sample) with an ordered list of the sound labels that fit it. Each KCEO sound has a label from
labels2.py (what it is), its articulation (held / decaying / short), brightness, the register the games play it in
and its true pitch (pitchfix.py). A slot takes the sound that fits its description best; when several sounds of the
same kind sit at different pitches, the slot is split into low / mid / high key ranges, each played by the sample
whose own pitch is nearest. Variations add layers (detuned copy, octave, "A+B" combinations).
Drum keys take hits the same way; pitched families on a kit (toms, congas, bongos, timbales, agogos, wood blocks,
cuicas, triangles, whistles, guiros) share one sound tuned per key unless the games give distinct ones.
The PSG (pulse duties, the engines' wave patterns, LFSR noise) is part of the pool for the synth and chip slots.
usage: match.py <work dir> <out map.json> <out doc.md>"""
import sys, os, json, math, collections, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import presets
from labels2 import FAMILY

SKIP = {'International Superstar Soccer'}
NOTE = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
nn = lambda m: f'{NOTE[int(round(m)) % 12]}{int(round(m)) // 12 - 1}'


# ---------------------------------------------------------------- the pool
def load_pool(W):
    cat = json.load(open(os.path.join(W, 'cat', 'catalogue.json')))
    L = json.load(open(os.path.join(W, 'labels_auto.json'))); N = json.load(open(os.path.join(W, 'labels.json')))
    D = json.load(open(os.path.join(W, 'descriptors.json')))
    pool = {}
    for h, x in L.items():
        lab = N[h]
        if lab['label'] == 'silence': continue
        keys = [k for k in x['keys'] if cat['pcm'][k]['game'] not in SKIP]
        if not keys: continue
        k0 = max(keys, key=lambda k: (cat['pcm'][k]['notes'], cat['pcm'][k]['rate']))
        e = cat['pcm'][k0]; d = D.get(h, {})
        looped = bool(e['looped'])
        dec = d.get('own_decay_s'); l5 = d.get('lvl_0.5')
        if looped and dec is None and (l5 is None or l5 > -12): art = 'sustain'
        elif dec is not None and dec < 0.25 and not looped: art = 'short'
        else: art = 'decay'
        if x['pitched'] and lab['family'] not in ('drum', 'voice_sfx'):
            sl = d.get('slope_db_oct'); bright = float(np.clip(((sl if sl is not None else -12) + 24) / 24, 0, 1))
        else:
            c = d.get('centroid') or 1000; bright = float(np.clip(math.log2(max(c, 200) / 200) / math.log2(40), 0, 1))
        pool[h] = dict(id=h, kind='pcm', key=k0, keys=keys, label=lab['label'], alt=lab['alt'], family=lab['family'], why=lab['why'],
                       art=art, bright=round(bright, 2), root=float(e['root']), rate=e['rate'], looped=looped, noise=d.get('noise') or 0.0,
                       lo=x['range'], med=float(x['median']), pitched=bool(x['pitched']), notes=int(sum(cat['pcm'][k]['notes'] for k in keys)),
                       games=sorted({cat['pcm'][k]['game'] for k in keys}), length=x['length_s'],
                       reg=(e['midi_lo'] if e['midi_lo'] is not None else e['root'] - 6, e['midi_hi'] if e['midi_hi'] is not None else e['root'] + 6))
    # the PSG, pooled over the games
    pul = collections.Counter(); wav = collections.Counter(); noi = collections.Counter(); wave_pat = {}
    for k, e in cat['pulse'].items():
        if e['game'] in SKIP: continue
        pul[k.split(':')[1][0]] += e['notes']
    for k, e in cat['wave'].items():
        if e['game'] in SKIP or not e.get('pattern'): continue
        wav[e['pattern']] += e['notes']
    for k, e in cat['noise'].items():
        if e['game'] in SKIP: continue
        noi[k.split(':')[1][:2]] += e['notes']
    for duty, n in pul.items():
        b = {'0': 0.9, '1': 0.75, '2': 0.6, '3': 0.75}[duty]
        pool[f'psg:pulse{duty}'] = dict(id=f'psg:pulse{duty}', kind='pulse', key=duty, label='pulse_psg',
                                        alt=['square_lead'] if duty == '2' else ['saw_lead'], family='synth', why=f'Game Boy pulse, duty {[12.5, 25, 50, 75][int(duty)]} %',
                                        art='sustain', bright=b, root=69.0, rate=28160, looped=True, med=72.0, pitched=True, notes=n,
                                        games=[], length=1.0, reg=(36, 96))
    for i, (pat, n) in enumerate(wav.most_common(8)):
        v = np.array([int(c, 16) for c in pat], float) - 7.5
        S = np.abs(np.fft.rfft(v))[1:9] + 1e-9; sl = np.polyfit(np.log2(np.arange(1, 9)), 20 * np.log10(S / S.max()), 1)[0]
        pool[f'psg:wave{i}'] = dict(id=f'psg:wave{i}', kind='wave', key=pat, label='wave_psg', alt=['bass_synth', 'sine_lead'], family='synth',
                                    why=f'Game Boy wave channel, pattern {pat}', art='sustain', bright=round(float(np.clip((sl + 24) / 24, 0, 1)), 2),
                                    root=69.0, rate=28160, looped=True, med=55.0, pitched=True, notes=n, games=[], length=1.0, reg=(24, 84))
    for nr, n in noi.most_common(12):
        v = int(nr, 16); s = v >> 4; r = v & 7; w7 = (v >> 3) & 1
        clock = 524288.0 / (r if r else 0.5) / (2 ** (s + 1))
        b = float(np.clip(math.log2(max(clock, 100) / 100) / 12, 0, 1))
        pool[f'psg:noise{nr}'] = dict(id=f'psg:noise{nr}', kind='noise', key=nr, label='noise_psg', alt=['hat_closed', 'snare_e'] if b > 0.6 else ['snare_e', 'kick'],
                                      family='drum', why=f'Game Boy noise, NR43={nr} ({"7-bit, metallic" if w7 else "15-bit"}, clock {clock:.0f} Hz)',
                                      art='short', bright=round(b, 2), root=60.0, rate=32768, looped=True, med=60.0, pitched=False, notes=n,
                                      games=[], length=1.0, reg=(60, 60))
    return pool, cat


# ---------------------------------------------------------------- scoring
def tag_score(tags, s):
    if s['label'] in tags: return 10.0 - 1.5 * tags.index(s['label']), 'its label'
    al = [tags.index(a) for a in s['alt'] if a in tags]
    if al: return 5.0 - 1.0 * min(al), 'a near label'
    fams = [FAMILY.get(t) for t in tags if FAMILY.get(t)]
    if fams and s['family'] == fams[0]: return 2.0, 'the same family'
    return None, None


def art_fit(want, s):
    if want in ('sustain', 'swell'):
        if s['art'] == 'sustain': return 0.0
        return -3.0 if s['art'] == 'decay' else -5.0
    if want == 'decay': return 0.0 if s['art'] in ('decay', 'short') else -1.5
    if want in ('short', 'perc'): return 0.0 if s['art'] in ('short', 'decay') else -2.0
    return 0.0


def reg_fit(reg, s):
    """the register the games play the sound in vs. the slot's, and how far the sample must be transposed: a sample
    stretched over two octaves or more from its own pitch no longer sounds like itself"""
    lo, hi = reg; slo, shi = s['reg']
    ov = max(0.0, min(hi, shi + 7) - max(lo, slo - 7))
    centre = (lo + hi) / 2
    return 1.5 * ov / max(12.0, hi - lo) - 0.35 * max(0, abs(s['root'] - centre) - 10)


def score(d, s):
    t, why = tag_score(d['tags'], s)
    if t is None: return None, None
    sc = t + art_fit(d['art'], s) - 3.0 * abs(d['bright'] - s['bright']) + 0.35 * math.log10(1 + s['notes'])
    if s['kind'] == 'pcm':
        sc += reg_fit(d['reg'], s) if isinstance(d['reg'], tuple) else 0.0
        if s['rate'] < 9000: sc -= 1.0
        if s['family'] not in ('drum', 'voice_sfx') and not d['tags'][0].startswith(('sfx', 'noise')):
            sc -= 4.0 * max(0.0, s.get('noise', 0) - 0.5)        # a noisy hit is no melodic instrument
    return sc, why


def zones_for(d, cands):
    """best sound, plus same-label sounds at other pitches for low / mid / high ranges"""
    best_s, best_sc, why = cands[0]
    if best_s['kind'] != 'pcm' or not best_s['pitched']:
        return [dict(sound=best_s['id'], lo=0, hi=127, root=best_s['root'], score=round(best_sc, 2), why=why)]
    same = [(s, sc) for s, sc, _ in cands if s['kind'] == 'pcm' and s['pitched'] and s['label'] == best_s['label'] and sc >= best_sc - 2.5]
    roots = {}
    for s, sc in same:                                    # one per pitch area, the better-scoring wins
        b = round(s['root'] / 9)
        if b not in roots or sc > roots[b][1]: roots[b] = (s, sc)
    picks = sorted(roots.values(), key=lambda x: -x[1])[:6]
    if len(picks) > 3:                                     # keep the best plus the widest spread
        picks = sorted(picks, key=lambda x: x[0]['root'])
        keep = {id(picks[0]), id(picks[-1]), id(max(picks, key=lambda x: x[1]))}
        mid = [p for p in picks if id(p) not in keep]
        picks = [p for p in picks if id(p) in keep]
        while len(picks) < 3 and mid: picks.append(mid.pop(len(mid) // 2))
    picks = sorted(picks, key=lambda x: x[0]['root'])
    if best_s['id'] not in [p[0]['id'] for p in picks]: picks = [(best_s, best_sc)]
    zs = []
    for i, (s, sc) in enumerate(picks):
        lo = 0 if i == 0 else int(round((picks[i - 1][0]['root'] + s['root']) / 2)) + 1
        hi = 127 if i == len(picks) - 1 else int(round((s['root'] + picks[i + 1][0]['root']) / 2))
        zs.append(dict(sound=s['id'], lo=lo, hi=hi, root=s['root'], score=round(sc, 2),
                       why=(why if s is best_s else f'same kind ({s["label"]}) recorded at {nn(s["root"])}')))
    return zs


# where the games have none of a slot's own instruments, the next-closest instruments (by how they are played) come after
FALLBACK = {24: ['guitar_clean', 'bass_pick', 'piano'], 25: ['bass_pick', 'piano'], 26: ['bass_pick', 'piano'], 27: ['bass_pick', 'piano'],
            28: ['pizzicato', 'bass_pick'], 46: ['guitar_clean', 'piano', 'bass_pick'], 104: ['bass_pick'], 105: ['bass_pick', 'pizzicato'],
            107: ['guitar_clean', 'piano'], 58: ['brass_section']}


def melodic(slot_names, pool):
    out = {}
    for k, names in sorted(slot_names.items(), key=lambda kv: tuple(map(int, kv[0].split(':')))):
        bank, prog = map(int, k.split(':'))
        if bank == 128: continue
        name = names[0]
        d = presets.describe(name, bank, prog)
        d['tags'] = d['tags'] + [t for t in FALLBACK.get(prog, []) if t not in d['tags']]
        if d.get('kit'):
            out[k] = dict(name=name, desc=d['desc'], kit=True); continue
        cands = []
        for s in pool.values():
            sc, why = score(d, s)
            if sc is not None: cands.append((s, sc, why))
        if not cands:            # nothing of the kind: the nearest articulation and brightness among the melodic sounds
            for s in pool.values():
                if s['family'] in ('drum', 'voice_sfx') and not d['tags'][0].startswith('sfx'): continue
                cands.append((s, art_fit(d['art'], s) - 3 * abs(d['bright'] - s['bright']) + 0.2 * math.log10(1 + s['notes']), 'closest articulation / brightness'))
        cands.sort(key=lambda c: -c[1])
        zs = zones_for(d, cands)
        layers = []
        if d.get('layer') == 'detune': layers.append(dict(of='main', tune_cents=+8, pan=+25, gain_db=-3, why='detuned copy'))
        if d.get('layer') == 'octave': layers.append(dict(of='main', tune_semis=12, gain_db=-6, why='octave layer'))
        if d.get('layer') == 'combo':
            sec = d.get('second', 'strings'); d2 = dict(presets.describe(name, bank, prog)); d2['tags'] = [sec] + [t for t in presets.P[prog]['tags'] if t != sec]
            d2['art'] = 'sustain' if sec in ('strings', 'choir', 'pad', 'organ', 'brass_section', 'flute') else d2['art']
            c2 = sorted(((s, *score(d2, s)) for s in pool.values() if score(d2, s)[0] is not None and s['label'] == sec), key=lambda c: -c[1])
            if c2: layers.append(dict(of='second', sound=c2[0][0]['id'], root=c2[0][0]['root'], gain_db=-5, why=f'second voice: {sec}'))
        out[k] = dict(name=name, desc=d['desc'], tags=d['tags'], art=d['art'], reg=d['reg'], bright=d['bright'], zones=zs, layers=layers,
                      runners_up=[(c[0]['id'], c[0]['label'], round(c[1], 2)) for c in cands[1:5]])
    return out


# ---------------------------------------------------------------- drum kits
FAMILIES = {'tom': [41, 43, 45, 47, 48, 50], 'bongo': [60, 61], 'conga': [62, 63, 64], 'timbale': [65, 66], 'agogo': [67, 68],
            'woodblock': [76, 77], 'cuica': [78, 79], 'triangle': [80, 81], 'whistle': [71, 72], 'guiro': [73, 74]}
TUNE = {41: -10, 43: -7, 45: -4, 47: -1, 48: 2, 50: 5, 60: 3, 61: -2, 62: 2, 63: 5, 64: -1, 65: 2, 66: -3, 67: 3, 68: -2,
        76: 3, 77: -2, 78: 3, 79: -2, 80: 0, 81: 0, 71: 0, 72: 0, 73: 0, 74: 0}


def drums(slot_names, pool, melodic_map):
    kits = {}
    hits = [s for s in pool.values() if s['family'] in ('drum', 'voice_sfx') or s['kind'] == 'noise']
    kit_slots = [(k, v[0]) for k, v in slot_names.items() if k.startswith('128:')]
    kit_slots += [(k, v['name']) for k, v in melodic_map.items() if v.get('kit')]
    for k, kname in sorted(kit_slots, key=lambda kv: tuple(map(int, kv[0].split(':')))):
        keys = {}
        fam_pick = {}
        for note in range(27, 88):
            d = presets.describe_key(kname, note)
            if note < 35 and not re.search(r'GS|88|SC|Standard|Room|Power|Electro|Jazz|Brush|Orch', kname): pass
            cands = []
            for s in hits:
                t, why = tag_score(d['tags'], s)
                if t is None: continue
                sc = t - 3.0 * abs(d['bright'] - s['bright']) + 0.3 * math.log10(1 + s['notes'])
                if s['kind'] == 'pcm' and s['length'] > 2.5 and not any(x in d['tags'][:1] for x in ('crowd', 'applause', 'voice_shout', 'sfx_misc')): sc -= 3
                cands.append((s, sc, why))
            if not cands: continue
            cands.sort(key=lambda c: -c[1])
            fam = next((f for f, ns in FAMILIES.items() if note in ns), None)
            tune = 0
            if fam:
                # distinct sounds of the family's kind, ordered by pitch, if the games have them; else one, tuned per key
                lab0 = cands[0][0]['label']
                if fam not in fam_pick:
                    same = [c for c in cands if c[0]['label'] == lab0 and c[1] >= cands[0][1] - 2]
                    fam_pick[fam] = sorted(same[:len(FAMILIES[fam])], key=lambda c: -(c[0]['root'] if c[0]['pitched'] else 60))
                fp = fam_pick[fam]; idx = FAMILIES[fam].index(note)
                if len(fp) >= len(FAMILIES[fam]): s, sc, why = fp[idx]
                else: s, sc, why = fp[0]; tune = TUNE.get(note, 0)
            else:
                s, sc, why = cands[0]
            keys[note] = dict(name=d['name'], desc=d['desc'], tags=d['tags'][:4], sound=s['id'], tune=tune, score=round(sc, 2), why=why,
                              exclusive=1 if note in (42, 44, 46) else (2 if note in (78, 79) else (3 if note in (80, 81) else (4 if note in (71, 72) else 0))))
        kits[k] = dict(name=kname, keys=keys)
    return kits


# ---------------------------------------------------------------- per-game: each game instrument's GM program / key
def game_slots(pool, cat):
    """each game's own instruments at the GM program (bank 0 description) they fit best, for the game MIDIs"""
    gm = {}
    descs = {p: presets.describe(presets.P[p]['name'], 0, p) for p in range(128)}
    drum_desc = {n: presets.describe_key('Standard', n) for n in range(27, 88)}
    for s in pool.values():
        if s['kind'] != 'pcm': continue
        is_hit = s['family'] in ('drum', 'voice_sfx')
        best = None
        for p, d in descs.items():
            sc, _ = score(d, s)
            if sc is not None and (best is None or sc > best[0]): best = (sc, p)
        bk = None
        if is_hit:
            for n, d in drum_desc.items():
                t, _ = tag_score(d['tags'], s)
                if t is not None:
                    v = t - 3 * abs(d['bright'] - s['bright'])
                    if bk is None or v > bk[0]: bk = (v, n)
        for k in s['keys']:
            gm[k] = dict(sound=s['id'], label=s['label'], program=best[1] if best else (118 if is_hit else 0),
                         drum_key=bk[1] if bk else None, hit=is_hit and not s['pitched'])
    # PSG instruments of every game: pulse / wave -> square / chip programs, noise -> drum keys by brightness
    for kind in ('pulse', 'wave', 'noise'):
        for k, e in cat[kind].items():
            if e['game'] in SKIP: continue
            if kind == 'pulse': gm[k] = dict(sound=f"psg:pulse{k.split(':')[1][0]}", label='pulse_psg', program=80, drum_key=None, hit=False)
            elif kind == 'wave': gm[k] = dict(sound=None, label='wave_psg', program=81 if e['midi_med'] and e['midi_med'] > 55 else 38, drum_key=None, hit=False)
            else:
                nr = int(k.split(':')[1][:2], 16); s_ = nr >> 4
                gm[k] = dict(sound=None, label='noise_psg', program=None, hit=True,
                             drum_key=42 if s_ <= 2 else (38 if s_ <= 5 else 36))
    return gm


def write_doc(mel, kits, pool, path):
    lab = lambda sid: (f"{pool[sid]['label']} `{sid}`" + (f" ({', '.join(g.split()[-1] if 'Pocket' in g else g for g in pool[sid]['games'])[:40]})" if pool[sid]['games'] else '')) if sid in pool else sid
    with open(path, 'w') as f:
        f.write('# KCEO GM v2: what every preset and drum key is, and which KCEO sound plays it\n\n')
        f.write('Each slot is described as the instrument it names, independent of sample quality, length or effects. '
                'Then come the KCEO sounds chosen for it (low / mid / high ranges where the games have the same kind of sound at different pitches).\n\n')
        f.write('## Melodic presets\n\n')
        for k, v in mel.items():
            f.write(f"### {k} {v['name']}\n{v['desc']}\n\n")
            if v.get('kit'): f.write('A drum kit on a melodic bank: see the kits.\n\n'); continue
            for z in v['zones']:
                f.write(f"- keys {nn(z['lo'])}-{nn(z['hi'])}: {lab(z['sound'])}, recorded at {nn(z['root'])} ({z['why']}, score {z['score']})\n")
            for l in v['layers']:
                f.write(f"- layer: {l['why']}" + (f": {lab(l['sound'])}" if l.get('sound') else '') + '\n')
            f.write('\n')
        f.write('## Drum kits\n\n')
        for k, v in kits.items():
            f.write(f"### {k} {v['name']}\n\n{presets.kit_style(v['name'])[0][0].upper() + presets.kit_style(v['name'])[0][1:]}.\n\n")
            for n, x in sorted(v['keys'].items()):
                ds = x['desc'].split(' - ', 1)[-1]
                while ds.startswith(x['name'] + ': '): ds = ds[len(x['name']) + 2:]
                f.write(f"- {n} {nn(n)} **{x['name']}**: {ds} -> {lab(x['sound'])}" + (f", tuned {x['tune']:+d}" if x['tune'] else '') + '\n')
            f.write('\n')


def main(W, outp, docp):
    pool, cat = load_pool(W)
    S = json.load(open(os.path.join(W, 'slot_names.json')))
    mel = melodic(S, pool)
    kits = drums(S, pool, mel)
    gm = game_slots(pool, cat)
    json.dump(dict(pool=pool, melodic=mel, kits=kits, game=gm), open(outp, 'w'), indent=1, default=list)
    write_doc(mel, kits, pool, docp)
    used = collections.Counter(z['sound'] for v in mel.values() for z in v.get('zones', []))
    print(len(mel), 'melodic slots,', len(kits), 'kits;', len(used), 'sounds used on melodic slots; top:', used.most_common(8))
    print('labels on bank 0:', collections.Counter(pool[v['zones'][0]['sound']]['label'] for k, v in mel.items() if k.startswith('0:') and v.get('zones')).most_common(30))


if __name__ == '__main__':
    main(*sys.argv[1:4])

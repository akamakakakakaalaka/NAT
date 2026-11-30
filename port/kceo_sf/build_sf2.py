"""Build the KCEO GM soundfont.
  1. a raw soundfont with every catalogued instrument, rendered with FluidSynth and measured like the
     references (reffeat.features), so both sides are compared through the same synth;
  2. mapping: every melodic (bank, program) slot of ColomboGMGS2 and Bill90's SoundFont -> nearest KCEO instrument
     (timbre at C4, register fit, family rules); every drum-kit note -> nearest KCEO hit;
  3. levels: bank-0/GS/XG presets are matched in loudness to the reference preset they replace; per-game banks keep the
     games' own balance;
  4. per-game exact banks: each game's instruments at their best GM program, banks 101+; per-game drum kits.
usage: build_sf2.py <catalogue dir> <ref_colombo.json> <ref_bill.json> <out dir>"""
import sys, os, json, collections, math, subprocess, tempfile, wave
import numpy as np, mido
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sf2, instruments, reffeat
SR = reffeat.SR
GM_FAMILY = ['piano', 'chrom', 'organ', 'guitar', 'bass', 'strings', 'ensemble', 'brass', 'reed', 'pipe', 'synlead', 'synpad',
             'synfx', 'ethnic', 'perc', 'sfx']
GM_NAMES = ("Acoustic Grand Piano,Bright Acoustic Piano,Electric Grand Piano,Honky-tonk Piano,Electric Piano 1,Electric Piano 2,Harpsichord,Clavi,"
            "Celesta,Glockenspiel,Music Box,Vibraphone,Marimba,Xylophone,Tubular Bells,Dulcimer,Drawbar Organ,Percussive Organ,Rock Organ,"
            "Church Organ,Reed Organ,Accordion,Harmonica,Tango Accordion,Nylon Guitar,Steel Guitar,Jazz Guitar,Clean Guitar,Muted Guitar,"
            "Overdriven Guitar,Distortion Guitar,Guitar Harmonics,Acoustic Bass,Finger Bass,Pick Bass,Fretless Bass,Slap Bass 1,Slap Bass 2,"
            "Synth Bass 1,Synth Bass 2,Violin,Viola,Cello,Contrabass,Tremolo Strings,Pizzicato Strings,Orchestral Harp,Timpani,"
            "String Ensemble 1,String Ensemble 2,Synth Strings 1,Synth Strings 2,Choir Aahs,Voice Oohs,Synth Voice,Orchestra Hit,Trumpet,"
            "Trombone,Tuba,Muted Trumpet,French Horn,Brass Section,Synth Brass 1,Synth Brass 2,Soprano Sax,Alto Sax,Tenor Sax,Baritone Sax,"
            "Oboe,English Horn,Bassoon,Clarinet,Piccolo,Flute,Recorder,Pan Flute,Blown Bottle,Shakuhachi,Whistle,Ocarina,Square Lead,"
            "Saw Lead,Calliope Lead,Chiff Lead,Charang Lead,Voice Lead,Fifths Lead,Bass+Lead,New Age Pad,Warm Pad,Polysynth Pad,Choir Pad,"
            "Bowed Pad,Metallic Pad,Halo Pad,Sweep Pad,Rain FX,Soundtrack FX,Crystal FX,Atmosphere FX,Brightness FX,Goblins FX,Echoes FX,"
            "Sci-fi FX,Sitar,Banjo,Shamisen,Koto,Kalimba,Bagpipe,Fiddle,Shanai,Tinkle Bell,Agogo,Steel Drums,Woodblock,Taiko Drum,"
            "Melodic Tom,Synth Drum,Reverse Cymbal,Guitar Fret Noise,Breath Noise,Seashore,Bird Tweet,Telephone Ring,Helicopter,Applause,Gunshot").split(',')
GAMES_ORDER = ['J-League Pocket', 'J-League Pocket 2', 'International Superstar Soccer', 'International Superstar Soccer Advance',
               'Power Pro Kun Pocket 3', 'Power Pro Kun Pocket 4', 'Power Pro Kun Pocket 5', 'Power Pro Kun Pocket 6',
               'Power Pro Kun Pocket 7', 'Power Pro Kun Pocket 1&2', 'Pawa Poke Dash']
GAME_BANK0 = 101
# each game's MP2000 mixer: output rate (SoundInfo freq index) and PCM voices (maxChans), read from the games
MIXER = {'International Superstar Soccer Advance': (18157, 8), 'International Superstar Soccer': (42048, 6),
         'J-League Pocket': (15768, 6), 'J-League Pocket 2': (21024, 6), 'Pawa Poke Dash': (21024, 7),
         'Power Pro Kun Pocket 1&2': (21024, 7), 'Power Pro Kun Pocket 3': (26758, 6), 'Power Pro Kun Pocket 4': (26758, 6),
         'Power Pro Kun Pocket 5': (26758, 7), 'Power Pro Kun Pocket 6': (21024, 7), 'Power Pro Kun Pocket 7': (21024, 7)}


def lowpass_cents(game):
    """the mixer resamples every PCM voice to its output rate: nothing above ~0.45 x rate survives"""
    hz = 0.45 * MIXER.get(game, (21024, 7))[0]
    return int(min(13500, round(1200 * math.log2(hz / 8.176))))


# ---------------------------------------------------------------- catalogue -> instruments
def load_instruments(cdir):
    cat = json.load(open(os.path.join(cdir, 'catalogue.json')))
    shifts = {}
    sp = os.path.join(cdir, 'sample_shift.json')
    if os.path.exists(sp): shifts = json.load(open(sp))
    items = []
    for key, e in cat['pcm'].items():
        game, addr = key.split(':')
        e = dict(e); e['shift'] = shifts.get(key, 0)
        pcm8 = np.load(os.path.join(cdir, 'pcm', e['file']))
        length_s = len(pcm8) / max(1.0, e['rate'])
        e['stream'] = (not e['looped'] and length_s > 3.0 and not e['pitched'] and e['notes'] <= 2 * e['songs'])
        e['kind'] = 'pcm'; e['key'] = key
        name = f"{''.join(w[0] for w in game.split())}{addr[-5:]}"
        inst, smp = instruments.pcm_instrument(name, e, pcm8, {'initialFilterFc': lowpass_cents(game)})
        items.append(dict(e=e, inst=inst, sample=smp))
    for kind in ('pulse', 'wave', 'noise'):
        for key, e in cat[kind].items():
            game, k = key.split(':')
            e = dict(e); e['kind'] = kind; e['key'] = key; e['pitched'] = kind != 'noise'; e['stream'] = False
            name = f"{''.join(w[0] for w in game.split())}{kind[:2]}{k}"
            inst, smp = instruments.psg_instrument(kind, k, e, name)
            items.append(dict(e=e, inst=inst, sample=smp))
    return cat, items


def render_plan(items, path):
    """every instrument as its own preset: pitched ones at C4, C2, C6; hits at their root key"""
    presets = []; plan = []
    mf = mido.MidiFile(ticks_per_beat=480); tr = mido.MidiTrack(); mf.tracks.append(tr)
    tr.append(mido.MetaMessage('set_tempo', tempo=mido.bpm2tempo(60)))
    sec = lambda s: int(round(s * 480)); t = 0.0; pend = 0
    for i, it in enumerate(items):
        b, p = i // 128, i % 128
        presets.append(sf2.Preset(f'raw{i}', b, p, [(it['inst'], 0, 127, {})]))
        tr.append(mido.Message('control_change', channel=0, control=0, value=b, time=pend)); pend = 0
        tr.append(mido.Message('program_change', channel=0, program=p, time=0))
        notes = (60, 36, 84) if it['e']['pitched'] else (it['sample'].root,)
        for nt in notes:
            plan.append((i, nt, t))
            tr.append(mido.Message('note_on', channel=0, note=nt, velocity=100, time=sec(0.05)))
            tr.append(mido.Message('note_off', channel=0, note=nt, velocity=0, time=sec(1.0)))
            pend += sec(0.5); t += 1.55
    mf.save(path)
    return presets, plan


def measure_items(items, work):
    feats = {}
    for c in range(0, len(items), 300):
        chunk = items[c:c + 300]
        presets, plan = render_plan(chunk, os.path.join(work, 'raw.mid'))
        sf2.write(os.path.join(work, 'raw.sf2'), presets, 'raw')
        a = reffeat.render(os.path.join(work, 'raw.sf2'), os.path.join(work, 'raw.mid'), os.path.join(work, 'raw.wav'))
        for i, nt, t in plan:
            s = int((t + 0.05) * SR)
            feats[(c + i, nt)] = reffeat.features(a[s:s + int(1.45 * SR)], 261.63 * 2 ** ((nt - 60) / 12))
    return feats


# ---------------------------------------------------------------- distances
def tdist(a, b):
    if not a or not b: return 9.0
    hp = np.mean((np.array(a['hp']) / 20.0 - np.array(b['hp']) / 20.0) ** 2)
    cr = (math.log((a['centroid_ratio'] or 1) + 0.5) - math.log((b['centroid_ratio'] or 1) + 0.5)) ** 2
    env = (math.log(a['attack'] + 0.01) - math.log(b['attack'] + 0.01)) ** 2 * 0.15 + \
          (math.log(a['decay'] + 0.05) - math.log(b['decay'] + 0.05)) ** 2 * 0.25 + (a['sustain'] - b['sustain']) ** 2
    hm = (a['harmonicity'] - b['harmonicity']) ** 2 + (a['flatness'] - b['flatness']) ** 2
    return hp + 0.6 * cr + 0.6 * env + 0.5 * hm


def ddist(a, b):
    if not a or not b: return 9.0
    return (2 * (a['low'] - b['low']) ** 2 + (a['mid'] - b['mid']) ** 2 + 2 * (a['high'] - b['high']) ** 2
            + 0.5 * (math.log(a['centroid'] + 50) - math.log(b['centroid'] + 50)) ** 2
            + 0.3 * (math.log(a['decay'] + 0.02) - math.log(b['decay'] + 0.02)) ** 2 + 0.3 * (a['flatness'] - b['flatness']) ** 2)


def register_penalty(prog, e):
    """the register the games play an instrument in vs. what the GM program implies"""
    m = e.get('midi_med')
    if m is None: return 0.0
    fam = prog // 8
    want = {4: (28, 52), 0: (48, 84), 5: (45, 84), 7: (50, 84), 8: (52, 88), 9: (60, 96), 10: (55, 90), 1: (60, 96)}.get(fam)
    if prog in (32, 33, 34, 35, 36, 37, 38, 39, 43, 58, 70, 87): want = (24, 55)
    if not want: return 0.0
    lo, hi = want
    return 0.02 * (max(0, lo - m) + max(0, m - hi))


def family_ok(prog, e):
    k = e['kind']
    if e.get('stream'): return False
    if k in ('pulse', 'wave'):          # the PSG belongs to the synth families (and chip basses)
        return prog // 8 in (10, 11, 12) or prog in (38, 39, 80, 81, 87, 62, 63, 50, 51, 98, 99, 102)
    if k == 'noise': return False
    return e['pitched']


# ---------------------------------------------------------------- main
def main(cdir, refc, refb, out):
    os.makedirs(out, exist_ok=True); work = tempfile.mkdtemp(prefix='sfb')
    cat, items = load_instruments(cdir)
    print('instruments', len(items), collections.Counter(it['e']['kind'] for it in items))
    fcache = os.path.join(out, 'kceo_features.json')
    if os.path.exists(fcache):
        F = {tuple(map(int, k.split(':'))): v for k, v in json.load(open(fcache)).items()}
    else:
        F = measure_items(items, work)
        json.dump({f'{i}:{n}': v for (i, n), v in F.items()}, open(fcache, 'w'))
    REF = [json.load(open(refc)), json.load(open(refb))]
    # ---- melodic slots
    slots = sorted({tuple(s) for r in REF for s in r['slots']})
    mel_items = [i for i, it in enumerate(items) if it['e']['pitched'] and not it['e']['stream'] and F.get((i, 60))]
    hit_items = [i for i, it in enumerate(items) if (not it['e']['pitched'] or it['e']['kind'] == 'noise') and not it['e']['stream']
                 and F.get((i, it['sample'].root))]
    mapping = {}; refname = {}; uses = collections.Counter()
    # bank 0 first (the GM capital tones), then the variations: reuse costs a little so close alternatives spread out
    slots = sorted(slots, key=lambda s: (s[0] != 0, s[0], s[1]))
    for bank, prog in slots:
        refs = [(r, r['features'].get(f'mel:{bank}:{prog}:60')) for r in REF]
        refs = [(r, f) for r, f in refs if f]
        if not refs: continue
        refname[(bank, prog)] = next((r['names'].get(f'{bank}:{prog}') for r, _ in refs if r['names'].get(f'{bank}:{prog}')), GM_NAMES[prog])
        best = None
        for i in mel_items:
            e = items[i]['e']
            if not family_ok(prog, e): continue
            d = np.mean([tdist(f, F[(i, 60)]) for r, f in refs]) + register_penalty(prog, e)
            # a lower and higher note of the same preset: register character
            for nt in (36, 84):
                fr = [r['features'].get(f'mel:{bank}:{prog}:{nt}') for r, _ in refs]
                fr = [x for x in fr if x]
                if fr and F.get((i, nt)): d += 0.25 * np.mean([tdist(x, F[(i, nt)]) for x in fr])
            d += 0.08 * math.log1p(uses[i])
            if best is None or d < best[0]: best = (d, i)
        if best:
            mapping[(bank, prog)] = (best[1], round(float(best[0]), 3), np.mean([f['rms_db'] for r, f in refs])); uses[best[1]] += 1
    # ---- drum kits
    kits = sorted({p for r in REF for p in r['drums']})
    kitmap = {}
    for prog in kits:
        km = {}
        for note in range(27, 88):
            refs = [r['features'].get(f'drum:128:{prog}:{note}') for r in REF if prog in r['drums']]
            refs = [f for f in refs if f]
            if not refs: continue
            best = min(hit_items, key=lambda i: np.mean([ddist(f, F[(i, items[i]['sample'].root)]) for f in refs]))
            km[note] = (best, np.mean([f['rms_db'] for f in refs]))
        kitmap[prog] = km
    # ---- per-game exact banks: each game instrument at its best GM program (bank 0 slots), free banks 101+
    best_prog = {}
    for i in mel_items:
        e = items[i]['e']
        cand = [(np.mean([tdist(r['features'].get(f'mel:0:{p}:60'), F[(i, 60)]) for r in REF if r['features'].get(f'mel:0:{p}:60')])
                 + register_penalty(p, e), p) for p in range(128) if family_ok(p, e)]
        if cand: best_prog[i] = min(cand)[1]
    used = collections.defaultdict(set)
    game_slot = {}
    for i in sorted(best_prog, key=lambda i: (GAMES_ORDER.index(items[i]['e']['game']) if items[i]['e']['game'] in GAMES_ORDER else 99, -items[i]['e']['notes'])):
        p = best_prog[i]; b = GAME_BANK0
        while b in used[p] or (b, p) in mapping: b += 1
        if b > 127:                                         # program full: the nearest free program of the same family
            for q in sorted(range(128), key=lambda q: (q // 8 != p // 8, abs(q - p))):
                b = GAME_BANK0
                while b in used[q] or (b, q) in mapping: b += 1
                if b <= 127: p = q; break
        used[p].add(b); game_slot[i] = (b, p)
    # streams (pre-recorded fanfares) also get a per-game slot, on Orchestra Hit's program family? -> program 55 banks
    for i, it in enumerate(items):
        if it['e']['stream']:
            p = 55; b = GAME_BANK0
            while b in used[p] or (b, p) in mapping: b += 1
            used[p].add(b); game_slot[i] = (b, p)
    # ---- levels: loudness of each KCEO instrument at C4 (or root), vs the reference preset it stands in for
    lvl = {i: (F.get((i, 60)) or F.get((i, items[i]['sample'].root)) or {}).get('rms_db') for i in range(len(items))}
    presets = []
    for (bank, prog), (i, d, ref_db) in mapping.items():
        att = 0
        if lvl.get(i) is not None: att = int(np.clip((lvl[i] - ref_db) * 10, -200, 400))   # centibels
        nm = refname[(bank, prog)]
        presets.append(sf2.Preset(nm[:20], bank, prog, [(items[i]['inst'], 0, 127, {'initialAttenuation': att} if att > 0 else ({'initialAttenuation': 0} if att == 0 else {}))]))
    # drum kits: one instrument per kit with a zone per note (the hit plays at its own pitch on that note)
    kit_inst = {}
    def kit_instrument(name, notes):
        zones = []
        for note, (i, ref_db) in sorted(notes.items()):
            it = items[i]; s = it['sample']
            att = int(np.clip(((lvl.get(i) or ref_db) - ref_db) * 10, 0, 400))
            zones.append(sf2.Zone(s, note, note, {'overridingRootKey': note if not it['e']['pitched'] else s.root,
                                                   'initialAttenuation': att, 'releaseVolEnv': sf2.timecents(0.3),
                                                   **({'exclusiveClass': 1} if note in (42, 44, 46) else {})}))
            if it['e']['pitched'] and it['e']['kind'] == 'noise': pass
        return sf2.Instrument(name, zones)
    for prog, km in kitmap.items():
        nm = next((r['names'].get(f'128:{prog}') for r in REF if r['names'].get(f'128:{prog}')), f'Kit {prog}')
        inst = kit_instrument(nm, km)
        presets.append(sf2.Preset(nm[:20], 128, prog, [(inst, 0, 127, {})]))
    # per-game exact presets (raw: the games' own balance, PCM at 0 dB, the PSG at the calibrated PSG level)
    game_names = []
    for i, (b, p) in game_slot.items():
        e = items[i]['e']
        nm = f"{''.join(w[0] for w in e['game'].split())} {e['key'].split(':')[1]}"
        presets.append(sf2.Preset(nm[:20], b, p, [(items[i]['inst'], 0, 127, {})]))
    # per-game drum kits: every hit the game uses, on the GM note its sound is nearest to (standard kit 0 as the guide)
    game_kits = {}
    std = {note: [r['features'].get(f'drum:128:0:{note}') for r in REF] for note in range(27, 88)}
    for gi, game in enumerate(GAMES_ORDER):
        hits = [i for i in hit_items if items[i]['e']['game'] == game]
        if not hits: continue
        notes = {}; taken = {}
        for i in sorted(hits, key=lambda i: -items[i]['e']['notes']):
            f = F[(i, items[i]['sample'].root)]
            order = sorted(range(27, 88), key=lambda n: np.mean([ddist(x, f) for x in std[n] if x] or [9]))
            n = next((n for n in order if n not in notes), None)
            if n is None: continue
            notes[n] = (i, 0.0); taken[i] = n
        inst = kit_instrument(f'{game[:14]} kit', {n: (i, lvl.get(i) or -20) for n, (i, _) in notes.items()})
        prog = GAME_BANK0 + gi
        presets.append(sf2.Preset(f'{game[:14]} kit', 128, prog, [(inst, 0, 127, {})]))
        game_kits[game] = dict(program=prog, notes={str(i): n for i, n in taken.items()})
    path = os.path.join(out, 'KCEO_GM.sf2')
    ns, ni, npre = sf2.write(path, presets, 'KCEO GM (KCE Osaka MP2000-variant instruments)',
                              {'ICMT': 'Instruments of the KCE Osaka MP2000-variant GBA games, mapped onto the GM/GS/XG slots of ColomboGMGS2 and Bill90s SoundFont'})
    meta = dict(instruments=[dict(key=it['e']['key'], kind=it['e']['kind'], game=it['e']['game'], pitched=it['e']['pitched'],
                                  stream=it['e']['stream'], root=it['sample'].root, notes=it['e']['notes'],
                                  slot=game_slot.get(i), gm=best_prog.get(i)) for i, it in enumerate(items)],
                mapping={f'{b}:{p}': dict(item=i, dist=d, name=refname[(b, p)]) for (b, p), (i, d, _) in mapping.items()},
                kits={str(p): {str(n): v[0] for n, v in km.items()} for p, km in kitmap.items()}, game_kits=game_kits)
    json.dump(meta, open(os.path.join(out, 'KCEO_GM.json'), 'w'), indent=1, default=str)
    print('wrote', path, os.path.getsize(path) // 1024, 'KB:', ns, 'samples', ni, 'instruments', npre, 'presets')


if __name__ == '__main__':
    main(*sys.argv[1:5])
